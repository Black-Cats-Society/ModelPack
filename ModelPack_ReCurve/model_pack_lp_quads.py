"""Turn flat LP Maker regions (with holes) into clean quads and triangles.

Pure numpy, no Maya. A region is a list of vertex loops: the outer loop first,
then its holes. The result is a list of simple polygons with at most four sides.

Cuts follow the way a modeller connects points:
- a cut prefers to leave both ends at right angles to the border ("rungs" across a
  strip), so two chains of a band are joined straight across instead of twisting;
- a convex corner is rarely split, a reflex corner is always resolved;
- when the only diagonals left would make a long thin polygon, a point is placed on
  the opposite edge and the cut goes through it. The neighbour polygon that shares
  that edge receives the same point, so the mesh stays watertight.
"""
from collections import defaultdict

import numpy as np


STEINER_PENALTY = 0.9
TRIANGLE_PENALTY = 0.35
MIN_EDGE_PARAMETER = 0.12
SLIVER_ANGLE = 20.0
LENGTH_WEIGHT = 0.8
STEINER_REACH = 3.0
NEIGHBOUR_REACH = 1.5
# A polygon with at least this many sides is first tried as a cap of parallel strips.
STRIP_MIN_SIDES = 5


def _key(a, b):
    return (a, b) if a < b else (b, a)


def _frame(P):
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    return c, vt[0], vt[1], vt[2]


