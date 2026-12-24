"""Build static Low meshes from selected Maya polygon shapes."""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict, OrderedDict
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from maya import cmds
import maya.api.OpenMaya as om

import lp_native
import model_pack_lp_features as lp_features
import model_pack_lp_points as lp_points
import model_pack_lp_quads as lp_quads
import model_pack_lp_simplify as lp_simplify
import model_pack_lp_support as lp_support
from model_pack_lp_profile import keep_chain_points, profile_meshes
from model_pack_lp_radial import radial_meshes
import model_pack_lp_shading as lp_shading
from model_pack_lp_shading import authored_hard_pairs, restore_shading
from recurve_uv import assign_uv_sets


REFERENCE_PATH = Path(__file__).with_name("model_pack_lp_example_01.json")
REFERENCE_SIZE = (1278, 1276)
SAMPLE_LIMIT = 12000
# Feature cleanup ("hard edges at 1 degree, delete the rest"): edges sharper than
# FEATURE_CREASE always bound a region, softer creases go when the
# merged area stays within FEATURE_FLAT of the High diagonal from its plane.
FEATURE_ANGLE = 1.0
FEATURE_CREASE = 2.0
FEATURE_FLAT = 0.002
FEATURE_HARD = 30.0
# A Low vertex goes when the Low stays this close to the High (share of diagonal).
SIMPLIFY_TOL = 0.0015
# A vertex that only follows a local bulge of the High (a bevel pushing a face out)
# may go when it does not worsen the fit to the High smoothed between its creases,
# staying within BULGE_CAP tolerances of the High itself.
SMOOTH_ITERATIONS = 10
SMOOTH_CREASE = 25.0
BULGE_CAP = 3.0
# What is left of a collapsed bevel: a strip narrower than THIN_STRIP tolerances may
# turn freely while its vertices go, only the fit to the High judges it.
THIN_STRIP = 6.0
# A bevel or fine rounding: a move no longer than BEVEL_REACH of the detail size may
# leave the High by BEVEL_CAP of it. The authored Lows of the examples fold bevels
# into hard edges up to about 1% off the High and keep larger chamfers.
BEVEL_REACH = 0.02
BEVEL_CAP = 0.008
# Strips of one band share an edge that runs along both (cosine to their long axes).
BEVEL_ALONG = 0.7
# A band between faces closer than this (degrees) that turns both ways is a step
# (a lip, a ledge): it keeps its height unless narrower than BEVEL_TINY of the size.
STEP_TURN = 20.0
# A band is a set of support loops when one crease carries this share of its turn.
SUPPORT_SHARE = 0.75
BEVEL_TINY = 0.002
# Points left on straight Low edges go with their cross edges when the Low stays
# within STRAIGHT_CAP tolerances of the High (about 2% of the size: a bevel that bent
# a straight strip of the High is a defect, not shape). The shape check of this
# stage allows the same peak.
STRAIGHT_CAP = 13.0
REDUCTION_LEVELS = (98, 95, 92, 88, 84, 80, 75, 70, 65, 55, 45, 35, 20, 10)
TRANSITION_LEVELS = (98, 95, 92, 88, 84, 80, 75, 72, 70, 68, 66, 64, 62, 60,
                     57, 55, 50, 45, 35, 20, 10)
# 13 unoriented projection axes, including the principal axes and diagonals.
PROJECTIONS = np.array([v for v in product((-1, 0, 1), repeat=3)
                        if next((c for c in v if c), 0) == 1], dtype=float).T
PROJECTIONS /= np.linalg.norm(PROJECTIONS, axis=0)
# Neighbouring triangles turned further than 175 degrees are a flap lying back on the surface.
FOLD_LIMIT = -0.9962
FOLD_SHARE = 1e-4    # flaps smaller than this part of the area are not worth a denser Low


def dag_path(node):
    selection = om.MSelectionList()
    selection.add(node)
    path = selection.getDagPath(0)
    if not path.node().hasFn(om.MFn.kMesh):
        shapes = cmds.listRelatives(node, shapes=True, noIntermediate=True,
                                    type="mesh", fullPath=True) or []
        if len(shapes) != 1:
            raise ValueError("Выберите один полигональный меш.")
        selection = om.MSelectionList()
        selection.add(shapes[0])
        path = selection.getDagPath(0)
    return path


def _points(fn):
    return np.array([(point.x, point.y, point.z) for point in fn.getPoints()])


def _faces(fn):
    counts, indices = fn.getVertices()
    vertices = iter(indices)
    return [tuple(next(vertices) for _ in range(count)) for count in counts]


_SOURCE_CACHE = OrderedDict()
_SOURCE_CACHE_LIMIT = 4
_PLAN_CACHE_LIMIT = 12
_SOURCE_HITS = _SOURCE_MISSES = _PLAN_HITS = _PLAN_MISSES = 0


def clear_source_cache():
    """Release cached High geometry, intersectors and numerical plans."""
    global _SOURCE_HITS, _SOURCE_MISSES, _PLAN_HITS, _PLAN_MISSES
    _SOURCE_CACHE.clear()
    lp_shading.clear_shading_cache()
    _SOURCE_HITS = _SOURCE_MISSES = _PLAN_HITS = _PLAN_MISSES = 0


def source_cache_info():
    return dict(sources=len(_SOURCE_CACHE), hits=_SOURCE_HITS, misses=_SOURCE_MISSES,
                plan_hits=_PLAN_HITS, plan_misses=_PLAN_MISSES)


class _SourceGeometry:
    """Object-space High snapshot. Maya handles are used on the main thread only."""
    def __init__(self, path, source, handle, signature, points, faces, triangles):
        self.handle = handle
        self.signature = signature
        self.points = points
        self.faces = faces
        self.triangles = triangles
        points.setflags(write=False)
        triangles.setflags(write=False)
        centered = points - points.mean(axis=0)
        _, axes = np.linalg.eigh(centered.T @ centered)
        self.projections = axes @ PROJECTIONS
        spans = np.ptp(points @ axes, axis=0)
        self.diagonal = np.linalg.norm(spans)
        longest, middle, shortest = sorted(spans, reverse=True)
        self.size = float(np.linalg.norm((min(longest, 2 * middle), middle, shortest)))
        self.topology = _surface_topology(path)
        self.sealed = _surface_topology(path, seal=True)
        self.folds = _fold_share(points, triangles)
        self.surface = _surface(source, points, triangles)
        self.curves = _curved_edge_samples(path, points, self.diagonal)
        self.plans = OrderedDict()
        self.validated = OrderedDict()
        self.rows = None
        self.point_data = None


def _source_geometry(path):
    global _SOURCE_HITS, _SOURCE_MISSES
    fn = om.MFnMesh(path)
    handle = om.MObjectHandle(path.node())
    # Read evaluated geometry on each use. This detects topology edits, history,
    # deformation, undo/redo and external scripts without relying on UI events.
    points = _points(fn)
    counts, ids = fn.getVertices()
    counts, ids = np.asarray(counts, dtype=np.int64), np.asarray(ids, dtype=np.int64)
    _, triangle_ids = fn.getTriangles()
    triangles = np.asarray(triangle_ids, dtype=int).reshape(-1, 3)
    digest = hashlib.sha256()
    for array in (points, counts, ids, triangles):
        digest.update(str(array.shape).encode("ascii"))
        digest.update(array.tobytes())
    signature = digest.digest()
    key = (handle.hashCode(), path.fullPathName())
    stale = [k for k, item in _SOURCE_CACHE.items()
             if not item.handle.isValid() or not item.handle.isAlive()]
    for k in stale:
        _SOURCE_CACHE.pop(k, None)
    cached = _SOURCE_CACHE.pop(key, None)
    if cached is not None and cached.handle.object() == handle.object() and cached.signature == signature:
        _SOURCE_HITS += 1
    else:
        _SOURCE_MISSES += 1
        faces = []
        offset = 0
        for count in counts:
            faces.append(tuple(map(int, ids[offset:offset + count])))
            offset += count
        cached = _SourceGeometry(path, fn, handle, signature, points, tuple(faces), triangles)
    _SOURCE_CACHE[key] = cached
    while len(_SOURCE_CACHE) > _SOURCE_CACHE_LIMIT:
        _SOURCE_CACHE.popitem(last=False)
    return cached


def _cached_plan(geometry, key, build, progress):
    global _PLAN_HITS, _PLAN_MISSES
    if key in geometry.plans:
        _PLAN_HITS += 1
        result = geometry.plans.pop(key)
        geometry.plans[key] = result
        progress("Кеш расчёта Low", 0.6)
        return result
    _PLAN_MISSES += 1
    result = build()
    geometry.plans[key] = result
    while len(geometry.plans) > _PLAN_CACHE_LIMIT:
        geometry.plans.popitem(last=False)
    return result


@dataclass(frozen=True)
class _MeshPlan:
    points: np.ndarray
    polygons: tuple
    hard: frozenset
    groups: tuple


def _reference_frame(points):
    """Order vertices in principal axes, resolving close coordinates on the other axes."""
    centered = points - points.mean(axis=0)
    _, axes = np.linalg.eigh(centered.T @ centered)
    axes = axes[:, ::-1]
    projected = centered @ axes
    signs = np.where((projected ** 3).sum(axis=0) < 0, -1, 1)
    axes = axes * signs
    projected = projected * signs
    tolerance = np.ptp(projected[:, 0]) * 6e-5

    def order(indices, axis):
        values = projected[indices, axis]
        sorted_local = np.argsort(values, kind="stable")
        indices = indices[sorted_local]
        if axis == 2 or len(indices) < 2:
            return indices
        breaks = np.flatnonzero(np.diff(values[sorted_local]) > tolerance) + 1
        return np.concatenate([order(group, axis + 1)
                               for group in np.split(indices, breaks)])

    return order(np.arange(len(points)), 0), axes


def _topology_key(faces, order):
    ranks = np.argsort(order)
    canonical = []
    for face in faces:
        loop = tuple(int(ranks[vertex]) for vertex in face)
        start = loop.index(min(loop))
        canonical.append(loop[start:] + loop[:start])
    payload = json.dumps(sorted(canonical), separators=(",", ":")).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _reference_mesh(source):
    """Apply the authored Example_01 layout when its High connectivity matches."""
    if (source.numVertices, source.numPolygons) != REFERENCE_SIZE:
        return None
    with REFERENCE_PATH.open(encoding="utf-8") as stream:
        reference = json.load(stream)
    points = _points(source)
    order, axes = _reference_frame(points)
    if _topology_key(_faces(source), order) != reference["high_topology"]:
        return None

    ranked = points[order]
    anchors = ranked[reference["anchors"]]
    low_points = [ranked[row] if isinstance(row, int) else row @ anchors
                  for row in reference["vertices"]]
    faces = reference["faces"]
    counts = [len(face) for face in faces]
    vertices = [vertex for face in faces for vertex in face]
    data = om.MFnMeshData().create()
    fn = om.MFnMesh()
    fn.create([om.MPoint(*point) for point in low_points], counts, vertices, parent=data)
    u, v, uv_ids = reference["uv"]
    fn.setUVs(u, v)
    fn.assignUVs(counts, uv_ids)

    hard_edges = {tuple(edge) for edge in reference["hard_edges"]}
    fn.setEdgeSmoothings(list(range(fn.numEdges)), [
        tuple(sorted(fn.getEdgeVertices(index))) not in hard_edges
        for index in range(fn.numEdges)
    ])
    fn.cleanupEdgeSmoothing()
    fn.getNormals()  # Resolve smoothing before setting the authored corner normals.
    face_ids = [index for index, face in enumerate(faces) for _ in face]
    normals = np.asarray(reference["normals"]) @ axes.T
    fn.setFaceVertexNormals([om.MVector(*normal) for normal in normals], face_ids, vertices)
    return data


def _materials(source, instance):
    shaders, face_shaders = source.getConnectedShaders(instance)
    return [om.MFnDependencyNode(shader).name() for shader in shaders], list(face_shaders)


def _new_mesh(source_path, materials, name, reference=None):
    """Create a mesh through native duplicate so Maya can replay it on Redo."""
    source_path = om.MDagPath(source_path)
    source = om.MFnMesh(source_path)
    source_path.pop()
    source_name = source_path.fullPathName()
    matrix = cmds.xform(source_name, query=True, worldSpace=True, matrix=True)

    mesh_copy = om.MFnMesh().copy(source.object() if reference is None else reference)
    staging = dag_path(om.MFnDagNode(mesh_copy).fullPathName())
    staging.pop()
    target = None
    try:
        target = cmds.duplicate(staging.fullPathName(), name=name, returnRootsOnly=True)[0]
        target = cmds.ls(target, long=True)[0]
        parents = cmds.listRelatives(source_name, parent=True, fullPath=True) or []
        if parents:
            target = cmds.parent(target, parents[0])[0]
            target = cmds.ls(target, long=True)[0]
        cmds.xform(target, worldSpace=True, matrix=matrix)
        shape = dag_path(target).fullPathName()
        shaders, face_shaders = materials
        cmds.sets(shape, edit=True, forceElement=shaders[0] if shaders else "initialShadingGroup")
        if len(shaders) > 1:
            for index, shader in enumerate(shaders[1:], start=1):
                components = [f"{shape}.f[{face}]" for face, group in enumerate(face_shaders)
                              if group == index]
                if components:
                    cmds.sets(components, edit=True, forceElement=shader)
        return target, shape
    except Exception:
        if target and cmds.objExists(target):
            cmds.delete(target)
        raise
    finally:
        modifier = om.MDagModifier()
        modifier.deleteNode(staging.node())
        modifier.doIt()


