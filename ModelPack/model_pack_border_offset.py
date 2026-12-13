"""Constant-width offset or extrude of open mesh borders (Clone Slide, Offset).

Positive amounts grow the new rim in the surface, perpendicular to the border
and to the face normals; negative amounts extrude along the normals, or against
them (into the object) when inward. keep_radius moves each rounded corner
rigidly with its two straight neighbours instead of offsetting it. Corners
keep the width with mitres; where a concave corner collapses, its vertices are
spread evenly along the two offset lines instead of crossing.
"""
import math
import numpy as np
from maya import cmds
from maya.api import OpenMaya as om

SPREAD = .3
PINCH = .3  # a rim edge shorter than this share of its source edge counts as collapsed


def _unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.divide(v, n, out=np.zeros_like(v), where=n > 1e-12)


def border_selection():
    """Return (shape, edges) if the selection is only open border edges of one mesh, else None."""
    selection = om.MGlobal.getActiveSelectionList()
    found = {}
    for index in range(selection.length()):
        try:
            path, component = selection.getComponent(index)
        except RuntimeError:
            return None
        if component.isNull() or not component.hasFn(om.MFn.kMeshEdgeComponent):
            return None
        if path.node().hasFn(om.MFn.kTransform):
            path.extendToShape()
        found.setdefault(path.fullPathName(), set()).update(om.MFnSingleIndexedComponent(component).getElements())
    if len(found) != 1:
        return None
    shape, edges = next(iter(found.items()))
    iterator = om.MItMeshEdge(om.MSelectionList().add(shape).getDagPath(0))
    for edge in edges:
        iterator.setIndex(edge)
        if not iterator.onBoundary():
            return None
    return shape, sorted(edges)


def chains(fn, edges):
    """Split border edges into ordered vertex chains: [(vertices, closed, faces per edge)]."""
    links = {}
    for edge in edges:
        a, b = fn.getEdgeVertices(edge)
        links.setdefault(a, []).append((b, edge))
        links.setdefault(b, []).append((a, edge))
    if any(len(v) > 2 for v in links.values()):
        raise ValueError('Выделите края без разветвлений.')
    iterator = om.MItMeshEdge(fn.dagPath())
    face_of = {}
    for edge in edges:
        iterator.setIndex(edge)
        face_of[edge] = iterator.getConnectedFaces()[0]
    result, used = [], set()
    starts = [v for v, n in links.items() if len(n) == 1] + sorted(links)
    for start in starts:
        if start in used:
            continue
        ring, faces, vertex, previous = [start], [], start, None
        used.add(start)
        while True:
            step = next(((v, e) for v, e in links[vertex] if e != previous), None)
            if step is None:
                break
            vertex, previous = step
            faces.append(face_of[previous])
            if vertex == start:
                break
            ring.append(vertex)
            used.add(vertex)
        result.append((ring, vertex == start and len(ring) > 2, faces))
    return result


def _winding(loop, u, v):
    """+1 if the face runs u->v (its inside on the left of u->v), else -1.

    A face with holes lists each loop in turn, so a wrap means u, v are its two ends.
    """
    i, j = loop.index(u), loop.index(v)
    return 1 if j == i + 1 or (abs(i - j) > 1 and i > j) else -1


