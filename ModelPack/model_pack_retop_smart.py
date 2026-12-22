"""Quad patches from the editable guides used by Retop Strokes."""

from collections import defaultdict, deque
from time import perf_counter

import numpy as np
from maya.api import OpenMaya as om

from model_pack_nonplanar_hp import world_mesh
from model_pack_retop_strokes import LPBorder, check_stitch, crossings, distances, resample, xyz


MODES = ("Strip", "Loft", "Quadrangulation")


def sample(points, count, closed=False):
    arc = distances(points)
    if arc[-1] <= 1e-10:
        raise ValueError("Штрих слишком короткий.")
    return resample(points, np.linspace(0, arc[-1], count, endpoint=not closed), arc)


def _dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def _closest_triangle_point(triangles, point):
    """Test interior plane projections and the three clamped edges."""
    a, b, c = triangles.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    n = np.cross(ab, ac)
    nn = _dot(n, n)
    cross = np.cross(n, point-a)
    u, v = _dot(ac, cross), -_dot(ab, cross)
    inside = (nn > 0) & (u >= 0) & (v >= 0) & (u+v <= nn)
    candidates = []
    if inside.any():
        scale = _dot(point-a, n)[inside] / nn[inside]
        candidates.append(point - n[inside]*scale[:, None])
    for start, edge in ((a, ab), (a, ac), (b, c-b)):
        length = _dot(edge, edge)
        t = np.divide(_dot(point-start, edge), length, out=np.zeros_like(length), where=length > 0)
        candidates.append(start + edge*np.clip(t, 0, 1)[:, None])
    candidates = np.concatenate(candidates)
    delta = candidates-point
    return candidates[_dot(delta, delta).argmin()]


