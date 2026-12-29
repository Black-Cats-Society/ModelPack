"""Geometry operations for continuous edge chains on polygon meshes.

The selected side can follow adjacent faces or turn inside one face. Complete
face perimeters use facet extrusion to build an inner loop.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from functools import lru_cache
import math
import re
from typing import Literal

import maya.cmds as cmds
from maya.api import OpenMaya as om


_EDGE_RE = re.compile(r"^(.+)\.e\[(\d+)\]$")
_EPS = 1e-6
_MAX_FRACTION = 0.99  # polySplit can merge points placed closer to an endpoint.


class SlideError(ValueError):
    """A selection or topology cannot be processed without ambiguity."""


@dataclass(frozen=True)
class Plan:
    mesh: str
    edge_ids: tuple[int, ...]
    vertices: tuple[int, ...]
    faces: tuple[int, ...]
    rails: tuple[int, ...]
    targets: tuple[int, ...]
    guide_faces: tuple[int, ...]
    starts: tuple[tuple[float, float, float], ...]
    ends: tuple[tuple[float, float, float], ...]
    original_vertex_count: int
    cyclic: bool
    patch_faces: tuple[int, ...] = ()
    children: tuple[Plan, ...] = ()
    normal_rails: tuple[tuple[int, tuple[float, float, float]], ...] = ()


def _combined_plan(plans):
    if len(plans) == 1:
        return plans[0]
    attributes = ("edge_ids", "vertices", "faces", "rails", "targets", "guide_faces", "starts", "ends")
    return replace(plans[0],
                   **{name: tuple(value for plan in plans for value in getattr(plan, name))
                      for name in attributes},
                   cyclic=False, patch_faces=(), children=tuple(plans), normal_rails=())


def _mesh_fn(mesh: str) -> om.MFnMesh:
    selection = om.MSelectionList()
    selection.add(mesh)
    path = selection.getDagPath(0)
    if path.node().hasFn(om.MFn.kTransform):
        shapes = cmds.listRelatives(path.fullPathName(), shapes=True, type="mesh",
                                    noIntermediate=True, fullPath=True) or []
        if not shapes:
            raise SlideError("Выделение должно принадлежать polygon mesh.")
        path = om.MSelectionList().add(shapes[0]).getDagPath(0)
    if not path.node().hasFn(om.MFn.kMesh):
        raise SlideError("Выделение должно принадлежать polygon mesh.")
    return om.MFnMesh(path)


def _mesh_position_tolerance(fn: om.MFnMesh, points, span: float = 0.0) -> float:
    """Account for float vertex rounding in object space and transformed scale."""
    return _position_tolerance(points, fn.dagPath().inclusiveMatrix(), span)


def _position_tolerance(points, matrix, span: float = 0.0) -> float:
    inverse = matrix.inverse()
    local_magnitude = 0.0
    world_magnitude = 0.0
    for point in points:
        world = om.MPoint(point)
        local = world * inverse
        local_magnitude = max(local_magnitude, abs(local.x), abs(local.y), abs(local.z))
        world_magnitude = max(world_magnitude, abs(world.x), abs(world.y), abs(world.z))
    scale = max((om.MVector(*axis) * matrix).length()
                for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    return max(_EPS, span * 1e-5, local_magnitude * scale * (2.0 ** -22),
               world_magnitude * (2.0 ** -50))


def _selected_edges() -> tuple[str, tuple[int, ...]]:
    components = cmds.ls(selection=True, flatten=True, long=True) or []
    if not components:
        raise SlideError("Выделите одно ребро, открытую цепочку или замкнутую петлю.")
    mesh = None
    edge_ids = []
    for component in components:
        match = _EDGE_RE.match(component)
        if not match:
            raise SlideError("Для этого действия выделите только рёбра polygon mesh.")
        if mesh is None:
            mesh = match.group(1)
        elif mesh != match.group(1):
            raise SlideError("Для одного жеста выделите рёбра одного объекта.")
        edge_ids.append(int(match.group(2)))
    return mesh, tuple(sorted(set(edge_ids)))


def _ordered_chain(fn: om.MFnMesh, edge_ids: tuple[int, ...]):
    incident: dict[int, list[int]] = {}
    edge_vertices = {}
    for edge_id in edge_ids:
        if edge_id < 0 or edge_id >= fn.numEdges:
            raise SlideError("Выделение устарело после изменения сетки.")
        a, b = fn.getEdgeVertices(edge_id)
        edge_vertices[edge_id] = (a, b)
        incident.setdefault(a, []).append(edge_id)
        incident.setdefault(b, []).append(edge_id)
    if any(len(edges) > 2 for edges in incident.values()):
        raise SlideError("Ветвящиеся выделения пока не поддерживаются.")
    endpoints = sorted(v for v, edges in incident.items() if len(edges) == 1)
    if len(endpoints) not in (0, 2):
        raise SlideError("Выделение должно быть одной цепочкой или петлёй.")
    cyclic = not endpoints
    start = endpoints[0] if endpoints else min(incident)
    vertices = [start]
    ordered_edges = []
    used = set()
    current = start
    while True:
        available = sorted(e for e in incident[current] if e not in used)
        if not available:
            break
        edge_id = available[0]
        used.add(edge_id)
        ordered_edges.append(edge_id)
        a, b = edge_vertices[edge_id]
        current = b if a == current else a
        if cyclic and current == start:
            break
        vertices.append(current)
    if len(used) != len(edge_ids):
        raise SlideError("Несвязанные цепочки обрабатываются отдельно.")
    if cyclic and len(ordered_edges) < 3:
        raise SlideError("Замкнутая петля должна содержать хотя бы три ребра.")
    return tuple(ordered_edges), tuple(vertices), cyclic


def _edge_faces(fn: om.MFnMesh) -> dict[int, tuple[int, ...]]:
    faces: dict[int, list[int]] = {e: [] for e in range(fn.numEdges)}
    iterator = om.MItMeshPolygon(fn.dagPath())
    while not iterator.isDone():
        for edge_id in iterator.getEdges():
            faces[edge_id].append(iterator.index())
        iterator.next()
    return {edge: tuple(ids) for edge, ids in faces.items()}


def _polygon_edges(fn: om.MFnMesh, face: int) -> tuple[int, ...]:
    iterator = om.MItMeshPolygon(fn.dagPath())
    iterator.setIndex(face)
    return tuple(iterator.getEdges())


def _across_collapsed_strips(fn, edges, edge_faces, *, equivalents=None):
    """Follow coincident boundary edges across zero-area faces, without welding."""
    polygon = om.MItMeshPolygon(fn.dagPath())
    points = {}

    def endpoints(edge):
        pair = fn.getEdgeVertices(edge)
        for vertex in pair:
            if vertex not in points:
                points[vertex] = fn.getPoint(vertex, om.MSpace.kWorld)
        return tuple(points[vertex] for vertex in pair)

    selected = {edge for edge in edges if (endpoints(edge)[1] - endpoints(edge)[0]).length() > _EPS}
    pending = list(selected)
    collapsed = set()
    checked = set()
    while pending:
        edge = pending.pop()
        a, b = endpoints(edge)
        for face in edge_faces[edge]:
            if face not in checked:
                polygon.setIndex(face)
                checked.add(face)
                vertices = polygon.getVertices()
                for vertex in vertices:
                    if vertex not in points:
                        points[vertex] = fn.getPoint(vertex, om.MSpace.kWorld)
                face_points = tuple(points[vertex] for vertex in vertices)
                direction = max((point - face_points[0] for point in face_points),
                                key=lambda vector: vector.length())
                span = direction.length()
                tolerance = _mesh_position_tolerance(fn, face_points, span)
                # Maya's area calculation can report a small positive area for
                # a collinear face far from the origin. Test its points directly.
                if span <= _EPS or all(((point - face_points[0]) ^ direction.normal()).length()
                                      <= tolerance for point in face_points):
                    collapsed.add(face)
            if face not in collapsed:
                continue
            tolerance = _mesh_position_tolerance(fn, (a, b), (b - a).length())
            for candidate in _polygon_edges(fn, face):
                if candidate == edge:
                    continue
                c, d = endpoints(candidate)
                if ((a - c).length() <= tolerance and (b - d).length() <= tolerance or
                        (a - d).length() <= tolerance and (b - c).length() <= tolerance):
                    if equivalents is not None:
                        equivalents.setdefault(edge, set()).add(candidate)
                        equivalents.setdefault(candidate, set()).add(edge)
                    if candidate not in selected:
                        selected.add(candidate)
                        pending.append(candidate)
    return tuple(sorted(selected)), collapsed


def _other_face_edge(fn: om.MFnMesh, face: int, vertex: int, selected_edge: int) -> int:
    edges = [e for e in _polygon_edges(fn, face) if vertex in fn.getEdgeVertices(e)]
    if len(edges) != 2 or selected_edge not in edges:
        raise SlideError("Не удалось определить боковое ребро выбранной грани.")
    return edges[0] if edges[1] == selected_edge else edges[1]


def _face_ray_boundary(fn: om.MFnMesh, face: int, vertex: int,
                       center: om.MPoint) -> om.MPoint:
    """Continue a corner guide to its first face boundary."""
    origin = fn.getPoint(vertex, om.MSpace.kWorld)
    direction = center - origin
    normal = fn.getPolygonNormal(face, om.MSpace.kWorld)
    polygon = fn.getPolygonVertices(face)
    intersections = []
    for index, first in enumerate(polygon):
        second = polygon[(index + 1) % len(polygon)]
        a = fn.getPoint(first, om.MSpace.kWorld)
        segment = fn.getPoint(second, om.MSpace.kWorld) - a
        denominator = (direction ^ segment) * normal
        if abs(denominator) < _EPS:
            continue
        offset = a - origin
        along = ((offset ^ segment) * normal) / denominator
        across = ((offset ^ direction) * normal) / denominator
        if along > _EPS and -_EPS <= across <= 1.0 + _EPS:
            intersections.append(along)
    if not intersections:
        raise SlideError("Не удалось найти границу грани для углового смещения.")
    return origin + direction * min(intersections)


def _clone_corner_boundary(fn: om.MFnMesh, face: int, vertex: int,
                           start: om.MPoint) -> om.MPoint:
    polygon = tuple(fn.getPolygonVertices(face))
    corner = polygon.index(vertex)
    incoming = (start - fn.getPoint(polygon[corner - 1], om.MSpace.kWorld)).normal()
    outgoing = (fn.getPoint(polygon[(corner + 1) % len(polygon)], om.MSpace.kWorld)
                - start).normal()
    normal = fn.getPolygonNormal(face, om.MSpace.kWorld).normal()
    if fn.dagPath().inclusiveMatrix().det3x3() < 0:
        normal = -normal
    direction = (normal ^ (incoming + outgoing)).normal()
    return _face_ray_boundary(fn, face, vertex, start + direction)


def _planar_rail_guides(fn, plan, edge_faces):
    """Use contour normals at joins where a support rail can bend in-plane."""
    ends = list(plan.ends)
    guides = []
    rail_counts = Counter(plan.rails)
    mirrored = fn.dagPath().inclusiveMatrix().det3x3() < 0
    for index, rail in enumerate(plan.rails):
        if rail < 0 or rail_counts[rail] > 1:
            continue
        if not plan.cyclic and index in (0, len(plan.vertices) - 1):
            continue
        previous, following = plan.faces[index - 1], plan.faces[index]
        if previous == following or set(edge_faces[rail]) != {previous, following}:
            continue
        normal = fn.getPolygonNormal(previous, om.MSpace.kWorld).normal()
        other = fn.getPolygonNormal(following, om.MSpace.kWorld).normal()
        if normal * other < 0.999999:
            continue
        normal = (normal + other).normal()
        if mirrored:
            normal = -normal
        vertex = plan.vertices[index]
        target = plan.targets[index]
        origin = om.MPoint(*plan.starts[index])
        support = om.MPoint(*plan.ends[index]) - origin
        inward = om.MVector()
        boundary = []
        coplanar = True
        tolerance = max(_EPS, support.length() * 1e-4)
        for face, neighbor in ((previous, plan.vertices[index - 1]),
                               (following, plan.vertices[(index + 1) % len(plan.vertices)])):
            polygon = tuple(fn.getPolygonVertices(face))
            corner = polygon.index(vertex)
            tangent = fn.getPoint(neighbor, om.MSpace.kWorld) - origin
            if polygon[corner - 1] == neighbor:
                tangent = -tangent
            inward += normal ^ tangent.normal()
            points = [fn.getPoint(member, om.MSpace.kWorld) for member in polygon]
            coplanar &= all(abs((point - origin) * normal) <= tolerance for point in points)
            for i, first in enumerate(polygon):
                j = (i + 1) % len(polygon)
                if {first, polygon[j]} != {vertex, target}:
                    boundary.append((points[i], points[j]))
        direction = inward.normal()
        span = support * direction
        if not coplanar or span <= _EPS:
            continue
        for first, second in boundary:
            segment = second - first
            denominator = (direction ^ segment) * normal
            if abs(denominator) <= _EPS:
                continue
            offset = first - origin
            along = ((offset ^ segment) * normal) / denominator
            across = ((offset ^ direction) * normal) / denominator
            if _EPS < along < span and -_EPS <= across <= 1.0 + _EPS:
                span = along
        ends[index] = tuple(origin + direction * span)[:3]
        guides.append((index, tuple(direction)[:3]))
    return replace(plan, ends=tuple(ends), normal_rails=tuple(guides)) if guides else plan


def _planar_patch(fn, edges, vertices, edge_faces, seed):
    """Find a coplanar face region bounded exactly by the selected loop."""
    selected = set(edges)
    region = {seed}
    pending = [seed]
    while pending:
        face = pending.pop()
        for edge in _polygon_edges(fn, face):
            if edge in selected:
                continue
            for neighbor in edge_faces[edge]:
                if neighbor not in region:
                    region.add(neighbor)
                    pending.append(neighbor)
    boundary = {edge for face in region for edge in _polygon_edges(fn, face)
                if any(neighbor not in region for neighbor in edge_faces[edge])}
    if boundary != selected:
        return ()
    normal = fn.getPolygonNormal(seed, om.MSpace.kWorld).normal()
    origin = fn.getPoint(vertices[0], om.MSpace.kWorld)
    scale = max(math.dist(tuple(origin)[:3], tuple(fn.getPoint(v, om.MSpace.kWorld))[:3])
                for v in vertices)
    tolerance = max(scale * 1e-5, _EPS)
    for face in region:
        other = fn.getPolygonNormal(face, om.MSpace.kWorld).normal()
        if normal * other < 0.999:
            return ()
        for vertex in fn.getPolygonVertices(face):
            if abs((fn.getPoint(vertex, om.MSpace.kWorld) - origin) * normal) > tolerance:
                return ()
    return tuple(sorted(region))


def _patch_plan(mesh, fn, edges, vertices, edge_faces, side):
    adjacent = edge_faces[edges[0]]
    if side >= len(adjacent):
        return None
    patch = _planar_patch(fn, edges, vertices, edge_faces, adjacent[side])
    if not patch:
        return None
    region = set(patch)
    faces = tuple(next(f for f in edge_faces[edge] if f in region) for edge in edges)
    members = {v for face in patch for v in fn.getPolygonVertices(face)}
    center = om.MPoint()
    for vertex in members:
        center += fn.getPoint(vertex, om.MSpace.kWorld)
    center /= len(members)
    starts = tuple(tuple(fn.getPoint(v, om.MSpace.kWorld))[:3] for v in vertices)
    ends = (tuple(center)[:3],) * len(vertices)
    return Plan(mesh, edges, vertices, faces, (-1,) * len(vertices),
                (-1,) * len(vertices), faces, starts, ends, fn.numVertices, True, patch)


def analyze_selection(side: int = 0) -> Plan:
    """Find face strips for selected chains, grouping coincident strip boundaries.

    ``side`` chooses one of the two faces next to the first ordered edge.
    For a boundary edge there is only side 0.
    """
    if side not in (0, 1):
        raise SlideError("Сторона должна быть 0 или 1.")
    mesh, edge_ids = _selected_edges()
    fn = _mesh_fn(mesh)
    edge_faces = _edge_faces(fn)
    equivalents = {}
    edges, collapsed = _across_collapsed_strips(fn, edge_ids, edge_faces, equivalents=equivalents)
    if not edges:
        raise SlideError("У выбранных рёбер нет ненулевого участка для разреза.")
    components = _chain_components(fn, edges)
    roots = {}
    for edge in edges:
        if edge in roots:
            continue
        pending = [edge]
        while pending:
            member = pending.pop()
            if member in roots:
                continue
            roots[member] = edge
            pending.extend(equivalents.get(member, ()))
    groups = {}
    for component in components:
        signature = frozenset(roots[edge] for edge in component)
        groups.setdefault(signature, []).append(component)
    plans = []
    original = set(edge_ids)
    for group in groups.values():
        if len(group) == 1 and not collapsed:
            plans.append(_analyze_chain(mesh, fn, group[0], side, edge_faces))
            continue
        group.sort(key=lambda component: min(set(component) & original, default=fn.numEdges))
        options = []
        errors = []
        for component in group:
            for local_side in (0, 1):
                try:
                    options.append(_analyze_chain(mesh, fn, component, local_side, edge_faces, collapsed))
                except SlideError as exc:
                    errors.append(str(exc))
        if len(options) <= side:
            raise SlideError(errors[0] if not options else "У граничного ребра доступна только одна сторона.")
        plans.append(options[side])
    return _combined_plan(plans)


def _chain_components(fn, edge_ids):
    incident = {}
    pairs = {}
    for edge in edge_ids:
        pairs[edge] = fn.getEdgeVertices(edge)
        for vertex in pairs[edge]:
            incident.setdefault(vertex, []).append(edge)
    remaining = set(edge_ids)
    components = []
    for first in edge_ids:
        if first not in remaining:
            continue
        pending = [first]
        component = []
        while pending:
            edge = pending.pop()
            if edge not in remaining:
                continue
            remaining.remove(edge)
            component.append(edge)
            for vertex in pairs[edge]:
                pending.extend(incident[vertex])
        component = tuple(sorted(component))
        _ordered_chain(fn, component)  # Reject real branches within a contour.
        components.append(component)
    return components


def _analyze_chain(mesh, fn, edge_ids, side, edge_faces, collapsed=()):
    edges, vertices, cyclic = _ordered_chain(fn, edge_ids)
    first_faces = edge_faces[edges[0]]
    if not first_faces or len(first_faces) > 2:
        raise SlideError("Non-manifold ребро не поддерживается.")
    if side >= len(first_faces):
        raise SlideError("У граничного ребра доступна только одна сторона.")
    if first_faces[side] in collapsed:
        raise SlideError("Схлопнутая полоса не содержит места для разреза.")

    if cyclic:
        patch_plan = _patch_plan(mesh, fn, edges, vertices, edge_faces, side)
        if patch_plan is not None:
            return patch_plan

    try:
        return _regular_strip(mesh,fn,edges,vertices,cyclic,first_faces,side,edge_faces)
    except SlideError as error:
        if collapsed:
            raise
        return _fan_strip(mesh,fn,edges,vertices,cyclic,first_faces[side],edge_faces,error)


def _fan_strip(mesh,fn,edges,vertices,cyclic,seed,edge_faces,error):
    """Walk every spoke in the chosen sector, keeping original selection IDs."""
    selected=set(edges)
    source=set(vertices)
    rails=[]; origins=[]; targets=[]; faces=[]
    face=seed
    def add(rail,v):
        a,b=fn.getEdgeVertices(rail)
        other=b if a==v else a
        if rail in selected or other in source or rail in used:
            raise error
        used.add(rail)
        rails.append(rail);origins.append(v);targets.append(other)
    used=set()
    add(_other_face_edge(fn,seed,vertices[0],edges[0]),vertices[0])
    for i,edge in enumerate(edges):
        v=vertices[(i+1)%len(vertices)]
        following=edges[(i+1)%len(edges)] if cyclic or i+1<len(edges) else None
        incoming=edge
        while True:
            faces.append(face)
            rail=_other_face_edge(fn,face,v,incoming)
            if cyclic and i==len(edges)-1 and rail==rails[0]:
                if len(edge_faces[rail])!=2 or seed not in edge_faces[rail]:raise error
                break
            add(rail,v)
            if following is None:break
            neighbors=edge_faces[rail]
            if len(neighbors)!=2:raise error
            face=next(f for f in neighbors if f!=face)
            if following in _polygon_edges(fn,face):
                if cyclic and i==len(edges)-1:raise error
                break
            incoming=rail
    if len(faces)<=len(edges) or len(set(faces))!=len(faces):raise error
    def point(v):return tuple(fn.getPoint(v,om.MSpace.kWorld))[:3]
    plan=Plan(mesh,edges,tuple(origins),tuple(faces),tuple(rails),tuple(targets),
              (-1,)*len(rails),tuple(map(point,origins)),tuple(map(point,targets)),fn.numVertices,cyclic)
    if min(_normal_distances(plan))<=_EPS:raise error
    return plan


def _regular_strip(mesh,fn,edges,vertices,cyclic,first_faces,side,edge_faces):
    faces = [first_faces[side]]
    for index in range(1, len(edges)):
        previous = faces[-1]
        if edges[index] in _polygon_edges(fn, previous):
            faces.append(previous)
            continue
        shared_vertex = vertices[index]
        rail = _other_face_edge(fn, previous, shared_vertex, edges[index - 1])
        candidates = [f for f in edge_faces[edges[index]] if rail in _polygon_edges(fn, f)]
        if len(candidates) != 1:
            raise SlideError("Угол цепочки не образует однозначную полосу граней.")
        faces.append(candidates[0])

    if cyclic:
        closure_rail = _other_face_edge(fn, faces[-1], vertices[0], edges[-1])
        if closure_rail not in _polygon_edges(fn, faces[0]):
            raise SlideError("Петля не замыкает однозначную полосу граней.")

    rails = []
    targets = []
    guide_faces = []
    starts = []
    ends = []
    for index, vertex in enumerate(vertices):
        previous_face = faces[index - 1] if index > 0 else (faces[-1] if cyclic else None)
        next_face = faces[index] if index < len(faces) else None
        start = fn.getPoint(vertex, om.MSpace.kWorld)
        starts.append((start.x, start.y, start.z))
        if previous_face is not None and previous_face == next_face:
            rails.append(-1)
            targets.append(-1)
            guide_faces.append(previous_face)
            boundary = _clone_corner_boundary(fn, previous_face, vertex, start)
            ends.append((boundary.x, boundary.y, boundary.z))
            continue
        face_index = index if index < len(faces) else len(faces) - 1
        rail = _other_face_edge(fn, faces[face_index], vertex, edges[face_index])
        a, b = fn.getEdgeVertices(rail)
        target = b if a == vertex else a
        end = fn.getPoint(target, om.MSpace.kWorld)
        rails.append(rail)
        targets.append(target)
        guide_faces.append(-1)
        ends.append((end.x, end.y, end.z))
        if index > 0:
            prior = _other_face_edge(fn, faces[index - 1], vertex, edges[index - 1])
            if prior != rail:
                raise SlideError("Для вершины найдены разные направляющие скольжения.")
    # A contour around adjacent faces reaches their common rail from both
    # ends. Those two cuts are distinct points on one edge, not an ambiguous
    # crossing. Keep rejecting repeated guides from the same endpoint.
    directed_rails = [(rail, vertex) for rail, vertex in zip(rails, vertices) if rail >= 0]
    if len(set(directed_rails)) != len(directed_rails):
        raise SlideError("Направляющие пересекаются и не дают однозначного разреза.")
    for index, face in enumerate(faces):
        next_index = (index + 1) % len(vertices)
        for guide_index in (index, next_index):
            if rails[guide_index] >= 0:
                if rails[guide_index] not in _polygon_edges(fn, face):
                    raise SlideError("Выбранная грань не соединяет направляющие цепочки.")
            elif guide_faces[guide_index] != face:
                raise SlideError("Внутренняя направляющая лежит в другой грани.")
    plan = Plan(
        mesh, edges, vertices, tuple(faces), tuple(rails), tuple(targets),
        tuple(guide_faces), tuple(starts), tuple(ends), fn.numVertices, cyclic,
    )
    return _planar_rail_guides(fn, plan, edge_faces)


@lru_cache(maxsize=4096)
def _normal_distances(plan: Plan):
    """How far each guide can move normal to its incident selected edges."""
    if plan.children:
        return tuple(distance for child in plan.children for distance in _normal_distances(child))
    results = []
    for index, (start, end) in enumerate(zip(plan.starts, plan.ends)):
        guide = om.MVector(*(b - a for a, b in zip(start, end)))
        distances = []
        if len(plan.faces)>len(plan.edge_ids):
            # Intermediate spokes share the pole. Measure width against the
            # two real chain segments, never a zero-length virtual segment.
            lo=hi=index
            while lo and plan.vertices[lo-1]==plan.vertices[index]:lo-=1
            while hi+1<len(plan.vertices) and plan.vertices[hi+1]==plan.vertices[index]:hi+=1
            neighbors=[j%len(plan.vertices) for j in (lo-1,hi+1)
                       if plan.cyclic or 0<=j<len(plan.vertices)]
            for j in neighbors:
                tangent=om.MVector(*(b-a for a,b in zip(start,plan.starts[j])))
                if tangent.length()>_EPS:distances.append((guide ^ tangent.normal()).length())
            results.append(min(distances,default=0.))
            continue
        adjacent = ((index - 1) % len(plan.faces), index % len(plan.faces)) if plan.cyclic else (
            tuple(i for i in (index - 1, index) if 0 <= i < len(plan.faces)))
        for edge_index in adjacent:
            a = om.MVector(*plan.starts[edge_index])
            next_index = (edge_index + 1) % len(plan.vertices)
            b = om.MVector(*plan.starts[next_index])
            tangent = (b - a).normal()
            distances.append((guide - tangent * (guide * tangent)).length())
        results.append(min(distances))
    return tuple(results)


@lru_cache(maxsize=256)
def _patch_limit(plan: Plan):
    center = om.MVector(*plan.ends[0])
    distances = []
    for index, start in enumerate(plan.starts):
        next_start = plan.starts[(index + 1) % len(plan.starts)]
        a, b = om.MVector(*start), om.MVector(*next_start)
        tangent = (b - a).normal()
        vector = center - a
        distances.append((vector - tangent * (vector * tangent)).length())
    return min(distances)


@lru_cache(maxsize=4096)
def _fraction_limits(plan: Plan, mode: str):
    """Stop opposing cuts before they meet on their shared rail."""
    rails = {}
    for index, rail in enumerate(plan.rails):
        if rail >= 0:
            rails.setdefault(rail, []).append(index)
    opposing = [indices for indices in rails.values() if len(indices) > 1]
    if not opposing:
        return (_MAX_FRACTION,) * len(plan.vertices)
    spans = (_normal_distances(plan) if mode == "uniform" else
             tuple(math.dist(start, end) for start, end in zip(plan.starts, plan.ends))
             if mode == "distance" else (1.0,) * len(plan.vertices))
    face_limits = {}
    for indices in opposing:
        limit = _MAX_FRACTION / sum(1.0 / max(spans[i], _EPS) for i in indices)
        for index in indices:
            adjacent = ((index - 1) % len(plan.faces), index % len(plan.faces)) if plan.cyclic else (
                tuple(i for i in (index - 1, index) if 0 <= i < len(plan.faces)))
            for edge in adjacent:
                face = plan.faces[edge]
                face_limits[face] = min(face_limits.get(face, math.inf), limit)
    results = []
    for index, span in enumerate(spans):
        adjacent = ((index - 1) % len(plan.faces), index % len(plan.faces)) if plan.cyclic else (
            tuple(i for i in (index - 1, index) if 0 <= i < len(plan.faces)))
        limit = min((face_limits.get(plan.faces[edge], math.inf) for edge in adjacent), default=math.inf)
        results.append(min(_MAX_FRACTION, limit / span) if span > _EPS else 0.0)
    return tuple(results)


def _fractions(plan: Plan, amount: float, mode: Literal["relative", "distance", "uniform"], *, fraction_limits=None):
    if not math.isfinite(amount) or amount <= 0:
        raise SlideError("Смещение должно быть положительным числом.")
    if plan.children:
        results = [_fractions(child, amount, mode) for child in plan.children]
        return tuple(value for fractions, _ in results for value in fractions), max(actual for _, actual in results)
    lengths = []
    for start, end in zip(plan.starts, plan.ends):
        length = math.dist(start, end)
        if length < _EPS:
            raise SlideError("Найдена направляющая нулевой длины.")
        lengths.append(length)
    if fraction_limits is None:fraction_limits = _fraction_limits(plan, mode)
    if mode == "relative":
        fractions = tuple(min(amount, limit) for limit in fraction_limits)
        return fractions, max(fractions)
    if mode in ("distance", "uniform"):
        limits = lengths if mode == "distance" else _normal_distances(plan)
        if not limits or max(limits) < _EPS:
            raise SlideError("Нельзя определить одинаковый отступ для этого направления.")
        # Clamp each guide on its own. A short rail can stop at its endpoint
        # while longer rails in the same selection continue to follow the drag.
        actual = min(amount, max(span * limit for span, limit in zip(limits, fraction_limits)))
        # A uniform amount is measured perpendicular to the selected edge.
        # On a diagonal rail, moving ``amount`` along the rail would produce
        # a much smaller visible width, so divide by its normal span instead.
        fractions = tuple(
            min(amount / span, limit) if span > _EPS else 0.0
            for span, limit in zip(limits, fraction_limits)
        )
        # A closed planar patch is built with one Maya extrusion offset, so it
        # has one geometric limit for the whole inset region.
        if plan.patch_faces and mode == "uniform":
            actual = min(actual, _patch_limit(plan) * _MAX_FRACTION)
            fractions = tuple(actual / length for length in lengths)
        return fractions, actual
    raise SlideError("Режим должен быть relative, distance или uniform.")


def preview_points(plan: Plan, amount: float, mode: Literal["relative", "distance", "uniform"] = "relative", *, fraction_limits=None):
    """Return future world-space points without changing the mesh."""
    if plan.children:
        results = [preview_points(child, amount, mode) for child in plan.children]
        return tuple(point for points, _ in results for point in points), max(actual for _, actual in results)
    fractions, actual = _fractions(plan, amount, mode, fraction_limits=fraction_limits)
    points = []
    corner_limits = None
    for index, (start, end, fraction) in enumerate(zip(plan.starts, plan.ends, fractions)):
        if mode == "uniform" and not plan.patch_faces and plan.guide_faces[index] >= 0:
            adjacent = ((index - 1) % len(plan.faces), index % len(plan.faces)) if plan.cyclic else (
                tuple(i for i in (index - 1, index) if 0 <= i < len(plan.faces)))
            if len(adjacent) == 2 and plan.faces[adjacent[0]] == plan.faces[adjacent[1]]:
                guide = om.MVector(*(b - a for a, b in zip(start, end)))
                normals = []
                for edge_index in adjacent:
                    a = om.MVector(*plan.starts[edge_index])
                    b = om.MVector(*plan.starts[(edge_index + 1) % len(plan.vertices)])
                    tangent = (b - a).normal()
                    perpendicular = guide - tangent * (guide * tangent)
                    normals.append(perpendicular.normal())
                dot = normals[0] * normals[1]
                if dot > -0.95:
                    if corner_limits is None:
                        corner_limits = _normal_distances(plan)
                    local_amount = fraction * corner_limits[index]
                    shift = (normals[0] + normals[1]) * (local_amount / (1.0 + dot))
                    points.append(tuple(om.MVector(*start) + shift)[:3])
                    continue
        points.append(tuple(a + (b - a) * fraction for a, b in zip(start, end)))
    if len(plan.faces)>len(plan.edge_ids):
        # The two outer spokes define the new junction independently of
        # how densely the interior of the fan was triangulated.
        for indices in _fan_groups(plan).values():
            a,b=points[indices[0]],points[indices[-1]]
            center=tuple((x+y)*.5 for x,y in zip(a,b))
            for i in indices:points[i]=center
    return tuple(points), actual


def _new_vertex_on_rail(fn: om.MFnMesh, start: int, end: int,
                        original_vertex_count: int) -> int:
    """Find the newly inserted vertex by connectivity, independent of IDs."""
    iterator = om.MItMeshVertex(fn.dagPath())
    iterator.setIndex(start)
    near_start = set(iterator.getConnectedVertices())
    iterator.setIndex(end)
    near_end = set(iterator.getConnectedVertices())
    # A triangle's third vertex also neighbors both rail endpoints, even when
    # that triangle is on the opposite side of the cut. polySplit preserves
    # existing vertex IDs and appends its insertions; only these are candidates.
    candidates = {vertex for vertex in near_start & near_end
                  if vertex >= original_vertex_count}
    if len(candidates) != 1:
        raise SlideError("Не удалось определить новую вершину после разреза.")
    return next(iter(candidates))


def _insert_points(plan: Plan, fractions: tuple[float, ...]):
    fn = _mesh_fn(plan.mesh)
    insert_points = []
    inverse = fn.dagPath().inclusiveMatrixInverse()
    for index, (edge_id, vertex, fraction) in enumerate(zip(plan.rails, plan.vertices, fractions)):
        if edge_id >= 0:
            a, b = fn.getEdgeVertices(edge_id)
            insert_points.append((edge_id, fraction if a == vertex else 1.0 - fraction))
        else:
            start, end = plan.starts[index], plan.ends[index]
            world = om.MPoint(*(a + (b - a) * fraction for a, b in zip(start, end)))
            local = world * inverse
            insert_points.append((plan.guide_faces[index], local.x, local.y, local.z))
    if plan.cyclic:
        if plan.rails[0] < 0:
            first_edge = next(i for i, rail in enumerate(plan.rails) if rail >= 0)
            insert_points = insert_points[first_edge:] + insert_points[:first_edge]
        insert_points.append(insert_points[0])
    return insert_points


def _face_inset(plan: Plan) -> bool:
    return bool(plan.patch_faces)


def _edges_for_pairs(fn, pairs):
    vertex = om.MItMeshVertex(fn.dagPath())
    edges = []
    for first, second in pairs:
        if not (0 <= first < fn.numVertices and 0 <= second < fn.numVertices):
            return None
        vertex.setIndex(first)
        edge = next((edge for edge in vertex.getConnectedEdges()
                     if second in fn.getEdgeVertices(edge)), None)
        if edge is None:
            return None
        edges.append(edge)
    return edges


def _set_edge_smoothness(mesh, edges, smooth, undoable=False):
    fn = _mesh_fn(mesh)
    changed = [edge for edge in dict.fromkeys(edges)
               if 0 <= edge < fn.numEdges and fn.isEdgeSmooth(edge) != smooth]
    if not changed:
        return
    if undoable:
        cmds.polySoftEdge([f'{mesh}.e[{edge}]' for edge in changed],
                          angle=180 if smooth else 0, constructionHistory=True)
    else:
        fn.setEdgeSmoothings(changed, [smooth] * len(changed))


def _soften_new_edges(mesh, edges, undoable=False):
    """Make newly created clone edges smooth without touching older hardness."""
    _set_edge_smoothness(mesh, edges, True, undoable)


def _soften_vertex_edges(mesh, first_vertex, undoable=False):
    """Soften every edge touching vertices created by the operation."""
    fn = _mesh_fn(mesh)
    if first_vertex <= 0 or first_vertex >= fn.numVertices:
        return
    vertex = om.MItMeshVertex(fn.dagPath())
    edges = set()
    for index in range(first_vertex, fn.numVertices):
        vertex.setIndex(index)
        edges.update(vertex.getConnectedEdges())
    _soften_new_edges(mesh, edges, undoable)


def _fan_groups(plan):
    groups={}
    for i,v in enumerate(plan.vertices):groups.setdefault(v,[]).append(i)
    for indices in groups.values():
        if plan.cyclic and indices[0]==0 and indices[-1]==len(plan.vertices)-1:
            indices.insert(0,indices.pop())
            while len(indices)>1 and indices[-1]==indices[0]-1:indices.insert(0,indices.pop())
    return {v:indices for v,indices in groups.items() if len(indices)>1}


def _stitch_fans(plan):
    # Only new intersections on spokes from the same original pole are
    # allowed to weld. Never include old vertices or a neighbouring pole.
    groups=_fan_groups(plan)
    fn=_mesh_fn(plan.mesh)
    expected=fn.numVertices
    for pole,indices in groups.items():
        fn=_mesh_fn(plan.mesh)
        it=om.MItMeshVertex(fn.dagPath())
        it.setIndex(pole)
        ids=[v for v in it.getConnectedVertices() if v>=plan.original_vertex_count]
        if len(ids)!=len(indices):raise SlideError("Не удалось определить лучи веера.")
        points=[fn.getPoint(v,om.MSpace.kWorld) for v in ids]
        span=max((x-y).length() for x in points for y in points)
        distance=om.MDistance(span*1.1+_EPS,om.MDistance.kCentimeters).asUnits(om.MDistance.uiUnit())
        cmds.polyMergeVertex([f"{plan.mesh}.vtx[{v}]" for v in ids],distance=distance,
                             worldSpace=True,texture=False,constructionHistory=True)
        expected-=len(ids)-1
        if _mesh_fn(plan.mesh).numVertices!=expected:raise SlideError("Не удалось сшить веер.")
    fn=_mesh_fn(plan.mesh)
    it=om.MItMeshVertex(fn.dagPath())
    result=[]
    for pole in plan.vertices:
        it.setIndex(pole)
        ids=[v for v in it.getConnectedVertices() if v>=plan.original_vertex_count]
        if len(ids)!=1:raise SlideError("Не удалось восстановить сшитый контур.")
        result.append(ids[0])
    return tuple(result)


def _select_connected_chain(plan: Plan, fn: om.MFnMesh, new_vertices: tuple[int, ...]):
    pairs = ((new_vertices[i], new_vertices[(i + 1) % len(new_vertices)])
             for i in range(len(plan.faces)) if new_vertices[i]!=new_vertices[(i+1)%len(new_vertices)])
    new_edges = _edges_for_pairs(fn, pairs)
    if new_edges is None:
        raise SlideError("Новые рёбра не образовали ожидаемую цепочку.")
    cmds.select([f"{plan.mesh}.e[{edge}]" for edge in new_edges], replace=True)
    return tuple(new_edges), new_vertices


def _select_extruded_edges(plan: Plan):
    """Resolve inset vertices from the quads connected to the original rim.

    Extrude may reuse an old interior vertex ID for a new rim vertex and move
    the interior vertex to the end of the array. Vertex counts cannot identify
    the new contour on a triangulated cap. Resolve it at zero offset instead.
    """
    fn = _mesh_fn(plan.mesh)
    vertex_iterator = om.MItMeshVertex(fn.dagPath())
    edge_iterator = om.MItMeshEdge(fn.dagPath())
    polygon = om.MItMeshPolygon(fn.dagPath())
    mapping = {}
    for index, first in enumerate(plan.vertices):
        following = (index + 1) % len(plan.vertices)
        second = plan.vertices[following]
        vertex_iterator.setIndex(first)
        edge = next((candidate for candidate in vertex_iterator.getConnectedEdges()
                     if second in fn.getEdgeVertices(candidate)), None)
        if edge is None:
            raise SlideError("Extrude не сохранил исходное ребро контура.")
        # Extrude can bake the world transform into float vertex coordinates.
        # Compare both ends on the resulting mesh, rather than against the
        # pre-operation snapshot, which retains different rounding.
        starts = tuple(tuple(fn.getPoint(vertex, om.MSpace.kWorld))[:3]
                       for vertex in (first, second))
        edge_iterator.setIndex(edge)
        choices = []
        for face in edge_iterator.getConnectedFaces():
            polygon.setIndex(face)
            vertices = tuple(polygon.getVertices())
            if len(vertices) != 4:
                continue
            new_pair = []
            for source in (first, second):
                position = vertices.index(source)
                opposite = second if source == first else first
                candidates = [vertices[(position + shift) % 4] for shift in (-1, 1)
                              if vertices[(position + shift) % 4] != opposite]
                if len(candidates) != 1:
                    break
                new_pair.append(candidates[0])
            if len(new_pair) != 2:
                continue
            error = sum(math.dist(start, tuple(fn.getPoint(vertex, om.MSpace.kWorld))[:3])
                        for start, vertex in zip(starts, new_pair))
            choices.append((error, -face, tuple(new_pair)))
        if not choices:
            raise SlideError("Не найдена полоса граней нового контура после Extrude.")
        error, _, new_pair = min(choices)
        tolerance = _mesh_position_tolerance(fn, starts, math.dist(*starts))
        if error > 2 * tolerance:
            raise SlideError("Новый контур Extrude не совпадает с исходным при нулевом смещении.")
        for source, inserted in zip((first, second), new_pair):
            if source in mapping and mapping[source] != inserted:
                raise SlideError("Extrude не создал согласованный контур.")
            mapping[source] = inserted
    return _select_connected_chain(plan, fn, tuple(mapping[vertex] for vertex in plan.vertices))


def _select_new_edges(plan: Plan, fractions: tuple[float, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    fn = _mesh_fn(plan.mesh)
    new_vertices: list[int | None] = []
    unused = set(range(plan.original_vertex_count, fn.numVertices))
    rail_counts = {}
    for rail in plan.rails:
        rail_counts[rail] = rail_counts.get(rail, 0) + 1
    for index, (a, b) in enumerate(zip(plan.vertices, plan.targets)):
        if b >= 0 and rail_counts[plan.rails[index]] == 1:
            vertex = _new_vertex_on_rail(fn, a, b, plan.original_vertex_count)
        else:
            vertex = None
        if vertex is not None:
            new_vertices.append(vertex)
            unused.discard(vertex)
        else:
            new_vertices.append(None)
    for index, vertex in enumerate(new_vertices):
        if vertex is None:
            start, end = plan.starts[index], plan.ends[index]
            desired = tuple(a + (b - a) * fractions[index] for a, b in zip(start, end))
            if not unused:
                raise SlideError("Не удалось определить вершину внутри грани.")
            closest = min(unused, key=lambda v: math.dist(
                desired,
                tuple(fn.getPoint(v, om.MSpace.kWorld)[axis] for axis in range(3)),
            ))
            new_vertices[index] = closest
            unused.remove(closest)
    new_vertices = tuple(new_vertices)
    if len(plan.faces)>len(plan.edge_ids):
        new_vertices=_stitch_fans(plan)
        fn=_mesh_fn(plan.mesh)
    return _select_connected_chain(plan, fn, new_vertices)


def _connect_face_corners(plan: Plan, new_vertices: tuple[int, ...]) -> tuple[int, ...] | None:
    """Close the wedge left where a selected chain turns within one face."""
    if not any(face >= 0 for face in plan.guide_faces):
        return None
    for source, inserted, face in zip(plan.vertices, new_vertices, plan.guide_faces):
        if face < 0:
            continue
        cmds.polyConnectComponents(
            f"{plan.mesh}.vtx[{source}]", f"{plan.mesh}.vtx[{inserted}]",
            constructionHistory=True,
        )
    # polyConnectComponents can renumber edges, so resolve the clone chain again.
    return _select_connected_chain(plan, _mesh_fn(plan.mesh), new_vertices)[0]


def _plan_vertex_pairs(plan):
    return tuple((plan.vertices[index], plan.vertices[(index + 1) % len(plan.vertices)])
                 for index in range(len(plan.faces)) if plan.vertices[index]!=plan.vertices[(index+1)%len(plan.vertices)])


def _select_vertex_pairs(mesh, pairs):
    fn = _mesh_fn(mesh)
    ids = _edges_for_pairs(fn, pairs)
    if ids is None:
        raise SlideError("Не удалось найти контур после изменения соседнего участка.")
    cmds.select([f"{mesh}.e[{edge}]" for edge in ids], replace=True)


def _refresh_plan_source(plan):
    """Resolve edge and face indices after another independent contour was cut."""
    from .multiple import _matching_clone_side
    _select_vertex_pairs(plan.mesh, _plan_vertex_pairs(plan))
    return analyze_selection(_matching_clone_side(plan))


def _apply_children(plan, amount, clone, mode, undo):
    _fractions(plan, amount, mode)
    if undo:
        cmds.undoInfo(openChunk=True, chunkName="Clone Slide" if clone else "Slide Edges")
    modified = False
    try:
        pairs = []
        actuals = []
        for child in plan.children:
            _select_vertex_pairs(child.mesh, _plan_vertex_pairs(child))
            from .multiple import _matching_clone_side
            side = _matching_clone_side(child)
            modified = True
            actuals.append(apply(amount, side=side, clone=clone, mode=mode, _undo=False))
            fn = _mesh_fn(plan.mesh)
            _, ids = _selected_edges()
            pairs.extend(tuple(fn.getEdgeVertices(edge)) for edge in ids)
        _select_vertex_pairs(plan.mesh, pairs)
    except Exception:
        if undo:
            cmds.undoInfo(closeChunk=True)
            if modified:
                cmds.undo()
        raise
    else:
        if undo:
            cmds.undoInfo(closeChunk=True)
    return max(actuals)


def apply(
    amount: float,
    *,
    side: int = 0,
    clone: bool = False,
    mode: Literal["relative", "distance", "uniform"] = "relative",
    _undo: bool = True,
) -> float:
    """Perform one undoable operation and return the applied amount.

    Selection may contain separate edge chains on one mesh. ``side`` is stable for a
    given topology, but its visual direction depends on edge and face indexing.
    """
    plan = analyze_selection(side)
    if not clone and len(plan.faces)>len(plan.edge_ids):raise SlideError("На веере доступен только Clone Slide.")
    if plan.children:
        return _apply_children(plan, amount, clone, mode, _undo)
    fractions, actual = _fractions(plan, amount, mode)
    points = None if clone else preview_points(plan, amount, mode)[0]
    inset = clone and _face_inset(plan)
    seed = (0.25,) * len(plan.vertices) if mode == "uniform" or plan.normal_rails else fractions
    insert_points = _insert_points(plan, seed) if clone and not inset else None
    if _undo:
        cmds.undoInfo(openChunk=True, chunkName="Clone Slide" if clone else "Slide Edges")
    modified = False
    hard_segments = None
    if clone:
        from .multiple import _hard_segments, _harden_segments
        hard_segments = _hard_segments(plan.mesh)
    try:
        if clone:
            if inset:
                node = cmds.polyExtrudeFacet(
                    [f"{plan.mesh}.f[{face}]" for face in plan.patch_faces],
                    keepFacesTogether=True, constructionHistory=True,
                    offset=0,
                )[0]
                modified = True
                new_edges, new_vertices = _select_extruded_edges(plan)
                _soften_new_edges(plan.mesh, new_edges, undoable=True)
                if mode == "uniform":
                    cmds.setAttr(node + ".offset", actual)
                else:
                    for vertex, point in zip(new_vertices, preview_points(plan, amount, mode)[0]):
                        cmds.xform(f"{plan.mesh}.vtx[{vertex}]", worldSpace=True, translation=point)
            else:
                cmds.polySplit(plan.mesh, insertpoint=insert_points, constructionHistory=True)
                modified = True
                new_edges, new_vertices = _select_new_edges(plan, seed)
                connected = _connect_face_corners(plan, new_vertices)
                if connected is not None:
                    new_edges = connected
                _soften_new_edges(plan.mesh, new_edges, undoable=True)
            _soften_vertex_edges(plan.mesh, plan.original_vertex_count, undoable=True)
            _harden_segments(plan.mesh, hard_segments, undoable=True)
            if not inset and (mode == "uniform" or plan.normal_rails or len(plan.faces)>len(plan.edge_ids)):
                for vertex, point in zip(new_vertices, preview_points(plan, amount, mode)[0]):
                    cmds.xform(f"{plan.mesh}.vtx[{vertex}]", worldSpace=True, translation=point)
            if len(plan.faces)>len(plan.edge_ids):
                _select_connected_chain(plan,_mesh_fn(plan.mesh),new_vertices)
        else:
            for vertex, point in zip(plan.vertices, points):
                cmds.xform(f"{plan.mesh}.vtx[{vertex}]", worldSpace=True, translation=point)
                modified = True
            cmds.select([f"{plan.mesh}.e[{edge}]" for edge in plan.edge_ids], replace=True)
    except Exception:
        if _undo:
            cmds.undoInfo(closeChunk=True)
            if modified:
                cmds.undo()
        raise
    else:
        if _undo:
            cmds.undoInfo(closeChunk=True)
    return actual


class LiveEdit:
    """Update an edge cut across a gesture, optionally on a disposable preview mesh."""

    def __init__(self, plan: Plan, *, clone: bool,
                 mode: Literal["relative", "distance", "uniform"], preview: bool = False,
                 _undo: bool = True):
        if not clone and len(plan.faces)>len(plan.edge_ids):raise SlideError("На веере доступен только Clone Slide.")
        self.plan = plan
        self.clone = clone
        self.mode = mode
        self.preview = preview
        self._undo = _undo
        self._child_edits = None
        self._open = False
        self._modified = False
        self._new_vertices: tuple[int, ...] | None = None
        self._extrude_node: str | None = None
        self.actual: float | None = None

    def update(self, amount: float) -> float:
        points, actual = preview_points(self.plan, amount, self.mode)
        if not self._open:
            if not self.preview and self._undo:
                cmds.undoInfo(openChunk=True, chunkName="Clone Slide" if self.clone else "Slide Edges")
            self._open = True
        try:
            if self.plan.children:
                building = self._child_edits is None
                if building:
                    self._child_edits = []
                    for child in self.plan.children:
                        child = replace(child, mesh=self.plan.mesh)
                        if self._child_edits:
                            child = _refresh_plan_source(child)
                        live = LiveEdit(child, clone=self.clone, mode=self.mode,
                                        preview=self.preview, _undo=False)
                        self._child_edits.append(live)
                        self._modified = True
                        live.update(amount)
                else:
                    for child, live in zip(self.plan.children, self._child_edits):
                        if len(child.faces)>len(child.edge_ids):
                            live.plan=replace(live.plan,starts=child.starts,ends=child.ends)
                            live.update(amount)
                            continue
                        guides = dict(zip(child.vertices, zip(child.starts, child.ends)))
                        live.plan = replace(live.plan,
                                            starts=tuple(guides[v][0] for v in live.plan.vertices),
                                            ends=tuple(guides[v][1] for v in live.plan.vertices))
                        live.update(amount)
                self._new_vertices = tuple(v for live in self._child_edits
                                           for v in live._new_vertices) if self.clone else None
                pairs = []
                for live in self._child_edits:
                    vertices = live._new_vertices if self.clone else live.plan.vertices
                    pairs.extend((vertices[i], vertices[(i + 1) % len(vertices)])
                                 for i in range(len(live.plan.faces)) if vertices[i]!=vertices[(i+1)%len(vertices)])
                if building:
                    _select_vertex_pairs(self.plan.mesh, pairs)
                self.actual = max(live.actual for live in self._child_edits)
                return self.actual
            if self.clone and self._new_vertices is None:
                # Insert at a safe position before moving the new vertices to
                # the cursor value. A tiny first drag can otherwise snap the
                # polySplit points back onto the original vertices.
                from .multiple import _hard_segments, _harden_segments
                hard_segments = _hard_segments(self.plan.mesh)
                undoable = not self.preview
                if _face_inset(self.plan):
                    self._extrude_node = cmds.polyExtrudeFacet(
                        [f"{self.plan.mesh}.f[{face}]" for face in self.plan.patch_faces],
                        keepFacesTogether=True, constructionHistory=True, offset=0,
                    )[0]
                    self._modified = True
                    new_edges, self._new_vertices = _select_extruded_edges(self.plan)
                    _soften_new_edges(self.plan.mesh, new_edges, undoable)
                else:
                    seed = (0.25,) * len(self.plan.vertices)
                    cmds.polySplit(
                        self.plan.mesh,
                        insertpoint=_insert_points(self.plan, seed),
                        constructionHistory=True,
                    )
                    self._modified = True
                    new_edges, self._new_vertices = _select_new_edges(self.plan, seed)
                    connected = _connect_face_corners(self.plan, self._new_vertices)
                    if connected is not None:
                        new_edges = connected
                    _soften_new_edges(self.plan.mesh, new_edges, undoable)
                _soften_vertex_edges(self.plan.mesh, self.plan.original_vertex_count, undoable)
                _harden_segments(self.plan.mesh, hard_segments, undoable)
                if len(self.plan.faces)>len(self.plan.edge_ids):
                    _select_connected_chain(self.plan,_mesh_fn(self.plan.mesh),self._new_vertices)
            if self._extrude_node and self.mode == "uniform":
                cmds.setAttr(self._extrude_node + ".offset", actual)
                self._modified = True
            else:
                vertices = self._new_vertices if self.clone else self.plan.vertices
                if self.preview:
                    fn = _mesh_fn(self.plan.mesh)
                    positions = fn.getPoints(om.MSpace.kWorld)
                    for vertex, point in zip(vertices, points):
                        positions[vertex] = om.MPoint(*point)
                    fn.setPoints(positions, om.MSpace.kWorld)
                    fn.updateSurface()
                else:
                    for vertex, point in zip(vertices, points):
                        cmds.xform(f"{self.plan.mesh}.vtx[{vertex}]", worldSpace=True, translation=point)
                self._modified = True
            self.actual = actual
            return actual
        except Exception:
            self.cancel()
            raise

    def finish(self) -> float | None:
        if self._open:
            if self._child_edits:
                for live in self._child_edits:
                    live.finish()
            if not self.preview and self._undo:
                cmds.undoInfo(closeChunk=True)
            self._open = False
        return self.actual

    def cancel(self) -> None:
        rollback_failed = False
        if self._open:
            if not self.preview and self._undo:
                cmds.undoInfo(closeChunk=True)
            self._open = False
            if self._modified and not self.preview and self._undo:
                cmds.undo()
                rollback_failed = (self.clone and
                                   _mesh_fn(self.plan.mesh).numVertices != self.plan.original_vertex_count)
        if self._child_edits:
            for live in self._child_edits:
                live.cancel()
        self._child_edits = None
        self._modified = False
        self._new_vertices = None
        self._extrude_node = None
        self.actual = None
        if rollback_failed:
            raise SlideError("Не удалось отменить предыдущий контур. Выполните Undo перед новым жестом.")
