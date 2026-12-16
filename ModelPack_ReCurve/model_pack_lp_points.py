"""LP Maker by points: High points go one at a time, each merged into a neighbour
(no point moves), while the surface stays on the ORIGINAL High.

A point goes when
- the new faces stay within a tolerance of the High and the High they stood for
  stays covered (two-sided), the tolerance taken from the size of that place:
  RELATIVE x the merged edge, never above CAP_SHARE x RELATIVE x the diagonal;
- no new face leans further than LEAN from more than SHARE of the High area it
  stands for (a large gentle rounding keeps its segments, a narrow support strip
  goes).
Strictness 1..10 sets RELATIVE and LEAN. Borders, hard edges, creases and material
borders are features: a point on one slides only along it, a corner stays.

Pure numpy (no Maya), so it runs in mayapy and in tests."""
import heapq
from collections import defaultdict

import numpy as np

from model_pack_boolean_geometry import cross3
from model_pack_lp_loops import HighSurface, point_tris_distance

DEFAULT_STRICTNESS = 5
# strictness 1 (loose) .. 5 (default) .. 10 (strict)
_STEPS = (1, 5, 10)
_RELATIVE = (0.25, 0.1, 0.02)
_LEAN = (30.0, 8.0, 3.0)
CAP_SHARE = 0.05
SHARE = 0.15


def limits(strictness):
    """(relative share of the merged edge, lean in degrees) for strictness 1..10."""
    s = float(np.clip(strictness, 1, 10))
    return float(np.interp(s, _STEPS, _RELATIVE)), float(np.interp(s, _STEPS, _LEAN))


def _key(a, b):
    return (a, b) if a < b else (b, a)


def _normal(P):
    return cross3(P[1] - P[0], P[2] - P[0])


