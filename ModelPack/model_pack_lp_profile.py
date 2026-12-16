"""Reduce a closed quad strip with two flat polygon caps as a coherent profile."""
from collections import defaultdict

import numpy as np


def _edge(a, b):
    return (min(a, b), max(a, b))


def _rings(faces, caps):
    owners = defaultdict(list)
    for index, face in enumerate(faces):
        for a, b in zip(face, (*face[1:], face[0])):
            owners[_edge(a, b)].append(index)
    if any(len(pair) != 2 for pair in owners.values()):
        return None

    row = faces[caps[0]]
    rings = [row]
    used = {caps[0]}
    while len(used) < len(faces):
        pairs, band = [], set()
        for a, b in zip(row, (*row[1:], row[0])):
            following = [index for index in owners[_edge(a, b)] if index not in used]
            if len(following) != 1 or following[0] in band:
                return None
            face_id = following[0]
            if face_id == caps[1]:
                if not band and len(used) == len(faces) - 1 and set(row) == set(faces[face_id]):
                    return np.asarray(rings, dtype=int)
                return None
            band.add(face_id)
            quad = faces[face_id]
            corner = quad.index(a)
            if quad[corner - 1] != b:
                return None
            pairs.append((quad[(corner + 1) % 4], quad[(corner + 2) % 4]))
        row = tuple(a for a, _ in pairs)
        if len(set(row)) != len(row) or tuple(b for _, b in pairs) != (*row[1:], row[0]):
            return None
        rings.append(row)
        used.update(band)
    return None


def _cap_axis(ring_points, tolerance):
    relative = ring_points - ring_points[0, 0]
    cap = relative[0]
    axis = np.sum(np.cross(cap, np.roll(cap, -1, axis=0)), axis=0)
    length = np.linalg.norm(axis)
    if length <= tolerance ** 2:
        return None
    axis = axis / length
    heights = relative @ axis
    if np.max(np.ptp(heights, axis=1)) > tolerance:
        return None
    if abs(heights[-1].mean() - heights[0].mean()) <= tolerance:
        return None
    step = np.diff(heights, axis=0)
    if heights[-1].mean() < heights[0].mean():
        step = -step
    if np.min(step) < -tolerance:
        return None
    # Keep polygon caps simple and rule out twisted strips.
    vectors = np.roll(ring_points, -1, axis=1) - ring_points
    turns = np.cross(vectors, np.roll(vectors, -1, axis=1)) @ axis
    if np.any(turns < -tolerance * np.linalg.norm(vectors, axis=2)):
        return None
    if np.any(np.sum(vectors * vectors[0], axis=2) <= 0):
        return None
    return float(abs(heights[-1].mean() - heights[0].mean()))


def keep_chain_points(samples, mandatory, tolerance):
    """Simplify each chain against every corresponding mesh row or column."""
    kept = set(mandatory)
    pending = list(zip(mandatory, mandatory[1:]))
    while pending:
        start, stop = pending.pop()
        if stop - start < 2:
            continue
        chord = samples[stop] - samples[start]
        points = samples[start + 1:stop] - samples[start]
        lengths = np.maximum((chord * chord).sum(axis=1), np.finfo(float).tiny)
        parameters = np.clip((points * chord).sum(axis=2) / lengths, 0, 1)
        residual = points - parameters[:, :, None] * chord
        deviation_sq = (residual * residual).sum(axis=2).max(axis=1)
        split = int(deviation_sq.argmax())
        if deviation_sq[split] > tolerance * tolerance:
            index = start + 1 + split
            kept.add(index)
            pending.extend(((start, index), (index, stop)))
    return sorted(kept)