class _TriangleBlocks:
    """Group nearby triangles by Morton order. Box distances bound every member."""
    size = 128
    group = 8

    def __init__(self, geometry, faces):
        mesh = om.MFnMesh(geometry)
        vertices = np.asarray(mesh.getPoints())[:, :3].copy()
        counts, ids = mesh.getTriangles()
        triangles = np.asarray(ids, dtype=np.int32).reshape(-1, 3)
        if faces is not None:
            mask = np.zeros(len(counts), dtype=bool)
            mask[faces] = True
            triangles = triangles[np.repeat(mask, np.asarray(counts))]
        centers = sum(vertices[t] for t in triangles.T) / 3
        span = np.ptp(centers, axis=0)
        cells = ((centers-centers.min(axis=0))*(1023/np.where(span > 0, span, 1))).astype(np.uint32)
        codes = np.zeros(len(cells), dtype=np.uint32)
        for axis, values in enumerate(cells.T):
            for bit in range(10):
                codes |= ((values >> bit) & 1) << (3*bit+axis)
        self.vertices = vertices
        self.ids = triangles[codes.argsort(kind="stable")]
        starts = np.arange(0, len(triangles)*3, self.group*3)
        flat = self.ids.ravel()
        self.group_low = np.column_stack([np.minimum.reduceat(col[flat], starts) for col in vertices.T])
        self.group_high = np.column_stack([np.maximum.reduceat(col[flat], starts) for col in vertices.T])

        starts = np.arange(0, len(self.group_low), self.size//self.group)
        self.low = np.minimum.reduceat(self.group_low, starts, axis=0)
        self.high = np.maximum.reduceat(self.group_high, starts, axis=0)

    def nearest(self, point):
        delta = np.maximum(np.maximum(self.low-point, point-self.high), 0)
        bounds = _dot(delta, delta)
        seed = bounds.argmin()
        start = seed*self.size
        best = _closest_triangle_point(self.vertices[self.ids[start:start+self.size]], point)
        limit = np.sum((best-point)**2)
        bounds[seed] = np.inf
        blocks = np.flatnonzero(bounds <= limit)
        # Limit peak memory even for a query at the center of a sphere.
        for offset in range(0, len(blocks), 64):
            batch = blocks[offset:offset+64]
            batch = batch[bounds[batch] <= limit]
            if not len(batch):
                continue
            count = self.size//self.group
            groups = (batch[:, None]*count + np.arange(count)).ravel()
            groups = groups[groups < len(self.group_low)]
            gap = np.maximum(np.maximum(self.group_low[groups]-point, point-self.group_high[groups]), 0)
            groups = groups[_dot(gap, gap) <= limit]
            if not len(groups):
                continue
            rows = (groups[:, None]*self.group + np.arange(self.group)).ravel()
            candidate = _closest_triangle_point(self.vertices[self.ids[rows[rows < len(self.ids)]]], point)
            distance = np.sum((candidate-point)**2)
            if distance < limit:
                best, limit = candidate, distance
        return om.MPoint(*best)


class _SurfaceSearch:
    def __init__(self, geometry, path, faces=None):
        self.native = om.MMeshIntersector()
        if faces is None:
            self.native.create(geometry, om.MMatrix())
        else:
            self.native.create(geometry, om.MMatrix(), faces)
        self.geometry = geometry
        self.faces = faces
        self.blocks = None
        box = om.MFnDagNode(path).boundingBox
        box.transformUsing(path.inclusiveMatrix())
        self.radius = (box.max-box.min).length()*.025
        self.flat = [(i, box.min[i]) for i in range(3) if box.min[i] == box.max[i]]
        count = len(faces) if faces is not None else om.MFnMesh(geometry).numPolygons
        self.large = count >= 10000
        # A few isolated misses cost less than building triangle blocks.
        self.native_budget = min(.25, max(.02, count*4e-7))

    def getClosestPoint(self, point):
        if not self.large or not self.radius:
            return self.native.getClosestPoint(point)
        if self.flat:
            # Removing a constant squared distance preserves the nearest triangle.
            point = om.MPoint(point)
            for axis, value in self.flat:
                point[axis] = value
        hit = self.native.getClosestPoint(point, self.radius)
        if hit is not None:
            return hit
        if self.blocks is None and self.native_budget > 0:
            start = perf_counter()
            hit = self.native.getClosestPoint(point)
            self.native_budget -= perf_counter()-start
            return hit
        if self.blocks is None:
            self.blocks = _TriangleBlocks(self.geometry, self.faces)
        nearest = self.blocks.nearest(np.array(xyz(point)))
        # Retain Maya's face ID, barycentric coordinates and interpolated normal.
        return self.native.getClosestPoint(nearest)


class HPIndex:
    def __init__(self, path):
        self.holder, self.geometry = world_mesh(path)
        self.tree = _SurfaceSearch(self.geometry, path)
        self.active_shell = None
        self.shell_tree = None
        self.shells = None

    def surface(self):
        return self.holder, self.tree


class HPCache:
    """Lazy world-space indices owned by the active Retop viewport."""
    def __init__(self):
        self.entries = {}

    def clear(self):
        for _, _, _, callbacks in self.entries.values():
            for callback in callbacks:
                try:
                    om.MMessage.removeCallback(callback)
                except RuntimeError:
                    pass
        self.entries.clear()

    def get(self, path):
        key = path.fullPathName()
        matrix = tuple(path.inclusiveMatrix())
        entry = self.entries.get(key)
        if entry and (not entry[0].isValid() or entry[0] != path):
            self.clear()
            entry = None
        if entry is None:
            callbacks = []
            entry = [om.MDagPath(path), matrix, None, callbacks]

            def dirty(*_):
                entry[2] = None

            def changed(message, *_):
                if message & (om.MNodeMessage.kAttributeSet | om.MNodeMessage.kConnectionMade |
                              om.MNodeMessage.kConnectionBroken):
                    dirty()

            self.entries[key] = entry
            try:
                callbacks.append(om.MNodeMessage.addNodeDirtyCallback(path.node(), dirty))
                callbacks.append(om.MNodeMessage.addAttributeChangedCallback(path.node(), changed))
            except Exception:
                self.clear()
                raise
        if entry[2] is None or entry[1] != matrix:
            entry[2] = HPIndex(path)
            entry[1] = matrix
        return entry[2]


class Surface:
    """Keep queries on the HP shell supporting the guides, in world space."""

    def __init__(self, path, guides, cache=None):
        index = cache.get(path) if cache is not None else HPIndex(path)
        self.holder, self.tree = index.surface()
        geometry = index.geometry
        if index.shells is None:
            index.shells = om.MFnMesh(geometry).getMeshShellsIds(om.MFn.kMeshPolygonComponent)
        count, shell_ids = index.shells
        if not count:
            raise ValueError("Поверхность HP не содержит полигонов.")
        if count == 1:
            return
        shells = {shell_ids[self.hit(point).face] for guide in guides
                  for point in guide.points[np.linspace(0, len(guide.points)-1, 9, dtype=int)]}
        if len(shells) != 1:
            raise ValueError("Обведите участок на одной связной поверхности HP.")
        shell = shells.pop()
        # A shell restriction must never modify the shared full index.
        if index.active_shell != shell:
            faces = np.flatnonzero(np.asarray(shell_ids) == shell).tolist()
            index.shell_tree = _SurfaceSearch(geometry, path, faces)
            index.active_shell = shell
        self.tree = index.shell_tree

    def hit(self, point):
        return self.tree.getClosestPoint(om.MPoint(*point))

    def normal(self, point):
        return np.asarray(xyz(self.hit(point).normal))

    def project(self, point):
        return np.asarray(xyz(self.hit(point).point))


def grid_faces(rows, columns, closed=False):
    return [(v*columns+u, v*columns+(u+1) % columns,
             (v+1)*columns+(u+1) % columns, (v+1)*columns+u)
            for v in range(rows-1) for u in range(columns if closed else columns-1)]


def strip(points, closed, u, v, width, surface):
    centers = sample(points, max(3, u) if closed else u+1, closed)
    tangents = (np.roll(centers, -1, axis=0) - np.roll(centers, 1, axis=0) if closed
                else np.gradient(centers, axis=0))
    sides = np.cross([surface.normal(point) for point in centers], tangents)
    lengths = np.linalg.norm(sides, axis=1)
    if np.any(lengths <= 1e-10):
        raise ValueError("Упростите резкие развороты центрального штриха.")
    offsets = np.linspace(-width, width, v+1) * distances(points)[-1] / 200
    rows = centers + offsets[:, None, None] * (sides / lengths[:, None])
    return rows.reshape(-1, 3), grid_faces(v+1, len(centers), closed)


def align(profile, reference, closed):
    directions = (profile, profile[::-1])
    candidates = (np.roll(row, shift, axis=0) for row in directions
                  for shift in range(len(row) if closed else 1))
    return min(candidates, key=lambda row: np.sum((row-reference)**2))


def loft(guides, u, v):
    closed = guides[0].closed
    if any(guide.closed != closed for guide in guides):
        raise ValueError("Для Loft используйте либо открытые, либо замкнутые штрихи.")
    columns = max(3, u) if closed else u+1
    profiles = [sample(guide.points, columns, closed) for guide in guides]
    # Find neighboring profiles independently of drawing order and direction.
    order = [profiles.pop(0)]
    while profiles:
        ends = order[0], order[-1]
        candidates = ((np.sum((row-ends[end])**2), i, end, row)
                      for i, profile in enumerate(profiles) for end in (0, 1)
                      for row in (align(profile, ends[end], closed),))
        _, index, side, row = min(candidates, key=lambda item: item[:3])
        order.insert(len(order) if side else 0, row)
        profiles.pop(index)
    gaps = np.linalg.norm(np.diff(order, axis=0), axis=2).mean(axis=1)
    if np.any(gaps <= 1e-10):
        raise ValueError("Разведите совпадающие профили Loft.")
    # Interpolate corresponding U samples across the profiles. Centripetal
    # knots limit overshoot where two strokes are much closer than the rest.
    profiles = np.asarray(order)
    knots = np.r_[0., np.cumsum(np.sqrt(gaps))]
    tangents = np.gradient(profiles, knots, axis=0)
    t = np.linspace(0, 1, 25)[:-1, None, None]
    curve = []
    for i, span in enumerate(np.diff(knots)):
        a, b = profiles[i:i+2]
        da, db = tangents[i:i+2] * span
        curve.append((1-t)*a + t*b + t*(1-t)*((1-t)*(da-b+a) + t*(b-a-db)))
    dense = np.concatenate((*curve, profiles[-1:]))
    # Share the V parameter across columns so each row is continuous and
    # evenly spaced by mean arc length, irrespective of the guide positions.
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=2).mean(axis=1))]
    rows = resample(dense.reshape(len(dense), -1), np.linspace(0, arc[-1], v+1), arc)
    return rows.reshape(-1, 3), grid_faces(v+1, columns, closed)


