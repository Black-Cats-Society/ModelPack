"""Model Pack host for the initial native Maya Retop workflow."""

from maya import cmds, mel
from maya.api import OpenMaya as om, OpenMayaUI as omui
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid, wrapInstance

from model_pack_bevel.session import without_undo
from model_pack_nonplanar_hp import selected_meshes, world_surface
from model_pack_draft.core import path_for, raycast, ui_distance
from model_pack_linear_shift.overlay import Canvas, Projection


KIND = "retop"
GUIDES = {
    "Узлы": "ЛКМ ставит точки. Shift + ЛКМ по предпросмотру создаёт грань.",
    "Полигоны": "ЛКМ по открытому ребру начинает соседний квад. Добавьте два угла. Ctrl+Z убирает последний угол, Esc отменяет набросок.",
    "Двигать пером": "ЛКМ двигает область внутри круга. Shift сглаживает, колесо меняет радиус.",
    "Отверстия": "Красные линии показывают открытые границы LP. ЛКМ по красному ребру закрывает его контур.",
    "Коллапс": "ЛКМ схлопывает одно ребро LP. Shift + ЛКМ схлопывает кольцо.",
    "Разделить": "Зажмите ЛКМ на ребре LP и передвиньте разрез по кольцу квадов. Отпустите для применения.",
}
EDGE_MODES = ("Отверстия", "Коллапс", "Разделить")
CUSTOM_MODES = ("Полигоны", "Двигать пером", *EDGE_MODES)
POLYGON_MODES = ("Quad Draw", "Треугольники", "N-gon")
POLYGON_COLORS = dict(zip(POLYGON_MODES, ("#00a8ed", "#f0a456", "#b68af1")))
POLYGON_ICONS = dict(zip(POLYGON_MODES, ("Retop Полигоны", "Retop Triangle", "Retop N-gon")))
TOOL_NAMES = dict(zip(
    ("Полигоны", "Узлы", "Штрихи", "Заполнить", "Разрезать", "Смарт ретопо",
     "Двигать пером", "Коллапс", "Разделить", "Скользить", "Отверстия"),
    ("Polygons", "Points", "Strokes", "Fill", "Cut", "Smart Retopo",
     "Move Brush", "Collapse", "Split", "Slide", "Holes"),
))
HP_LINK = "modelPackRetopHP"

TOOLS = (
    "Полигоны", "Узлы", "Штрихи", "Заполнить", "Разрезать", "Смарт ретопо",
    "Двигать пером", "Коллапс", "Разделить", "Скользить", "Отверстия",
)


def live_objects():
    return set(cmds.ls(live=True, long=True) or [])


def surface_key(paths):
    return "|".join(sorted({uuid for path in paths if path.isValid()
                            for uuid in (cmds.ls(path.fullPathName(), uuid=True) or [])}))


def linked_target(key):
    if key:
        for name in cmds.ls(f"*.{HP_LINK}", objectsOnly=True, long=True, type="mesh") or []:
            if cmds.getAttr(f"{name}.{HP_LINK}") == key:
                return path_for(name)
    return None


def remember_target(target, key):
    if target is None or not target.isValid() or not key:
        return
    path = target.fullPathName()
    old = linked_target(key)
    if old is not None and old != target:
        cmds.setAttr(f"{old.fullPathName()}.{HP_LINK}", "", type="string")
    if not cmds.attributeQuery(HP_LINK, node=path, exists=True):
        cmds.addAttr(path, longName=HP_LINK, dataType="string", hidden=True)
    cmds.setAttr(f"{path}.{HP_LINK}", key, type="string")


class Session:
    def __init__(self):
        self.references = []
        self.target = None
        self.context = None
        self.previous_live = None
        self.owned_live = set()
        self.native_display = {}

    def validate(self):
        if not self.references or not all(path.isValid() for path in self.references):
            raise ValueError("Назначьте опорную поверхность HP.")
        if self.target is not None:
            if not self.target.isValid():
                raise ValueError("Сетка LP удалена. Назначьте её заново.")
            if any(self.target.node() == path.node() for path in self.references):
                raise ValueError("Назначьте разные меши для HP и LP.")

    def start(self, native=True):
        if cmds.about(batch=True):
            raise RuntimeError("Quad Draw доступен в рабочем окне Maya.")
        self.validate()
        if (self.context is not None and cmds.currentCtx() == self.context
                and self.native == native):
            return
        self.stop()
        self.previous_live = [(name, (cmds.ls(name, uuid=True) or [None])[0])
                              for name in sorted(live_objects())]
        previous_selection = om.MGlobal.getActiveSelectionList()
        try:
            with without_undo():
                cmds.makeLive([path.fullPathName() for path in self.references])
                self.owned_live = live_objects()
                if self.target is None:
                    cmds.select(clear=True)
                else:
                    cmds.select(self.target.fullPathName(), replace=True)
                if native:
                    if not cmds.pluginInfo("modelingToolkit", query=True, loaded=True):
                        cmds.loadPlugin("modelingToolkit", quiet=True)
                    mel.eval("dR_quadDrawTool")
                else:
                    cmds.setToolTo("selectSuperContext")
                self.context = cmds.currentCtx()
                self.native = native
                if native and self.context == "selectSuperContext":
                    raise RuntimeError("Maya не открыла Quad Draw.")
        except Exception:
            self.stop()
            om.MGlobal.setActiveSelectionList(previous_selection)
            raise

    def stop(self):
        with without_undo():
            for plug, value in self.native_display.items():
                cmds.setAttr(plug, value)
        self.native_display.clear()
        if self.previous_live is None:
            return
        previous = self.previous_live
        self.previous_live = None
        try:
            with without_undo():
                if self.context and cmds.currentCtx() == self.context:
                    cmds.setToolTo("selectSuperContext")
                if live_objects() == self.owned_live:
                    saved = []
                    for name, uuid in previous:
                        paths = cmds.ls(uuid, long=True) if uuid else None
                        if paths:
                            saved.append(name if name in paths else paths[0])
                    if saved:
                        cmds.makeLive(saved)
                    else:
                        cmds.makeLive(none=True)
        finally:
            self.context = None
            self.owned_live = set()


