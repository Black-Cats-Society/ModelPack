"""Feature-edge cleanup for LP Maker ("hard edges at 1 degree, delete the rest").

Pure numpy, so the same decisions run in mayapy and in tests. The result is a list
of edges to delete and of vertices to delete; Maya applies them with polyDelEdge /
polyDelVertex, so UVs, normals and materials of the surviving geometry stay intact.

Rules
1. An edge is a FEATURE edge when the angle between its faces is above `angle`
   (1 degree by default), when it is a border, a material border, a hard edge or a
   crease. Feature edges are never deleted: bevels and rounded strips stay exactly
   as modelled.
2. Every other edge is deleted while
   - the two faces are still different regions (deleting an edge inside one region
     would cut a hole or a slit),
   - the merged region stays one simple polygon (no pinched vertex),
   - the merged region stays flat: every original face normal lies within
     `planar_angle` of the region normal (gentle curvature never folds into one
     big non-planar n-gon).
3. A vertex left with exactly two edges is deleted only when those edges are
   collinear within `straight_angle`; a real corner of the outline stays.
"""
from collections import defaultdict

import numpy as np
import lp_native


def _key(a, b):
    return (a, b) if a < b else (b, a)


def face_normals(V, F):
    out = np.zeros((len(F), 3))
    crosses = lp_native.face_cross(V, F)
    for i, f in enumerate(F):
        if crosses is None:
            P = V[list(f)]
            n = np.cross(P, np.roll(P, -1, axis=0)).sum(0)
        else:
            n = crosses[i]
        length = np.linalg.norm(n)
        out[i] = n / length if length > 1e-30 else n
    return out


def face_areas(V, F):
    out = np.zeros(len(F))
    crosses = lp_native.face_cross(V, F)
    for i, f in enumerate(F):
        if crosses is None:
            P = V[list(f)]
            n = np.cross(P, np.roll(P, -1, axis=0)).sum(0)
        else:
            n = crosses[i]
        out[i] = 0.5 * np.linalg.norm(n)
    return out


def edge_table(F):
    edge_faces = defaultdict(list)
    for i, f in enumerate(F):
        for k in range(len(f)):
            edge_faces[_key(f[k], f[(k + 1) % len(f)])].append(i)
    return edge_faces


def dihedral(normals, faces):
    if len(faces) != 2:
        return 180.0
    c = float(np.clip(normals[faces[0]] @ normals[faces[1]], -1.0, 1.0))
    return float(np.degrees(np.arccos(c)))


class _Regions:
    """Union of faces with an incrementally maintained boundary (directed half-edges)."""

    def __init__(self, F, normals, areas, holes=False):
        self.holes = holes
        self.parent = list(range(len(F)))
        self.boundary = [{(f[k], f[(k + 1) % len(f)]) for k in range(len(f))} for f in F]
        self.members = [[i] for i in range(len(F))]
        self.normal = [normals[i] * areas[i] for i in range(len(F))]
        self.normals = normals

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def try_merge(self, a, b, cos_planar, V=None, flat_tol=None):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False  # same region already: deleting the edge would cut a hole/slit
        merged = set(self.boundary[ra]) | set(self.boundary[rb])
        shared = {(u, v) for (u, v) in merged if (v, u) in merged}
        merged -= shared
        # simple loops: every vertex leaves the boundary exactly once (no pinch)
        out_deg = defaultdict(int)
        for u, _ in merged:
            out_deg[u] += 1
            if out_deg[u] > 1:
                return False
        if not merged:
            return False
        if not self.holes:
            nxt = dict(merged)
            start = next(iter(nxt))
            cur, steps = nxt[start], 1
            while cur != start:
                cur = nxt.get(cur)
                steps += 1
                if cur is None or steps > len(nxt):
                    return False
            if steps != len(nxt):
                return False
        # flatness: every member face within the planar angle of the merged normal
        n = self.normal[ra] + self.normal[rb]
        length = np.linalg.norm(n)
        if length < 1e-30:
            return False
        n = n / length
        members = self.members[ra] + self.members[rb]
        if flat_tol is None:
            if (self.normals[members] @ n).min() < cos_planar:
                return False
        else:
            # flat by distance: all region vertices within flat_tol of the best plane
            verts = list({u for u, _ in merged} | {u for u, _ in self.inner_vertices(ra, rb, merged)})
            P = V[verts]
            c = P.mean(0)
            _, _, vt = np.linalg.svd(P - c)
            if np.abs((P - c) @ vt[2]).max() > flat_tol:
                return False
        self.last_shared = {(u, v) if u < v else (v, u) for (u, v) in shared}
        self.parent[rb] = ra
        self.boundary[ra] = merged
        self.members[ra] = members
        self.normal[ra] = self.normal[ra] + self.normal[rb]
        self.boundary[rb] = set()
        self.members[rb] = []
        return True

    def inner_vertices(self, ra, rb, merged):
        """Vertices that become interior to the merged region (as pseudo half-edges)."""
        before = {u for u, _ in self.boundary[ra]} | {u for u, _ in self.boundary[rb]}
        after = {u for u, _ in merged}
        return [(u, u) for u in before - after]

    def polygons(self):
        out = []
        for r in range(len(self.parent)):
            if self.find(r) != r or not self.boundary[r]:
                continue
            out.append((r, tuple(self.loops(r)[0])))
        return out

    def loops(self, r):
        """Boundary loops of a region, the longest (outer) loop first."""
        nxt = dict(self.boundary[r])
        loops = []
        while nxt:
            start = min(nxt)
            loop, cur = [start], nxt.pop(start)
            while cur != start:
                loop.append(cur)
                cur = nxt.pop(cur)
            loops.append(loop)
        return loops

    def regions(self):
        return [(r, self.members[r], self.loops(r)) for r in range(len(self.parent))
                if self.find(r) == r and self.boundary[r]]


