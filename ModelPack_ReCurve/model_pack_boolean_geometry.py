"""Solid Boolean and polygon reconstruction, independent of any DCC."""
from collections import defaultdict, deque
from dataclasses import dataclass
import importlib.util
import os
from pathlib import Path
import sys

import numpy as np


def load_kernel():
    module_name = "_model_pack.manifold3d"
    if module_name in sys.modules:
        return sys.modules[module_name]
    vendor = Path(__file__).resolve().parent / "vendor" / "manifold"
    folder = vendor / f"cp{sys.version_info.major}{sys.version_info.minor}"
    candidates = list(folder.glob("manifold3d.*-win_amd64.pyd"))
    if sys.platform != "win32" or len(candidates) != 1:
        raise RuntimeError("Boolean requires the Model Pack Windows build for Maya 2025 or 2027.")
    try:
        with os.add_dll_directory(str(folder)):
            spec = importlib.util.spec_from_file_location(module_name, candidates[0])
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    except (ImportError, OSError) as error:
        raise RuntimeError(f"Could not load the Model Pack Boolean kernel: {error}") from error
    sys.modules[module_name] = module
    return module


@dataclass
class Mesh:
    name: str
    points: np.ndarray
    faces: list
    triangles: list | None = None


@dataclass
class Result:
    mesh: Mesh
    seam: set
    triangles: int
    volume: float
    boundaries: int
    sources: list


def edges(face):
    return zip(face, face[1:] + face[:1])


def edge_key(a, b):
    return (a, b) if a < b else (b, a)


def incidence(faces):
    result = defaultdict(list)
    for index, face in enumerate(faces):
        if len(face) < 3 or len(set(face)) != len(face):
            raise ValueError("Грань содержит повторяющиеся вершины или меньше трёх углов.")
        for a, b in edges(face):
            result[edge_key(a, b)].append((a, b, index))
    return result


def border(faces):
    boundary = []
    for linked in incidence(faces).values():
        a, b, _ = linked[0]
        if len(linked) == 1:
            boundary.append((a, b))
        elif len(linked) != 2 or linked[1][:2] != (b, a):
            raise ValueError("У сетки есть неманифолдное ребро или несогласованное направление граней.")
    return boundary


def loops(directed):
    following = dict(directed)
    if (len(following) != len(directed)
            or set(following) != set(following.values())):
        raise ValueError("Граница разветвляется или не образует замкнутый контур.")
    result = []
    while following:
        start = next(iter(following))
        loop = [start]
        vertex = following.pop(start)
        while vertex != start:
            loop.append(vertex)
            vertex = following.pop(vertex)
        result.append(tuple(loop))
    return result


def cross3(a, b):
    """np.cross for 3D vectors; np.cross spends most of a small call on axis handling."""
    if a.ndim == b.ndim == 1:
        ax, ay, az = a.tolist()
        bx, by, bz = b.tolist()
        return np.array((ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx))
    ax, ay, az = a[..., 0], a[..., 1], a[..., 2]
    bx, by, bz = b[..., 0], b[..., 1], b[..., 2]
    return np.stack((ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx), axis=-1)


def ring_normal(ring):
    """Area-weighted normal (doubled) of a closed ring of points."""
    return cross3(ring, np.concatenate((ring[1:], ring[:1]))).sum(axis=0)


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def triangulate(points, face):
    if len(face) == 3:
        return [face]
    corners = points[list(face)]
    corners = corners - corners[0]
    normal = ring_normal(corners)
    dropped = int(np.argmax(np.abs(normal)))
    projected = np.delete(corners, dropped, axis=1)
    area = sum(cross2(a, b) for a, b in edges(tuple(projected)))
    eps = float(np.max(np.ptp(projected, axis=0))) ** 2 * 1e-13
    if abs(area) <= eps:
        raise ValueError("Не удалось разбить грань или открытый контур на треугольники.")
    orientation = 1 if area > 0 else -1
    active = list(range(len(face)))
    triangles = []
    while len(active) > 3:
        for i, b in enumerate(active):
            a, c = active[i - 1], active[(i + 1) % len(active)]
            p, q, r = projected[[a, b, c]]
            if orientation * cross2(q - p, r - q) <= eps:
                continue
            if any(
                min(orientation * cross2(q - p, x - p),
                    orientation * cross2(r - q, x - q),
                    orientation * cross2(p - r, x - r)) >= -eps
                for j in active if j not in (a, b, c) for x in (projected[j],)
            ):
                continue
            triangles.append((face[a], face[b], face[c]))
            active.pop(i)
            break
        else:
            raise ValueError("Контур грани пересекает себя в проекции или вырожден.")
    triangles.append(tuple(face[i] for i in active))
    return triangles


def planar(points, face):
    polygon = points[list(face)]
    relative = polygon - polygon[0]
    normal = ring_normal(relative)
    length = np.linalg.norm(normal)
    extent = np.max(np.ptp(polygon, axis=0))
    return bool(length and np.max(np.abs(relative @ (normal / length))) <= extent * 1e-9)


def cap_triangles(points, loop, blocked):
    """Triangulate a spatial boundary with a minimum-area spanning patch."""
    if planar(points, loop):
        return triangulate(points, loop)
    corners = points[list(loop)]
    count = len(loop)
    cost = np.zeros((count, count))
    splits = {}
    for gap in range(2, count):
        for a in range(count - gap):
            b = a + gap
            if edge_key(loop[a], loop[b]) in blocked:
                cost[a, b] = np.inf
                continue
            candidates = np.arange(a + 1, b)
            areas = np.linalg.norm(
                cross3(corners[candidates] - corners[a], corners[b] - corners[a]), axis=1
            )
            totals = cost[a, candidates] + cost[candidates, b] + areas
            totals[areas <= 1e-15] = np.inf
            best = int(np.argmin(totals))
            cost[a, b] = totals[best]
            splits[a, b] = int(candidates[best])
    if not np.isfinite(cost[0, count - 1]):
        raise ValueError("Не удалось замкнуть пространственный контур.")
    pending = [(0, count - 1)]
    triangles = []
    while pending:
        a, b = pending.pop()
        if b - a >= 2:
            c = splits[a, b]
            triangles.append((loop[a], loop[c], loop[b]))
            pending.extend(((a, c), (c, b)))
    return triangles


def triangle_area(points, triangles):
    corners = points[np.asarray(triangles, dtype=int).reshape(-1, 3)]
    return np.linalg.norm(cross3(corners[:, 1] - corners[:, 0],
                                 corners[:, 2] - corners[:, 0]), axis=1)


