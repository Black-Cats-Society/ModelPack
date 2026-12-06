"""Model Pack host for the initial native Maya Retop workflow."""

from math import atan2, floor

from maya import cmds, mel
from maya.api import OpenMaya as om, OpenMayaUI as omui
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid, wrapInstance

from model_pack_bevel.session import without_undo
from model_pack_nonplanar_hp import selected_meshes, world_mesh, world_surface
from model_pack_draft.core import intersect_plane, path_for, raycast, ui_distance
from model_pack_linear_shift.overlay import Canvas, Projection
from model_pack_retop_edit import commit as commit_stroke, update_points


KIND = "retop"
GUIDES = {
    "Узлы": "ЛКМ ставит точки. Shift + ЛКМ создаёт грань или закрывает треугольный проём LP.",
    "Полигоны": "ЛКМ по открытому ребру начинает соседний квад. Добавьте два угла. Ctrl+Z убирает последний угол, Esc отменяет набросок.",
    "Двигать пером": "ЛКМ двигает область внутри круга. Shift сглаживает, колесо меняет радиус.",
    "Отверстия": "ЛКМ на кнопке включает или выключает подсветку во всех инструментах. ПКМ включает закрытие отверстий кликом по контуру.",
    "Коллапс": "ЛКМ схлопывает одно ребро LP. Shift + ЛКМ схлопывает кольцо.",
    "Удалить": "Наведите на вершину, ребро или грань LP. ЛКМ удаляет подсвеченный компонент.",
    "Разрезать": "ЛКМ добавляет точки цепочки. Enter применяет разрез, Ctrl+Z убирает последнюю точку, Esc отменяет черновик.",
    "Сдвинуть": "Перетащите вершину LP. Отпустите у другой вершины, чтобы сшить их.",
    "Скользить": "ЛКМ перетаскивает вершину или ребро. Shift + ЛКМ на ребре сдвигает луп.",
}
PRECISE_EDGE_MODES = ("Разрезать", "Скользить", "Сдвинуть")
EDGE_CURSOR_MODES = (*PRECISE_EDGE_MODES, "Полигоны", "Коллапс", "Удалить")
EDGE_CURSOR_RADIUS = 28
VERTEX_SNAP_RADIUS = 12
EDGE_MODES = ("Отверстия", "Коллапс", *PRECISE_EDGE_MODES)
CUSTOM_MODES = ("Полигоны", "Двигать пером", "Удалить", *EDGE_MODES)
POLYGON_MODES = ("Quad Draw", "Треугольники", "N-gon")
POLYGON_COLORS = dict(zip(POLYGON_MODES, ("#00a8ed", "#f0a456", "#b68af1")))
POLYGON_ICONS = dict(zip(POLYGON_MODES, ("Retop Полигоны", "Retop Triangle", "Retop N-gon")))
TOOL_NAMES = dict(zip(
    ("Полигоны", "Узлы", "Штрихи", "Заполнить", "Разрезать", "Смарт ретопо",
     "Двигать пером", "Коллапс", "Удалить", "Скользить", "Отверстия", "Сдвинуть"),
    ("Polygons", "Points", "Strokes", "Fill", "Cut", "Smart Retopo",
     "Move Brush", "Collapse", "Delete", "Slide", "Holes", "Move Vertex"),
))
HP_LINK = "modelPackRetopHP"

