"""Editable surface guides and polygon generation for Retop Strokes."""

from collections import defaultdict
from dataclasses import dataclass, replace
from math import atan2, ceil

import numpy as np
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtCore

from model_pack_draft.core import intersect_plane, path_for, ui_distance
from model_pack_linear_shift.overlay import Projection
from model_pack_nonplanar_hp import world_surface


def xyz(point):
    return tuple(point)[:3]


def distances(points):
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def resample(points, positions, arc=None):
    arc = distances(points) if arc is None else arc
    return np.column_stack([np.interp(positions, arc, axis) for axis in points.T])


def controls_for(points, closed, count):
    arc = distances(points)
    return resample(points, np.linspace(0, arc[-1], count, endpoint=not closed), arc)


def spline(controls, closed, project, resolution=5):
    """Interpolate control points with a cubic and keep the result on its HP."""
    points = []
    count = len(controls)
    for i in range(count if closed else count - 1):
        a = controls[(i-1) % count if closed else max(0, i-1)]
        b, c = controls[i], controls[(i+1) % count]
        d = controls[(i+2) % count if closed else min(count-1, i+2)]
        points.append(b)
        for t in np.arange(1, resolution) / resolution:
            trial = b + .5 * t * ((c-a) + t * ((2*a-5*b+4*c-d) + t * (3*(b-c)+d-a)))
            points.append(project(trial))
    points.append(controls[0] if closed else controls[-1])
    return np.asarray(points)


@dataclass(frozen=True)
class LPAnchor:
    mesh: str
    vertex: int
    topology: tuple


@dataclass(frozen=True)
class Guide:
    source: str
    controls: np.ndarray
    points: np.ndarray
    closed: bool = False
    anchors: tuple = (None, None)


def mesh_topology(mesh):
    return mesh.numVertices, mesh.numEdges, mesh.numPolygons


class LPBorder:
    def __init__(self, path):
        self.mesh = mesh = om.MFnMesh(path)
        self.identity = om.MFnDependencyNode(path.node()).uuid().asString()
        self.topology = mesh_topology(mesh)
        self.points = mesh.getPoints(om.MSpace.kWorld)
        self.neighbors = defaultdict(list)
        self.edges = {}
        it = om.MItMeshEdge(path)
        while not it.isDone():
            if it.onBoundary():
                a, b = it.vertexId(0), it.vertexId(1)
                self.neighbors[a].append(b)
                self.neighbors[b].append(a)
                face = it.getConnectedFaces()[0]
                vertices = list(mesh.getPolygonVertices(face))
                if vertices[(vertices.index(a)+1) % len(vertices)] == b:
                    a, b = b, a
                self.edges[frozenset((a, b))] = a, b, face
            it.next()

    def resolve(self, anchor, point):
        if anchor.mesh != self.identity or anchor.vertex not in self.neighbors:
            raise ValueError("Конец штриха привязан к другой сетке или вершина LP удалена. Перепривяжите конец.")
        world = np.array(xyz(self.points[anchor.vertex]))
        if anchor.topology != self.topology and np.linalg.norm(point-world) > 1e-5:
            raise ValueError("Топология LP изменилась. Перепривяжите конец штриха к вершине.")
        return world

    def connecting_edges(self, anchors, max_length):
        """Walk boundary arcs between stroke anchors without filling unrelated holes."""
        for start in anchors:
            for other in self.neighbors[start]:
                a, b = start, other
                chain, length = [], 0.
                while True:
                    length += (self.points[a]-self.points[b]).length()
                    if length > max_length:
                        break
                    chain.append(self.edges[frozenset((a, b))])
                    if b in anchors:
                        if start < b:
                            yield from chain
                        break
                    adjacent = self.neighbors[b]
                    if len(adjacent) != 2:
                        break
                    a, b = b, next(vertex for vertex in adjacent if vertex != a)


