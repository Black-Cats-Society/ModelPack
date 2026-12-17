"""Create editable Maya curves along polygon surface intersections."""

from collections import defaultdict
from itertools import product
import math
import uuid

from maya import cmds
from maya.api import OpenMaya as om

from model_pack_draft.core import path_for, ui_distance, internal_distance


def _selected_surfaces():
    objects = set()
    for item in cmds.ls(selection=True, long=True) or []:
        node = item.split('.', 1)[0]
        if cmds.nodeType(node) == 'mesh':
            node = node.rsplit('|', 1)[0]
        objects.add(node)

    if len(objects) != 2:
        raise ValueError('Выделите два полигональных объекта.')
    surfaces = [cmds.listRelatives(node, shapes=True, noIntermediate=True,
                                 type='mesh', fullPath=True) or []
                for node in sorted(objects)]
    if not all(surfaces):
        raise ValueError('Выделите два полигональных объекта.')
    return surfaces


def _bounds(items):
    return (tuple(min(item.low[axis] for item in items) for axis in range(3)),
            tuple(max(item.high[axis] for item in items) for axis in range(3)))


class _Triangle:
    def __init__(self, a, b, c):
        self.points = a, b, c
        self.normal = ((b - a) ^ (c - a)).normal()
        self.low = tuple(min(a[axis], b[axis], c[axis]) for axis in range(3))
        self.high = tuple(max(a[axis], b[axis], c[axis]) for axis in range(3))


def _triangles(shapes):
    triangles = []
    for shape in shapes:
        mesh = om.MFnMesh(path_for(shape))
        if not mesh.numPolygons:
            continue
        points = [om.MVector(point) for point in mesh.getPoints(om.MSpace.kWorld)]
        _, indices = mesh.getTriangles()
        for index in range(0, len(indices), 3):
            triangle = _Triangle(*(points[vertex] for vertex in indices[index:index + 3]))
            if triangle.normal.length() > 0.0:
                triangles.append(triangle)
    return triangles


class _BoundsTree:
    def __init__(self, triangles):
        self.low, self.high = _bounds(triangles)
        self.triangles = triangles
        self.children = ()
        self.size = len(triangles)
        if self.size > 8:
            axis = max(range(3), key=lambda dim: self.high[dim] - self.low[dim])
            triangles.sort(key=lambda tri: tri.low[axis] + tri.high[axis])
            middle = self.size // 2
            self.triangles = ()
            self.children = (_BoundsTree(triangles[:middle]), _BoundsTree(triangles[middle:]))


def _overlap(first, second, tolerance):
    return all(first.low[axis] <= second.high[axis] + tolerance and
               second.low[axis] <= first.high[axis] + tolerance for axis in range(3))


def _candidate_pairs(first, second, tolerance):
    stack = [(first, second)]
    while stack:
        a, b = stack.pop()
        if not _overlap(a, b, tolerance):
            continue
        if a.children and (not b.children or a.size >= b.size):
            stack.extend((child, b) for child in a.children)
        elif b.children:
            stack.extend((a, child) for child in b.children)
        else:
            yield from ((t1, t2) for t1 in a.triangles for t2 in b.triangles
                        if _overlap(t1, t2, tolerance))


def _plane_slice(triangle, plane, tolerance):
    distances = [(point - plane.points[0]) * plane.normal for point in triangle.points]
    distances = [0.0 if abs(distance) <= tolerance else distance for distance in distances]
    if min(distances) > 0.0 or max(distances) < 0.0:
        return []
    cut = [point for point, distance in zip(triangle.points, distances) if distance == 0.0]
    for index, a in enumerate(triangle.points):
        following = (index + 1) % 3
        da, db = distances[index], distances[following]
        if da * db < 0.0:
            b = triangle.points[following]
            cut.append(a + (b - a) * (da / (da - db)))
    return cut


def _intersection(first, second, tolerance):
    axis = first.normal ^ second.normal
    if axis.length() < 1e-10:
        # A shared plane may overlap in an area and does not determine one line.
        return None
    axis.normalize()
    a = _plane_slice(first, second, tolerance)
    b = _plane_slice(second, first, tolerance)
    if len(a) < 2 or len(b) < 2:
        return None
    origin = a[0]
    first_limits = [(point - origin) * axis for point in a]
    second_limits = [(point - origin) * axis for point in b]
    start = max(min(first_limits), min(second_limits))
    end = min(max(first_limits), max(second_limits))
    if end - start <= tolerance:
        return None
    return origin + axis * start, origin + axis * end


