"""Remove Low vertices that do not shape the surface of the High.

Pure numpy. Works on flat regions (outer loop + holes) before they are cut into
quads. A vertex goes by moving it onto a neighbour along a region border
(a half-edge collapse). The move is kept only when
- every region that changes stays flat and keeps its orientation,
- the borders stay simple and the mesh stays manifold,
- the High under the changed regions is no further from the Low than before or than
  `tol`, and the new Low borders are within `tol` of the High.
"""
import heapq
from collections import defaultdict

import numpy as np

from model_pack_boolean_geometry import cross3, ring_normal
from model_pack_lp_loops import _Grid, point_tris_distance


def _key(a, b):
    return (a, b) if a < b else (b, a)


def _plane(P):
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    return c, vt[0], vt[1], vt[2]


def _area_normal(P):
    return ring_normal(P)


def _new_edges_simple(q_loops, ids, moved):
    """Edges at the moved vertex must not cross any other border edge (2D)."""
    A = np.vstack([q for q in q_loops])
    B = np.vstack([np.roll(q, -1, axis=0) for q in q_loops])
    ia = np.concatenate(ids)
    ib = np.concatenate([np.roll(i, -1) for i in ids])
    new = np.flatnonzero((ia == moved) | (ib == moved))
    if not len(new):
        return True

    def cross(o, p, r):
        return (p[..., 0] - o[..., 0]) * (r[..., 1] - o[..., 1]) -             (p[..., 1] - o[..., 1]) * (r[..., 0] - o[..., 0])
    a, b = A[new][:, None, :], B[new][:, None, :]
    c, d = A[None, :, :], B[None, :, :]
    d1, d2 = cross(a, b, c), cross(a, b, d)
    d3, d4 = cross(c, d, a), cross(c, d, b)
    hit = ((d1 > 0) != (d2 > 0)) & ((d3 > 0) != (d4 > 0))
    shared = ((ia[new][:, None] == ia[None, :]) | (ia[new][:, None] == ib[None, :])
              | (ib[new][:, None] == ia[None, :]) | (ib[new][:, None] == ib[None, :]))
    return not np.any(hit & ~shared)


def _inside_many(polygon, q):
    """Crossing-number test of many 2D points against one closed polygon."""
    a = polygon
    b = np.roll(polygon, -1, axis=0)
    y = q[:, 1:2]
    straddle = (a[None, :, 1] > y) != (b[None, :, 1] > y)
    dy = np.where(b[:, 1] == a[:, 1], 1e-30, b[:, 1] - a[:, 1])
    x = a[None, :, 0] + (y - a[None, :, 1]) * (b[None, :, 0] - a[None, :, 0]) / dy[None, :]
    return (np.count_nonzero(straddle & (x > q[:, 0:1]), axis=1) % 2) == 1


def _region_distance(V, loops, points):
    """Distance from points to a flat region (outer loop and holes)."""
    P = np.vstack([V[loop] for loop in loops])
    c, u, w, n = _plane(P)
    rel = points - c
    q = np.c_[rel @ u, rel @ w]
    height = np.abs(rel @ n)
    polygons = [np.c_[(V[loop] - c) @ u, (V[loop] - c) @ w] for loop in loops]
    covered = _inside_many(polygons[0], q)
    for hole in polygons[1:]:
        covered &= ~_inside_many(hole, q)
    out = np.full(len(points), np.inf)
    out[covered] = height[covered]
    rest = np.flatnonzero(~covered)
    if len(rest):
        best = np.full(len(rest), np.inf)
        p = points[rest][:, None, :]
        for loop in loops:
            A = V[loop]
            e = np.roll(A, -1, axis=0) - A
            t = np.clip(((p - A) * e).sum(-1) / ((e * e).sum(-1) + 1e-30), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - (A + t[..., None] * e), axis=-1).min(1))
        out[rest] = best
    return out