def section_curves(points, triangles, origin, normal, tolerance):
    """Intersect all triangles with a plane, including surfaces behind the first hit."""
    sides = (points - origin) @ normal
    delta = max(tolerance * 1e-3, 1e-12)
    # Break ties consistently at vertices and coplanar faces.
    sides[np.abs(sides) < delta] = delta
    triangle_sides = sides[triangles]
    keep = (triangle_sides.min(axis=1) < 0) & (triangle_sides.max(axis=1) > 0)
    triangles = triangles[keep]
    next_vertices = np.roll(triangles, -1, axis=1)
    a, b = sides[triangles], sides[next_vertices]
    crossing = (a < 0) != (b < 0)
    starts, ends = triangles[crossing], next_vertices[crossing]
    # Shared triangle edges use the same key; per-component walks preserve all loops.
    keys, inverse = np.unique(np.sort(np.column_stack((starts, ends)), axis=1),
                              axis=0, return_inverse=True)
    p, q = keys.T
    phase = (sides[p] / (sides[p] - sides[q]))[:, None]
    samples = points[p] + (points[q] - points[p]) * phase
    edges = [tuple(pair) for pair in inverse.reshape(-1, 2)]
    neighbors = defaultdict(list)
    for i, (start, end) in enumerate(edges):
        neighbors[start].append((end, i))
        neighbors[end].append((start, i))

    def trace(start, next_vertex, edge):
        chain = [start, next_vertex]
        used.add(edge)
        while chain[-1] != start and len(neighbors[chain[-1]]) == 2:
            outgoing = [(other, i) for other, i in neighbors[chain[-1]] if i not in used]
            if not outgoing:
                break
            node, edge = outgoing[0]
            chain.append(node)
            used.add(edge)
        return samples[chain], chain[-1] == start

    used = set()
    for start, adjacent in neighbors.items():
        if len(adjacent) != 2:
            for other, edge in adjacent:
                if edge not in used:
                    yield trace(start, other, edge)
    for i, (start, end) in enumerate(edges):
        if i not in used:
            yield trace(start, end, i)


def crossings(a, b, tolerance):
    """Return pairs of arclengths at close crossings in 3D."""
    arc_a, arc_b = distances(a), distances(b)
    b0, b1 = b[:-1], b[1:]
    lower, upper = np.minimum(b0, b1), np.maximum(b0, b1)
    results = []
    for i, (a0, a1) in enumerate(zip(a, a[1:])):
        available = ((lower <= np.maximum(a0, a1) + tolerance) &
                     (upper >= np.minimum(a0, a1) - tolerance)).all(axis=1)
        indices = np.flatnonzero(available)
        if not len(indices):
            continue
        u, v = a1-a0, b1[indices]-b0[indices]
        w = a0-b0[indices]
        uu, uv, vv, uw, vw = u @ u, v @ u, np.einsum("ij,ij->i", v, v), w @ u, np.einsum("ij,ij->i", v, w)
        determinant = uu * vv - uv ** 2
        usable = (uu > 0.) & (determinant > uu * vv * .012)
        for k in np.flatnonzero(usable):
            j = indices[k]
            s = np.clip((uv[k]*vw[k]-vv[k]*uw[k]) / determinant[k], 0, 1)
            t = np.clip((vw[k]+uv[k]*s) / vv[k], 0, 1)
            s = np.clip((uv[k]*t-uw[k]) / uu, 0, 1)
            pa, pb = a0 + u*s, b0[j] + v[k]*t
            distance = np.linalg.norm(pa-pb)
            if distance <= tolerance:
                results.append((arc_a[i] + s*(arc_a[i+1]-arc_a[i]),
                                arc_b[j] + t*(arc_b[j+1]-arc_b[j]), (pa+pb)*.5, distance))
    selected = []
    for s, t, point, distance in sorted(results, key=lambda item: item[3]):
        if not any(np.linalg.norm(point-candidate[2]) <= 2*tolerance for candidate in selected):
            selected.append((s, t, point))
    return selected


def orient(face, points, normal):
    vertices = np.asarray([points[i] for i in face])
    area = np.cross(vertices - vertices[0], np.roll(vertices, -1, axis=0) - vertices[0]).sum(axis=0)
    return float(area @ normal)


def outline_knots(points, tolerance):
    """Keep distinct bends when one anchored stroke closes against an LP border."""
    pending = [(0, len(points)-1)]
    while pending:
        start, end = pending.pop()
        if end-start <= 1:
            continue
        direction = points[end]-points[start]
        offset = points[start+1:end]-points[start]
        square = direction @ direction
        if square > 0.:
            offset = offset - np.clip((offset @ direction) / square, 0, 1)[:, None]*direction
        errors = np.linalg.norm(offset, axis=1)
        i = int(np.argmax(errors))
        if errors[i] > tolerance:
            vertex = start+1+i
            yield vertex
            pending.extend(((start, vertex), (vertex, end)))


def rings(loops, anchors, count, normal_at):
    rows = []
    for guide, (phase, _) in sorted(zip(loops, anchors), key=lambda row: row[1][1]):
        arc = distances(guide.points)
        length = arc[-1]
        row = resample(guide.points, (phase + np.arange(count)*length/count) % length, arc)
        if rows and np.linalg.norm(row - rows[-1]) > np.linalg.norm(row[np.r_[0, count-1:0:-1]] - rows[-1]):
            row = row[np.r_[0, count-1:0:-1]]
        rows.append(row)
    vertices = np.concatenate(rows)
    faces = []
    for row in range(len(rows)-1):
        for j in range(count):
            a, b = row*count+j, row*count+(j+1) % count
            face = (a, b, b+count, a+count)
            if orient(face, vertices, normal_at(vertices[a])) < 0:
                face = face[::-1]
            faces.append(face)
    return vertices, faces


