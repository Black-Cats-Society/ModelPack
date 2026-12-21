"""Recover regular rings from an open rotational shell."""
import math
from collections import defaultdict

import numpy as np


def _ordered_border(faces):
    boundary = {}
    for face in faces:
        for first, second in zip(face, (*face[1:], face[0])):
            key = tuple(sorted((first, second)))
            if key in boundary:
                del boundary[key]
            else:
                boundary[key] = first, second
    successors = dict(boundary.values())
    if len(successors) != len(boundary) or len(successors) < 12:
        return None
    start = min(successors)
    border = []
    vertex = start
    while vertex in successors:
        border.append(vertex)
        vertex = successors.pop(vertex)
    return border if not successors and vertex == start else None


def _circular_frame(border):
    center = border.mean(axis=0)
    relative = border - center
    _, axes = np.linalg.eigh(relative.T @ relative)
    axis = axes[:, 0]
    basis = axes[:, 1:]
    local = relative @ basis
    system = np.column_stack((2 * local, np.ones(len(local))))
    offset = np.linalg.lstsq(system, (local ** 2).sum(axis=1), rcond=None)[0][:2]
    local -= offset
    radii = np.linalg.norm(local, axis=1)
    radius = radii.mean()
    if radius <= 0 or np.max(abs(radii - radius)) > radius * 0.012:
        return None
    if np.max(abs(relative @ axis)) > radius * 0.003:
        return None
    center += basis @ offset
    radial = (basis @ local[0]) / radii[0]
    tangent = np.cross(axis, radial)
    if (border[1] - center) @ tangent < 0:
        tangent = -tangent
    angles = np.unwrap(np.arctan2((border - center) @ tangent, (border - center) @ radial))
    steps = np.diff(np.r_[angles, 2 * math.pi])
    if np.min(steps) <= 0 or np.max(steps) > 1.7 * (2 * math.pi / len(steps)):
        return None
    return center, radial, tangent, axis, radius


def _section_profile(points, triangles, frame, phase):
    center, radial, tangent, axis, radius = frame
    relative = points - center
    ray = radial * math.cos(phase) + tangent * math.sin(phase)
    perpendicular = tangent * math.cos(phase) - radial * math.sin(phase)
    side = relative @ perpendicular
    side[abs(side) < radius * 1e-9] = radius * 1e-9
    section = np.column_stack((relative @ ray, relative @ axis))
    distances = side[triangles]
    crossing = triangles[(distances.min(axis=1) < 0) & (distances.max(axis=1) > 0)]

    linked = defaultdict(list)
    intersections = {}
    for triangle in crossing:
        cut = []
        for first, second in zip(triangle, np.roll(triangle, -1)):
            if (side[first] > 0) == (side[second] > 0):
                continue
            edge = tuple(sorted((first, second)))
            cut.append(edge)
            if edge not in intersections:
                weight = side[first] / (side[first] - side[second])
                intersections[edge] = section[first] + weight * (section[second] - section[first])
        first, second = cut
        linked[first].append(second)
        linked[second].append(first)

    ends = [edge for edge, neighbors in linked.items() if len(neighbors) == 1]
    if len(ends) != 2 or any(len(neighbors) > 2 for neighbors in linked.values()):
        return None
    start = max(ends, key=lambda edge: intersections[edge][0])
    start_radius = intersections[start][0]
    if start_radius < 0.97 * radius:
        return None
    # Correct the small chord loss of the meridian cut between two border vertices.
    correction = radius / start_radius
    profile = [np.array([radius, 0.0])]
    visited = {start}
    current = start
    while True:
        next_edge = next((edge for edge in linked[current] if edge not in visited), None)
        if next_edge is None:
            return None
        position = intersections[next_edge].copy()
        position[0] *= correction
        if position[0] <= 0:
            previous = profile[-1]
            fraction = previous[0] / (previous[0] - position[0])
            pole = previous[1] + fraction * (position[1] - previous[1])
            return np.asarray([*profile, (0.0, pole)])
        profile.append(position)
        visited.add(next_edge)
        current = next_edge


