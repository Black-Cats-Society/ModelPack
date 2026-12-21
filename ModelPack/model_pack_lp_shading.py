"""Rebuild editable smooth and hard edges on a finished Low mesh."""
import math
import ctypes as ct
from collections import OrderedDict
from contextlib import contextmanager
import hashlib
from time import perf_counter
import numpy as np

import maya.api.OpenMaya as om
from maya import cmds
import lp_native


CREASE_LIMIT = math.cos(math.radians(60))
NORMAL_LIMIT = math.cos(math.radians(1))
# Below SOFT_ANGLE an edge is always soft, above HARD_ANGLE always hard. Between
# them the smoothed High decides: an edge is hard when the High turns sharply at it
# (its interpolated normals next to the edge already match each Low face), soft when
# the Low faces approximate a broad curve of the High.
SOFT_ANGLE = 15.0
HARD_ANGLE = 60.0
SAMPLE_DEPTH = 0.2
# The steeper the Low edge, the more a hard edge is preferred: hard wins while its
# error stays below the soft error times (a + b * angle). Calibrated on authored
# Lows: profile steps of 30 degrees are hard, 50-degree arch segments stay soft.
HARD_BIAS = (0.95, 0.04)
# Edges that continue each other within this angle form one crease line.
LINE_LIMIT = math.cos(math.radians(25))

_SHADING_CACHE = OrderedDict()
_SHADING_CACHE_LIMIT = 12
_SHADING_HITS = _SHADING_MISSES = 0
_AUTHORED_SESSION = None


def clear_shading_cache():
    global _SHADING_HITS, _SHADING_MISSES
    _SHADING_CACHE.clear()
    _SHADING_HITS = _SHADING_MISSES = 0


def shading_cache_info():
    return dict(entries=len(_SHADING_CACHE), hits=_SHADING_HITS, misses=_SHADING_MISSES)


@contextmanager
def shading_session(source=None):
    """Reuse the authored edge analysis while building an unchanged High."""
    global _AUTHORED_SESSION
    previous = _AUTHORED_SESSION
    _AUTHORED_SESSION = [source.fullPathName() if source is not None else None, None, None, None]
    try:
        yield
    finally:
        _AUTHORED_SESSION = previous


def set_source_signature(path, signature, intersector=None):
    """Reuse the geometry digest already computed by the High snapshot."""
    session = _AUTHORED_SESSION
    if session is not None and session[0] == path.fullPathName():
        session[2] = signature
        session[3] = intersector


def _digest_array(digest, values, dtype):
    array = np.ascontiguousarray(values, dtype=dtype)
    digest.update(str(array.shape).encode("ascii"))
    digest.update(array.tobytes())


def _analysis_key(high_paths, points, normals, counts, vertices, edges):
    """Hash evaluated shading inputs, including transforms and corner normals."""
    digest = hashlib.sha256()
    _digest_array(digest, points, np.float64)
    _digest_array(digest, normals, np.float64)
    _digest_array(digest, counts, np.int64)
    _digest_array(digest, vertices, np.int64)
    _digest_array(digest, [(index, *faces, *ends) for index, _, faces, ends in edges], np.int64)
    for path in high_paths:
        fn = om.MFnMesh(path)
        _digest_array(digest, tuple(path.inclusiveMatrix()), np.float64)
        session = _AUTHORED_SESSION
        if session is not None and session[0] == path.fullPathName() and session[2] is not None:
            digest.update(b"snapshot")
            digest.update(session[2])
        else:
            digest.update(b"geometry")
            _digest_array(digest, fn.getPoints(), np.float64)
            for pair in (fn.getVertices(), fn.getTriangles()):
                for values in pair:
                    _digest_array(digest, values, np.int64)
        for values in fn.getNormalIds():
            _digest_array(digest, values, np.int64)
        _digest_array(digest, fn.getNormals(), np.float64)
    return digest.digest()