def plan(V, F, angle=1.0, planar_angle=None, straight_angle=None, locked=frozenset(),
         keep=frozenset(), crease_angle=None, flat_tol=None, holes=False):
    """Decide what to delete. Returns dict with
    delete_edges   -- vertex pairs of edges to delete,
    delete_vertices-- vertex ids to delete afterwards (straight winged vertices),
    faces          -- the resulting polygons (for checks and previews),
    feature_edges  -- vertex pairs kept as features."""
    V = np.asarray(V, float)
    F = [tuple(int(v) for v in f) for f in F]
    planar_angle = angle * 2.0 if planar_angle is None else planar_angle
    straight_angle = angle if straight_angle is None else straight_angle
    normals = face_normals(V, F)
    areas = face_areas(V, F)
    edges = edge_table(F)
    feature = set()
    soft = []
    limit = angle if crease_angle is None else crease_angle
    shared = [(e, fs) for e, fs in edges.items() if len(fs) == 2 and e not in locked]
    cosines = lp_native.edge_cos(normals, [fs for _, fs in shared])
    sharp = set()
    if cosines is not None and 0 <= limit < 180:
        cutoff = np.cos(np.radians(limit))
        sharp = {e for (e, _), value in zip(shared, cosines) if value < cutoff - 1e-12}
    for e, fs in edges.items():
        if e in sharp or e in locked or len(fs) != 2:
            feature.add(e)
            continue
        a = dihedral(normals, fs)
        if e in locked or len(fs) != 2 or a > limit:
            feature.add(e)
        else:
            length = float(np.linalg.norm(V[e[0]] - V[e[1]]))
            soft.append((a, -length, e))
    # flattest and longest first: big flat areas grow first, short bridges stay last
    soft.sort()
    regions = _Regions(F, normals, areas, holes)
    cos_planar = float(np.cos(np.radians(planar_angle)))
    deleted = []
    for _, _, e in soft:
        a, b = edges[e]
        tol = flat_tol if (flat_tol is not None) else None
        if regions.try_merge(a, b, cos_planar, V, tol):
            # every edge the two regions shared disappears, not just this one
            deleted.extend(regions.last_shared)
        elif regions.find(a) != regions.find(b):
            feature.add(e)
    deleted = sorted(set(deleted))
    feature -= set(deleted)
    found = regions.regions()
    faces = [tuple(loops[0]) for _, _, loops in found if len(loops) == 1]
    # straight winged vertices
    cos_straight = float(np.cos(np.radians(straight_angle)))
    vertex_edges = defaultdict(set)
    for f in (loop for _, _, loops in found for loop in loops):
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            vertex_edges[a].add(b)
            vertex_edges[b].add(a)
    drop = set()
    for v, nb in vertex_edges.items():
        if len(nb) != 2 or v in keep:
            continue
        a, b = nb
        u, w = V[a] - V[v], V[b] - V[v]
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        if lu < 1e-30 or lw < 1e-30:
            continue
        if -(u @ w) / (lu * lw) >= cos_straight:
            drop.add(v)
    if drop:
        faces = [g for g in (tuple(x for x in f if x not in drop) for f in faces) if len(g) >= 3]
    region_loops = []
    for _, members, loops in found:
        loops = [[x for x in loop if x not in drop] for loop in loops]
        loops = [loop for loop in loops if len(loop) >= 3]
        if loops:
            # the outer loop has the largest area
            areas = [np.linalg.norm(np.cross(V[loop], np.roll(V[loop], -1, axis=0)).sum(0))
                     for loop in loops]
            order = sorted(range(len(loops)), key=lambda k: -areas[k])
            region_loops.append((members, [loops[k] for k in order]))
    return dict(delete_edges=deleted, delete_vertices=sorted(drop), faces=faces,
                feature_edges=sorted(feature), regions=region_loops)


# --------------------------------------------------------------------------- n-gon split