def network(guides, tolerance, project, normal_at, ring_segments, border=None, span=0.):
    hits = [[] for _ in guides]
    guide_links = defaultdict(list)
    points = []
    bound_nodes = {}

    def boundary_node(vertex):
        if vertex not in bound_nodes:
            bound_nodes[vertex] = len(points)
            points.append(np.asarray(xyz(border.points[vertex])))
        return bound_nodes[vertex]

    for i, guide in enumerate(guides):
        for side, anchor in zip((0, -1), guide.anchors):
            if anchor is not None:
                phase = 0. if side == 0 else distances(guide.points)[-1]
                hits[i].append((phase, boundary_node(anchor.vertex)))
    for i, guide in enumerate(guides):
        for j, other in enumerate(guides[:i]):
            for s, t, point in crossings(guide.points, other.points, tolerance):
                node = next((k for k, position in enumerate(points)
                             if np.linalg.norm(point-position) <= tolerance), len(points))
                if node == len(points):
                    points.append(project(point))
                hits[i].append((s, node))
                hits[j].append((t, node))
                guide_links[i].append((j, s, t))
                guide_links[j].append((i, t, s))
    for guide, positions in zip(guides, hits):
        if len(positions) == 2 and all(guide.anchors) and positions[0][1] != positions[1][1]:
            arc = distances(guide.points)
            for index in outline_knots(guide.points, max(tolerance*2, arc[-1]*.025)):
                positions.append((arc[index], len(points)))
                points.append(guide.points[index])
    # One longitudinal guide can turn spaced cross-sections into a tube.
    # Unrelated guides on the same HP can still contribute separate patches.
    tube_guides, tubes = set(), []
    for i, guide in enumerate(guides):
        links = guide_links[i]
        if (not guide.closed and len(links) >= 2
                and all(guides[j].closed and len(guide_links[j]) == 1 for j, _, _ in links)):
            tube_guides.update([i, *(j for j, _, _ in links)])
            tubes.append(rings([guides[j] for j, _, _ in links], [(t, s) for _, s, t in links],
                               ring_segments, normal_at))

    adjacency = defaultdict(dict)
    border_edges = {}
    for index, (guide, positions) in enumerate(zip(guides, hits)):
        if index in tube_guides:
            continue
        by_node = {}
        for phase, node in sorted(positions):
            by_node.setdefault(node, phase)
        ordered = [(phase, node) for node, phase in by_node.items()]
        if len(ordered) < 2:
            continue
        arc = distances(guide.points)
        pairs = list(zip(ordered, ordered[1:]))
        if guide.closed and len(ordered) > 2:
            pairs.append((ordered[-1], (ordered[0][0]+arc[-1], ordered[0][1])))
        for (start, a), (end, b) in pairs:
            # Use spline tangents for the cyclic order around junctions.
            inset = min((end-start)*.25, max(2*tolerance, arc[-1]*.015))
            samples = resample(guide.points, [(start+inset) % arc[-1],
                                              (end-inset) % arc[-1]], arc)
            adjacency[a][b] = samples[0] - points[a]
            adjacency[b][a] = samples[1] - points[b]
    if len(bound_nodes) >= 2:
        for first, last, face in border.connecting_edges(set(bound_nodes), span*4):
            a, b = boundary_node(first), boundary_node(last)
            adjacency[a].setdefault(b, points[b] - points[a])
            adjacency[b].setdefault(a, points[a] - points[b])
            border_edges[frozenset((a, b))] = a, b, face

    normals, order = {}, {}
    for node, neighbors in adjacency.items():
        n = normals[node] = normal_at(points[node])
        axis = np.eye(3)[np.argmin(np.abs(n))]
        tangent = np.cross(n, axis)
        bitangent = np.cross(n, tangent)
        order[node] = sorted(neighbors, key=lambda other: atan2(neighbors[other] @ bitangent,
                                                                neighbors[other] @ tangent))

    def can_use_border(face):
        has_stroke = False
        for a, b in zip(face, face[1:] + face[:1]):
            border_edge = border_edges.get(frozenset((a, b)))
            if border_edge is None:
                has_stroke = True
                continue
            first, _, lp_face = border_edge
            normal = border.mesh.getPolygonNormal(lp_face, om.MSpace.kWorld)
            agrees = np.dot(xyz(normal), normals[a]) >= 0
            if (a == first) != agrees:
                return False
        return has_stroke

    faces, used = [], set()
    for a, neighbors in order.items():
        for b in neighbors:
            edge = start = (a, b)
            face = []
            while edge not in used:
                used.add(edge)
                u, v = edge
                face.append(u)
                cycle = order[v]
                edge = v, cycle[(cycle.index(u)-1) % len(cycle)]
            if (edge == start and len(face) >= 3 and len(face) == len(set(face))
                    and orient(face, points, sum(normals[i] for i in face)) > tolerance**2
                    and can_use_border(face)):
                faces.append(tuple(face))
    used_points = sorted({index for face in faces for index in face})
    remap = {index: new for new, index in enumerate(used_points)}
    bindings = {remap[node]: vertex for vertex, node in bound_nodes.items() if node in remap}
    points = [points[index] for index in used_points]
    faces = [tuple(remap[index] for index in face) for face in faces]
    for vertices, polygons in tubes:
        faces.extend(tuple(index + len(points) for index in face) for face in polygons)
        points.extend(vertices)
    return points, faces, bindings


