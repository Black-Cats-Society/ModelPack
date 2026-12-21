"""Optional LP Maker accelerator. No Maya objects cross the DLL boundary."""
import ctypes as ct
import os
from pathlib import Path
import weakref

import numpy as np

_Progress = ct.CFUNCTYPE(ct.c_int, ct.c_double)


def _load():
    if os.name != 'nt' or os.environ.get('MODEL_PACK_LP_PYTHON') == '1':
        return None
    ptr, size, real = ct.c_void_p, ct.c_size_t, ct.c_double
    try:
        path = Path(__file__).resolve()
        try:
            try:
                lib = ct.CDLL(str(path.with_name('lp_geometry_v3.dll')))
                lib.lp_face_cross.argtypes = [ptr, size, ptr, size, ptr, size, ptr]
                lib.lp_quad_scores.argtypes = [ptr, size, ptr, size, real, real, ptr]
                lib.lp_edge_cos.argtypes = [ptr, size, ptr, size, ptr]
                lib.lp_rows.argtypes = [ptr, size, ptr, size, ptr, size, ptr, size, real, ptr]
            except (OSError, AttributeError):
                lib = ct.CDLL(str(path.with_name('lp_geometry_v2.dll')))
            lib.lp_collapse.argtypes = [
                ptr, ptr, size, ptr, size, ptr, size, ptr, size, ptr, ptr, size,
                real, real, real, real, _Progress, ptr, ptr, ptr, ptr, ptr,
            ]
        except (OSError, AttributeError):
            lib = ct.CDLL(str(path.with_name('lp_geometry_v1.dll')))
        lib.lp_build.argtypes = [ptr, ptr, ptr, size]
        lib.lp_build.restype = ptr
        lib.lp_free.argtypes = [ptr]
        lib.lp_free.restype = None
        lib.lp_query.argtypes = [ptr, ptr, size, real, real, ptr]
        lib.lp_local.argtypes = [ptr, ptr, ptr, size, ptr, size, real, real, ptr]
        return lib
    except (OSError, AttributeError):
        return None


LIB = _load()
COLLAPSE = (getattr(LIB, 'lp_collapse', None)
            if os.environ.get('MODEL_PACK_LP_PYTHON_COLLAPSE') != '1' else None)


def _points(data):
    data = np.asarray(data)
    if data.ndim != 2 or data.shape[1] != 3 or data.dtype != np.float64 or not len(data):
        return None
    if data.flags.c_contiguous and data.flags.aligned:
        return data
    return np.require(data, requirements=('C', 'A'))


def _triangles(a, b, c):
    a, b, c = _points(a), _points(b), _points(c)
    if a is None or b is None or c is None or not len(a) == len(b) == len(c):
        return None
    return a, b, c


def local(points, a, b, c, skip, tol=None):
    if LIB is None:
        return None
    pts, triangles = _points(points), _triangles(a, b, c)
    if pts is None or triangles is None:
        return None
    a, b, c = triangles
    out = np.empty(len(pts)) if tol is None else None
    result = LIB.lp_local(a.ctypes.data, b.ctypes.data, c.ctypes.data, len(a),
                          pts.ctypes.data, len(pts), skip, tol or 0.,
                          out.ctypes.data if out is not None else None)
    if result >= 0:
        return out if tol is None else bool(result)


class Surface:
    def __init__(self, handle):
        self._query = LIB.lp_query
        self._lib = LIB
        self._handle = handle
        weakref.finalize(self, LIB.lp_free, handle)

    def collapse(self, vertices, faces, features, keep, witness, owners,
                 relative, cos_lean, cap, share, progress):
        if COLLAPSE is None or self._lib is not LIB:
            return None
        points = _points(vertices)
        probes = _points(witness)
        if points is None or probes is None:
            return None
        tris = np.asarray(faces, dtype=np.uintp, order='C')
        lines = np.asarray(list(features), dtype=np.uintp).reshape(-1, 2)
        fixed = np.asarray(list(keep), dtype=np.uintp)
        ids = np.require(owners, dtype=np.uintp, requirements=('C', 'A'))
        if tris.shape != (len(faces), 3) or ids.shape != (len(probes),):
            return None
        m = len(tris)
        low = np.empty_like(tris)
        counts = np.empty(m, dtype=np.uintp)
        members = np.empty(m, dtype=np.uintp)
        edges = np.empty((3*m+len(lines), 2), dtype=np.uintp)
        sizes = np.empty(2, dtype=np.uintp)
        errors = []

        def tick(fraction):
            # ctypes cannot propagate exceptions across the FFI boundary.
            try:
                progress(fraction)
                return 1
            except BaseException as error:
                errors.append(error)
                return 0

        result = COLLAPSE(
            self._handle, points.ctypes.data, len(points), tris.ctypes.data, m,
            lines.ctypes.data, len(lines), fixed.ctypes.data, len(fixed),
            probes.ctypes.data, ids.ctypes.data, len(probes), relative, cos_lean, cap, share,
            _Progress(tick) if progress else _Progress(), low.ctypes.data,
            counts.ctypes.data, members.ctypes.data, edges.ctypes.data, sizes.ctypes.data)
        if errors:
            raise errors[0]
        if result != 1:
            return None
        nf, ne = sizes.tolist()
        flat = members.tolist()
        groups = []
        cursor = 0
        for count in counts[:nf].tolist():
            groups.append(flat[cursor:cursor + count])
            cursor += count
        return (list(map(tuple, low[:nf].tolist())), groups,
                set(map(tuple, edges[:ne].tolist())))

    def query(self, points, cap, tol=None):
        pts = _points(points)
        if pts is None or cap <= 0 or not np.isfinite(cap):
            return None
        out = np.empty(len(pts)) if tol is None else None
        result = self._query(self._handle, pts.ctypes.data, len(pts), cap, tol or 0.,
                             out.ctypes.data if out is not None else None)
        if result >= 0:
            return out if tol is None else bool(result)