TOOLS = (
    "Полигоны", "Узлы", "Штрихи", "Заполнить", "Разрезать", "Смарт ретопо",
    "Двигать пером", "Коллапс", "Удалить", "Скользить", "Отверстия", "Сдвинуть",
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


def vertex_connections(mesh, count):
    neighbors = [set() for _ in range(count)]
    borders = [set() for _ in range(count)]
    edge = om.MItMeshEdge(mesh)
    while not edge.isDone():
        a, b = edge.vertexId(0), edge.vertexId(1)
        neighbors[a].add(b)
        neighbors[b].add(a)
        if edge.onBoundary():
            borders[a].add(b)
            borders[b].add(a)
        edge.next()
    return neighbors, borders


def snap_positions(target, references):
    points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
    neighbors, _ = vertex_connections(target, len(points))
    surfaces = []
    for path in references:
        holder, geometry = world_mesh(path)
        tree = om.MMeshIntersector()
        tree.create(geometry)
        surfaces.append((holder, geometry, tree, om.MItMeshPolygon(path), {}))

    def nearest(point):
        candidates = [(index, tree.getClosestPoint(point))
                      for index, (_, _, tree, _, _) in enumerate(surfaces)]
        return min(candidates, key=lambda pair: (om.MPoint(pair[1].point) - point).length())

    hits = [nearest(point) for point in points]
    result = {}
    for vertex, point in enumerate(points):
        source, hit = hits[vertex]
        destination = om.MPoint(hit.point)
        adjacent = neighbors[vertex]
        if len(adjacent) >= 2:
            votes = [hits[index] for index in sorted(adjacent)]
            agreed = votes[0][0]
            if all(surface == agreed for surface, _ in votes):
                _, geometry, _, polygons, connections = surfaces[agreed]
                faces = {item.face for _, item in votes}
                # Follow the local HP faces voted for by LP neighbors.
                patches = []
                for face in faces:
                    patch = {face}
                    frontier = patch
                    for _ in range(3):
                        next_faces = set()
                        for current in frontier:
                            if current not in connections:
                                polygons.setIndex(current)
                                connections[current] = tuple(polygons.getConnectedFaces())
                            next_faces.update(connections[current])
                        frontier = next_faces - patch
                        patch.update(frontier)
                    patches.append(patch)
                local = set.union(*patches)
                if (source != agreed or hit.face not in local) and any(faces <= patch for patch in patches):
                    restricted = om.MMeshIntersector()
                    restricted.create(geometry, om.MMatrix(), sorted(local))
                    candidate = om.MPoint(restricted.getClosestPoint(point).point)
                    scale = max((points[index] - point).length() for index in adjacent)
                    if (candidate - destination).length() <= scale * 2:
                        destination = candidate
        if (destination - point).length() > 1e-8:
            result[vertex] = destination
    return result


def move_vertices(target, positions, label):
    if not positions:
        return
    name = target.fullPathName()
    cmds.undoInfo(openChunk=True, chunkName=label)
    try:
        for index, point in positions.items():
            cmds.move(*(ui_distance(v) for v in tuple(point)[:3]), f"{name}.vtx[{index}]",
                      absolute=True, worldSpace=True)
    finally:
        cmds.undoInfo(closeChunk=True)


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
                self.set_snap(True)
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

    def set_snap(self, enabled):
        with without_undo():
            if enabled:
                cmds.makeLive([path.fullPathName() for path in self.references])
            else:
                cmds.makeLive(none=True)
        self.owned_live = live_objects()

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
            if not tool.free_points_active():
                if len(path) >= 3:
                    painter.drawPolygon(path)
                elif len(path) == 2:
                    painter.drawPolyline(path)
            for point in path:
                painter.drawEllipse(point, 2, 2)
        if tool.edge_frame is not None:
            color = "#62e4ed" if tool.mode in PRECISE_EDGE_MODES else "#f2c599"
            painter.setPen(QtGui.QPen(QtGui.QColor(color), 2))
            painter.drawLine(*tool.edge_frame)
        for line, selected in tool.border_frame:
            painter.setPen(QtGui.QPen(QtGui.QColor("#ff7770" if selected else "#f13e48"),
                                      3.5 if selected else 2.0))
            painter.drawLine(*line)
        if tool.delete_frame:
            kind, shape = tool.delete_frame
            painter.setPen(QtGui.QPen(QtGui.QColor("#ff6460"), 2))
            if kind == "vtx":
                painter.setBrush(QtGui.QColor("#ff6460"))
                painter.drawEllipse(shape[0], 4, 4)
            elif kind == "e":
                painter.drawLine(*shape)
            else:
                painter.setBrush(QtGui.QColor(255, 80, 72, 65))
                painter.drawPolygon(QtGui.QPolygonF(shape))
        if tool.knife_markers:
            painter.setBrush(QtGui.QColor("#f2c599"))
            painter.setPen(QtCore.Qt.NoPen)
            for point in tool.knife_markers:
                painter.drawEllipse(point, 3, 3)
        if tool.cut_frame:
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 2.5))
            for line in tool.cut_frame:
                painter.drawLine(*line)
        if tool.mode in EDGE_CURSOR_MODES and tool.cursor is not None:
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.setPen(QtGui.QPen(QtGui.QColor("#e4d96e"), 1.2))
            radius = tool.panel.edge_radius
            painter.drawEllipse(QtCore.QPointF(tool.cursor), radius, radius)
            if tool.snap_marker:
                point, vertex = tool.snap_marker
                painter.setPen(QtGui.QPen(QtGui.QColor("#ff6660" if vertex else "#62e4ed"), 1.4))
                painter.drawEllipse(point, 5 if vertex else 3, 5 if vertex else 3)
        if tool.mode == "Двигать пером" and tool.cursor is not None:
            radius = tool.brush.get("radius", tool.panel.radius) if tool.brush else tool.panel.radius
            painter.setPen(QtGui.QPen(QtGui.QColor("#f2c599"), 1.5))
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.drawEllipse(QtCore.QPointF(tool.cursor), radius, radius)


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
        self.free_points = []
        self.hover = None
        self.brush = None
        self.brush_reference = None
        self.brush_surface = None
        self.brush_surface_callbacks = []
        self.tracking = None
        self.saved_cursor = None
        self.work_cursor = None
        self.frame = []
        self.frame_pending = False
        self.edit_pending = False
        self.generation = 0
        self.edge = None
        self.edge_frame = None
        self.snap_marker = None
        self.border_frame = []
        self.border_target = None
        self.border_geometry = None
        self.border_callbacks = []
        self.edge_pick = None
        self.edge_ring_hover = []
        self.detail = self.delete_pick = None
        self.knife = []
        self.knife_hover = None
        self.knife_markers = []
        self.cut_frame = []
        self.delete_frame = None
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
        self.brush_finish()
        self.clear_brush_surface()
        self.clear_border_geometry()
        self.generation += 1
        self.frame.clear()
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
        self.free_points.clear()
        self.edge = self.edge_frame = self.snap_marker = None
        self.border_frame.clear()
        self.edge_pick = None
        self.edge_ring_hover.clear()
        self.detail = self.delete_pick = None
        self.knife = []
        self.knife_hover = None
        self.knife_markers = []
        self.cut_frame.clear()
        self.delete_frame = None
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

    def free_points_active(self):
        return self.mode == "Узлы" and not self.panel.snap_enabled.isChecked()

    def holes_visible(self):
        return self.panel.show_holes or self.mode == "Отверстия"

    def sync_canvas(self):
        if self.widget is None or not isValid(self.widget):
            return
        needed = self.holes_visible() or self.mode in CUSTOM_MODES or self.free_points_active()
        if needed and self.canvas is None:
            self.canvas = RetopCanvas(self.widget, self)
            self.camera_timer.start()
        elif not needed and self.canvas is not None:
            self.canvas.close()
            self.canvas.deleteLater()
            self.canvas = None
            self.camera_timer.stop()
        if not self.holes_visible():
            self.clear_border_geometry()
        self.refresh()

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
        self.bind_view(view, widget)
        return True

    def bind_active_view(self):
        if self.widget is None or not isValid(self.widget):
            if cmds.about(batch=True):
                return
            view = omui.M3dView.active3dView()
            pointer = view.widget()
            if pointer:
                self.bind_view(view, wrapInstance(int(pointer), QtWidgets.QWidget))
        else:
            self.sync_canvas()

    def bind_view(self, view, widget):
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
        self.sync_canvas()

    def camera_key(self):
        target = self.panel.session.target
        transform = (tuple(target.inclusiveMatrix())
                     if self.holes_visible() and target is not None and target.isValid() else None)
        return (tuple(self.view.getCamera().inclusiveMatrix()), tuple(self.view.projectionMatrix()),
                self.widget.width(), self.widget.height(), self.widget.mapToGlobal(QtCore.QPoint()), transform)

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
            line = projection.line(*(point for point, _ in self.edge)) if self.edge else None
            self.edge_frame = tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line) if line else None
            self.snap_marker = None
            if (self.mode in EDGE_CURSOR_MODES and self.edge_pick and self.cursor is not None
                    and (self.mode != "Разрезать" or self.knife_hover)):
                _, phase, endpoints = self.edge_pick
                (a, va), (b, vb) = endpoints
                vertex = self.close_vertex(self.cursor, endpoints)
                point = (a if vertex == va else b) if vertex is not None else a + (b - a) * phase
                x, y, visible = projection.point(point)
                if visible:
                    self.snap_marker = QtCore.QPointF(x, height - 1 - y), vertex is not None
            if self.mode == "Полигоны":
                if self.hover is not None:
                    point, index = self.hover
                    x, y, visible = projection.point(point)
                    if visible:
                        self.snap_marker = QtCore.QPointF(x, height - 1 - y), index is not None
                elif self.edge and self.cursor is not None:
                    endpoint = min(self.edge, key=lambda pair: QtCore.QLineF(
                        self.screen(pair[0]), QtCore.QPointF(self.cursor)).length())
                    if self.close_vertex(self.cursor, self.edge) is not None:
                        self.snap_marker = self.screen(endpoint[0]), True
            self.border_frame = []
            self.cut_frame = []
            if self.edge_ring_hover:
                points, edges = self.edge_geometry() or ([], [])
                pairs = self.edge_ring_hover
                segments = [(points[edges[i][0]], points[edges[i][1]]) for i in pairs if i < len(edges)]
                for a, b in segments:
                    line = projection.line(a, b)
                    if line:
                        self.cut_frame.append(tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line))
            segments = self.detail.get("segments", []) if self.detail else []
            if self.detail and self.detail.get("destination") is not None:
                point = self.detail["points"][self.detail["destination"]]
                x, y, visible = projection.point(point)
                if visible:
                    self.snap_marker = QtCore.QPointF(x, height - 1 - y), True
            knife = self.knife + ([self.knife_hover] if self.knife_hover else [])
            self.knife_markers = [
                QtCore.QPointF(x, height - 1 - y)
                for point, _ in knife for x, y, visible in (projection.point(point),) if visible
            ]
            for a, b in segments + [(a[0], b[0]) for a, b in zip(knife, knife[1:])]:
                line = projection.line(a, b)
                if line:
                    self.cut_frame.append(tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line))
            self.delete_frame = None
            if self.delete_pick:
                _, kind, _, points = self.delete_pick
                shape = (projection.line(*points) if kind == "e" else projection.polygon(points))
                if shape:
                    self.delete_frame = kind, [QtCore.QPointF(x, height - 1 - y) for x, y in shape]
            if self.holes_visible():
                geometry = self.visible_border_geometry()
                if geometry:
                    points, edges = geometry
                    chosen = (set(self.border_loop(edges, self.edge_pick[0]))
                              if self.mode == "Отверстия" and self.edge_pick else set())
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
            self.delete_frame = None
            self.edge_frame = self.snap_marker = None
            self.knife_markers = []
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

    def view_ray(self, point):
        x = round(point.x() * self.view.portWidth() / self.widget.width())
        y = round((self.widget.height() - 1 - point.y()) * self.view.portHeight() / self.widget.height())
        origin, direction = om.MPoint(), om.MVector()
        self.view.viewToWorld(x, y, origin, direction)
        return origin, direction

    def hit(self, point, paths=None):
        origin, direction = self.view_ray(point)
        return raycast(origin, direction, paths or self.panel.session.references)

    def corner(self, cursor):
        snap = self.panel.snap_enabled.isChecked()
        hit = self.hit(cursor)
        if hit is None and (snap or not self.corners):
            return None
        target = self.panel.session.target
        if target is not None and target.isValid():
            points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
            if points:
                distance, index = min(
                    ((self.screen(point) - QtCore.QPointF(cursor)).manhattanLength(), i)
                    for i, point in enumerate(points))
                if distance <= 11:
                    near = (points[index] - hit.point).length() if hit else float("inf")
                    if hit and near <= max(hit.distance * 0.025, 1e-5):
                        return points[index], index
        if not snap:
            anchor = self.corners[0][0] if self.corners else hit.point
            normal = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
            point = intersect_plane(*self.view_ray(cursor), anchor, normal)
            return (point, None) if point is not None else None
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
            if distance <= self.panel.edge_radius and (edge_point-hit.point).length() <= max(
                    (points[a]-points[b]).length()*0.45, hit.distance*0.004):
                if nearest is None or distance < nearest[0]:
                    nearest = distance, [(points[b], b), (points[a], a)]
        return nearest[1] if nearest else None

    def draft_faces(self):
        # Maya's Quad Draw context renders the LP. Only a new face goes here.
        if self.free_points_active():
            for point in self.free_points:
                yield [point]
        elif self.mode == "Полигоны":
            corners = self.corners + ([self.hover] if self.hover else [])
            if corners:
                yield [point for point, _ in self.order_corners(corners)]

    def order_corners(self, corners):
        if self.seeded and len(corners) == 4:
            a, b, c, d = (point for point, _ in corners)
            if (b-d).length() + (a-c).length() < (b-c).length() + (a-d).length():
                return corners[:2] + [corners[3], corners[2]]
        return corners

    def clear_border_geometry(self):
        for callback in self.border_callbacks:
            try:
                om.MMessage.removeCallback(callback)
            except RuntimeError:
                pass
        self.border_callbacks.clear()
        self.border_target = None
        self.border_geometry = None

    def invalidate_border_geometry(self, *_):
        self.border_geometry = None
        self.refresh()

    def border_attribute_changed(self, message, *_):
        if message & (om.MNodeMessage.kAttributeSet | om.MNodeMessage.kConnectionMade |
                      om.MNodeMessage.kConnectionBroken):
            self.invalidate_border_geometry()

    def visible_border_geometry(self):
        target = self.panel.session.target
        if target is None or not target.isValid():
            self.clear_border_geometry()
            return None
        key = om.MDagPath(target), tuple(target.inclusiveMatrix())
        if self.border_target != key:
            self.clear_border_geometry()
            node = target.node()
            self.border_callbacks.append(om.MNodeMessage.addNodeDirtyCallback(
                node, self.invalidate_border_geometry))
            self.border_callbacks.append(om.MNodeMessage.addAttributeChangedCallback(
                node, self.border_attribute_changed))
            self.border_target = key
        if self.border_geometry is None:
            self.border_geometry = self.edge_geometry()
        return self.border_geometry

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
        precise = self.mode in EDGE_CURSOR_MODES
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
            if distance <= (self.panel.edge_radius if precise else 10):
                candidates.append((distance, index, phase, a, b))
        if candidates and precise:
            target = self.panel.session.target
            for _, index, phase, a, b in sorted(candidates):
                position = points[a] + (points[b] - points[a]) * phase
                start, end = screen[a][0], screen[b][0]
                location = start + (end - start) * phase
                # A ray directly on a silhouette can miss because of pixel rounding.
                for pixel in (location, location + QtCore.QPointF(1, 0), location - QtCore.QPointF(1, 0),
                              location + QtCore.QPointF(0, 1), location - QtCore.QPointF(0, 1)):
                    hit = self.hit(pixel, [target])
                    if hit and (position - hit.point).length() <= max(
                            (points[b] - points[a]).length() * .15, hit.distance * .001):
                        return index, phase, ((points[a], a), (points[b], b))
            return None
        if self.mode != "Отверстия" and candidates:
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

    def close_vertex(self, cursor, endpoints):
        distance, vertex = min((QtCore.QLineF(self.screen(point), QtCore.QPointF(cursor)).length(), index)
                               for point, index in endpoints)
        return vertex if distance <= VERTEX_SNAP_RADIUS else None

    def knife_point(self, pick, cursor):
        index, phase, endpoints = pick
        (a, va), (b, vb) = endpoints
        vertex = self.close_vertex(cursor, endpoints)
        target = self.panel.session.target
        iterator = om.MItMeshEdge(target)
        choices = {}
        if vertex is not None:
            vtx = om.MItMeshVertex(target)
            vtx.setIndex(vertex)
            for edge in vtx.getConnectedEdges():
                iterator.setIndex(edge)
                choices[edge] = (float(iterator.vertexId(1) == vertex), set(iterator.getConnectedFaces()))
            point = a if vertex == va else b
        else:
            iterator.setIndex(index)
            phase = max(.001, min(.999, phase))
            choices[index] = (phase, set(iterator.getConnectedFaces()))
            point = a + (b - a) * phase
        return point, choices

    @staticmethod
    def knife_path(points):
        if not points:
            return []
        paths = {edge: [(edge, phase)] for edge, (phase, _) in points[0][1].items()}
        for (start, a), (end, b) in zip(points, points[1:]):
            if (start - end).length() < 1e-8 or a.keys() & b.keys():
                return None
            paths = {edge: next((path + [(edge, phase)] for previous, path in paths.items()
                                if previous != edge and a[previous][1] & faces), None)
                     for edge, (phase, faces) in b.items()}
            paths = {edge: path for edge, path in paths.items() if path is not None}
        return next(iter(paths.values()), None)

    def update_knife_hover(self, pick):
        self.knife_hover = None
        if pick:
            candidate = self.knife_point(pick, self.cursor)
            if self.knife_path(self.knife + [candidate]):
                self.knife_hover = candidate

    def edit_snap_surfaces(self):
        if not self.panel.snap_enabled.isChecked():
            return []
        return [world_surface(path) for path in self.panel.session.references if path.isValid()]

    @staticmethod
    def snap_edit_positions(positions, surfaces):
        if not surfaces:
            return positions
        return {index: min((om.MPoint(tree.getClosestPoint(point).point) for _, tree in surfaces),
                           key=lambda candidate: (candidate - point).length())
                for index, point in positions.items()}

    def finish_knife(self):
        if len(self.knife) < 2:
            raise ValueError("Для разреза нужны хотя бы две точки.")
        target = self.panel.session.target
        if target is None or not target.isValid():
            return
        path = self.knife_path(self.knife)
        if path:
            surfaces = self.edit_snap_surfaces()
            before = om.MFnMesh(target).numVertices
            changed = False
            cmds.undoInfo(openChunk=True, chunkName="Retop Cut")
            try:
                cmds.polySplit(target.fullPathName(), insertpoint=path, constructionHistory=False)
                changed = True
                if surfaces:
                    points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
                    positions = {i: points[i] for i in range(before, len(points))}
                    move_vertices(target, self.snap_edit_positions(positions, surfaces), "Retop Cut")
            except Exception:
                cmds.undoInfo(closeChunk=True)
                if changed and cmds.undoInfo(query=True, state=True):
                    cmds.undo()
                raise
            else:
                cmds.undoInfo(closeChunk=True)
            self.knife.clear()
            self.knife_hover = None
            self.edge = None

    @staticmethod
    def slide_loop(target, seed):
        edge = om.MItMeshEdge(target)
        vertex = om.MItMeshVertex(target)
        visited, pending = {seed}, [seed]
        while pending:
            index = pending.pop()
            edge.setIndex(index)
            faces = set(edge.getConnectedFaces())
            ends = edge.vertexId(0), edge.vertexId(1)
            for index in ends:
                vertex.setIndex(index)
                across = []
                for other in vertex.getConnectedEdges():
                    if other in visited:
                        continue
                    edge.setIndex(other)
                    if not (faces & set(edge.getConnectedFaces())):
                        across.append(other)
                if len(across) == 1:
                    visited.add(across[0])
                    pending.append(across[0])
        return visited

    def start_detail(self, target, pick, loop=False):
        points, edges = self.edge_geometry()
        edge, _, endpoints = pick
        vertex = None if loop else self.close_vertex(self.cursor, endpoints)
        selected_edges = (self.slide_loop(target, edge) if loop else {edge}) if vertex is None else set()
        vertices = {v for i in selected_edges for v in edges[i][:2]} if vertex is None else {vertex}
        mesh_vertex = om.MItMeshVertex(target)
        rails = {}
        for index in vertices:
            mesh_vertex.setIndex(index)
            rails[index] = tuple(v for v in mesh_vertex.getConnectedVertices() if v not in vertices)
        screen = {i: self.screen(points[i]) for i in vertices | {i for ns in rails.values() for i in ns}}
        self.detail = dict(target=target, rails=rails, points=points, screen=screen,
                           press=QtCore.QPointF(self.cursor), edges=tuple(edges[i][:2] for i in selected_edges))

    def start_vertex_move(self, target, pick):
        vertex = self.close_vertex(self.cursor, pick[2])
        if vertex is None:
            return
        points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
        iterator = om.MItMeshVertex(target)
        iterator.setIndex(vertex)
        origin = om.MPoint(points[vertex])
        camera = om.MFnCamera(self.view.getCamera())
        self.detail = dict(target=target, points=points, vertex=vertex, origin=origin,
                           neighbors=tuple(iterator.getConnectedVertices()),
                           press=QtCore.QPointF(self.cursor), normal=camera.viewDirection(om.MSpace.kWorld))

    def move_vertex(self, gesture, cursor):
        gesture.pop("destination", None)
        gesture["positions"] = {}
        gesture["segments"] = []
        cursor = QtCore.QPointF(cursor)
        if (cursor - gesture["press"]).manhattanLength() < 3:
            return
        cursor += self.screen(gesture["origin"]) - gesture["press"]
        ray = self.view_ray(cursor)
        point = intersect_plane(*ray, gesture["origin"], gesture["normal"])
        if self.panel.snap_enabled.isChecked():
            hit = self.hit(cursor)
            if hit is None:
                return
            point = hit.point
        if point is None:
            return
        rim = intersect_plane(*self.view_ray(cursor + QtCore.QPointF(VERTEX_SNAP_RADIUS, 0)),
                              point, gesture["normal"])
        if rim is None:
            return
        reach = (rim - point).length()
        points = gesture["points"]
        vertex = gesture["vertex"]
        candidates = []
        for i, neighbor in enumerate(points):
            if i != vertex and (neighbor - point).length() <= reach:
                pixels = QtCore.QLineF(self.screen(neighbor), cursor).length()
                if pixels <= VERTEX_SNAP_RADIUS:
                    candidates.append((pixels, (neighbor - point).length(), i))
        if candidates:
            destination = min(candidates)[2]
            gesture["destination"] = destination
            point = points[destination]
        gesture["positions"][vertex] = point
        gesture["segments"] = [(points[i], point) for i in gesture["neighbors"]]

    @staticmethod
    def finish_vertex_move(target, positions, destination):
        if not positions:
            return
        if destination is None:
            move_vertices(target, positions, "Retop Move Vertex")
            return
        source = next(iter(positions))
        name = target.fullPathName()
        changed = False
        cmds.undoInfo(openChunk=True, chunkName="Retop Weld Vertex")
        try:
            move_vertices(target, positions, "Retop Move Vertex")
            changed = True
            cmds.polyMergeVertex(f"{name}.vtx[{source}]", f"{name}.vtx[{destination}]",
                                 alwaysMergeTwoVertices=True, constructionHistory=False, texture=False)
        except Exception:
            cmds.undoInfo(closeChunk=True)
            if changed and cmds.undoInfo(query=True, state=True):
                cmds.undo()
            raise
        else:
            cmds.undoInfo(closeChunk=True)

    def move_detail(self, cursor):
        gesture = self.detail
        if "vertex" in gesture:
            self.move_vertex(gesture, cursor)
            return
        delta = QtCore.QPointF(cursor) - gesture["press"]
        positions = {}
        points, screen = gesture["points"], gesture["screen"]
        if delta.manhattanLength() >= 3:
            for index, neighbors in gesture["rails"].items():
                candidates = []
                for neighbor in neighbors:
                    direction = screen[neighbor] - screen[index]
                    length = QtCore.QLineF(QtCore.QPointF(), direction).length()
                    if length > 1:
                        along = QtCore.QPointF.dotProduct(delta, direction) / length
                        if along > 0:
                            candidates.append((along, neighbor, min(.98, along / length)))
                if candidates:
                    _, neighbor, phase = max(candidates)
                    positions[index] = points[index] + (points[neighbor] - points[index]) * phase
        gesture["positions"] = positions
        gesture["segments"] = ([(positions.get(a, points[a]), positions.get(b, points[b]))
                                for a, b in gesture["edges"]] if gesture["edges"]
                               else [(points[i], point) for i, point in positions.items()])

    def finish_detail(self):
        gesture, self.detail = self.detail, None
        if not gesture:
            return
        target = gesture["target"]
        if target.isValid() and target == self.panel.session.target:
            if om.MFnMesh(target).numVertices == len(gesture["points"]):
                positions = gesture.get("positions")
                if positions:
                    if "vertex" in gesture:
                        self.finish_vertex_move(target, positions, gesture.get("destination"))
                    else:
                        move_vertices(target, self.snap_edit_positions(positions, self.edit_snap_surfaces()), "Retop Slide")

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

    def edit_edge(self, target, mode, pick, ring_collapse=False):
        if target is None or not target.isValid() or target != self.panel.session.target:
            return
        index = pick[0]
        _, edges = self.edge_geometry()
        if not 0 <= index < len(edges) or tuple(sorted(edges[index][:2])) != tuple(
                sorted(pair[1] for pair in pick[2])):
            raise ValueError("Топология LP изменилась. Выберите ребро заново.")
        name = target.fullPathName()
        component = f"{name}.e[{index}]"
        if mode == "Отверстия":
            if not self.border_loop(edges, index):
                raise ValueError("Нужен простой замкнутый контур LP.")
            cmds.polyCloseBorder(component, constructionHistory=False)
        elif mode == "Коллапс":
            components = ([f"{name}.e[{edge}]" for edge in self.split_ring(target, edges, index)]
                          if ring_collapse else component)
            cmds.polyCollapseEdge(components, constructionHistory=False)
        self.edge_pick = self.edge = None
        self.edge_ring_hover = []

    def pick_delete_component(self, cursor):
        target = self.panel.session.target
        if target is None or not target.isValid():
            return None
        hit = self.hit(cursor, [target])
        if hit is None:
            return None
        face = om.MItMeshPolygon(target)
        face.setIndex(hit.face)
        points = face.getPoints(om.MSpace.kWorld)
        screen = {index: self.screen(point) for index, point in zip(face.getVertices(), points)}
        cursor = QtCore.QPointF(cursor)
        vertex = min(screen, key=lambda index: (screen[index] - cursor).manhattanLength())
        if QtCore.QLineF(screen[vertex], cursor).length() <= min(8, self.panel.edge_radius * .4):
            point = om.MFnMesh(target).getPoint(vertex, om.MSpace.kWorld)
            return target, "vtx", vertex, [point]
        edge = om.MItMeshEdge(target)
        candidates = []
        for index in face.getEdges():
            edge.setIndex(index)
            a, b = screen[edge.vertexId(0)], screen[edge.vertexId(1)]
            delta = b - a
            length = QtCore.QPointF.dotProduct(delta, delta)
            if length > 0.:
                phase = max(0., min(1., QtCore.QPointF.dotProduct(cursor - a, delta) / length))
                distance = QtCore.QLineF(a + delta * phase, cursor).length()
                candidates.append((distance, index))
        if candidates:
            distance, index = min(candidates)
            if distance <= min(9, self.panel.edge_radius * .45):
                edge.setIndex(index)
                return target, "e", index, [edge.point(i, om.MSpace.kWorld) for i in (0, 1)]
        return target, "f", hit.face, [om.MPoint(point) for point in points]

    def delete_component(self, pick):
        target, kind, index, _ = pick
        if not target.isValid() or target != self.panel.session.target:
            return
        name = target.fullPathName()
        component = f"{name}.{kind}[{index}]"
        if kind == "f":
            cmds.delete(component)
        elif kind == "e":
            edge = om.MItMeshEdge(target)
            edge.setIndex(index)
            if edge.onBoundary():
                cmds.delete([f"{name}.f[{i}]" for i in edge.getConnectedFaces()])
            else:
                cmds.polyDelEdge(component, cleanVertices=True, constructionHistory=False)
        else:
            vertex = om.MItMeshVertex(target)
            vertex.setIndex(index)
            edges = vertex.getConnectedEdges()
            faces = vertex.getConnectedFaces()
            mesh = om.MFnMesh(target)
            if len(edges) == 2 and faces and all(len(mesh.getPolygonVertices(i)) > 3 for i in faces):
                cmds.polyDelVertex(component, constructionHistory=False)
            elif vertex.onBoundary():
                cmds.delete([f"{name}.f[{i}]" for i in faces])
            else:
                cmds.polyDelEdge([f"{name}.e[{i}]" for i in edges],
                                 cleanVertices=True, constructionHistory=False)
        self.delete_pick = None

    def add_free_point(self, cursor):
        origin, direction = self.view_ray(cursor)
        camera = om.MFnCamera(self.view.getCamera())
        normal = camera.viewDirection(om.MSpace.kWorld)
        if self.free_points:
            anchor = self.free_points[0]
        else:
            hit = self.hit(cursor)
            anchor = hit.point if hit else camera.eyePoint(om.MSpace.kWorld) + normal * camera.centerOfInterest
        point = intersect_plane(origin, direction, anchor, normal)
        if point is not None and all((point - other).length() > 1e-8 for other in self.free_points):
            self.free_points.append(point)

    def finish_free_points(self, cursor):
        if len(self.free_points) < 3:
            return
        cursor = QtCore.QPointF(cursor)
        screen = [self.screen(point) for point in self.free_points]
        indices = sorted(range(len(screen)), key=lambda index: (screen[index] - cursor).manhattanLength())[:4]
        center = sum((screen[index] for index in indices), QtCore.QPointF()) / len(indices)
        ordered = sorted(indices, key=lambda index: atan2(screen[index].y() - center.y(),
                                                         screen[index].x() - center.x()))
        self.create_face([(self.free_points[index], None) for index in ordered])
        for index in sorted(ordered, reverse=True):
            del self.free_points[index]

    def create_face(self, corners=None):
        if corners is None:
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

    def clear_brush_surface(self):
        for callback in self.brush_surface_callbacks:
            try:
                om.MMessage.removeCallback(callback)
            except RuntimeError:
                pass
        self.brush_surface_callbacks.clear()
        self.brush_reference = None
        self.brush_surface = None

    def brush_surface_for(self, path):
        reference = (om.MDagPath(path), tuple(path.inclusiveMatrix()))
        if self.brush_reference != reference:
            self.clear_brush_surface()
            node = path.node()
            self.brush_surface_callbacks.append(
                om.MNodeMessage.addNodeDirtyCallback(node, self.invalidate_brush_surface))
            self.brush_surface_callbacks.append(
                om.MNodeMessage.addAttributeChangedCallback(node, self.brush_surface_attribute_changed))
            self.brush_reference = reference
        if self.brush_surface is None:
            self.brush_surface = world_surface(path)
        return self.brush_surface

    def invalidate_brush_surface(self, *_):
        self.brush_surface = None

    def brush_surface_attribute_changed(self, message, *_):
        if message & (om.MNodeMessage.kAttributeSet | om.MNodeMessage.kConnectionMade |
                      om.MNodeMessage.kConnectionBroken):
            self.invalidate_brush_surface()

    def brush_start(self, cursor, smooth):
        target = self.panel.session.target
        snap = self.panel.snap_enabled.isChecked()
        if target is None or not target.isValid():
            cmds.warning("Назначьте или создайте LP перед работой кистью.")
            return
        lp_hit = self.hit(cursor, [target])
        hp_hit = self.hit(cursor) if snap else None
        hit = lp_hit or hp_hit
        if hit is None:
            return
        surface = None
        if snap:
            if hp_hit is not None:
                surface = self.brush_surface_for(hp_hit.path)
            else:
                surfaces = [world_surface(path) for path in self.panel.session.references if path.isValid()]
                if surfaces:
                    surface = min(surfaces, key=lambda item: (
                        om.MPoint(item[1].getClosestPoint(hit.point).point) - hit.point).length())
        radius = self.panel.radius
        points = om.MFnMesh(target).getPoints(om.MSpace.kWorld)
        camera = om.MFnCamera(self.view.getCamera())
        normal = camera.viewDirection(om.MSpace.kWorld)
        cursor = QtCore.QPointF(cursor)
        origin, horizontal, vertical = (
            intersect_plane(*self.view_ray(cursor + offset), hit.point, normal)
            for offset in (QtCore.QPointF(), QtCore.QPointF(radius, 0), QtCore.QPointF(0, radius))
        )
        if origin is None or horizontal is None or vertical is None:
            return
        reach = (horizontal - origin).length()
        if reach <= 1e-8:
            return
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        if smooth:
            self.brush = dict(target=target, smooth=True, points=points, preview={}, applied={},
                              normals={}, last=cursor, normal=normal, reach=reach, projection=projection,
                              radius=radius, surface=surface, projection_gaps={}, tiles={}, pixels={},
                              neighbors={}, border={}, snap=snap, anchor=hit.point)
            for index, point in enumerate(points):
                self.index_relax_point(self.brush, index, point)
            return
        reach_squared = reach * reach
        radius_squared = radius * radius
        candidates = {}
        for index, point in enumerate(points):
            offset = point - hit.point
            depth = offset * normal
            spatial_squared = offset * offset
            if spatial_squared >= reach_squared or abs(depth) >= reach * .55:
                continue
            x, y, _ = projection.point(point)
            distance_squared = ((x - cursor.x())**2 + (projection.height - 1 - y - cursor.y())**2) / radius_squared
            influence = 1. - max(spatial_squared / reach_squared, distance_squared)
            if influence > 0.:
                candidates[index] = influence**2, depth

        if not candidates:
            return
        seed = min(candidates, key=lambda index: (points[index] - hit.point).length())
        selected = {seed}
        todo = [seed]
        vertex = om.MItMeshVertex(target)
        while todo:
            index = todo.pop()
            vertex.setIndex(index)
            for other in vertex.getConnectedVertices():
                if other in candidates and other not in selected:
                    selected.add(other)
                    todo.append(other)

        camera_depth = (hit.point - camera.eyePoint(om.MSpace.kWorld)) * normal
        perspective = not camera.isOrtho and camera_depth > 1e-8
        weights = {}
        for index in selected:
            weight, depth = candidates[index]
            scale = 1. + depth / camera_depth if perspective else 1.
            weights[index] = weight * scale
        self.brush = dict(target=target, smooth=False, points=points, preview={}, applied={},
                          origin=cursor, selected=weights, normal=normal, reach=reach,
                          projection=projection, radius=radius,
                          horizontal=(horizontal - origin) / radius, vertical=(vertical - origin) / radius,
                          surface=surface, projection_gaps={})

    def brush_move(self, cursor):
        stroke = self.brush
        stroke["cursor"] = QtCore.QPointF(cursor)
        if stroke.get("preview_pending"):
            return
        stroke["preview_pending"] = True

        def apply():
            if self.brush is stroke:
                self.panel.run(self.update_brush, stroke)

        QtCore.QTimer.singleShot(0, self, apply)

    def update_brush(self, stroke, preview=True):
        stroke["preview_pending"] = False
        cursor = stroke.pop("cursor", None)
        if cursor is None:
            return
        if stroke["smooth"]:
            self.relax_move(stroke, cursor)
        else:
            delta = cursor - stroke["origin"]
            offset = stroke["horizontal"] * delta.x() + stroke["vertical"] * delta.y()
            # A projection can miss after crossing the HP silhouette. Keep the
            # last accepted position instead of reverting the live mesh.
            positions = stroke["preview"].copy()
            for index, weight in stroke["selected"].items():
                point = stroke["points"][index] + offset * weight
                projected = self.brush_project(stroke, index, point)
                if projected is not None:
                    positions[index] = projected
            stroke["preview"] = positions
        if preview:
            self.apply_brush_preview(stroke)

    @staticmethod
    def brush_gap(stroke, index):
        gaps = stroke["projection_gaps"]
        if index not in gaps:
            original = stroke["points"][index]
            _, tree = stroke["surface"]
            gaps[index] = (om.MPoint(tree.getClosestPoint(original).point) - original).length()
        return gaps[index]

    @staticmethod
    def brush_project(stroke, index, point):
        if stroke["surface"] is None:
            return point
        _, tree = stroke["surface"]
        hit = om.MPoint(tree.getClosestPoint(point).point)
        gap = (hit - point).length()
        limit = stroke["reach"] * .35
        if gap <= limit or gap <= Viewport.brush_gap(stroke, index) + limit:
            return hit
        return None

    def apply_brush_preview(self, stroke):
        target = stroke["target"]
        if not target.isValid():
            return
        mesh = om.MFnMesh(target)
        if mesh.numVertices != len(stroke["points"]):
            return
        changes = {}
        for index, point in stroke["preview"].items():
            if index not in stroke["applied"] or stroke["applied"][index] != point:
                changes[index] = point
        for index in stroke["applied"].keys() - stroke["preview"].keys():
            changes[index] = stroke["points"][index]
        if changes:
            update_points(target, changes)
            stroke["applied"] = stroke["preview"].copy()
            self.refresh_brush_view()

    def refresh_brush_view(self):
        if isinstance(self.view, omui.M3dView):
            self.view.scheduleRefresh()

    def relax_move(self, stroke, cursor):
        radius = stroke["radius"]
        start = stroke["last"]
        delta = cursor - start
        distance = QtCore.QLineF(start, cursor).length()
        if distance < 1:
            return
        spacing = min(6., max(2., radius * .12))
        steps = min(4, max(1, round(distance / spacing)))
        for i in range(1, steps + 1):
            self.relax_stamp(stroke, start + delta * (i / steps), radius)
        stroke["last"] = cursor

    @staticmethod
    def index_relax_point(stroke, index, point):
        projection = stroke["projection"]
        x, y, _ = projection.point(point)
        y = projection.height - 1 - y
        size = stroke["radius"]
        tile = floor(x / size), floor(y / size)
        previous = stroke["pixels"].get(index)
        if previous is not None and previous[2] != tile:
            stroke["tiles"][previous[2]].discard(index)
        stroke["tiles"].setdefault(tile, set()).add(index)
        stroke["pixels"][index] = x, y, tile

    def relax_vertices(self, stroke, center, radius):
        target = stroke["target"]
        hit = self.hit(center, [target])
        if hit is None and stroke["snap"]:
            hit = self.hit(center)
        if hit is None:
            return {}
        rim = intersect_plane(*self.view_ray(center + QtCore.QPointF(radius, 0)),
                              hit.point, stroke["normal"])
        if rim is None:
            return {}
        reach = (rim - hit.point).length()
        if reach <= 1e-8 or abs((hit.point - stroke["anchor"]) * stroke["normal"]) > reach * 1.5:
            return {}
        stroke["reach"] = reach
        stroke["anchor"] = hit.point
        x, y = center.x(), center.y()
        tiles = stroke["tiles"]
        # Search beyond the visible circle to reach the next vertices during
        # the same stroke. Only vertices inside the circle get any weight.
        margin = radius * 1.25
        candidates = {}
        for tx in range(floor((x - margin) / radius), floor((x + margin) / radius) + 1):
            for ty in range(floor((y - margin) / radius), floor((y + margin) / radius) + 1):
                for index in tiles.get((tx, ty), ()):
                    px, py, _ = stroke["pixels"][index]
                    distance = (px - x)**2 + (py - y)**2
                    if distance >= margin**2:
                        continue
                    point = stroke["preview"].get(index, stroke["points"][index])
                    offset = point - hit.point
                    if offset * offset <= (reach * 1.25)**2 and abs(offset * stroke["normal"]) <= reach * .55:
                        candidates[index] = distance, offset * offset
        if not candidates:
            return {}
        seed = min(candidates, key=lambda index: (candidates[index][1], index))
        selected = {seed}
        pending = [seed]
        vertex = om.MItMeshVertex(target)
        edge = om.MItMeshEdge(target)
        while pending:
            index = pending.pop()
            if index not in stroke["neighbors"]:
                vertex.setIndex(index)
                stroke["neighbors"][index] = tuple(vertex.getConnectedVertices())
                boundary = []
                if vertex.onBoundary():
                    for edge_index in vertex.getConnectedEdges():
                        edge.setIndex(edge_index)
                        if edge.onBoundary():
                            a, b = edge.vertexId(0), edge.vertexId(1)
                            boundary.append(b if a == index else a)
                stroke["border"][index] = boundary
            for other in stroke["neighbors"][index]:
                if other in candidates and other not in selected:
                    selected.add(other)
                    pending.append(other)
        return {index: candidates[index][0] for index in selected if candidates[index][0] < radius**2}

    def relax_stamp(self, stroke, center, radius):
        points = stroke["points"]
        preview = stroke["preview"]
        updates = {}
        for index, distance_squared in self.relax_vertices(stroke, center, radius).items():
            point = preview.get(index, points[index])
            neighbors = stroke["neighbors"][index]
            border = stroke["border"][index]
            if not neighbors or distance_squared >= radius**2 or (border and len(border) != 2):
                continue
            if index not in stroke["normals"]:
                if stroke["surface"] is None:
                    stroke["normals"][index] = stroke["normal"]
                else:
                    _, tree = stroke["surface"]
                    stroke["normals"][index] = om.MVector(tree.getClosestPoint(point).normal)
            normal = stroke["normals"][index]
            if normal is None:
                continue
            if border:
                a, b = (preview.get(n, points[n]) - point for n in border)
                if a.normal() * b.normal() > -.5:
                    continue
                axis = (b-a).normal()
                offset = axis * (((a+b)*.5) * axis)
            else:
                offset = sum((preview.get(n, points[n]) - point for n in neighbors), om.MVector()) / len(neighbors)
            tangent = offset - normal * (offset * normal)
            weight = .32 * (1. - distance_squared / radius**2)**2
            offset = tangent * weight
            if offset * offset < 1e-16:
                continue
            candidate = point + offset
            projected = self.brush_project(stroke, index, candidate)
            if projected is not None:
                limit = max(offset.length() * 3., 1e-5)
                if (projected - point).length() <= limit or (stroke["surface"] is not None and
                        (projected - point).length() <= Viewport.brush_gap(stroke, index) + limit):
                    updates[index] = projected
        stroke["preview"].update(updates)
        for index, point in updates.items():
            self.index_relax_point(stroke, index, point)

    def brush_finish(self, commit=True):
        stroke, self.brush = self.brush, None
        if not stroke or not stroke["target"].isValid():
            return
        target = stroke["target"]
        if om.MFnMesh(target).numVertices != len(stroke["points"]):
            return
        try:
            if commit:
                self.update_brush(stroke, preview=False)
                points = stroke["points"]
                after = {index: point for index, point in stroke["preview"].items()
                         if (point - points[index]).length() > 1e-8}
                if after:
                    before = {index: om.MPoint(points[index]) for index in after}
                    restored = {index: points[index] for index in stroke["applied"].keys() - after.keys()}
                    update_points(target, restored)
                    commit_stroke(target, before, after)
                    self.refresh_brush_view()
                    return
        except RuntimeError:
            stroke["preview"] = {}
            self.apply_brush_preview(stroke)
            raise
        stroke["preview"] = {}
        self.apply_brush_preview(stroke)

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
            if self.holes_visible():
                self.invalidate_border_geometry()
            else:
                self.refresh()

        QtCore.QTimer.singleShot(0, self, apply)

    def resize_cursor(self, wheel_delta):
        if self.mode == "Двигать пером":
            field, limit = "radius", 350
        elif self.mode in EDGE_CURSOR_MODES:
            field, limit = "edge_radius", 160
        else:
            return False
        radius = max(8, min(limit, round(getattr(self.panel, field) * 1.15 ** (wheel_delta / 120))))
        setattr(self.panel, field, radius)
        setattr(self.panel.toolbox, "_retop_" + field, radius)
        return True

    def triangular_opening_at(self, cursor):
        geometry = self.edge_geometry()
        if geometry is None:
            return None
        points, edges = geometry
        border = [dict() for _ in points]
        for index, (a, b, boundary) in enumerate(edges):
            if boundary:
                border[a][b] = border[b][a] = index
        origin, direction = self.view_ray(cursor)
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        candidates = []
        for a, neighbors in enumerate(border):
            if len(neighbors) != 2:
                continue
            b, c = neighbors
            if a > min(b, c) or len(border[b]) != 2 or len(border[c]) != 2 or c not in border[b]:
                continue
            screen = [projection.point(points[i]) for i in (a, b, c)]
            if not all(visible for _, _, visible in screen):
                continue
            triangle = QtGui.QPolygonF([QtCore.QPointF(x, projection.height - 1 - y) for x, y, _ in screen])
            if not triangle.containsPoint(QtCore.QPointF(cursor), QtCore.Qt.OddEvenFill):
                continue
            normal = (points[b] - points[a]) ^ (points[c] - points[a])
            point = intersect_plane(origin, direction, points[a], normal)
            if point is not None:
                candidates.append(((point - origin).length(), neighbors[b]))
        if not candidates:
            return None
        distance, index = min(candidates)
        lp_hit = self.hit(cursor, [self.panel.session.target])
        if lp_hit and lp_hit.distance < distance - max(1e-5, distance * .0001):
            return None
        return index

    def close_points_opening(self, target, edge):
        if target.isValid() and self.panel.session.target == target:
            cmds.polyCloseBorder(f"{target.fullPathName()}.e[{edge}]", constructionHistory=False)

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
            if (self.mode == "Узлы" and kind == QtCore.QEvent.MouseButtonPress
                    and event.button() == QtCore.Qt.LeftButton
                    and event.modifiers() & QtCore.Qt.ShiftModifier
                    and not event.modifiers() & (QtCore.Qt.AltModifier | QtCore.Qt.ControlModifier)
                    and self.attach(point, watched)):
                cursor = self.widget.mapFromGlobal(point)
                edge = self.triangular_opening_at(cursor)
                if edge is not None:
                    target = self.panel.session.target
                    self.queue_edit(lambda: self.close_points_opening(target, edge))
                    return True
            if self.mode not in CUSTOM_MODES and not self.free_points_active():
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
                    and self.mode == "Разрезать" and self.knife
                    and event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)
                    and self.widget is not None and isValid(self.widget)
                    and watched.window() is self.widget.window()
                    and not isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                                 QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))):
                # Claim the shortcut before Maya's Quad Draw consumes Enter.
                event.accept()
                if kind == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                    self.queue_edit(self.finish_knife)
                return True
            if (kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                    and ((self.mode == "Полигоны" and self.corners) or (self.mode == "Разрезать" and self.knife)
                         or (self.free_points_active() and self.free_points))
                    and not isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                                 QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))
                    and self.widget is not None and isValid(self.widget)
                    and watched.window() is self.widget.window()
                    and self.widget.rect().contains(self.widget.mapFromGlobal(point))
                    and event.matches(QtGui.QKeySequence.Undo)):
                if kind == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                    if self.free_points_active():
                        self.free_points.pop()
                    elif self.mode == "Разрезать":
                        self.knife.pop()
                        self.knife_hover = None
                    elif self.seeded and len(self.corners) == 2:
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
                    if self.brush:
                        self.queue_edit(self.brush_finish)
                    self.detail = self.delete_pick = None
                    self.refresh()
                return False
            self.cursor = self.widget.mapFromGlobal(point)
            if kind == QtCore.QEvent.KeyPress:
                if event.key() == QtCore.Qt.Key_Escape:
                    self.free_points.clear()
                    self.corners.clear()
                    self.hover = None
                    if self.brush:
                        self.queue_edit(lambda: self.brush_finish(commit=False))
                    self.seeded = False
                    self.edge = None
                    self.detail = self.delete_pick = None
                    self.knife.clear()
                    self.knife_hover = None
                elif event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and self.mode == "Полигоны":
                    self.queue_edit(self.create_face)
                else:
                    return False
            elif event.modifiers() & (QtCore.Qt.AltModifier | QtCore.Qt.ControlModifier):
                if kind == QtCore.QEvent.MouseMove:
                    self.restore_cursor()
                    self.hover = self.edge = None
                    self.edge_pick = None
                    self.delete_pick = None
                    self.knife_hover = None
                    self.refresh()
                return False
            elif kind == QtCore.QEvent.Wheel:
                if not self.resize_cursor(event.angleDelta().y()):
                    return False
            elif kind == QtCore.QEvent.MouseMove:
                if self.free_points_active():
                    self.set_work_cursor(True)
                elif self.mode == "Полигоны":
                    self.edge = None if self.corners else self.boundary_at(self.cursor)
                    self.hover = None if self.edge else self.corner(self.cursor)
                    self.set_work_cursor(self.edge is not None or self.hover is not None)
                elif self.mode == "Удалить":
                    self.delete_pick = self.pick_delete_component(self.cursor)
                    self.set_work_cursor(self.delete_pick is not None)
                elif self.mode in EDGE_MODES:
                    if self.detail:
                        self.move_detail(self.cursor)
                    else:
                        self.edge_pick = self.pick_edit_edge(self.cursor)
                        if self.mode == "Разрезать":
                            self.update_knife_hover(self.edge_pick)
                        elif self.mode == "Сдвинуть" and self.edge_pick and self.close_vertex(
                                self.cursor, self.edge_pick[2]) is None:
                            self.edge_pick = None
                        self.edge = (self.edge_pick[2] if self.edge_pick and
                                     self.mode != "Отверстия" else None)
                        self.edge_ring_hover = []
                        if (self.edge_pick and self.mode == "Коллапс" and
                                event.modifiers() & QtCore.Qt.ShiftModifier):
                            _, edges = self.edge_geometry()
                            self.edge_ring_hover = self.split_ring(
                                self.panel.session.target, edges, self.edge_pick[0])
                    self.set_work_cursor(self.detail is not None or self.edge_pick is not None)
                elif self.brush:
                    self.brush_move(self.cursor)
                    self.set_work_cursor(True)
                else:
                    target = self.panel.session.target
                    paths = None if self.panel.snap_enabled.isChecked() else [target]
                    self.set_work_cursor(target is not None and target.isValid()
                                         and self.hit(self.cursor, paths) is not None)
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
                if self.free_points_active():
                    cursor = QtCore.QPointF(self.cursor)
                    if event.modifiers() & QtCore.Qt.ShiftModifier:
                        self.queue_edit(lambda: self.finish_free_points(cursor))
                    else:
                        self.add_free_point(cursor)
                elif self.mode == "Полигоны":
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
                elif self.mode == "Удалить":
                    pick = self.pick_delete_component(self.cursor)
                    if pick:
                        self.queue_edit(lambda: self.delete_component(pick))
                elif self.mode in EDGE_MODES:
                    pick = self.pick_edit_edge(self.cursor)
                    if pick:
                        target, mode = self.panel.session.target, self.mode
                        if mode == "Разрезать":
                            self.update_knife_hover(pick)
                            if self.knife_hover:
                                self.knife.append(self.knife_hover)
                                self.knife_hover = None
                                self.widget.setFocus(QtCore.Qt.MouseFocusReason)
                        elif mode == "Сдвинуть":
                            self.start_vertex_move(target, pick)
                        elif mode == "Скользить":
                            self.start_detail(target, pick, bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                        else:
                            ring = mode == "Коллапс" and bool(event.modifiers() & QtCore.Qt.ShiftModifier)
                            self.queue_edit(lambda: self.edit_edge(target, mode, pick, ring))
                    elif self.panel.session.target is None:
                        cmds.warning("Set or create an LP mesh before editing its edges.")
                else:
                    self.brush_start(self.cursor, bool(event.modifiers() & QtCore.Qt.ShiftModifier))
            elif self.detail:
                self.move_detail(self.cursor)
                self.queue_edit(self.finish_detail)
            elif self.brush:
                if not self.brush["smooth"]:
                    self.brush_move(self.cursor)
                self.queue_edit(self.brush_finish)
            self.refresh()
            return True
        except (RuntimeError, ValueError, TypeError) as error:
            self.corners.clear()
            if self.brush:
                self.queue_edit(lambda: self.brush_finish(commit=False))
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
        self.edge_radius = getattr(toolbox, "_retop_edge_radius", EDGE_CURSOR_RADIUS)
        mode = cmds.optionVar(q="ModelPack_RetopPolygonMode") if cmds.optionVar(exists="ModelPack_RetopPolygonMode") else ""
        self.polygon_mode = mode if mode in POLYGON_MODES else POLYGON_MODES[0]
        self.save_callback = None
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
        self.show_holes = False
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
            elif label == "Отверстия":
                button.clicked.connect(lambda: self.run(self.toggle_holes))
                button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _: self.run(self.activate, "Отверстия"))
            elif guide:
                button.clicked.connect(lambda checked=False, label=label: self.run(self.activate, label))
            strip.addWidget(button, index // 2, index % 2)
            self.tool_buttons[label] = button
        layout.addWidget(self.tool_strip, 2, 0, 1, 2, QtCore.Qt.AlignLeft)
        self.new_mesh = QtWidgets.QPushButton("New Retopology", self)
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
        self.snap_enabled = QtWidgets.QCheckBox("Snap to HP", self)
        self.snap_enabled.setToolTip("Автоматически притягивать новые и перемещаемые вершины к HP.")
        setting = "ModelPack_RetopSnapToHP"
        self.snap_enabled.setChecked(bool(cmds.optionVar(q=setting)) if cmds.optionVar(exists=setting) else True)
        self.snap_enabled.toggled.connect(lambda enabled: self.run(self.set_snap_enabled, enabled))
        layout.addWidget(self.snap_enabled, 6, 0)
        snap_button = QtWidgets.QPushButton(self.tool_strip)
        snap_button.setAccessibleName("Snap LP")
        snap_button.setIcon(icon("Retop Snap LP"))
        snap_button.setIconSize(QtCore.QSize(24, 24))
        snap_button.setFixedSize(38, 38)
        snap_button.setStyleSheet(self.pause.styleSheet())
        snap_button.setFocusPolicy(QtCore.Qt.NoFocus)
        snap_button.setToolTip("Притянуть вершины LP к ближайшей HP с учётом соседних вершин.")
        snap_button.clicked.connect(lambda: self.run(self.snap_lp))
        index = len(TOOLS) + 1
        strip.addWidget(snap_button, index // 2, index % 2)
        self.sync_buttons()

    def set_snap_enabled(self, enabled):
        cmds.optionVar(intValue=("ModelPack_RetopSnapToHP", int(enabled)))
        if self.session.context is not None:
            self.viewport.brush_finish()
            if self.viewport.mode == "Узлы":
                self.viewport.enable("Узлы")
            self.sync_snap_context()
            self.refresh_native_display()

    def sync_snap_context(self):
        # Keep the native LP renderer active. Retop intercepts Points input
        # when projection is off, without unbinding the live display surface.
        if not self.session.owned_live:
            self.session.set_snap(True)

    def refresh_native_display(self, invalidate_opacity=False):
        self.sync_native_display(invalidate_opacity)
        if not cmds.about(batch=True):
            cmds.refresh(force=True)
        self.viewport.refresh()

    def after_scene_save(self, *_):
        generation = self.viewport.generation

        def restore():
            if self.viewport.mode is not None and self.viewport.generation == generation:
                self.run(self.refresh_native_display, True)

        QtCore.QTimer.singleShot(0, self, restore)
        # Maya can rebuild the model panel once more after the save callback.
        QtCore.QTimer.singleShot(120, self, restore)

    def snap_lp(self):
        self.session.validate()
        target = self.session.target
        if target is None:
            raise ValueError("Назначьте LP перед прилипанием.")
        self.viewport.brush_finish()
        move_vertices(target, snap_positions(target, self.session.references), "Retop Snap LP")
        self.viewport.refresh()

    def change_display(self, key, value):
        cmds.optionVar(intValue=(key, value))
        self.sync_native_display()
        self.viewport.refresh()

    def sync_native_display(self, invalidate_opacity=False):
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
                    if invalidate_opacity and attr == "quadDrawOverrideTransparency":
                        cmds.setAttr(plug, -1.)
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
            button.setChecked(self.viewport.holes_visible() if label == "Отверстия" else label == self.viewport.mode)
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
        if self.save_callback is not None:
            om.MMessage.removeCallback(self.save_callback)
            self.save_callback = None
        if self.viewport.mode is not None:
            self.pending_draft = self.current_draft()
        self.viewport.close()
        self.session.stop()
        for button in self.bind_buttons.values():
            button.setEnabled(True)
        self.sync_buttons()

    def toggle_holes(self):
        if self.viewport.mode == "Отверстия":
            self.show_holes = False
            self.stop()
            return
        if self.viewport.mode is None and not self.show_holes:
            self.activate("Отверстия")
            return
        self.show_holes = not self.show_holes
        if self.show_holes and self.viewport.mode is not None:
            self.viewport.bind_active_view()
        else:
            self.viewport.sync_canvas()
        self.sync_buttons()

    def activate(self, mode):
        self.viewport.enable(mode)
        try:
            self.session.start(native=True)
            if self.session.context is not None:
                self.sync_snap_context()
            self.sync_native_display()
            if mode == "Отверстия":
                self.show_holes = True
            if self.show_holes:
                self.viewport.bind_active_view()
            if self.save_callback is None and not cmds.about(batch=True):
                self.save_callback = om.MSceneMessage.addCallback(om.MSceneMessage.kAfterSave,
                                                                  self.after_scene_save)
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