def smooth_high(points, triangles, iterations=10, crease=25.0):
    """The High with local bulges relaxed: vertices off its creases (and borders)
    move to the average of their neighbours, so a face that a bevel pushed out
    flattens toward the plane of its crease lines while corners stay put."""
    P = np.array(points, float)
    T = np.asarray(triangles, int)
    n = cross3(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    E = np.vstack((T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]))
    E.sort(axis=1)
    owner = np.tile(np.arange(len(T)), 3)
    order = np.lexsort((E[:, 1], E[:, 0]))
    E, owner = E[order], owner[order]
    edges, start, count = np.unique(E, axis=0, return_index=True, return_counts=True)
    fixed = np.zeros(len(P), bool)
    fixed[edges[count != 2].ravel()] = True
    pair = count == 2
    first, second = owner[start[pair]], owner[start[pair] + 1]
    sharp = (n[first] * n[second]).sum(1) < np.cos(np.radians(crease))
    fixed[edges[pair][sharp].ravel()] = True
    degree = np.bincount(edges.ravel(), minlength=len(P)).astype(float)
    for _ in range(iterations):
        total = np.zeros_like(P)
        np.add.at(total, edges[:, 0], P[edges[:, 1]])
        np.add.at(total, edges[:, 1], P[edges[:, 0]])
        step = total / np.maximum(degree, 1)[:, None] - P
        step[fixed] = 0
        P += 0.5 * step
    return P


class _High:
    def __init__(self, points, triangles, cell):
        self.points = np.asarray(points, float)
        tris = np.asarray(triangles, int)
        self.A, self.B, self.C = (self.points[tris[:, k]] for k in range(3))
        corners = np.stack((self.A, self.B, self.C))
        # vertices, triangle centres and edge middles (the lips of creases)
        middles = np.vstack(((self.A + self.B) / 2, (self.B + self.C) / 2, (self.C + self.A) / 2))
        middles = np.unique(np.round(middles, 9), axis=0)
        self.samples = np.vstack((self.points, corners.mean(0), middles))
        self.tri_grid = _Grid(corners.min(0), corners.max(0), cell)
        self.point_grid = _Grid(self.samples, self.samples, cell)

    def samples_in(self, lo, hi):
        return self.samples[sorted(self.point_grid.query_box(lo, hi))]

    def distance(self, points, margin):
        lo, hi = points.min(0) - margin, points.max(0) + margin
        tris = sorted(self.tri_grid.query_box(lo, hi))
        if not tris:
            return np.full(len(points), np.inf)
        return point_tris_distance(points, self.A[tris], self.B[tris], self.C[tris])