def _project(V, face):
    P = V[list(face)]
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    n = vt[2]
    u = vt[0]
    w = np.cross(n, u)
    q = np.c_[(P - c) @ u, (P - c) @ w]
    area = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    if area < 0:
        q[:, 1] *= -1
    return q


def _cross2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _seg_hits(q, i, j, idx):
    """Does diagonal i-j cross any boundary edge of polygon idx (2D)?"""
    a, b = q[i], q[j]
    n = len(idx)
    for k in range(n):
        u, v = idx[k], idx[(k + 1) % n]
        if u in (i, j) or v in (i, j):
            continue
        c, d = q[u], q[v]
        d1, d2 = _cross2(a, b, c), _cross2(a, b, d)
        d3, d4 = _cross2(c, d, a), _cross2(c, d, b)
        if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
            return True
    return False


def _inside(q, idx, pos, i, j):
    """Diagonal midpoint lies inside the polygon and leaves i inward."""
    m = (q[i] + q[j]) / 2
    inside = False
    n = len(idx)
    for k in range(n):
        a, b = q[idx[k]], q[idx[(k + 1) % n]]
        if (a[1] > m[1]) != (b[1] > m[1]):
            x = a[0] + (m[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > m[0]:
                inside = not inside
    return inside


def _corner_quality(q, poly):
    """Smallest interior angle (degrees) of a convex polygon, 0 if not convex."""
    worst = 180.0
    n = len(poly)
    for k in range(n):
        a, b, c = q[poly[k - 1]], q[poly[k]], q[poly[(k + 1) % n]]
        if _cross2(a, b, c) <= 1e-14:
            return 0.0
        u, w = a - b, c - b
        cos = (u @ w) / (np.linalg.norm(u) * np.linalg.norm(w) + 1e-30)
        worst = min(worst, float(np.degrees(np.arccos(np.clip(cos, -1, 1)))))
    return worst


def split_polygon(V, face, max_sides=4, taken=None):
    """Split one polygon into convex quads and triangles with clean diagonals:
    repeatedly cut off the best-shaped quad (or triangle) at the boundary."""
    face = list(face)
    if len(face) <= max_sides:
        return [tuple(face)]
    q = _project(V, face)
    idx = list(range(len(face)))
    pieces = []
    guard = 0
    while len(idx) > max_sides and guard < 1000:
        guard += 1
        best = None
        n = len(idx)
        for k in range(n):
            for size in (4, 3):
                if size > n - 1:
                    continue
                part = [idx[(k + s) % n] for s in range(size)]
                i, j = part[0], part[-1]
                if taken is not None and _key(face[i], face[j]) in taken:
                    continue  # that edge already exists elsewhere: would be non-manifold
                if _seg_hits(q, i, j, idx) or not _inside(q, idx, None, i, j):
                    continue
                quality = _corner_quality(q, part)
                if quality <= 1.0:
                    continue
                rest = [x for x in idx if x not in part[1:-1]]
                # quads are preferred; a short diagonal keeps pieces compact
                length = np.linalg.norm(q[i] - q[j])
                score = quality + (25.0 if size == 4 else 0.0) - 5.0 * length / (np.ptp(q, 0).max() + 1e-30)
                if best is None or score > best[0]:
                    best = (score, part, rest)
        if best is None:
            # no clean convex piece: ear-clip the rest, best minimum angle first
            ear = None
            n = len(idx)
            for k in range(n):
                a, b, c = idx[k - 1], idx[k], idx[(k + 1) % n]
                if _cross2(q[a], q[b], q[c]) <= 1e-14:
                    continue
                if taken is not None and _key(face[a], face[c]) in taken:
                    continue
                if any(_cross2(q[a], q[b], q[x]) >= 0 and _cross2(q[b], q[c], q[x]) >= 0
                       and _cross2(q[c], q[a], q[x]) >= 0 for x in idx if x not in (a, b, c)):
                    continue
                quality = _corner_quality(q, [a, b, c])
                if ear is None or quality > ear[0]:
                    ear = (quality, [a, b, c])
            if ear is None:
                break  # degenerate remainder: leave it whole rather than break it
            part = ear[1]
            pieces.append(tuple(face[x] for x in part))
            if taken is not None:
                taken.add(_key(face[part[0]], face[part[-1]]))
            idx = [x for x in idx if x != part[1]]
            continue
        _, part, rest = best
        pieces.append(tuple(face[x] for x in part))
        if taken is not None:
            taken.add(_key(face[part[0]], face[part[-1]]))
        idx = rest
    pieces.append(tuple(face[x] for x in idx))
    return pieces


def split_ngons(V, faces, max_sides=4):
    """Split every n-gon; a new diagonal never repeats an existing edge."""
    taken = set(edge_table(faces))
    out = []
    for f in faces:
        out.extend(split_polygon(V, f, max_sides, taken))
    return out
