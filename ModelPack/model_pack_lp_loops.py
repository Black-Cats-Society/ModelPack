"""Edge-loop cleanup for LP Maker: remove High edges that do not shape the surface.

NumPy with optional Rust distance kernels (no Maya or scipy required).

Stages, all measured two-sided against the ORIGINAL High surface:
1. loop dissolve   -- quad edge loops (closed, or ending on borders/poles) are removed
                      in passes while the replacing surface stays within `tol`;
2. flat merge      -- neighbouring faces merge while the merged polygon fits the High;
3. bevel collapse  -- short edges collapse to a quadric (QEM) point while the local
                      error stays within `peak` (small bevels become sharp corners);
4. collinear clean -- winged vertices on straight chords are removed.

Locked edges (hard edges, material borders, UV-relevant borders chosen by the caller)
are never dissolved or collapsed.
"""
from collections import defaultdict

import numpy as np

from model_pack_boolean_geometry import cross3, ring_normal

try:
    import lp_native as _native
except ImportError:
    _native = None


# --------------------------------------------------------------------------- geometry

def _edge_key(a, b):
    return (a, b) if a < b else (b, a)


def _plane_fit(P):
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    return c, vt[2]


def _poly_normal(P):
    return ring_normal(P)


def _dot(a, b):
    """Dot product over the first axis; much faster than a sum over a last axis of 3."""
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _triangle_terms(A, B, C):
    """Everything the distance to a triangle needs from the triangle: one column each."""
    A, B, C = A.T, B.T, C.T
    ab, bc, ca, ac = B - A, C - B, A - C, C - A
    n = np.stack((ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2],
                  ab[0] * ac[1] - ab[1] * ac[0]))
    nn = _dot(n, n) + 1e-30
    d00, d01, d11 = _dot(ac, ac), _dot(ac, ab), _dot(ab, ab)
    den = d00 * d11 - d01 * d01 + 1e-30
    scalars = np.stack((nn, np.sqrt(nn), d00, d01, d11, den,
                        d11 + 1e-30, _dot(bc, bc) + 1e-30, _dot(ca, ca) + 1e-30))
    return np.concatenate((A, B, C, ab, bc, ca, ac, n, scalars))


def _chunk_distances(P, terms, chunk=4096, skip=0.0):
    """Yield (slice of P, distances to the nearest triangle)."""
    A, B, C, ab, bc, ca, ac, n = terms[:24].reshape(8, 3, 1, -1)
    nn, root, d00, d01, d11, den, *squares = terms[24:]
    step = max(1, chunk // max(1, terms.shape[1]))
    for s in range(0, len(P), step):
        p = P[s:s + step].T[:, :, None]
        w = _dot(p - A, n) / nn
        v2 = p - w * n - A
        d20, d21 = _dot(v2, ac), _dot(v2, ab)
        u = (d11 * d20 - d01 * d21) / den
        v = (d00 * d21 - d01 * d20) / den
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
        d_in = np.where(inside, np.abs(w) * root, np.inf).min(1)
        rows = (d_in > skip).nonzero()[0]
        if len(rows):
            q = p[:, rows]
            nearest = np.inf
            for start, e, square in zip((A, B, C), (ab, bc, ca), squares):
                t = np.minimum(np.maximum(_dot(q - start, e) / square, 0), 1)
                gap = q - (start + t * e)
                nearest = np.minimum(nearest, _dot(gap, gap))
            d_in[rows] = np.minimum(d_in[rows], np.sqrt(nearest.min(1)))
        yield slice(s, s + step), d_in


def point_tris_distance(P, A, B, C, skip=0.0):
    """Distance from every point in P to the nearest of the triangles A, B, C.
    Points already within `skip` of a triangle interior skip the edge tests
    (the result is then exact to within `skip`)."""
    P = np.atleast_2d(P)
    if _native is not None:
        result = _native.local(P, A, B, C, skip)
        if result is not None:
            return result
    out = np.full(len(P), np.inf)
    if len(A):
        for part, distances in _chunk_distances(P, _triangle_terms(A, B, C), skip=skip):
            out[part] = distances
    return out


def points_near_tris(P, A, B, C, tol):
    """Whether every point lies within tol of the triangles; stops at the first that does not."""
    if _native is not None:
        result = _native.local(P, A, B, C, tol * 0.05, tol)
        if result is not None:
            return result
    return not any(d.max() > tol for _, d in _chunk_distances(P, _triangle_terms(A, B, C), skip=tol * 0.05))


class _Grid:
    """Uniform hash grid over boxes (triangles) or points."""

    def __init__(self, lo, hi, cell):
        self.cell = float(cell)
        lo = np.asarray(lo, float).reshape(-1, 3)
        hi = np.asarray(hi, float).reshape(-1, 3)
        self.origin = lo.min(0)
        self.cells = defaultdict(list)
        lo_i = np.floor((np.asarray(lo) - self.origin) / self.cell).astype(int)
        hi_i = np.floor((np.asarray(hi) - self.origin) / self.cell).astype(int)
        for index, (a, b) in enumerate(zip(lo_i, hi_i)):
            for x in range(a[0], b[0] + 1):
                for y in range(a[1], b[1] + 1):
                    for z in range(a[2], b[2] + 1):
                        self.cells[x, y, z].append(index)

    def query_box(self, lo, hi):
        a = np.floor((lo - self.origin) / self.cell).astype(int)
        b = np.floor((hi - self.origin) / self.cell).astype(int)
        found = set()
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1):
                for z in range(a[2], b[2] + 1):
                    found.update(self.cells.get((x, y, z), ()))
        return found


