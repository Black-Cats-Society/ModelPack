"""The fast point-triangle distances must equal the plain formula, bit for bit."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'))
import model_pack_lp_loops as loops


def plain(P, A, B, C, skip):
    ab, ac = B - A, C - A
    n = np.cross(ab, ac)
    nn = (n * n).sum(-1) + 1e-30
    d00, d01, d11 = (ac * ac).sum(-1), (ac * ab).sum(-1), (ab * ab).sum(-1)
    den = d00 * d11 - d01 * d01 + 1e-30
    p = P[:, None, :]
    w = ((p - A) * n).sum(-1) / nn
    v2 = p - w[..., None] * n - A
    d20, d21 = (v2 * ac).sum(-1), (v2 * ab).sum(-1)
    u, v = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    best = np.where((u >= 0) & (v >= 0) & (u + v <= 1), np.abs(w) * np.sqrt(nn), np.inf).min(1)
    rows = best > skip
    for a, b in ((A, B), (B, C), (C, A)):
        e = b - a
        t = np.clip(((p - a) * e).sum(-1) / ((e * e).sum(-1) + 1e-30), 0, 1)
        edge = np.linalg.norm(p - (a + t[..., None] * e), axis=-1).min(1)
        best[rows] = np.minimum(best[rows], edge[rows])
    return best


rng = np.random.default_rng(1)
for count, size in ((1, 1), (7, 3), (90, 200)):
    P = rng.normal(size=(count, 3))
    A, B, C = rng.normal(size=(3, size, 3))
    for skip in (0.0, 0.2):
        expected = plain(P, A, B, C, skip)
        assert np.array_equal(loops.point_tris_distance(P, A, B, C, skip=skip), expected)
    for tol in np.quantile(plain(P, A, B, C, 0.0), (0.0, 0.5, 1.0)):
        assert loops.points_near_tris(P, A, B, C, tol) == (plain(P, A, B, C, tol * 0.05).max() <= tol)
assert np.isinf(loops.point_tris_distance(P, A[:0], B[:0], C[:0])).all()

n = 9
V = np.array([(x, y, 0.3 * np.sin(x)) for y in range(n) for x in range(n)], float)
F = [(y * n + x, y * n + x + 1, (y + 1) * n + x + 1, (y + 1) * n + x) for y in range(n - 1) for x in range(n - 1)]
high = loops.HighSurface(V, F)
answers = set()
for _ in range(400):
    P = V[rng.integers(len(V))] + rng.normal(scale=0.2, size=(5, 3))
    for tol in (0.0, 0.1, 0.4):
        expected = high.distance(P, tol * 1.0001).max() <= tol
        assert high.near(P, tol) == expected
        answers.add((tol, bool(expected)))
assert {(0.4, True), (0.4, False)} <= answers
print('LP_DISTANCE_OK')