def rim(points, normals, sides, closed, width, mode='surface', spread=SPREAD, keep_radius=False):
    """New rim positions for one chain.

    points: chain vertices (k, 3); normals/sides: face normal and _winding of each chain edge.
    Surface mode offsets every edge line by the width and meets neighbours at
    their intersection; edges whose offset reverses are dropped, and the
    vertices of a dropped stretch are spread around the new corner.
    """
    P = np.asarray(points, float)
    k = len(P)
    m = k if closed else k - 1
    a = np.arange(m)
    b = (a + 1) % k
    tangent = _unit(P[b] - P[a])
    N = _unit(np.asarray(normals, float))
    if mode in ('normal', 'inward'):
        Q = P.copy()
        for i in range(k):
            adjacent = [e for e in ((i - 1) % m if closed or i else None, i if i < m else None) if e is not None]
            Q[i] = P[i] + _unit(N[adjacent].sum(axis=0)) * width * (-1 if mode == 'inward' else 1)
        return Q
    out = _unit(np.cross(tangent, N)) * np.asarray(sides, float)[:, None]
    start, end = P[a] + out * width, P[b] + out * width  # each edge's own offset segment

    def meet(e1, e2):
        corner = _closest(start[e1], tangent[e1], start[e2], tangent[e2])
        return (end[e1] + start[e2]) * .5 if corner is None else corner

    alive = list(range(m))
    while True:
        n = len(alive)
        if n < (3 if closed else 1):
            raise ValueError('Отступ шире отверстия.')
        S = {e: meet(alive[i - 1], e) if closed or i else start[e] for i, e in enumerate(alive)}
        E = {e: meet(e, alive[(i + 1) % n]) if closed or i < n - 1 else end[e] for i, e in enumerate(alive)}
        dead = {e for e in alive if (E[e] - S[e]) @ tangent[e] <= 0}
        if not dead:
            break
        if not closed and dead & {0, m - 1}:
            raise ValueError('Отступ шире края.')
        alive = [e for e in alive if e not in dead]
    Q = P.copy()
    if not closed:
        Q[0], Q[-1] = S[0], E[m - 1]
    n = len(alive)
    for i in range(n if closed else n - 1):
        e1, e2 = alive[i], alive[(i + 1) % n]
        group = [(v % k) for v in range(e1 + 1, e1 + 1 + (e2 - e1 - 1) % m + 1)]
        corner = E[e1]
        if len(group) > 1:
            Q[group] = corner  # a collapsed stretch: _even spreads it below
            continue
        # cap the spike of a very sharp convex corner at 4x the width
        reach = corner - P[group[0]]
        size = np.linalg.norm(reach)
        Q[group[0]] = corner if size <= 4 * width else P[group[0]] + reach * (4 * width / size)
    Q = _even(P, Q, closed, spread * width)
    if keep_radius:
        for first, last in _arcs(P, closed):
            e1, e2 = (first - 1) % m, last % m  # the straight edges either side of the arc
            corner = _closest(P[e1], tangent[e1], P[(e2 + 1) % k], tangent[e2])
            moved = _closest(start[e1], tangent[e1], end[e2], tangent[e2])
            if corner is not None and moved is not None:
                ids = [v % k for v in range(first, last + 1)]
                Q[ids] = P[ids] + (moved - corner)
    # a rim wider than the opening overruns its opposite side
    if _nearest(P[a], P[b], Q).min() < width * .95:
        raise ValueError('Отступ шире отверстия.')
    return Q


def _arcs(P, closed, limit=math.radians(55)):
    """Rounded corners as vertex runs (first, last) between two straight edges; last may exceed k.

    An edge is straight when it is 1.35x longer than a neighbour or continues a
    collinear side; an arc is 2+ vertices turning gently between straight edges.
    """
    k = len(P)
    m = k if closed else k - 1
    L = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)[:m]
    edges = _unit(np.roll(P, -1, 0) - P)
    turn = np.full(k, math.pi)  # ends of an open chain never belong to an arc
    for i in range(0 if closed else 1, k if closed else k - 1):
        turn[i] = math.acos(np.clip(edges[i - 1] @ edges[i], -1., 1.))
    flat = turn < math.radians(.5)
    straight = np.zeros(m, bool)
    for e in range(m):
        near = [L[n % m] for n in (e - 1, e + 1) if closed or 0 <= n < m]
        straight[e] = bool(near) and L[e] >= 1.35 * min(near) or flat[e] or flat[(e + 1) % k]
    runs = []
    ids = np.flatnonzero(straight)
    for a, b in zip(ids, list(ids[1:]) + ([ids[0] + m] if closed and len(ids) else [])):
        first, last = a + 1, b  # vertices between straight edge a and straight edge b
        if last - first >= 1 and all(math.radians(.5) < turn[v % k] < limit for v in range(first, last + 1)):
            runs.append((int(first), int(last)))
    return runs