def camera_section(start_ray, end_ray):
    origin, first = start_ray
    other, last = end_ray
    normal = first ^ last
    if normal.length() < 1e-8:
        normal = first ^ (other-origin)
    if normal.length() < 1e-8:
        return None
    return np.array(xyz(origin)), np.array(xyz(normal.normal()))


def guide_controls(points, closed, density):
    segments = min(512, ceil(distances(points)[-1] / max(density, 1e-8)))
    return controls_for(points, closed, max(4 if closed else 2, segments + int(not closed)))


class StrokePicker:
    """Reuse Maya's mesh intersection accelerator and return just the hit position."""

    def __init__(self, paths):
        self.paths = tuple(paths)
        params = om.MFnMesh.autoUniformGridParams()
        self.meshes = [(path, om.MFnMesh(path), params) for path in self.paths if path.isValid()]

    def hit(self, viewport, cursor):
        origin, direction = viewport.view_ray(cursor)
        ray = om.MFloatPoint(origin), om.MFloatVector(direction)
        best, distance = None, 1e10
        for path, mesh, params in self.meshes:
            if not path.isValid() or not path.isVisible():
                continue
            hit = mesh.closestIntersection(*ray, om.MSpace.kWorld, distance, False, accelParams=params)
            if hit and hit[1] < distance:
                best, distance = (path, xyz(hit[0])), hit[1]
        return best


def handle_samples(guide, handle):
    """Build only the support around a handle, retaining the rest of the curve."""
    arc = distances(guide.points)
    segments = np.diff(guide.points, axis=0)
    delta = guide.controls[handle] - guide.points[:-1]
    sizes = np.einsum("ij,ij->i", segments, segments)
    phase = np.divide(np.einsum("ij,ij->i", delta, segments), sizes,
                      out=np.zeros_like(sizes), where=sizes > 0)
    phase = phase.clip(0, 1)
    nearest = np.argmin(np.sum((delta - segments*phase[:, None])**2, axis=1))
    center = arc[nearest] + phase[nearest] * (arc[nearest+1]-arc[nearest])
    length = arc[-1]
    span = length / (len(guide.controls) if guide.closed else len(guide.controls)-1)

    def separation(positions):
        offset = positions-center
        if guide.closed:
            offset = (offset+length*.5) % length - length*.5
        return np.abs(offset)

    local = center + np.linspace(-span, span, 17)
    local = local % length if guide.closed else local.clip(0, length)
    knots = np.unique(np.r_[arc[separation(arc) >= span], local, 0, length])
    ratio = (separation(knots)/span).clip(0, 1)
    weights = (1-ratio)**2 * (1+2*ratio)
    return resample(guide.points, knots, arc), weights