class RetopCanvas(Canvas):
    def paint_frame(self, painter):
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), QtCore.Qt.transparent)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        tool = self.manager
        region = QtGui.QRegion(self.rect())
        origin = self.mapToGlobal(QtCore.QPoint())
        for window in QtWidgets.QApplication.topLevelWidgets():
            if window in (self, self.viewport.window()) or not window.isVisible():
                continue
            if not window.windowFlags() & QtCore.Qt.WindowTransparentForInput:
                region -= QtGui.QRegion(window.frameGeometry().translated(-origin))
        painter.setClipRegion(region)
        color = QtGui.QColor(POLYGON_COLORS[tool.panel.polygon_mode])
        color.setAlpha(round(178 * tool.panel.opacity.value() / 100.))
        painter.setPen(QtGui.QPen(QtGui.QColor("#17212b"), 1.45))
        painter.setBrush(color)
        for path in tool.frame:
            if len(path) >= 3:
                painter.drawPolygon(path)
            elif len(path) == 2:
                painter.drawPolyline(path)
            for point in path:
                painter.drawEllipse(point, 2, 2)
        if tool.edge_frame is not None:
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 3))
            painter.drawLine(*tool.edge_frame)
        for line, selected in tool.border_frame:
            painter.setPen(QtGui.QPen(QtGui.QColor("#ff7770" if selected else "#f13e48"),
                                      3.5 if selected else 2.0))
            painter.drawLine(*line)
        if tool.cut_frame:
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 2.5))
            for line in tool.cut_frame:
                painter.drawLine(*line)
        if tool.mode == "Двигать пером" and tool.cursor is not None:
            radius = tool.panel.radius
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 1.5))
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.drawEllipse(QtCore.QPointF(tool.cursor), radius, radius)
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 3, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
            painter.drawPoints(tool.brush_frame)