def _even(P, Q, closed, spread):
    """Spread runs of collapsed rim edges along the rim, about spread apart (ExtrudeX-like)."""
    k = len(P)
    m = k if closed else k - 1
    nxt = (np.arange(m) + 1) % k
    short = np.linalg.norm(Q[nxt] - Q[:m], axis=1) < PINCH * np.linalg.norm(P[nxt] - P[:m], axis=1)
    if short.all() or not short.any():
        return Q
    first = int(np.flatnonzero(~short)[0]) if closed else 0
    edges = [(first + j) % m for j in range(m)] if closed else list(range(m))
    runs = []
    for j, e in enumerate(edges):
        if short[e]:
            if runs and runs[-1][1] == j - 1:
                runs[-1][1] = j
            else:
                runs.append([j, j])
    def vertex(j):  # vertex at the start of edge position j
        return edges[j] if j < m else (edges[m - 1] + 1) % k

    for lo, hi in runs:  # edge positions; the run's vertices are vertex(lo)..vertex(hi + 1)
        left, right = lo, hi + 1  # anchors; grow them until the corner has room to spread
        while True:
            ids = [vertex(j) for j in range(left, right + 1)]
            if np.linalg.norm(np.diff(Q[ids], axis=0), axis=1).sum() >= spread * (len(ids) - 1) or (left == 0 and right == m):
                break
            left, right = max(left - 1, 0), min(right + 1, m)
        X = Q[ids]
        arc = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))))
        total = arc[-1]
        if total <= 1e-12 or len(ids) < 3:
            continue
        centre = (arc[lo - left] + arc[hi + 1 - left]) * .5
        half = min(spread * (len(ids) - 1) * .5, total * .5)
        centre = min(max(centre, half), total - half)
        keep = np.concatenate(([True], np.diff(arc) > 1e-12))
        targets = centre - half + 2 * half * np.arange(1, len(ids) - 1) / (len(ids) - 1)
        Q[ids[1:-1]] = np.stack([np.interp(targets, arc[keep], X[keep, c]) for c in range(3)], axis=1)
    return Q


def _nearest(A, B, Q):
    """Distance of each point of Q to the nearest segment A[i]-B[i]."""
    AB = B - A
    t = np.clip(np.einsum('qmj,mj->qm', Q[:, None] - A, AB) / np.maximum(np.einsum('ij,ij->i', AB, AB), 1e-24), 0, 1)
    return np.linalg.norm(Q[:, None] - (A + t[..., None] * AB), axis=2).min(axis=1)


def _closest(p, u, q, v):
    """Middle of the closest points of lines p+su and q+tv, or None if parallel."""
    w = p - q
    a, b, c, d, e = u @ u, u @ v, v @ v, u @ w, v @ w
    det = a * c - b * b
    if det < 1e-8 * a * c:
        return None
    s, t = (b * e - c * d) / det, (a * e - b * d) / det
    return (p + s * u + q + t * v) * .5


def _mesh(shape):
    path = om.MSelectionList().add(shape).getDagPath(0)
    if path.node().hasFn(om.MFn.kTransform):
        path.extendToShape()
    return om.MFnMesh(path)


