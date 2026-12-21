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


def profile_meshes(points, faces, hard_edges, diagonal, tolerance_scale=1.):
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
    for scale in (tolerance_scale, tolerance_scale * .5):
        rows, columns = _coarsen(ring_points, around, along, mirrors, row_tolerance * scale,
                                 column_tolerance * scale)
        if len(columns) >= 4 and len(rows) * len(columns) < rings.size:
            yield _build(ring_points, around, along, rows, columns)

def _bands(faces):
    # A strip of quads connects two rings. Group adjacent strips by shared rim.
    opposite = defaultdict(set)
    along = defaultdict(set)
    for face in faces:
        if len(face) == 4:
            for i, a in enumerate(face):
                b, c, d = face[i - 3], face[i - 2], face[i - 1]
                e = tuple(sorted((a, b)))
                opposite[e].add(tuple(sorted((c, d))))
                along[a, b].add((d, c))
    seen = set()
    for start in opposite:
        if start in seen:
            continue
        a, b = start
        if len(opposite[start]) != 2:
            continue
        row, other = [], []
        while (a, b) in along and len(along[a, b]) == 1:
            edge = tuple(sorted((a, b)))
            if edge in seen:
                break
            seen.add(edge)
            row.append(a)
            other.append(b)
            d, c = next(iter(along[a, b]))
            a, b = d, c
        if (a, b) == start and len(row) >= 5 and len(set(row + other)) == len(row) * 2:
            yield row, other


def _runs(faces):
    neighbors = defaultdict(list)
    for row, other in _bands(faces):
        for a, b in ((row, other), (other, row)):
            neighbors[frozenset(a)].append(dict(zip(a, b)))
    seen = set()
    for start, links in neighbors.items():
        if start in seen or len(links) != 1:
            continue
        row = list(links[0])
        grid = [row]
        used = set(row)
        rim = start
        while rim not in seen:
            seen.add(rim)
            options = [
                link for link in neighbors[rim] if used.isdisjoint(link.values())
            ]
            if len(options) != 1:
                break
            row = [options[0][i] for i in row]
            grid.append(row)
            used.update(row)
            rim = frozenset(row)
        yield np.array(grid)


def _turns(p):
    u = p - np.roll(p, 1, axis=1)
    u /= np.maximum(np.linalg.norm(u, axis=2, keepdims=True), 1e-20)
    cos = (u * np.roll(u, -1, axis=1)).sum(axis=2)
    return np.median(np.degrees(np.arccos(np.clip(cos, -1, 1))), axis=0)