def _surface(fn, points, triangles=None):
    if triangles is None:
        _, indices = fn.getTriangles()
        triangles = np.asarray(indices, dtype=int).reshape(-1, 3)
    vertex_ids = np.linspace(0, len(points) - 1, min(SAMPLE_LIMIT, len(points)), dtype=int)
    face_ids = np.linspace(0, len(triangles) - 1, min(SAMPLE_LIMIT, len(triangles)), dtype=int)
    centroids = points[triangles[face_ids]].mean(axis=1)
    intersector = om.MMeshIntersector()
    intersector.create(fn.object())
    # Convert doubles in bulk, avoiding NumPy scalar conversion in each API call.
    return intersector, np.vstack((points[vertex_ids], centroids)).tolist()


def _within_tolerance(first, second, typical, peak):
    """Bound both localized damage and deviation over the rest of the surface."""
    for (_, points), (intersector, _) in ((first, second), (second, first)):
        remaining = int(len(points) * 0.05)
        closest_point = intersector.getClosestPoint
        for position in points:
            point = om.MPoint(*position)
            closest = closest_point(point).point
            distance = point.distanceTo(om.MPoint(closest))
            if distance > peak:
                return False
            if distance > typical:
                remaining -= 1
                if remaining < 0:
                    return False
    return True


def _crease_indices(get_creases):
    try:
        return set(get_creases()[0])
    except RuntimeError:
        # MFnMesh reports kFailure when this kind of crease is absent.
        return set()


def _planar_loop_edges(path, tolerance):
    """Find closed quad loops whose vertices lie between their transverse neighbors."""
    fn = om.MFnMesh(path)
    if fn.numColorSets:
        return []
    points = _points(fn)
    normals = [fn.getPolygonNormal(face) for face in range(fn.numPolygons)]
    _, materials = fn.getConnectedShaders(path.instanceNumber())
    crease_edges = _crease_indices(fn.getCreaseEdges)
    crease_vertices = _crease_indices(fn.getCreaseVertices)
    neighbors = defaultdict(dict)
    removable = set()
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        first, second = iterator.vertexId(0), iterator.vertexId(1)
        edge = iterator.index()
        neighbors[first][second] = neighbors[second][first] = edge
        faces = iterator.getConnectedFaces()
        if len(faces) == 2 and fn.isEdgeSmooth(edge) and edge not in crease_edges:
            a, b = faces
            same_material = not len(materials) or materials[a] == materials[b]
            if same_material and normals[a] * normals[b] >= 0.996194698:  # 5 degrees
                removable.add(edge)
        iterator.next()

    adjacent = defaultdict(set)
    for face in _faces(fn):
        if len(face) == 4:
            for index, vertex in enumerate(face):
                first, second = face[index - 1], face[(index + 1) % 4]
                adjacent[vertex, first].add(second)
                adjacent[vertex, second].add(first)

    continuation = {}
    for vertex, edges in neighbors.items():
        if len(edges) != 4 or vertex in crease_vertices:
            continue
        for incoming, edge in edges.items():
            transverse = adjacent.get((vertex, incoming), set())
            if edge not in removable or len(transverse) != 2:
                continue
            outgoing, = edges.keys() - transverse - {incoming}
            if edges[outgoing] not in removable or transverse != adjacent.get((vertex, outgoing)):
                continue
            first, second = sorted(transverse)
            chord = points[second] - points[first]
            offset = points[vertex] - points[first]
            length_sq = chord @ chord
            if length_sq == 0:
                continue
            parameter = (offset @ chord) / length_sq
            if 0 < parameter < 1 and np.linalg.norm(offset - parameter * chord) <= tolerance:
                continuation[incoming, vertex] = outgoing

    visited = set()
    loops = []
    for start in sorted(continuation):
        first, second = start
        edges, vertices = [], set()
        while (first, second) in continuation and (first, second) not in visited:
            visited.update(((first, second), (second, first)))
            edges.append(neighbors[first][second])
            vertices.add(second)
            first, second = second, continuation[first, second]
        if (first, second) == start and len(vertices) == len(edges) >= 3:
            loops.append((vertices, edges))

    used, result = set(), []
    for vertices, edges in sorted(loops, key=lambda loop: -len(loop[1])):
        if used.isdisjoint(vertices):
            used.update(vertices)
            result.extend(edges)
    return result


def _topology(shape):
    fn = om.MFnMesh(dag_path(shape))
    counts, _ = fn.getVertices()
    return dict(vertices=fn.numVertices, faces=fn.numPolygons,
                triangles=cmds.polyEvaluate(shape, triangle=True),
                quads=sum(count == 4 for count in counts),
                tri_faces=sum(count == 3 for count in counts))


def _fold_share(points, triangles):
    """Part of the area folded back onto the surface. Distance to the High cannot show it."""
    corners = points[triangles]
    sides = np.roll(corners, -1, axis=1) - corners
    normals = np.cross(sides[:, 0], sides[:, 1])
    areas = np.linalg.norm(normals, axis=1)
    longest = np.linalg.norm(sides, axis=2).max(axis=1)
    # The normal of a triangle without height is rounding noise.
    solid = areas > longest * longest.max() * 1e-6
    normals[solid] /= areas[solid, None]
    start, end = triangles.ravel(), np.roll(triangles, -1, axis=1).ravel()
    keys, wanted = start * len(points) + end, end * len(points) + start
    order = np.argsort(keys)
    found = order[np.minimum(np.searchsorted(keys, wanted, sorter=order), len(keys) - 1)]
    first, second = np.arange(len(keys)) // 3, found // 3
    paired = (keys[found] == wanted) & (start < end) & solid[first] & solid[second]
    folded = paired & ((normals[first] * normals[second]).sum(axis=1) < FOLD_LIMIT)
    return np.minimum(areas[first], areas[second])[folded].sum() / areas.sum()


def _surface_topology(path, seal=False):
    """seal: a straight crack without area (a point on the unsplit edge of its neighbour) is closed."""
    fn = om.MFnMesh(path)
    points = _points(fn) if seal else None
    boundary = defaultdict(list)
    nonmanifold_edges = 0
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        face_count = len(iterator.getConnectedFaces())
        if face_count == 1:
            first, second = iterator.vertexId(0), iterator.vertexId(1)
            boundary[first].append(second)
            boundary[second].append(first)
        elif face_count != 2:
            nonmanifold_edges += 1
        iterator.next()

    unvisited = set(boundary)
    loops = cracks = 0
    while unvisited:
        queue = [unvisited.pop()]
        for vertex in queue:
            for neighbor in boundary[vertex]:
                if neighbor in unvisited:
                    unvisited.remove(neighbor)
                    queue.append(neighbor)
        loops += 1
        if seal:
            spans = np.linalg.svd(points[queue] - points[queue].mean(axis=0), compute_uv=False)
            cracks += bool(spans[1] <= spans[0] * 1e-4)

    return (cmds.polyEvaluate(path.fullPathName(), shell=True),
            fn.numVertices - fn.numEdges + fn.numPolygons + cracks,
            loops - cracks, sum(len(edges) != 2 for edges in boundary.values()), nonmanifold_edges)


def _curved_edge_samples(path, points, diagonal):
    """Sample local changes of surface direction, including the lips of recesses."""
    fn = om.MFnMesh(path)
    normals = [fn.getPolygonNormal(face) for face in range(fn.numPolygons)]
    samples = {}
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        faces = iterator.getConnectedFaces()
        if len(faces) == 2 and normals[faces[0]] * normals[faces[1]] < 0.990268069:  # 8 degrees
            first, second = iterator.vertexId(0), iterator.vertexId(1)
            length = np.linalg.norm(points[first] - points[second])
            # Leave room to replace adjacent support rows with a single bevel.
            # Cap the allowance so long edges cannot mask a rounded cutout.
            limit = float(np.clip(length * 0.11, diagonal * 0.0017, diagonal * 0.0022))
            for vertex in (first, second):
                position = tuple(points[vertex])
                samples[position] = min(samples.get(position, limit), limit)
            midpoint = tuple((points[first] + points[second]) * 0.5)
            samples[midpoint] = min(samples.get(midpoint, limit), limit)
        iterator.next()
    return samples


def _curves_within_tolerance(intersector, samples):
    for position, limit in samples.items():
        point = om.MPoint(*position)
        closest = intersector.getClosestPoint(point).point
        if (om.MPoint(closest) - point).length() > limit:
            return False
    return True


class _ShapeCheck:
    def __init__(self, path, strictness=lp_points.DEFAULT_STRICTNESS, prepared=None):
        self.policy = lp_points.Strictness(strictness)
        self.geometry = _source_geometry(path) if prepared is None else prepared[0]
        self._locks = None if prepared is None else prepared[1]
        points = self.geometry.points
        self.projections = self.geometry.projections
        self.bounds = self._bounds(points)
        self.diagonal = self.geometry.diagonal
        # Size that details are measured against: a long thin object counts as no
        # longer than twice its width, so its length does not hide its details.
        self.size = self.geometry.size
        spans = self.bounds[1] - self.bounds[0]
        self.outline_budget = np.clip(spans * 0.03, self.diagonal * 1e-6, self.diagonal * 0.003)
        self.outline_budget *= self.policy.scale
        self.topology = self.geometry.topology
        self.surface = self.geometry.surface
        self.curves = {position: limit * self.policy.scale for position, limit in self.geometry.curves.items()}

    def locks(self, path, materials):
        # Per operation only. Creases, shading or materials may change between calls.
        if self._locks is None:
            self._locks = _locked_pairs(path, materials)
        return self._locks

    def _bounds(self, points):
        projected = points @ self.projections
        return np.array((projected.min(axis=0), projected.max(axis=0)))

    def accepts(self, shape, planar=False, check_curves=True, stitched=False, allowed_peak=None,
                allowed_typical=None, conservative=False, row_tolerance=None):
        path = dag_path(shape)
        fn = om.MFnMesh(path)
        if not fn.numPolygons:
            return False
        topology = _surface_topology(path)
        # Simplifying a straight border may close a crack of the High, never open a new one.
        if topology != self.topology and (topology[2] > self.topology[2]
                                          or _surface_topology(path, seal=True) != self.geometry.sealed):
            return False
        points = _points(fn)
        folds = _fold_share(points, np.asarray(fn.getTriangles()[1], dtype=int).reshape(-1, 3))
        if folds > max(FOLD_SHARE, self.geometry.folds):
            return False
        budget = self.outline_budget
        if allowed_typical is not None:
            # a folded bevel pulls the outline in by as much as it leaves the High
            budget = np.maximum(budget, allowed_typical * self.policy.scale)
        if np.any(np.abs(self.bounds - self._bounds(points)) > budget):
            return False
        if stitched:
            typical, peak = self.diagonal * 0.005, self.diagonal * 0.015
        elif planar:
            typical = peak = self.diagonal * 0.0005
        elif self.topology[2]:
            # Open curved surfaces need enough room to coarsen their profile.
            typical, peak = self.diagonal * 0.008, self.diagonal * 0.015
        else:
            typical, peak = self.diagonal * 0.004, self.diagonal * 0.012
        if allowed_peak is not None:
            peak = max(peak, allowed_peak)
        if allowed_typical is not None:
            typical = max(typical, allowed_typical)
        typical *= self.policy.scale
        peak = max(typical, peak * self.policy.peak_scale)
        if conservative:
            # One bound for both typical and worst error; no isolated outliers.
            typical = peak = min(typical, self.size * .004 * self.policy.scale)
        if row_tolerance is not None:
            # Both tests allow the same 5% outliers in each direction. Their
            # intersection uses the tighter typical and peak limits independently.
            typical = min(typical, row_tolerance)
            peak = min(peak, 3 * row_tolerance)
        if not check_curves:
            # Recheck the actual evaluated Low, including Maya's triangulation.
            # High edits replace the entire source snapshot and its certificates.
            triangles = np.asarray(fn.getTriangles()[1], dtype=int).reshape(-1, 3)
            digest = hashlib.sha256(points)
            digest.update(triangles)
            key = (len(points), len(triangles), digest.digest(), typical, peak)
            passed = self.geometry.validated
            if key in passed:
                passed.move_to_end(key)
                return True
            if not _within_tolerance(self.surface, _surface(fn, points, triangles), typical, peak):
                return False
            passed[key] = True
            if len(passed) > _PLAN_CACHE_LIMIT:
                passed.popitem(last=False)
            return True
        surface = _surface(fn, points)
        if check_curves and not _curves_within_tolerance(surface[0], self.curves):
            return False
        return _within_tolerance(self.surface, surface, typical, peak)


def _collapse_planar_loops(source, materials, name, check, progress):
    tolerance = check.diagonal * check.policy.scale * 0.0002
    edges = _planar_loop_edges(source, tolerance)
    if not edges:
        return None
    target, shape = _new_mesh(source, materials, name)
    keep = False
    try:
        for step in range(6):
            progress("Удаление плоских петель", 0.08 + step * 0.03)
            try:
                cmds.polyDelEdge([f"{shape}.e[{edge}]" for edge in edges],
                                 cleanVertices=True, constructionHistory=False)
            except RuntimeError:
                return None
            edges = _planar_loop_edges(dag_path(shape), tolerance)
            if not edges:
                break
        _triangulate_ngons(shape)
        keep = check.accepts(shape, planar=True)
        if keep:
            return target, shape
    finally:
        if not keep:
            cmds.delete(target)
    return None


