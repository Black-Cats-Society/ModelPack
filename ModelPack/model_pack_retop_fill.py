"""Conforming quad patches for existing open LP boundaries."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import chain, combinations

import numpy as np
from maya.api import OpenMaya as om

from model_pack_retop_smart import Surface, coons, cross2, grid_faces, triangulate
from model_pack_retop_strokes import Guide, check_stitch, xyz


@dataclass
class FillPatch:
    points: np.ndarray
    faces: list
    bindings: dict


def ordered_border(path, edge_ids):
    mesh = om.MFnMesh(path)
    edges = om.MItMeshEdge(path)
    successor, adjacent = {}, []
    for index in edge_ids:
        edges.setIndex(index)
        connected = edges.getConnectedFaces()
        if len(connected) != 1:
            raise ValueError("Укажите открытый контур LP.")
        a, b = edges.vertexId(0), edges.vertexId(1)
        face = list(mesh.getPolygonVertices(connected[0]))
        if face[(face.index(a)+1) % len(face)] == b:
            a, b = b, a
        successor[a] = b
        adjacent.append(face)
    start = min(successor)
    ring, seen = [], set()
    vertex = start
    while vertex in successor and vertex not in seen:
        ring.append(vertex)
        seen.add(vertex)
        vertex = successor[vertex]
    if vertex != start or len(ring) != len(edge_ids):
        raise ValueError("Нужен простой замкнутый контур LP с согласованным направлением граней.")
    all_points = mesh.getPoints(om.MSpace.kWorld)
    vertices = np.asarray([xyz(all_points[i]) for i in ring])
    centers = np.asarray([np.mean([xyz(all_points[i]) for i in face], axis=0) for face in adjacent])
    it = om.MItMeshVertex(path)
    trailing = []
    for k, i in enumerate(ring):
        it.setIndex(i)
        border_neighbors = {ring[k-1], ring[(k+1) % len(ring)]}
        trailing.append([xyz(all_points[i]-all_points[j])
                         for j in it.getConnectedVertices() if j not in border_neighbors])
    return ring, vertices, centers, trailing


def parameter_plane(points, centers):
    origin = points.mean(axis=0)
    _, _, axes = np.linalg.svd(points-origin, full_matrices=False)
    uv = (points-origin) @ axes[:2].T
    size = np.linalg.norm(np.ptp(uv, axis=0))
    eps = max(size**2*1e-10, 1e-24)
    a, b = uv, np.roll(uv, -1, axis=0)
    area = cross2(a, b).sum()
    if abs(area) <= eps or np.any(np.linalg.norm(b-a, axis=1)**2 <= eps):
        raise ValueError("Контур LP вырожден или складывается в проекции.")
    # Check every segment using bounding boxes before testing intersections.
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    for i, (start, end) in enumerate(zip(a, b)):
        candidates = np.flatnonzero(((lo <= hi[i]) & (hi >= lo[i])).all(axis=1))
        j = candidates[(candidates > i+1) & ~((i == 0) & (candidates == len(a)-1))]
        ab, cd = end-start, b[j]-a[j]
        ca, da = cross2(ab, a[j]-start), cross2(ab, b[j]-start)
        ac, bc = cross2(cd, start-a[j]), cross2(cd, end-a[j])
        if np.any((np.minimum(ca, da) <= eps) & (np.maximum(ca, da) >= -eps)
                  & (np.minimum(ac, bc) <= eps) & (np.maximum(ac, bc) >= -eps)):
            raise ValueError("Контур LP пересекается в проекции.")
    # An outer planar rim encloses its adjacent faces. Filling it would add
    # another layer of geometry on top of the existing surface.
    near = centers[np.abs((centers-origin) @ axes[2]) < size*.025]
    if len(near):
        x, y = ((near-origin) @ axes[:2].T).T[:, :, None]
        spans = (a[:, 1] > y) != (b[:, 1] > y)
        dy = b[:, 1]-a[:, 1]
        hit = a[:, 0] + np.divide((y-a[:, 1])*(b[:, 0]-a[:, 0]), dy,
                                  out=np.zeros_like(spans, dtype=float), where=dy != 0)
        if np.count_nonzero(((spans & (hit > x)).sum(axis=1) % 2)) > len(near)*.6:
            raise ValueError("Это внешний край LP. Наведите на край отверстия.")
    return axes[:2], uv, float(np.sign(area)), eps


def quad_turns(points):
    sides = np.roll(points, -1, axis=-2)-points
    return cross2(sides, np.roll(sides, -1, axis=-2))


def boundary_angles(uv, direction):
    previous = np.roll(uv, 1, axis=0)-uv
    following = np.roll(uv, -1, axis=0)-uv
    return np.arctan2(direction*cross2(following, previous), (previous*following).sum(axis=1))


def grid_patches(points, angles, trailing):
    count = len(points)
    if count % 2:
        return
    corner = np.clip(1-abs(angles-np.pi/2)/(np.pi/2), -1, 1)
    corner += .4*np.clip(np.asarray([len(links) for links in trailing])-1, -1, 1)
    start = np.arange(count)
    half = count//2
    candidates = []
    for u in range(1, half//2+1):
        v = half-u
        # Bound the cost of the live preview for unusually dense borders.
        if u*v > 4096:
            continue
        ids = (start[:, None] + [0, u, half, half+u]) % count
        perimeter = points[ids]
        lengths = np.linalg.norm(np.roll(perimeter, -1, axis=1)-perimeter, axis=2)
        steps = lengths / [u, v, u, v]
        scores = corner[ids].sum(axis=1) - np.log(np.maximum(steps.max(axis=1), 1e-12) /
                                                  np.maximum(steps.min(axis=1), 1e-12))
        leaders = np.argsort(-scores, kind="stable")[:8]
        candidates.extend((scores[i], int(i), u, v) for i in leaders)
    for _, offset, u, v in sorted(candidates, reverse=True)[:32]:
        indices = (offset+np.arange(count+1)) % count
        outline = points[indices]
        ends = (0, u, u+v, 2*u+v, count)
        sides = [outline[a:b+1] for a, b in zip(ends, ends[1:])]
        grid = coons(sides, u, v, fixed_boundary=True)
        faces = grid_faces(v+1, u+1)
        ids = np.arange(len(grid)).reshape(v+1, u+1)
        border = np.r_[ids[0, :-1], ids[:-1, -1], ids[-1, :0:-1], ids[:0:-1, 0]]
        grid[border] = outline[:-1]
        yield grid, faces, dict(zip(map(int, border), map(int, indices[:-1])))


def odd_grid_patches(points, angles, trailing):
    """Keep regular rows when one side has a single extra boundary vertex."""
    count = len(points)
    if count < 7 or count % 2 == 0:
        return
    steps = np.linalg.norm(np.roll(points, -1, axis=0)-points, axis=1)
    median_step = np.median(steps)
    # A split edge is usually shorter than its neighbors and has no LP row
    # entering the hole. Keep the search small for interactive preview.
    for extra in sorted(range(count), key=lambda i: (
            len(trailing[i]) != 1, abs(abs(angles[i])-np.pi)
            + .35*(steps[i-1]+steps[i])/median_step))[:6]:
        if abs(angles[extra]) < 2.6:
            continue
        indices = np.delete(np.arange(count), extra)
        neighbors = {(extra-1) % count, (extra+1) % count}
        for grid, faces, boundary in grid_patches(points[indices], angles[indices],
                                                   [trailing[i] for i in indices]):
            boundary = {i: int(indices[j]) for i, j in boundary.items()}
            edge = {i for i, j in boundary.items() if j in neighbors}
            split = next(((k, i) for k, face in enumerate(faces)
                          for i in range(4) if {face[i], face[(i+1) % 4]} == edge), None)
            if split is None:
                continue
            k, i = split
            a, b, c, d = faces[k][i:]+faces[k][:i]
            x = len(grid)
            bound = {**boundary, x: extra}
            vertices = np.vstack((grid, points[extra]))
            for quad, triangle in (((x, b, c, d), (a, x, d)), ((a, x, c, d), (x, b, c))):
                yield vertices, [*faces[:k], quad, *faces[k+1:], triangle], bound


def three_corner_patches(points, angles):
    count = len(points)
    if count < 6 or count % 2:
        return
    half = count//2
    sharp = sorted(np.argsort(angles, kind="stable")[:10])
    corners = ((a, b, c) for a, b, c in combinations(sharp, 3) if np.all(angles[[a, b, c]] > 0))
    ordered = sorted(corners, key=lambda ids: sum(angles[list(ids)]))
    for a, b, c in ordered[:32]:
        sides = np.array([b-a, c-b, count+a-c])
        spans = half-sides
        if np.any(spans < 1) or spans @ np.roll(spans, 1) > 4096:
            continue
        corners = np.array([a, b, c])
        mids = (corners + np.roll(spans, 1)) % count
        # Fit a valence-three vertex between three four-sided blocks. Their
        # shared spokes are sampled once so the blocks meet without seams.
        center = (points[corners].mean(axis=0) + points[mids].mean(axis=0))*.5
        result = [*points, center]
        spokes = []
        for mid, length in zip(mids, spans):
            first = len(result)
            result.extend(np.linspace(points[mid], center, int(length)+1)[1:-1])
            spokes.append([mid, *range(first, len(result)), count])
        faces = []
        for i, corner in enumerate(corners):
            u, v = map(int, (spans[i-1], spans[i]))
            bottom = (corner+np.arange(u+1)) % count
            left = (corner-np.arange(v+1)) % count
            sides = (bottom, spokes[i], spokes[i-1][::-1], left[::-1])
            grid = coons([np.asarray([result[k] for k in side]) for side in sides], u, v,
                         fixed_boundary=True).reshape(v+1, u+1, 3)
            ids = np.empty((v+1, u+1), dtype=int)
            ids[0], ids[:, -1], ids[-1], ids[:, 0] = bottom, spokes[i], spokes[i-1], left
            inside = grid[1:-1, 1:-1].reshape(-1, 3)
            ids[1:-1, 1:-1] = np.arange(len(result), len(result)+len(inside)).reshape(v-1, u-1)
            result.extend(inside)
            ids = ids.ravel()
            faces.extend(tuple(int(ids[k]) for k in face) for face in grid_faces(v+1, u+1))
        yield np.asarray(result), faces, {i: i for i in range(count)}


def odd_three_corner_patches(points, angles):
    """Spend one edge per side on a strip enclosing an interior triangle."""
    count = len(points)
    if count < 9 or not count % 2:
        return
    sharp = sorted(np.argsort(angles, kind="stable")[:10])
    triples = [ids for ids in combinations(sharp, 3) if np.all(angles[list(ids)] > 0)]
    triples.sort(key=lambda ids: sum(angles[list(ids)]))
    for corners in triples[:32]:
        corners = np.asarray(corners)
        sides = np.diff(np.r_[corners, corners[0]+count])
        spans = count//2-sides
        if np.any(spans < 1) or spans @ np.roll(spans, 1)+spans.sum() > 4096:
            continue
        mids = (corners+np.roll(spans, 1)) % count
        center = points[corners].mean(axis=0)
        result = list(points)+list(center+.25*(points[corners]-center))
        before, after = [], []
        for i, (mid, length) in enumerate(zip(mids, spans)):
            pair = []
            for boundary, tip in ((mid, count+i), ((mid+1) % count, count+(i+1) % 3)):
                first = len(result)
                result.extend(np.linspace(points[boundary], result[tip], int(length)+1)[1:-1])
                pair.append([int(boundary), *range(first, len(result)), tip])
            before.append(pair[0])
            after.append(pair[1])
        faces = []
        for i, corner in enumerate(corners):
            u, v = map(int, (spans[i-1], spans[i]))
            bottom = (corner+np.arange(u+1)) % count
            left = (corner-np.arange(v+1)) % count
            outlines = (bottom, before[i], after[i-1][::-1], left[::-1])
            grid = coons([np.asarray([result[k] for k in side]) for side in outlines],
                         u, v, fixed_boundary=True).reshape(v+1, u+1, 3)
            ids = np.empty((v+1, u+1), dtype=int)
            ids[0], ids[:, -1], ids[-1], ids[:, 0] = bottom, before[i], after[i-1], left
            inside = grid[1:-1, 1:-1].reshape(-1, 3)
            ids[1:-1, 1:-1] = np.arange(len(result), len(result)+len(inside)).reshape(v-1, u-1)
            result.extend(inside)
            flat = ids.ravel()
            faces.extend(tuple(int(flat[k]) for k in face) for face in grid_faces(v+1, u+1))
            faces.extend((before[i][j], after[i][j], after[i][j+1], before[i][j+1])
                         for j in range(int(spans[i])))
        faces.append(tuple(range(count, count+3)))
        yield np.asarray(result), faces, {i: i for i in range(count)}


# Connectivity transcribed from the user's atlas. Every contract includes
# both lateral sides; rotations/reflections supply the remaining panels.
FOUR_SIDE_TEMPLATES = [((4, 4, 3, 1), [
    (0, 1, 10, 11), (1, 2, 13, 12), (12, 13, 15, 17),
    (17, 15, 16, 18), (1, 12, 17, 10), (2, 3, 14, 13),
    (3, 4, 5, 14), (13, 14, 16, 15), (14, 5, 6, 16),
    (16, 6, 7, 18), (18, 7, 8, 9), (17, 18, 9, 10)]),
    ((5, 1, 3, 1), [(0, 1, 8, 9), (1, 2, 10, 8), (2, 3, 11, 10),
                     (3, 4, 7, 11), (4, 5, 6, 7), (10, 11, 7, 8)]),
    ((3, 1, 1, 1), [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 4, 7), (6, 7, 4, 5)]),
    ((4, 1, 2, 1), [(0, 1, 8, 7), (1, 2, 9, 8), (2, 3, 10, 9),
                     (3, 4, 5, 10), (8, 9, 6, 7), (9, 10, 5, 6)]),
    ((4, 1, 1, 2), [(0, 1, 8, 7), (1, 2, 9, 8), (2, 3, 11, 9),
                     (3, 4, 5, 11), (7, 8, 10, 6), (8, 9, 11, 10), (10, 11, 5, 6)]),
    ((3, 2, 2, 3), [(0, 1, 10, 9), (1, 2, 11, 10), (2, 3, 4, 11),
                     (9, 10, 12, 8), (10, 11, 4, 12), (4, 5, 6, 12), (12, 6, 7, 8)]),
    ((2, 2, 1, 1), [(0, 1, 6, 5), (1, 2, 3, 6), (6, 3, 4, 5)])]


def composed_strip_templates(count):
    """Join 3-to-1 transition cells and 1-to-1 cells along whole edges."""
    transition = FOUR_SIDE_TEMPLATES[2][1]
    for bottom in range(1, min(16, (count-2)//2)+1):
        top = count-2-bottom
        reductions = (top-bottom)//2
        if top < bottom or (top-bottom) % 2 or reductions > bottom:
            continue
        choices = list(combinations(range(bottom), reductions))
        # Bound preview work, retaining spread and edge placements.
        if len(choices) > 8:
            choices = [choices[i] for i in np.linspace(0, len(choices)-1, 8, dtype=int)]
        for selected in choices:
            selected = set(selected)
            faces, cursor, interior = [], 0, count
            for column in range(bottom):
                width = 3 if column in selected else 1
                left = top+bottom+1-column
                right = left-1
                if width == 1:
                    faces.append((cursor, cursor+1, right, left))
                else:
                    mapping = [cursor, cursor+1, cursor+2, cursor+3,
                               right, left, interior, interior+1]
                    faces.extend(tuple(mapping[i] for i in face) for face in transition)
                    interior += 2
                cursor += width
            yield (top, 1, bottom, 1), faces


def four_side_patches(points, angles):
    """Embed complete atlas connectivity with fixed original rim samples.

    A discrete harmonic solve places interior vertices on the supplied 3D
    boundary; rotation and reflection cover every orientation of each panel.
    """
    count = len(points)
    for sides, faces in chain(FOUR_SIDE_TEMPLATES, composed_strip_templates(count)):
        if sum(sides) != count:
            continue
        size = max(chain.from_iterable(faces))+1
        adjacency = defaultdict(set)
        for face in faces:
            for a, b in zip(face, face[1:]+face[:1]):
                adjacency[a].add(b)
                adjacency[b].add(a)
        matrix = np.zeros((size-count, size-count))
        coupling = np.zeros((size-count, count))
        for i in range(count, size):
            matrix[i-count, i-count] = len(adjacency[i])
            for j in adjacency[i]:
                if j < count:
                    coupling[i-count, j] += 1
                else:
                    matrix[i-count, j-count] -= 1
        weights = np.linalg.solve(matrix, coupling)
        ends = np.cumsum((0,)+sides[:-1])
        options = []
        for sign in (1, -1):
            for offset in range(count):
                indices = (offset+sign*np.arange(count)) % count
                corner_angles = angles[indices[ends]]
                score = np.abs(corner_angles-np.pi/2).sum()
                options.append((score, offset, sign, indices))
        for _, _, sign, indices in sorted(options, key=lambda item: item[:3])[:8]:
            border = points[indices]
            result = np.vstack((border, weights @ border))
            cycles = faces if sign == 1 else [tuple(reversed(face)) for face in faces]
            yield result, cycles, dict(enumerate(map(int, indices)))


def patch_score(candidate, axes, direction, eps, trailing, step_metrics=None):
    points, faces, boundary = candidate
    planar = (points-points[0]) @ axes.T
    quad_ids = np.asarray([face for face in faces if len(face) == 4])
    quads = planar[quad_ids]
    sides = np.roll(quads, -1, axis=1)-quads
    world_quads = points[quad_ids]
    world_sides = np.roll(world_quads, -1, axis=1)-world_quads
    lengths = np.linalg.norm(world_sides, axis=2)
    turns = direction*quad_turns(quads)
    if np.any(turns <= eps) or any(np.any(direction*quad_turns(planar[list(face)]) <= eps)
                                 for face in faces if len(face) == 3):
        return -np.inf
    sine = np.linalg.norm(np.cross(world_sides, np.roll(world_sides, -1, axis=1)), axis=2)
    sine /= lengths * np.roll(lengths, -1, axis=1)
    widths = lengths[:, :2]+lengths[:, 2:]
    shape = np.sqrt(sine.min(axis=1)*widths.min(axis=1)/widths.max(axis=1))
    # Inspect the actual patch. A feasible one-cell strip can still have very
    # poor angles, proportions and directions where it joins the old loops.
    neighbors = defaultdict(set)
    for face in faces:
        for a, b in zip(face, face[1:]+face[:1]):
            neighbors[a].add(b)
            neighbors[b].add(a)
    flow, valence = [], []
    count = len(boundary)
    for i, old in boundary.items():
        incoming = trailing[old]
        internal = [j for j in neighbors[i]
                    if j not in boundary or (boundary[j]-old) % count not in (1, count-1)]
        valence.append(abs(len(incoming)+len(internal)-2))
        if len(incoming) == 1 and len(internal) == 1:
            a = np.asarray(incoming[0]) @ axes.T
            b = planar[internal[0]]-planar[i]
            length = np.linalg.norm(a)*np.linalg.norm(b)
            if length > eps:
                flow.append((a @ b)/length)
    direction_score = sum(flow)/count
    # Softly place extraordinary vertices near genuinely denser LP samples.
    # Distances and steps stay in world space; side counts are not density.
    border_ids = sorted(boundary, key=boundary.get)
    rim = points[border_ids]
    if step_metrics is None:
        steps = np.linalg.norm(np.roll(rim, -1, axis=0)-rim, axis=1)
        local_steps = (steps+np.roll(steps, 1))*.5
        mean_step, median_step = np.mean(steps), np.median(steps)
    else:
        local_steps, mean_step, median_step = step_metrics
    extraordinary = [i for i in neighbors if i not in boundary and len(neighbors[i]) != 4]
    density = []
    sites = [points[i] for i in extraordinary]
    sites.extend(points[list(face)].mean(axis=0) for face in faces if len(face) == 3)
    for site in sites:
        distances = np.linalg.norm(rim-site, axis=1)
        weights = 1/np.maximum(distances, median_step*.25)**2
        step = np.average(local_steps, weights=weights)
        density.append(np.clip(np.log(mean_step/max(step, 1e-12)), -1, 1))
    stretch = max(0., np.log(lengths.max()/max(2.5*median_step, 1e-12)))
    return (3*(.65*shape.mean()+.35*shape.min()) + .40*direction_score - .45*stretch
            - .55*np.mean(valence) - .30*max(0, max(valence)-1)
            + .08*(np.mean(density) if density else 0))


def density_variants(candidate):
    """Offer small world-space density offsets; normal shape/flow scoring wins."""
    yield candidate
    points, faces, boundary = candidate
    interior = sorted(set(range(len(points)))-boundary.keys())
    if not interior:
        return
    rim = points[sorted(boundary, key=boundary.get)]
    steps = np.linalg.norm(np.roll(rim, -1, axis=0)-rim, axis=1)
    weights = 1/np.maximum((steps+np.roll(steps, 1))*.5, 1e-12)
    offset = np.average(rim, axis=0, weights=weights)-rim.mean(axis=0)
    if np.linalg.norm(offset) <= np.median(steps)*1e-6:
        return
    for fraction in (.12, .25):
        shifted = points.copy()
        distances = np.linalg.norm(points[interior, None]-rim, axis=2).min(axis=1)
        influence = np.clip(distances/np.median(steps), 0, 1)
        shifted[interior] += fraction*influence[:, None]*offset
        yield shifted, faces, boundary


def irregular_patch(points, uv, direction, eps):
    """Quadrangulate a simple polygon while keeping every original edge."""
    triangles = triangulate(uv, eps)
    links = defaultdict(list)
    for i, triangle in enumerate(triangles):
        for a, b in zip(triangle, triangle[1:]+triangle[:1]):
            links[tuple(sorted((a, b)))].append(i)
    neighbors = [[] for _ in triangles]
    for edge, pair in links.items():
        if len(pair) == 2:
            a, b = pair
            neighbors[a].append((b, edge))
            neighbors[b].append((a, edge))
    # The dual of a triangulated disk with no interior vertices is a tree.
    # Splitting edges whose subtree has odd parity gives each triangle an
    # even perimeter. An odd boundary leaves exactly one triangle at the root.
    root = next(i for i, items in enumerate(neighbors) if len(items) <= 1)
    parents, order = {root: (None, None)}, [root]
    for i in order:
        for j, edge in neighbors[i]:
            if j not in parents:
                parents[j] = i, edge
                order.append(j)
    parity = np.ones(len(triangles), dtype=int)
    splits = [[] for _ in triangles]
    for i in reversed(order[1:]):
        j, edge = parents[i]
        if parity[i]:
            splits[i].append(edge)
            splits[j].append(edge)
        parity[j] ^= parity[i]

    result, faces, used, midpoints = list(points), [], set(), {}
    for i, triangle in enumerate(triangles):
        if i in used:
            continue
        if not splits[i]:
            faces.append(triangle)
            continue
        if len(splits[i]) == 1:
            edge, = splits[i]
            j = next(index for index in links[edge] if index != i)
            if splits[j] == splits[i]:
                a, b = next((a, b) for a, b in zip(triangle, triangle[1:]+triangle[:1])
                            if tuple(sorted((a, b))) == edge)
                c = next(k for k in triangle if k not in edge)
                d = next(k for k in triangles[j] if k not in edge)
                quad = (b, c, a, d)
                if np.all(direction*quad_turns(uv[list(quad)]) > eps):
                    faces.append(quad)
                    used.add(j)
                    continue
        outline = []
        for a, b in zip(triangle, triangle[1:]+triangle[:1]):
            outline.append(a)
            edge = tuple(sorted((a, b)))
            if edge in splits[i]:
                if edge not in midpoints:
                    midpoints[edge] = len(result)
                    result.append((points[a]+points[b])*.5)
                outline.append(midpoints[edge])
        center = points[list(triangle)].mean(axis=0)
        if len(outline) == 6:
            middle = len(result)
            result.append(center)
            faces.extend((outline[k], outline[k+1], middle, outline[k-1]) for k in (0, 2, 4))
        else:
            # A four-sided triangle has a straight angle at its split edge.
            # Give the inner quad a convex corner there and connect the rings.
            outside = np.asarray([result[k] for k in outline])
            scales = np.array([.50 if k < len(points) else .68 for k in outline])
            inner = list(range(len(result), len(result)+4))
            result.extend(center+scales[:, None]*(outside-center))
            faces.extend((outline[k-1], outline[k], inner[k], inner[k-1]) for k in range(4))
            faces.append(tuple(inner))
    return np.asarray(result), faces, {i: i for i in range(len(points))}


def prepare_projection(references, border, cache=None):
    paths = [path for path in references if path.isValid()]
    if not paths:
        return None
    samples = [om.MPoint(*p) for p in border[::max(1, len(border)//8)]]

    def distance(path):
        if cache is not None:
            tree = cache.get(path).tree
            return sum((om.MPoint(tree.getClosestPoint(p).point)-p).length() for p in samples)
        mesh = om.MFnMesh(path)
        return sum((mesh.getClosestPoint(p, om.MSpace.kWorld)[0]-p).length() for p in samples)

    score, path = min(((distance(p), p) for p in paths), key=lambda pair: pair[0])
    contour = np.vstack((border, border[0]))
    try:
        surface = Surface(path, [Guide(path.fullPathName(), border, contour, True)], cache)
    except ValueError:
        return None
    edge_length = np.median(np.linalg.norm(np.roll(border, -1, axis=0)-border, axis=1))
    reach = max(1.5*edge_length, score/len(samples))
    return surface, reach


def snap_interior(points, faces, boundary, references, border, prepared=None):
    interior = sorted(set(range(len(points))) - boundary.keys())
    prepared = prepared if prepared is not None else prepare_projection(references, border)
    if not interior or prepared is None:
        return points
    surface, reach = prepared
    snapped = points.copy()
    for index in interior:
        point = surface.project(points[index])
        if np.linalg.norm(point-points[index]) <= reach:
            snapped[index] = point
    for face in faces:
        a, b, c = points[list(face[:3])]
        normal = np.cross(b-a, c-a)
        polygon = snapped[list(face)]
        edges = np.roll(polygon, -1, axis=0)-polygon
        if np.any(np.cross(edges, np.roll(edges, -1, axis=0)) @ normal <= 0):
            return points
    return snapped


def divided_patches(points, uv, direction, eps, angles, axes, trailing, step):
    """Continue rows through a concave rim by joining two conforming blocks."""
    count = len(points)
    if count < 8:
        return
    corners = np.flatnonzero((angles < 0) & (angles > -2.55))
    ends = np.roll(uv, -1, axis=0)
    options = []
    for a in corners:
        for b in range(count):
            if not 3 <= (b-a) % count <= count-3:
                continue
            chord = uv[b]-uv[a]
            length = np.linalg.norm(points[b]-points[a])
            spans = max(1, round(length/step))
            if spans > 12:
                continue
            side = cross2(chord, uv-uv[a])
            other = cross2(ends-uv, uv[a]-uv)
            if np.any((side*np.roll(side, -1) < -eps**2)
                      & (other*cross2(ends-uv, uv[b]-uv) < -eps**2)):
                continue
            x, y = (uv[a]+uv[b])*.5
            crossings = (uv[:, 1] > y) != (ends[:, 1] > y)
            start, end = uv[crossings], ends[crossings]
            if np.count_nonzero(start[:, 0]+(y-start[:, 1])*(end[:, 0]-start[:, 0])
                                /(end[:, 1]-start[:, 1]) > x) % 2 == 0:
                continue
            alignment = max(abs(chord @ tangent)/max(np.linalg.norm(chord)*np.linalg.norm(tangent), 1e-12)
                            for tangent in (uv[a]-uv[a-1], uv[(a+1)%count]-uv[a]))
            for segments in (spans-1, spans, spans+1):
                if segments > 0 and (b-a) % 2 == segments % 2:
                    error = abs(length/step-segments)
                    options.append((alignment-.12*error-.025*segments, int(a), b, segments))
    for _, a, b, spans in sorted(options, reverse=True)[:12]:
        positions = [*points, *np.linspace(points[a], points[b], spans+1)[1:-1]]
        middle = list(range(count, len(positions)))
        blocks = [(a+np.arange((b-a)%count+1))%count, (b+np.arange((a-b)%count+1))%count]
        faces = []
        for ring in ([*blocks[0], *middle[::-1]], [*blocks[1], *middle]):
            border = np.asarray([positions[i] for i in ring])
            local = (border-border[0]) @ axes.T
            local_angles = boundary_angles(local, direction)
            flow = [trailing[i] if i < count else [] for i in ring]
            candidates = chain(grid_patches(border, local_angles, flow),
                               odd_grid_patches(border, local_angles, flow),
                               three_corner_patches(border, local_angles))
            best_score, best = -np.inf, None
            for candidate in candidates:
                score = patch_score(candidate, axes, direction, eps, flow)
                if score > best_score:
                    best_score, best = score, candidate
            if best is None:
                break
            verts, cells, bound = best
            mapped = {i: ring[j] for i, j in bound.items()}
            for i, point in enumerate(verts):
                if i not in mapped:
                    mapped[i] = len(positions)
                    positions.append(point)
            faces.extend(tuple(mapped[i] for i in face) for face in cells)
        else:
            yield np.asarray(positions), faces, dict(enumerate(range(count)))


def build_fill(target, edge_ids, references=(), snap=True, cache=None):
    if len(edge_ids) < 3:
        raise ValueError("Нужен простой замкнутый контур LP.")
    ring, border, centers, trailing = ordered_border(target, edge_ids)
    axes, uv, direction, eps = parameter_plane(border, centers)
    angles = boundary_angles(uv, direction)
    steps = np.linalg.norm(np.roll(border, -1, axis=0)-border, axis=1)
    step_metrics = ((steps+np.roll(steps, 1))*.5, np.mean(steps), np.median(steps))
    candidates = chain(grid_patches(border, angles, trailing), odd_grid_patches(border, angles, trailing),
                       four_side_patches(border, angles),
                       three_corner_patches(border, angles),
                       odd_three_corner_patches(border, angles),
                       divided_patches(border, uv, direction, eps, angles, axes, trailing, step_metrics[2]))
    ranked = []
    for candidate in candidates:
        candidate_score = patch_score(candidate, axes, direction, eps, trailing, step_metrics)
        if np.isfinite(candidate_score):
            ranked.append((candidate_score, candidate))
    ranked.sort(key=lambda item: item[0], reverse=True)
    # Offsets and HP projections are expensive; examine only strong complete
    # topologies, rather than multiplying every discarded candidate.
    for _, candidate in ranked[:4]:
        for variant in list(density_variants(candidate))[1:]:
            score = patch_score(variant, axes, direction, eps, trailing, step_metrics)
            if np.isfinite(score):
                ranked.append((score, variant))
    ranked.sort(key=lambda item: item[0], reverse=True)
    prepared = prepare_projection(references, border, cache) if snap else None
    result = ranked[0][1] if ranked else None
    if prepared is not None and ranked:
        projected = []
        for _, (points, faces, boundary) in ranked[:4]:
            snapped = snap_interior(points, faces, boundary, (), border, prepared=prepared)
            if snapped is points and len(points) > len(boundary):
                continue
            points = snapped
            candidate = points, faces, boundary
            score = patch_score(candidate, axes, direction, eps, trailing, step_metrics)
            if np.isfinite(score):
                surface, _ = prepared
                deviation = max((np.linalg.norm(point-surface.project(point))
                                 for i, point in enumerate(points) if i not in boundary), default=0.)
                projected.append((score-deviation/step_metrics[2], candidate))
        if projected:
            result = max(projected, key=lambda item: item[0])[1]
    if result is None:
        result = irregular_patch(border, uv, direction, eps)
        points, faces, _ = result
        projected = (points-border[0]) @ axes.T
        if any(np.any(direction*quad_turns(projected[list(face)]) <= eps) for face in faces):
            raise ValueError("Сетка складывается внутри контура LP.")
    points, faces, boundary = result
    if prepared is not None and not ranked:
        points = snap_interior(points, faces, boundary, (), border, prepared=prepared)
    bindings = {index: ring[old] for index, old in boundary.items()}
    check_stitch(target, faces, bindings)
    return FillPatch(points, faces, bindings)