def lp_closure(border, guides, positions, adjacency, tolerance):
    ends = {node: point for node, point in enumerate(positions) if len(adjacency[node]) == 1}
    matches = {}
    ids = list(border.neighbors)
    if not ids:
        return None
    rim = np.asarray([xyz(border.points[i]) for i in ids])
    for node, point in ends.items():
        attached = [anchor for guide in guides for sample, anchor in zip(guide.points[[0, -1]], guide.anchors)
                    if anchor is not None and np.linalg.norm(sample-point) <= tolerance]
        if attached:
            anchor = attached[0]
            border.resolve(anchor, point)
            matches[node] = anchor.vertex
            continue
        gaps = np.linalg.norm(rim-point, axis=1)
        nearest = np.argmin(gaps)
        if gaps[nearest] <= tolerance:
            matches[node] = ids[nearest]
    if len(matches) != 2 or len(set(matches.values())) != 2:
        return None
    a, b = matches
    start, end = matches[a], matches[b]
    paths = []
    for first in border.neighbors[start]:
        chain = [start, first]
        while chain[-1] != end and len(chain) <= len(ids):
            options = [i for i in border.neighbors[chain[-1]] if i != chain[-2]]
            if len(options) != 1 or options[0] == start:
                break
            chain.append(options[0])
        if chain[-1] == end:
            points = np.asarray([xyz(border.points[i]) for i in chain])
            paths.append((distances(points)[-1], chain, points))
    if not paths:
        return None
    _, chain, points = min(paths, key=lambda path: path[0])
    return a, b, points, chain