class Draft:
    def __init__(self, *, join_guides=True, snap_guides=True):
        self.guides = []
        self.selected = None
        self.drag = None
        self.undo = []
        self.picker = None
        self.anchor = None
        self.join_guides = join_guides
        self.snap_guides = snap_guides

    def cancel_drag(self):
        if self.drag is not None and self.drag["kind"] == "handle":
            index = self.drag["guide"]
            self.guides[index] = self.drag["original"]
        self.drag = None

    def checkpoint(self):
        self.undo.append((self.guides[:], self.selected))
        del self.undo[:-40]

    def remove_selected(self):
        if self.selected is not None:
            self.cancel_drag()
            self.checkpoint()
            self.guides.pop(self.selected)
            self.selected = None

    def undo_last(self):
        if self.drag is not None:
            self.cancel_drag()
        elif self.anchor is not None:
            self.anchor = None
        elif self.undo:
            self.guides, self.selected = self.undo.pop()

    def clear(self):
        self.guides.clear()
        self.undo.clear()
        self.drag = self.selected = None
        self.anchor = None

    def update_density(self, density):
        if self.drag is not None or not self.guides:
            return
        self.checkpoint()
        self.guides = [replace(guide, controls=guide_controls(guide.points, guide.closed, density))
                       for guide in self.guides]

    def smooth(self, references, cache=None):
        paths = {path.fullPathName(): path for path in references if path.isValid()}
        surfaces = {}
        changes = {}
        for i, guide in enumerate(self.guides):
            if (self.selected is not None and self.selected != i) or guide.source not in paths:
                continue
            if guide.source not in surfaces:
                path = paths[guide.source]
                surfaces[guide.source] = cache.get(path).surface() if cache is not None else world_surface(path)
            _, intersector = surfaces[guide.source]

            def project(point):
                return np.array(xyz(intersector.getClosestPoint(om.MPoint(*point)).point))

            controls = guide.controls.copy()
            indices = range(len(controls)) if guide.closed else range(1, len(controls)-1)
            for j in indices:
                trial = .6*controls[j] + .2*(guide.controls[j-1]+guide.controls[(j+1) % len(controls)])
                controls[j] = project(trial)
            changes[i] = replace(guide, controls=controls,
                                 points=spline(controls, guide.closed, project))
        if changes:
            self.checkpoint()
            for index, guide in changes.items():
                self.guides[index] = guide

    @staticmethod
    def endpoint_radius(viewport, point):
        screen = viewport.screen(point)
        _, direction = viewport.view_ray(screen)
        origin, adjacent = viewport.view_ray(screen + QtCore.QPointF(7, 0))
        nearby = intersect_plane(origin, adjacent, point, direction)
        return (nearby-point).length() if nearby is not None else 0.

    def snap_endpoint(self, viewport, cursor, point):
        if not self.snap_guides:
            return point, None
        geometry = viewport.visible_border_geometry()
        if not geometry:
            return point, None
        points, edges = geometry
        world = om.MPoint(*point)
        candidates = {vertex for a, b, border in edges if border for vertex in (a, b)}
        radius = self.endpoint_radius(viewport, world) * 1.8
        projection = Projection(viewport.view, viewport.widget.width(), viewport.widget.height())
        cursor = QtCore.QPointF(cursor)
        matches = []
        for vertex in candidates:
            delta = (points[vertex]-world).length()
            if delta > radius:
                continue
            x, y, visible = projection.point(points[vertex])
            if visible:
                distance = QtCore.QLineF(cursor, QtCore.QPointF(x, projection.height-1-y)).length()
                if distance <= 12.:
                    matches.append((distance, delta, vertex))
        if not matches:
            return point, None
        _, _, vertex = min(matches)
        target = viewport.panel.session.target
        mesh = om.MFnMesh(target)
        identity = om.MFnDependencyNode(target.node()).uuid().asString()
        return xyz(points[vertex]), LPAnchor(identity, vertex, mesh_topology(mesh))

    def weld_endpoints(self, viewport, index, sides=(0, -1)):
        guide = self.guides[index]
        if guide.closed or not self.join_guides:
            return
        joined = False
        for side in sides:
            if guide.anchors[side] is not None:
                continue
            endpoint = guide.points[side]
            radius = self.endpoint_radius(viewport, om.MPoint(*endpoint))
            choices = []
            for other, candidate in enumerate(self.guides):
                if other == index or candidate.closed or candidate.source != guide.source:
                    continue
                for end in (0, -1):
                    if candidate.anchors[end] is not None:
                        continue
                    distance = np.linalg.norm(endpoint-candidate.points[end])
                    if distance <= radius:
                        choices.append((distance, other, end))
            if not choices:
                continue
            _, other, end = min(choices)
            candidate = self.guides.pop(other)
            opposite = candidate.points
            if other < index:
                index -= 1
            points = guide.points
            if side == 0:
                prefix = opposite if end == -1 else opposite[::-1]
                points = np.concatenate((prefix, points[1:]))
                anchors = candidate.anchors[-1-end], guide.anchors[-1]
            else:
                suffix = opposite if end == 0 else opposite[::-1]
                points = np.concatenate((points[:-1], suffix))
                anchors = guide.anchors[0], candidate.anchors[-1-end]
            density = viewport.panel.stroke_spacing()
            guide = replace(guide, controls=guide_controls(points, False, density),
                            points=points, anchors=anchors)
            self.guides[index] = guide
            joined = True
        if joined:
            self.selected = index
            points = guide.points
            radius = self.endpoint_radius(viewport, om.MPoint(*points[0]))
            area = np.cross(points-points[0], np.roll(points, -1, axis=0)-points[0]).sum(axis=0)
            if (not any(guide.anchors) and len(points) >= 5 and np.linalg.norm(points[0]-points[-1]) <= radius
                    and np.linalg.norm(area) > radius**2):
                points = np.vstack((points[:-1], points[0]))
                self.guides[index] = Guide(guide.source, guide_controls(points, True, density), points, True)

    def add_guides(self, viewport, guides):
        self.checkpoint()
        for guide in guides:
            self.guides.append(guide)
            self.selected = len(self.guides)-1
            self.weld_endpoints(viewport, self.selected)

    @staticmethod
    def point_on_line(point, a, b):
        delta = b-a
        square = QtCore.QPointF.dotProduct(delta, delta)
        if square == 0:
            return (point-a).manhattanLength()
        phase = min(1., max(0., QtCore.QPointF.dotProduct(point-a, delta)/square))
        return QtCore.QLineF(point, a + delta*phase).length()

    def pick(self, viewport, cursor, handles):
        cursor = QtCore.QPointF(cursor)
        candidates = []
        for i, guide in enumerate(self.guides):
            if handles and i != self.selected:
                continue
            samples = guide.controls if handles else guide.points
            points = [viewport.screen(om.MPoint(*p)) for p in samples]
            if handles:
                candidates.extend((QtCore.QLineF(cursor, point).length(), i, k)
                                  for k, point in enumerate(points))
            else:
                candidates.extend((self.point_on_line(cursor, a, b), i, None)
                                  for a, b in zip(points, points[1:]))
        closest = min(candidates, default=None)
        return closest[1:] if closest and closest[0] <= 9 else None

    def start(self, viewport, cursor):
        paths = tuple(viewport.panel.session.references)
        if self.picker is None or self.picker.paths != paths:
            self.picker = StrokePicker(paths)
        if self.anchor is not None:
            viewport.queue_edit(lambda: self.finish_line(viewport, QtCore.QPointF(cursor)))
            return
        handle = self.pick(viewport, cursor, handles=True)
        if handle:
            index, control = handle
            guide = self.guides[index]
            points, weights = handle_samples(guide, control)
            self.drag = {"kind": "handle", "guide": index, "control": control,
                         "original": guide, "points": points, "weights": weights,
                         "start": QtCore.QPointF(cursor)}
            return
        hit = self.picker.hit(viewport, cursor)
        cursor = QtCore.QPointF(cursor)
        if hit is None:
            self.drag = {"kind": "section", "start": cursor, "end": cursor}
        else:
            path, point = hit
            point, binding = self.snap_endpoint(viewport, cursor, point)
            self.drag = {"kind": "surface", "path": path, "points": [point],
                         "start": cursor, "end": cursor, "ended": False, "start_anchor": binding}

    def finish_line(self, viewport, end):
        if self.anchor is None:
            return
        path, point, first = self.anchor
        start = viewport.screen(om.MPoint(*point))
        length = QtCore.QLineF(start, end).length()
        if length < 4:
            return
        # Sample in pixels so perspective and bumps follow the current viewport.
        count = min(512, max(2, round(length / 4) + 1))
        points = []
        for phase in np.linspace(0, 1, count):
            hit = self.picker.hit(viewport, start + (end-start)*float(phase))
            if hit is None or hit[0] != path:
                cmds.warning("Линия должна целиком проходить по выбранной поверхности HP.")
                return
            points.append(hit[1])
        points[0] = point
        points[-1], last = self.snap_endpoint(viewport, end, points[-1])
        points = np.asarray(points)
        if distances(points)[-1] < 1e-10:
            return
        controls = guide_controls(points, False, viewport.panel.stroke_spacing())
        self.add_guides(viewport, [Guide(path.fullPathName(), controls, points, anchors=(first, last))])
        self.anchor = None

    def move(self, viewport, cursor):
        drag = self.drag
        if drag is None:
            return
        cursor = QtCore.QPointF(cursor)
        if drag["kind"] == "section":
            drag["end"] = cursor
        elif drag["kind"] == "surface":
            start = drag["end"]
            length = QtCore.QLineF(start, cursor).length()
            if length < 4 or drag["ended"]:
                return
            steps = min(16, 1 + int(length / 14))
            for step in range(1, steps+1):
                position = start + (cursor-start)*(step/steps)
                hit = self.picker.hit(viewport, position)
                if hit is None or hit[0] != drag["path"]:
                    drag["ended"] = True
                    break
                drag["points"].append(hit[1])
                drag["end"] = position
        else:
            index, handle = drag["guide"], drag["control"]
            guide = self.guides[index]
            if "path" not in drag and QtCore.QLineF(drag["start"], cursor).length() < 4:
                return
            hit = self.picker.hit(viewport, cursor)
            if hit is None or hit[0].fullPathName() != guide.source:
                return
            controls = guide.controls.copy()
            sample = np.asarray(hit[1])
            if np.array_equal(controls[handle], sample):
                return
            controls[handle] = sample
            drag["path"] = hit[0]
            delta = sample - drag["original"].controls[handle]
            points = drag["points"] + drag["weights"][:, None]*delta
            self.guides[index] = replace(guide, controls=controls, points=points)

    def finish(self, viewport):
        drag, self.drag = self.drag, None
        if drag is None:
            return
        kind = drag["kind"]
        if kind == "handle":
            index = drag["guide"]
            edited = self.guides[index]
            if edited is not drag["original"]:
                project, _ = surface(om.MFnMesh(drag["path"]), getattr(viewport, "hp_cache", None))
                points = edited.points.copy()
                for i in np.flatnonzero(drag["weights"] > 0):
                    points[i] = project(points[i])
                if edited.closed:
                    points[-1] = points[0]
                controls = edited.controls.copy()
                anchors = list(edited.anchors)
                end = None
                if not edited.closed and drag["control"] in (0, len(controls)-1):
                    end = 0 if drag["control"] == 0 else -1
                    cursor = viewport.screen(om.MPoint(*points[end]))
                    point, anchors[end] = self.snap_endpoint(viewport, cursor, points[end])
                    controls[end] = points[end] = point
                self.guides[index] = drag["original"]
                self.checkpoint()
                self.guides[index] = replace(edited, controls=controls, points=points, anchors=tuple(anchors))
                if end is not None:
                    self.weld_endpoints(viewport, index, (end,))
            else:
                hit = self.picker.hit(viewport, drag["start"])
                if hit:
                    path, point = hit
                    point, binding = self.snap_endpoint(viewport, drag["start"], point)
                    self.anchor = path, point, binding
            return
        if kind == "section":
            guides = self.section(viewport, drag["start"], drag["end"])
        else:
            if len(drag["points"]) == 1 and not drag["ended"]:
                self.anchor = drag["path"], drag["points"][0], drag["start_anchor"]
                return
            if len(drag["points"]) >= 2:
                drag["points"][-1], drag["end_anchor"] = self.snap_endpoint(
                    viewport, drag["end"], drag["points"][-1])
            guides = self.freehand(drag, viewport.panel.stroke_spacing())
        if guides:
            self.add_guides(viewport, guides)

    @staticmethod
    def freehand(drag, density):
        if len(drag["points"]) < 2:
            return []
        points = np.asarray(drag["points"])
        anchors = drag.get("start_anchor"), drag.get("end_anchor")
        closed = not any(anchors) and len(points) > 5 and QtCore.QLineF(drag["start"], drag["end"]).length() <= 10
        if closed:
            points = np.vstack((points, points[0]))
        if distances(points)[-1] < 1e-10:
            return []
        controls = guide_controls(points, closed, density)
        return [Guide(drag["path"].fullPathName(), controls, points, closed, anchors)]

    def section(self, viewport, start, end):
        line = QtCore.QLineF(start, end)
        if line.length() < 7:
            return []
        plane = camera_section(viewport.view_ray(start), viewport.view_ray(end))
        if plane is None:
            return []
        projection = Projection(viewport.view, viewport.widget.width(), viewport.widget.height())
        height = viewport.widget.height()
        axis = line.p2() - line.p1()
        length_squared = QtCore.QPointF.dotProduct(axis, axis)
        guides = []
        for path in viewport.panel.session.references:
            if not path.isValid() or not path.isVisible():
                continue
            mesh = om.MFnMesh(path)
            vertices = np.asarray([xyz(point) for point in mesh.getPoints(om.MSpace.kWorld)])
            if not len(vertices) or not mesh.numPolygons:
                continue
            _, indices = mesh.getTriangles()
            indices = np.asarray(list(indices), dtype=np.int32).reshape(-1, 3)
            epsilon = max(1e-10, float(np.linalg.norm(np.ptp(vertices, axis=0))) * 1e-6)
            for points, closed in section_curves(vertices, indices, *plane, epsilon):
                projected = [projection.point(om.MPoint(*p)) for p in points]
                phases = [QtCore.QPointF.dotProduct(QtCore.QPointF(x, height-1-y)-start, axis)
                          / length_squared for x, y, visible in projected if visible]
                if phases and min(phases) <= 1 and max(phases) >= 0:
                    anchors = [None, None]
                    if not closed:
                        for side in (0, -1):
                            x, y, visible = projected[side]
                            if visible:
                                points[side], anchors[side] = self.snap_endpoint(
                                    viewport, QtCore.QPointF(x, height-1-y), points[side])
                    controls = guide_controls(points, closed, viewport.panel.stroke_spacing())
                    guides.append(Guide(path.fullPathName(), controls, points, closed, tuple(anchors)))
        if not guides:
            cmds.warning("Протяните красную линию через HP.")
        return guides