def crosses_triangle(points, left, right):
    p, q, r = points[list(right)]
    u, v = q - p, r - p
    for a, b in edges(left):
        if a in right and b in right:
            continue
        x, y = points[[a, b]]
        segment = y - x
        normal = cross3(segment, v)
        determinant = u @ normal
        if abs(determinant) <= np.linalg.norm(u) * np.linalg.norm(normal) * 1e-12:
            continue
        offset = x - p
        beta = (offset @ normal) / determinant
        cross2d = cross3(offset, u)
        gamma = (segment @ cross2d) / determinant
        distance = (v @ cross2d) / determinant
        if (1e-9 < distance < 1 - 1e-9 and min(beta, gamma) >= -1e-9
                and beta + gamma <= 1 + 1e-9):
            return True
    return False


def surface_conflict(points, triangles, start):
    coords = points[np.array(triangles)]
    low, high = coords.min(axis=1), coords.max(axis=1)
    for index in range(start, len(triangles)):
        overlaps = np.all((low[:index] <= high[index]) & (high[:index] >= low[index]), axis=1)
        cap = triangles[index]
        for other_index in np.flatnonzero(overlaps):
            other = triangles[other_index]
            if crosses_triangle(points, cap, other) or crosses_triangle(points, other, cap):
                return [cap, other] if other_index >= start else [cap]
    return []


def build_cap(points, contour, surface):
    boundary = {edge_key(a, b) for a, b in edges(contour)}
    attempts = deque([frozenset()])
    seen = set(attempts)
    for _ in range(24):
        if not attempts:
            break
        blocked = attempts.popleft()
        try:
            pieces = cap_triangles(points, contour, blocked)
        except ValueError:
            continue
        collision = surface_conflict(points, surface + pieces, len(surface))
        if not collision:
            return pieces
        if planar(points, contour):
            break
        conflicting_edges = {edge_key(a, b) for piece in collision for a, b in edges(piece)}
        for diagonal in sorted(conflicting_edges - boundary):
            alternative = blocked | {diagonal}
            if alternative not in seen:
                attempts.append(alternative)
                seen.add(alternative)
    raise ValueError("Не удалось построить временную заглушку без пересечений.")


def slab(points, source, boundary, depth):
    """Back copy and rim walls that turn an open sheet into a thin solid behind its normals."""
    count = len(points)
    normals = np.zeros_like(points)
    for face in source:
        relative = points[list(face)] - points[face[0]]
        normal = ring_normal(relative)
        normals[list(face)] += normal
    used = sorted({i for face in source for i in face})
    length = np.linalg.norm(normals[used], axis=1)
    if np.any(length <= 1e-12):
        raise ValueError("Не удалось определить сторону открытого листа.")
    back = points.copy()
    back[used] -= normals[used] / length[:, None] * depth
    triangles = [tuple(i + count for i in piece[::-1])
                 for face in source for piece in triangulate(points, face)]
    walls = [piece for a, b in boundary
             for piece in ((b, a, a + count), (b, a + count, b + count))]
    return np.concatenate((points, back)), triangles, walls


def solid(md, mesh, points, owner, origins, untouched, cap_open, *, cap_builder=None, sheet=0.0):
    source = [tuple(face) for face in mesh.faces]
    if not source or any(i < 0 or i >= len(points) for face in source for i in face):
        raise ValueError("Сетка пуста или содержит недопустимый индекс вершины.")
    boundary = border(source)
    if boundary and not (cap_open or sheet):
        raise ValueError(f"Открытая сетка ({len(boundary)} граничных рёбер).")
    back = walls = []
    if boundary and sheet:
        points, back, walls = slab(points, source, boundary, sheet)
    caps = [] if back else [loop[::-1] for loop in loops(boundary)]
    triangles, labels = [], []
    cap_areas = {}
    for index, face in enumerate(source + caps):
        cap = index >= len(source)
        if cap:
            pieces = (cap_builder or build_cap)(points, face, triangles)
        elif mesh.triangles is not None:
            pieces = mesh.triangles[index]
        else:
            pieces = triangulate(points, face)
        single_plane = planar(points, face)
        first_label = label = len(origins)
        for piece in pieces:
            if not single_plane:
                label = len(origins)
                origins.append((owner, cap, index))
            triangles.append(piece)
            labels.append(label)
        if single_plane:
            origins.append((owner, cap, index))
        if cap:
            for tag, area in zip(labels[-len(pieces):], triangle_area(points, pieces)):
                cap_areas[tag] = cap_areas.get(tag, 0) + area
        elif not single_plane:
            untouched.append((tuple(range(first_label, len(origins))), points[list(face)]))
    # Index -1 marks the slab back, -2 its rim walls: a wall may trim the other sheet, the back may not.
    for index, pieces in ((-1, back), (-2, walls)):
        if pieces:
            origins.append((owner, True, index))
            triangles += pieces
            labels += [len(origins) - 1] * len(pieces)
    coords = points[np.array(triangles)]
    normal = cross3(coords[:, 1] - coords[:, 0], coords[:, 2] - coords[:, 0])
    if np.any(np.linalg.norm(normal, axis=1) == 0):
        raise ValueError("В сетке есть треугольник нулевой площади.")
    signed = float(np.einsum("ij,ij->", coords[:, 0], normal) / 6)
    if signed < 0 and not back:
        triangles = [face[::-1] for face in triangles]
        boundary = [(b, a) for a, b in boundary]
    surface = md.Mesh64(
        np.ascontiguousarray(points, dtype=np.float64),
        np.ascontiguousarray(triangles, dtype=np.uint64),
        face_id=np.array(labels, dtype=np.uint64),
    )
    output = md.Manifold(surface)
    if output.status() != md.Error.NoError or output.is_empty() or output.volume() <= 0:
        raise ValueError(f"Входная сетка не образует тело ({output.status().name}).")
    return output, boundary, cap_areas


def edge_positions(points, boundary):
    return [(points[a], points[b]) for a, b in boundary]


def check_boundary(expected, actual, points):
    remaining = edge_positions(points, actual)
    if len(expected) != len(remaining):
        raise ValueError("Операция затронула открытый край; границу детали сохранить не удалось.")
    for a, b in expected:
        for i, (c, d) in enumerate(remaining):
            if max(np.linalg.norm(a - c), np.linalg.norm(b - d)) <= 1e-10:
                remaining.pop(i)
                break
        else:
            raise ValueError("Операция затронула открытый край; границу детали сохранить не удалось.")