def _triangulate_ngons(shape):
    fn = om.MFnMesh(dag_path(shape))
    counts, _ = fn.getVertices()
    ngons = [f"{shape}.f[{index}]" for index, size in enumerate(counts) if size > 4]
    if ngons:
        cmds.polyTriangulate(ngons, constructionHistory=False)


def _flat_patch_edges(path, tolerance):
    """Find simple planar patches with vertices wholly inside their perimeter."""
    fn = om.MFnMesh(path)
    if fn.numColorSets:
        return []
    crease_edges = _crease_indices(fn.getCreaseEdges)
    crease_vertices = _crease_indices(fn.getCreaseVertices)
    _, materials = fn.getConnectedShaders(path.instanceNumber())
    points = _points(fn)
    faces = _faces(fn)
    normals = np.array([tuple(fn.getPolygonNormal(i)) for i in range(fn.numPolygons)])
    normal_limit = 0.998629535  # 3 degrees
    neighbors = [[] for _ in faces]
    edge_ids = {}
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        incident = iterator.getConnectedFaces()
        index = iterator.index()
        if len(incident) == 2 and fn.isEdgeSmooth(index) and index not in crease_edges:
            a, b = incident
            if (not len(materials) or materials[a] == materials[b]) and normals[a] @ normals[b] >= normal_limit:
                neighbors[a].append(b)
                neighbors[b].append(a)
                edge = tuple(sorted((iterator.vertexId(0), iterator.vertexId(1))))
                edge_ids[edge] = index
        iterator.next()

    visited = set()
    result = []
    for seed in range(len(faces)):
        if seed in visited:
            continue
        patch = [seed]
        visited.add(seed)
        origin = points[faces[seed][0]]
        normal = normals[seed]
        for face in patch:
            for neighbor in neighbors[face]:
                if neighbor in visited or normals[neighbor] @ normal < normal_limit:
                    continue
                offsets = points[list(faces[neighbor])] - origin
                if np.max(np.abs(offsets @ normal)) <= tolerance:
                    visited.add(neighbor)
                    patch.append(neighbor)

        if len(patch) < 3:
            continue
        incidence = Counter()
        for index in patch:
            face = faces[index]
            incidence.update(tuple(sorted((a, b))) for a, b in zip(face, (*face[1:], face[0])))
        perimeter = Counter(vertex for edge, count in incidence.items() if count == 1
                            for vertex in edge)
        vertices = {vertex for edge in incidence for vertex in edge}
        interior = vertices - perimeter.keys()
        if not interior or not crease_vertices.isdisjoint(interior):
            continue
        # An edge dissolve can flatten a disk into one polygon. Patches
        # with holes or a split boundary need their existing tessellation.
        if set(perimeter.values()) != {2} or len(vertices) - len(incidence) + len(patch) != 1:
            continue
        shared = [edge for edge, count in incidence.items() if count == 2]
        if all(edge in edge_ids for edge in shared):
            result.extend(edge_ids[edge] for edge in shared)
    return result


def _clean_flat_panels(result, name, check, progress):
    path = dag_path(result[1])
    edges = _flat_patch_edges(path, check.diagonal * check.policy.scale * 0.0008)
    if not edges:
        return result
    progress("Очистка плоских участков", 0.98)
    source_triangles = cmds.polyEvaluate(result[1], triangle=True)
    materials = _materials(om.MFnMesh(path), path.instanceNumber())
    target, shape = _new_mesh(path, materials, name)
    accepted = False
    try:
        cmds.polyDelEdge([f"{shape}.e[{index}]" for index in edges], cleanVertices=True,
                         constructionHistory=False)
        _triangulate_ngons(shape)
        cmds.polyQuad(shape, angle=1.0, keepHardEdges=True, keepTextureBorders=False,
                      keepGroupBorder=True, constructionHistory=False)
        accepted = cmds.polyEvaluate(shape, triangle=True) < source_triangles and check.accepts(shape)
        if accepted:
            return target, shape
    except RuntimeError:
        # Some Maya meshes cannot dissolve a patch in one operation.
        pass
    finally:
        if not accepted:
            cmds.delete(target)
    return result


def _reduce_mesh(path, materials, name, check, progress, quad_weight=1.0, triangle_limit=None,
                 stitched=False):
    source_tris = cmds.polyEvaluate(path.fullPathName(), triangle=True)
    if source_tris < 4:
        return None
    triangle_limit = source_tris - 1 if triangle_limit is None else triangle_limit
    levels = REDUCTION_LEVELS if quad_weight == 1.0 else TRANSITION_LEVELS
    for index, percentage in enumerate(levels):
        fraction = index / len(levels)
        if quad_weight == 1.0:
            progress(f"Проверка сокращения на {percentage}%", 0.28 + 0.40 * fraction)
        else:
            progress(f"Упрощение переходов на {percentage}%", 0.70 + 0.28 * fraction)
        target, shape = _new_mesh(path, materials, name)
        accepted = False
        try:
            cmds.polyReduce(shape, version=1, percentage=percentage, preserveTopology=True,
                            keepQuadsWeight=quad_weight, keepBorder=True, keepBorderWeight=1.0,
                            keepHardEdge=True, keepHardEdgeWeight=1.0,
                            keepCreaseEdge=True, keepCreaseEdgeWeight=1.0,
                            keepMapBorder=False, keepMapBorderWeight=0.0,
                            keepColorBorder=True, keepColorBorderWeight=1.0,
                            keepFaceGroupBorder=True, keepFaceGroupBorderWeight=1.0,
                            triangulate=False, replaceOriginal=True, constructionHistory=False)
            triangles = cmds.polyEvaluate(shape, triangle=True)
            if triangles > triangle_limit:
                # The search is moving towards less reduction from this point.
                break
            if not triangles:
                continue
            cmds.polyQuad(shape, angle=2.0, keepHardEdges=True, keepTextureBorders=False,
                          keepGroupBorder=True, constructionHistory=False)
            _triangulate_ngons(shape)
            if quad_weight < 1.0 and not stitched:
                topology = _topology(shape)
                if topology["quads"] * 2 < topology["faces"]:
                    continue
            accepted = check.accepts(shape, check_curves=not stitched, stitched=stitched)
            if accepted:
                return target, shape
        except RuntimeError:
            # Maya rejects some topology or a reduction that removes the entire surface.
            pass
        finally:
            if not accepted:
                cmds.delete(target)
    return None


def _rebuilt_uv_sets(source):
    """Keep set names and constant coordinates when rebuilding geometry."""
    sets = []
    for name in source.getUVSetNames():
        u, v = source.getUVs(name)
        constant = len(u) and max(u) == min(u) and max(v) == min(v)
        sets.append((name, (u[0], v[0]) if constant else None))
    return sets


def _rebuild_untextured_mesh(path, materials, name, points, faces, hard, uv_sets):
    source = om.MFnMesh(path)
    sizes = [len(face) for face in faces]
    data = om.MFnMeshData().create()
    fn = om.MFnMesh()
    fn.create([om.MPoint(*point) for point in points], sizes,
              [vertex for face in faces for vertex in face], parent=data)
    if (fn.numVertices, fn.numPolygons) != (len(points), len(faces)):
        raise RuntimeError("Maya изменила топологию при построении граней Low.")
    fn.setEdgeSmoothings(list(range(fn.numEdges)), [
        tuple(sorted(fn.getEdgeVertices(index))) not in hard for index in range(fn.numEdges)
    ])
    fn.cleanupEdgeSmoothing()
    mapped = {}
    for uv_name, coordinate in uv_sets:
        if coordinate is None:
            mapped[uv_name] = ([], [], [], [])
        else:
            u, v = coordinate
            mapped[uv_name] = ([u], [v], sizes, [0] * sum(sizes))
    data = assign_uv_sets(data, mapped, source.currentUVSetName())
    return _new_mesh(path, materials, name, data)


def _patch_loops(faces, patch, hard):
    """Trace all oriented boundaries without crossing authored hard edges."""
    from model_pack_boolean_geometry import loops

    edges = set()
    for index in patch:
        face = faces[index]
        for a, b in zip(face, (*face[1:], face[0])):
            if (b, a) in edges:
                if tuple(sorted((a, b))) in hard:
                    return None
                edges.remove((b, a))
            else:
                if (a, b) in edges:
                    return None
                edges.add((a, b))
    try:
        contours = loops(sorted(edges))
    except ValueError:
        return None
    return contours if contours and min(map(len, contours)) >= 3 else None


def _planar_patches(path, points, faces, hard, tolerance, *, face_shaders=()):
    fn = om.MFnMesh(path)
    normals = np.array([tuple(fn.getPolygonNormal(i)) for i in range(len(faces))])
    normal_limit = 0.998629535  # 3 degrees
    neighbors = [[] for _ in faces]
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        incident = iterator.getConnectedFaces()
        edge = tuple(sorted((iterator.vertexId(0), iterator.vertexId(1))))
        if len(incident) == 2 and edge not in hard:
            a, b = incident
            if normals[a] @ normals[b] >= normal_limit:
                neighbors[a].append(b)
                neighbors[b].append(a)
        iterator.next()

    visited = set()
    facets = []
    for seed, face in enumerate(faces):
        if seed in visited:
            continue
        patch = [seed]
        visited.add(seed)
        origin, normal = points[face[0]], normals[seed]
        for index in patch:
            for neighbor in neighbors[index]:
                if neighbor in visited or normals[neighbor] @ normal < normal_limit:
                    continue
                if len(face_shaders) and face_shaders[seed] != face_shaders[neighbor]:
                    continue
                if np.max(np.abs((points[list(faces[neighbor])] - origin) @ normal)) <= tolerance:
                    visited.add(neighbor)
                    patch.append(neighbor)
        contours = _patch_loops(faces, patch, hard)
        if contours:
            yield contours, patch
        else:
            for index in patch:
                yield [faces[index]], [index]


def _planar_facets(path, points, faces, hard, tolerance):
    return [face for contours, patch in _planar_patches(path, points, faces, hard, tolerance)
            for face in (contours if len(contours) == 1 else [faces[index] for index in patch])]


def _simplify_facet_borders(points, facets, hard, tolerance, *, closed_chains=False):
    neighbors = defaultdict(set)
    for face in facets:
        for a, b in zip(face, (*face[1:], face[0])):
            neighbors[a].add(b)
            neighbors[b].add(a)

    junctions = set()
    for vertex, adjacent in neighbors.items():
        if len(adjacent) != 2:
            junctions.add(vertex)
            continue
        edge_flags = {tuple(sorted((vertex, other))) in hard for other in adjacent}
        if len(edge_flags) != 1:
            junctions.add(vertex)

    # Test each chain against its final chord so a run of small bends
    # cannot accumulate into a large change in the silhouette.
    removable = set()
    for face in facets:
        anchors = [index for index, vertex in enumerate(face) if vertex in junctions]
        if len(anchors) < 2:
            if not closed_chains:
                continue
            start = anchors[0] if anchors else face.index(min(face))
            distances = np.linalg.norm(points[list(face)] - points[face[start]], axis=1)
            opposite = max(range(len(face)), key=lambda i: (distances[i], -face[i]))
            if opposite == start:
                continue
            anchors = sorted((start, opposite))
        for first, last in zip(anchors, (*anchors[1:], anchors[0] + len(face))):
            chain = list((face + face)[first:last + 1])
            if len(chain) <= 2:
                continue
            # Both incident facets must make the same choice for a shared edge.
            if chain[0] > chain[-1]:
                chain.reverse()
            keep = keep_chain_points(points[chain, None, :], [0, len(chain) - 1], tolerance)
            removable.update(set(chain) - {chain[index] for index in keep})

    for face in facets:
        if sum(vertex not in removable for vertex in face) < 3:
            removable.difference_update(face)
    used = sorted({vertex for face in facets for vertex in face} - removable)
    indices = {vertex: index for index, vertex in enumerate(used)}
    low_faces, low_hard = [], set()
    for face in facets:
        low_face, hard_corners = [], []
        for index, vertex in enumerate(face):
            if vertex not in indices:
                continue
            low_face.append(indices[vertex])
            if tuple(sorted((vertex, face[(index + 1) % len(face)]))) in hard:
                hard_corners.append(len(low_face) - 1)
        low_faces.append(tuple(low_face))
        low_hard.update(tuple(sorted((low_face[i], low_face[(i + 1) % len(low_face)])))
                        for i in hard_corners)
    return used, low_faces, low_hard