def surface(mesh, cache=None):
    if cache is not None:
        tree = cache.get(mesh.dagPath()).tree

        def hit(point):
            return tree.getClosestPoint(om.MPoint(*point))

        return lambda p: np.array(xyz(hit(p).point)), lambda p: np.array(xyz(hit(p).normal))

    def project(point):
        return np.array(xyz(mesh.getClosestPoint(om.MPoint(*point), om.MSpace.kWorld)[0]))

    def normal(point):
        _, direction, _ = mesh.getClosestPointAndNormal(om.MPoint(*point), om.MSpace.kWorld)
        return np.array(xyz(direction))

    return project, normal


def draft_mesh(guides, references, ring_segments, target=None, cache=None):
    vertices, faces, bindings = [], [], {}
    anchored = any(any(guide.anchors) for guide in guides)
    if anchored and target is None:
        raise ValueError("Назначьте LP, к которой привязаны штрихи.")
    border = LPBorder(target) if anchored else None
    for path in references:
        group = [guide for guide in guides if guide.source == path.fullPathName()]
        if not group or (len(group) == 1 and sum(anchor is not None for anchor in group[0].anchors) < 2):
            continue
        for i, guide in enumerate(group):
            if any(guide.anchors):
                points = guide.points.copy()
                for side, anchor in zip((0, -1), guide.anchors):
                    if anchor is not None:
                        points[side] = border.resolve(anchor, points[side])
                group[i] = replace(guide, points=points)
        scale = np.linalg.norm(np.ptp(np.concatenate([guide.points for guide in group]), axis=0))
        project, normal = surface(om.MFnMesh(path), cache)
        points, polygons, mapped = network(group, max(1e-8, scale * .0035), project, normal,
                                           ring_segments, border, scale)
        faces.extend(tuple(i+len(vertices) for i in face) for face in polygons)
        bindings.update((index+len(vertices), vertex) for index, vertex in mapped.items())
        vertices.extend(points)
    return vertices, faces, bindings