def _simplify_arc(p, indices, tolerance):
    # Split the chord at its worst sample across all sections together.
    keep = {0, len(indices) - 1}
    stack = [(0, len(indices) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        chord = p[:, indices[b]] - p[:, indices[a]]
        offset = p[:, indices[a + 1 : b]] - p[:, indices[a], None]
        t = (offset * chord[:, None]).sum(2) / np.maximum(
            (chord**2).sum(1)[:, None], 1e-30
        )
        err = np.linalg.norm(
            offset - np.clip(t, 0, 1)[:, :, None] * chord[:, None], axis=2
        ).max(0)
        if err.max() > tolerance:
            mid = a + 1 + int(err.argmax())
            keep.add(mid)
            stack.extend([(a, mid), (mid, b)])
    return [indices[i] for i in sorted(keep)]


def swept_channel(points, faces, locked, strictness):
    """Match the inner and outer bends of a constant section with two flat ends."""
    grid = max(_runs(faces), key=lambda x: x.size, default=None)
    if grid is None or len(grid) < 3 or grid.size < 0.8 * len(points):
        return None
    p = points[grid]
    width = np.linalg.norm(np.ptp(p, axis=1), axis=1).min()
    if width <= 0:
        return None
    lengths = np.linalg.norm(p - np.roll(p, 1, axis=1), axis=2)
    if np.ptp(lengths, axis=0).max() > 0.015 * width:
        return None
    ends = []
    for rim in (p[0], p[-1]):
        normal = np.linalg.svd(rim - rim.mean(0), full_matrices=False)[2][-1]
        plane = set(np.flatnonzero(abs((points - rim.mean(0)) @ normal) < width * 1e-4))
        ends.append(plane)
    if not all(set(row) <= plane for row, plane in zip((grid[0], grid[-1]), ends)):
        return None
    caps = [f for f in faces if any(set(f) <= plane for plane in ends)]
    if not caps or len(faces) - len(caps) != (len(grid) - 1) * grid.shape[1]:
        return None

    turn = _turns(p)
    sharp = set(np.flatnonzero(turn > 60))
    if len(sharp) != 4:
        return None
    from model_pack_lp_points import Strictness
    tol = width * Strictness(strictness).channel
    # Group tangent-to-tangent arcs. The two short end walls are bounded
    # by consecutive isolated corners in the cyclic list of features.
    groups = []
    n = len(turn)
    start = min(sharp)
    for k in range(n):
        i = (start + k) % n
        if turn[i] < 2:
            continue
        if i in sharp or (i - 1) % n in sharp or turn[i - 1] < 2:
            groups.append([])
        groups[-1].append(i)
    bridges = [
        i for i, g in enumerate(groups) if g[0] in sharp and groups[i - 1][0] in sharp
    ]
    if (
        len(bridges) != 2
        or bridges[1] - bridges[0] != len(groups) // 2
        or len(groups) % 2
    ):
        return None
    groups = groups[bridges[0] :] + groups[: bridges[0]]
    half = len(groups) // 2
    cap = []
    cols = []
    for a, b in zip(groups[:half], reversed(groups[half:])):
        left = _simplify_arc(p, a, tol)
        right = _simplify_arc(p, b[::-1], tol)
        if cols:
            cap.append([prev_l, left[0], right[0], prev_r])
        prev_l, prev_r = left[-1], right[-1]
        cols.extend(left + right)
        count = min(len(left), len(right)) - 1
        if count == 0 and len(left) != len(right):
            return None
        for j in range(count):

            def span(chain):
                step = (len(chain) - 1) / count
                return chain[round(j * step) : round((j + 1) * step) + 1]

            cap.append(span(left) + span(right)[::-1])
    cols.sort()
    longitudinal = _turns(p.swapaxes(0, 1))
    rows = [0, *np.flatnonzero(longitudinal[1:-1] > 2) + 1, len(grid) - 1]
    # Allow resampling of small fillets, but protect steep hard edges.
    for r, row in enumerate(grid):
        for i, v in enumerate(row):
            if (
                r not in rows
                and longitudinal[r] > 0.1
                and _edge(v, row[i - 1]) in locked
            ):
                return None
            if (
                r
                and i not in cols
                and turn[i] > 30
                and _edge(v, grid[r - 1, i]) in locked
            ):
                return None
    if len(rows) * len(cols) >= len(points):
        return None
    # Follow the source winding even if the band traversal started backwards.
    directed = {
        (f[i - 1], f[i], f[(i + 1) % 4]) for f in faces if len(f) == 4 for i in range(4)
    }
    reverse = (grid[0, 0], grid[1, 0], grid[1, 1]) not in directed
    result = []
    hard = set()
    for r, s in zip(rows, rows[1:]):
        for i, j in zip(cols, cols[1:] + cols[:1]):
            result.append([grid[r, i], grid[s, i], grid[s, j], grid[r, j]])
            if any(_edge(grid[k, i], grid[k + 1, i]) in locked for k in range(r, s)):
                hard.add(_edge(grid[r, i], grid[s, i]))
    for end in (0, -1):
        for i, j in zip(cols, cols[1:] + cols[:1]):
            if any(
                _edge(grid[end, k % n], grid[end, (k + 1) % n]) in locked
                for k in range(i, j if j > i else j + n)
            ):
                hard.add(_edge(grid[end, i], grid[end, j]))
        normals = []
        for face in cap:
            q = p[end, face] - p[end, face[0]]
            normals.append(np.cross(q, np.roll(q, -1, axis=0)).sum(0))
            result.append(list(grid[end, face][:: 1 if end == 0 else -1]))
        if np.min(np.array(normals) @ normals[0]) <= 0:
            return None
    return [list(map(int, f[::-1] if reverse else f)) for f in result], hard, tol