def _cross2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _signed_area(q):
    return 0.5 * float((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum())


def _segments_cross(a, b, c, d):
    d1, d2 = _cross2(a, b, c), _cross2(a, b, d)
    d3, d4 = _cross2(c, d, a), _cross2(c, d, b)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _point_in(q, loop, point):
    inside = False
    n = len(loop)
    for k in range(n):
        a, b = q[loop[k]], q[loop[(k + 1) % n]]
        if (a[1] > point[1]) != (b[1] > point[1]):
            x = a[0] + (point[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > point[0]:
                inside = not inside
    return inside


def _interior_angle(q, prev, cur, nxt):
    u, w = q[nxt] - q[cur], q[prev] - q[cur]
    ang = np.degrees(np.arctan2(u[0] * w[1] - u[1] * w[0], u @ w))
    return float(ang % 360.0)


def _direction_angle(q, cur, target, ref):
    """Counter-clockwise angle (degrees) from cur->ref to cur->target."""
    u, w = q[ref] - q[cur], target - q[cur]
    return float(np.degrees(np.arctan2(u[0] * w[1] - u[1] * w[0], u @ w)) % 360.0)


def _badness(angle):
    return ((angle - 90.0) / 90.0) ** 2


def _split_gain(alpha, beta):
    """How much splitting an interior angle alpha into beta / alpha-beta helps."""
    return _badness(alpha) - _badness(beta) - _badness(alpha - beta)


def _cut_cost_parts(q, poly, i, j):
    n = len(poly)
    pi, ni = poly[i - 1], poly[(i + 1) % n]
    pj, nj = poly[j - 1], poly[(j + 1) % n]
    ai = _interior_angle(q, pi, poly[i], ni)
    aj = _interior_angle(q, pj, poly[j], nj)
    bi = _direction_angle(q, poly[i], q[poly[j]], ni)
    bj = _direction_angle(q, poly[j], q[poly[i]], nj)
    if not (0.5 < bi < ai - 0.5) or not (0.5 < bj < aj - 0.5):
        return None
    return _split_gain(ai, bi) + _split_gain(aj, bj)


def _valid_diagonal(q, poly, i, j):
    n = len(poly)
    ring = [q[v].tolist() for v in poly]      # plain floats: numpy is slower one by one
    a, b = ring[i], ring[j]
    if all(abs(x - y) <= 1e-8 + 1e-5 * abs(y) for x, y in zip(a, b)):
        return False
    for k in range(n):
        u, v = k, (k + 1) % n
        if i in (u, v) or j in (u, v):
            continue
        if _segments_cross(a, b, ring[u], ring[v]):
            return False
    return _point_in(ring, range(n), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))


def _piece_penalty(q, piece):
    if len(piece) == 3:
        P = np.array([q[v] for v in piece])
        return TRIANGLE_PENALTY + _thin_penalty(P)
    if len(piece) == 4:
        P = np.array([q[v] for v in piece])
        return _thin_penalty(P)
    return 0.0


def _worst_angle(P):
    n = len(P)
    worst = 180.0
    for k in range(n):
        u, w = P[k - 1] - P[k], P[(k + 1) % n] - P[k]
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        if lu < 1e-12 or lw < 1e-12:
            return 0.0
        worst = min(worst, float(np.degrees(np.arccos(np.clip(u @ w / (lu * lw), -1, 1)))))
    return worst


def _thin_penalty(P):
    """Penalise slivers: corners below SLIVER_ANGLE."""
    worst = _worst_angle(P)
    return (SLIVER_ANGLE - worst) / 10.0 if worst < SLIVER_ANGLE else 0.0


def _length_cost(q, poly, i, j):
    span = np.ptp(np.array([q[v] for v in poly]), axis=0).max() + 1e-30
    return LENGTH_WEIGHT * float(np.linalg.norm(q[poly[i]] - q[poly[j]]) / span)


def _ray_hit(q, poly, i):
    """First border point hit by the bisector of vertex i: (edge index, parameter, point)."""
    n = len(poly)
    prev, cur, nxt = q[poly[i - 1]], q[poly[i]], q[poly[(i + 1) % n]]
    alpha = _interior_angle(q, poly[i - 1], poly[i], poly[(i + 1) % n])
    u = nxt - cur
    lu = np.linalg.norm(u)
    if lu < 1e-12:
        return None
    u = u / lu
    theta = np.radians(alpha / 2)
    d = np.array([u[0] * np.cos(theta) - u[1] * np.sin(theta),
                  u[0] * np.sin(theta) + u[1] * np.cos(theta)])
    best = None
    for k in range(n):
        a, b = q[poly[k]], q[poly[(k + 1) % n]]
        if k in (i, (i - 1) % n):
            continue
        e = b - a
        den = d[0] * (-e[1]) - d[1] * (-e[0])
        if abs(den) < 1e-14:
            continue
        r = a - cur
        t = (r[0] * (-e[1]) - r[1] * (-e[0])) / den
        s = (d[0] * r[1] - d[1] * r[0]) / den
        if t > 1e-9 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best[0]):
            best = (t, k, s)
    if best is None:
        return None
    _, k, s = best
    return k, s


class _Splitter:
    def __init__(self, V, polygons, frames, max_steiner):
        self.V = [np.asarray(v, float) for v in V]
        self.polys = {}
        self.frame_of = {}
        self.q = {}
        self.edge_owner = defaultdict(set)
        self.steiner_budget = max_steiner
        self.inserted = []  # (a, b, new) for shading and border bookkeeping
        self.next_id = 0
        self.frames = frames
        for poly, frame in zip(polygons, frames):
            self._add(list(poly), frame)

    def _add(self, poly, frame):
        pid = self.next_id
        self.next_id += 1
        self.polys[pid] = poly
        self.frame_of[pid] = frame
        for k in range(len(poly)):
            self.edge_owner[_key(poly[k], poly[(k + 1) % len(poly)])].add(pid)
        return pid

    def _remove(self, pid):
        poly = self.polys.pop(pid)
        for k in range(len(poly)):
            self.edge_owner[_key(poly[k], poly[(k + 1) % len(poly)])].discard(pid)
        return poly

    def _coords(self, pid):
        c, u, w = self.frame_of[pid][:3]
        return {v: np.array([(self.V[v] - c) @ u, (self.V[v] - c) @ w]) for v in self.polys[pid]}

    def _oriented(self, pid):
        q = self._coords(pid)
        poly = self.polys[pid]
        if _signed_area(np.array([q[v] for v in poly])) < 0:
            # flip the 2D frame so the polygon is counter-clockwise
            c, u, w, n, region = self.frame_of[pid]
            self.frame_of[pid] = (c, u, -w, -n, region)
            q = self._coords(pid)
        return q

    def _insert(self, a, b, point):
        new = len(self.V)
        self.V.append(point)
        self.inserted.append((a, b, new))
        touched = []
        for pid in list(self.edge_owner.get(_key(a, b), ())):
            poly = self.polys[pid]
            frame = self.frame_of[pid]
            n = len(poly)
            for k in range(n):
                if _key(poly[k], poly[(k + 1) % n]) == _key(a, b):
                    poly = poly[:k + 1] + [new] + poly[k + 1:]
                    break
            self._remove(pid)
            touched.append((pid, self._add(poly, frame)))
        return new, touched

    def _narrow_across(self, pid, a, b, rung):
        """The polygon on the other side of edge a-b must be a strip too, so the
        cut through the new point continues as a short rung and never as a long
        line over a large face."""
        pa, pb = self.V[a], self.V[b]
        axis = pb - pa
        length = np.linalg.norm(axis)
        if length < 1e-12:
            return False
        axis = axis / length
        for other in self.edge_owner.get(_key(a, b), ()):
            if other == pid:
                continue
            offsets = np.array([self.V[v] - pa for v in self.polys[other]])
            across = offsets - np.outer(offsets @ axis, axis)
            if np.linalg.norm(across, axis=1).max() > NEIGHBOUR_REACH * rung:
                return False
        return True

    def best_cut(self, pid):
        poly = self.polys[pid]
        q = self._oriented(pid)
        n = len(poly)
        existing = self.edge_owner
        best = None
        sliver = False
        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                if poly[i] == poly[j] or _key(poly[i], poly[j]) in existing and existing[_key(poly[i], poly[j])]:
                    continue
                if not _valid_diagonal(q, poly, i, j):
                    continue
                gain = _cut_cost_parts(q, poly, i, j)
                if gain is None:
                    continue
                first = poly[i:j + 1]
                second = poly[j:] + poly[:i + 1]
                score = gain - _length_cost(q, poly, i, j)
                score -= _piece_penalty(q, first) + _piece_penalty(q, second)
                # Even pieces end in quads.
                score -= 0.15 * ((len(first) % 2) + (len(second) % 2))
                if best is None or score > best[0]:
                    best = (score, "diagonal", i, j)
                    sliver = any(len(piece) <= 4 and _worst_angle(
                        np.array([q[v] for v in piece])) < SLIVER_ANGLE for piece in (first, second))
        # A point on the opposite edge only replaces diagonals that make slivers.
        if self.steiner_budget > 0 and (best is None or sliver):
            for i in range(n):
                alpha = _interior_angle(q, poly[i - 1], poly[i], poly[(i + 1) % n])
                if alpha < 150.0:
                    continue
                hit = _ray_hit(q, poly, i)
                if hit is None:
                    continue
                k, s = hit
                if not (MIN_EDGE_PARAMETER < s < 1 - MIN_EDGE_PARAMETER):
                    continue
                a, b = poly[k], poly[(k + 1) % n]
                if poly[i] in (a, b):
                    continue
                point2 = q[a] + s * (q[b] - q[a])
                # Only short rungs across a strip, never long cuts over a big face.
                reach = max(np.linalg.norm(q[poly[i - 1]] - q[poly[i]]),
                            np.linalg.norm(q[poly[(i + 1) % n]] - q[poly[i]]))
                rung = np.linalg.norm(point2 - q[poly[i]])
                if rung > STEINER_REACH * reach or not self._narrow_across(pid, a, b, rung):
                    continue
                gain = _split_gain(alpha, alpha / 2) + _split_gain(180.0, 90.0)
                span = np.ptp(np.array([q[v] for v in poly]), axis=0).max() + 1e-30
                score = gain - STEINER_PENALTY - LENGTH_WEIGHT * float(np.linalg.norm(point2 - q[poly[i]]) / span)
                # the two new pieces, with the new point standing in
                first = poly[i:k + 1] if i <= k else poly[i:] + poly[:k + 1]
                second = poly[k + 1:i + 1] if k + 1 <= i else poly[k + 1:] + poly[:i + 1]
                fake = dict(q)
                fake[-1] = point2
                score -= _piece_penalty(fake, first + [-1]) + _piece_penalty(fake, [-1] + second)
                score -= 0.15 * (((len(first) + 1) % 2) + ((len(second) + 1) % 2))
                if best is None or score > best[0] + 1e-9:
                    best = (score, "steiner", i, k, s)
        return best

    def strip_fill(self, pid):
        """Close a cap the way a modeller does: parallel rungs between the two halves
        of its border, so a round or convex cap becomes one row of quads.

        The border is zipped from every possible start; a start counts when every
        rung is a free diagonal inside the polygon and every piece is convex. The
        shortest rungs win (they run across the narrow side). None: no such start."""
        poly = self.polys[pid]
        q = self._oriented(pid)
        n = len(poly)
        if n < STRIP_MIN_SIDES:
            return None
        best = None
        for start in range(n):
            rungs = [((start - k) % n, (start + 1 + k) % n) for k in range(1, (n - 2) // 2 + 1)]
            if (n - 2) % 2 == 0:
                rungs.pop()            # the last pair is already an edge of the end quad
            total, pieces, lower, upper = 0.0, [], [start, (start + 1) % n], None
            for i, j in rungs:
                a, b = poly[i], poly[j]
                if self.edge_owner.get(_key(a, b)) or not _valid_diagonal(q, poly, i, j):
                    pieces = None
                    break
                pieces.append([poly[i], poly[lower[0]], poly[lower[1]], poly[j]])
                lower = [i, j]
                total += float(np.linalg.norm(q[a] - q[b]))
                if best is not None and total >= best[0]:
                    pieces = None
                    break
            if pieces is None:
                continue
            i, j = lower
            last = [poly[i]]
            k = (j + 1) % n
            tail = [poly[j]]
            while k != i:
                tail.append(poly[k])
                k = (k + 1) % n
            pieces.append(tail + last)
            if any(len(piece) > 4 or len(set(piece)) != len(piece) for piece in pieces):
                continue
            convex = True
            for piece in pieces:
                # piece = [rung start, previous pair..., rung end]: reorder to a loop
                P = np.array([q[v] for v in piece])
                area = _signed_area(P)
                if area <= 1e-14 or any(_cross2(P[m - 1], P[m], P[(m + 1) % len(P)]) < -1e-12
                                        for m in range(len(P))):
                    convex = False
                    break
            if convex:
                best = (total, pieces)
        return None if best is None else best[1]

    def run(self):
        for pid in [pid for pid, poly in self.polys.items() if len(poly) > 4]:
            pieces = self.strip_fill(pid)
            if pieces:
                frame = self.frame_of[pid]
                self._remove(pid)
                for piece in pieces:
                    self._add(piece, frame)
        queue = [pid for pid, poly in self.polys.items() if len(poly) > 4]
        guard = 0
        while queue and guard < 20000:
            guard += 1
            pid = queue.pop()
            if pid not in self.polys or len(self.polys[pid]) <= 4:
                continue
            cut = self.best_cut(pid)
            if cut is None:
                continue  # left as an n-gon; the caller fans it
            poly = self.polys[pid]
            frame = self.frame_of[pid]
            if cut[1] == "steiner":
                _, _, i, k, s = cut
                a, b = poly[k], poly[(k + 1) % len(poly)]
                point = self.V[a] + s * (self.V[b] - self.V[a])
                self.steiner_budget -= 1
                start = poly[i]
                new, touched = self._insert(a, b, point)
                current = pid
                for old_pid, other in touched:
                    if old_pid == current:
                        pid = other
                    elif len(self.polys[other]) > 4:
                        queue.append(other)
                poly = self.polys[pid]
                i, j = poly.index(start), poly.index(new)
                frame = self.frame_of[pid]
            else:
                _, _, i, j = cut
            i, j = min(i, j), max(i, j)
            self._remove(pid)
            first = poly[i:j + 1]
            second = poly[j:] + poly[:i + 1]
            for piece in (first, second):
                new_pid = self._add(piece, frame)
                if len(piece) > 4:
                    queue.append(new_pid)
            # neighbours that received a point and are now pentagons need a cut too
            queue.extend(p for p, poly2 in self.polys.items() if len(poly2) > 4 and p not in queue)
        out, owners = [], []
        for pid in self.polys:
            pieces = _finish(self, pid)
            out.extend(pieces)
            owners.extend([self.frame_of[pid][4]] * len(pieces))
        return self.V, out, self.inserted, owners


def _finish(splitter, pid):
    """Return final pieces: convex quads stay, concave quads and leftovers fan."""
    poly = splitter.polys[pid]
    q = splitter._oriented(pid)
    if len(poly) == 4:
        P = np.array([q[v] for v in poly])
        if all(_cross2(P[k - 1], P[k], P[(k + 1) % 4]) > 0 for k in range(4)):
            return [tuple(poly)]
        k = max(range(4), key=lambda k: _interior_angle(q, poly[k - 1], poly[k], poly[(k + 1) % 4]))
        return [(poly[k], poly[(k + 1) % 4], poly[(k + 2) % 4]),
                (poly[k], poly[(k + 2) % 4], poly[(k + 3) % 4])]
    if len(poly) <= 3:
        return [tuple(poly)]
    return _ear_clip(q, poly)


def _ear_clip(q, poly):
    idx = list(poly)
    out = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        best = None
        n = len(idx)
        for k in range(n):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % n]
            if _cross2(q[a], q[b], q[c]) <= 1e-14:
                continue
            if any(_cross2(q[a], q[b], q[x]) >= 0 and _cross2(q[b], q[c], q[x]) >= 0
                   and _cross2(q[c], q[a], q[x]) >= 0 for x in idx if x not in (a, b, c)):
                continue
            P = np.array([q[a], q[b], q[c]])
            score = -_thin_penalty(P)
            if best is None or score > best[0]:
                best = (score, k)
        if best is None:
            break
        k = best[1]
        n = len(idx)
        out.append((idx[k - 1], idx[k], idx[(k + 1) % n]))
        idx.pop(k)
    out.append(tuple(idx))
    return out


# --------------------------------------------------------------------------- holes

def _bridge(V, loops):
    """Cut a region with holes into simple polygons with two rungs per hole."""
    P = np.array([V[v] for loop in loops for v in loop])
    c, u, w, n = _frame(P)
    q = {v: np.array([(V[v] - c) @ u, (V[v] - c) @ w]) for loop in loops for v in loop}
    outer = list(loops[0])
    if _signed_area(np.array([q[v] for v in outer])) < 0:
        w, n = -w, -n
        q = {v: np.array([x[0], -x[1]]) for v, x in q.items()}
    holes = [list(loop) for loop in loops[1:]]
    pending = [(outer, holes)]
    result = []
    frame = (c, u, w, n)
    while pending:
        outer, holes = pending.pop()
        if _signed_area(np.array([q[v] for v in outer])) < 0:
            outer = outer[::-1]
        if not holes:
            result.append(outer)
            continue
        hole = holes[0]
        if _signed_area(np.array([q[v] for v in hole])) > 0:
            hole = hole[::-1]  # holes run clockwise
        rest = holes[1:]
        everything = [outer] + holes
        segments = [(loop[k], loop[(k + 1) % len(loop)]) for loop in everything
                    for k in range(len(loop))]
        rungs = []
        for hi, h in enumerate(hole):
            hp, hn = hole[hi - 1], hole[(hi + 1) % len(hole)]
            # inside the region means outside the hole: interior angle of the region
            ah = _interior_angle(q, hp, h, hn)
            for oi, o in enumerate(outer):
                op, on = outer[oi - 1], outer[(oi + 1) % len(outer)]
                a, b = q[h], q[o]
                if any(_segments_cross(a, b, q[s], q[t]) for s, t in segments
                       if h not in (s, t) and o not in (s, t)):
                    continue
                mid = (a + b) / 2
                if not _point_in(q, outer, mid) or _point_in(q, hole, mid):
                    continue
                if any(_point_in(q, other, mid) for other in rest):
                    continue
                ao = _interior_angle(q, op, o, on)
                bo = _direction_angle(q, o, q[h], on)
                bh = _direction_angle(q, h, q[o], hn)
                if not (0.5 < bo < ao - 0.5) or not (0.5 < bh < ah - 0.5):
                    continue
                span = np.ptp(np.array([q[v] for v in outer]), axis=0).max() + 1e-30
                score = (_split_gain(ao, bo) + _split_gain(ah, bh)
                         - 0.25 * float(np.linalg.norm(a - b) / span))
                rungs.append((score, hi, oi))
        rungs.sort(reverse=True)
        chosen = None
        for score, hi, oi in rungs:
            for score2, hj, oj in rungs:
                if hj == hi or oj == oi:
                    continue
                a, b = q[hole[hi]], q[outer[oi]]
                c2, d2 = q[hole[hj]], q[outer[oj]]
                if _segments_cross(a, b, c2, d2):
                    continue
                # the two pieces must not be inverted
                piece1, piece2 = _cut_annulus(outer, hole, oi, hi, oj, hj)
                if (_signed_area(np.array([q[v] for v in piece1])) <= 0
                        or _signed_area(np.array([q[v] for v in piece2])) <= 0):
                    continue
                chosen = (piece1, piece2)
                break
            if chosen:
                break
        if chosen is None:
            return None, frame
        for piece in chosen:
            inner = [h for h in rest if _point_in(q, piece, q[h[0]])]
            pending.append((piece, inner))
    return result, frame


def _cut_annulus(outer, hole, oi, hi, oj, hj):
    """Two simple polygons from the outer loop (ccw), the hole (cw) and two rungs."""
    def walk(loop, start, stop):
        out = [loop[start]]
        k = start
        while k != stop:
            k = (k + 1) % len(loop)
            out.append(loop[k])
        return out
    first = walk(outer, oi, oj) + walk(hole, hj, hi)
    second = walk(outer, oj, oi) + walk(hole, hi, hj)
    return first, second


def quad_regions(V, regions, max_steiner=None):
    """Split flat regions (outer loop + holes) into quads and triangles.

    Returns (V, polygons, inserted, owners): V may have extra points placed on the
    edges listed in inserted as (a, b, new); owners gives the region of each
    polygon. Returns None when a region with holes cannot be bridged."""
    V = [np.asarray(v, float) for v in V]
    polygons, frames = [], []
    for region, loops in enumerate(regions):
        if len(loops) == 1:
            P = np.array([V[v] for v in loops[0]])
            polygons.append(list(loops[0]))
            frames.append((*_frame(P), region))
            continue
        pieces, frame = _bridge(V, loops)
        if pieces is None:
            return None
        polygons.extend(pieces)
        frames.extend([(*frame, region)] * len(pieces))
    if max_steiner is None:
        max_steiner = len(polygons)
    splitter = _Splitter(V, polygons, frames, max_steiner)
    return splitter.run()