def quads(points, faces):
    neighbors = incidence(faces)
    candidates = []
    for linked in neighbors.values():
        if len(linked) != 2:
            continue
        i, j = (item[2] for item in linked)
        merged = loops(border([faces[i], faces[j]]))[0]
        corners = points[list(merged)]
        sides = np.roll(corners, -1, axis=0) - corners
        turns = cross3(sides, np.roll(sides, -1, axis=0))
        length = np.linalg.norm(sides, axis=1)
        if np.min(length) == 0 or np.any(turns @ turns.sum(axis=0) <= 0):
            continue
        sine = np.linalg.norm(turns, axis=1) / (length * np.roll(length, -1))
        candidates.append((float(min(sine) * min(length) / max(length)), i, j, merged))
    used, polygons = set(), []
    for _, i, j, merged in sorted(candidates, reverse=True):
        if i not in used and j not in used:
            used.update((i, j))
            polygons.append(merged)
    return polygons + [face for i, face in enumerate(faces) if i not in used]


def ring_strip(outer, inner):
    """Tile the band between two nested contours with the shortest spokes, preferring quads.

    Both contours are 2D and counterclockwise. Returns index steps (i, j, next i, next j) or None."""
    n, m = len(outer), len(inner)
    if n * m > 40000:
        return None
    spokes = np.linalg.norm(outer[:, None] - inner[None], axis=2)
    i0, j0 = (int(k) for k in np.unravel_index(np.argmin(spokes), spokes.shape))
    a = [tuple(outer[(i0 + i) % n].tolist()) for i in range(n + 1)]
    b = [tuple(inner[(j0 + j) % m].tolist()) for j in range(m + 1)]
    spokes = np.roll(spokes, (-i0, -j0), axis=(0, 1)).tolist()
    eps = float(np.max(np.ptp(outer, axis=0))) ** 2 * 1e-12

    def convex(*corners):
        return all((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]) > eps
                   for p, q, r in zip(corners, corners[1:] + corners[:1], corners[2:] + corners[:2]))

    best = {(0, 0): (0.0, None)}
    for i in range(n + 1):
        for j in range(m + 1):
            if (i, j) not in best:
                continue
            cost = best[i, j][0]
            steps = []
            if i < n and j < m and convex(a[i], a[i + 1], b[j + 1], b[j]):
                steps.append((i + 1, j + 1))
            if i < n and convex(a[i], a[i + 1], b[j]):
                steps.append((i + 1, j))
            if j < m and convex(a[i], b[j + 1], b[j]):
                steps.append((i, j + 1))
            for step in steps:
                total = cost + spokes[step[0] % n][step[1] % m]
                if step not in best or total < best[step][0]:
                    best[step] = total, (i, j)
    if (n, m) not in best:
        return None
    strip, state = [], (n, m)
    while state != (0, 0):
        previous = best[state][1]
        strip.append(tuple((i0 + k) % n if axis % 2 == 0 else (j0 + k) % m
                           for axis, k in enumerate(previous + state)))
        state = previous
    return strip


def bridge_rings(points, faces, labels):
    """Retile every flat source face with one hole; only its inner edges change."""
    by_source = defaultdict(list)
    for index, label in enumerate(labels):
        by_source[label].append(index)
    output, output_labels = [], []
    for label, group in by_source.items():
        for shell in shells([faces[i] for i in group]) if len(group) > 1 else [[0]]:
            pieces = [faces[group[i]] for i in shell]
            tiles = None
            try:
                contours = loops(border(pieces)) if len(pieces) > 1 else []
            except ValueError:
                contours = []
            if len(contours) == 2 and {i for face in pieces for i in face} == {i for c in contours for i in c}:
                outer, inner = sorted(contours, key=lambda c: -np.linalg.norm(polygon_normal(points, c)))
                normal = polygon_normal(points, outer)
                dropped = int(np.argmax(np.abs(normal)))
                if planar(points, outer) and planar(points, inner + outer[:1]):
                    inner = inner[::-1]
                    flat = np.delete(points, dropped, axis=1)
                    # Keep the projection counterclockwise.
                    if normal[dropped] * (-1 if dropped == 1 else 1) < 0:
                        flat = flat * (1, -1)
                    strip = ring_strip(flat[list(outer)], flat[list(inner)])
                    if strip is not None:
                        tiles = [(outer[i],) + ((outer[k],) if k != i else ())
                                 + ((inner[l],) if l != j else ()) + (inner[j],) for i, j, k, l in strip]
            tiles = tiles or pieces
            output.extend(tiles)
            output_labels.extend([label] * len(tiles))
    return output, output_labels


def recover_untouched(points, by_source, untouched):
    # Warped polygons only come back when every original triangle is intact.
    # A clipped warped polygon keeps its triangle planes to preserve its shape.
    polygons, owners, protected = [], [], set()
    for labels, corners in untouched:
        found = [by_source.get(label, []) for label in labels]
        if not all(len(group) == 1 for group in found):
            continue
        pieces_out = [group[0] for group in found]
        contour = loops(border(pieces_out))[0]
        if len(contour) != len(corners):
            continue
        relative = points[list(contour)]
        matching_start = np.flatnonzero(np.linalg.norm(relative - corners[0], axis=1) <= 1e-12)
        if not len(matching_start):
            continue
        offset = int(matching_start[0])
        aligned = np.roll(relative, -offset, axis=0)
        reversed_corners = np.concatenate((corners[:1], corners[:0:-1]))
        if not any(np.max(np.linalg.norm(aligned - expected, axis=1)) <= 1e-12
                   for expected in (corners, reversed_corners)):
            continue
        polygons.append(contour[offset:] + contour[:offset])
        owners.append(labels[0])
        protected.add(len(polygons) - 1)
        for label in labels:
            del by_source[label]
    return polygons, owners, protected


def reconstruct(points, triangles, labels, untouched):
    by_source = defaultdict(list)
    for triangle, label in zip(triangles, labels):
        by_source[label].append(triangle)
    output, owners, protected = recover_untouched(points, by_source, untouched)
    for label, group in by_source.items():
        adjacent = defaultdict(list)
        for linked in incidence(group).values():
            if len(linked) == 2:
                i, j = (item[2] for item in linked)
                adjacent[i].append(j)
                adjacent[j].append(i)
        visited = set()
        for root in range(len(group)):
            if root in visited:
                continue
            pending = deque([root])
            visited.add(root)
            component = []
            while pending:
                face = pending.popleft()
                component.append(group[face])
                for neighbor in adjacent[face]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        pending.append(neighbor)
            try:
                contours = loops(border(component))
            except ValueError:
                contours = []
            if len(contours) == 1 and planar(points, contours[0]):
                polygons = contours
            else:
                polygons = quads(points, component) if contours else component
            output.extend(polygons)
            owners.extend([label] * len(polygons))
    return output, owners, protected