def _segment_graph(segments, tolerance, normals=None):
    points = []
    cells = defaultdict(list)
    graph = defaultdict(set)
    adjacent_cells = tuple(product((-1, 0, 1), repeat=3))
    squared_tolerance = tolerance ** 2

    def weld(point):
        x, y, z = (math.floor(value / tolerance) for value in point)
        for dx, dy, dz in adjacent_cells:
            for index in cells.get((x + dx, y + dy, z + dz), ()):
                delta = points[index] - point
                if delta * delta <= squared_tolerance:
                    return index
        index = len(points)
        points.append(point)
        cells[x, y, z].append(index)
        return index

    for start, end, *frame in segments:
        a, b = weld(start), weld(end)
        if a != b:
            if normals is not None:
                normals[a, b] = normals[b, a] = frame
            graph[a].add(b)
            graph[b].add(a)
    return points, graph


def _chains(graph):
    visited = set()

    def walk(start, following):
        path = [start]
        previous = start
        while (previous, following) not in visited:
            visited.add((previous, following))
            visited.add((following, previous))
            path.append(following)
            neighbors = graph[following]
            if following == start or len(neighbors) != 2:
                break
            previous, following = following, next(iter(neighbors - {previous}))
        return path

    for start in sorted(graph, key=lambda index: (len(graph[index]) == 2, index)):
        for following in sorted(graph[start]):
            if (start, following) not in visited:
                yield walk(start, following)


def _simplify(points, closed, tolerance):
    """Drop interior points from straight spans created by triangulation."""
    keep = []
    for index, point in enumerate(points):
        if not closed and index in (0, len(points) - 1):
            keep.append(point)
            continue
        before, after = points[index - 1], points[(index + 1) % len(points)]
        chord = after - before
        along = point - before
        if (along * (after - point) <= 0.0 or
                (chord ^ along).length() > tolerance * chord.length()):
            keep.append(point)
    minimum = 3 if closed else 2
    return keep if len(keep) >= minimum else points


def _surface_graph(first, second, normals=None):
    a, b = _BoundsTree(first), _BoundsTree(second)
    extent = min(max(root.high[axis] - root.low[axis] for axis in range(3))
                 for root in (a, b))
    coordinate_scale = max(abs(value) for root in (a, b) for value in (*root.low, *root.high))
    tolerance = max(extent * 1e-8, math.ulp(coordinate_scale) * 16, 1e-10)
    def segments():
        for triangle, other in _candidate_pairs(a, b, tolerance):
            segment = _intersection(triangle, other, tolerance)
            if segment:
                yield (*segment, triangle.normal, other.normal)
    points, graph = _segment_graph(segments(), tolerance * 4, normals)
    return points, graph, tolerance


def _curve_paths(first, second):
    points, graph, tolerance = _surface_graph(first, second)
    for chain in _chains(graph):
        closed = chain[0] == chain[-1]
        indices = chain[:-1] if closed else chain
        path = _simplify([points[index] for index in indices], closed, tolerance * 4)
        yield path, closed


def create_intersection_curves():
    """Create and select the intersection curves of two selected polygon objects."""
    first, second = [_triangles(shapes) for shapes in _selected_surfaces()]
    if not first or not second:
        raise ValueError('На обоих объектах должны быть полигоны ненулевой площади.')
    paths = list(_curve_paths(first, second))
    if not paths:
        raise ValueError('Линия пересечения не найдена. Касание в одной точке или совпадение плоскостей не образует кривую.')
    if not cmds.undoInfo(query=True, state=True):
        raise ValueError('Включите Undo в Maya для создания кривой пересечения.')

    token = 'Intersection Curve ' + uuid.uuid4().hex[:8]
    cmds.undoInfo(openChunk=True, chunkName=token)
    curves = []
    try:
        for points, closed in paths:
            values = [tuple(ui_distance(value) for value in point) for point in points]
            if closed:
                values.append(values[0])
                curve = cmds.curve(name='intersectionCurve#', degree=1, point=values,
                                   periodic=True, knot=list(range(len(values))))
            else:
                curve = cmds.curve(name='intersectionCurve#', degree=1, point=values)
            curves.append(curve)
        cmds.selectMode(object=True)
        cmds.select(curves, replace=True)
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if cmds.undoInfo(query=True, undoName=True) == token:
            cmds.undo()
        raise
    else:
        cmds.undoInfo(closeChunk=True)
    from model_pack_repeat import remember
    remember('Intersect Curve', create_intersection_curves)
    return curves


