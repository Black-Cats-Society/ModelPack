"""Slide baked bevel profiles along their supporting surfaces."""
from collections import defaultdict, deque
from dataclasses import dataclass
from statistics import median

import numpy as np
from maya.api import OpenMaya as om

from .unbevel_faces import StripAnalysis
from .support_edit import _profile
from . import ribbon_edit


@dataclass
class SlidePlan:
    data: StripAnalysis
    columns: list
    supports: int
    sharp: bool

    def longitudinal_links(self, rows):
        # Every traced column has two opposite transverse sections. At a
        # shared corner counting all sections incident to its vertices is
        # ambiguous, even though this pair was already established by the walk.
        index = {min(tuple(row), tuple(reversed(row))): i for i, row in enumerate(rows)}
        return {tuple(sorted(index[min(row, row[::-1])] for row in pair))
                for _, pair in self.columns}


def _opposite(ring, pair):
    a, b = pair
    i = ring.index(a)
    step = 1 if ring[(i + 1) % 4] == b else -1
    return ring[(i - step) % 4], ring[(i + 2 * step) % 4]


def _sharp_row(points, row):
    middle = len(row) // 2
    steps = [(points[b] - points[a]).normal() for a, b in zip(row, row[1:])]
    # A crease has two straight lands, even if the support gaps on the two
    # sides differ. A round bevel turns at several successive profile edges.
    return (steps[middle - 1] * steps[middle] < .997 and
            all(v * steps[middle - 1] > .985 for v in steps[:middle]) and
            all(v * steps[middle] > .985 for v in steps[middle:]))


def _land_count(points, row):
    steps = [(points[b] - points[a]).normal() for a, b in zip(row, row[1:])]
    def run(side):
        return next((i for i, v in enumerate(side) if v * side[0] < .999), len(side))
    a, b = run(steps), run(steps[::-1])
    if a == b and 2 * a < len(steps) and steps[0] * steps[-1] < .997:
        return a, False