def side_corner(points):
    """Find a distinct turn that can serve as the junction of two sides."""
    if len(points) < 3:
        return None
    chord = points[-1] - points[0]
    segments = np.diff(points, axis=0)
    lengths = np.linalg.norm(segments, axis=1)
    offsets = points[1:-1] - points[0]
    gaps = np.linalg.norm(np.cross(offsets, chord), axis=1) / max(np.linalg.norm(chord), 1e-12)
    cosine = np.einsum("ij,ij->i", segments[:-1], segments[1:]) / np.maximum(
        lengths[:-1] * lengths[1:], 1e-24)
    scores = np.where((cosine < .8) & (gaps > .06 * lengths.sum()), gaps * (1 - cosine), 0.)
    best = int(np.argmax(scores))
    return best + 1 if scores[best] > 0 else None


def stroke_contour(guides, border=None):
    """Return the sides of a single loop, trimming stroke tails at junctions."""
    if len(guides) == 1 and guides[0].closed:
        return [guides[0].points], ()
    error = "Замкните один контур штрихами или доведите оба конца до открытых вершин LP."
    if not guides or any(guide.closed or guide.source != guides[0].source for guide in guides):
        raise ValueError(error)
    paths = [guide.points for guide in guides]
    arcs = [distances(points) for points in paths]
    tolerance = max(1e-8, np.linalg.norm(np.ptp(np.concatenate(paths), axis=0)) * .0035)
    positions = []

    def junction(point):
        for i, other in enumerate(positions):
            if np.linalg.norm(point-other) <= tolerance:
                return i
        positions.append(point)
        return len(positions)-1

    hits = [[(0., junction(points[0])), (arc[-1], junction(points[-1]))]
            for points, arc in zip(paths, arcs)]
    for i, points in enumerate(paths):
        for j, other in enumerate(paths[:i]):
            for s, t, point in crossings(points, other, tolerance):
                node = junction(point)
                hits[i].append((s, node))
                hits[j].append((t, node))

    edges, adjacency = [], defaultdict(set)
    for points, arc, cuts in zip(paths, arcs, hits):
        # A crossing near a stroke endpoint can reuse the same junction.
        ordered = []
        for phase, node in sorted(cuts):
            if not ordered or node != ordered[-1][1]:
                ordered.append((phase, node))
        for (start, a), (end, b) in zip(ordered, ordered[1:]):
            if end-start <= tolerance:
                continue
            side = np.vstack((positions[a], points[(arc > start) & (arc < end)], positions[b]))
            edge = len(edges)
            edges.append((a, b, side))
            adjacency[a].add(edge)
            adjacency[b].add(edge)

    seam_edge, seam = None, None
    closure = lp_closure(border, guides, positions, adjacency, tolerance) if border is not None else None
    if closure is not None:
        a, b, points, seam = closure
        seam_edge = len(edges)
        edges.append((a, b, points))
        adjacency[a].add(seam_edge)
        adjacency[b].add(seam_edge)
    tails = deque(node for node, links in adjacency.items() if len(links) == 1)
    while tails:
        node = tails.popleft()
        if not adjacency[node]:
            continue
        edge = adjacency[node].pop()
        a, b, _ = edges[edge]
        other = b if a == node else a
        adjacency[other].remove(edge)
        if len(adjacency[other]) == 1:
            tails.append(other)
    contour = {edge for links in adjacency.values() for edge in links}
    if not contour:
        raise ValueError(error)
    ambiguous = "Оставьте один замкнутый контур без пересекающихся петель."
    if any(len(links) > 2 for links in adjacency.values()):
        raise ValueError(ambiguous)
    edge = seam_edge if seam_edge in contour else min(contour)
    start = node = edges[edge][0]
    sides = []
    while edge in contour:
        a, b, side = edges[edge]
        sides.append(side if a == node else side[::-1])
        node = b if a == node else a
        contour.remove(edge)
        edge, = adjacency[node] - {edge}
    if node != start or contour:
        raise ValueError(ambiguous)
    if seam_edge is None or edge != seam_edge:
        return sides, ()
    if len(sides) in (2, 3):
        corner = side_corner(sides[0])
        free = sides[1:]
        if corner is not None and len(free) == 1:
            turn = side_corner(free[0])
            if turn is not None:
                free = [free[0][:turn+1], free[0][turn:]]
        if corner is not None and len(free) == 2:
            return [sides[0][:corner+1], sides[0][corner:], *free], (seam[:corner+1], seam[corner:])
    return sides, (seam,)