def ear_triangulate(V, face, with_status=False):
    """Ear clipping in the best-fit plane. Vertices lying on a straight boundary
    are skipped (their triangle has no area). With `with_status` also returns
    whether the whole polygon was covered."""
    f = list(face)
    if len(f) == 3:
        return ([tuple(f)], True) if with_status else [tuple(f)]
    P = V[f]
    c, n = _plane_fit(P)
    u = np.cross(n, (1.0, 0.0, 0.0))
    if np.linalg.norm(u) < 0.1:
        u = np.cross(n, (0.0, 1.0, 0.0))
    u /= np.linalg.norm(u)
    w = cross3(n, u)
    q = np.c_[(P - c) @ u, (P - c) @ w]
    scale = max(float(np.ptp(q, axis=0).max()), 1e-30)
    eps = 1e-9 * scale * scale
    area = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    idx = list(range(len(f)))
    if area < 0:
        idx.reverse()

    def cross(i0, i1, i2):
        a, b, cc = q[i0], q[i1], q[i2]
        return (b[0] - a[0]) * (cc[1] - a[1]) - (b[1] - a[1]) * (cc[0] - a[0])

    tris = []
    ok = True
    while len(idx) > 3:
        # drop straight-boundary vertices first
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if abs(cross(i0, i1, i2)) <= eps and (q[i1] - q[i0]) @ (q[i2] - q[i1]) > 0:
                idx.pop(k)
                break
        else:
            for k in range(len(idx)):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
                if cross(i0, i1, i2) <= eps:
                    continue
                a, b, cc = q[i0], q[i1], q[i2]
                clear = True
                for j in idx:
                    if j in (i0, i1, i2):
                        continue
                    p = q[j]
                    if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -eps
                            and (cc[0] - b[0]) * (p[1] - b[1]) - (cc[1] - b[1]) * (p[0] - b[0]) >= -eps
                            and (a[0] - cc[0]) * (p[1] - cc[1]) - (a[1] - cc[1]) * (p[0] - cc[0]) >= -eps):
                        clear = False
                        break
                if clear:
                    tris.append((f[i0], f[i1], f[i2]))
                    idx.pop(k)
                    break
            else:
                # folded or non-planar remainder (e.g. a thin strip around a corner):
                # a 3D fan still covers it for distance tests
                tris.extend((f[idx[0]], f[idx[k]], f[idx[k + 1]]) for k in range(1, len(idx) - 1))
                idx = []
                break
    if ok and len(idx) == 3:
        if abs(cross(*idx)) > eps:
            tris.append(tuple(f[i] for i in idx))
    return (tris, ok) if with_status else tris


def _triangles(V, polys):
    tris = []
    for poly in polys:
        t, ok = ear_triangulate(V, poly, with_status=True)
        if not ok:
            return None
        tris.extend(t)
    return np.array(tris, dtype=int).reshape(-1, 3)


def _samples(V, polys):
    """Triangle centroids and edge midpoints of the triangulated polygons."""
    tris = _triangles(V, polys)
    if tris is None or not len(tris):
        return None
    q = V[tris]
    return np.vstack([q.mean(1), ((q + q[:, [1, 2, 0]]) / 2).reshape(-1, 3)])