class Viewport(QtCore.QObject):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.mode = None
        self.canvas = None
        self.view = None
        self.widget = None
        self.cursor = None
        self.corners = []
        self.hover = None
        self.brush = None
        self.tracking = None
        self.saved_cursor = None
        self.work_cursor = None
        self.frame = []
        self.brush_frame = QtGui.QPolygonF()
        self.frame_pending = False
        self.edit_pending = False
        self.generation = 0
        self.edge = None
        self.edge_frame = None
        self.border_frame = []
        self.edge_pick = None
        self.edge_ring_hover = []
        self.cut = None
        self.cut_frame = []
        self.seeded = False
        self.camera_state = None
        self.camera_timer = QtCore.QTimer(self)
        self.camera_timer.setInterval(33)
        self.camera_timer.timeout.connect(self.track_camera)

    def enable(self, mode):
        self.close()
        self.mode = mode
        QtWidgets.QApplication.instance().installEventFilter(self)

    def close(self):
        self.generation += 1
        self.frame.clear()
        self.brush_frame.clear()
        self.frame_pending = self.edit_pending = False
        self.camera_timer.stop()
        self.camera_state = None
        QtWidgets.QApplication.instance().removeEventFilter(self)
        if self.canvas is not None and isValid(self.canvas):
            self.canvas.close()
            self.canvas.deleteLater()
        if self.widget is not None and isValid(self.widget) and self.tracking is not None:
            self.widget.setMouseTracking(self.tracking)
        self.restore_cursor()
        self.tracking = None
        self.canvas = self.widget = self.view = self.cursor = None
        self.mode = self.hover = self.brush = None
        self.corners.clear()
        self.edge = self.edge_frame = None
        self.border_frame.clear()
        self.edge_pick = None
        self.edge_ring_hover.clear()
        self.cut = None
        self.cut_frame.clear()
        self.seeded = False

    def set_work_cursor(self, available):
        widget = self.widget
        shape = QtCore.Qt.CrossCursor if available else QtCore.Qt.ArrowCursor
        if self.saved_cursor is None:
            self.saved_cursor = (widget.testAttribute(QtCore.Qt.WA_SetCursor), widget.cursor())
        self.work_cursor = shape
        if widget.cursor().shape() != shape:
            widget.setCursor(shape)

    def restore_cursor(self):
        self.work_cursor = None
        saved, self.saved_cursor = self.saved_cursor, None
        if saved is not None and self.widget is not None and isValid(self.widget):
            explicit, cursor = saved
            if explicit:
                self.widget.setCursor(cursor)
            else:
                self.widget.unsetCursor()

    def attach(self, point, watched):
        if self.widget is not None and isValid(self.widget) and (
                watched is self.widget or self.widget.isAncestorOf(watched)):
            return self.widget.rect().contains(self.widget.mapFromGlobal(point))
        name = cmds.getPanel(underPointer=True)
        if not name or cmds.getPanel(typeOf=name) != "modelPanel":
            return False
        view = omui.M3dView.getM3dViewFromModelPanel(name)
        widget = wrapInstance(int(view.widget()), QtWidgets.QWidget)
        if watched is not widget and not widget.isAncestorOf(watched):
            return False
        if self.canvas is not None:
            self.canvas.close()
            self.canvas.deleteLater()
        if self.widget is not None and isValid(self.widget) and self.tracking is not None:
            self.widget.setMouseTracking(self.tracking)
        self.restore_cursor()
        self.view, self.widget = view, widget
        self.tracking = widget.hasMouseTracking()
        widget.setMouseTracking(True)
        self.canvas = None
        if self.mode in CUSTOM_MODES:
            self.canvas = RetopCanvas(widget, self)
            self.camera_timer.start()
        return True

    def camera_key(self):
        return (tuple(self.view.getCamera().inclusiveMatrix()), tuple(self.view.projectionMatrix()),
                self.widget.width(), self.widget.height(), self.widget.mapToGlobal(QtCore.QPoint()))

    def track_camera(self):
        if self.canvas is None or not isValid(self.canvas) or self.canvas.isHidden():
            return
        try:
            if self.camera_key() != self.camera_state:
                self.refresh()
        except (RuntimeError, AttributeError):
            pass

    def refresh(self):
        if self.canvas is None or self.frame_pending:
            return
        self.frame_pending = True
        generation = self.generation
        QtCore.QTimer.singleShot(0, self, lambda: self.update_frame(generation))

    def update_frame(self, generation):
        if generation != self.generation:
            return
        self.frame_pending = False
        if self.canvas is None:
            return
        if not isValid(self.widget) or not self.widget.isVisible():
            self.canvas.hide()
            return
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        height = self.widget.height()
        try:
            self.camera_state = self.camera_key()
            self.frame = [
                QtGui.QPolygonF([QtCore.QPointF(x, height - 1 - y)
                                for x, y in projection.polygon(points)])
                for points in self.draft_faces()
            ]
            self.brush_frame.clear()
            if self.brush:
                for point in self.brush["preview"].values():
                    x, y, visible = projection.point(point)
                    if visible:
                        self.brush_frame.append(QtCore.QPointF(x, height - 1 - y))
            line = projection.line(*(point for point, _ in self.edge)) if self.edge else None
            self.edge_frame = tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line) if line else None
            self.border_frame = []
            self.cut_frame = []
            if self.edge_ring_hover or self.cut:
                points, edges = self.edge_geometry() or ([], [])
                pairs = self.edge_ring_hover
                segments = [(points[edges[i][0]], points[edges[i][1]]) for i in pairs if i < len(edges)]
                if self.cut:
                    segments = self.cut_segments(points, edges)
                for a, b in segments:
                    line = projection.line(a, b)
                    if line:
                        self.cut_frame.append(tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line))
            if self.mode == "Отверстия":
                geometry = self.edge_geometry()
                if geometry:
                    points, edges = geometry
                    chosen = set(self.border_loop(edges, self.edge_pick[0])) if self.edge_pick else set()
                    for edge, (a, b, boundary) in enumerate(edges):
                        if boundary:
                            line = projection.line(points[a], points[b])
                            if line:
                                self.border_frame.append((
                                    tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line),
                                    edge in chosen,
                                ))
        except (RuntimeError, ValueError):
            self.frame = []
            self.brush_frame.clear()
            self.edge_frame = None
            self.border_frame = []
            self.cut_frame = []
        rect = QtCore.QRect(self.widget.mapToGlobal(QtCore.QPoint()), self.widget.size())
        self.canvas.setGeometry(rect)
        if self.canvas.isHidden():
            self.canvas.show()
            self.canvas.raise_()
        self.canvas.update()

    def screen(self, point):
        x, y, _ = Projection(self.view, self.widget.width(), self.widget.height()).point(point)
        return QtCore.QPointF(x, self.widget.height() - 1 - y)

    def hit(self, point, paths=None):
        x = round(point.x() * self.view.portWidth() / self.widget.width())
        y = round((self.widget.height() - 1 - point.y()) * self.view.portHeight() / self.widget.height())
        origin, direction = om.MPoint(), om.MVector()
        self.view.viewToWorld(x, y, origin, direction)
        return raycast(origin, direction, paths or self.panel.session.references)

    def corner(self, cursor):
        hit = self.hit(cursor)
        if hit is None:
            return None
        target = self.panel.session.target
        if target is not None and target.isValid():
            points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
            if points:
                distance, index = min(
                    ((self.screen(point) - QtCore.QPointF(cursor)).manhattanLength(), i)
                    for i, point in enumerate(points))
                if distance <= 11:
                    near = (points[index] - hit.point).length()
                    if near <= max(hit.distance * 0.025, 1e-5):
                        return points[index], index
        return hit.point, None

    def boundary_at(self, cursor):
        target = self.panel.session.target
        if target is None or not target.isValid():
            return None
        hit = self.hit(cursor)
        if hit is None:
            return None
        fn = om.MFnMesh(target)
        points = fn.getPoints(om.MSpace.kWorld)
        counts, ids = fn.getVertices()
        facing = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
        grouped = {}
        offset = 0
        for count in counts:
            face = list(ids[offset:offset + count])
            offset += count
            a, b, c = (points[i] for i in face[:3])
            front = ((b-a) ^ (c-a)) * facing < 0
            for a, b in zip(face, face[1:] + face[:1]):
                grouped.setdefault(tuple(sorted((a,b))), []).append((a,b,front))
        nearest = None
        for entries in grouped.values():
            if len(entries) != 1 or not entries[0][2]:
                continue
            a, b, _ = entries[0]
            start, end = self.screen(points[a]), self.screen(points[b])
            dx, dy = end.x()-start.x(), end.y()-start.y()
            length2 = dx*dx + dy*dy
            if length2 < 1:
                continue
            t = max(0., min(1., ((cursor.x()-start.x())*dx + (cursor.y()-start.y())*dy)/length2))
            distance = QtCore.QLineF(QtCore.QPointF(cursor), start+(end-start)*t).length()
            edge_point = points[a] + (points[b]-points[a])*t
            if distance <= 10 and (edge_point-hit.point).length() <= max(
                    (points[a]-points[b]).length()*0.45, hit.distance*0.004):
                if nearest is None or distance < nearest[0]:
                    nearest = distance, [(points[b], b), (points[a], a)]
        return nearest[1] if nearest else None

    def draft_faces(self):
        # Maya's Quad Draw context renders the LP. Only a new face goes here.
        if self.mode == "Полигоны":
            corners = self.corners + ([self.hover] if self.hover else [])
            if corners:
                yield [point for point, _ in self.order_corners(corners)]

    def order_corners(self, corners):
        if self.seeded and len(corners) == 4:
            a, b, c, d = (point for point, _ in corners)
            if (b-d).length() + (a-c).length() < (b-c).length() + (a-d).length():
                return corners[:2] + [corners[3], corners[2]]
        return corners

    def edge_geometry(self):
        target = self.panel.session.target
        if target is None or not target.isValid():
            return None
        fn = om.MFnMesh(target)
        points = fn.getPoints(om.MSpace.kWorld)
        iterator = om.MItMeshEdge(target)
        edges = []
        while not iterator.isDone():
            edges.append((iterator.vertexId(0), iterator.vertexId(1), iterator.onBoundary()))
            iterator.next()
        return points, edges

    @staticmethod
    def border_loop(edges, seed):
        if not 0 <= seed < len(edges) or not edges[seed][2]:
            return []
        by_vertex = {}
        for index, (a, b, boundary) in enumerate(edges):
            if boundary:
                by_vertex.setdefault(a, []).append(index)
                by_vertex.setdefault(b, []).append(index)
        chain = {seed}
        a, b, _ = edges[seed]
        start = a
        while b != start:
            connected = by_vertex[b]
            if len(connected) != 2:
                return []
            remaining = [index for index in connected if index not in chain]
            if len(remaining) != 1:
                return []
            index = remaining[0]
            chain.add(index)
            u, v, _ = edges[index]
            b = v if u == b else u
        return sorted(chain) if len(chain) >= 3 and len(by_vertex[start]) == 2 else []

    def pick_edit_edge(self, cursor):
        geometry = self.edge_geometry()
        if not geometry:
            return None
        points, edges = geometry
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        height = self.widget.height()
        screen = {i: (QtCore.QPointF(x, height - 1 - y), visible)
                  for i, point in enumerate(points) for x, y, visible in [projection.point(point)]}
        candidates = []
        for index, (a, b, border) in enumerate(edges):
            if self.mode == "Отверстия" and not border:
                continue
            start, va = screen[a]
            end, vb = screen[b]
            if not (va and vb):
                continue
            delta = end - start
            length = QtCore.QPointF.dotProduct(delta, delta)
            if length < 1.:
                continue
            phase = max(0., min(1., QtCore.QPointF.dotProduct(QtCore.QPointF(cursor)-start, delta) / length))
            distance = QtCore.QLineF(QtCore.QPointF(cursor), start + delta * phase).length()
            if distance <= 10:
                candidates.append((distance, index, phase, a, b))
        if self.mode != "Отверстия":
            hit = self.hit(cursor)
            if hit is None:
                return None
            candidates = [item for item in candidates
                          if (points[item[3]] + (points[item[4]]-points[item[3]]) * item[2] - hit.point).length()
                          <= max((points[item[4]]-points[item[3]]).length()*.45, hit.distance*.004)]
        if not candidates:
            return None
        _, index, phase, a, b = min(candidates)
        return index, phase, ((points[a], a), (points[b], b))

    def ring_graph(self, target, edges, index):
        counts, ids = om.MFnMesh(target).getVertices()
        by_vertices = {tuple(sorted((a,b))): i for i, (a,b,_) in enumerate(edges)}
        adjacent = {}
        offset = 0
        for count in counts:
            face = list(ids[offset:offset+count])
            offset += count
            if count != 4:
                continue
            ring = [by_vertices[tuple(sorted((a,b)))] for a,b in zip(face, face[1:]+face[:1])]
            for k in (0, 1):
                a,b = ring[k],ring[k+2]
                reverse = ((edges[a][0] == face[k]) == (edges[b][0] == face[k+2]))
                adjacent.setdefault(a, {})[b] = reverse
                adjacent.setdefault(b, {})[a] = reverse
        orientation, todo = {index: False}, [index]
        while todo:
            edge = todo.pop()
            for other, flip in adjacent.get(edge, {}).items():
                if other not in orientation:
                    orientation[other] = orientation[edge] ^ flip
                    todo.append(other)
        return orientation, adjacent

    def split_ring(self, target, edges, index):
        orientation, _ = self.ring_graph(target, edges, index)
        return sorted(orientation)

    def cut_segments(self, points, edges):
        if any(i >= len(edges) for i in self.cut["orientation"]):
            return []
        values = {}
        for index, reverse in self.cut["orientation"].items():
            a, b, _ = edges[index]
            phase = 1. - self.cut["phase"] if reverse else self.cut["phase"]
            values[index] = points[a] + (points[b]-points[a]) * phase
        return [(values[a], values[b]) for a, neighbors in self.cut["adjacent"].items()
                if a in values for b in neighbors if b in values and a < b]

    def cut_start(self, target, pick):
        _, edges = self.edge_geometry()
        index, phase, endpoints = pick
        orientation, adjacent = self.ring_graph(target, edges, index)
        if len(orientation) < 2:
            raise ValueError("Выберите ребро, соседнее с квадратной гранью.")
        hit = self.hit(self.cursor)
        self.cut = dict(target=target, index=index, phase=phase, endpoints=endpoints,
                        orientation=orientation, adjacent=adjacent,
                        reference=hit.path if hit else None)

    def cut_move(self, cursor):
        a, b = (self.screen(point) for point, _ in self.cut["endpoints"])
        direction = b-a
        length = QtCore.QPointF.dotProduct(direction,direction)
        if length > 1.:
            phase = QtCore.QPointF.dotProduct(QtCore.QPointF(cursor)-a,direction) / length
            self.cut["phase"] = max(.02, min(.98, phase))

    def cut_finish(self):
        cut, self.cut = self.cut, None
        if cut:
            self.edit_edge(cut["target"], "Разделить",
                           (cut["index"], cut["phase"], cut["endpoints"]), reference=cut["reference"])

    def edit_edge(self, target, mode, pick, ring_collapse=False, reference=None):
        if target is None or not target.isValid() or target != self.panel.session.target:
            return
        index, phase, _ = pick
        points, edges = self.edge_geometry()
        if not 0 <= index < len(edges) or tuple(sorted(edges[index][:2])) != tuple(
                sorted(pair[1] for pair in pick[2])):
            raise ValueError("Топология LP изменилась. Выберите ребро заново.")
        name = target.fullPathName()
        component = f"{name}.e[{index}]"
        if mode == "Отверстия" and not self.border_loop(edges, index):
            raise ValueError("Нужен простой замкнутый контур LP.")
        if mode == "Разделить" or ring_collapse:
            ring = self.split_ring(target, edges, index)
            if len(ring) < 2 and mode == "Разделить":
                raise ValueError("Выберите ребро, соседнее с квадратной гранью.")
        if mode == "Разделить":
            surfaces = [world_surface(path) for path in (
                [reference] if reference is not None else self.panel.session.references)]
            if not surfaces:
                raise ValueError("Назначьте HP перед разрезом.")
            max_distance = max((points[edges[e][0]]-points[edges[e][1]]).length() for e in ring)
        changed = False
        cmds.undoInfo(openChunk=True, chunkName="Retop " + mode)
        try:
            if mode == "Отверстия":
                cmds.polyCloseBorder(component, constructionHistory=False)
            elif mode == "Коллапс":
                components = [f"{name}.e[{edge}]" for edge in ring] if ring_collapse else component
                cmds.polyCollapseEdge(components, constructionHistory=False)
            else:
                cmds.polySplitRing([f"{name}.e[{edge}]" for edge in ring],
                                   rootEdge=index, weight=max(.02, min(.98, phase)),
                                   constructionHistory=False)
                changed = True
                new_points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
                projected = []
                for vertex in range(len(points), len(new_points)):
                    point = new_points[vertex]
                    hits = [om.MPoint(tree.getClosestPoint(point).point) for _, tree in surfaces]
                    nearest = min(hits, key=lambda p: (p-point).length())
                    if (nearest-point).length() > max_distance:
                        raise ValueError("Проекция разреза вышла за пределы опорной поверхности.")
                    projected.append((vertex, nearest))
                for vertex, point in projected:
                    cmds.move(*(ui_distance(v) for v in tuple(point)[:3]), f"{name}.vtx[{vertex}]",
                              absolute=True, worldSpace=True)
        except Exception:
            cmds.undoInfo(closeChunk=True)
            if changed:
                cmds.undo()
            raise
        else:
            cmds.undoInfo(closeChunk=True)
        self.edge_pick = self.edge = None
        self.edge_ring_hover = []

    def create_face(self):
        if len(self.corners) < 3 or (self.panel.polygon_mode != "N-gon" and len(self.corners) > 4):
            return
        corners = self.order_corners(self.corners)
        points = [point for point, _ in corners]
        origin = points[0]
        normal = sum(((a-origin) ^ (b-origin) for a,b in zip(points, points[1:]+points[:1])), om.MVector())
        if normal.length() < 1e-8 or any((a-b).length() < 1e-8 for i,a in enumerate(points) for b in points[i+1:]):
            raise ValueError("Углы совпадают или грань вырождена.")
        facing = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
        if not self.seeded and normal * facing > 0:
            corners = list(reversed(corners))
        values = [(index,) if index is not None else tuple(ui_distance(v) for v in tuple(point)[:3])
                  for point, index in corners]
        session = self.panel.session
        cmds.undoInfo(openChunk=True, chunkName="Retop Polygon")
        try:
            if session.target is not None and session.target.isValid():
                cmds.select(session.target.fullPathName(), replace=True)
                cmds.polyAppendVertex(append=values, constructionHistory=False)
            else:
                mesh = cmds.polyCreateFacet(point=values, constructionHistory=False, name="RetopLP")[0]
                session.target = path_for((cmds.listRelatives(mesh, shapes=True, fullPath=True) or [mesh])[0])
                self.panel.labels["LP"].setText(session.target.partialPathName())
                remember_target(session.target, surface_key(session.references))
                cmds.select(session.target.fullPathName(), replace=True)
        finally:
            cmds.undoInfo(closeChunk=True)
        self.corners.clear()
        self.seeded = False
        self.edge = self.hover = None

    def brush_start(self, cursor, smooth):
        target = self.panel.session.target
        hit = self.hit(cursor)
        if target is None or not target.isValid() or hit is None:
            cmds.warning("Set or create an LP mesh before using Move Brush.")
            return
        radius = self.panel.radius
        fn = om.MFnMesh(target)
        points = list(fn.getPoints(om.MSpace.kWorld))
        if smooth:
            counts, ids = fn.getVertices()
            neighbors = [set() for _ in points]
            border = [set() for _ in points]
            edges = {}
            offset = 0
            for count in counts:
                face = list(ids[offset:offset + count])
                offset += count
                for a, b in zip(face, face[1:] + face[:1]):
                    neighbors[a].add(b)
                    neighbors[b].add(a)
                    key = min(a,b), max(a,b)
                    edges[key] = edges.get(key, 0) + 1
            for (a,b), count in edges.items():
                if count == 1:
                    border[a].add(b)
                    border[b].add(a)
            self.brush = dict(smooth=True, points=points, neighbors=neighbors,
                              border=border, reference=hit.path, preview={},
                              normals={}, last=QtCore.QPointF(cursor))
            return
        selected = {}
        for i, point in enumerate(points):
            screen = self.screen(point)
            distance = QtCore.QLineF(QtCore.QPointF(cursor), screen).length()
            if distance < radius:
                surface = self.hit(screen, [hit.path])
                if surface is not None and (surface.point - point).length() <= max(hit.distance * 0.005, 1e-5):
                    selected[i] = screen, (1.0 - (distance / radius)**2)**2
        self.brush = dict(origin=QtCore.QPointF(cursor), points=points, selected=selected,
                          reference=hit.path, smooth=smooth, preview={})

    def brush_move(self, cursor):
        stroke = self.brush
        if stroke["smooth"]:
            self.relax_move(stroke, QtCore.QPointF(cursor))
            return
        delta = QtCore.QPointF(cursor) - stroke["origin"]
        preview = {}
        for index, (screen, weight) in stroke["selected"].items():
            destination = screen + delta * weight
            hit = self.hit(destination, [stroke["reference"]])
            if hit is not None:
                preview[index] = hit.point
        stroke["preview"] = preview

    def relax_move(self, stroke, cursor):
        radius = self.panel.radius
        spacing = max(2., radius * .16)
        start = stroke["last"]
        delta = cursor - start
        distance = QtCore.QLineF(start, cursor).length()
        steps = int(distance / spacing)
        if not steps:
            return
        direction = delta / distance
        for i in range(1, steps + 1):
            self.relax_stamp(stroke, start + direction * (i * spacing), radius)
        stroke["last"] = start + direction * (steps * spacing)

    def relax_stamp(self, stroke, center, radius):
        current = [stroke["preview"].get(i, point) for i, point in enumerate(stroke["points"])]
        updates = {}
        for index, point in enumerate(current):
            screen = self.screen(point)
            distance = QtCore.QLineF(center, screen).length()
            neighbors = stroke["neighbors"][index]
            border = stroke["border"][index]
            if not neighbors or distance >= radius or (border and len(border) != 2):
                continue
            if index not in stroke["normals"]:
                surface = self.hit(screen, [stroke["reference"]])
                stroke["normals"][index] = (surface.normal if surface and
                    (surface.point - point).length() <= max(surface.distance * .005, 1e-5) else None)
            normal = stroke["normals"][index]
            if normal is None:
                continue
            if border:
                a, b = (current[n] - point for n in sorted(border))
                if a.normal() * b.normal() > -.5:
                    continue
                axis = (b-a).normal()
                offset = axis * (((a+b)*.5) * axis)
            else:
                offset = sum((current[n] - point for n in sorted(neighbors)), om.MVector()) / len(neighbors)
            tangent = offset - normal * (offset * normal)
            weight = .32 * (1. - (distance / radius)**2)**2
            candidate = point + tangent * weight
            hit = self.hit(self.screen(candidate), [stroke["reference"]])
            if hit and hit.normal * normal > .35 and (
                    (hit.point - point).length() <= max(tangent.length() * weight * 3., 1e-5)):
                updates[index] = hit.point
        stroke["preview"].update(updates)

    def brush_finish(self):
        stroke, self.brush = self.brush, None
        if not stroke or not stroke["preview"]:
            return
        name = self.panel.session.target.fullPathName()
        cmds.undoInfo(openChunk=True, chunkName="Retop Brush")
        try:
            for index, point in stroke["preview"].items():
                cmds.move(*(ui_distance(v) for v in tuple(point)[:3]), f"{name}.vtx[{index}]",
                          absolute=True, worldSpace=True)
        finally:
            cmds.undoInfo(closeChunk=True)

    def queue_edit(self, edit):
        if self.edit_pending:
            return
        self.edit_pending = True
        generation = self.generation

        def apply():
            if generation != self.generation:
                return
            self.edit_pending = False
            self.panel.run(edit)
            self.refresh()

        QtCore.QTimer.singleShot(0, self, apply)

    def eventFilter(self, watched, event):
        kind = event.type()
        if (kind == QtCore.QEvent.CursorChange and watched is self.widget
                and self.work_cursor is not None and watched.cursor().shape() != self.work_cursor):
            generation = self.generation
            native = watched.cursor().shape()

            def restore_work_cursor():
                if (self.generation == generation and self.widget is watched and isValid(watched)
                        and self.work_cursor is not None):
                    available = self.work_cursor == QtCore.Qt.CrossCursor
                    self.set_work_cursor(available and native != QtCore.Qt.ForbiddenCursor)

            QtCore.QTimer.singleShot(0, self, restore_work_cursor)
            return False
        if kind not in (QtCore.QEvent.MouseMove, QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick,
                        QtCore.QEvent.MouseButtonRelease, QtCore.QEvent.Wheel,
                        QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
            return False
        if not isinstance(watched, QtWidgets.QWidget):
            return False
        try:
            point = event.globalPosition().toPoint() if hasattr(event, "globalPosition") else QtGui.QCursor.pos()
            if self.mode not in CUSTOM_MODES:
                if kind == QtCore.QEvent.MouseMove and self.attach(point, watched):
                    if event.modifiers() & QtCore.Qt.AltModifier:
                        self.restore_cursor()
                    else:
                        local = self.widget.mapFromGlobal(point)
                        native = self.widget.cursor().shape()
                        available = self.hit(local) is not None and native != QtCore.Qt.ForbiddenCursor
                        self.set_work_cursor(available)
                return False
            if (kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                    and self.mode == "Полигоны" and self.corners
                    and not isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                                 QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))
                    and self.widget is not None and isValid(self.widget)
                    and watched.window() is self.widget.window()
                    and self.widget.rect().contains(self.widget.mapFromGlobal(point))
                    and event.matches(QtGui.QKeySequence.Undo)):
                if kind == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                    if self.seeded and len(self.corners) == 2:
                        self.corners.clear()
                        self.seeded = False
                    else:
                        self.corners.pop()
                    self.hover = self.edge = None
                    self.refresh()
                event.accept()
                return True
            if kind == QtCore.QEvent.ShortcutOverride:
                return False
            if not self.attach(point, watched):
                if kind == QtCore.QEvent.MouseButtonRelease and event.button() == QtCore.Qt.LeftButton:
                    self.brush = None
                    self.cut = None
                    self.refresh()
                return False
            self.cursor = self.widget.mapFromGlobal(point)
            if kind == QtCore.QEvent.KeyPress:
                if event.key() == QtCore.Qt.Key_Escape:
                    self.corners.clear()
                    self.hover = self.brush = None
                    self.seeded = False
                    self.edge = None
                    self.cut = None
                elif event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and self.mode == "Полигоны":
                    self.queue_edit(self.create_face)
                else:
                    return False
            elif event.modifiers() & (QtCore.Qt.AltModifier | QtCore.Qt.ControlModifier):
                if kind == QtCore.QEvent.MouseMove:
                    self.restore_cursor()
                    self.hover = self.edge = None
                    self.edge_pick = None
                    self.refresh()
                return False
            elif kind == QtCore.QEvent.Wheel:
                if self.mode != "Двигать пером":
                    return False
                self.panel.radius = max(8, min(350, round(
                    self.panel.radius * 1.15 ** (event.angleDelta().y() / 120)
                )))
                self.panel.toolbox._retop_radius = self.panel.radius
            elif kind == QtCore.QEvent.MouseMove:
                if self.mode == "Полигоны":
                    self.edge = None if self.corners else self.boundary_at(self.cursor)
                    self.hover = None if self.edge else self.corner(self.cursor)
                    self.set_work_cursor(self.edge is not None or self.hover is not None)
                elif self.mode in EDGE_MODES:
                    if self.cut:
                        self.cut_move(self.cursor)
                    else:
                        self.edge_pick = self.pick_edit_edge(self.cursor)
                        self.edge = (self.edge_pick[2] if self.edge_pick and
                                     self.mode != "Отверстия" else None)
                        self.edge_ring_hover = []
                        if (self.edge_pick and self.mode == "Коллапс" and
                                event.modifiers() & QtCore.Qt.ShiftModifier):
                            _, edges = self.edge_geometry()
                            self.edge_ring_hover = self.split_ring(
                                self.panel.session.target, edges, self.edge_pick[0])
                    self.set_work_cursor(self.cut is not None or self.edge_pick is not None)
                elif self.brush:
                    self.brush_move(self.cursor)
                    self.set_work_cursor(True)
                else:
                    target = self.panel.session.target
                    self.set_work_cursor(target is not None and target.isValid() and self.hit(self.cursor) is not None)
                self.refresh()
                return True
            elif event.button() != QtCore.Qt.LeftButton:
                return False
            elif kind == QtCore.QEvent.MouseButtonDblClick:
                if self.mode != "Полигоны":
                    return False
                if len(self.corners) >= 3:
                    self.queue_edit(self.create_face)
            elif kind == QtCore.QEvent.MouseButtonPress:
                if self.edit_pending:
                    return True
                if self.mode == "Полигоны":
                    edge = None if self.corners else self.boundary_at(self.cursor)
                    if edge:
                        self.corners = edge
                        self.seeded = True
                    else:
                        corner = self.corner(self.cursor)
                        if corner is not None and (not self.corners or
                                (self.corners[-1][0]-corner[0]).length() > 1e-8):
                            self.corners.append(corner)
                            finish = {"Quad Draw": 4, "Треугольники": 3}.get(self.panel.polygon_mode)
                            if len(self.corners) == finish:
                                self.queue_edit(self.create_face)
                    self.hover = self.edge = None
                elif self.mode in EDGE_MODES:
                    pick = self.pick_edit_edge(self.cursor)
                    if pick:
                        target, mode = self.panel.session.target, self.mode
                        if mode == "Разделить":
                            self.cut_start(target, pick)
                        else:
                            ring = mode == "Коллапс" and bool(event.modifiers() & QtCore.Qt.ShiftModifier)
                            self.queue_edit(lambda: self.edit_edge(target, mode, pick, ring))
                    elif self.panel.session.target is None:
                        cmds.warning("Set or create an LP mesh before editing its edges.")
                else:
                    self.brush_start(self.cursor, bool(event.modifiers() & QtCore.Qt.ShiftModifier))
            elif self.cut:
                self.cut_move(self.cursor)
                self.queue_edit(self.cut_finish)
            elif self.brush:
                self.queue_edit(self.brush_finish)
            self.refresh()
            return True
        except (RuntimeError, ValueError, TypeError) as error:
            self.corners.clear()
            self.brush = None
            self.seeded = False
            self.edge = None
            cmds.warning(str(error))
            return True