def quad_outline(guides, target):
    try:
        return stroke_contour(guides)
    except ValueError:
        if target is None:
            raise
    return stroke_contour(guides, LPBorder(target))


def cross2(a, b):
    return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]


def contour_corners(outline):
    """Simplify a closed loop while retaining turns and the original sample indices."""
    end = int(np.argmax(np.linalg.norm(outline-outline[0], axis=1)))
    tolerance = np.linalg.norm(np.ptp(outline, axis=0)) * .012
    corners = {0, end}
    spans = [(0, end), (end, len(outline)-1)]
    while spans:
        a, b = spans.pop()
        if b-a < 2:
            continue
        chord = outline[b]-outline[a]
        offsets = outline[a+1:b]-outline[a]
        phase = np.clip(offsets @ chord / max(chord @ chord, 1e-30), 0, 1)
        gaps = np.linalg.norm(offsets - phase[:, None]*chord, axis=1)
        k = int(np.argmax(gaps))
        if gaps[k] > tolerance:
            mid = a+1+k
            corners.add(mid)
            spans.extend(((a, mid), (mid, b)))
    # The start of a freehand guide often lies in the middle of a side.
    ring = sorted(corners)
    return [b for a, b, c in zip(ring[-1:]+ring[:-1], ring, ring[1:]+ring[:1])
            if abs(cross2(outline[b]-outline[a], outline[c]-outline[b])) > tolerance**2]