def dissolve_straight(points, faces, protected):
    """Remove degree-two split points only where both incident polygons agree."""
    linked_faces = defaultdict(set)
    neighbors = defaultdict(set)
    mutable = [list(face) for face in faces]
    for index, face in enumerate(faces):
        for a, b in edges(face):
            neighbors[a].add(b)
            neighbors[b].add(a)
            linked_faces[a].add(index)

    for vertex, around in neighbors.items():
        if len(around) != 2 or len(linked_faces[vertex]) != 2:
            continue
        i, j = linked_faces[vertex]
        if i in protected or j in protected or min(len(mutable[i]), len(mutable[j])) <= 3:
            continue
        face = mutable[i]
        k = face.index(vertex)
        before, after = face[k - 1], face[(k + 1) % len(face)]
        second = mutable[j]
        m = second.index(vertex)
        if (second[m - 1], second[(m + 1) % len(second)]) != (after, before):
            continue
        first_vector = points[vertex] - points[before]
        second_vector = points[after] - points[vertex]
        product = np.linalg.norm(first_vector) * np.linalg.norm(second_vector)
        if (first_vector @ second_vector > 0
                and np.linalg.norm(cross3(first_vector, second_vector)) <= product * 1e-9):
            face.pop(k)
            second.pop(m)
    return [tuple(face) for face in mutable]


def seam_arcs(points, faces, labels, origins):
    """Find nearly straight runs between the original tool-wall corners."""
    walls = defaultdict(dict)
    base_sides = {}
    cutter_neighbors = defaultdict(set)
    for key, linked in incidence(faces).items():
        if len(linked) != 2:
            continue
        first, second = (origins[labels[item[2]]] for item in linked)
        if first[0] == second[0]:
            continue
        for vert in key:
            cutter_neighbors[vert].update((first[0], second[0]))
        if second[0] == 0:
            first, second = second, first
            linked = linked[::-1]
        if first[0] == 0:
            walls[second[0]][linked[0][:2]] = second[2]
            base_sides[linked[0][:2]] = first[2]

    for owner, directed in walls.items():
        chains = seam_chains(directed)
        if chains is None:
            continue
        for ring, closed in chains:
            if any(cutter_neighbors[vert] != {0, owner} for vert in ring):
                continue
            if closed:
                sides = [directed[edge] for edge in edges(ring)]
                if len(set(sides)) == 1:
                    # One flat cutter face crosses the whole base: the corners belong to the base.
                    sides = [base_sides[edge] for edge in edges(ring)]
                corners = [i for i, side in enumerate(sides) if side != sides[i - 1]]
                if len(corners) < 3:
                    continue
                spans = zip(corners, corners[1:] + [corners[0] + len(ring)])
            else:
                # Seam between open sheets: its ends are corners too.
                sides = [directed[edge] for edge in zip(ring, ring[1:])]
                corners = [0] + [i for i in range(1, len(sides)) if sides[i] != sides[i - 1]] + [len(ring) - 1]
                spans = zip(corners, corners[1:])
            for start, end in spans:
                if end - start < 2:
                    continue
                arc = (ring + ring)[start:end + 1]
                xyz = points[list(arc)]
                chord = xyz[-1] - xyz[0]
                length_squared = chord @ chord
                if length_squared == 0:
                    continue
                relative = xyz - xyz[0]
                along = relative @ chord / length_squared
                bow = np.linalg.norm(relative - along[:, None] * chord, axis=1).max()
                if bow <= 0.09 * np.sqrt(length_squared) and min(np.diff(along)) > -1e-8:
                    yield arc, int(np.count_nonzero(along[1:-1] < 0.5))


def seam_chains(directed):
    """Split directed seam edges into closed rings and open chains; None if the seam branches."""
    following = dict(list(directed))
    if len(following) != len(directed) or len(set(following.values())) != len(following):
        return None
    chains = []
    for start in set(following) - set(following.values()):
        chain = [start]
        while chain[-1] in following:
            chain.append(following.pop(chain[-1]))
        chains.append((tuple(chain), False))
    try:
        chains.extend((ring, True) for ring in loops(list(following.items())))
    except ValueError:
        return None
    return chains


def polygon_normal(points, face):
    local = points[list(face)] - points[face[0]]
    return ring_normal(local)


def vertex_fans_connected(affected, edge_links):
    fans = defaultdict(lambda: defaultdict(set))
    for (a, b), linked in edge_links.items():
        first = linked[0][2]
        second = linked[-1][2]
        for vert in (a, b):
            if vert in affected:
                fans[vert][first].add(second)
                fans[vert][second].add(first)
    for fan in fans.values():
        pending = [next(iter(fan))]
        visited = set(pending)
        while pending:
            neighbors = fan[pending.pop()] - visited
            pending.extend(neighbors)
            visited.update(neighbors)
        if len(visited) != len(fan):
            return False
    return True


class Surface:
    """One face list and its points, shared by every contraction tried on it."""

    def __init__(self, faces):
        self.fits = {}
        self.links = incidence(faces)
        self.border, self.broken = set(), set()
        for key, linked in self.links.items():
            a, b, _ = linked[0]
            if len(linked) == 1:
                self.border.add((a, b))
            elif len(linked) != 2 or linked[1][:2] != (b, a):
                self.broken.add(key)
        self.at_vertex = defaultdict(set)
        for index, face in enumerate(faces):
            for vertex in face:
                self.at_vertex[vertex].add(index)

    def around(self, vertices):
        return set().union(*(self.at_vertex.get(vertex, ()) for vertex in vertices))


def keeps_shape(points, face, redirected):
    old = polygon_normal(points, face)
    new = polygon_normal(points, redirected)
    product = np.linalg.norm(old) * np.linalg.norm(new)
    if not product or old @ new < 0.9 * product:
        return False
    try:
        triangles = triangulate(points, redirected)
    except ValueError:
        return False
    return not np.any(triangle_area(points, triangles) == 0)