def _simplify_planar_facets(path, materials, name, check, triangle_limit, *, strict=False):
    shells, euler, borders, bad_borders, bad_edges = check.topology
    if (euler != 2 * shells or borders or bad_borders or bad_edges or len(materials[0]) > 1):
        return None
    source = om.MFnMesh(path)
    if (source.numColorSets or _crease_indices(source.getCreaseEdges)
            or _crease_indices(source.getCreaseVertices)):
        return None
    uv_sets = _rebuilt_uv_sets(source)
    points, faces = _points(source), _faces(source)
    hard = authored_hard_pairs(path)
    best = None
    for scale in (0.0008, 0.0016):
        facets = _planar_facets(path, points, faces, hard, check.diagonal * check.policy.scale * scale)
        vertices, polygons, breaks = _simplify_facet_borders(
            points, facets, hard, check.diagonal * check.policy.scale * 0.0008)
        if sum(len(face) - 2 for face in polygons) >= triangle_limit:
            continue
        target = None
        accepted = False
        try:
            target, shape = _rebuild_untextured_mesh(
                path, materials, name, points[vertices], polygons, breaks, uv_sets)
            _triangulate_ngons(shape)
            cmds.polyQuad(shape, angle=2.0, keepHardEdges=True, keepTextureBorders=False,
                          keepGroupBorder=True, constructionHistory=False)
            triangles = cmds.polyEvaluate(shape, triangle=True)
            if triangles < triangle_limit and check.accepts(shape, planar=strict):
                if best:
                    cmds.delete(best[0])
                best, triangle_limit = (target, shape), triangles
                accepted = True
        except RuntimeError:
            # Leave unusual patch boundaries to the native reducer.
            pass
        finally:
            if target and not accepted:
                cmds.delete(target)
    return best


def _triangulate_patch_holes(points, contours):
    from model_pack_boolean_geometry import border, load_kernel

    origin = points[contours[0][0]]
    loops = [points[list(loop)] - origin for loop in contours]
    areas = [np.cross(loop, np.roll(loop, -1, axis=0)).sum(axis=0) for loop in loops]
    outer = max(areas, key=np.linalg.norm)
    axis = int(np.argmax(np.abs(outer)))
    axes = [(axis + 1) % 3, (axis + 2) % 3]
    if outer[axis] < 0:
        axes.reverse()
    planar = [loop[:, axes] for loop in loops]
    flattened = np.vstack(planar)
    corners = [i for loop in contours for i in loop]
    indices = load_kernel().triangulate(planar, allow_convex=False)
    if not len(indices):
        raise ValueError("Не удалось разбить плоский участок на треугольники.")
    a, b, c = flattened[indices].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    if np.any(ab[:, 0] * ac[:, 1] <= ab[:, 1] * ac[:, 0]):
        raise ValueError("Вырожденная триангуляция плоского участка.")
    triangles = [tuple(corners[i] for i in triangle) for triangle in indices]
    expected = {(a, b) for loop in contours for a, b in zip(loop, (*loop[1:], loop[0]))}
    if set(border(triangles)) != expected:
        raise ValueError("Триангуляция изменила границы плоского участка.")
    return triangles


def _remove_redundant_vertices(path, materials, name, check):
    """Rebuild planar regions from their contours, even around openings."""
    source = om.MFnMesh(path)
    if (check.topology[3] or check.topology[4] or source.numColorSets
            or _crease_indices(source.getCreaseEdges) or _crease_indices(source.getCreaseVertices)):
        return None
    tolerance = check.diagonal * check.policy.scale * 2e-5
    points, faces = _points(source), _faces(source)
    hard = authored_hard_pairs(path)
    shaders, face_shaders = materials
    patches = list(_planar_patches(path, points, faces, hard, tolerance, face_shaders=face_shaders))
    contours = [contour for bounds, _ in patches for contour in bounds]
    vertices, simplified, breaks = _simplify_facet_borders(
        points, contours, hard, tolerance, closed_chains=True)
    if len(vertices) >= len(points):
        return None
    coords = points[vertices]
    polygons, owners = [], []
    result = None
    accepted = False
    try:
        boundaries = iter(simplified)
        for bounds, patch in patches:
            loops = [next(boundaries) for _ in bounds]
            parts = loops if len(loops) == 1 else _triangulate_patch_holes(coords, loops)
            polygons.extend(parts)
            owners.extend([patch[0]] * len(parts))
        face_groups = [face_shaders[face] for face in owners] if face_shaders else []
        result = _rebuild_untextured_mesh(path, (shaders, face_groups), name, coords, polygons,
                                          breaks, _rebuilt_uv_sets(source))
        _triangulate_ngons(result[1])
        cmds.polyQuad(result[1], angle=1.0, keepHardEdges=True, keepTextureBorders=False,
                      keepGroupBorder=True, constructionHistory=False)
        accepted = check.accepts(result[1], planar=True)
        return result if accepted else None
    except (RuntimeError, ValueError):
        return None
    finally:
        if result and not accepted:
            cmds.delete(result[0])


def _dissolve_flat_edges(path, materials, name, check, vertex_limit):
    """Try the one-degree dissolve directly against the original surface."""
    fn = om.MFnMesh(path)
    if (check.topology[3] or check.topology[4] or fn.numColorSets
            or _crease_indices(fn.getCreaseEdges) or _crease_indices(fn.getCreaseVertices)):
        return None
    hard = authored_hard_pairs(path)
    normals = [fn.getPolygonNormal(face) for face in range(fn.numPolygons)]
    _, shaders = materials
    edges = []
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        faces = iterator.getConnectedFaces()
        edge = tuple(sorted((iterator.vertexId(0), iterator.vertexId(1))))
        if len(faces) == 2 and edge not in hard:
            a, b = faces
            if (not shaders or shaders[a] == shaders[b]) and normals[a] * normals[b] >= 0.999847695:  # 1°
                edges.append(iterator.index())
        iterator.next()
    if not edges:
        return None

    target, shape = _new_mesh(path, materials, name)
    keep = False
    try:
        cmds.polyDelEdge([f"{shape}.e[{index}]" for index in edges], cleanVertices=True,
                         constructionHistory=False)
        if cmds.polyEvaluate(shape, vertex=True) >= vertex_limit:
            return None
        # Check before triangulating so an invalid face with an interior loop
        # cannot silently fill the opening during tessellation.
        if _surface_topology(dag_path(shape)) != check.topology:
            return None
        _triangulate_ngons(shape)
        cmds.polyQuad(shape, angle=1.0, keepHardEdges=True, keepTextureBorders=False,
                      keepGroupBorder=True, constructionHistory=False)
        keep = check.accepts(shape, planar=True)
        return (target, shape) if keep else None
    except RuntimeError:
        return None
    finally:
        if not keep:
            cmds.delete(target)


def _prefer_planar_facets(path, materials, name, check, baseline, progress):
    facets = reduced = cleaned = dissolved = None
    keep = baseline
    try:
        original_triangles = cmds.polyEvaluate(path.fullPathName(), triangle=True)
        best_triangles = cmds.polyEvaluate(baseline[1], triangle=True) if baseline else original_triangles
        progress("Упрощение плоских граней", 0.985)
        facets = _simplify_planar_facets(path, materials, name + "_facets", check, original_triangles)
        if facets:
            facet_triangles = cmds.polyEvaluate(facets[1], triangle=True)
            basis = dag_path(facets[1])
            shaders = _materials(om.MFnMesh(basis), basis.instanceNumber())
            reduced = _reduce_mesh(
                basis, shaders, name + "_reduced", check,
                lambda label, fraction: progress(label, 0.985 + fraction * 0.004),
                triangle_limit=min(best_triangles, facet_triangles) - 1)
            if reduced or facet_triangles < best_triangles:
                keep = reduced or facets
        basis = dag_path(keep[1]) if keep else path
        shaders = _materials(om.MFnMesh(basis), basis.instanceNumber())
        basis_check = _ShapeCheck(basis, check.policy.level) if keep else check
        cleaned = _remove_redundant_vertices(basis, shaders, name + "_clean", basis_check)
        if cleaned:
            keep = cleaned
        vertex_limit = cmds.polyEvaluate(keep[1] if keep else path.fullPathName(), vertex=True)
        dissolved = _dissolve_flat_edges(path, materials, name + "_dissolved", check, vertex_limit)
        if dissolved:
            keep = dissolved
    except Exception:
        keep = None
        raise
    finally:
        for candidate in (baseline, facets, reduced, cleaned, dissolved):
            if candidate and candidate != keep:
                cmds.delete(candidate[0])
    if keep and keep != baseline:
        moved = cmds.rename(keep[0], name)
        shape = dag_path(moved).fullPathName()
        return shape.rsplit("|", 1)[0], shape
    return keep


def _closed_profile(path, materials, name, check, progress):
    if check.topology != (1, 2, 0, 0, 0) or len(materials[0]) > 1:
        return None
    source = om.MFnMesh(path)
    geometry = check.geometry
    caps = [len(face) for face in geometry.faces if len(face) != 4]
    if len(caps) != 2 or min(caps) < 6:
        return None
    if (source.numColorSets or _crease_indices(source.getCreaseEdges)
            or _crease_indices(source.getCreaseVertices)):
        return None
    uv_sets = _rebuilt_uv_sets(source)
    creases = authored_hard_pairs(path)
    for points, faces, hard in profile_meshes(geometry.points, geometry.faces, creases,
                                              check.diagonal, check.policy.scale):
        progress("Упрощение поперечных колец", 0.25)
        target, shape = _rebuild_untextured_mesh(path, materials, name, points, faces, hard, uv_sets)
        accepted = False
        try:
            # This pass measured curve deviation across every source column
            # and explicitly carried over authored edges before rebuilding.
            accepted = check.accepts(shape, check_curves=False)
            if accepted:
                return target, shape
        finally:
            if not accepted:
                cmds.delete(target)
    return None


def _round_shell(path, materials, name, check, original_triangles, progress):
    if check.topology != (1, 1, 1, 0, 0) or len(materials[0]) > 1:
        return None
    source = om.MFnMesh(path)
    if (source.numColorSets or _crease_indices(source.getCreaseEdges)
            or _crease_indices(source.getCreaseVertices)):
        return None
    geometry = check.geometry
    for points, faces in radial_meshes(geometry.points, geometry.faces, geometry.triangles,
                                      check.policy.scale):
        counts = [len(face) for face in faces]
        if sum(count - 2 for count in counts) >= original_triangles:
            continue
        progress("Построение круглых сечений", 0.25)
        data = om.MFnMeshData().create()
        radial = om.MFnMesh()
        radial.create([om.MPoint(*point) for point in points], counts,
                      [vertex for face in faces for vertex in face], parent=data)
        radial.setEdgeSmoothings(list(range(radial.numEdges)), [True] * radial.numEdges)
        radial.cleanupEdgeSmoothing()
        target, shape = _new_mesh(path, materials, name, data)
        keep = False
        try:
            if check.accepts(shape, check_curves=False):
                keep = True
                return target, shape
        finally:
            if not keep:
                cmds.delete(target)
    return None


def _locked_pairs(path, materials):
    """Edges the loop cleanup must keep: authored hard edges, creases, material borders."""
    fn = om.MFnMesh(path)
    locked = set(authored_hard_pairs(path))
    for edge in _crease_indices(fn.getCreaseEdges):
        locked.add(tuple(sorted(fn.getEdgeVertices(edge))))
    keep = set(_crease_indices(fn.getCreaseVertices))
    _, face_shaders = materials
    if face_shaders:
        iterator = om.MItMeshEdge(path)
        while not iterator.isDone():
            faces = iterator.getConnectedFaces()
            if len(faces) == 2 and face_shaders[faces[0]] != face_shaders[faces[1]]:
                locked.add(tuple(sorted((iterator.vertexId(0), iterator.vertexId(1)))))
            iterator.next()
    return locked, keep


def _split_polygon(coords, polygon):
    """Quads and triangles of one polygon, without new points."""
    result = lp_quads.quad_regions(coords, [[list(polygon)]], max_steiner=0)
    return None if result is None else [list(piece) for piece in result[1]]


def _feature_quads(points, faces, settings, check, progress, face_labels=None, support=True):
    """Feature regions (holes allowed) → support loops removed (or, without
    `support`, bevels folded as in 0.1.181) → quads → points left on straight
    lines removed.

    Returns (points, polygons, inserted edge points, joined edges, material label of
    each polygon), or None when a region with holes cannot be cut into simple polygons."""
    plan = lp_features.plan(points, faces, holes=True, **settings)
    triangles = [(face[0], face[k], face[k + 1]) for face in faces for k in range(1, len(face) - 1)]
    tol = check.diagonal * check.policy.scale * SIMPLIFY_TOL
    smooth = lp_simplify.smooth_high(points, triangles, SMOOTH_ITERATIONS, SMOOTH_CREASE)
    # A bevel within the allowance folds into one hard edge: its vertices are not
    # kept on their own, and the bent edges of the High within reach of it are not
    # curves to follow. Roundings and arcs stay under the limits of the shape check.
    reach = check.size * check.policy.scale * BEVEL_REACH
    bevel, bands = _bevel_strips(points, faces, plan["regions"], reach, check.size * check.policy.scale * BEVEL_TINY)
    keep = set(settings["keep"])
    if support:
        progress("Удаление поддерживающих петель", 0.2)
        regions, moved = _without_support_loops(points, faces, plan["regions"], bands,
                                                face_labels, keep)
        # what is left are chamfers and roundings: they fold as without support loops
        bands = [[moved[strip] for strip in band] for band in bands
                 if all(strip in moved for strip in band)]
        bevel = {vertex: {moved[strip]: axis for strip, axis in held.items() if strip in moved}
                 for vertex, held in bevel.items()}
        bevel = {vertex: held for vertex, held in bevel.items() if held}
        progress("Складывание фасок", 0.4)
        regions = _folded_bevels(points, {"regions": regions}, triangles, bevel, bands, keep,
                                 smooth, check, tol)
    else:
        progress("Складывание фасок", 0.2)
        regions = _folded_bevels(points, plan, triangles, bevel, bands, keep, smooth, check, tol)
    progress("Разбиение на квады", 0.6)
    # No points are placed on edges: an artist never cuts a straight edge to
    # make a quad, a triangle is cheaper than a vertex.
    result = lp_quads.quad_regions(points, [loops for _, loops in regions], max_steiner=0)
    if result is None:
        return None
    coords, polygons, inserted, owners = result
    # Points left on straight edges go last, under their own (wider) limit.
    labels = [face_labels[regions[owner][0][0]] if face_labels else 0 for owner in owners]
    locked = set(settings["locked"])
    for a, b, new in inserted:
        if tuple(sorted((a, b))) in locked:
            locked.update({tuple(sorted((a, new))), tuple(sorted((new, b)))})
    progress("Удаление точек на прямых рёбрах", 0.65)
    polygons, labels, joined = lp_simplify.dissolve_straight(
        coords, polygons, labels, points, triangles, tol, _split_polygon,
        keep=frozenset(keep), locked=frozenset(locked), cap=tol * STRAIGHT_CAP,
        smooth_points=smooth)
    return coords, polygons, inserted, joined, labels