class Panel(QtWidgets.QGroupBox):
    def __init__(self, toolbox):
        super().__init__("Retop", toolbox)
        self.toolbox = toolbox
        self.session = Session()
        self.viewport = Viewport(self)
        self.radius = getattr(toolbox, "_retop_radius", 55)
        mode = cmds.optionVar(q="ModelPack_RetopPolygonMode") if cmds.optionVar(exists="ModelPack_RetopPolygonMode") else ""
        self.polygon_mode = mode if mode in POLYGON_MODES else POLYGON_MODES[0]
        self.pending_draft = None
        layout = QtWidgets.QGridLayout(self)
        layout.setContentsMargins(5, 10, 5, 8)
        self.labels = {}
        self.bind_buttons = {}
        for row, role in enumerate(("HP", "LP")):
            button = QtWidgets.QPushButton("Set " + role, self)
            button.setToolTip("Назначить выбранную опорную сетку" if role == "HP" else "Назначить выбранную LP-сетку")
            button.clicked.connect(lambda checked=False, role=role: self.run(self.bind, role))
            label = QtWidgets.QLabel("—" if role == "HP" else "New mesh", self)
            label.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
            layout.addWidget(button, row, 0)
            layout.addWidget(label, row, 1)
            self.labels[role] = label
            self.bind_buttons[role] = button
        from model_pack_tool_icons import icon
        self.palette = None
        self.tool_strip = QtWidgets.QWidget(self)
        strip = QtWidgets.QGridLayout(self.tool_strip)
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(5)
        self.tool_buttons = {}
        for index, label in enumerate(TOOLS):
            button = QtWidgets.QPushButton(self.tool_strip)
            button.setAccessibleName(TOOL_NAMES[label])
            button.setIcon(icon("Retop " + label))
            button.setIconSize(QtCore.QSize(24, 24))
            button.setFixedSize(38, 38)
            button.setStyleSheet("QPushButton { min-height: 36px; max-height: 36px; padding: 0; }")
            button.setFocusPolicy(QtCore.Qt.NoFocus)
            button.setCheckable(True)
            guide = GUIDES.get(label)
            button.setToolTip(f"{label}\n{guide}" if guide else f"{label} — в разработке")
            button.setEnabled(guide is not None)
            if label == "Полигоны":
                button.clicked.connect(lambda: self.run(self.activate, "Полигоны"))
                button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _: self.run(self.cycle_polygon_mode))
            elif guide:
                button.clicked.connect(lambda checked=False, label=label: self.run(self.activate, label))
            strip.addWidget(button, index // 2, index % 2)
            self.tool_buttons[label] = button
        layout.addWidget(self.tool_strip, 2, 0, 1, 2, QtCore.Qt.AlignLeft)
        self.new_mesh = QtWidgets.QPushButton("New LP", self)
        self.new_mesh.setToolTip("Начать новую LP-сетку")
        self.new_mesh.clicked.connect(lambda: self.run(self.clear_target))
        layout.addWidget(self.new_mesh, 3, 0, 1, 2)
        self.pause = QtWidgets.QPushButton(self.tool_strip)
        self.pause.setIconSize(QtCore.QSize(24, 24))
        self.pause.setFixedSize(38, 38)
        self.pause.setStyleSheet("QPushButton { min-height: 36px; max-height: 36px; padding: 0; }")
        self.pause.setFocusPolicy(QtCore.Qt.NoFocus)
        self.pause.clicked.connect(lambda: self.run(self.toggle_pause))
        strip.addWidget(self.pause, len(TOOLS) // 2, len(TOOLS) % 2)
        self.opacity = QtWidgets.QSpinBox(self)
        self.opacity.setRange(0, 100)
        self.opacity.setSuffix(" %")
        self.opacity.setToolTip("Непрозрачность заливки LP. При 0% остаётся только контур.")
        self.opacity.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self.opacity.setFixedWidth(60)
        alpha_option = "ModelPack_RetopTransparency"
        previous = cmds.optionVar(q=alpha_option) if cmds.optionVar(exists=alpha_option) else 0
        self.opacity.setValue(round(100 - previous))
        self.opacity.valueChanged.connect(
            lambda value: self.change_display(alpha_option, 100 - value))
        self.on_top = QtWidgets.QCheckBox("LP on top", self)
        self.on_top.setToolTip("Показывать LP поверх HP во всех инструментах Retop. Геометрия остаётся на месте.")
        top_option = "ModelPack_RetopOnTop"
        self.on_top.setChecked(bool(cmds.optionVar(q=top_option)) if cmds.optionVar(exists=top_option) else False)
        self.on_top.toggled.connect(lambda checked: self.change_display(top_option, int(checked)))
        display = QtWidgets.QHBoxLayout()
        label = QtWidgets.QLabel("Opacity", self)
        label.setBuddy(self.opacity)
        display.setSpacing(4)
        for widget in (label, self.opacity, self.on_top):
            widget.setStyleSheet("font-size: 10px;")
            display.addWidget(widget)
        display.addStretch()
        layout.addLayout(display, 5, 0, 1, 2)
        self.sync_buttons()

    def change_display(self, key, value):
        cmds.optionVar(intValue=(key, value))
        self.sync_native_display()
        self.viewport.refresh()

    def sync_native_display(self):
        if self.viewport.mode is None:
            return
        values = (
            ("quadDrawOverrideTransparency", self.opacity.value() / 100.),
            ("quadDrawAlwaysOnTop", self.on_top.isChecked()),
        )
        with without_undo():
            for attr, value in values:
                plug = "hardwareRenderingGlobals." + attr
                if cmds.objExists(plug):
                    if plug not in self.session.native_display:
                        self.session.native_display[plug] = cmds.getAttr(plug)
                    cmds.setAttr(plug, value)

    def toggle_pause(self):
        if self.viewport.mode:
            self.stop()
        elif self.pending_draft:
            self.activate(self.pending_draft[0])

    def save_draft(self):
        key = surface_key(self.session.references)
        if not key:
            return
        drafts = getattr(self.toolbox, "_retop_drafts", None)
        if drafts is None:
            drafts = self.toolbox._retop_drafts = {}
        drafts[key] = (self.session.references[:], self.session.target, self.current_draft())
        self.toolbox._retop_last_hp = key

    def current_draft(self):
        if self.viewport.mode is None:
            return self.pending_draft
        return self.viewport.mode, self.polygon_mode, self.viewport.corners[:], self.viewport.seeded

    def restore_reference(self, references):
        self.session.references = references
        key = surface_key(references)
        saved = getattr(self.toolbox, "_retop_drafts", {}).get(key)
        self.session.target = linked_target(key)
        self.pending_draft = saved[2] if saved else None
        if saved and self.session.target is None and saved[1] is not None and saved[1].isValid():
            self.session.target = saved[1]
        if self.pending_draft:
            self.polygon_mode = self.pending_draft[1]
            self.sync_buttons()
        names = [path.partialPathName() for path in references]
        self.labels["HP"].setText(names[0] if len(names) == 1 else f"Мешей: {len(names)}")
        self.labels["HP"].setToolTip("\n".join(names))
        target = self.session.target
        self.labels["LP"].setText(target.partialPathName() if target else "New mesh")
        self.labels["LP"].setToolTip(target.fullPathName() if target else "")

    def restore_last(self):
        key = getattr(self.toolbox, "_retop_last_hp", None)
        saved = getattr(self.toolbox, "_retop_drafts", {}).get(key)
        if saved and saved[0] and all(path.isValid() for path in saved[0]):
            self.restore_reference(saved[0])
            if self.pending_draft:
                self.run(self.activate, self.pending_draft[0])

    def sync_palette(self):
        anchor = getattr(self.toolbox, "_dock_scroll", None)
        if anchor is None:
            self.restore_strip()
            return
        if self.palette is None or self.palette.parentWidget() is not anchor.window():
            self.restore_strip()
            flags = QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint | QtCore.Qt.NoDropShadowWindowHint
            palette = self.palette = QtWidgets.QFrame(anchor.window(), flags)
            palette.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
            palette.setObjectName("modelPackRetopPalette")
            self.toolbox.destroyed.connect(palette.hide)
            self.toolbox.destroyed.connect(palette.deleteLater)
            palette.setStyleSheet(self.toolbox.styleSheet() + """
                QFrame#modelPackRetopPalette {
                    background: #282b30; border: 1px solid #464b53; border-radius: 6px;
                }
            """)
            layout = QtWidgets.QVBoxLayout(palette)
            layout.setContentsMargins(5, 5, 5, 5)
            layout.setSizeConstraint(QtWidgets.QLayout.SetFixedSize)
            layout.addWidget(self.tool_strip)
            self.tool_strip.show()
        host = self.palette
        if not (anchor.isVisible() and self.toolbox.isVisible() and self.isVisible()):
            host.hide()
            return
        host.adjustSize()
        corner = anchor.mapToGlobal(QtCore.QPoint(0, anchor.height()))
        screen = QtGui.QGuiApplication.screenAt(corner) or anchor.screen()
        bounds = screen.availableGeometry()
        x = corner.x() - host.width() - 6
        y = corner.y() - host.height() - 6
        selection = getattr(self.toolbox, "_selection_palette", None)
        if selection is not None and selection.isVisible():
            x = selection.geometry().left() - host.width() - 6
            if x < bounds.left():
                x = corner.x() - host.width() - 6
                y = selection.geometry().top() - host.height() - 6
        host.move(min(max(bounds.left(), x), bounds.right() - host.width() + 1),
                  min(max(bounds.top(), y), bounds.bottom() - host.height() + 1))
        if host.isHidden():
            host.show()
            host.raise_()

    def restore_strip(self):
        host, self.palette = self.palette, None
        if host is not None:
            host.hide()
            self.tool_strip.setParent(self)
            self.layout().addWidget(self.tool_strip, 2, 0, 1, 2, QtCore.Qt.AlignLeft)
            self.tool_strip.show()
            host.deleteLater()

    def sync_buttons(self):
        from model_pack_tool_icons import icon
        for label, button in self.tool_buttons.items():
            button.setChecked(label == self.viewport.mode)
        polygon = self.tool_buttons["Полигоны"]
        polygon.setIcon(icon(POLYGON_ICONS[self.polygon_mode]))
        mode = "N-угольники" if self.polygon_mode == "N-gon" else self.polygon_mode
        polygon.setToolTip(f"Полигоны · {mode}\nПКМ — сменить режим. Enter или двойной ЛКМ — завершить грань.")
        title = "Pause" if self.viewport.mode else "Resume"
        self.pause.setToolTip("Пауза — выбрать меш" if self.viewport.mode else "Продолжить ретопологию")
        self.pause.setAccessibleName(title)
        self.pause.setIcon(icon("Retop " + title))
        self.pause.setEnabled(bool(self.viewport.mode or (self.pending_draft and self.session.references)))

    def run(self, callback, *args):
        try:
            callback(*args)
        except (RuntimeError, ValueError) as error:
            cmds.warning(str(error))

    def bind(self, role):
        meshes = selected_meshes()
        if role == "LP" and len(meshes) != 1:
            raise ValueError("Выберите один меш LP.")
        reference = meshes if role == "HP" else self.session.references
        target = meshes[0] if role == "LP" else None
        if target is not None and any(path.node() == target.node() for path in reference):
            raise ValueError("Назначьте разные меши для HP и LP.")
        self.save_draft()
        self.stop()
        if role == "HP":
            self.restore_reference(reference)
            return
        self.session.target = target
        self.pending_draft = None
        remember_target(target, surface_key(reference))
        names = [path.partialPathName() for path in meshes]
        self.labels[role].setText(names[0] if len(names) == 1 else f"Мешей: {len(names)}")
        self.labels[role].setToolTip("\n".join(names))

    def clear_target(self):
        self.stop()
        self.session.target = None
        self.pending_draft = None
        self.labels["LP"].setText("New mesh")
        self.labels["LP"].setToolTip("")

    def stop(self):
        if self.viewport.mode is not None:
            self.pending_draft = self.current_draft()
        self.viewport.close()
        self.session.stop()
        for button in self.bind_buttons.values():
            button.setEnabled(True)
        self.sync_buttons()

    def activate(self, mode):
        self.viewport.enable(mode)
        try:
            self.session.start(native=True)
            self.sync_native_display()
        except Exception:
            self.viewport.close()
            raise
        finally:
            self.sync_buttons()
        if self.pending_draft and mode == self.pending_draft[0]:
            _, polygon_mode, corners, seeded = self.pending_draft
            if mode == "Полигоны" and self.polygon_mode == polygon_mode:
                if all(index is None for _, index in corners) or self.session.target is not None:
                    self.viewport.corners = corners[:]
                    self.viewport.seeded = seeded
            self.pending_draft = None
        for button in self.bind_buttons.values():
            button.setEnabled(False)

    def cycle_polygon_mode(self):
        if self.viewport.corners:
            raise ValueError("Завершите текущую грань или нажмите Esc перед сменой режима.")
        index = POLYGON_MODES.index(self.polygon_mode)
        self.polygon_mode = POLYGON_MODES[(index + 1) % len(POLYGON_MODES)]
        cmds.optionVar(stringValue=("ModelPack_RetopPolygonMode", self.polygon_mode))
        self.sync_buttons()
        if self.viewport.mode == "Полигоны":
            self.activate("Полигоны")


def toggle(toolbox):
    if getattr(toolbox, "_retop_panel", None) is not None:
        close(toolbox)
        return
    toolbox._prepare_tool(KIND)
    panel = toolbox._retop_panel = Panel(toolbox)
    toolbox.layout().addWidget(panel, toolbox._panel_row, 0, 1, 2)
    panel.show()
    panel.sync_palette()
    panel.restore_last()
    toolbox.retop_button.setChecked(True)
    toolbox._sync_panel_separator()
    toolbox.resize(toolbox.size().expandedTo(toolbox.sizeHint()))


def dispose_palette(widget):
    if isValid(widget):
        widget.hide()
        widget.deleteLater()


def close(toolbox):
    panel = getattr(toolbox, "_retop_panel", None)
    if panel is None:
        return
    toolbox._retop_panel = None
    try:
        panel.save_draft()
        panel.stop()
    finally:
        if panel.palette is not None:
            dispose_palette(panel.palette)
            panel.palette = None
        panel.hide()
        toolbox.layout().removeWidget(panel)
        panel.deleteLater()
        toolbox.retop_button.setChecked(False)
        if toolbox._active_tool == KIND:
            toolbox._active_tool = None
        toolbox._sync_panel_separator()