class HighSurface:
    """The original High: exact point distance, and witness samples that remember the
    High polygon they lie on, so every Low region knows exactly which part of the
    High it stands for."""

    def __init__(self, V, F, seed=7):
        tri, owner = [], []
        for index, f in enumerate(F):
            for i in range(1, len(f) - 1):
                tri.append((f[0], f[i], f[i + 1]))
                owner.append(index)
        T = np.array(tri, dtype=int)
        owner = np.array(owner, dtype=int)
        self.A, self.B, self.C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        lo = np.minimum(np.minimum(self.A, self.B), self.C)
        hi = np.maximum(np.maximum(self.A, self.B), self.C)
        self.diagonal = float(np.linalg.norm(V.max(0) - V.min(0)))
        edge = np.median(np.linalg.norm(hi - lo, axis=1))
        self.cell = max(edge * 2, self.diagonal / 256, 1e-9)
        self.lo = V.min(0) - self.cell
        self._native = _native.build(self.A, self.B, self.C) if _native is not None else None
        self.tgrid = None
        area = np.linalg.norm(cross3(self.B - self.A, self.C - self.A), axis=1) / 2
        rng = np.random.default_rng(seed)
        count = int(min(40000, max(2000, len(T) * 2)))
        idx = rng.choice(len(T), count, p=area / area.sum())
        r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
        W = ((1 - r1)[:, None] * self.A[idx] + (r1 * (1 - r2))[:, None] * self.B[idx]
             + (r1 * r2)[:, None] * self.C[idx])
        # every High polygon also contributes its corners (features live there)
        corner_points = [V[v] for f in F for v in f]
        corner_owner = [index for index, f in enumerate(F) for _ in f]
        self.witness = np.vstack([W, np.array(corner_points)])
        self.witness_face = np.concatenate([owner[idx], np.array(corner_owner, dtype=int)])
        order = np.argsort(self.witness_face, kind="stable")
        bounds = np.searchsorted(self.witness_face[order], np.arange(len(F) + 1))
        self._by_face = [order[bounds[i]:bounds[i + 1]] for i in range(len(F))]

    def _by_cell(self, P, cap):
        """Yield (ids of points sharing a cell, terms of the High triangles within cap or None)."""
        if self.tgrid is None:
            lo = np.minimum(np.minimum(self.A, self.B), self.C)
            hi = np.maximum(np.maximum(self.A, self.B), self.C)
            self.tgrid = _Grid(lo, hi, self.cell)
            self.terms = _triangle_terms(self.A, self.B, self.C)
        keys = np.floor((P - self.lo) / self.cell).astype(int)
        groups = defaultdict(list)
        for i, k in enumerate(map(tuple, keys)):
            groups[k].append(i)
        for ids in groups.values():
            ids = np.array(ids)
            cand = self.tgrid.query_box(P[ids].min(0) - cap, P[ids].max(0) + cap)
            yield ids, self.terms[:, np.fromiter(cand, int)] if cand else None

    def distance(self, P, cap):
        """Distance to the High, saturated at `cap` (anything farther returns cap)."""
        P = np.atleast_2d(P)
        if self._native is not None:
            result = self._native.query(P, cap)
            if result is not None:
                return result
        out = np.full(len(P), float(cap))
        for ids, terms in self._by_cell(P, cap):
            if terms is not None:
                d = np.concatenate([d for _, d in _chunk_distances(P[ids], terms, skip=cap * 0.05)])
                out[ids] = np.minimum(d, cap)
        return out

    def near(self, P, tol):
        """Same as distance(P, tol * 1.0001).max() <= tol, but stops at the first far point.

        Cells stay separate on purpose: one query for all of them changed the Low of Example_09."""
        cap = tol * 1.0001
        if cap <= tol:
            return True                       # saturated: tol is zero
        if self._native is not None:
            result = self._native.query(P, cap, tol)
            if result is not None:
                return result
        for ids, terms in self._by_cell(P, cap):
            if terms is None or any(d.max() > tol for _, d in
                                    _chunk_distances(P[ids], terms, skip=cap * 0.05)):
                return False
        return True

    def owned(self, regions):
        """Witness points of the High polygons listed in `regions` (iterables of ids)."""
        parts = [self._by_face[i] for region in regions for i in region]
        if not parts:
            return np.zeros((0, 3))
        return self.witness[np.concatenate(parts)]