def _corner(points, row, supports, sharp):
    if sharp:
        return points[row[len(row) // 2]]
    a, b = points[row[supports]], points[row[-supports - 1]]
    axes = np.array([tuple((a - points[row[0]]).normal()),
                     tuple((points[row[-1]] - b).normal())]).T
    parameters = np.linalg.lstsq(axes, tuple(b - a), rcond=1e-5)[0]
    first = a + om.MVector(*(axes[:, 0] * parameters[0]))
    last = b - om.MVector(*(axes[:, 1] * parameters[1]))
    return first + (last - first) * .5


def _tangent(constraints, basis, tolerance):
    if not constraints or not len(basis):
        return basis
    _, singular, axes = np.linalg.svd(np.vstack(constraints) @ basis.T, full_matrices=False)
    return axes[singular <= tolerance * max(1., singular[0])] @ basis


def columns(fn, points, faces):
    """Trace between selection boundaries, independently of quad aspect ratio."""
    selected = set(faces)
    data = StripAnalysis(fn, points)
    for face in selected:
        data.topology(face)
    candidates = defaultdict(list)
    by_size = defaultdict(list)
    for start, adjacent in data.edge_faces.items():
        incident = selected.intersection(adjacent)
        if len(incident) != 1:
            continue
        face = next(iter(incident))
        rails = [tuple(data.pairs[start])]
        patch = []
        while face not in patch:
            ring = data.getPolygonVertices(face)
            if len(ring) != 4:
                break
            patch.append(face)
            rails.append(_opposite(ring, rails[-1]))
            edge = data.pair_edges[frozenset(rails[-1])]
            neighbors = selected.intersection(data.edge_faces[edge]) - {face}
            if not neighbors:
                if edge > start and len(patch) >= 2:
                    rows = tuple(zip(*rails))
                    size = len(patch)
                    column = (patch, rows)
                    by_size[size].append(column)
                    borders = ((patch[0], start), (patch[-1], edge))
                    tangent_borders = all(any(data.surface_normal(f) * data.surface_normal(n) > .99995
                                              for n in set(data.edge_faces[e]) - selected) for f, e in borders)
                    # Two faces meeting at a crease are the complete sharp
                    # profile when each face continues its own parent surface.
                    # An ordinary two-segment round fillet bends at its rims.
                    if (size % 2 == 0 and (size >= 4 or tangent_borders) and
                            any(_sharp_row(points, row) for row in rows) and
                            (size != 2 or data.surface_normal(patch[0]) * data.surface_normal(patch[1]) < .997)):
                        candidates[size, size // 2 - 1, True].append(column)
                    elif size >= 3:
                        profiles = [_profile([points[v] for v in row], False) for row in rows]
                        if not all(profiles):
                            if tangent_borders:
                                profiles = [_land_count(points, row) for row in rows]
                        if profiles[0] and profiles[0] == profiles[1]:
                            count, sharp = profiles[0]
                            candidates[size, count, sharp].append(column)
                break
            if len(neighbors) != 1:
                break
            face = next(iter(neighbors))
    if not candidates:
        return None
    key = max(candidates, key=lambda k: (len(candidates[k]), -k[0]))
    size, count, sharp = key
    found = list(candidates[key])
    # Carry the detected profile through shallow and skewed sections. The
    # entire transverse row must match, including the IDs of its two rims.
    row_keys = {min(row, row[::-1]) for _, pair in found for row in pair}
    remaining = [col for col in by_size[size] if col not in found]
    while remaining:
        extra = [col for col in remaining if any(min(r, r[::-1]) in row_keys for r in col[1])]
        if not extra:
            break
        found.extend(extra)
        row_keys.update(min(r, r[::-1]) for _, pair in extra for r in pair)
        remaining = [col for col in remaining if col not in extra]
    covered = {face for patch, _ in found for face in patch}
    if len(covered) < len(selected) * .55:
        return None
    # Every remaining face must be part of the same local junction. A good
    # profile on one shell cannot authorize an unrelated selected patch.
    reached = set(covered)
    front = covered
    for _ in range(size):
        front = {other for face in front for edge in data.face_edges[face]
                 for other in data.edge_faces[edge] if other in selected} - reached
        reached.update(front)
    return SlidePlan(data, found, count, sharp) if reached == selected else None


def motion(plan, points, selected, projectors):
    """Translate support pairs together and carry their layers into corner quads."""
    data, columns = plan.data, plan.columns
    selected = set(selected)
    for face in selected:
        data.topology(face)
    moving = sorted({v for f in selected for v in data.getPolygonVertices(f)})
    parent = {v: v for v in moving}
    def root(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    pending = deque()
    seen = set()
    rows = set()
    half = len(columns[0][0]) // 2
    count = plan.supports
    for patch, (left, right) in columns:
        rows.update(min(row, row[::-1]) for row in (left, right))
        for i, face in enumerate(patch):
            land = i < count or i >= len(patch) - count
            if not plan.sharp and not land:
                continue
            a, b = (i, i + 1) if i >= half else (i + 1, i)
            core = not land
            for first, last in ((left, right), (right, left)):
                pending.append((face, (first[a], first[b]), (last[a], last[b]), core, 0))

    # A layer keeps its orientation through a compact quad at a crossing.
    # Two perpendicular layers may legitimately use the same junction face.
    targets = defaultdict(dict)
    locked = defaultdict(list)
    rows = sorted(rows)
    centers = [_corner(points, row, count, plan.sharp) for row in rows]
    if not plan.sharp:
        for index, (row, center) in enumerate(zip(rows, centers)):
            for v in row[count:-count]:
                targets[v][index] = points[v] - center
    while pending:
        face, first, last, core, depth = pending.popleft()
        key = face, last
        if key in seen:
            continue
        seen.add(key)
        for a, b in (first, last):
            if core:
                targets[b][a] = points[b] - points[a]
                locked[a].append((points[b] - points[a]).normal())
            else:
                parent[root(b)] = root(a)
        if depth == half:
            continue
        edge = data.pair_edges[frozenset(last)]
        adjacent = (selected.intersection(data.edge_faces[edge]) - {face})
        if len(adjacent) == 1:
            other = next(iter(adjacent))
            ring = data.getPolygonVertices(other)
            if len(ring) == 4:
                pending.append((other, last, _opposite(ring, last), core, depth + 1))

    groups = defaultdict(list)
    for v in moving:
        groups[root(v)].append(v)
    vectors = [om.MVector() for _ in points]
    # The adjacent original surfaces take precedence. Very narrow imported
    # quads can have noisier normals than their parent face. Consult those
    # normals only inside the remaining tangent space of the parent surfaces.
    lands = ribbon_edit.surface_projectors(data.fn, points, set(), angular_tolerance=1e-3) if plan.sharp else {}
    # At the outer boundary, the outgoing edge is a ruling of both incident
    # surfaces, including a twisted quad for which no single plane exists.
    outside = defaultdict(set)
    selected_vertices = set(moving)
    for e in range(data.numEdges):
        a, b = data.getEdgeVertices(e)
        if (a in selected_vertices) != (b in selected_vertices):
            v, other = (a, b) if a in selected_vertices else (b, a)
            outside[v].add(other)

    fixed, projections = {}, {}
    vertex_it = om.MItMeshVertex(data.dagPath())
    for key, group in groups.items():
        requests = [d for v in group for d in targets[v].values()]
        constraints = []
        for v in group:
            if len(outside[v]) == 1:
                other = next(iter(outside[v]))
                axis = (points[other] - points[v]).normal()
                # An open end of a strip has an outgoing longitudinal edge.
                # Only the transverse continuation defines the slide rail.
                if any(abs(axis * d.normal()) > .7 for d in requests):
                    constraints.append(np.eye(3) - np.outer(tuple(axis), tuple(axis)))
                    vertex_it.setIndex(v)
                    incident = set(vertex_it.getConnectedFaces()) - selected
                    if all(other in data.getPolygonVertices(f) for f in incident):
                        # An actual shared edge is a more accurate intersection
                        # than crossing two almost parallel fitted normals.
                        continue
            if v in projectors:
                constraints.append(np.eye(3) - projectors[v])
        tangent = _tangent(constraints, np.eye(3), 1e-5)
        tangent = _tangent([np.eye(3) - lands[v] for v in group if v in lands], tangent, 1e-3)
        projections[key] = tangent.T @ tangent
        if not requests:
            if any(locked[v] for v in group):
                fixed[key] = np.zeros(3)
            continue
        fixed[key] = np.zeros(3)
        if not len(tangent):
            continue
        # Solve both signed offsets at a miter. The small preference for the
        # original rail direction resolves almost parallel section samples.
        desired = np.asarray([tuple(d) for d in requests])
        if not any(locked[v] for v in group) and len({a for v in group for a in targets[v]}) == 1:
            delta = om.MVector(*(desired.mean(axis=0) @ tangent.T @ tangent))
            fixed[key] = np.asarray(tuple(delta))
            for v in group:
                vectors[v] = delta
            continue
        directions = desired / np.maximum(np.linalg.norm(desired, axis=1)[:, None], 1e-14)
        equations = [*directions]
        offsets = list(np.sum(directions * desired, axis=1))
        for v in group:
            for axis in locked[v]:
                equations.append(tuple(axis))
                offsets.append(0.)
        regularizer = .03
        equations.extend(np.eye(3) * regularizer)
        offsets.extend(desired.mean(axis=0) * regularizer)
        solution = np.linalg.lstsq(np.asarray(equations) @ tangent.T, offsets, rcond=1e-6)[0]
        delta = om.MVector(*(solution @ tangent))
        fixed[key] = np.asarray(tuple(delta))
        for v in group:
            vectors[v] = delta
    if len(fixed) < len(groups):
        neighbors = defaultdict(dict)
        for face in selected:
            for edge in data.face_edges[face]:
                a, b = data.pairs[edge]
                length = (points[a] - points[b]).length()
                neighbors[root(a)][root(b)] = neighbors[root(b)][root(a)] = length
        ribbon_edit.extend_corner_field(groups, neighbors, projections, fixed, vectors)
    widths = [((points[row[count]] - center).length() +
               (points[row[-count - 1]] - center).length()) * .5 for row, center in zip(rows, centers)]
    width = median(widths)
    vectors = [delta / width for delta in vectors]
    return centers, rows, widths, (vectors, tuple(moving), tuple(tuple(g) for g in groups.values() if len(g) > 1))