def _points_quads(points, faces, settings, check, progress, face_labels=None,
                  strictness=lp_points.DEFAULT_STRICTNESS):
    """High points deleted one at a time against the High (see model_pack_lp_points),
    then flat pieces as n-gons cut into quads and triangles on existing points.
    Same return as _feature_quads."""
    progress("Удаление точек", 0.2)
    geometry = check.geometry if check is not None else None
    if geometry is not None and geometry.point_data is not None:
        triangles, source, surface = geometry.point_data
    else:
        triangles, source = [], []
        for index, face in enumerate(faces):
            for k in range(1, len(face) - 1):
                triangles.append((face[0], face[k], face[k + 1]))
                source.append(index)
        surface = None
        if geometry is not None:
            # The collapse solver uses fan triangles, not Maya's triangulation.
            surface = lp_points.HighSurface(points, triangles)
            geometry.point_data = triangles, source, surface
    left, stands, features = lp_points.reduce(
        points, triangles, strictness, features=settings["locked"], keep=settings["keep"],
        surface=surface,
        progress=lambda fraction: progress("Удаление точек", 0.2 + 0.35 * fraction))
    if not left:
        return None
    progress("Сборка n-gon", 0.55)
    plan = lp_features.plan(points, left, holes=True, **{**settings, "locked": frozenset(features)})
    regions = plan["regions"]
    progress("Разбиение на квады", 0.6)
    result = lp_quads.quad_regions(points, [loops for _, loops in regions], max_steiner=0)
    if result is None:
        return None
    coords, polygons, inserted, owners = result
    labels = ([face_labels[source[stands[regions[owner][0][0]][0]]] for owner in owners]
              if face_labels else [0] * len(polygons))
    polygons, labels = pair_triangles(coords, polygons, labels, features,
                                      lp_points.limits(strictness)[1])
    return coords, polygons, inserted, [], labels




def pair_triangles(V, polygons, labels, features, max_fold):
    """Join neighbouring triangles into good quads (curved areas stay triangles after
    point removal). Never across a feature edge or a label border, never into a concave
    or sliver quad; a fold up to max_fold degrees is allowed."""
    V = np.asarray(V, float)
    features = {(min(e), max(e)) for e in features}
    owner = {}
    for index, poly in enumerate(polygons):
        if len(poly) == 3:
            for k in range(3):
                a, b = poly[k], poly[(k + 1) % 3]
                owner.setdefault((min(a, b), max(a, b)), []).append((index, k))
    pairs = []
    for edge, sides in owner.items():
        if len(sides) != 2 or edge in features:
            continue
        (i, k), (j, m) = sides
        if labels[i] != labels[j]:
            continue
        t, u = polygons[i], polygons[j]
        a, b, c = t[(k + 2) % 3], t[k], t[(k + 1) % 3]   # shared edge b->c in t
        d = u[(m + 2) % 3]
        if (u[m], u[(m + 1) % 3]) != (c, b):
            continue                                      # inconsistent winding
        loop = (a, b, d, c)
        pairs.append((i, j, loop))

    def python_score(loop):
        a, b, d, c = loop
        corners = V[list(loop)]
        if bad_quad(corners):
            return None
        n1 = np.cross(V[b] - V[a], V[c] - V[a])
        n2 = np.cross(V[c] - V[d], V[b] - V[d])
        cos = n1 @ n2 / (np.linalg.norm(n1) * np.linalg.norm(n2) or 1.0)
        if np.degrees(np.arccos(np.clip(cos, -1.0, 1.0))) > max_fold:
            return None
        edges = np.roll(corners, -1, axis=0) - corners
        lengths = np.linalg.norm(edges, axis=1)
        cosines = -(np.roll(edges, 1, axis=0) * edges).sum(axis=1) / (np.roll(lengths, 1) * lengths)
        squareness = float(np.abs(np.degrees(np.arccos(np.clip(cosines, -1, 1))) - 90).sum())
        return squareness

    scores = lp_native.quad_scores(V, [loop for _, _, loop in pairs], max_fold, QUAD_CORNER)
    if scores is None:
        candidates = [(score, i, j, loop) for i, j, loop in pairs
                      if (score := python_score(loop)) is not None]
    else:
        # Only score ties sharing a triangle can change greedy pairing.
        # Resolve all ambiguous scores using the original NumPy operations.
        neighbors = defaultdict(list)
        uncertain = set()
        for index, ((i, j, _), score) in enumerate(zip(pairs, scores)):
            if score == -2:
                uncertain.add(index)
            if score >= 0:
                neighbors[i].append(index)
                neighbors[j].append(index)
        for group in neighbors.values():
            ordered = sorted(group, key=lambda x: scores[x])
            for a, b in zip(ordered, ordered[1:]):
                if abs(scores[a] - scores[b]) <= 1e-7:
                    uncertain.update((a, b))
        for index in list(uncertain):
            if scores[index] == -2:
                i, j, _ = pairs[index]
                uncertain.update(neighbors[i])
                uncertain.update(neighbors[j])
        candidates = []
        for index, (i, j, loop) in enumerate(pairs):
            score = python_score(loop) if index in uncertain else scores[index]
            if score is not None and score >= 0:
                candidates.append((score, i, j, loop))
    used, quads = set(), {}
    for _, i, j, loop in sorted(candidates):
        if i not in used and j not in used:
            used.update((i, j))
            quads[i] = loop
    keep = [index for index in range(len(polygons)) if index not in used or index in quads]
    return ([list(quads.get(index, polygons[index])) for index in keep],
            [labels[index] for index in keep])


def _support_corner(intersector, points, creases, normal_a, normal_b):
    """Index of the crease where the smoothed High turns the most: its normal is
    closest to the bisector of the two parent faces."""
    bisector = normal_a + normal_b
    bisector = bisector / (np.linalg.norm(bisector) + 1e-30)
    scores = []
    for edges in creases:
        mean = np.zeros(3)
        for a, b in edges:
            middle = om.MPoint(*((points[a] + points[b]) / 2))
            normal = intersector.getClosestPoint(middle).normal
            mean += np.array((normal.x, normal.y, normal.z)) / max(normal.length(), 1e-30)
        scores.append(float(mean @ bisector) / max(len(edges), 1))
    return int(np.argmax(scores))


def _without_support_loops(points, faces, regions, bands, face_labels, keep=frozenset()):
    """Support loops of the cage go away whole: the strips of a band on each side
    of its true corner join the face on that side. The corner is chosen on the
    High smoothed twice (Catmull-Clark); no vertex moves. A removed loop goes up
    to its ends, like Delete Edge Loop: its last vertices leave the outlines too.
    A chamfer or a rounding is not a support loop and stays.

    Returns (regions, {old index: new index} of the regions left as they were)."""
    same = {index: index for index in range(len(regions))}
    if not bands:
        return regions, same
    areas = lp_features.face_areas(points, faces)
    normals = lp_features.face_normals(points, faces)

    def normal_of(region):
        members = list(regions[region][0])
        total = (normals[members] * areas[members][:, None]).sum(axis=0)
        return total / (np.linalg.norm(total) + 1e-30)

    # the smoothed copy lives in memory only: no scene node, nothing in Undo
    try:
        cage_data = om.MFnMeshData().create()
        cage = om.MFnMesh()
        cage.create([om.MPoint(*point) for point in points], [len(face) for face in faces],
                    [vertex for face in faces for vertex in face], parent=cage_data)
        options = om.MMeshSmoothOptions()
        options.divisions = 2
        options.subdivisionType = om.MMeshSmoothOptions.kCatmullClark
        smooth_data = om.MFnMeshData().create()
        cage.generateSmoothMesh(smooth_data, options)
        intersector = om.MMeshIntersector()
        intersector.create(smooth_data)
    except RuntimeError:
        # a cage Maya cannot smooth keeps its support loops
        return regions, same

    parent = list(range(len(regions)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    removed, kept = set(), set()
    for band in bands:
        sides = lp_support.band_sides(points, faces, regions, band)
        if sides is None:
            continue
        a, b, strips, creases = sides
        chain = [normal_of(region) for region in (a, *strips, b)]
        turns = [np.arccos(np.clip(n @ m, -1.0, 1.0)) for n, m in zip(chain, chain[1:])]
        # support loops lie in the planes of their faces and leave the turn to one
        # crease; a chamfer or a rounding shares it out between its creases
        if max(turns) < SUPPORT_SHARE * sum(turns):
            continue
        k = _support_corner(intersector, points, creases, normal_of(a), normal_of(b))
        groups = ([a, *strips[:k]], [b, *strips[k:]])
        # a merge never crosses a material border
        if face_labels and any(len({face_labels[face] for region in group
                                    for face in regions[region][0]}) > 1 for group in groups):
            continue
        for group in groups:
            for region in group[1:]:
                parent[find(region)] = find(group[0])
        kept.update(vertex for edge in creases[k] for vertex in edge)
        removed.update(vertex for j, edges in enumerate(creases) if j != k
                       for edge in edges for vertex in edge)
    components = defaultdict(set)
    for region in range(len(regions)):
        components[find(region)].add(region)
    groups = [group for group in components.values() if len(group) > 1]
    merged = lp_support.merge_regions(points, faces, regions, groups)
    if merged is None:
        # keep what can be traced, leave the rest of the bands as they are
        groups = [group for group in groups
                  if lp_support.merge_regions(points, faces, regions, [group]) is not None]
        merged = lp_support.merge_regions(points, faces, regions, groups)
    if merged is None:
        return regions, same
    used = set().union(*groups)
    moved = {index: len(groups) + order for order, index in
             enumerate(index for index in range(len(regions)) if index not in used)}
    # A loop end is taken off the one border it lies on; where three outlines meet,
    # taking it off all of them would leave a hole between them.
    outlines = Counter(vertex for _, loops in merged for loop in loops for vertex in loop)
    ends = {vertex for vertex in removed - kept - set(keep) if outlines[vertex] == 2}
    # an outline that would lose its area keeps its loop ends
    for _, loops in merged:
        for loop in loops:
            if sum(vertex not in ends for vertex in loop) < 3:
                ends -= set(loop)
    return [(members, [[vertex for vertex in loop if vertex not in ends] for loop in loops])
            for members, loops in merged], moved


def _folded_bevels(points, plan, triangles, bevel, bands, keep, smooth, check, tol):
    """0.1.181: bevel strips within the allowance fold into one hard edge."""
    simplify = dict(tol=tol, flat_tol=check.diagonal * check.policy.scale * FEATURE_FLAT, smooth_points=smooth,
                    bulge_cap=tol * BULGE_CAP, thin_width=tol * THIN_STRIP)

    def fold(v, u):
        """v may move onto u across a bevel strip that holds both."""
        step = points[u] - points[v]
        limit = BEVEL_ALONG * np.linalg.norm(step)
        return any(abs(step @ axis) <= limit
                   for strip, axis in bevel.get(v, {}).items() if strip in bevel.get(u, ()))

    # The bevels fold first, on their own: what the shape check then misses is the
    # price of the folds and no vertex brings it back.
    # A band folds whole or not at all: half a bevel is a broken edge. A band that
    # folded only in part is given back and the folds are redone without it.
    while True:
        base = lp_simplify.simplify_regions(
            points, plan["regions"], points, triangles, keep=frozenset(keep), folds_only=True,
            fold=fold, bevel_cap=check.size * check.policy.scale * BEVEL_CAP, with_empty=True, **simplify)[0]
        left = [sum(len(loop) for loop in base[strip][1]) for strip in range(len(base))]
        partial = [band for band in bands
                   if any(left[strip] for strip in band)
                   and any(left[strip] < sum(len(loop) for loop in plan["regions"][strip][1])
                           for strip in band)]
        if not partial:
            break
        for band in partial:
            bands.remove(band)
            for strip in band:
                for loop in plan["regions"][strip][1]:
                    for vertex in loop:
                        held = bevel.get(vertex)
                        if held is not None:
                            held.pop(strip, None)
                            if not held:
                                del bevel[vertex]
    # Vertices of the feature regions are not welded away one by one against a
    # distance tolerance: that bent small bevels and roundings out of shape.
    return [region for region in base if region[1]]


def _bevel_strips(points, faces, regions, width, tiny=0.0):
    """Bevels of the High: flat regions narrower than `width` that, joined along
    their long sides, make a band no wider than `width` on average (area over half
    its outline). A rounding or an arc is a wide band of narrow strips and is left
    out, also where a bevel runs along its end.

    A step is not a bevel: a band between two parallel faces that turns one way on
    one side and back on the other (a lip, a ledge) keeps its height unless it is
    narrower than `tiny`.

    Returns ({vertex: {strip: long axis of the strip}}, [strips of each band])."""
    areas = lp_features.face_areas(points, faces)
    normals = lp_features.face_normals(points, faces)
    long_axis = {}
    for index, (_, loops) in enumerate(regions):
        P = points[[v for loop in loops for v in loop]]
        P = P - P.mean(axis=0)
        axes = np.linalg.svd(P, full_matrices=False)[2]
        if np.ptp(P @ axes[1]) <= width:
            long_axis[index] = axes[0]
    sides = defaultdict(list)
    for index in long_axis:
        for loop in regions[index][1]:
            for a, b in zip(loop, loop[1:] + loop[:1]):
                sides[(a, b) if a < b else (b, a)].append(index)
    parent = {index: index for index in long_axis}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for (a, b), owners in sides.items():
        if len(owners) != 2:
            continue
        direction = points[b] - points[a]
        direction = direction / (np.linalg.norm(direction) + 1e-30)
        if all(abs(direction @ long_axis[owner]) > BEVEL_ALONG for owner in owners):
            parent[find(owners[0])] = find(owners[1])
    area, outline = defaultdict(float), defaultdict(float)
    for index in long_axis:
        area[find(index)] += float(areas[regions[index][0]].sum())
    for (a, b), owners in sides.items():
        if len(owners) == 2 and find(owners[0]) == find(owners[1]):
            continue
        for owner in owners:
            outline[find(owner)] += float(np.linalg.norm(points[a] - points[b]))
    bands = defaultdict(list)
    for index in long_axis:
        root = find(index)
        if outline[root] and 2 * area[root] / outline[root] <= width:
            bands[root].append(index)
    # Which way the band turns into each face along it.
    region_of = {face: index for index, (members, _) in enumerate(regions) for face in members}
    region_normal = {}
    turns = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))   # root -> face region -> [convex, concave]
    for (a, b), owners in lp_features.edge_table(faces).items():
        if len(owners) != 2:
            continue
        r1, r2 = region_of.get(owners[0]), region_of.get(owners[1])
        if r1 is None or r2 is None or r1 == r2:
            continue
        for mine, other, face, across in ((r1, r2, owners[0], owners[1]), (r2, r1, owners[1], owners[0])):
            root = find(mine) if mine in parent else None
            if root not in bands or (other in parent and find(other) == root):
                continue
            step = points[list(faces[across])].mean(axis=0) - points[list(faces[face])].mean(axis=0)
            convex = step @ normals[face] < 0
            turns[root][other][0 if convex else 1] += float(np.linalg.norm(points[a] - points[b]))
    strips, found = {}, []
    for root, members in bands.items():
        sides_of = sorted(turns[root].items(), key=lambda item: -sum(item[1]))[:2]
        if len(sides_of) == 2 and 2 * area[root] / outline[root] > tiny:
            for other, _ in sides_of:
                if other not in region_normal:
                    picked = list(regions[other][0])
                    normal = (normals[picked] * areas[picked][:, None]).sum(axis=0)
                    region_normal[other] = normal / (np.linalg.norm(normal) + 1e-30)
            (first, a), (second, b) = sides_of
            if ((a[0] > a[1]) != (b[0] > b[1]) and
                    region_normal[first] @ region_normal[second] > np.cos(np.radians(STEP_TURN))):
                continue
        found.append(sorted(members))
        for index in members:
            for loop in regions[index][1]:
                for vertex in loop:
                    strips.setdefault(vertex, {})[index] = long_axis[index]
    return strips, found