def build(a, b, c):
    if LIB is None:
        return None
    triangles = _triangles(a, b, c)
    if triangles is not None:
        a, b, c = triangles
        handle = LIB.lp_build(a.ctypes.data, b.ctypes.data, c.ctypes.data, len(a))
        if handle:
            return Surface(handle)

def _stage3(symbol):
    if os.environ.get('MODEL_PACK_LP_PYTHON_STAGE3') == '1':
        return None
    return getattr(LIB, symbol, None)


def face_cross(vertices, faces):
    kernel = _stage3('lp_face_cross')
    points = _points(vertices)
    if kernel is None or points is None or not len(faces):
        return None
    offsets = np.empty(len(faces)+1, dtype=np.uintp)
    offsets[0] = 0
    np.cumsum([len(f) for f in faces], out=offsets[1:])
    ids = np.asarray([i for f in faces for i in f], dtype=np.uintp)
    output = np.empty((len(faces),3))
    if kernel(points.ctypes.data, len(points), ids.ctypes.data, len(ids),
              offsets.ctypes.data, len(faces), output.ctypes.data) == 1:
        return output


def quad_scores(vertices, quads, max_fold, corner):
    kernel = _stage3('lp_quad_scores')
    points = _points(vertices)
    if kernel is None or points is None or not len(quads):
        return None
    ids = np.asarray(quads, dtype=np.uintp, order='C')
    if ids.shape != (len(quads), 4) or not ids.flags.aligned:
        return None
    output = np.empty(len(ids))
    if kernel(points.ctypes.data, len(points), ids.ctypes.data, len(ids),
              max_fold, corner, output.ctypes.data) == 1:
        return output


def edge_cos(normals, pairs):
    kernel = _stage3('lp_edge_cos')
    points = _points(normals)
    if kernel is None or points is None or not len(pairs):
        return None
    ids = np.asarray(pairs, dtype=np.uintp, order='C')
    if ids.shape != (len(pairs), 2) or not ids.flags.aligned:
        return None
    output = np.empty(len(ids))
    if kernel(points.ctypes.data, len(points), ids.ctypes.data, len(ids),
              output.ctypes.data) == 1:
        return output


def row_fits(vertices, candidates, dropped, inner, tol):
    kernel = _stage3('lp_rows')
    points = _points(vertices)
    if kernel is None or points is None or not len(candidates):
        return None
    ids = np.asarray([(v, a, b) for v, (a, b) in candidates], dtype=np.uintp)
    # A row can only reach removed neighbours along its cross sections.
    # Avoid copying the growing history for every ring on a dense mesh.
    nearby = {}
    pending = [x for _, sides in candidates for x in sides if x in dropped]
    while pending:
        x = pending.pop()
        if x not in nearby:
            nearby[x] = dropped[x]
            pending.extend(y for y in nearby[x] if y in dropped and y not in nearby)
    removed = np.asarray([(v, a, b) for v, (a, b) in nearby.items()],
                         dtype=np.uintp).reshape(-1, 3)
    keys = np.asarray(list(inner), dtype=np.uintp)
    output = np.empty(len(ids), dtype=np.uint8)
    if kernel(points.ctypes.data, len(points), ids.ctypes.data, len(ids),
              removed.ctypes.data, len(removed), keys.ctypes.data, len(keys),
              tol, output.ctypes.data) == 1:
        return output