def simplify_regions(V, regions, high_points, high_triangles, tol, flat_tol, keep=frozenset(),
                     max_normal_change=2.0, smooth_points=None, bulge_cap=None, thin_width=None,
                     fold=None, bevel_cap=None, folds_only=False, with_empty=False):
    """Collapse vertices that do not change the fit to the High.

    With smooth_points (the High after smooth_high) a collapse that fails against the
    High is still kept when it does not worsen the fit to the smoothed High and stays
    within bulge_cap of the High itself: a bevel bulge is not worth extra vertices.
    A move that fold(v, u) allows (across a bevel of the High) may leave the High
    by bevel_cap, so a small bevel folds into one hard edge. With folds_only
    nothing else is removed.
    regions: list of (members, loops). Returns (regions, removed vertices, the
    removed vertices that folded a bevel); with_empty keeps the regions that shrank
    away (empty loops) in place, so they can be told by their index."""
    V = np.asarray(V, float)
    regions = [(members, [list(loop) for loop in loops]) for members, loops in regions]
    lengths = [np.linalg.norm(V[a] - V[b]) for _, loops in regions for loop in loops
               for a, b in zip(loop, loop[1:] + loop[:1])]
    cell = max(float(np.median(lengths)) if lengths else tol, tol * 4)
    high = _High(high_points, high_triangles, cell)
    smooth = None if smooth_points is None else _High(smooth_points, high_triangles, cell)
    cos_normal = np.cos(np.radians(max_normal_change))
    small_area = (20 * tol) ** 2

    owners = defaultdict(set)      # vertex -> regions
    directed = {}                  # (a, b) -> region
    normals = []
    for r, (_, loops) in enumerate(regions):
        normals.append(_area_normal(V[loops[0]]))
        for loop in loops:
            for a, b in zip(loop, loop[1:] + loop[:1]):
                owners[a].add(r)
                directed[a, b] = r

    def neighbours(v):
        out = set()
        for r in owners[v]:
            for loop in regions[r][1]:
                if v in loop:
                    k = loop.index(v)
                    out.update((loop[k - 1], loop[(k + 1) % len(loop)]))
        return out

    def trial(v, u, flat_limit=flat_tol, thin=thin_width):
        changed = {}
        for r in owners[v]:
            loops = []
            for loop in regions[r][1]:
                new = [u if x == v else x for x in loop]
                new = [x for k, x in enumerate(new) if x != new[k - 1]]
                loops.append(new)
            if len(loops[0]) < 3 and len(loops) == 1:
                changed[r] = []            # a sliver region shrinks away
            elif any(len(loop) < 3 for loop in loops):
                return None
            else:
                changed[r] = loops
        # manifold: no directed edge used twice, no undirected edge used thrice
        removed = {(a, b) for r in changed for loop in regions[r][1]
                   for a, b in zip(loop, loop[1:] + loop[:1])}
        added = [(a, b) for r, loops in changed.items() for loop in loops
                 for a, b in zip(loop, loop[1:] + loop[:1])]
        if len(set(added)) != len(added):
            return None
        for a, b in added:
            if (a, b) in directed and (a, b) not in removed:
                return None
            if a == b:
                return None
        # every vertex appears once per region (no pinch)
        for loops in changed.values():
            flat = [x for loop in loops for x in loop]
            if len(flat) != len(set(flat)):
                return None
        # flat, same orientation, simple borders
        for r, loops in changed.items():
            if not loops:
                continue
            P = np.vstack([V[loop] for loop in loops])
            c, a, b, n = _plane(P)
            if np.abs((P - c) @ n).max() > flat_limit:
                return None
            normal = _area_normal(V[loops[0]])
            old = normals[r]
            length = np.linalg.norm(normal) * np.linalg.norm(old)
            # A region a few tolerances wide may turn (its vertices stay on its old
            # plane anyway); a large one keeps its direction.
            limit = cos_normal if np.linalg.norm(old) > 2 * small_area else 0.5
            if length < 1e-30:
                return None
            if normal @ old / length < limit:
                # A strip narrower than thin_width (what is left of a bevel) has no
                # direction worth keeping: only the fit to the High judges it.
                if thin is None or normal @ old <= 0 or np.ptp((P - c) @ b) > thin:
                    return None
            q_loops = [np.c_[(V[loop] - c) @ a, (V[loop] - c) @ b] for loop in loops]
            if not _new_edges_simple(q_loops, [np.asarray(loop) for loop in loops], u):
                return None
        return changed

    def deviation(v, changed, ref=None, limit=None):
        ref = high if ref is None else ref
        limit = tol if limit is None else limit
        old_loops = [regions[r][1] for r in changed]
        # Only the fan of triangles around v changes shape.
        radius = max(np.linalg.norm(V[x] - V[v]) for x in neighbours(v)) + limit
        lo, hi = V[v] - radius, V[v] + radius
        samples = ref.samples_in(lo, hi)
        if len(samples):
            samples = samples[np.linalg.norm(samples - V[v], axis=1) <= radius]
        if not len(samples):
            return np.inf
        # Unchanged neighbours still cover the High next to the moved border.
        around = {r for x in {x for loops in old_loops for loop in loops for x in loop}
                  for r in owners[x]} - set(changed)
        kept = [_region_distance(V, regions[r][1], samples) for r in around]
        before = np.min([_region_distance(V, loops, samples) for loops in old_loops] + kept, axis=0)
        under = before <= max(tol * 3, 1e-12)   # the High these regions actually cover
        samples, before = samples[under], before[under]
        kept = [k[under] for k in kept]
        worst = 0.0
        if len(samples):
            after = [_region_distance(V, loops, samples) for loops in changed.values() if loops]
            after = np.min(after + kept, axis=0) if after + kept else np.full(len(samples), np.inf)
            if np.any(after - np.maximum(before, limit) > 0):
                return np.inf
            worst = float(after.max())
        # every new border edge must lie on the High
        old_edges = {_key(a, b) for loops in old_loops for loop in loops
                     for a, b in zip(loop, loop[1:] + loop[:1])}
        probes = [V[a] * (1 - t) + V[b] * t
                  for loops in changed.values() for loop in loops
                  for a, b in zip(loop, loop[1:] + loop[:1]) if _key(a, b) not in old_edges
                  for t in (0.25, 0.5, 0.75)]
        if probes:
            border = ref.distance(np.array(probes), limit * 4)
            if np.any(border > limit):
                return np.inf
            worst = max(worst, float(border.max()))
        return worst

    heap = []
    version = defaultdict(int)

    def push(v):
        if v in keep or v not in owners or not owners[v]:
            return
        for u in neighbours(v):
            heapq.heappush(heap, (float(np.linalg.norm(V[v] - V[u])), v, u, version[v], version[u]))

    for v in list(owners):
        push(v)
    removed, folded = set(), set()
    while heap:
        _, v, u, ver_v, ver_u = heapq.heappop(heap)
        if v in removed or u in removed or version[v] != ver_v or version[u] != ver_u:
            continue
        if u not in neighbours(v):
            continue
        changed = trial(v, u)
        if folds_only or changed is None or (deviation(v, changed) == np.inf and (
                smooth is None or deviation(v, changed, smooth) == np.inf
                or deviation(v, changed, high, bulge_cap) == np.inf)):
            if fold is None or not fold(v, u):
                continue
            changed = trial(v, u, bevel_cap)
            if changed is None or deviation(v, changed, high, bevel_cap) == np.inf:
                continue
            folded.add(v)
        around = neighbours(v) | {u}
        # apply
        for r in changed:
            for loop in regions[r][1]:
                for a, b in zip(loop, loop[1:] + loop[:1]):
                    directed.pop((a, b), None)
        for r, loops in changed.items():
            regions[r] = (regions[r][0], loops)
            for loop in loops:
                for a, b in zip(loop, loop[1:] + loop[:1]):
                    directed[a, b] = r
                    owners[a].add(r)
        removed.add(v)
        touched = around - {v}
        owners.pop(v, None)
        for x in touched:
            version[x] += 1
        for x in touched:
            owners[x] = {r for r in owners[x] if any(x in loop for loop in regions[r][1])}
            push(x)
    if with_empty:
        return regions, removed, folded
    return [region for region in regions if region[1]], removed, folded