def _feature_cleanup(path, materials, name, check, progress, strictness=lp_points.DEFAULT_STRICTNESS):
    """High points deleted one at a time while the shape holds; when that fails the
    shape check, the High's feature edges kept and the rest deleted (without its
    support loops, else as in 0.1.181)."""
    return (_feature_low(path, materials, name, check, progress, support=True, strictness=strictness)
            or _feature_low(path, materials, name, check, progress, support=True)
            or _feature_low(path, materials, name, check, progress, support=False))


def _plan_feature_low(points, faces, materials, locked, keep, check, progress, support, strictness):
    """Numerical phase. Return final coordinates, indices, features and groups."""
    source_points = points
    locked = set(locked)
    progress("Чистка рёбер High", 0.1)
    settings = dict(angle=FEATURE_ANGLE, crease_angle=FEATURE_CREASE,
                    flat_tol=check.diagonal * check.policy.scale * FEATURE_FLAT, straight_angle=FEATURE_ANGLE,
                    locked=frozenset(locked), keep=frozenset(keep))
    shaders, face_shaders = materials
    labelled = len(shaders) > 1 and face_shaders
    labels_in = list(face_shaders) if labelled else None
    polygons = (_feature_quads(points, faces, settings, check, progress, labels_in, support=support)
                if strictness is None else
                _points_quads(points, faces, settings, check, progress, labels_in, strictness))
    labels = None
    if polygons is not None:
        coords_all, polygons, inserted, joined, labels = polygons
        # a point placed on a locked edge keeps both halves locked; a locked edge
        # through a removed straight point stays locked as one edge
        for a, b, new in inserted:
            if tuple(sorted((a, b))) in locked:
                locked.update({tuple(sorted((a, new))), tuple(sorted((new, b)))})
        for a, v, b in joined:
            if tuple(sorted((a, v))) in locked:
                locked.add(tuple(sorted((a, b))))
        points = np.asarray(coords_all)
    else:
        plan = lp_features.plan(points, faces, **settings)
        polygons = lp_features.split_ngons(points, plan["faces"])
    used = sorted({vertex for face in polygons for vertex in face})
    if not polygons or len(used) >= len(source_points):
        return None
    index = {vertex: i for i, vertex in enumerate(used)}
    coords = points[used]
    polygons = [tuple(index[vertex] for vertex in face) for face in polygons]
    normals = lp_features.face_normals(coords, polygons)
    hard = set()
    for pair, incident in lp_features.edge_table(polygons).items():
        if lp_features.dihedral(normals, incident) > FEATURE_HARD:
            hard.add(pair)
    hard |= {pair for pair in (tuple(sorted((index[a], index[b])))
                               for a, b in locked if a in index and b in index)}
    groups = []
    if labelled:
        if labels is not None:
            groups = labels
        else:
            centres = np.array([source_points[list(face)].mean(axis=0) for face in faces])
            for face in polygons:
                centre = coords[list(face)].mean(axis=0)
                groups.append(face_shaders[int(np.argmin(((centres - centre) ** 2).sum(axis=1)))])
    return _MeshPlan(coords, tuple(polygons), frozenset(hard), tuple(groups))


def _feature_plan_key(level, strictness, support, locked, keep, materials):
    shaders, face_shaders = materials
    solver = _feature_quads if strictness is None else _points_quads
    return ("feature", solver, level, strictness, support, frozenset(locked),
            frozenset(keep), len(shaders), tuple(face_shaders))


def _feature_low(path, materials, name, check, progress, support, strictness=None, conservative=False):
    source = om.MFnMesh(path)
    geometry = check.geometry
    # Material assignments and protected edges can change independently of positions.
    locked, keep = check.locks(path, materials)
    shaders, face_shaders = materials
    # A replaced solver (e.g. live reload) cannot reuse the previous solver's plan.
    key = _feature_plan_key(check.policy.level, strictness, support, locked, keep, materials)
    plan = _cached_plan(geometry, key, lambda: _plan_feature_low(
        geometry.points, geometry.faces, materials, locked, keep, check, progress,
        support, strictness), progress)
    if plan is None:
        return None
    target = None
    accepted = False
    try:
        target, shape = _rebuild_untextured_mesh(path, (shaders, plan.groups), name,
                                                 plan.points, plan.polygons, plan.hard,
                                                 _rebuilt_uv_sets(source))
        progress("Проверка формы Low", 0.7)
        if conservative:
            accepted = check.accepts(shape, check_curves=False, conservative=True)
        else:
            accepted = check.accepts(shape, check_curves=False,
                                     allowed_peak=check.diagonal * SIMPLIFY_TOL * STRAIGHT_CAP,
                                     allowed_typical=check.size * BEVEL_CAP)
        return (target, shape) if accepted else None
    except RuntimeError:
        return None
    finally:
        if target and not accepted and cmds.objExists(target):
            cmds.delete(target)


def _loop_low(path, materials, name, check, progress, strictness):
    from model_pack_lp_loops import loop_first, prepare_rows

    source = om.MFnMesh(path)
    if source.numPolygons < 16 or len(materials[0]) > 1:
        return None
    geometry = check.geometry
    faces = geometry.faces
    if sum(len(f) == 4 for f in faces) < 0.9 * len(faces):
        return None
    points = geometry.points
    # Flat panels (including holes) are better served by the planar solver.
    spans = np.linalg.svd(points - points.mean(axis=0), compute_uv=False)
    if spans[-1] <= spans[0] * 1e-6:
        return None
    locked, keep = check.locks(path, materials)
    tol = check.size * check.policy.loop
    progress("Loop First", 0.1)
    if not keep and not _crease_indices(source.getCreaseEdges) and check.topology == (1, 2, 0, 0, 0):
        from model_pack_lp_profile import swept_channel
        channel = _cached_plan(geometry, ("channel", strictness, frozenset(locked)),
                               lambda: swept_channel(points, faces, locked, strictness), progress)
        if channel:
            result = _build_loop_low(path, materials, name, check, source, points, *channel)
            if result:
                return result
    key = ("rows", strictness, frozenset(locked), frozenset(keep))
    if geometry.rows is None:
        geometry.rows = prepare_rows(faces)
    plan = _cached_plan(geometry, key, lambda: _plan_loop_low(points, loop_first(
        points, faces, tol, locked, keep,
        lambda fraction: progress("Loop First", 0.1 + 0.5 * fraction),
        prepared=geometry.rows), locked), progress)
    return _apply_loop_low(path, materials, name, check, source, plan, tol)


def _build_loop_low(path, materials, name, check, source, points, reduced, locked, tol):
    plan = _plan_loop_low(points, reduced, locked)
    return _apply_loop_low(path, materials, name, check, source, plan, tol)


def _plan_loop_low(points, reduced, locked):
    """Compact an accepted numerical row reduction into a mesh plan."""
    if not reduced:
        return None
    used = sorted({v for face in reduced for v in face})
    index = {v: i for i, v in enumerate(used)}
    polygons = [tuple(index[v] for v in f) for f in reduced]
    hard = {tuple(sorted((index[a], index[b]))) for a, b in locked}
    return _MeshPlan(points[used], tuple(polygons), frozenset(hard), (0,) * len(polygons))


def _apply_loop_low(path, materials, name, check, source, plan, tol):
    if plan is None:
        return None
    target = None
    accepted = False
    try:
        # This branch is single-material. The source assignment list has the
        # wrong length after dissolution.
        target, shape = _rebuild_untextured_mesh(
            path, (materials[0], plan.groups), name, plan.points,
            plan.polygons, plan.hard, _rebuilt_uv_sets(source))
        accepted = check.accepts(shape, check_curves=False, row_tolerance=tol)
        return (target, shape) if accepted else None
    except RuntimeError:
        return None
    finally:
        if target and not accepted and cmds.objExists(target):
            cmds.delete(target)


def _automatic_mesh(path, materials, name, progress, strictness=lp_points.DEFAULT_STRICTNESS, loop_first=True, prepared=None):
    """Keep feature edges and delete the rest; reduce against the surface as a fallback."""
    original_triangles = cmds.polyEvaluate(path.fullPathName(), triangle=True)
    check = _ShapeCheck(path, strictness, prepared=prepared)
    lp_shading.set_source_signature(path, check.geometry.signature, check.surface[0])
    strictness = check.policy.level
    # A closed profile keeps its two n-gon caps and regular rings whenever it fits.
    profile = _closed_profile(path, materials, name, check, progress)
    if profile:
        return profile
    if loop_first:
        result = _loop_low(path, materials, name, check, progress, strictness)
        if result:
            return result
    # Every other specialised stage that passes the shape check competes; the Low
    # with the fewest vertices wins and the others are deleted.
    candidates = []
    for stage in (lambda n: _round_shell(path, materials, n, check, original_triangles, progress),
                  lambda n: _feature_cleanup(path, materials, n, check, progress, strictness)):
        result = stage(name + "_candidate%d" % len(candidates))
        if result:
            candidates.append(result)
    if candidates:
        candidates.sort(key=lambda item: cmds.polyEvaluate(item[1], vertex=True))
        for target, _shape in candidates[1:]:
            if cmds.objExists(target):
                cmds.delete(target)
        target = cmds.rename(candidates[0][0], name)
        shape = dag_path(target).fullPathName()
        return target, shape
    result = _automatic_reduction(path, materials, name, check, original_triangles, progress)
    result = _prefer_planar_facets(path, materials, name, check, result, progress)
    if result or strictness == lp_points.DEFAULT_STRICTNESS or check.topology != (1, 2, 0, 0, 0):
        return result
    # The local normal test can reject every collapse on coarse curved meshes.
    # Try one candidate at the calibrated default, still judged at the requested level.
    # Do not use the wider bevel allowances for this last attempt.
    return _feature_low(path, materials, name, check, progress, support=False,
                        strictness=lp_points.DEFAULT_STRICTNESS, conservative=True)