def coons(boundaries, u, v, *, fixed_boundary=False):
    bottom, right, top, left = boundaries
    s = np.linspace(0, 1, u+1)[None, :, None]
    t = np.linspace(0, 1, v+1)[:, None, None]
    a, b, c, d = bottom, top[::-1], left[::-1], right
    if not fixed_boundary:
        a, b = sample(a, u+1), sample(b, u+1)
        c, d = sample(c, v+1), sample(d, v+1)
    bilinear = (1-t)*((1-s)*a[0]+s*a[-1]) + t*((1-s)*b[0]+s*b[-1])
    return ((1-t)*a + t*b + (1-s)*c[:, None] + s*d[:, None] - bilinear).reshape(-1, 3)


def triangulate(outline, epsilon):
    """Clip ears in the contour's parameter plane, including concave outlines."""
    area = cross2(outline, np.roll(outline, -1, axis=0)).sum()
    direction = np.sign(area)
    ring = list(range(len(outline)))
    triangles = []
    while len(ring) > 3:
        for i, b in enumerate(ring):
            a, c = ring[i-1], ring[(i+1) % len(ring)]
            p, q, r = outline[[a, b, c]]
            if direction * cross2(q-p, r-p) <= epsilon:
                continue
            remaining = outline[[j for j in ring if j not in (a, b, c)]]
            inside = np.minimum.reduce([direction * cross2(y-x, remaining-x)
                                        for x, y in ((p, q), (q, r), (r, p))])
            if np.all(inside < -epsilon):
                triangles.append((a, b, c))
                ring.pop(i)
                break
        else:
            raise ValueError("Поправьте контур: его стороны пересекаются или сходятся в одну линию.")
    return triangles + [tuple(ring)]