def _manifold_edges(path):
    mesh = om.MFnMesh(path)
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        faces = iterator.getConnectedFaces()
        if len(faces) == 2:
            index = iterator.index()
            yield (index, iterator.isSmooth, tuple(faces), tuple(mesh.getEdgeVertices(index)))
        iterator.next()


def _corner_ids(fn, counts, ids):
    if not len(ids):
        return []
    sizes, vertices = fn.getVertices()
    corners = []
    vertex_offset = value_offset = 0
    for size, count in zip(sizes, counts):
        if count == size:
            corners.append({vertices[vertex_offset + corner]: ids[value_offset + corner]
                            for corner in range(size)})
        else:
            corners.append({})
        vertex_offset += size
        value_offset += count
    return corners


def _normal_breaks(fn, edges):
    counts, ids = fn.getNormalIds()
    native = _native_normal_breaks(fn, edges, counts, ids)
    if native is not None:
        return native
    corners = _corner_ids(fn, counts, ids)
    if not corners:
        return set()
    normals = [om.MVector(normal).normal() for normal in fn.getNormals()]
    return {index for index, _, (a, b), vertices in edges
            if corners[a] and corners[b]
            and any(normals[corners[a][v]] * normals[corners[b][v]] < NORMAL_LIMIT
                   for v in vertices)}