def reduce(V, triangles, strictness=DEFAULT_STRICTNESS, features=frozenset(), keep=frozenset(),
           progress=None):
    """Delete points of the triangulated High.

    features: vertex pairs that stay edges (hard edges, creases, material borders).
    Returns (triangles left, for each the High triangles it stands for, feature edges)."""
    V = np.asarray(V, float)
    faces = [tuple(int(v) for v in t) for t in triangles]
    relative, lean = limits(strictness)
    diagonal = float(np.linalg.norm(np.ptp(V, axis=0)))
    cap = CAP_SHARE * relative * diagonal
    cos_lean = np.cos(np.radians(lean))
    hs = HighSurface(V, faces)
    high_n = np.array([_normal(V[list(t)]) for t in faces])
    high_area = np.linalg.norm(high_n, axis=1) / 2
    high_n /= np.linalg.norm(high_n, axis=1, keepdims=True) + 1e-30
    stands = [[i] for i in range(len(faces))]

    vert_faces = defaultdict(set)
    edge_count = defaultdict(int)
    for i, t in enumerate(faces):
        for a, b in zip(t, (t[1], t[2], t[0])):
            edge_count[_key(a, b)] += 1
        for v in t:
            vert_faces[v].add(i)
    feature = {e for e, n in edge_count.items() if n != 2} | {_key(*e) for e in features}
    feature_of = defaultdict(set)
    for a, b in feature:
        feature_of[a].add(b)
        feature_of[b].add(a)

    def neighbours(v):
        return {x for i in vert_faces[v] for x in faces[i]} - {v}

    version = defaultdict(int)
    heap = []

    def push(v):
        for u in neighbours(v):
            length = float(np.linalg.norm(V[v] - V[u]))
            heapq.heappush(heap, (length, v, u, version[v], version[u]))
            heapq.heappush(heap, (length, u, v, version[u], version[v]))

    for v in list(vert_faces):
        push(v)
    total = max(len(vert_faces), 1)
    removed = 0

    def try_collapse(gone, stay, length):
        if gone in keep:
            return False
        lines = feature_of[gone]
        if lines and (len(lines) != 2 or stay not in lines):
            return False                      # a corner stays; a line point slides along it
        fan = list(vert_faces[gone])
        shared = [i for i in fan if stay in faces[i]]
        opposite = {x for i in shared for x in faces[i]} - {gone, stay}
        if neighbours(gone) & neighbours(stay) != opposite:
            return False                      # would pinch the surface
        moved = {}
        for i in fan:
            if i in shared:
                continue
            new = tuple(stay if x == gone else x for x in faces[i])
            n0, n1 = _normal(V[list(faces[i])]), _normal(V[list(new)])
            l0, l1 = np.linalg.norm(n0), np.linalg.norm(n1)
            if l1 < 1e-14 or n0 @ n1 <= 0.2 * l0 * l1:
                return False                  # flips or degenerates
            moved[i] = (new, n1 / l1)
        if not moved:
            return False
        # the High a vanished face stood for goes to the face across its other side
        host_of = {}
        for i in shared:
            third = next(x for x in faces[i] if x not in (gone, stay))
            host = next((j for j in moved if third in faces[j]), None)
            if host is None:
                return False
            host_of[i] = host
        covered = {i: list(stands[i]) for i in moved}
        for i, host in host_of.items():
            covered[host] = covered[host] + stands[i]
        for i, (_, n) in moved.items():
            ids = covered[i]
            off = high_n[ids] @ n < cos_lean
            if off.any() and high_area[ids][off].sum() > SHARE * high_area[ids].sum():
                return False
        tol = min(cap, relative * length)
        A = np.array([V[list(t)] for t, _ in moved.values()])
        mids = (A + A[:, [1, 2, 0]]) / 2
        probes = np.vstack((A.mean(axis=1), mids.reshape(-1, 3)))
        if hs.distance(probes, tol * 1.0001).max() > tol:
            return False
        witness = hs.owned([stands[i] for i in fan])
        if len(witness):
            ring = {j for x in neighbours(gone) | {stay} for j in vert_faces[x]} - set(fan)
            tris = np.vstack((A, np.array([V[list(faces[j])] for j in ring]).reshape(-1, 3, 3)))
            if point_tris_distance(witness, tris[:, 0], tris[:, 1], tris[:, 2],
                                   skip=tol * 0.05).max() > tol:
                return False
        # apply
        for i in shared:
            stands[host_of[i]] = covered[host_of[i]]
            for x in faces[i]:
                vert_faces[x].discard(i)
            faces[i] = None
        for i, (new, _) in moved.items():
            faces[i] = new
            vert_faces[stay].add(i)
        vert_faces.pop(gone, None)
        for x in lines - {stay}:
            feature_of[x].discard(gone)
            feature_of[x].add(stay)
            feature_of[stay].add(x)
        feature_of[stay].discard(gone)
        feature_of.pop(gone, None)
        return True

    while heap:
        length, gone, stay, ver_g, ver_s = heapq.heappop(heap)
        if (gone not in vert_faces or stay not in vert_faces or version[gone] != ver_g
                or version[stay] != ver_s):
            continue
        around = neighbours(gone)
        if stay not in around or not try_collapse(gone, stay, length):
            continue
        removed += 1
        if progress and removed % 200 == 0:
            progress(removed / total)
        for x in around:
            version[x] += 1
        for x in around:
            if x in vert_faces:
                push(x)
    alive = [i for i, t in enumerate(faces) if t is not None]
    edges = {_key(a, b) for a, others in feature_of.items() for b in others}
    return [faces[i] for i in alive], [stands[i] for i in alive], edges


if __name__ == "__main__":
    # self-check: a flat 6x6 grid keeps only its 4 corners; a bent sheet keeps its crease
    n = 6
    grid = np.array([(x, y, 0.0) for y in range(n) for x in range(n)], float)
    tris = []
    for y in range(n - 1):
        for x in range(n - 1):
            a = y * n + x
            tris += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)]
    left, _, _ = reduce(grid, tris)
    assert {v for t in left for v in t} == {0, n - 1, n * n - n, n * n - 1}, left
    bent = grid.copy()
    bent[:, 2] = np.where(bent[:, 0] > 2, bent[:, 0] - 2, 0.0)
    left, _, _ = reduce(bent, tris)
    kept = {v for t in left for v in t}
    assert {2, n * n - n + 2} <= kept and len(kept) == 6, sorted(kept)
    print("ok")