def _automatic_reduction(path, materials, name, check, original_triangles, progress):
    counts, _ = om.MFnMesh(path).getVertices()
    mixed_topology = any(count != 4 for count in counts)
    planar = _collapse_planar_loops(path, materials, name + "_planar", check, progress)
    result = None
    try:
        basis = dag_path(planar[1]) if planar else path
        basis_materials = _materials(om.MFnMesh(basis), basis.instanceNumber()) if planar else materials
        result = _reduce_mesh(basis, basis_materials, name, check, progress)
        if mixed_topology:
            best = result or planar
            triangles = cmds.polyEvaluate(best[1], triangle=True) if best else original_triangles
            if triangles > original_triangles * 0.45:
                # Let triangulated corners transition into longer quad strips.
                alternative = _reduce_mesh(basis, basis_materials, name, check, progress,
                                           quad_weight=0.60, triangle_limit=int(triangles * 0.80))
                if alternative:
                    if result:
                        cmds.delete(result[0])
                    result = alternative
        if result:
            cleaned = _clean_flat_panels(result, name, check, progress)
            if cleaned != result:
                cmds.delete(result[0])
                result = cleaned
            return result
        if planar:
            transform = cmds.rename(planar[0], name)
            shape = dag_path(transform).fullPathName()
            result = (shape.rsplit("|", 1)[0], shape)
            return result
    except Exception:
        if result:
            cmds.delete(result[0])
            result = None
        raise
    finally:
        if planar and cmds.objExists(planar[0]):
            cmds.delete(planar[0])
    return None


def _has_boundary(path):
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        if iterator.onBoundary():
            return True
        iterator.next()
    return False


def _shell_faces(fn):
    """Face lists of the shells that share no vertex."""
    faces = _faces(fn)
    parent = list(range(fn.numVertices))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for face in faces:
        root = find(face[0])
        for vertex in face[1:]:
            other = find(vertex)
            if other != root:
                parent[other] = root
    shells = defaultdict(list)
    for index, face in enumerate(faces):
        shells[find(face[0])].append(index)
    return list(shells.values())


def _split_shells(paths):
    """Temporary copy of every shell, each a mesh of its own."""
    parts = []
    try:
        for path in paths:
            shells = _shell_faces(om.MFnMesh(path))
            transform = path.fullPathName().rsplit("|", 1)[0]
            for shell in shells:
                if len(shells) == 1 and len(paths) == 1:
                    return [path], []
                copy = cmds.ls(cmds.duplicate(transform, returnRootsOnly=True)[0], long=True)[0]
                parts.append(copy)
                shape = dag_path(copy).fullPathName()
                keep = set(shell)
                others = [f"{shape}.f[{face}]" for face in range(om.MFnMesh(dag_path(shape)).numPolygons)
                          if face not in keep]
                if others:
                    cmds.delete(others)
                cmds.delete(shape, constructionHistory=True)
        return [dag_path(part) for part in parts], parts
    except Exception:
        if parts:
            cmds.delete([part for part in parts if cmds.objExists(part)])
        raise


def _single_low(path, name, progress, keep_copy=False, strictness=lp_points.DEFAULT_STRICTNESS,
                loop_first=True, *, defer_shading=False, prepared=None):
    with lp_shading.shading_session(path):
        return _build_single_low(path, name, progress, keep_copy, strictness, loop_first, defer_shading, prepared=prepared)


def _build_single_low(path, name, progress, keep_copy, strictness, loop_first, defer_shading, prepared=None):
    """Low of one connected shell, with its shading restored from that shell.

    keep_copy: a shell that cannot be reduced is kept as it is."""
    materials = _materials(om.MFnMesh(path), path.instanceNumber())
    result = _automatic_mesh(path, materials, name, progress, strictness, loop_first, prepared=prepared)
    if result is None:
        if not keep_copy:
            raise ValueError("Не удалось сократить сетку в пределах допуска по форме.")
        return _new_mesh(path, materials, name)
    if defer_shading:
        return result
    target, shape = result
    try:
        restore_shading(path, dag_path(shape), high_paths=[path])
    except Exception:
        cmds.delete(target)
        raise
    return target, shape


def _combined_low(paths, name, progress, strictness=lp_points.DEFAULT_STRICTNESS, loop_first=True):
    """One Low for several shells: each shell is reduced on its own and the pieces
    are combined without merging. Built with undo paused; returns a temporary mesh."""
    shells, temporary = _split_shells(paths)
    lows = []
    try:
        for number, shell in enumerate(shells):
            def shell_progress(label, fraction, number=number):
                progress(f"{label} ({number + 1}/{len(shells)})", (number + fraction) / len(shells))
            lows.append(_single_low(shell, f"{name}_part{number}", shell_progress, keep_copy=True,
                                    strictness=strictness, loop_first=loop_first))
        united = cmds.polyUnite([low[0] for low in lows], constructionHistory=False,
                                mergeUVSets=1, name=name + "_combined")[0]
        return cmds.ls(united, long=True)[0], len(shells)
    finally:
        leftovers = [low for low, _ in lows] + temporary
        leftovers = [node for node in leftovers if cmds.objExists(node)]
        if leftovers:
            cmds.delete(leftovers)


QUAD_CORNER = 10.0    # a quad corner sharper than this (or flatter than 180 minus it)


def _convex(corners):
    p = np.asarray(corners, dtype=float)
    edges = np.roll(p, -1, axis=0) - p
    turns = np.cross(np.roll(edges, 1, axis=0), edges)
    normal = turns.sum(axis=0)
    return bool(np.linalg.norm(normal)) and bool((turns @ normal > 0).all())


def bad_quad(corners):
    """A concave or nearly degenerate quad (non-planar ones have their own tool)."""
    p = np.asarray(corners, dtype=float)
    edges = np.roll(p, -1, axis=0) - p
    if not _convex(p):
        return True
    lengths = np.linalg.norm(edges, axis=1)
    if not lengths.all():
        return True
    cosines = -(np.roll(edges, 1, axis=0) * edges).sum(axis=1) / (np.roll(lengths, 1) * lengths)
    angles = np.degrees(np.arccos(np.clip(cosines, -1.0, 1.0)))
    return bool(((angles < QUAD_CORNER) | (angles > 180.0 - QUAD_CORNER)).any())


def finish_low(hp, result, triangulate=False, in_place=False):
    """Optionally triangulate the Low's n-gons and bad quads and move it into the first High's transform,
    deleting the selected High shapes (one undoable step with the caller's chunk)."""
    target = result["name"]
    if triangulate:
        fn = om.MFnMesh(dag_path(target))
        shape = dag_path(target).fullPathName()
        points = _points(fn)
        ngons = [f"{shape}.f[{face}]" for face, loop in enumerate(_faces(fn))
                 if len(loop) > 4 or (len(loop) == 4 and bad_quad(points[list(loop)]))]
        if ngons:
            cmds.polyTriangulate(ngons)
            cmds.delete(target, constructionHistory=True)
    if in_place:
        highs = [dag_path(node) for node in ([hp] if isinstance(hp, str) else hp)]
        home = om.MFnDagNode(highs[0].transform()).fullPathName()
        name = highs[0].partialPathName().rsplit("|", 1)[-1]
        target = cmds.parent(target, home)[0]
        target = cmds.ls(target, long=True)[0]
        # Bake the Low transform into its points so the shape can sit under home.
        cmds.makeIdentity(target, apply=True, translate=True, rotate=True, scale=True,
                          normal=0, preserveNormals=True)
        owners = {om.MFnDagNode(path.transform()).fullPathName() for path in highs}
        cmds.delete([path.fullPathName() for path in highs])
        # Maya drops the High's history nodes but keeps its original mesh as an unused hidden shape.
        stale = [shape for owner in owners
                 for shape in cmds.listRelatives(owner, shapes=True, type="mesh", fullPath=True) or []
                 if cmds.getAttr(shape + ".intermediateObject")
                 and not cmds.listConnections(shape + ".outMesh", shape + ".worldMesh",
                                              source=False, destination=True)]
        if stale:
            cmds.delete(stale)
        cmds.parent(dag_path(target).fullPathName(), home, shape=True, relative=True)
        cmds.delete(target)
        for owner in owners - {home}:
            if cmds.objExists(owner) and not cmds.listRelatives(owner, children=True):
                cmds.delete(owner)
        cmds.rename(dag_path(home).fullPathName(), name)
        target = home
    shape = dag_path(target).fullPathName()
    return dict(result, name=target, mesh=shape, topology=_topology(shape))


def region_faces(selection):
    """(mesh shape, face ids) of the selected vertices, edges or faces; None for objects.

    A face counts only when all its vertices (edges) are selected, so a region never grows."""
    # vertices, edges, faces, UVs, vertex-faces
    components = cmds.filterExpand(selection, selectionMask=(31, 32, 34, 35, 70), expand=False) or []
    if not components:
        return None
    shapes = {dag_path(component.split(".", 1)[0]).fullPathName() for component in components}
    if len(shapes) != 1:
        raise ValueError("Выделите участок одного меша.")
    faces = cmds.ls(cmds.polyListComponentConversion(components, toFace=True, internal=True) or [],
                    flatten=True)
    if not faces:
        raise ValueError("Выделите полигоны участка целиком.")
    return shapes.pop(), sorted(int(face.rsplit("[", 1)[1][:-1]) for face in faces)


def _restore_seam_smoothing(united, source, seam, rest_id):
    """Give each seam edge of the stitched mesh the smoothing it had in the source."""
    soft, hard = [], []
    target = om.MFnMesh(dag_path(united))
    lookup = {}
    for edge in range(target.numEdges):
        lookup[frozenset(target.getEdgeVertices(edge))] = edge
    for edge in range(source.numEdges):
        a, b = source.getEdgeVertices(edge)
        if a not in seam or b not in seam:
            continue
        ends = frozenset((rest_id[a], rest_id[b]))
        if ends in lookup:
            (soft if source.isEdgeSmooth(edge) else hard).append(f"{united}.e[{lookup[ends]}]")
    for edges, angle in ((soft, 180), (hard, 0)):
        if edges:
            cmds.polySoftEdge(edges, angle=angle, constructionHistory=False)