def two_sided_error(hs, old_regions, V_new, new_polys, ring_polys, tol):
    """max(new surface -> High, High owned by the old regions -> new surface + ring)."""
    pts = _samples(V_new, new_polys)
    if pts is None:
        return np.inf
    fwd = float(hs.distance(pts, tol * 1.0001).max())
    if fwd > tol:
        return fwd
    W = hs.owned(old_regions)
    if not len(W):
        return fwd
    tris = _triangles(V_new, list(new_polys) + list(ring_polys))
    if tris is None or not len(tris):
        return np.inf
    q = V_new[tris]
    return max(fwd, float(point_tris_distance(W, q[:, 0], q[:, 1], q[:, 2], skip=tol * 0.05).max()))


# --------------------------------------------------------------------------- topology

def _build(faces):
    edge_faces = defaultdict(list)
    vert_faces = defaultdict(list)
    for i, f in enumerate(faces):
        if f is None:
            continue
        for k in range(len(f)):
            edge_faces[_edge_key(f[k], f[(k + 1) % len(f)])].append(i)
            vert_faces[f[k]].append(i)
    vert_edges = defaultdict(set)
    for a, b in edge_faces:
        vert_edges[a].add(b)
        vert_edges[b].add(a)
    return edge_faces, vert_edges, vert_faces