def _min_angle(P):
    """Smallest corner angle (degrees) of a triangle."""
    worst = 180.0
    for k in range(3):
        a, b = P[k - 1] - P[k], P[(k + 1) % 3] - P[k]
        length = np.linalg.norm(a) * np.linalg.norm(b)
        if length < 1e-30:
            return 0.0
        worst = min(worst, np.degrees(np.arccos(np.clip(a @ b / length, -1, 1))))
    return worst


def _fans(polys):
    """Both fan triangulations of every polygon (the two diagonals of a quad)."""
    return [[(p[s], p[(s + k) % len(p)], p[(s + k + 1) % len(p)]) for p in polys
             for k in range(1, len(p) - 1)] for s in (0, 1)]


def _fan(polys, faces, v):
    """Faces around v in order, each rotated to start right after v (v left out).

    Returns the list [(face, [next, ..., prev])] in fan order, or None when v lies
    on a border or the fan is not a single cycle."""
    rotated = {}
    for f in faces:
        p = polys[f]
        k = p.index(v)
        rotated[f] = p[k + 1:] + p[:k]
    by_last = {}
    for f, r in rotated.items():
        if r[-1] in by_last:
            return None
        by_last[r[-1]] = f
    start = next(iter(rotated))
    order, f = [], start
    while True:
        order.append((f, rotated[f]))
        f = by_last.get(rotated[f][0])
        if f is None:
            return None
        if f == start:
            break
        if len(order) > len(rotated):
            return None
    return order if len(order) == len(rotated) else None