def _side(frame, side):
    normal, other = frame[side], frame[1 - side]
    return (other - normal * (normal * other)).normal()


def _corner_guides(samples, closed, side, width):
    """Fan adjacent rows toward the shared edge before they reach a fold."""
    guides = {}
    count = len(samples)
    for k, (pivot, before, after) in enumerate(samples):
        n, m = before[side], after[side]
        if n*m > .707107:
            continue
        axis = (n ^ m).normal()
        for step, frame in ((-1, before), (1, after)):
            outward = _side(frame, side)
            along = axis*outward
            if abs(along) < .05:
                continue
            guide = axis / along
            radius = 2.5*width*(guide-outward).length()
            for offset in range(1, count):
                i = k + step*offset
                if not closed and not 0 <= i < count:
                    break
                i %= count
                point, left, right = samples[i]
                distance = (point-pivot).length()
                if distance >= radius or min(left[side]*frame[side], right[side]*frame[side]) < .99999:
                    break
                weight = 1-distance/radius
                if i not in guides or guides[i][0] < weight:
                    guides[i] = weight, guide
    return guides


def _rail(point, previous, following, side, width, meshes, gap, span, guide=None):
    a, b = _side(previous, side), _side(following, side)
    n, m = previous[side], following[side]
    crease = n ^ m
    # A shallow facet boundary can run almost along the weld. Following it
    # sideways would push this row past its neighbours on a rounded surface.
    if crease.length() > 1e-6 and (n*m < .9 or
            abs(crease.normal() * (a+b)) > 2*width/math.hypot(width, .4*span)):
        # On a folded support the common rail vertex must stay on the crease.
        crease.normalize()
        if crease * (a+b) < 0:
            crease = -crease
        projection = crease * (a+b) * .5
        if projection < .05 or n*m < -.98:
            raise ValueError('Слишком острый угол поверхности.')
        direction = crease / projection
    else:
        if a*b < -.95:
            raise ValueError('Слишком острый разворот контура.')
        direction = (a+b) / (1+a*b)
        if guide:
            weight, axis = guide
            direction = direction*(1-weight) + axis*weight
    target = om.MPoint(point + direction * width)
    hits = (mesh.getClosestPointAndNormal(target, om.MSpace.kWorld) for mesh in meshes)
    hit, normal, _ = min(hits, key=lambda item: target.distanceTo(item[0]))
    if hit.distanceTo(target) > width*1e-5 and abs(normal*n) < .25:
        # At a box boundary Maya can return either incident face.
        normal = (n+m) / (1+n*m)
    # Both rows of the lip have the same signed clearance from the support.
    if hit.distanceTo(target) < width * 1e-5:
        normal = (n+m) / (1+n*m)
    elif normal * (n+m) < 0:
        normal = -normal
    travel = om.MVector(hit) - point
    missed = target-hit
    reach = width
    if (missed.length() > width*1e-5 and direction*missed > 0
            and abs(missed.normal()*n) < .01):
        reach = (travel*missed) / (direction*missed)
    return travel + normal * gap, reach


def _contours(surfaces):
    triangles = [_triangles(group) for group in surfaces]
    if not all(triangles):
        raise ValueError('Пустая поверхность.')
    frames = {}
    points, graph, tol = _surface_graph(*triangles, normals=frames)
    contours = []
    for chain in _chains(graph):
        closed = chain[0] == chain[-1]
        ids = chain[:-1] if closed else chain
        spans = [frames[i, j] for i, j in zip(chain, chain[1:])]
        rows = []
        for k, index in enumerate(ids):
            before = spans[k - 1] if k or closed else spans[0]
            after = spans[min(k, len(spans) - 1)]
            # Remove triangulation splits only where both supporting planes continue.
            if (closed or 0 < k < len(ids) - 1) and all(
                    (a - b).length() < 1e-5 for a, b in zip(before, after)):
                continue
            p = points[index]
            # A nearly tangent crossing of a tessellation edge is not a miter.
            # Keep the actual turns, including shallow ones on dense meshes.
            if closed or 0 < k < len(ids)-1:
                incoming = p - points[ids[k-1]]
                outgoing = points[ids[(k+1) % len(ids)]] - p
                for side in (0, 1):
                    axis = before[side] ^ after[side]
                    if (axis.length() > 1e-6 and before[side]*after[side] > .9
                            and incoming.angle(outgoing) < math.radians(.5)
                            and abs(axis.normal()*incoming.normal()) > .995):
                        break
                else:
                    rows.append((p, before, after))
                continue
            rows.append((p, before, after))
        if len(rows) >= (3 if closed else 2):
            length = sum((points[i]-points[j]).length() for i,j in zip(chain,chain[1:]))
            contours.append((length, closed, rows, tol))
    if not contours:
        raise ValueError('Не найдена линия пересечения двух мешей.')
    return sorted(contours, key=lambda item: -item[0])