def contour_patch(sides, u, v, *, seams=()):
    points = np.concatenate([*(side[:-1] for side in sides), sides[-1][-1:]])
    centered = points-points.mean(axis=0)
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    outline = centered @ axes[:2].T
    if seams and len(sides) != 4:
        seam_end = len(sides[0])-1
        corners = [i for i in contour_corners(outline) if i > seam_end]
        if len(corners) != 2:
            raise ValueError("Обозначьте три свободные стороны или две, если край LP образует угол.")
        cuts = [0, seam_end, *corners, len(points)-1]
        sides = [points[a:b+1] for a, b in zip(cuts, cuts[1:])]
    elif len(sides) in (3, 4):
        cuts = np.r_[0, np.cumsum([len(side)-1 for side in sides])]
    else:
        corners = contour_corners(outline)
        if len(corners) < 3:
            raise ValueError("Нарисуйте контур, который охватывает участок поверхности.")
        points = np.concatenate((points[corners[0]:-1], points[:corners[0]+1]))
        cuts = [i-corners[0] for i in corners] + [len(points)-1]
        sides = [points[a:b+1] for a, b in zip(cuts, cuts[1:])]
    planar = (points-points[0]) @ axes[:2].T
    size = np.linalg.norm(np.ptp(planar, axis=0))
    eps = size**2 * 1e-10
    # Reject crossings before the fill. The contour sampling cap bounds the pair check.
    ring = sample(planar, min(256, len(planar)-1), True)
    a, b = ring, np.roll(ring, -1, axis=0)
    ab = b-a
    first = cross2(ab[:, None], a[None, :] - a[:, None])
    second = cross2(ab[:, None], b[None, :] - a[:, None])
    opposite = ((first > eps) & (second < -eps)) | ((first < -eps) & (second > eps))
    if np.any(opposite & opposite.T):
        raise ValueError("Уберите самопересечение контура.")
    if len(sides) == 4:
        if seams:
            counts = [len(seam)-1 for seam in seams]
            u = counts[0]
            if len(seams) == 2:
                v = counts[1]
            boundaries = [side if i < len(seams) else sample(side, count+1)
                          for i, (side, count) in enumerate(zip(sides, (u, v, u, v)))]
            boundaries[-1][-1] = boundaries[0][0]
            boundaries[len(seams)][0] = boundaries[len(seams)-1][-1]
            grid = coons(boundaries, u, v, fixed_boundary=True)
            grid[:u+1] = boundaries[0]
            if len(seams) == 2:
                grid[u::u+1] = boundaries[1]
        else:
            grid = coons(sides, u, v)
        faces = grid_faces(v+1, u+1)
        xy = grid[np.asarray(faces)] @ axes[:2].T
        edges = np.roll(xy, -1, axis=1)-xy
        turns = cross2(edges, np.roll(edges, -1, axis=1))
        if np.all(turns > eps) or np.all(turns < -eps):
            return grid, faces
        if seams:
            raise ValueError("Сетка вдоль края LP складывается. Поправьте свободные стороны.")

    # Split each ear into three quads using shared edge midpoints. Sample the
    # outline more densely along the two parameter axes as U and V increase.
    extent = np.maximum(np.ptp(planar, axis=0), 1e-10)
    outline_points, midpoints = [], {}
    for start, end, side in zip(cuts, cuts[1:], sides):
        delta = (planar[end]-planar[start]) / extent
        steps = max(1, round(np.linalg.norm(delta * (u, v)) / 2))
        edge = sample(side, 2*steps+1)
        begin = len(outline_points)
        outline_points.extend(edge[:-1:2])
        midpoints.update(((begin+i, begin+i+1), point) for i, point in enumerate(edge[1::2]))
    count = len(outline_points)
    midpoints[(0, count-1)] = midpoints.pop((count-1, count))
    points = outline_points[:]
    mapped, faces = {}, []
    for triangle in triangulate((np.asarray(outline_points)-points[0]) @ axes[:2].T, eps):
        center = len(points)
        points.append(np.mean([points[i] for i in triangle], axis=0))
        for a, b in zip(triangle, triangle[1:]+triangle[:1]):
            key = tuple(sorted((a, b)))
            if key not in mapped:
                mapped[key] = len(points)
                points.append(midpoints.get(key, (points[a]+points[b])*.5))
        for a, b, c in zip(triangle[-1:]+triangle[:-1], triangle, triangle[1:]+triangle[:1]):
            faces.append((b, mapped[tuple(sorted((b, c)))], center, mapped[tuple(sorted((a, b)))]))
    return np.asarray(points), faces


def boundary_edges(faces):
    edges = defaultdict(list)
    for face in faces:
        for a, b in zip(face, face[1:]+face[:1]):
            edges[frozenset((a, b))].append((a, b))
    return [pairs[0] for pairs in edges.values() if len(pairs) == 1]