def _native_normal_breaks(fn, edges, counts, ids):
    func = lp_native._stage3("lp_normal_breaks")
    if func is None:
        return None
    sizes, vertices = fn.getVertices()
    points = np.ascontiguousarray(fn.getNormals(), dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 3 or len(counts) != len(sizes):
        return None
    vertices, ids, sizes, counts = (np.ascontiguousarray(v, dtype=np.uintp)
                                    for v in (vertices, ids, sizes, counts))
    pairs = np.ascontiguousarray([(*faces, *ends) for _, _, faces, ends in edges],
                                dtype=np.uintp).reshape(-1, 4)
    result = np.zeros(len(edges), dtype=np.uint8)
    p, n = ct.c_void_p, ct.c_size_t
    func.argtypes = [p, n, p, n, p, n, p, p, n, p, n, ct.c_double, p]
    if func(points.ctypes.data, len(points), vertices.ctypes.data, len(vertices),
            ids.ctypes.data, len(ids), sizes.ctypes.data, counts.ctypes.data, len(sizes),
            pairs.ctypes.data, len(pairs), NORMAL_LIMIT, result.ctypes.data) != 1:
        return None
    return {edge[0] for edge, flag in zip(edges, result) if flag}


def _edge_classes(normals, edges):
    func = lp_native._stage3("lp_edge_classes")
    if func is None:
        return None
    points = np.ascontiguousarray(normals, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 3:
        return None
    faces = np.array([face_ids for _, _, face_ids, _ in edges], dtype=np.uintp).reshape(-1, 2)
    result = np.empty(len(edges), dtype=np.int8)
    p, n = ct.c_void_p, ct.c_size_t
    func.argtypes = [p, n, p, n, ct.c_double, ct.c_double, p]
    if func(points.ctypes.data, len(points), faces.ctypes.data, len(faces),
            math.cos(math.radians(SOFT_ANGLE)), math.cos(math.radians(HARD_ANGLE)),
            result.ctypes.data) != 1:
        return None
    return result


def _authored_breaks(path):
    """Read native flags, or actual splits on fully locked imported meshes."""
    session = _AUTHORED_SESSION
    use_session = session is not None and session[0] == path.fullPathName()
    if use_session and session[1] is not None:
        return session[1]
    fn = om.MFnMesh(path)
    edges = list(_manifold_edges(path))
    if any(not fn.isNormalLocked(i) for i in range(fn.numNormals)):
        kind = "flags"
        indices = {index for index, smooth, _, _ in edges if not smooth}
    else:
        kind = "normals"
        indices = _normal_breaks(fn, edges)
    result = kind, edges, indices
    if use_session:
        session[1] = result
    return result


def authored_hard_pairs(path):
    """Return the vertex pairs of meaningful hard edges on the source."""
    _, edges, indices = _authored_breaks(path)
    return {tuple(sorted(vertices)) for index, _, _, vertices in edges if index in indices}


def edge_smoothing(path, *, authored_normals=False, inherit=None, _edges=None, _normals=None):
    """Return a Maya smoothing flag for each manifold edge of Low."""
    fn = om.MFnMesh(path)
    edges = list(_manifold_edges(path)) if _edges is None else _edges
    if not edges:
        return {}
    breaks = _normal_breaks(fn, edges) if authored_normals or inherit == "normals" else set()
    if authored_normals:
        return {index: index not in breaks for index, _, _, _ in edges}

    normals = ([fn.getPolygonNormal(index) for index in range(fn.numPolygons)]
               if _normals is None else _normals)
    flags = {}
    for index, smooth, (first, second), _ in edges:
        inherited_break = (inherit == "flags" and not smooth) or index in breaks
        flags[index] = not inherited_break and normals[first] * normals[second] > CREASE_LIMIT
    return flags


class _SmoothHigh:
    """Closest points on the High with normals interpolated across its triangles."""

    def __init__(self, paths):
        self.meshes = []
        for path in paths:
            fn = om.MFnMesh(path)
            session = _AUTHORED_SESSION
            intersector = session[3] if session and session[0] == path.fullPathName() else None
            if intersector is None:
                intersector = om.MMeshIntersector()
                intersector.create(fn.object())
            matrix = path.inclusiveMatrix()
            inverse = matrix.inverse()
            self.meshes.append((fn, intersector, inverse, inverse.transpose()))
        self.cache = {}
        self.positions = {}
        self.normals = {}

    def normal(self, point):
        """Interpolated High normal (world space) closest to a world point."""
        best = None
        for number, (fn, intersector, inverse, normal_matrix) in enumerate(self.meshes):
            local = om.MPoint(*point) * inverse
            hit = intersector.getClosestPoint(local)
            distance = (om.MPoint(hit.point) - local).length()
            if best is None or distance < best[0]:
                best = (distance, number, hit.face, hit.triangle, om.MPoint(hit.point))
        if best is None:
            return None
        _, number, face, triangle, local = best
        fn, _, _, normal_matrix = self.meshes[number]
        key = (number, face, triangle)
        corners = self.cache.get(key)
        if corners is None:
            ids = fn.getPolygonTriangleVertices(face, triangle)
            if number not in self.positions:
                self.positions[number] = fn.getPoints()
            positions = [self.positions[number][i] for i in ids]
            # Keep Maya's exact face-vertex normal values and avoid fetching each
            # corner repeatedly along adjacent triangles.
            normals = []
            for i in ids:
                corner = (number, face, i)
                if corner not in self.normals:
                    self.normals[corner] = fn.getFaceVertexNormal(face, i)
                normals.append(self.normals[corner])
            corners = self.cache[key] = (positions, normals)
        positions, normals = corners
        weights = _barycentric(positions, local)
        normal = normals[0] * weights[0] + normals[1] * weights[1] + normals[2] * weights[2]
        normal = normal * normal_matrix
        return normal.normal() if normal.length() > 1e-12 else None


def _barycentric(corners, point):
    a, b, c = (om.MVector(corner) for corner in corners)
    p = om.MVector(point)
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0 * v0, v0 * v1, v1 * v1
    d20, d21 = v2 * v0, v2 * v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-30:
        return (1 / 3, 1 / 3, 1 / 3)
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    v, w = min(max(v, 0.0), 1.0), min(max(w, 0.0), 1.0)
    if v + w > 1:
        v, w = v / (v + w), w / (v + w)
    return (1 - v - w, v, w)


def _angle(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, a * b))))