def contract_arcs(points, faces, labels, redirects, original_boundary, surface=None):
    """Move vertices onto others; None if that folds a face or breaks the surface.

    Only the faces around the moved vertices are checked: the rest keep their edges.
    """
    try:
        surface = surface or Surface(faces)
    except ValueError:
        return None
    replaced = {}
    for index in sorted(surface.around(redirects)):
        face = faces[index]
        redirected = tuple(redirects.get(i, i) for i in face)
        redirected = tuple(i for j, i in enumerate(redirected) if i != redirected[j - 1])
        if len(redirected) < 3:
            replaced[index] = None
            continue
        if len(set(redirected)) != len(redirected):
            return None
        if (index, redirected) not in surface.fits:
            surface.fits[index, redirected] = keeps_shape(points, face, redirected)
        if not surface.fits[index, redirected]:
            return None
        replaced[index] = redirected

    pieces = [face for face in replaced.values() if face is not None]
    added = incidence(pieces)
    changed = {edge_key(a, b) for index in replaced for a, b in edges(faces[index])} | added.keys()
    if surface.broken - changed:
        return None
    boundary = {(a, b) for a, b in surface.border if edge_key(a, b) not in changed}
    for key in changed:
        linked = [item[:2] for item in surface.links.get(key, ()) if item[2] not in replaced]
        linked += [item[:2] for item in added.get(key, ())]
        if len(linked) == 1:
            boundary.add(linked[0])
        elif linked and (len(linked) != 2 or linked[1] != linked[0][::-1]):
            return None
    if boundary != original_boundary:
        return None
    corners = set(redirects.values())
    nearby = [faces[index] for index in surface.around(corners) - replaced.keys()] + pieces
    if not vertex_fans_connected(corners, incidence(nearby)):
        return None
    kept = [(replaced.get(i, face), label) for i, (face, label) in enumerate(zip(faces, labels))]
    return ([face for face, _ in kept if face is not None],
            [label for face, label in kept if face is not None])


def recover_stitched_faces(points, faces, labels, origins, corners):
    """Rejoin pieces of the same original face around accepted stitches."""
    neighbors = defaultdict(list)
    for linked in incidence(faces).values():
        if len(linked) != 2:
            continue
        a, b = (item[2] for item in linked)
        if origins[labels[a]] == origins[labels[b]]:
            neighbors[a].append(b)
            neighbors[b].append(a)
    output, output_labels, visited = [], [], set()
    for root, label in enumerate(labels):
        if root in visited:
            continue
        group = [root]
        visited.add(root)
        for member in group:
            pending = [i for i in neighbors[member] if i not in visited]
            visited.update(pending)
            group.extend(pending)
        patch = [faces[i] for i in group]
        merged = None
        if len(patch) > 1 and any(corners.intersection(polygon) for polygon in patch):
            try:
                outlines = loops(border(patch))
                if len(outlines) == 1:
                    contour = outlines[0]
                    normal = polygon_normal(points, contour)
                    length = np.linalg.norm(normal)
                    if length:
                        normal /= length
                        xyz = points[list(contour)]
                        tolerance = np.max(np.ptp(xyz, axis=0)) * 0.012
                        normals = [polygon_normal(points, face) for face in patch]
                        if (max(abs((xyz - xyz.mean(axis=0)) @ normal)) <= tolerance
                                and all(n @ normal >= 0.98 * np.linalg.norm(n) for n in normals)
                                and np.all(triangle_area(points, triangulate(points, contour)) > 0)):
                            merged = contour
            except ValueError:
                pass
        if merged is not None:
            output.append(merged)
            output_labels.append(label)
        else:
            output.extend(patch)
            output_labels.extend(labels[i] for i in group)
    return output, output_labels


def stitch_short_spokes(points, faces, labels, origins, corners, open_edges):
    """Weld slivers next to the opening without moving the corner or the open edge."""
    lengths = defaultdict(list)
    owners = defaultdict(set)
    links = incidence(faces)
    for (a, b), linked in links.items():
        related = {origins[labels[item[2]]][0] for item in linked}
        owners[a].update(related)
        owners[b].update(related)
        if 0 in related and len(related) == 2:
            length = np.linalg.norm(points[a] - points[b])
            lengths[a].append(length)
            lengths[b].append(length)

    boundary = {vertex for pair in open_edges for vertex in pair}
    candidates = []
    for edge in links:
        for corner, spoke in (edge, edge[::-1]):
            if corner not in corners or len(lengths[corner]) != 2:
                continue
            if owners[spoke] == {0} and spoke not in boundary:
                length = np.linalg.norm(points[corner] - points[spoke])
                if length <= 0.04 * min(lengths[corner]):
                    candidates.append((length, spoke, corner))
    plan = {}
    for _, spoke, corner in sorted(candidates):
        plan.setdefault(spoke, corner)
    if plan:
        candidate = contract_arcs(points, faces, labels, plan, open_edges)
        if candidate is not None:
            return candidate
    return faces, labels


def stitch_conflict(points, faces, corners):
    """Vertices of triangles that cross after stitching; [] when the surface is clear."""
    nearby, unchanged = [], []
    for face in faces:
        (nearby if corners.intersection(face) else unchanged).append(face)
    if not nearby:
        return []
    local = points[list({i for face in nearby for i in face})]
    low, high = local.min(axis=0), local.max(axis=0)
    surface = []
    try:
        for face in unchanged:
            xyz = points[list(face)]
            if np.all(xyz.min(axis=0) <= high) and np.all(xyz.max(axis=0) >= low):
                surface.extend(triangulate(points, face))
        start = len(surface)
        for face in nearby:
            surface.extend(triangulate(points, face))
    except ValueError:
        return list(corners)
    return [i for triangle in surface_conflict(points, surface, start) for i in triangle]


def stitch_is_clear(points, faces, corners):
    return not stitch_conflict(points, faces, corners)