def _join_side(side):
    """One polygon from consecutive fan faces (v removed, the spokes kept)."""
    merged = list(side[0][1])
    for _, r in side[1:]:          # each face ends where the previous one starts
        if r[-1] != merged[0]:
            return None
        merged = r[:-1] + merged
    return merged if len(merged) == len(set(merged)) and len(merged) >= 3 else None


def dissolve_straight(V, polys, labels, high_points, high_triangles, tol, split, keep=frozenset(),
                      locked=frozenset(), straight_angle=3.5, sliver_angle=20.0,
                      min_angle=8.0, cap=None, sharp_angle=15.0, rung_ratio=0.5,
                      smooth_points=None):
    """Remove Low vertices that sit on a straight line, with their cross edges.

    The line through v splits its faces into two sides; each side becomes one
    polygon without v (re-split by `split` into quads and triangles). Kept only when
    the new faces still follow the High, no triangle thinner than min_angle (or than
    before) appears, and no
    locked edge is cut or shortened. A cross edge sharper than sharp_angle goes only
    when it is a short rung (at most rung_ratio of the straight edges beside it): a
    strip folded by a bevel of the High merges into one long quad, as an artist
    would draw it, while creases running along the shape stay.
    Points on a straight line may move the Low up
    to `cap` (default `tol`) off the High: a slightly bent straight edge of the
    High is not worth a row of extra vertices. With `smooth_points` (the High
    smoothed between its creases) the new faces must also follow the smoothed High
    within `tol`: the wider limit only forgives bulges a bevel left, never a thin
    step or lip that the smoothed High still has.
    Returns (polys, labels, joined) with joined = [(a, v, b)]: edges a-v-b now a-b."""
    V = np.asarray(V, float)
    polys = [list(p) for p in polys]
    labels = list(labels)
    alive = set(range(len(polys)))
    lengths = [np.linalg.norm(V[p[k]] - V[p[k - 1]]) for p in polys for k in range(len(p))]
    cell = max(float(np.median(lengths)), tol * 4)
    high = _High(high_points, high_triangles, cell)
    smooth = None if smooth_points is None else _High(smooth_points, high_triangles, cell)
    cap = tol if cap is None else max(cap, tol)
    straight = -np.cos(np.radians(straight_angle))
    sharp_cos = np.cos(np.radians(sharp_angle))
    joined = []

    failed = set()

    def worst(faces):
        angles = [_min_angle(V[list(t)]) for t in _fans(faces)[0] if len(set(t)) == 3]
        return min(angles) if angles else 180.0

    def distances(points, faces):
        out = []
        for tris in _fans(faces):
            tris = np.array(tris)
            out.append(point_tris_distance(points, V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]))
        return np.maximum(*out)

    def fits(old, new, around, ref, limit):
        corners = V[[x for f in old for x in f]]
        lo, hi = corners.min(0) - limit, corners.max(0) + limit
        probes = []
        for tris in _fans(new):
            for t in tris:
                P = V[list(t)]
                probes += [P.mean(0), (P[0] + P[1]) / 2, (P[1] + P[2]) / 2, (P[2] + P[0]) / 2]
        if np.any(ref.distance(np.array(probes), limit * 4) > limit):
            return False
        samples = ref.samples_in(lo, hi)
        if not len(samples):
            return True
        before = distances(samples, old + around)
        under = before <= tol * 3          # the High these faces actually covered
        if not np.any(under):
            return True
        after = distances(samples[under], new + around)
        return not np.any(after - np.maximum(before[under], limit) > 0)

    def onward(previous, current, at):
        """The neighbour that continues the line previous → current, if any."""
        direction = V[current] - V[previous]
        direction = direction / (np.linalg.norm(direction) + 1e-30)
        best, best_cos = None, np.cos(np.radians(20.0))
        for f in at[current]:
            p = polys[f]
            k = p.index(current)
            for x in (p[k - 1], p[(k + 1) % len(p)]):
                step = V[x] - V[current]
                length = np.linalg.norm(step)
                if x != previous and length > 1e-30 and step @ direction / length > best_cos:
                    best, best_cos = x, step @ direction / length
        return best

    def attempt(v, faces, at):
        fan = _fan(polys, faces, v)
        if fan is None:
            return None
        spokes = [r[0] for _, r in fan]          # spoke i starts face i
        best = None
        for i in range(len(spokes)):
            for j in range(i + 1, len(spokes)):
                e1, e2 = V[spokes[i]] - V[v], V[spokes[j]] - V[v]
                length = np.linalg.norm(e1) * np.linalg.norm(e2)
                if length > 1e-30:
                    cos = e1 @ e2 / length
                    if cos < straight and (best is None or cos < best[0]):
                        best = (cos, i, j)
        if best is None:
            return None
        _, i, j = best
        a, b = spokes[i], spokes[j]
        # Straight over a longer run, not only at v: an arc turns a little at every
        # vertex and must keep them.
        ends = [onward(v, a, at) or a, onward(v, b, at) or b]
        first = V[a] - V[ends[0]] if ends[0] != a else V[v] - V[a]
        last = V[ends[1]] - V[b] if ends[1] != b else V[b] - V[v]
        length = np.linalg.norm(first) * np.linalg.norm(last)
        if length < 1e-30 or first @ last / length < -straight:
            return None
        if (_key(a, v) in locked) != (_key(v, b) in locked):
            return None
        cross = [s for k, s in enumerate(spokes) if k not in (i, j)]
        if any(_key(v, s) in locked for s in cross):
            return None
        # A sharp cross edge may only be a short rung across a strip (a fold a bevel
        # left in the High), never a crease running along the shape.
        line = min(np.linalg.norm(V[a] - V[v]), np.linalg.norm(V[b] - V[v]))
        for k, s in enumerate(spokes):
            if k in (i, j):
                continue
            n1 = _area_normal(V[polys[fan[k - 1][0]]])
            n2 = _area_normal(V[polys[fan[k][0]]])
            length = np.linalg.norm(n1) * np.linalg.norm(n2)
            sharp = length > 1e-30 and n1 @ n2 / length < sharp_cos
            if sharp and np.linalg.norm(V[s] - V[v]) > rung_ratio * line:
                return None
        sides = [fan[i:j], fan[j:] + fan[:i]]
        new = []
        for side in sides:
            if len({labels[f] for f, _ in side}) != 1:
                return None
            polygon = _join_side(side)
            if polygon is None:
                return None
            pieces = [polygon] if len(side) == 1 else split(V, polygon)
            if not pieces:
                return None
            new.append((labels[side[0][0]], pieces))
        old = [polys[f] for f, _ in fan]
        flat = [p for _, pieces in new for p in pieces]
        # Long thin triangles along a strip are fine down to min_angle.
        if worst(flat) < min(sliver_angle, worst(old) - 1e-6, min_angle):
            return None
        around = [polys[f] for f in {g for x in {x for p in old for x in p} for g in at[x]} - faces]
        if not fits(old, flat, around, high, cap):
            return None
        if smooth is not None and cap > tol and not fits(old, flat, around, smooth, tol):
            return None
        return (a, v, b), new

    changed = True
    while changed:
        changed = False
        at = defaultdict(set)
        for f in alive:
            for x in polys[f]:
                at[x].add(f)
        for v in sorted(at):
            if v in keep or v in failed:
                continue
            result = attempt(v, at[v], at)
            if result is None:
                failed.add(v)
                continue
            line, new = result
            alive.difference_update(at[v])
            for label, pieces in new:
                for piece in pieces:
                    polys.append(list(piece))
                    labels.append(label)
                    alive.add(len(polys) - 1)
            joined.append(line)
            failed.clear()
            changed = True
            break
    order = sorted(alive)
    return [polys[f] for f in order], [labels[f] for f in order], joined