def high_edge_smoothing(high_paths, target, report=None, _edges=None):
    """Soft or hard for each Low edge from how the smoothed High turns there."""
    return _complete(_edge_steps(high_paths, target, report, _edges))


def _complete(steps):
    while True:
        try:
            next(steps)
        except StopIteration as done:
            return done.value


def _edge_steps(high_paths, target, report=None, _edges=None, interactive=False):
    global _SHADING_HITS, _SHADING_MISSES
    high_paths = tuple(high_paths)
    fn = om.MFnMesh(target)
    points = fn.getPoints(om.MSpace.kWorld)
    normals = [fn.getPolygonNormal(i, om.MSpace.kWorld) for i in range(fn.numPolygons)]
    counts, vertices = fn.getVertices()
    edges = list(_manifold_edges(target)) if _edges is None else _edges
    classes = _edge_classes(normals, edges)
    if classes is not None and np.all(classes >= 0):
        return {edge[0]: bool(kind) for edge, kind in zip(edges, classes)}
    key = None
    if report is None:
        try:
            key = _analysis_key(high_paths, points, normals, counts, vertices, edges)
        except (RuntimeError, ValueError, TypeError):
            pass
        if key is not None:
            cached = _SHADING_CACHE.pop(key, None)
            if cached is not None:
                _SHADING_CACHE[key] = cached
                _SHADING_HITS += 1
                return dict(cached)
            _SHADING_MISSES += 1
    high = _SmoothHigh(high_paths)
    faces, offset = [], 0
    for count in counts:
        faces.append(list(vertices[offset:offset + count]))
        offset += count
    flags, votes, ends = {}, {}, {}
    centres = {}
    deadline = perf_counter() + .008
    for row, (index, _, (first, second), (a, b)) in enumerate(edges):
        if interactive and perf_counter() >= deadline:
            yield
            deadline = perf_counter() + .008
        if classes is not None and classes[row] >= 0:
            flags[index] = bool(classes[row])
            continue
        angle = _angle(normals[first], normals[second])
        if angle < SOFT_ANGLE or angle > HARD_ANGLE:
            flags[index] = angle < SOFT_ANGLE
            continue
        pa, pb = om.MVector(points[a]), om.MVector(points[b])
        axis = pb - pa
        if axis.length() < 1e-12:
            flags[index] = True
            continue
        axis = axis.normal()
        sides = []
        for face in (first, second):
            # inward direction across the face and its height from the edge
            height = 0.0
            for vertex in faces[face]:
                offset_vector = om.MVector(points[vertex]) - pa
                across = offset_vector - axis * (offset_vector * axis)
                height = max(height, across.length())
            inward = normals[face] ^ axis
            if face not in centres:
                centres[face] = sum((om.MVector(points[v]) for v in faces[face]), om.MVector()) / len(faces[face])
            centre = centres[face]
            if inward * (centre - pa) < 0:
                inward = -inward
            sides.append((normals[face], inward.normal(), height))
        depth = SAMPLE_DEPTH * min(side[2] for side in sides)
        if depth <= 0:
            flags[index] = True
            continue
        average = (normals[first] + normals[second]).normal()
        hard_error = soft_error = 0.0
        samples = 0
        for t in (0.25, 0.5, 0.75):
            middle = pa + (pb - pa) * t
            for face_normal, inward, height in sides:
                sample = high.normal(tuple(middle + inward * depth))
                if sample is None:
                    continue
                # Only the turn around the edge matters for its smoothing.
                sample = sample - axis * (sample * axis)
                if sample.length() < 1e-6 or sample * face_normal <= 0:
                    continue
                sample = sample.normal()
                fraction = depth / height
                soft = (average * (1 - fraction) + face_normal * fraction).normal()
                hard_error += _angle(sample, face_normal)
                soft_error += _angle(sample, soft)
                samples += 1
        if report is not None:
            report[index] = (angle, hard_error / max(samples, 1), soft_error / max(samples, 1))
        if not samples:
            flags[index] = angle < HARD_ANGLE
            continue
        # positive votes for hard, weighted by the edge length
        votes[index] = ((soft_error * (HARD_BIAS[0] + HARD_BIAS[1] * angle) - hard_error)
                        / samples * (pb - pa).length())
        ends[index] = (a, b, axis)
    for group in _crease_lines(ends):
        hard = sum(votes[index] for index in group) > 0
        for index in group:
            flags[index] = not hard
    if key is not None:
        _SHADING_CACHE[key] = dict(flags)
        while len(_SHADING_CACHE) > _SHADING_CACHE_LIMIT:
            _SHADING_CACHE.popitem(last=False)
    return flags