def stitch(target, points, faces):
    border = LPBorder(target)
    if not border.edges:
        return faces, {}
    ids = list(border.neighbors)
    positions = np.asarray([xyz(border.points[i]) for i in ids])
    edges = boundary_edges(faces)
    shortest = defaultdict(lambda: float("inf"))
    for a, b in edges:
        length = np.linalg.norm(points[a]-points[b])
        for i in (a, b):
            shortest[i] = min(shortest[i], length)
    nearby = {}
    for i, length in shortest.items():
        delta = np.sum((positions-points[i])**2, axis=1)
        nearest = int(np.argmin(delta))
        if delta[nearest] <= (length*.15)**2:
            nearby[i] = ids[nearest]
    bindings, winding = {}, set()
    for a, b in edges:
        if a not in nearby or b not in nearby:
            continue
        lp = border.edges.get(frozenset((nearby[a], nearby[b])))
        if lp:
            bindings.update({a: nearby[a], b: nearby[b]})
            winding.add((nearby[a], nearby[b]) == lp[:2])
    if len(set(bindings.values())) != len(bindings) or len(winding) > 1:
        raise ValueError("Край новой сетки не согласуется с направлением или плотностью края LP.")
    if False in winding:
        faces = [face[::-1] for face in faces]
    if bindings:
        check_stitch(target, faces, bindings)
        bound = set(bindings.values())
        adjacent_faces = {face for a, b, face in border.edges.values() if a in bound and b in bound}
        existing = {frozenset(border.mesh.getPolygonVertices(face)) for face in adjacent_faces}
        if any(frozenset(bindings[i] for i in face) in existing
               for face in faces if all(i in bindings for i in face)):
            raise ValueError("Новая грань совпадает с существующей гранью LP.")
        for index, vertex in bindings.items():
            points[index] = xyz(border.points[vertex])
    return faces, bindings


def build(mode, guides, references, u, v, width, target=None, cache=None):
    if not guides:
        raise ValueError("Нарисуйте штрих на HP.")
    if mode == "Loft" and len(guides) < 2:
        raise ValueError("Нарисуйте минимум два параллельных штриха для Loft.")
    if mode == "Strip" and len(guides) != 1:
        raise ValueError("Для Strip нужен один центральный штрих.")
    guide = guides[0]
    path = next((p for p in references if p.isValid() and p.fullPathName() == guide.source), None)
    if path is None or any(other.source != guide.source for other in guides):
        raise ValueError("Штрихи должны лежать на одном меше HP.")
    surface = Surface(path, guides, cache)
    seams = ()
    binding = {}
    if mode == "Strip":
        points, faces = strip(guide.points, guide.closed, u, v, width, surface)
    elif mode == "Loft":
        points, faces = loft(guides, u, v)
    else:
        sides, seams = quad_outline(guides, target)
        points, faces = contour_patch(sides, u, v, seams=seams)
        if seams:
            binding = dict(enumerate(seams[0]))
            if len(seams) == 2:
                u = len(seams[0])-1
                binding.update((u + row*(u+1), vertex) for row, vertex in enumerate(seams[1]))
    points = np.asarray([point if i in binding else surface.project(point)
                         for i, point in enumerate(points)])
    polygons = points[np.asarray(faces)]
    a, b, c, d = polygons.transpose(1, 0, 2)
    first = np.cross(b-a, c-a)
    second = np.cross(c-a, d-a)
    normal = np.asarray([surface.normal(point) for point in polygons.mean(axis=1)])
    areas = np.einsum("ij,ij->i", first+second, normal)
    eps = np.linalg.norm(np.ptp(points, axis=0))**2 * 1e-12
    if (np.any(np.abs(areas) <= eps) or (np.any(areas > 0) and np.any(areas < 0))
            or np.any(np.einsum("ij,ij->i", first, second) < -eps**2)):
        raise ValueError("Сетка складывается на HP. Поправьте штрихи, ширину или плотность.")
    if areas[0] < 0:
        faces = [face[::-1] for face in faces]
    if seams:
        border = LPBorder(target)
        directions = ((binding[a], binding[b]) for a, b in boundary_edges(faces)
                      if a in binding and b in binding)
        if any(border.edges.get(frozenset(direction), ())[:2] != direction for direction in directions):
            raise ValueError("Контур должен примыкать к краю LP со свободной стороны.")
        check_stitch(target, faces, binding)
        return points, faces, binding
    faces, bindings = stitch(target, points, faces) if target is not None else (faces, {})
    return points, faces, bindings