def stitch_seams(points, faces, labels, origins):
    surface = Surface(faces)
    open_edges = set(border(faces))
    boundary_vertices = {vertex for pair in open_edges for vertex in pair}
    arcs = [(arc, split) for arc, split in seam_arcs(points, faces, labels, origins)
            if not boundary_vertices.intersection(arc[1:-1])]
    pieces = [{i: arc[0] if j < split else arc[-1] for j, i in enumerate(arc[1:-1])}
              for arc, split in arcs]
    if not pieces:
        return faces, labels
    if contract_arcs(points, faces, labels, merged(pieces), open_edges, surface) is None:
        pieces, redirects = [], {}
        for arc, split in arcs:
            # Keep every split monotonic around the ring. Prefer the nearest corner.
            for cut in sorted(range(len(arc) - 1), key=lambda i: abs(i - split)):
                piece = {i: arc[0] if j < cut else arc[-1] for j, i in enumerate(arc[1:-1])}
                if contract_arcs(points, faces, labels, redirects | piece, open_edges, surface) is not None:
                    pieces.append(piece)
                    redirects |= piece
                    break
    # One bad arc (e.g. a notch at an open sheet end) must not cancel the rest: drop the arcs it touches.
    while pieces:
        redirects = merged(pieces)
        candidate = contract_arcs(points, faces, labels, redirects, open_edges, surface)
        if candidate is None:
            return faces, labels
        corners = set(redirects.values())
        stitched = stitch_short_spokes(points, *candidate, origins, corners, open_edges)
        recovered = recover_stitched_faces(points, *stitched, origins, corners)
        if stitch_is_clear(points, recovered[0], corners):
            return recovered
        touched = set(stitch_conflict(points, candidate[0], corners))
        if not touched:
            return candidate
        culprits = [piece for piece in pieces if touched.intersection(piece) or touched.intersection(piece.values())]
        if not culprits:
            return faces, labels
        for culprit in culprits:
            rest = [piece for piece in pieces if piece is not culprit]
            checked = contract_arcs(points, faces, labels, merged(rest), open_edges, surface) if rest else None
            if checked is not None and stitch_is_clear(points, checked[0], set(merged(rest).values())):
                pieces = rest
                break
        else:
            pieces = [piece for piece in pieces if piece not in culprits]
    return faces, labels


def merged(pieces):
    return {key: value for piece in pieces for key, value in piece.items()}


def seam_edges(links, labels, origins):
    return {key for key, linked in links.items() if len(linked) == 2
            and origins[labels[linked[0][2]]][0] != origins[labels[linked[1][2]]][0]}


def weld_hole_specks(points, faces, labels, rim):
    """Collapse the specks a cutter rim leaves on the hole outline where it grazes the base."""
    boundary = set(border(faces))
    hole = boundary - rim
    if not hole:
        return faces, labels
    fixed = {vertex for pair in rim for vertex in pair}
    limit = 0.005 * np.max(np.ptp(points[list({i for edge in hole for i in edge})], axis=0))
    rejected = set()
    while True:
        short = sorted((np.linalg.norm(points[a] - points[b]), a, b) for a, b in hole - rejected)
        if not short or short[0][0] > limit:
            return faces, labels
        _, a, b = short[0]
        for gone, kept in ((a, b), (b, a)):
            if gone in fixed:
                continue
            redirected = {(kept if x == gone else x, kept if y == gone else y) for x, y in boundary - {(a, b)}}
            welded = contract_arcs(points, faces, labels, {gone: kept}, redirected)
            if welded is not None and stitch_is_clear(points, welded[0], {kept}):
                faces, labels = welded
                boundary, hole = redirected, redirected - rim
                break
        else:
            rejected.add((a, b))


def support_candidates(points, faces, links, seam, allowed, connected):
    rim_lengths = defaultdict(list)
    rim_faces = defaultdict(set)
    for a, b in seam:
        length = np.linalg.norm(points[a] - points[b])
        for vertex in (a, b):
            rim_lengths[vertex].append(length)
        for _, _, face in links[a, b]:
            rim_faces[face].update((a, b))
    for face, corners in rim_faces.items():
        for a, b in edges(faces[face]):
            key = edge_key(a, b)
            if key not in allowed:
                continue
            span = points[b] - points[a]
            length_sq = span @ span
            if not length_sq:
                continue
            for corner in corners - connected - set(key):
                if len(rim_lengths[corner]) != 2:
                    continue
                fraction = (points[corner] - points[a]) @ span / length_sq
                if not 0.12 < fraction < 0.88:
                    continue
                foot = points[a] + fraction * span
                width = np.linalg.norm(points[corner] - foot)
                rim_length = min(rim_lengths[corner])
                if width <= rim_length * 0.24:
                    yield width / rim_length, corner, key, face, foot, rim_length


def insert_on_edge(face, edge, vertex):
    for i, (a, b) in enumerate(edges(face)):
        if edge_key(a, b) == edge:
            return face[:i + 1] + (vertex,) + face[i + 1:]
    raise ValueError("Support edge is missing from its adjacent face.")


def support_patch(faces, labels, links, corner, edge, face, support):
    outline = insert_on_edge(faces[face], edge, support)
    start = outline.index(corner)
    outline = outline[start:] + outline[:start]
    end = outline.index(support)
    first = outline[:end + 1]
    second = (corner,) + outline[end:]
    neighbor = next(i for _, _, i in links[edge] if i != face)
    adjacent = insert_on_edge(faces[neighbor], edge, support)
    output = list(faces)
    output[face] = first
    output[neighbor] = adjacent
    output.append(second)
    return output, labels + [labels[face]], neighbor


def split_support(points, faces, labels, links, corner, edge, face, foot):
    support = len(points)
    expanded = np.vstack((points, foot))
    output, output_labels, neighbor = support_patch(faces, labels, links, corner, edge, face, support)
    host_normal = polygon_normal(points, faces[face])
    for piece in (output[face], output[-1]):
        normal = polygon_normal(expanded, piece)
        product = np.linalg.norm(normal) * np.linalg.norm(host_normal)
        if not product or normal @ host_normal < 0.96 * product:
            return None
    for piece in (output[face], output[-1], output[neighbor]):
        try:
            if not np.all(triangle_area(expanded, triangulate(expanded, piece)) > 0):
                return None
        except ValueError:
            return None
    if not stitch_is_clear(expanded, output, {corner, support}):
        return None
    return expanded, output, output_labels


def weld_support(points, faces, labels, links, corner, edge, face, foot, rim_length, protected, boundary):
    # Prefer the existing end of the strip when it already has a spoke to the corner.
    for vertex in sorted(edge, key=lambda i: np.linalg.norm(points[i] - foot)):
        if (vertex not in protected and edge_key(vertex, corner) in links
                and np.linalg.norm(points[vertex] - points[corner]) <= rim_length * 0.45):
            redirects = {vertex: corner}
            welded = contract_arcs(points, faces, labels, redirects, boundary)
            if welded is not None and stitch_is_clear(points, welded[0], {corner}):
                return welded, redirects
    support = len(points)
    patch, patch_labels, _ = support_patch(faces, labels, links, corner, edge, face, support)
    expanded = np.vstack((points, foot))
    welded = contract_arcs(expanded, patch, patch_labels, {support: corner}, boundary)
    if welded is not None and stitch_is_clear(points, welded[0], {corner}):
        return welded, {}
    return None