def _simplify_profile(profile, tolerance):
    kept = {0, len(profile) - 1}
    pending = [(0, len(profile) - 1)]
    while pending:
        first, last = pending.pop()
        if last - first < 2:
            continue
        chord = profile[last] - profile[first]
        samples = profile[first + 1:last] - profile[first]
        length_sq = chord @ chord
        if length_sq:
            parameter = np.clip(samples @ chord / length_sq, 0, 1)
            samples = samples - parameter[:, None] * chord
        distances = np.linalg.norm(samples, axis=1)
        split = int(distances.argmax())
        if distances[split] > tolerance:
            vertex = first + split + 1
            kept.add(vertex)
            pending.extend(((first, vertex), (vertex, last)))
    return profile[sorted(kept)]


def _has_consistent_profile(points, profile, frame):
    """Check the meridian against vertices at every angle around the axis."""
    center, radial, tangent, axis, radius = frame
    relative = points - center
    sections = np.column_stack((np.hypot(relative @ radial, relative @ tangent), relative @ axis))
    chords = np.diff(profile, axis=0)
    length_sq = np.maximum((chords ** 2).sum(axis=1), (radius * 1e-12) ** 2)
    limit_sq = (radius * 0.012) ** 2
    # Bound the temporary arrays even on densely tessellated shells.
    batch_size = max(1, 65536 // len(chords))
    for start in range(0, len(sections), batch_size):
        offset = sections[start:start + batch_size, None, :] - profile[None, :-1, :]
        weights = np.clip((offset * chords).sum(axis=2) / length_sq, 0, 1)
        residual = offset - weights[:, :, None] * chords
        if np.any(np.min((residual ** 2).sum(axis=2), axis=1) > limit_sq):
            return False
    return True


def _connect_rings(outer, inner):
    if len(inner) == 1:
        return [(vertex, outer[(index + 1) % len(outer)], inner[0])
                for index, vertex in enumerate(outer)]

    faces = []
    outer_size, inner_size = len(outer) // 8, len(inner) // 8
    for sector in range(8):
        a = b = 0
        while a < outer_size or b < inner_size:
            outer_angle = (a + 1) / outer_size if a < outer_size else math.inf
            inner_angle = (b + 1) / inner_size if b < inner_size else math.inf
            first = (sector * outer_size + a) % len(outer)
            second = (sector * inner_size + b) % len(inner)
            next_outer = outer[(first + 1) % len(outer)]
            next_inner = inner[(second + 1) % len(inner)]
            if abs(outer_angle - inner_angle) <= 0.55 / max(outer_size, inner_size):
                faces.append((outer[first], next_outer, next_inner, inner[second]))
                a += 1
                b += 1
            elif outer_angle < inner_angle:
                faces.append((outer[first], next_outer, inner[second]))
                a += 1
            else:
                faces.append((outer[first], next_inner, inner[second]))
                b += 1
    return faces


def radial_meshes(points, faces, triangles, tolerance_scale=1.):
    """Yield concentric alternatives for a disk with a circular open rim."""
    border = _ordered_border(faces)
    frame = _circular_frame(points[border]) if border else None
    if frame is None:
        return
    center, radial, tangent, axis, _ = frame
    profile = _section_profile(points, triangles, frame, phase=0.17 / len(border))
    if profile is None or not _has_consistent_profile(points, profile, frame):
        return
    max_radius = profile[:, 0].max()
    max_segments = len(border) // 8 * 8
    for profile_error, chord_error in ((0.014, 0.009), (0.008, 0.009), (0.004, 0.005)):
        sections = _simplify_profile(profile, max_radius * profile_error * tolerance_scale)
        sections = np.vstack((sections[:-1][sections[:-1, 0] > max_radius * 1e-6],
                              sections[-1:]))
        vertices, faces = [], []
        previous = None
        for ring_radius, depth in sections:
            if ring_radius == 0:
                count = 1
            else:
                # The large rim controls the silhouette. Smaller sections can
                # take a longer angular step as they approach the pole.
                interior_allowance = 1 + 1.6 * (1 - ring_radius / max_radius)
                sagitta = max_radius * chord_error * interior_allowance * tolerance_scale
                angle = math.acos(max(0, 1 - sagitta / ring_radius))
                count = min(max_segments, 8 * math.ceil(math.pi / angle / 8))
            ring = list(range(len(vertices), len(vertices) + count))
            angles = np.arange(count) * (2 * math.pi / count)
            offsets = np.cos(angles)[:, None] * radial + np.sin(angles)[:, None] * tangent
            vertices.extend(center + depth * axis + ring_radius * offsets)
            if previous is not None:
                faces.extend(_connect_rings(previous, ring))
            previous = ring
        yield vertices, faces