def append_faces(target, points, faces, bindings=None):
    """Create connected faces with Maya's native undoable polygon commands."""
    mapped = dict(bindings or {})
    if mapped:
        check_stitch(target, faces, mapped)
    world_to_object = target.inclusiveMatrixInverse() if target is not None else om.MMatrix()

    def coords(index):
        point = om.MPoint(*points[index]) * world_to_object
        return tuple(ui_distance(value) for value in xyz(point))

    for face in faces:
        indices = [index for index in face if index not in mapped]
        if target is None:
            transform = cmds.polyCreateFacet(point=[coords(index) for index in face],
                                             constructionHistory=False, name="LP_new")[0]
            target = path_for(cmds.listRelatives(transform, shapes=True, fullPath=True)[0])
            mapped.update(zip(face, range(len(face))))
            continue
        mesh = om.MFnMesh(target)
        before_vertices, before_faces = mesh.numVertices, mesh.numPolygons
        values = [(mapped[index],) if index in mapped else coords(index) for index in face]
        cmds.select(target.fullPathName(), replace=True)
        cmds.polyAppendVertex(append=values, constructionHistory=False)
        mesh = om.MFnMesh(target)
        if (mesh.numPolygons != before_faces + 1 or mesh.numVertices != before_vertices + len(indices)):
            raise RuntimeError("Maya не удалось добавить грань из штрихов.")
        new_ids = set(mesh.getPolygonVertices(before_faces)) - set(mapped.values())
        for index in indices:
            vertex = min(new_ids, key=lambda vid: np.linalg.norm(
                np.asarray(xyz(mesh.getPoint(vid, om.MSpace.kWorld))) - points[index]))
            mapped[index] = vertex
            new_ids.remove(vertex)
    return target


def check_stitch(target, faces, bindings):
    """Protect the existing LP from a third face or a loose vertex-only weld."""
    touched = set(bindings.values())
    counts = {}
    iterator = om.MItMeshEdge(target)
    while not iterator.isDone():
        a, b = iterator.vertexId(0), iterator.vertexId(1)
        if a in touched and b in touched:
            counts[frozenset((a, b))] = len(iterator.getConnectedFaces())
        iterator.next()
    stitched = set()
    added = defaultdict(int)
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            if a not in bindings or b not in bindings:
                continue
            edge = frozenset((bindings[a], bindings[b]))
            added[edge] += 1
            if counts.get(edge, 0) + added[edge] > 2:
                raise ValueError("Штрихи накладывают новую грань на занятое ребро LP.")
            if counts.get(edge) == 1:
                stitched.update(edge)
    if touched - stitched:
        raise ValueError("Соедините штрихи с LP вдоль открытого ребра.")