def _clear_curved_support(vertices, base, stride, samples, closed, side, meshes, gap):
    """Keep the chords between projected samples outside convex support faces."""
    count = len(samples)
    columns = (range(stride//2+1) if side == 0 else
               range(stride-1, (stride-1)//2-1, -1))
    directions = [(before[side]+after[side]).normal() for _,before,after in samples]
    shifts = [[0.] * stride for _ in samples]
    for k in range(count if closed else count-1):
        nxt = (k+1) % count
        u, v = base+k*stride, base+nxt*stride
        for j in columns:
            step = 1 if side == 0 else -1
            probes = [(0,0,0,.5), (0,0,1,.5), (0,step,0,.5),
                      (0,step,1,.5), (step,0,1,.5)]
            if min(j, stride-1-j) <= 1:
                probes.extend((0,0,1,t) for t in (.25,.75))
            for start, dj, dk, fraction in probes:
                a, b = vertices[u+j+start], vertices[(v if dk else u)+j+dj]
                mid = a+(b-a)*fraction
                hits = (m.getClosestPointAndNormal(mid, om.MSpace.kWorld) for m in meshes)
                hit, normal, _ = min(hits, key=lambda h: mid.distanceTo(h[0]))
                if normal*samples[k][2][side] < 0:
                    normal = -normal
                deficit = gap - (mid-hit)*normal
                if deficit <= gap*.01:
                    continue
                for row, col in ((k,j+start), (nxt if dk else k,j+dj)):
                    dot = directions[row]*normal
                    if dot > .25:
                        shifts[row][col] = max(shifts[row][col], (deficit+gap*.25)/dot)
    for k, offsets in enumerate(shifts):
        lip = (0,1) if side == 0 else (stride-2,stride-1)
        offsets[lip[0]] = offsets[lip[1]] = max(offsets[j] for j in lip)
        for j, distance in enumerate(offsets):
            if distance:
                vertices[base+k*stride+j] += directions[k]*distance


def _geometry(meshes, contours, widths, steps, profile, skirt=20):
    vertices, indices = [], []
    stride = steps + 3
    hard = set()
    gap = min(widths) * .002
    for _, closed, samples, tol in contours:
        rows = []
        curved = set()
        guides = [_corner_guides(samples, closed, s, widths[s]) for s in range(2)]
        base = len(vertices)
        for index, (p, before, after) in enumerate(samples):
            span = min((p-samples[j % len(samples)][0]).length()
                       for j in (index-1,index+1) if closed or 0 <= j < len(samples))
            if any(a*b < .707107 for a,b in zip(before,after)):
                hard.add(len(vertices) // stride)
            outer, inner = [], []
            for side, width in enumerate(widths):
                guide = guides[side].get(index)
                edge, reach = _rail(p, before, after, side, width, meshes[side], gap, span, guide)
                # Keep room for the entire skirt when the rail hits a boundary.
                if reach < width*.999 and abs(edge*after[side]-gap) < gap*.05:
                    width = max(tol, reach*.995)
                    edge, _ = _rail(p, before, after, side, width, meshes[side], gap, span, guide)
                outer.append(edge)
                inner.append(_rail(p, before, after, side, width*(1.-skirt*.01),
                                   meshes[side], gap, span*(1.-skirt*.01), guide)[0])
            a, b = inner
            for side in (0,1):
                if any(abs(rail[side]*frame[side]-gap) > gap*.05
                       for rail in (inner,outer) for frame in (before,after)):
                    curved.add(side)
            if min(a.length(), b.length()) <= tol:
                raise ValueError('Нет места для шва. Проверьте края и нормали.')
            rows.append((p, after))
            vertices.append(om.MPoint(p + outer[0]))
            for j in range(steps+1):
                t = j / steps
                lift = profile * t * (1 - t)
                vertices.append(om.MPoint(p + a * ((1-t)**2 + lift) + b * (t*t + lift)))
            vertices.append(om.MPoint(p + outer[1]))
        for side in sorted(curved):
            _clear_curved_support(vertices, base, stride, samples, closed, side, meshes[side], gap)
        for k in range(len(rows) if closed else len(rows)-1):
            nxt = (k+1) % len(rows)
            u, v = base + k*stride, base + nxt*stride
            n1, n2 = rows[k][1]
            tangent = rows[nxt][0] - rows[k][0]
            reverse = tangent * (n1 ^ n2) < 0
            for j in range(stride-1):
                quad = [u+j, v+j, v+j+1, u+j+1]
                if reverse:
                    quad.reverse()
                for x, y, z in (quad[:3], quad[2:] + quad[:1]):
                    normal = (vertices[y]-vertices[x]) ^ (vertices[z]-vertices[x])
                    if normal * (n1+n2) <= 0:
                        raise ValueError('Шов складывается. Уменьшите ширину или проверьте нормали.')
                indices.extend(quad)
    return vertices, indices, hard, stride


def _meshes(surfaces):
    return [[om.MFnMesh(path_for(shape)) for shape in group] for group in surfaces]


def _fill(parent, geometry):
    vertices, indices, hard, stride = geometry
    mesh = om.MFnMesh()
    mesh.create(vertices, [4]*(len(indices)//4), indices, parent=parent)
    smooth = [True]*mesh.numEdges
    if hard:
        for edge in range(mesh.numEdges):
            a,b = mesh.getEdgeVertices(edge)
            if a//stride == b//stride and a//stride in hard:
                smooth[edge] = False
    mesh.setEdgeSmoothings(list(range(mesh.numEdges)), smooth)
    mesh.cleanupEdgeSmoothing()
    mesh.updateSurface()


def _commit(parts, select=True):
    if not cmds.undoInfo(query=True, state=True):
        raise ValueError('Включите Undo в Maya.')
    token = 'Weld Floater ' + uuid.uuid4().hex[:8]
    cmds.undoInfo(openChunk=True, chunkName=token)
    nodes = []
    try:
        for geometry in parts:
            node = cmds.createNode('transform', name='weldFloater#', skipSelect=True)
            _fill(path_for(node).node(), geometry)
            cmds.sets(node, edit=True, forceElement='initialShadingGroup')
            cmds.xform(node, centerPivots=True)
            nodes.append(node)
        if select:
            cmds.select(nodes, replace=True)
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if cmds.undoInfo(query=True, undoName=True) == token:
            cmds.undo()
        raise
    cmds.undoInfo(closeChunk=True)
    return nodes


def create_weld(width_a, width_b, steps=6, profile=0):
    if min(width_a, width_b) <= 0 or not 1 <= steps <= 64 or profile not in (0, 1, 2):
        raise ValueError('Проверьте ширину, число сегментов и профиль.')
    surfaces = _selected_surfaces()
    widths = [internal_distance(w) for w in (width_a, width_b)]
    part = _geometry(_meshes(surfaces), _contours(surfaces), widths, steps, profile)
    return _commit([part])[0]


_HOST = None


def shutdown():
    global _HOST
    host, _HOST = _HOST, None
    if host:
        host.stop()


def show_weld(window):
    global _HOST
    if _HOST:
        shutdown()
        return
    window._prepare_tool('weld')
    if cmds.window('modelPackWeldOptions', exists=True):
        cmds.deleteUI('modelPackWeldOptions')
    try:
        _HOST = WeldPanel(window)
        _HOST.start()
    except Exception as exc:
        shutdown()
        cmds.warning('Weld Floater: ' + str(exc))


class WeldPanel:
    def __init__(self, window):
        from PySide6 import QtCore, QtWidgets as W
        self.window = window
        self.callbacks = []
        self.parts = {}
        self.preview = {}
        self.outputs = None
        self.paths = []
        self.pose = None
        self.lost = ''
        self.hidden = set()
        self.settings = {}
        self.panel = W.QGroupBox('Weld Floater', window)
        self.panel.setProperty('keepAboveTimeline', True)
        self.motion = QtCore.QTimer(self.panel)
        self.motion.setInterval(33)
        self.motion.timeout.connect(self.follow)
        self.timer = QtCore.QTimer(self.panel)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)
        layout = W.QVBoxLayout(self.panel)
        self.sources = W.QLabel()
        self.sources.setWordWrap(True)
        layout.addWidget(self.sources)
        pick = W.QPushButton('Взять два выделенных меша')
        pick.clicked.connect(self.capture)
        layout.addWidget(pick)
        row = W.QHBoxLayout()
        layout.addLayout(row)
        self.choice = W.QComboBox()
        self.choice.currentIndexChanged.connect(self.load)
        row.addWidget(self.choice, 1)
        self.enabled = W.QCheckBox('Включить')
        self.enabled.toggled.connect(lambda value: self.edit(4, value))
        row.addWidget(self.enabled)
        self.fields = []
        grid = W.QGridLayout()
        layout.addLayout(grid)
        for i, label in enumerate(('Ширина A', 'Ширина B', 'Сегменты')):
            field = W.QSpinBox() if i == 2 else W.QDoubleSpinBox()
            if i == 2:
                field.setRange(1, 64)
            else:
                field.setDecimals(5)
                field.setRange(.00001, 1e6)
                field.setSingleStep(max(.00001, ui_distance(.01)))
            field.valueChanged.connect(lambda value, k=i: self.edit(k, value))
            self.fields.append(field)
            grid.addWidget(W.QLabel(label), i, 0)
            grid.addWidget(field, i, 1)
        mode = W.QComboBox()
        mode.addItems(['Вогнутый', 'Прямой', 'Выпуклый'])
        mode.currentIndexChanged.connect(lambda value: self.edit(3, value))
        self.fields.append(mode)
        grid.addWidget(W.QLabel('Профиль'), 3, 0)
        grid.addWidget(mode, 3, 1)
        self.skirt = W.QSpinBox()
        self.skirt.setRange(1, 80)
        self.skirt.setSuffix(' %')
        self.skirt.valueChanged.connect(lambda value: self.edit(5, value))
        grid.addWidget(W.QLabel('Юбка'), 4, 0)
        grid.addWidget(self.skirt, 4, 1)
        self.status = W.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        actions = W.QHBoxLayout()
        layout.addLayout(actions)
        self.cancel = cancel = W.QPushButton('Отмена')
        cancel.clicked.connect(shutdown)
        actions.addWidget(cancel)
        self.create = W.QPushButton('Создать')
        self.create.clicked.connect(self.commit)
        actions.addWidget(self.create)
        self.panel._model_pack_apply = self.create
        self.panel._model_pack_cancel = shutdown
        self.values = []

    def start(self, session=None):
        import model_pack_theme
        if session is None:
            self.capture()
        else:
            self.surfaces, self.values, self.outputs = session
            self.watch()
            self.show_sources()
            self.follow()
        if hasattr(model_pack_theme, 'show_cursor_panel'):
            model_pack_theme.show_cursor_panel(self.window, self.panel, 'Weld Floater')
        else:
            layout = self.window.layout()
            layout.addWidget(self.panel, layout.rowCount(), 0, 1, 2)
            self.panel.show()
        for event in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen,
                      om.MSceneMessage.kBeforeSave):
            self.callbacks.append(om.MSceneMessage.addCallback(event, lambda *_: shutdown()))
        self.motion.start()

    def watch(self):
        self.paths = [[path_for(name) for name in group] for group in self.surfaces]
        self.pose = None
        self.lost = ''
        self.settings = {}
        self.hidden.clear()

    def show_sources(self):
        names = [g[0].split('|')[-2] for g in self.surfaces]
        self.sources.setText('A   %s    •    B   %s' % tuple(names))
        self.create.setText('Готово' if self.outputs is not None else 'Создать')
        self.cancel.setVisible(self.outputs is None)

    def hide_missing(self, i):
        self.remove(i)
        handle = (self.outputs or {}).get(i)
        if handle and handle.isValid() and i not in self.hidden:
            shape = om.MFnDagNode(handle.object()).child(0)
            plug = om.MFnDependencyNode(shape).findPlug('visibility', False)
            if plug.asBool() and not plug.isLocked and not plug.isDestination:
                plug.setBool(False)
                self.hidden.add(i)

    def follow(self, force=False):
        if not self.paths:
            return False
        try:
            if any(not path.isValid() for group in self.paths for path in group):
                self.motion.stop()
                self.clear()
                self.status.setText('Выберите меши заново.')
                self.create.setEnabled(False)
                return False
            # World matrices include parent transforms. Read once per UI tick,
            # never rebuild meshes inside a Maya dependency graph callback.
            pose = tuple(tuple(path.inclusiveMatrix()) for group in self.paths for path in group)
            if not force and pose == self.pose:
                return False
            self.pose = pose
            self.surfaces = [[path.fullPathName() for path in group] for group in self.paths]
            contours = _contours(self.surfaces)
        except Exception as exc:
            self.lost = str(exc)
            self.timer.stop()
            for i in list(self.parts):
                self.hide_missing(i)
            self.status.setText(self.lost)
            self.create.setEnabled(False)
            return False
        self.lost = ''
        self.contours = contours
        self.settings.update(enumerate(self.values))
        for i in range(len(contours),len(self.values)):
            self.hide_missing(i)
        self.values = [self.settings.get(i, self.values[0][:]) for i in range(len(contours))]
        index = min(max(0,self.choice.currentIndex()),len(contours))
        self.choice.blockSignals(True)
        if self.choice.count() != len(contours)+1:
            self.choice.clear()
            self.choice.addItem('Все швы (%d)' % len(contours))
            for _ in contours:
                self.choice.addItem('')
        unit = cmds.currentUnit(q=True, linear=True)
        for i, (length, _, _, _) in enumerate(contours):
            self.choice.setItemText(i+1,'Шов %d   •   %.4g %s' % (i+1,ui_distance(length),unit))
        self.choice.setCurrentIndex(index)
        self.choice.blockSignals(False)
        if force or self.hidden or not self.parts:
            self.load(index)
        return self.refresh(True)

    def capture(self):
        try:
            surfaces = _selected_surfaces()
            contours = _contours(surfaces)
        except Exception as exc:
            self.status.setText(str(exc))
            if not self.values:
                self.create.setEnabled(False)
            return
        if self.outputs is not None:
            self.follow()
            if self.timer.isActive():
                self.refresh()
        self.timer.stop()
        self.clear()
        self.outputs = None
        self.parts.clear()
        self.create.setText('Создать')
        self.cancel.show()
        self.choice.clear()
        self.values = []
        self.sources.setText('Выделите два пересекающихся меша.')
        self.create.setEnabled(False)
        try:
            self.surfaces = surfaces
            self.contours = contours
            self.watch()
            self.show_sources()
            width = max(.00001, ui_distance(.1))
            self.values = [[width, width, 6, 0, True, 20] for _ in self.contours]
            self.follow(True)
        except Exception as exc:
            self.status.setText(str(exc))

    def load(self, index):
        if index < 0 or not self.values:
            return
        values = self.values[max(0, index-1)]
        for k, field in enumerate(self.fields + [self.enabled, self.skirt]):
            field.blockSignals(True)
            if k == 4:
                field.setChecked(values[k] if index else all(v[k] for v in self.values))
            elif k == 3:
                field.setCurrentIndex(values[k])
            else:
                field.setValue(values[k])
            field.blockSignals(False)
        self.info()

    def info(self):
        count = sum(v[4] for v in self.values)
        mixed = self.choice.currentIndex() == 0 and any(v != self.values[0] for v in self.values)
        prefix = 'Редактирование • ' if self.outputs is not None else ''
        self.status.setText(prefix + 'Включено %d из %d' % (count, len(self.values)) +
                            ('  •  Показаны значения первого шва' if mixed else ''))

    def edit(self, key, value):
        index = self.choice.currentIndex()
        for i, values in enumerate(self.values):
            if index in (0, i+1):
                values[key] = value
        if not self.timer.isActive():
            self.timer.start(25)

    def remove(self, i):
        self.parts.pop(i, None)
        handle = self.preview.pop(i, None)
        if handle and handle.isValid() and handle.isAlive():
            cmds.delete(om.MFnDagNode(handle.object()).fullPathName())

    def clear(self):
        from model_pack_bevel.session import without_undo
        with without_undo():
            for i in list(self.preview):
                self.remove(i)

    def display(self, i, part):
        if self.outputs is not None:
            handle = self.outputs.get(i)
            if handle is None:
                node = _commit([part], select=False)[0]
                self.outputs[i] = om.MObjectHandle(path_for(node).node())
                return
            if not handle.isValid():
                raise ValueError('Объект шва удалён.')
            shape = om.MFnDagNode(handle.object()).child(0)
            plug = om.MFnDependencyNode(shape).findPlug('inMesh', False)
            if plug.isDestination:
                raise ValueError('У шва появилась внешняя история.')
            data = om.MFnMeshData().create()
            inverse = om.MDagPath.getAPathTo(handle.object()).inclusiveMatrixInverse()
            if not inverse.isEquivalent(om.MMatrix()):
                part = ([v*inverse for v in part[0]], *part[1:])
            _fill(data, part)
            mesh = om.MFnMesh(shape)
            mesh.copyInPlace(data)
            mesh.updateSurface()
            if i in self.hidden:
                om.MFnDependencyNode(shape).findPlug('visibility',False).setBool(True)
                self.hidden.remove(i)
            return
        handle = self.preview.get(i)
        if not handle or not handle.isValid():
            node = cmds.createNode('transform', name='weldPreview#', skipSelect=True)
            parent = path_for(node).node()
            self.preview[i] = om.MObjectHandle(parent)
            _fill(parent, part)
            cmds.sets(node, edit=True, forceElement='initialShadingGroup')
            cmds.setAttr(node + '.overrideEnabled', 1)
            cmds.setAttr(node + '.overrideDisplayType', 2)
            for obj in (parent, om.MFnDagNode(parent).child(0)):
                om.MFnDependencyNode(obj).setDoNotWrite(True)
            return
        shape = om.MFnDagNode(handle.object()).child(0)
        data = om.MFnMeshData().create()
        _fill(data, part)
        mesh = om.MFnMesh(shape)
        mesh.copyInPlace(data)
        mesh.updateSurface()

    def refresh(self, force=False):
        from contextlib import nullcontext
        from model_pack_bevel.session import without_undo
        self.timer.stop()
        self.create.setEnabled(False)
        if self.lost:
            self.status.setText(self.lost)
            return False
        if not self.values:
            return False
        errors = []
        with without_undo() if self.outputs is None else nullcontext():
            for i, values in enumerate(self.values):
                if not values[4]:
                    if self.outputs is not None and i in self.outputs:
                        handle = self.outputs.pop(i)
                        if handle.isValid():
                            cmds.delete(om.MFnDagNode(handle.object()).fullPathName())
                    self.remove(i)
                    continue
                if not force and i in self.parts and self.parts[i][0] == tuple(values):
                    continue
                try:
                    widths = [internal_distance(w) for w in values[:2]]
                    part = _geometry(_meshes(self.surfaces), [self.contours[i]],
                                     widths, values[2], values[3], values[5])
                    self.display(i, part)
                    self.parts[i] = (tuple(values), part)
                except Exception as exc:
                    self.hide_missing(i)
                    errors.append('Шов %d — %s' % (i+1, exc))
        self.info()
        if errors:
            self.status.setText(errors[0])
            return False
        self.create.setEnabled(bool(self.parts))
        return bool(self.parts)

    def commit(self):
        try:
            if not self.follow(True):
                return
            if self.outputs is not None:
                shutdown()
                return
            keys = sorted(self.parts)
            saved = self.parts.copy()
            self.clear()
            nodes = _commit([saved[i][1] for i in keys])
            self.outputs = {i: om.MObjectHandle(path_for(node).node())
                            for i,node in zip(keys,nodes)}
            self.parts = saved
            self.create.setText('Готово')
            self.cancel.hide()
            self.info()
        except Exception as exc:
            self.status.setText(str(exc))

    def stop(self):
        self.motion.stop()
        self.timer.stop()
        for callback in self.callbacks:
            om.MMessage.removeCallback(callback)
        self.clear()
        self.panel.hide()
        popup = getattr(self.panel, '_model_pack_cursor_popup', None)
        if popup is not None:
            popup.release_panel()
        self.window.layout().removeWidget(self.panel)
        self.panel.deleteLater()
        if self.window._active_tool == 'weld':
            self.window._active_tool = None