def _mirrors(points, tolerance):
    """Identify matching columns across each reflection plane of the source."""
    local = points - points[0].mean(axis=0)
    cap = local[0]
    radii = np.linalg.norm(cap, axis=1)
    indices = np.arange(len(cap))
    matches = []
    for offset in np.flatnonzero(np.abs(radii - radii[0]) <= tolerance):
        mirrored = (offset - indices) % len(cap)
        deltas = cap - cap[mirrored]
        normal = deltas[np.linalg.norm(deltas, axis=1).argmax()]
        length = np.linalg.norm(normal)
        if length <= tolerance:
            continue
        normal = normal / length
        cap_reflected = cap - 2 * (cap @ normal)[:, None] * normal
        if np.max(np.linalg.norm(cap_reflected - cap[mirrored], axis=1)) > tolerance:
            continue
        reflected = local - 2 * (local @ normal)[:, :, None] * normal
        if np.max(np.linalg.norm(reflected - local[:, mirrored], axis=2)) <= tolerance:
            matches.append(mirrored)
    return matches


def _coarsen(points, around, along, mirrors, row_tolerance, column_tolerance):
    # Keep both the authored creases and the places where a crease starts or ends.
    row_locks = around.any(axis=1)
    row_locks[1:-1] |= (along[:-1] != along[1:]).any(axis=1)
    row_locks[[0, -1]] = True
    rows = keep_chain_points(points, np.flatnonzero(row_locks).tolist(), row_tolerance)

    columns = points.swapaxes(0, 1)
    column_locks = along.any(axis=0) | (np.roll(around, 1, axis=1) != around).any(axis=0)
    # Anchor both arcs of the perimeter at widely separated vertices.
    distance = np.linalg.norm(columns - columns[0], axis=2).max(axis=1)
    column_locks[[0, int(distance.argmax())]] = True
    required = [*np.flatnonzero(column_locks), len(columns)]
    intervals = np.concatenate((columns, columns[:1]))
    chosen = np.zeros(len(columns), dtype=bool)
    chosen[keep_chain_points(intervals, required, column_tolerance)[:-1]] = True
    while mirrors:
        expanded = chosen.copy()
        for reflected in mirrors:
            expanded |= chosen[reflected]
        if np.array_equal(expanded, chosen):
            break
        chosen = expanded
    return rows, np.flatnonzero(chosen).tolist()


def _build(ring_points, around, along, rows, columns):
    width = len(columns)
    vertices = ring_points[np.ix_(rows, columns)].reshape(-1, 3)
    faces = [tuple(range(width))]
    hard_edges = set()
    for r, source_row in enumerate(rows):
        start = r * width
        for j, source_column in enumerate(columns):
            a, b = start + j, start + (j + 1) % width
            if around[source_row, source_column]:
                hard_edges.add(_edge(a, b))
            if r < len(rows) - 1:
                faces.append((b, a, a + width, b + width))
                if along[source_row, source_column]:
                    hard_edges.add(_edge(a, a + width))
    faces.append(tuple(reversed(range(len(vertices) - width, len(vertices)))))
    return vertices, faces, hard_edges


def profile_meshes(points, faces, hard_edges, diagonal):
    """Yield aligned quad rows only for meshes with a consistent capped profile."""
    caps = [index for index, face in enumerate(faces) if len(face) != 4]
    if len(caps) != 2 or min(len(faces[index]) for index in caps) < 6:
        return
    rings = _rings(faces, caps)
    if rings is None or len(rings) < 3:
        return
    ring_points = points[rings]
    thickness = _cap_axis(ring_points, diagonal * 0.00005)
    if thickness is None:
        return

    around = np.array([[_edge(a, b) in hard_edges for a, b in zip(row, np.roll(row, -1))]
                       for row in rings])
    along = np.array([[_edge(a, b) in hard_edges for a, b in zip(first, second)]
                      for first, second in zip(rings, rings[1:])])
    row_tolerance = min(diagonal * 0.003, thickness * 0.024)
    column_tolerance = min(diagonal * 0.0028, thickness * 0.028)
    mirrors = _mirrors(ring_points, diagonal * 0.004)
    for scale in (1.0, 0.5):
        rows, columns = _coarsen(ring_points, around, along, mirrors, row_tolerance * scale,
                                 column_tolerance * scale)
        if len(columns) >= 4 and len(rows) * len(columns) < rings.size:
            yield _build(ring_points, around, along, rows, columns)