def support_narrow_strips(points, faces, labels, origins):
    links = incidence(faces)
    seam = seam_edges(links, labels, origins)
    if not seam:
        return points, faces, labels
    allowed = {key for key, linked in links.items() if len(linked) == 2
               and all(origins[labels[i]][0] == 0 for _, _, i in linked)}
    boundary = set(border(faces))
    rim = {i for edge in seam for i in edge}
    protected = rim | {vertex for pair in boundary for vertex in pair}
    connected = set()
    for _ in range(len(rim)):
        candidates = support_candidates(points, faces, links, seam, allowed, connected)
        for ratio, corner, edge, face, foot, rim_length in sorted(candidates, key=lambda item: item[:4]):
            if ratio <= 0.12:
                welded = weld_support(points, faces, labels, links, corner, edge, face, foot,
                                      rim_length, protected, boundary)
                if welded is None:
                    continue
                (faces, labels), redirects = welded
                if redirects:
                    allowed = {edge_key(redirects.get(a, a), redirects.get(b, b)) for a, b in allowed}
                else:
                    allowed.remove(edge)
                    allowed.update(edge_key(i, corner) for i in edge)
            else:
                support = len(points)
                result = split_support(points, faces, labels, links, corner, edge, face, foot)
                if result is None:
                    continue
                points, faces, labels = result
                allowed.remove(edge)
                allowed.update(edge_key(i, support) for i in edge)
            connected.add(corner)
            links = incidence(faces)
            allowed.intersection_update(key for key, linked in links.items() if len(linked) == 2
                                        and all(origins[labels[i]][0] == 0 for _, _, i in linked))
            break
        else:
            break
    return points, faces, labels


def check_trimmed_boundary(expected, actual, points, walls):
    """A sheet border edge must lie on an original rim or where another sheet's rim wall trimmed it."""
    for a, b in actual:
        x, y = points[a], points[b]
        if edge_key(a, b) not in walls and not any(edge_on_segment(x, y, c, d) for c, d in expected):
            raise ValueError("Открытые листы не удалось сшить: заглушка задела поверхность.")


def edge_on_segment(x, y, c, d):
    direction = d - c
    length = float(direction @ direction)
    if length == 0:
        return False
    tolerance = 1e-9 * max(1.0, np.sqrt(length))
    for point in (x, y):
        t = float((point - c) @ direction) / length
        if t < -1e-9 or t > 1 + 1e-9 or np.linalg.norm(c + t * direction - point) > tolerance:
            return False
    return True


def shells(faces):
    """Face indices of every connected shell."""
    neighbors = defaultdict(set)
    for linked in incidence(faces).values():
        group = {index for _, _, index in linked}
        for index in group:
            neighbors[index] |= group
    result, pending = [], set(range(len(faces)))
    while pending:
        shell, stack = [], [pending.pop()]
        while stack:
            index = stack.pop()
            shell.append(index)
            found = neighbors[index] & pending
            pending -= found
            stack.extend(found)
        result.append(sorted(shell))
    return result


class CutterError(ValueError):
    """The cutter itself is unusable, whatever the slab depth of the base."""


def nearest_surface(points, triangles, position):
    """Signed distance and normal of the surface triangle closest to the position."""
    a, b, c = (points[np.asarray(triangles)[:, i]] for i in range(3))
    normals = cross3(b - a, c - a)
    length = np.linalg.norm(normals, axis=1)
    a, b, c, normals = (item[length > 0] for item in (a, b, c, normals))
    normals /= length[length > 0][:, None]
    height = np.einsum("ij,ij->i", position - a, normals)
    inside = np.ones(len(a), dtype=bool)
    distance = np.full(len(a), np.inf)
    for start, end in ((a, b), (b, c), (c, a)):
        side, offset = end - start, position - start
        inside &= np.einsum("ij,ij->i", cross3(side, offset), normals) >= 0
        t = np.clip(np.einsum("ij,ij->i", offset, side) / np.einsum("ij,ij->i", side, side), 0, 1)
        distance = np.minimum(distance, np.linalg.norm(offset - t[:, None] * side, axis=1))
    distance[inside] = np.abs(height[inside])
    best = int(np.argmin(distance))
    return np.copysign(distance[best], height[best]), normals[best]


def extend_rims(points, faces, surface, depth):
    """Extrude the rims resting on the base behind it; a cap over a bent rim would cross the base there.

    Every skirt face is returned with the cutter face it continues: the seam stitching keeps one side for both."""
    skirt, parents = [], []
    links = incidence(faces)
    for loop in loops(border(faces)):
        rim = points[list(loop)]
        distances, normals = zip(*(nearest_surface(*surface, position) for position in rim))
        if np.mean(distances) > 0.02 * np.max(np.ptp(rim, axis=0)):
            continue
        direction = polygon_normal(points, loop)
        length = np.linalg.norm(direction)
        if not length:
            continue
        direction = direction / length * (-1 if direction @ np.sum(normals, axis=0) > 0 else 1)
        # shortcut: base parts hidden behind the rim within this length are cut too, limit the slab if that ever matters.
        height = rim @ direction
        start = len(points)
        points = np.vstack((points, rim + (height.max() + depth - height)[:, None] * direction))
        far = dict(zip(loop, range(start, len(points))))
        skirt.extend((b, a, far[a], far[b]) for a, b in edges(loop))
        parents.extend(links[edge_key(a, b)][0][2] for a, b in edges(loop))
    return points, skirt, parents


def cutter_solids(md, mesh, points, owner, origins, untouched, surface, depth):
    """Cap an open cutter shell by shell: its shells may interpenetrate, the subtraction unites them."""
    solids, contours, open_labels = [], [], set()
    for shell in shells(mesh.faces):
        part = Mesh(mesh.name, mesh.points, [tuple(mesh.faces[i]) for i in shell],
                    None if mesh.triangles is None else [mesh.triangles[i] for i in shell])
        corners, skirt, parents = (extend_rims(points, part.faces, surface, depth) if surface
                                   else (points, [], []))
        indices = shell + [shell[i] for i in parents]
        part.faces += skirt
        if part.triangles is not None:
            part.triangles += [triangulate(corners, face) for face in skirt]
        start = len(origins)
        body, boundary, _ = solid(md, part, corners, owner, origins, untouched, True)
        origins[start:] = [(owner, cap, index if cap else indices[index])
                           for _, cap, index in origins[start:]]
        solids.append(body)
        contours.extend(edge_positions(corners, boundary))
        if boundary:
            open_labels.update(range(start, len(origins)))
    return solids, contours, open_labels