class BorderSession:
    """Preview on a duplicate; commit is one native extrude plus moves, one undo step."""

    def __init__(self, shape, edges, label):
        fn = _mesh(shape)
        self.shape, self.edges, self.label = fn.dagPath().fullPathName(), list(edges), label
        if fn.dagPath().isInstanced() or cmds.referenceQuery(self.shape, isNodeReferenced=True):
            raise ValueError(label + ': нужен локальный меш без экземпляров.')
        points = fn.getPoints()
        self.chains = []
        for ring, closed, faces in chains(fn, self.edges):
            normals = [tuple(fn.getPolygonNormal(f)) for f in faces]
            pairs = zip(ring, ring[1:] + ring[:1])
            sides = [_winding(list(fn.getPolygonVertices(f)), u, v) for f, (u, v) in zip(faces, pairs)]
            self.chains.append((ring, closed, [tuple(points[v])[:3] for v in ring], normals, sides))
        border = [om.MPoint(p) for *_, pts, _n, _c in self.chains for p in pts]
        self.scale = max((p - border[0]).length() for p in border) or 1.
        # Offset panel facade: the face-inset options do not apply to borders.
        self.maximum, self.radius_available, self.radius, self.inward = self.scale * 100, True, False, False
        self.amount = 0.
        self.closed = False
        self.visible = cmds.getAttr(self.shape + '.visibility')
        self.selection = om.MGlobal.getActiveSelectionList()
        self.preview = None

    def configure(self, preserve=True, max_angle=95., variation=0., subdivisions=0, radius=False, inward=False):
        self.radius, self.inward = bool(radius), bool(inward)

    @property
    def effective_amount(self):
        return self.amount

    def positions(self, amount):
        mode = 'surface' if amount >= 0 else 'inward' if self.inward else 'normal'
        return {v: q for ring, closed, pts, normals, sides in self.chains
                for v, q in zip(ring, rim(pts, normals, sides, closed, abs(amount), mode, keep_radius=self.radius))}

    def _extrude(self, shape, history):
        """Extrude with zero offset, soft except a hard seam; return {old border vertex: new vertex}."""
        fn = _mesh(shape)
        count = fn.numVertices
        seam = {frozenset(fn.getEdgeVertices(e)) for e in self.edges}
        cmds.polyExtrudeEdge(['%s.e[%d]' % (shape, e) for e in self.edges], keepFacesTogether=True,
                             offset=0., localTranslateZ=0., smoothingAngle=180., constructionHistory=history)
        fn = _mesh(shape)
        points = fn.getPoints()
        old = {}
        for ring, *_ in self.chains:
            for v in ring:
                old.setdefault(tuple(round(c, 6) for c in tuple(points[v])[:3]), []).append(v)
        pairs = {}
        for v in range(count, fn.numVertices):
            match = old.get(tuple(round(c, 6) for c in tuple(points[v])[:3]), [])
            if len(match) != 1:
                raise ValueError(self.label + ': совпадающие вершины на краю.')
            pairs[match[0]] = v
        # the old border keeps its vertex ids and becomes the seam to the new strip
        hard = ['%s.e[%d]' % (shape, e) for e in range(fn.numEdges) if frozenset(fn.getEdgeVertices(e)) in seam]
        if hard:
            cmds.polySoftEdge(hard, angle=0, constructionHistory=history)
        return pairs

    def update(self, amount):
        if not math.isfinite(amount):
            raise ValueError(self.label + ': значение должно быть конечным.')
        try:
            targets = self.positions(amount)
        except ValueError:
            return self.amount  # keep the last width that did not cross
        enabled = cmds.undoInfo(q=True, state=True)
        cmds.undoInfo(stateWithoutFlush=False)
        try:
            if self.preview is None:
                self.preview = cmds.duplicate(self.shape, returnRootsOnly=True, name='borderOffsetPreview#')[0]
                cmds.delete(self.preview, constructionHistory=True)
                self.pairs = self._extrude(self.preview, False)
                cmds.setAttr(self.shape + '.visibility', False)
                cmds.select(self.preview)
            fn = _mesh(self.preview)
            points = fn.getPoints()
            for v, q in targets.items():
                points[self.pairs[v]] = om.MPoint(*q)
            fn.setPoints(points)
        finally:
            cmds.undoInfo(stateWithoutFlush=enabled)
        self.amount = float(amount)
        return self.amount

    def _clear(self):
        enabled = cmds.undoInfo(q=True, state=True)
        cmds.undoInfo(stateWithoutFlush=False)
        try:
            if self.preview and cmds.objExists(self.preview):
                cmds.delete(self.preview)
            self.preview = None
            if cmds.objExists(self.shape):
                cmds.setAttr(self.shape + '.visibility', self.visible)
            om.MGlobal.setActiveSelectionList(self.selection)
        finally:
            cmds.undoInfo(stateWithoutFlush=enabled)

    def cancel(self):
        if not self.closed:
            self._clear()
            self.closed = True

    def commit(self):
        if self.closed:
            return None
        if abs(self.amount) <= self.scale * 1e-6:
            self.cancel()
            return None
        targets = self.positions(self.amount)
        self._clear()
        self.closed = True
        history = bool(cmds.listConnections(self.shape + '.inMesh', source=True, destination=False))
        cmds.undoInfo(openChunk=True, chunkName=self.label)
        try:
            pairs = self._extrude(self.shape, history)
            for v, q in targets.items():
                cmds.xform('%s.vtx[%d]' % (self.shape, pairs[v]), objectSpace=True, translation=q)
            fn = _mesh(self.shape)
            new = set(pairs.values())
            rim_edges = ['%s.e[%d]' % (self.shape, e) for e in range(fn.numEdges) if set(fn.getEdgeVertices(e)) <= new]
            cmds.select(rim_edges, replace=True)
        except Exception:
            cmds.undoInfo(closeChunk=True)
            cmds.undo()
            raise
        cmds.undoInfo(closeChunk=True)
        return self.shape