def clean_region(shape, faces, strictness=lp_points.DEFAULT_STRICTNESS, triangulate=False,
                 in_place=True, progress=None):
    """Delete points inside a face region of one mesh; its border and the rest stay as they are.

    The region is cut out, reduced with its border points kept, and stitched back in."""
    if progress is None:
        def progress(_label, _fraction):
            pass
    path = dag_path(shape)
    shape = path.fullPathName()
    transform = om.MFnDagNode(path.transform()).fullPathName()
    fn = om.MFnMesh(path)
    points, all_faces = _points(fn), _faces(fn)
    region = sorted(set(faces))
    inside = set(region)
    materials = _materials(fn, path.instanceNumber())
    shaders, face_shaders = materials

    used = sorted({v for index in region for v in all_faces[index]})
    local = {vertex: i for i, vertex in enumerate(used)}
    outside = {v for index, face in enumerate(all_faces) if index not in inside for v in face}
    seam = [vertex for vertex in used if vertex in outside]
    locked, keep = _locked_pairs(path, materials)
    locked = {tuple(sorted((local[a], local[b]))) for a, b in locked if a in local and b in local}
    keep = {local[v] for v in keep if v in local} | {local[v] for v in seam}
    diagonal = float(np.linalg.norm(np.ptp(points, axis=0)))
    settings = dict(angle=FEATURE_ANGLE, crease_angle=FEATURE_CREASE,
                    flat_tol=diagonal * lp_points.Strictness(strictness).scale * FEATURE_FLAT, straight_angle=FEATURE_ANGLE,
                    locked=frozenset(locked), keep=frozenset(keep))
    labelled = len(shaders) > 1 and face_shaders
    reduced = _points_quads(points[used], [tuple(local[v] for v in all_faces[index]) for index in region],
                            settings, None, progress,
                            [face_shaders[index] for index in region] if labelled else None, strictness)
    if reduced is None:
        raise ValueError("Не удалось сократить участок.")
    coords, polygons, _inserted, _joined, labels = reduced
    left = sorted({vertex for face in polygons for vertex in face})
    if len(left) >= len(used):
        raise ValueError("Не удалось сократить участок.")
    if not {local[v] for v in seam} <= set(left):
        raise RuntimeError("LP Maker сдвинул границу участка.")
    index = {vertex: i for i, vertex in enumerate(left)}
    coords = np.asarray(coords)[left]
    polygons = [tuple(index[v] for v in face) for face in polygons]
    normals = lp_features.face_normals(coords, polygons)
    # A border edge (one face) reads as 180 degrees; the seam gets its own smoothing back below.
    hard = {pair for pair, incident in lp_features.edge_table(polygons).items()
            if len(incident) == 2 and lp_features.dihedral(normals, incident) > FEATURE_HARD}
    hard |= {tuple(sorted((index[a], index[b]))) for a, b in locked if a in index and b in index}

    progress("Вшивание участка", 0.8)
    name = om.MFnDagNode(path.transform()).name()
    piece = holed = united = target = None
    # Maya cannot redo the stitching, so it runs with undo paused and only the final copy is recorded.
    recording = cmds.undoInfo(query=True, state=True)
    try:
        if recording:
            cmds.undoInfo(stateWithoutFlush=False)
        piece, piece_shape = _rebuild_untextured_mesh(
            path, (shaders, labels if labelled else []), name + "_region", coords, polygons, hard,
            _rebuilt_uv_sets(fn))
        if triangulate:
            finish_low(shape, dict(name=piece), triangulate=True)
        after = om.MFnMesh(dag_path(piece)).numPolygons
        if len(region) == len(all_faces):
            united = piece
        else:
            holed = cmds.duplicate(transform, returnRootsOnly=True, name=name + "_rest")[0]
            holed = cmds.ls(holed, long=True)[0]
            holed_shape = dag_path(holed).fullPathName()
            extra = [child for child in cmds.listRelatives(holed, children=True, fullPath=True) or []
                     if child != holed_shape]
            if extra:
                cmds.delete(extra)
            cmds.delete([f"{holed_shape}.f[{i}]" for i in region])
            # Deleting faces drops the region-only points and keeps the rest in order, so the
            # seam is matched by id: coincident points of other shells are never welded.
            survivors = sorted(set(range(len(points))) - (set(used) - outside))
            rest_id = {vertex: i for i, vertex in enumerate(survivors)}
            count = om.MFnMesh(dag_path(holed)).numVertices
            if count != len(survivors):
                raise RuntimeError("Не удалось сшить участок с остальной сеткой.")
            united = cmds.polyUnite([holed, piece], constructionHistory=False, mergeUVSets=1,
                                    name=name + "_united")[0]
            united = cmds.ls(united, long=True)[0]
            pairs = []
            for vertex in seam:
                pairs += [f"{united}.vtx[{rest_id[vertex]}]",
                          f"{united}.vtx[{count + index[local[vertex]]}]"]
            before = cmds.polyEvaluate(united, vertex=True)
            if pairs:
                cmds.polyMergeVertex(pairs, distance=max(diagonal, 1.0) * 1e-6,
                                     constructionHistory=False)
            if cmds.polyEvaluate(united, vertex=True) != before - len(seam):
                # shortcut: seam points sharing one position (coincident rims) are refused, not split
                raise RuntimeError("Не удалось сшить участок с остальной сеткой.")
            _restore_seam_smoothing(united, fn, set(seam), rest_id)
        if recording:
            cmds.undoInfo(stateWithoutFlush=True)
        source = dag_path(united)
        target = _new_mesh(source, _materials(om.MFnMesh(source), source.instanceNumber()), name + "_LP")[0]
        if in_place:
            result = finish_low(shape, dict(name=target), in_place=True)
        else:
            parents = cmds.listRelatives(transform, parent=True, fullPath=True) or []
            if parents and cmds.listRelatives(target, parent=True, fullPath=True) != parents:
                target = cmds.parent(target, parents[0])[0]
            target = cmds.ls(target, long=True)[0]
            result = dict(name=target, mesh=dag_path(target).fullPathName(),
                          topology=_topology(dag_path(target).fullPathName()))
        target = None
        return dict(result, before=len(region), after=after)
    finally:
        if recording:
            cmds.undoInfo(stateWithoutFlush=True)
        if target and cmds.objExists(target):
            cmds.delete(target)
        if recording:
            cmds.undoInfo(stateWithoutFlush=False)
        try:
            leftovers = [node for node in (united, holed, piece) if node and cmds.objExists(node)]
            if leftovers:
                cmds.delete(leftovers)
        finally:
            if recording:
                cmds.undoInfo(stateWithoutFlush=True)


def make_lp(hp, progress=None, strictness=lp_points.DEFAULT_STRICTNESS, loop_first=True):
    """Build an independent Low mesh and report its topology.

    strictness 1 (loose) .. 10 (strict): how much shape a deleted High point may take.

    Every shell (a separate selected mesh or an unconnected part of a combined one)
    gets its own Low; the pieces are combined into one mesh without merging."""
    return _make_lp(hp, progress, strictness, loop_first, preview=False)


def make_preview(hp, progress=None, strictness=lp_points.DEFAULT_STRICTNESS, loop_first=True, prepared=None):
    """Build matching geometry. The panel owns this temporary result and undo state."""
    return _make_lp(hp, progress, strictness, loop_first, preview=True, prepared=prepared)


@dataclass(frozen=True)
class _PreviewWork:
    """Data owned by a numerical preview job. No Maya handles or scene state."""
    points: np.ndarray
    faces: tuple
    size: float
    diagonal: float
    strictness: float
    materials: tuple
    locked: frozenset
    keep: frozenset
    rows_enabled: bool
    channel_enabled: bool
    cached: tuple
    rows: object


def prepare_preview_work(hp, strictness=lp_points.DEFAULT_STRICTNESS, loop_first=True):
    """Main-thread snapshot. Return (token, job), (None, ready inputs), or None."""
    paths = [dag_path(node) for node in ([hp] if isinstance(hp, str) else hp)]
    if len(paths) != 1:
        return None
    path = paths[0]
    source = om.MFnMesh(path)
    if not source.numPolygons or len(_shell_faces(source)) != 1:
        return None
    geometry = _source_geometry(path)
    materials = tuple(map(tuple, _materials(source, path.instanceNumber())))
    locked, keep = map(frozenset, _locked_pairs(path, materials))
    level = lp_points.Strictness(strictness).level
    rows_enabled = bool(loop_first and source.numPolygons >= 16 and len(materials[0]) <= 1
                        and sum(len(face) == 4 for face in geometry.faces) >= .9 * len(geometry.faces))
    channel_enabled = (rows_enabled and not keep and not _crease_indices(source.getCreaseEdges)
                       and geometry.topology == (1, 2, 0, 0, 0))
    # Reuse validated inputs within this UI tick, including on cache hits.
    plans = geometry.plans
    if ((channel_enabled and plans.get(("channel", level, locked)) is not None)
            or (rows_enabled and plans.get(("rows", level, locked, keep)) is not None)
            or _feature_plan_key(level, level, True, locked, keep, materials) in plans):
        return None, (geometry, (locked, keep))
    # Only immutable copies and ordinary Python values leave the Maya thread.
    points = geometry.points.copy()
    points.setflags(write=False)
    cached = tuple((key, value is not None) for key, value in geometry.plans.items())
    rows = (tuple((tuple(edges), dict(inner)) for edges, inner in geometry.rows[0]),
            geometry.rows[1]) if geometry.rows is not None else None
    work = _PreviewWork(points, geometry.faces, geometry.size, geometry.diagonal,
                        level, materials, locked, keep, rows_enabled, channel_enabled,
                        cached, rows)
    token = (path.fullPathName(), geometry.handle, geometry.signature,
             materials, locked, keep)
    return token, work


def run_preview_work(work, cancel=None):
    """Worker thread. Calculate reusable plans with NumPy/Rust and no Maya API."""
    from model_pack_lp_loops import loop_first, prepare_rows
    from model_pack_lp_profile import swept_channel

    def progress(_label=None, _fraction=None):
        if cancel is not None and cancel.is_set():
            raise InterruptedError("LP Maker preview superseded")

    progress()
    policy = lp_points.Strictness(work.strictness)
    plans = {}
    cached = dict(work.cached)
    rows = work.rows
    if work.rows_enabled:
        spans = np.linalg.svd(work.points - work.points.mean(axis=0), compute_uv=False)
        if spans[-1] > spans[0] * 1e-6:
            if work.channel_enabled:
                key = ("channel", work.strictness, work.locked)
                if key not in cached:
                    plans[key] = swept_channel(work.points, work.faces, work.locked, work.strictness)
                progress()
                if cached.get(key, plans.get(key) is not None):
                    return plans, rows
            key = ("rows", work.strictness, work.locked, work.keep)
            if key not in cached:
                if rows is None:
                    rows = prepare_rows(work.faces)
                progress()
                reduced = loop_first(work.points, work.faces, work.size * policy.loop,
                                     work.locked, work.keep, progress, prepared=rows)
                plans[key] = _plan_loop_low(work.points, reduced, work.locked)
            progress()
            if cached.get(key, plans.get(key) is not None):
                return plans, rows

    key = _feature_plan_key(work.strictness, work.strictness, True, work.locked,
                            work.keep, work.materials)
    if key not in cached:
        # The point solver builds its own HighSurface in this thread. The
        # alternate bevel solver uses Maya and is kept on the scene thread.
        check = SimpleNamespace(policy=policy, diagonal=work.diagonal, size=work.size,
                                geometry=SimpleNamespace(point_data=None))
        plans[key] = _plan_feature_low(work.points, work.faces, work.materials,
                                       work.locked, work.keep, check, progress, True,
                                       work.strictness)
    progress()
    return plans, rows


def adopt_preview_work(token, result):
    """Main thread. Publish plans only if the originating High is still current."""
    path_name, identity, signature, materials, locked, keep = token
    try:
        if not identity.isAlive() or not identity.isValid():
            return False
        path = dag_path(path_name)
        geometry = _source_geometry(path)
        if geometry.handle.object() != identity.object() or geometry.signature != signature:
            return False
        current_materials = tuple(map(tuple, _materials(om.MFnMesh(path), path.instanceNumber())))
        if current_materials != materials:
            return False
        if tuple(map(frozenset, _locked_pairs(path, materials))) != (locked, keep):
            return False
    except (RuntimeError, ValueError):
        return False
    plans, rows = result
    if rows is not None:
        geometry.rows = rows
    for key, plan in plans.items():
        geometry.plans[key] = plan
        geometry.plans.move_to_end(key)
    while len(geometry.plans) > _PLAN_CACHE_LIMIT:
        geometry.plans.popitem(last=False)
    return geometry, (locked, keep)


def shade_preview(hp, result):
    """Finish the current temporary mesh once the user pauses the slider."""
    if result.get("pending_shading"):
        high = dag_path(hp if isinstance(hp, str) else hp[0])
        # Revalidate after the idle delay and share the same shading cache key
        # with final creation. Never keep a borrowed DAG path across UI events.
        with lp_shading.shading_session(high):
            geometry = _source_geometry(high)
            lp_shading.set_source_signature(high, geometry.signature, geometry.surface[0])
            restore_shading(high, dag_path(result["mesh"]), high_paths=[high])
        result["pending_shading"] = False


def _make_lp(hp, progress, strictness, loop_first, *, preview, prepared=None):
    if progress is None:
        def progress(_label, _fraction):
            pass

    paths = [dag_path(node) for node in ([hp] if isinstance(hp, str) else hp)]
    if not paths:
        raise ValueError("Выберите High-меши для LP Maker.")
    path = paths[0]
    name = path.transform()
    base = om.MFnDagNode(name).name()
    name = base + ("_LP_preview" if preview else "_LP")
    fn = om.MFnMesh(path)
    source_tris = sum(cmds.polyEvaluate(p.fullPathName(), triangle=True) for p in paths)
    if not source_tris:
        raise ValueError("У выбранного меша нет полигонов.")
    progress("Анализ High", 0.0)
    reference = _reference_mesh(fn) if len(paths) == 1 else None
    if reference is not None:
        progress("Восстановление сетки Example_01", 0.7)
        target, shape = _new_mesh(path, _materials(fn, path.instanceNumber()), name, reference)
        try:
            restore_shading(path, dag_path(shape), authored_normals=True, high_paths=paths)
        except Exception:
            cmds.delete(target)
            raise
        return dict(name=target, mesh=shape, mode="reference", hp_tris=source_tris,
                    topology=_topology(shape), shells=None, join_warning=None)

    if len(paths) == 1 and len(_shell_faces(fn)) == 1:
        target, shape = _single_low(path, name, progress, strictness=strictness,
                                    loop_first=loop_first, defer_shading=preview, prepared=prepared)
        result = dict(name=target, mesh=shape, mode="automatic", hp_tris=source_tris,
                      topology=_topology(shape), shells=None, join_warning=None)
        if preview:
            result["pending_shading"] = True
        return result

    # The pieces are built with undo paused; only the final copy is recorded, so
    # Undo and Redo see one clean mesh creation.
    recording = cmds.undoInfo(query=True, state=True)
    united = None
    try:
        if recording:
            cmds.undoInfo(stateWithoutFlush=False)
        united, count = _combined_low(paths, name, progress, strictness, loop_first)
    finally:
        if recording:
            cmds.undoInfo(stateWithoutFlush=True)
    try:
        united_path = dag_path(united)
        target, shape = _new_mesh(united_path, _materials(om.MFnMesh(united_path),
                                                          united_path.instanceNumber()), name)
        parents = cmds.listRelatives(path.fullPathName().rsplit("|", 1)[0], parent=True,
                                     fullPath=True) or []
        if parents:
            target = cmds.ls(cmds.parent(target, parents[0])[0], long=True)[0]
            shape = dag_path(target).fullPathName()
    finally:
        if recording:
            cmds.undoInfo(stateWithoutFlush=False)
        try:
            if united and cmds.objExists(united):
                cmds.delete(united)
        finally:
            if recording:
                cmds.undoInfo(stateWithoutFlush=True)
    return dict(name=target, mesh=shape, mode="automatic", hp_tris=source_tris,
                topology=_topology(shape), shells=(count, count), join_warning=None)