def _crease_lines(ends):
    """Group analysed edges that continue each other through a vertex, so a crease
    line is either hard or soft along its whole length."""
    parent = {index: index for index in ends}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    at_vertex = {}
    for index, (a, b, _) in ends.items():
        at_vertex.setdefault(a, []).append(index)
        at_vertex.setdefault(b, []).append(index)
    for vertex, incident in at_vertex.items():
        for index in incident:
            a, b, axis = ends[index]
            direction = axis if a == vertex else -axis
            best, best_cos = None, LINE_LIMIT
            for other in incident:
                if other == index:
                    continue
                c, d, other_axis = ends[other]
                other_direction = other_axis if c == vertex else -other_axis
                cos = -(direction * other_direction)  # straight through the vertex
                if cos > best_cos:
                    best, best_cos = other, cos
            if best is not None:
                parent[find(index)] = find(best)
    groups = {}
    for index in ends:
        groups.setdefault(find(index), []).append(index)
    return list(groups.values())


def restore_shading(source, target, *, authored_normals=False, high_paths=None):
    """Unlock the Low normals and let Maya build them from its final edge flags."""
    return _complete(shading_steps(source, target, authored_normals=authored_normals,
                                   high_paths=high_paths, interactive=False))


def shading_steps(source, target, *, authored_normals=False, high_paths=None, interactive=True):
    """Yield only between read-only sampling batches. Commit flags in one pass."""
    inherit = None
    if not authored_normals:
        kind, _, indices = _authored_breaks(source)
        if indices:
            inherit = kind
    edges = list(_manifold_edges(target))
    fn = om.MFnMesh(target)
    normals = ([fn.getPolygonNormal(i) for i in range(fn.numPolygons)]
               if not authored_normals else None)
    flags = edge_smoothing(target, authored_normals=authored_normals, inherit=inherit,
                           _edges=edges, _normals=normals)
    if not authored_normals:
        try:
            analysed = yield from _edge_steps(high_paths or [source], target, _edges=edges,
                                              interactive=interactive)
        except RuntimeError:
            analysed = {}
        soft_limit = math.cos(math.radians(SOFT_ANGLE))
        for index, _, (first, second), _ in edges:
            if index not in analysed:
                continue
            nearly_flat = normals[first] * normals[second] > soft_limit
            # A hard edge the author placed on a flat area carries no shape
            # information: keep the inherited flag there.
            if nearly_flat and not flags[index]:
                continue
            flags[index] = analysed[index]
    fn = om.MFnMesh(target)
    shape = target.fullPathName()
    changed = {True: [], False: []}
    initial = {index: smooth for index, smooth, _, _ in edges}
    for edge, smooth in flags.items():
        if bool(initial[edge]) != smooth:
            changed[smooth].append(f"{shape}.e[{edge}]")

    if any(fn.isNormalLocked(i) for i in range(fn.numNormals)):
        cmds.polyNormalPerVertex(f"{shape}.vtx[*]", unFreezeNormal=True)
    for smooth, angle in ((True, 180), (False, 0)):
        if changed[smooth]:
            cmds.polySoftEdge(changed[smooth], angle=angle, constructionHistory=False)
