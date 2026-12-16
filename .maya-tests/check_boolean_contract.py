"""contract_arcs checks only nearby faces; it must agree with a check of the whole mesh."""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'))
import model_pack_boolean_geometry as g


def whole_mesh(points, faces, labels, redirects, boundary):
    new_faces, new_labels = [], []
    for face, label in zip(faces, labels):
        moved = tuple(redirects.get(i, i) for i in face)
        if moved != face:
            moved = tuple(i for j, i in enumerate(moved) if i != moved[j - 1])
            if len(moved) < 3:
                continue
            if len(set(moved)) != len(moved) or not g.keeps_shape(points, face, moved):
                return None
        new_faces.append(moved)
        new_labels.append(label)
    try:
        if set(g.border(new_faces)) != boundary:
            return None
    except ValueError:
        return None
    if not g.vertex_fans_connected(set(redirects.values()), g.incidence(new_faces)):
        return None
    return new_faces, new_labels


rng = np.random.default_rng(3)
for shape in ((5, 3), (40, 3)):
    a, b = rng.normal(size=shape), rng.normal(size=shape)
    assert np.array_equal(g.cross3(a, b), np.cross(a, b))
    assert np.array_equal(g.cross3(a, b[0]), np.cross(a, b[0]))
    assert np.array_equal(g.cross3(a[0], b[0]), np.cross(a[0], b[0]))
    assert np.array_equal(g.ring_normal(a), np.cross(a, np.roll(a, -1, axis=0)).sum(axis=0))

random.seed(5)
accepted = rejected = 0
for n, closed in ((7, False), (5, True)):
    if closed:  # a torus: no border, contractions can pinch it
        grid = [[(i % n) * n + j % n for j in range(n + 1)] for i in range(n + 1)]
        u, v = np.meshgrid(np.arange(n) * 2 * np.pi / n, np.arange(n) * 2 * np.pi / n, indexing='ij')
        points = np.stack(((3 + np.cos(v)) * np.cos(u), (3 + np.cos(v)) * np.sin(u), np.sin(v)), -1).reshape(-1, 3)
    else:
        grid = [[i * (n + 1) + j for j in range(n + 1)] for i in range(n + 1)]
        points = np.array([(i, j, 0) for i in range(n + 1) for j in range(n + 1)], float)
        points += rng.normal(scale=0.08, size=points.shape)
    faces = []
    for i in range(n):
        for j in range(n):
            quad = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            faces += [quad] if random.random() < 0.5 else [quad[:3], (quad[0], quad[2], quad[3])]
    labels = list(range(len(faces)))
    pairs = sorted(g.incidence(faces))
    boundary = set(g.border(faces))
    surface = g.Surface(faces)
    for _ in range(3000):
        redirects = {}
        for a, b in random.sample(pairs, random.randint(1, 3)):
            if a not in redirects.values() and b not in redirects:
                redirects[a] = b
        expected = whole_mesh(points, faces, labels, redirects, boundary)
        assert g.contract_arcs(points, faces, labels, redirects, boundary, surface) == expected, redirects
        assert g.contract_arcs(points, faces, labels, redirects, boundary) == expected, redirects
        accepted += expected is not None
        rejected += expected is None
    # An unrelated broken edge elsewhere must still reject the contraction.
    a, b, c = faces[-1][:3]
    broken = faces + [(a, b, len(points))]
    grown = np.vstack((points, points[a] + 1))
    assert g.contract_arcs(grown, broken, labels + [0], {pairs[0][0]: pairs[0][1]}, boundary) is None
assert accepted > 50 and rejected > 50, (accepted, rejected)
print('BOOLEAN_CONTRACT_OK', accepted, rejected)
