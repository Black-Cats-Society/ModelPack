"""Stitch matching open borders, then union intersecting solid shells for LP Maker."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

import numpy as np

import model_pack_boolean_geometry as geometry


@dataclass
class Joined:
    mesh: geometry.Mesh
    sources: list


def _shells(faces):
    neighbors = [[] for _ in faces]
    for edge in geometry.incidence(faces).values():
        if len(edge) > 2:
            raise ValueError("Неманифолдное ребро на исходной детали.")
        if len(edge) == 2:
            a, b = (item[2] for item in edge)
            neighbors[a].append(b)
            neighbors[b].append(a)
    visited = set()
    result = []
    for start in range(len(faces)):
        if start in visited:
            continue
        component = [start]
        visited.add(start)
        for face in component:
            for neighbor in neighbors[face]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    component.append(neighbor)
        result.append(sorted(component))
    return result


def _pack(points, faces):
    used = sorted({vertex for face in faces for vertex in face})
    indices = {old: new for new, old in enumerate(used)}
    return points[used], [tuple(indices[v] for v in face) for face in faces], indices


def _borders(faces, shells):
    result = []
    for owner, indices in enumerate(shells):
        part = [faces[index] for index in indices]
        adjacent = {(edge[0][0], edge[0][1]): indices[edge[0][2]]
                    for edge in geometry.incidence(part).values() if len(edge) == 1}
        for loop in geometry.loops(geometry.border(part)):
            result.append((owner, loop, adjacent))
    return result


def _distance_to_loop(points, loop):
    vector = np.roll(loop, -1, axis=0) - loop
    squared = np.maximum((vector * vector).sum(axis=1), 1e-28)
    maximum = 0.0
    for start in range(0, len(points), 128):
        delta = points[start:start + 128, None, :] - loop[None, :, :]
        parameter = np.clip((delta * vector).sum(axis=2) / squared, 0, 1)
        closest = delta - parameter[:, :, None] * vector
        maximum = max(maximum, float(np.min((closest * closest).sum(axis=2), axis=1).max()))
    return np.sqrt(maximum)


def _pairs(points, borders, diagonal):
    outlines = [points[list(loop)] for _, loop, _ in borders]
    spans = [np.linalg.norm(np.ptp(outline, axis=0)) for outline in outlines]
    boxes = [(outline.min(axis=0), outline.max(axis=0)) for outline in outlines]
    proposals = []
    for i, j in combinations(range(len(borders)), 2):
        if borders[i][0] == borders[j][0]:
            continue
        limit = min(min(spans[i], spans[j]) * 0.065, diagonal * 0.008)
        if np.any(np.abs(np.subtract(boxes[i], boxes[j])) > limit):
            continue
        first, second = outlines[i], outlines[j]
        distance = max(_distance_to_loop(first, second), _distance_to_loop(second, first))
        if distance <= limit:
            proposals.append((distance, i, j))
    used = set()
    for _, i, j in sorted(proposals):
        if i not in used and j not in used:
            used.update((i, j))
            yield borders[i], borders[j]


def _strip(points, a, b, adjacent_a, adjacent_b, diagonal):
    b = b[::-1]
    nearest = int(np.linalg.norm(points[list(b)] - points[a[0]], axis=1).argmin())
    b = b[nearest:] + b[:nearest]
    if len(a) == len(b):
        gaps = np.linalg.norm(points[list(a)] - points[list(b)], axis=1)
        if max(gaps) <= diagonal * 1e-7:
            return [], [], dict(zip(b, a))
    # A path across both contours allocates triangles where the edge counts differ.
    a, b = (*a, a[0]), (*b, b[0])
    if len(a) * len(b) > 250000:
        raise ValueError("Слишком сложный контур для автоматической сшивки.")
    costs = ((points[list(a), None, :] - points[None, list(b), :]) ** 2).sum(axis=2)
    total = np.full(costs.shape, np.inf)
    steps = np.zeros(costs.shape, dtype=np.uint8)
    total[0, 0] = 0
    for i, j in np.ndindex(costs.shape):
        if i + 1 < len(a) and total[i, j] + costs[i + 1, j] < total[i + 1, j]:
            total[i + 1, j] = total[i, j] + costs[i + 1, j]
            steps[i + 1, j] = 1
        if j + 1 < len(b) and total[i, j] + costs[i, j + 1] < total[i, j + 1]:
            total[i, j + 1] = total[i, j] + costs[i, j + 1]
            steps[i, j + 1] = 2
    i, j = len(a) - 1, len(b) - 1
    strip, sources = [], []
    while steps[i, j]:
        if steps[i, j] == 1:
            strip.append((a[i], a[i - 1], b[j]))
            sources.append(adjacent_a[a[i - 1], a[i]])
            i -= 1
        else:
            strip.append((a[i], b[j - 1], b[j]))
            sources.append(adjacent_b[b[j], b[j - 1]])
            j -= 1
    return strip, sources, {}


def _temporary_cap(points, contour, surface):
    try:
        return geometry.triangulate(points, contour)
    except ValueError:
        loop = np.asarray(contour)
        centered = points[loop] - points[loop].mean(axis=0)
        _, spread, axes = np.linalg.svd(centered, full_matrices=False)
        # A shallow, concave collar can overlap itself in projection. A fan
        # is suitable only as a temporary input, with its exact rim checked later.
        if spread[0] == 0 or np.ptp(centered @ axes[-1]) > np.ptp(centered @ axes[0]) * 0.12:
            return geometry.build_cap(points, contour, surface)
        best, area = None, 0.0
        for offset in range(len(loop)):
            row = np.roll(loop, -offset)
            fan = np.column_stack((np.full(len(row) - 2, row[0]), row[1:-1], row[2:]))
            minimum = float(geometry.triangle_area(points, fan).min())
            if minimum > area:
                best, area = fan, minimum
        if area <= 1e-16:
            return geometry.build_cap(points, contour, surface)
        return [tuple(face) for face in best]


def _solid_union(points, faces, triangles, shells):
    kernel = geometry.load_kernel()
    origin = points.min(axis=0)
    scale = float(np.ptp(points, axis=0).max())
    normalized = (points - origin) / scale
    origins, untouched, solids, boundary = [], [], [], []
    for owner, component in enumerate(shells):
        part_points, part_faces, remap = _pack(normalized, [faces[i] for i in component])
        part_tris = [[tuple(remap[v] for v in tri) for tri in triangles[i]] for i in component]
        mesh = geometry.Mesh(f"Оболочка {owner + 1}", part_points, part_faces, part_tris)
        body, perimeter, _ = geometry.solid(kernel, mesh, part_points, owner, origins, untouched,
                                           True, cap_builder=_temporary_cap)
        solids.append(body)
        boundary.extend(geometry.edge_positions(part_points, perimeter))
    result = kernel.Manifold.batch_boolean(solids, kernel.OpType.Add)
    if result.status() != kernel.Error.NoError or result.is_empty():
        raise ValueError("Булево объединение оболочек не дало наружной поверхности.")
    data = result.to_mesh64()
    vertices = np.asarray(data.vert_properties)[:, :3]
    exterior, labels = [], []
    for face, label in zip(data.tri_verts.tolist(), data.face_id):
        if not origins[label][1]:
            exterior.append(tuple(face))
            labels.append(label)
    if not exterior:
        raise ValueError("После удаления временных заглушек сетка пуста.")
    geometry.check_boundary(boundary, geometry.border(exterior), vertices)
    polygons, labels, protected = geometry.reconstruct(vertices, exterior, labels, untouched)
    polygons = geometry.dissolve_straight(vertices, polygons, protected)
    geometry.check_boundary(boundary, geometry.border(polygons), vertices)
    used = vertices[np.unique(np.concatenate(polygons))]
    limits = (normalized.min(axis=0), normalized.max(axis=0))
    if not np.allclose([used.min(axis=0), used.max(axis=0)], limits, rtol=0, atol=0.001):
        raise ValueError("Объединение изменило внешние габариты оболочек.")
    source_faces = [shells[origins[i][0]][origins[i][2]] for i in labels]
    return vertices * scale + origin, polygons, source_faces


def join_meshes(meshes):
    points = np.concatenate([mesh.points for mesh in meshes], axis=0)
    diagonal = np.linalg.norm(np.ptp(points, axis=0))
    if not diagonal or not np.isfinite(diagonal):
        raise ValueError("Некорректный размер High.")
    faces, triangles, sources = [], [], []
    offset = 0
    for owner, mesh in enumerate(meshes):
        for index, (face, tessellation) in enumerate(zip(mesh.faces, mesh.triangles)):
            faces.append(tuple(v + offset for v in face))
            triangles.append([tuple(v + offset for v in triangle) for triangle in tessellation])
            sources.append((owner, index))
        offset += len(mesh.points)
    shells = _shells(faces)
    before = len(shells)
    redirects = {}
    for first, second in _pairs(points, _borders(faces, shells), diagonal):
        strip, face_ids, redirects_pair = _strip(points, first[1], second[1], first[2], second[2], diagonal)
        if strip and np.min(geometry.triangle_area(points, strip)) <= diagonal ** 2 * 1e-16:
            continue
        faces.extend(strip)
        triangles.extend([face] for face in strip)
        sources.extend(sources[i] for i in face_ids)
        redirects.update(redirects_pair)
    if redirects:
        faces = [tuple(redirects.get(v, v) for v in face) for face in faces]
        triangles = [[tuple(redirects.get(v, v) for v in tri) for tri in group] for group in triangles]
    shells = _shells(faces)
    if len(shells) > 1:
        try:
            union_points, union_faces, face_order = _solid_union(points, faces, triangles, shells)
            if len(_shells(union_faces)) < len(shells):
                points, faces = union_points, union_faces
                sources = [sources[i] for i in face_order]
        except (RuntimeError, ValueError):
            if len(shells) == before:
                raise
            # The matching seams are usable even if the remaining volumes cannot fuse.
    points, faces, _ = _pack(points, faces)
    geometry.border(faces)
    after = len(_shells(faces))
    mesh = geometry.Mesh("LP stitched", points, faces)
    return Joined(mesh, sources), before, after