# Open sheets: each sheet becomes a temporary slab behind its normals; try thin to thick.
SHEET_DEPTHS = (0.01, 0.03, 0.08)
# Cavity walls cut short by the slab back are refused, so deep cutters need a thicker slab.
DIFFERENCE_DEPTHS = SHEET_DEPTHS + (0.2, 0.5)


def boolean(operation, meshes, *, cap_open_base=False):
    """Evaluate A union B ... or A minus the union of B ... in scene coordinates."""
    if operation not in ("union", "difference") or len(meshes) < 2:
        raise ValueError("Выберите Union или Difference и минимум два объекта.")
    open_cutters = cap_open_base and any(border(mesh.faces) for mesh in meshes[1:])
    if not cap_open_base:
        return evaluate(operation, meshes, cap_open_base, 0.0)
    if not open_cutters:
        try:
            return evaluate(operation, meshes, True, 0.0)
        except ValueError as error:
            if not border(meshes[0].faces):
                raise
            failure = error
    else:
        failure = None
    for depth in SHEET_DEPTHS if operation == "union" else DIFFERENCE_DEPTHS:
        try:
            return evaluate(operation, meshes, False, depth)
        except CutterError:
            raise
        except ValueError as error:
            failure = failure or error
    raise failure


def evaluate(operation, meshes, cap_open_base, sheet):
    md = load_kernel()
    positions = [np.asarray(mesh.points, dtype=np.float64) for mesh in meshes]
    if any(p.ndim != 2 or p.shape[1] != 3 or not len(p) or not np.isfinite(p).all()
           for p in positions):
        raise ValueError("Сетка содержит пустые или некорректные координаты.")
    bounds = np.concatenate(positions)
    origin = bounds.min(axis=0)
    scale = float(np.max(bounds.max(axis=0) - origin))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("У операции нет корректного пространственного масштаба.")

    origins, solids, original_boundary, untouched = [], [], [], []
    expected_caps = {}
    flange = set()
    surface = None
    if sheet and operation == "difference" and border(meshes[0].faces):
        base = (positions[0] - origin) / scale
        surface = base, [piece for face in meshes[0].faces for piece in triangulate(base, tuple(face))]
    for owner, (mesh, coords) in enumerate(zip(meshes, positions)):
        points = (coords - origin) / scale
        if sheet and owner and operation == "difference":
            try:
                bodies, contours, open_labels = cutter_solids(
                    md, mesh, points, owner, origins, untouched, surface, sheet)
            except ValueError as error:
                raise CutterError(f"{mesh.name} — {error}") from error
            solids.extend(bodies)
            original_boundary.extend(contours)
            if surface:
                flange |= open_labels
            continue
        try:
            body, boundary, cap_areas = solid(md, mesh, points, owner, origins, untouched,
                                              cap_open_base and owner == 0, sheet=sheet)
        except ValueError as error:
            raise ValueError(f"{mesh.name} — {error}") from error
        solids.append(body)
        expected_caps.update(cap_areas)
        original_boundary.extend(edge_positions(points, boundary))
    op = md.OpType.Add if operation == "union" else md.OpType.Subtract
    result = md.Manifold.batch_boolean(solids, op)
    if result.status() != md.Error.NoError:
        raise ValueError(f"Булев расчёт завершился с ошибкой ({result.status().name}).")
    data = result.to_mesh64()
    points = np.asarray(data.vert_properties)[:, :3]
    triangles, labels = [], []
    retained_caps = defaultdict(list)
    for triangle, label in zip(data.tri_verts.tolist(), data.face_id):
        if origins[label][1]:
            retained_caps[label].append(triangle)
        else:
            triangles.append(tuple(triangle))
            labels.append(label)
    for label, area in expected_caps.items():
        if not np.isclose(triangle_area(points, retained_caps[label]).sum(), area,
                          rtol=1e-8, atol=1e-14):
            raise ValueError("Резак пересекает временную заглушку открытой детали.")
    if sheet:
        walls = {edge_key(a, b) for label, group in retained_caps.items() if origins[label][2] == -2
                 for piece in group for a, b in edges(tuple(piece))}
        # Open cutter walls are dropped below, so it does not matter where the slab cuts them.
        walls |= {edge_key(a, b) for piece, label in zip(triangles, labels) if label in flange
                  for a, b in edges(piece)}
        check_trimmed_boundary(original_boundary, border(triangles), points, walls)
        if operation == "difference":
            kept = [piece for piece, label in zip(triangles, labels) if origins[label][0] == 0]
            base = (positions[0] - origin) / scale
            whole = [piece for i, face in enumerate(meshes[0].faces)
                     for piece in (meshes[0].triangles[i] if meshes[0].triangles is not None
                                   else triangulate(base, tuple(face)))]
            if np.isclose(triangle_area(points, kept).sum(), triangle_area(base, whole).sum(),
                          rtol=1e-9, atol=1e-14):
                raise ValueError("Резак не пересекает поверхность базы.")
    else:
        check_boundary(original_boundary, border(triangles), points)
    faces, face_labels, protected = reconstruct(points, triangles, labels, untouched)
    faces = dissolve_straight(points, faces, protected)
    # Before stitching to give it clean neighbors, after it because the outline loses vertices.
    faces, face_labels = bridge_rings(points, faces, face_labels)
    faces, face_labels = stitch_seams(points, faces, face_labels, origins)
    faces, face_labels = bridge_rings(points, faces, face_labels)
    points, faces, face_labels = support_narrow_strips(points, faces, face_labels, origins)
    if not sheet:
        check_boundary(original_boundary, border(faces), points)

    # An open cutter leaves a plain hole in an open sheet. Its walls were needed up to here to stitch the rim.
    if flange:
        rim = set(border(faces))
        faces, face_labels = ([face for face, label in zip(faces, face_labels) if label not in flange],
                              [label for label in face_labels if label not in flange])
        faces, face_labels = weld_hole_specks(points, faces, face_labels, rim)
    seam = seam_edges(incidence(faces), face_labels, origins)
    used = sorted({i for face in faces for i in face})
    index = {old: new for new, old in enumerate(used)}
    mesh = Mesh(f"{meshes[0].name}_{operation}", points[used] * scale + origin,
                [tuple(index[i] for i in face) for face in faces])
    return Result(mesh, {(index[a], index[b]) for a, b in seam}, len(triangles),
                  result.volume() * scale ** 3, len(original_boundary),
                  [(origins[label][0], origins[label][2]) for label in face_labels])