def dissolve(faces, edges, clean=True, keep=frozenset(), regions=None):
    """polyDelEdge(cleanVertices=clean) on a face list; None if a hole would appear.
    With `regions` (one id set per face) returns (faces, regions)."""
    edges = set(edges)
    parent = list(range(len(faces)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    ef = defaultdict(list)
    for i, f in enumerate(faces):
        for k in range(len(f)):
            ef[_edge_key(f[k], f[(k + 1) % len(f)])].append(i)
    for e in edges:
        fs = ef.get(e, ())
        if len(fs) == 2:
            parent[find(fs[0])] = find(fs[1])
    groups = defaultdict(list)
    for i in range(len(faces)):
        groups[find(i)].append(i)
    out, out_regions = [], []
    for g in groups.values():
        region = frozenset().union(*(regions[i] for i in g)) if regions is not None else None
        if len(g) == 1:
            out.append(tuple(faces[g[0]]))
            out_regions.append(region)
            continue
        half = set()
        for i in g:
            f = faces[i]
            for k in range(len(f)):
                half.add((f[k], f[(k + 1) % len(f)]))
        bnd = {}
        for a, b in half:
            if (b, a) not in half:
                if a in bnd:
                    return None  # pinched boundary
                bnd[a] = b
        if not bnd:
            return None
        start = next(iter(bnd))
        loop, cur = [start], bnd[start]
        while cur != start:
            loop.append(cur)
            cur = bnd.get(cur)
            if cur is None or len(loop) > len(bnd):
                return None
        if len(loop) != len(bnd):
            return None  # a hole inside the merged region
        out.append(tuple(loop))
        out_regions.append(region)
    if clean:
        touched = {v for e in edges for v in e}
        _, vert_edges, _ = _build(out)
        drop = {v for v in touched if len(vert_edges.get(v, ())) == 2 and v not in keep}
        kept, kept_regions = [], []
        for f, region in zip(out, out_regions):
            g = tuple(v for v in f if v not in drop)
            if len(g) >= 3:
                kept.append(g)
                kept_regions.append(region)
        out, out_regions = kept, kept_regions
    return (out, out_regions) if regions is not None else out


def _find_loops(faces, locked):
    edge_faces, vert_edges, _ = _build(faces)
    border = {v for e, fs in edge_faces.items() if len(fs) != 2 for v in e}

    def is_quad_edge(e):
        fs = edge_faces.get(e, ())
        return len(fs) == 2 and all(len(faces[i]) == 4 for i in fs) and e not in locked

    def straight(v, prev):
        if v in border or len(vert_edges[v]) != 4:
            return None
        around = {i for u in vert_edges[v] for i in edge_faces[_edge_key(v, u)]}
        if len(around) != 4 or any(len(faces[i]) != 4 for i in around):
            return None
        side = set()
        for i in edge_faces[_edge_key(prev, v)]:
            f = faces[i]
            k = f.index(v)
            side.update(u for u in (f[(k + 1) % 4], f[(k - 1) % 4]) if u != prev)
        nxt = vert_edges[v] - side - {prev}
        if len(nxt) != 1 or len(side) != 2:
            return None
        return next(iter(nxt)), tuple(sorted(side))

    seen, loops = set(), []
    for e in list(edge_faces):
        if e in seen or not is_quad_edge(e):
            continue
        chain, inner, ends, closed = [e], {}, [], False
        for v, p in ((e[1], e[0]), (e[0], e[1])):
            while True:
                if v in inner:
                    closed = True
                    break
                step = straight(v, p)
                if step is None:
                    ends.append(v)
                    break
                nxt, side = step
                inner[v] = side
                ek = _edge_key(v, nxt)
                if not is_quad_edge(ek):
                    # v keeps its other edges: it ends the loop and is not cleaned
                    inner.pop(v)
                    ends.append(v)
                    break
                chain.append(ek)
                p, v = v, nxt
            if closed:
                break
        chain = list(dict.fromkeys(chain))
        seen.update(chain)
        loops.append(dict(edges=chain, inner=inner, closed=closed,
                          faces={i for ek in chain for i in edge_faces[ek]},
                          ends=[x for x in ends if x is not None and x not in inner]))
    return loops, edge_faces, vert_edges


# --------------------------------------------------------------------------- stages

def _row_fits(V, v, sides, dropped, inner, tol):
    """Test the entire original cross-section span, including previous removals."""
    a, b = sides
    left, right = V[a] - V[v], V[b] - V[v]
    la, lb = left @ left, right @ right
    # Keep a bend where a broad panel meets a much narrower bevel.
    if max(la, lb) > 6 * min(la, lb) and (left @ right)**2 < .99 * la * lb:
        return False
    ids = [v]
    visited = {v}
    ends = []
    for x in sides:
        prev = v
        while x in dropped:
            if x in visited or len(ids) >= 128:
                return False
            visited.add(x)
            ids.append(x)
            y, z = dropped[x]
            if prev not in (y, z):
                return False
            prev, x = x, z if y == prev else y
        ends.append(x)
    a, b = ends
    if a == b or a in inner or b in inner:
        return False
    chord = V[b] - V[a]
    delta = V[ids] - V[a]
    t = delta @ chord / max(chord @ chord, 1e-20)
    return (t.min() > 0 and t.max() < 1 and
            np.linalg.norm(delta - t[:, None] * chord, axis=1).max() <= tol)


def prepare_rows(faces):
    """Keep only the connectivity used across Loop First tolerance changes."""
    loops, _, neighbors = _find_loops(faces, frozenset())
    return tuple((row['edges'], row['inner']) for row in loops
                 if len(row['inner']) >= 4), frozenset(neighbors)


def loop_first(V, faces, tol, locked=frozenset(), keep=frozenset(), progress=None, *, prepared=None):
    """Dissolve continuous rows on regular quad surfaces without retriangulating."""
    # Find the entire row before filtering constraints. Cutting the search at a
    # locked edge would leave an artificial termination on a regular ring.
    loops, neighbors = prepared if prepared is not None else prepare_rows(faces)
    fixed = set(keep) | {i for edge in locked for i in edge}
    candidates = []
    for edges, inner in loops:
        if any(e in locked for e in edges) or keep.intersection(inner):
            continue
        vs = list(inner)
        a, b = np.array(list(inner.values())).T
        u, w = V[b] - V[a], V[vs] - V[a]
        length = np.maximum(np.linalg.norm(u, axis=1), 1e-20)
        error = np.linalg.norm(np.cross(u, w), axis=1) / length
        good = sum(x <= tol and i not in fixed for i, x in zip(vs, error))
        if good >= 4:
            # Rank by relative sag so an almost straight support row goes first.
            candidates.append((np.percentile(error / length, 25), -good, (edges, inner)))
    dropped, edges, blocked = {}, set(), set()
    for i, (_, _, loop) in enumerate(sorted(candidates, key=lambda x: x[:2])):
        if progress and i % 32 == 0:
            progress(i / len(candidates))
        row_edges, inner = loop
        crossing = {u for e in row_edges if any(i in dropped for i in e) for u in e}
        rows = [(v, sides) for v, sides in inner.items()
                if v not in fixed and v not in blocked and v not in crossing
                and v not in dropped]
        fits = _native.row_fits(V, rows, dropped, inner, tol) if _native else None
        if fits is None:
            eligible = {v for v, sides in rows if _row_fits(V, v, sides, dropped, inner, tol)}
        else:
            eligible = {v for (v, sides), fit in zip(rows, fits)
                        if fit == 1 or (fit == 2 and _row_fits(V, v, sides, dropped, inner, tol))}
        around = defaultdict(set)
        for a, b in row_edges:
            around[a].add(b)
            around[b].add(a)
        # A bend or protected feature terminates a run. Retain the endpoints
        # on adjacent faces so the transition has no T junction.
        while eligible:
            part = set()
            stack = [next(iter(eligible))]
            while stack:
                v = stack.pop()
                if v not in eligible:
                    continue
                eligible.remove(v)
                part.add(v)
                stack.extend(around[v])
            if len(part) < 4:
                continue
            for v in part:
                dropped[v] = inner[v]
                blocked.update(around[v] - part)
                edges.update(_edge_key(v, u) for u in around[v])
    if not edges:
        return None
    result = dissolve(faces, edges, keep=set(neighbors) - set(dropped))
    if not result or len(result) >= len(faces):
        return None
    new_edges, new_neighbors, _ = _build(result)
    if (set(new_neighbors) != set(neighbors) - set(dropped)
            or not set(locked).issubset(new_edges)
            or any(len(fs) > 2 for fs in new_edges.values())
            or sum(len(f) == 3 for f in result) > sum(len(f) == 3 for f in faces)
            or max(map(len, result)) > max(6, max(map(len, faces)))):
        return None
    return result


def dissolve_loops(V, faces, regions, tol, hs, locked=frozenset(), keep=frozenset(),
                   max_passes=60, progress=None):
    faces = [tuple(f) for f in faces]
    cache = {}
    for step in range(max_passes):
        if progress:
            progress(step / max_passes)
        loops, edge_faces, vert_edges = _find_loops(faces, locked)
        _, _, vert_faces = _build(faces)
        scored = []
        for lp in loops:
            if any(v in keep for v in lp["inner"]):
                continue
            loop_vs = {x for e in lp["edges"] for x in e}
            winged = [end for end in lp["ends"] if len(vert_edges[end]) == 3]
            if any(end in keep for end in winged):
                continue
            if any(len([u for u in vert_edges[end] if u not in loop_vs]) != 2 for end in winged):
                continue
            local = sorted(lp["faces"])
            sub = [faces[i] for i in local]
            local_vs = {v for f in sub for v in f}
            ring_ids = sorted({i for v in local_vs for i in vert_faces[v]} - set(local))
            key = (frozenset(sub), frozenset(faces[i] for i in ring_ids), frozenset(lp["edges"]))
            err = cache.get(key)
            if err is None:
                merged = dissolve(sub, lp["edges"], keep=keep)
                if merged is None:
                    cache[key] = np.inf
                    continue
                cleaned = set(winged)
                touched = [i for i in ring_ids if cleaned & set(faces[i])]
                same = [faces[i] for i in ring_ids if not cleaned & set(faces[i])]
                new_touched = [tuple(v for v in faces[i] if v not in cleaned) for i in touched]
                old_regions = [regions[i] for i in local] + [regions[i] for i in touched]
                err = two_sided_error(hs, old_regions, V, merged + new_touched, same, tol)
                cache[key] = err
            if err <= tol:
                scored.append((err, -len(lp["edges"]), len(scored), lp, local_vs))
        if not scored:
            break
        scored.sort(key=lambda x: x[:3])
        used, chosen = set(), []
        for _, _, _, lp, local_vs in scored:
            # one pass edits vertex-disjoint regions only: each estimate stays exact
            if local_vs & used:
                continue
            used |= {u for v in local_vs for u in vert_edges[v]} | local_vs
            chosen.append(lp)
        result = dissolve(faces, [e for lp in chosen for e in lp["edges"]], keep=keep,
                          regions=regions)
        if result is None or len(result[0]) >= len(faces):
            break
        faces, regions = result
    return faces, regions


def merge_flat(V, faces, regions, tol, hs, locked=frozenset(), max_angle=25.0):
    faces = [tuple(f) for f in faces]
    cos_limit = np.cos(np.radians(max_angle))
    rejected = set()
    while True:
        edge_faces, _, vert_faces = _build(faces)
        normals = []
        for f in faces:
            n = _poly_normal(V[list(f)])
            normals.append(n / (np.linalg.norm(n) + 1e-30))
        shared = defaultdict(list)
        for e, fs in edge_faces.items():
            if len(fs) == 2:
                shared[tuple(sorted(fs))].append(e)
        cand = []
        for pair, common in shared.items():
            a, b = pair
            if any(e in locked for e in common) or normals[a] @ normals[b] < cos_limit:
                continue
            P = V[list(set(faces[a]) | set(faces[b]))]
            c, n = _plane_fit(P)
            d = float(np.abs((P - c) @ n).max())
            if d <= tol:
                cand.append((d, pair))
        cand.sort()
        busy, chosen = set(), []
        for _, (a, b) in cand:
            if a in busy or b in busy:
                continue
            common = shared[(a, b)]
            merged = dissolve([faces[a], faces[b]], common, clean=False)
            if not merged or len(merged) != 1:
                continue
            near = {j for v in set(faces[a]) | set(faces[b]) for j in vert_faces[v]} - {a, b}
            ring = [faces[j] for j in near]
            key = (faces[a], faces[b], frozenset(ring))
            if key in rejected:
                continue
            if two_sided_error(hs, [regions[a], regions[b]], V, merged, ring, tol) > tol:
                rejected.add(key)
                continue
            busy |= {a, b} | near
            chosen.extend(common)
        if not chosen:
            return faces, regions
        result = dissolve(faces, chosen, clean=False, regions=regions)
        if result is None or len(result[0]) >= len(faces):
            return faces, regions
        faces, regions = result


def drop_collinear(V, faces, regions, tol, hs, keep=frozenset()):
    """Remove winged vertices whose neighbours' chord keeps the High."""
    faces = [tuple(f) for f in faces]
    while True:
        _, vert_edges, vert_faces = _build(faces)
        busy, drop = set(), set()
        for v, nb in vert_edges.items():
            if len(nb) != 2 or v in keep or v in busy:
                continue
            a, b = nb
            if a in busy or b in busy:
                continue
            ids = vert_faces[v]
            new = [tuple(x for x in faces[i] if x != v) for i in ids]
            if any(len(f) < 3 for f in new):
                continue
            near = {j for u in (a, b) for j in vert_faces[u]} - set(ids)
            err = two_sided_error(hs, [regions[i] for i in ids], V, new, [faces[j] for j in near], tol)
            if err > tol:
                continue
            drop.add(v)
            busy |= {v, a, b}
        if not drop:
            return faces, regions
        kept, kept_regions = [], []
        for f, region in zip(faces, regions):
            g = tuple(x for x in f if x not in drop)
            if len(g) >= 3:
                kept.append(g)
                kept_regions.append(region)
        faces, regions = kept, kept_regions


def _quadrics(V, F):
    Q = np.zeros((len(V), 4, 4))
    for f in F:
        for i in range(1, len(f) - 1):
            t = (f[0], f[i], f[i + 1])
            p = V[list(t)]
            n = cross3(p[1] - p[0], p[2] - p[0])
            a = np.linalg.norm(n)
            if a < 1e-20:
                continue
            h = np.append(n / a, -(n / a) @ p[0])
            q = (a / 2) * np.outer(h, h)
            for v in t:
                Q[v] += q
    return Q


def collapse_edges(V, faces, regions, tol, hs, Q, locked=frozenset(), keep=frozenset(),
                   max_len=None, max_rounds=30):
    """Collapse short edges into a QEM point while the two-sided error stays in tol."""
    V = np.array(V, float).copy()
    faces = [tuple(f) for f in faces]
    regions = list(regions)
    for _ in range(max_rounds):
        edge_faces, vert_edges, vert_faces = _build(faces)
        border = {v for e, fs in edge_faces.items() if len(fs) != 2 for v in e}
        cands = sorted((float(np.linalg.norm(V[a] - V[b])), a, b) for (a, b) in edge_faces
                       if (a, b) not in locked and a not in keep and b not in keep)
        busy, changed = set(), 0
        for length, a, b in cands:
            if max_len is not None and length > max_len:
                break
            ids = sorted(set(vert_faces[a]) | set(vert_faces[b]))
            if any(faces[i] is None for i in ids):
                continue
            ring_vs = {v for i in ids for v in faces[i]}
            if ring_vs & busy:
                continue
            if (a in border) != (b in border):
                continue
            if a in border and len(edge_faces[_edge_key(a, b)]) != 1:
                continue
            opp = set()
            for i in edge_faces[_edge_key(a, b)]:
                opp |= set(faces[i]) - {a, b}
            if not (vert_edges[a] & vert_edges[b]) <= opp:
                continue
            remap, bad = {}, False
            for i in ids:
                g = [a if v == b else v for v in faces[i]]
                g = [v for k, v in enumerate(g) if v != g[k - 1]]
                if len(g) < 3:
                    remap[i] = None
                elif len(set(g)) != len(g):
                    bad = True
                    break
                else:
                    remap[i] = tuple(g)
            if bad:
                continue
            new = [g for g in remap.values() if g]
            if not new:
                continue
            Qs = Q[a] + Q[b]
            mid = (V[a] + V[b]) / 2
            positions = [V[a].copy(), V[b].copy(), mid]
            if np.linalg.cond(Qs[:3, :3]) < 1e8:
                x = np.linalg.solve(Qs[:3, :3], -Qs[:3, 3])
                if np.linalg.norm(x - mid) < 4 * tol + length:
                    positions.insert(0, x)
            near = {j for v in ring_vs for j in vert_faces[v]} - set(ids)
            ring = [faces[j] for j in near if faces[j] is not None]
            old_regions = [regions[i] for i in ids]
            best = None
            for x in positions:
                Vn = V.copy()
                Vn[a] = x
                folded = False
                for i, g in remap.items():
                    if g is None:
                        continue
                    n0 = _poly_normal(V[list(faces[i])])
                    n1 = _poly_normal(Vn[list(g)])
                    l0, l1 = np.linalg.norm(n0), np.linalg.norm(n1)
                    if l1 < 1e-14 or (l0 > 1e-14 and n0 @ n1 <= 0.2 * l0 * l1):
                        folded = True
                        break
                if folded:
                    continue
                err = two_sided_error(hs, old_regions, Vn, new, ring, tol)
                if err <= tol and (best is None or err < best[0]):
                    best = (err, x)
            if best is None:
                continue
            V[a] = best[1]
            survivors = [i for i in ids if remap[i] is not None]
            for i in ids:
                if remap[i] is None:
                    # the vanished face's High area now belongs to a neighbour
                    host = next((j for j in survivors if a in remap[j]), survivors[0])
                    regions[host] = regions[host] | regions[i]
                faces[i] = remap[i]
            busy |= ring_vs
            changed += 1
        keep_ids = [i for i, f in enumerate(faces) if f is not None]
        faces = [faces[i] for i in keep_ids]
        regions = [regions[i] for i in keep_ids]
        if not changed:
            break
    return V, faces, regions


def tolerances(V, typical, peak):
    """Absolute (typical, peak) tolerances. They follow the High diagonal, but a long
    thin part is measured against ten of its thicknesses so a bevel tolerance can
    never eat a noticeable share of the profile."""
    P = np.asarray(V, float)
    centred = P - P.mean(0)
    _, axes = np.linalg.eigh(centred.T @ centred)
    extents = np.ptp(centred @ axes, axis=0)
    diagonal = float(np.linalg.norm(P.max(0) - P.min(0)))
    scale = float(np.clip(10 * extents.min(), 0.2 * diagonal, diagonal))
    return typical * scale, peak * scale


def compact(V, faces):
    used = sorted({v for f in faces for v in f})
    index = {v: i for i, v in enumerate(used)}
    return V[used], [tuple(index[v] for v in f) for f in faces], used


def clean_mesh(V, faces, tol, peak, locked=frozenset(), keep=frozenset(), progress=None):
    """Full cleanup. Returns (points, faces, source_ids) where source_ids maps every
    output vertex to the High vertex it came from (its position may have moved)."""
    V = np.asarray(V, float)
    faces = [tuple(int(v) for v in f) for f in faces]
    hs = HighSurface(V, faces)
    Q = _quadrics(V, faces) if peak > tol else None
    regions = [frozenset((i,)) for i in range(len(faces))]
    report = progress or (lambda _label, _fraction: None)
    report("Удаление петель", 0.0)
    faces, regions = dissolve_loops(V, faces, regions, tol, hs, locked, keep,
                                    progress=lambda f: report("Удаление петель", 0.6 * f))
    report("Слияние плоских граней", 0.6)
    faces, regions = merge_flat(V, faces, regions, tol, hs, locked)
    faces, regions = drop_collinear(V, faces, regions, tol, hs, keep)
    if peak > tol:
        report("Схлопывание мелких фасок", 0.75)
        V, faces, regions = collapse_edges(V, faces, regions, peak, hs, Q, locked, keep,
                                           max_len=peak * 2)
        faces, regions = merge_flat(V, faces, regions, tol, hs, locked)
        faces, regions = drop_collinear(V, faces, regions, peak, hs, keep)
    report("Готово", 1.0)
    return compact(V, faces)
