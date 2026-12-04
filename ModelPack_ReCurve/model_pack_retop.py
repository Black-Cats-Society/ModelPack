"""Model Pack host for the initial native Maya Retop workflow."""

from collections import Counter
from math import atan2, floor

from maya import cmds, mel
from maya.api import OpenMaya as om, OpenMayaUI as omui
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid, wrapInstance

from model_pack_bevel.session import without_undo
from model_pack_nonplanar_hp import selected_meshes, world_mesh, world_surface
from model_pack_draft.core import intersect_plane, path_for, raycast, ui_distance
from model_pack_linear_shift.overlay import Canvas, Projection
from model_pack_retop_depth import DepthDisplay, RetopIsolation
from model_pack_retop_edit import commit as commit_stroke, update_points
from model_pack_retop_strokes import Draft as StrokeDraft, append_faces, draft_mesh
from model_pack_retop_smart import MODES as SMART_MODES, boundary_edges, build as smart_mesh, quad_outline
from model_pack_retop_fill import build_fill

TRIPO_RETOPO_VISIBLE = False


def settings_separator(parent):
    line = QtWidgets.QFrame(parent)
    line.setFixedHeight(1)
    line.setStyleSheet("background-color: #505456;")
    return line


KIND = "retop"
GUIDES = {
    "Узлы": ("ЛКМ ставит точки. Наведите курсор к диагонали для квада или внутрь его половины для треугольника. "
             "ПКМ создаёт подсвеченную грань."),
    "Штрихи": ("Протяните ЛКМ для свободного штриха. Два клика по HP проецируют прямой отрезок. "
               "Начните с пустого места для сквозного сечения. "
               "Концы цепляются за вершины открытого края LP. "
               "ПКМ выбирает штрих, ЛКМ двигает его точки. Enter создаёт сетку, Esc очищает черновик. "
               "Ctrl + колесо меняет число сегментов колец."),
    "Смарт ретопо": ("Нарисуйте центральный штрих, параллельные профили или замкнутый контур. "
                     "ПКМ выбирает штрих, ЛКМ двигает его точки. Ctrl + колесо меняет U, "
                     "Ctrl + Shift + колесо меняет V. Enter применяет, Esc очищает черновик."),
    "Полигоны": ("ЛКМ по открытому ребру начинает соседнюю грань. ЛКМ рядом с вершиной края "
                 "подхватывает одну вершину. Удерживайте ЛКМ и тяните любую вершину LP. "
                 "Ctrl+Z убирает последний угол, Esc отменяет набросок."),
    "Перо": "ЛКМ двигает область внутри круга. Shift сглаживает, колесо меняет радиус.",
    "Отверстия": "ЛКМ на кнопке включает или выключает подсветку во всех инструментах. ПКМ включает закрытие отверстий кликом по контуру.",
    "Заполнить": ("Наведите на открытое ребро LP для превью, ЛКМ добавляет сетку. "
                  "Край сохраняется. На нечётном контуре остаётся один треугольник. "
                  "Auto Snap притягивает новые вершины к HP."),
    "Коллапс": "ЛКМ схлопывает одно ребро LP. Shift + ЛКМ схлопывает кольцо.",
    "Удалить": ("Наведите на вершину, ребро или грань LP. ЛКМ удаляет подсвеченный компонент. "
                "Удерживайте Shift при наведении на ребро, чтобы удалить луп."),
    "Нож": ("ЛКМ добавляет точки цепочки, Enter применяет разрез. Shift привязывает к шагу 10%, "
                  "Ctrl + ЛКМ на ребре вставляет луп. Ctrl+Z убирает последний шаг черновика."),
    "Сдвинуть": "Перетащите вершину LP. Отпустите у другой вершины, чтобы сшить их.",
    "Скользить": "ЛКМ перетаскивает вершину или ребро. Shift + ЛКМ на ребре сдвигает луп.",
}
PRECISE_EDGE_MODES = ("Нож", "Скользить", "Сдвинуть")
EDGE_CURSOR_MODES = (*PRECISE_EDGE_MODES, "Полигоны", "Коллапс", "Удалить")
EDGE_CURSOR_RADIUS = 28
VERTEX_SNAP_RADIUS = 12
EDGE_MODES = ("Отверстия", "Заполнить", "Коллапс", *PRECISE_EDGE_MODES)
SMART_RETOPO = "Смарт ретопо"
STROKE_MODES = ("Штрихи", SMART_RETOPO)
CUSTOM_MODES = ("Выделить", "Полигоны", *STROKE_MODES, "Перо", "Удалить", *EDGE_MODES)
POLYGON_MODES = ("Quad Draw", "Треугольники", "N-gon")
POLYGON_COLORS = dict(zip(POLYGON_MODES, ("#00a8ed", "#f0a456", "#b68af1")))
POLYGON_ICONS = dict(zip(POLYGON_MODES, ("Retop Полигоны", "Retop Triangle", "Retop N-gon")))
TOOL_NAMES = dict(zip(
    ("Полигоны", "Узлы", "Штрихи", "Заполнить", "Нож", "Смарт ретопо",
     "Перо", "Коллапс", "Удалить", "Скользить", "Отверстия", "Сдвинуть"),
    ("Polygons", "Points", "Strokes", "Fill", "Cut", "Smart Retopo",
     "Move Brush", "Collapse", "Delete", "Slide", "Holes", "Move Vertex"),
))
HP_LINK = "modelPackRetopHP"

TOOLS = (
    "Полигоны", "Узлы",
    "Перо", "Сдвинуть",
    "Штрихи", "Смарт ретопо",
    "Заполнить", "Коллапс",
    "Нож", "Удалить",
    "Отверстия", "Скользить",
)


def live_objects():
    return set(cmds.ls(live=True, long=True) or [])


def surface_key(paths):
    return "|".join(sorted({uuid for path in paths if path.isValid()
                            for uuid in (cmds.ls(path.fullPathName(), uuid=True) or [])}))


def linked_target(key):
    if key:
        for name in cmds.ls(f"*.{HP_LINK}", objectsOnly=True, long=True, type="mesh") or []:
            if not cmds.getAttr(f"{name}.intermediateObject") and cmds.getAttr(f"{name}.{HP_LINK}") == key:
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


def lp_in_scene(path):
    # Native Quad Draw retains the DAG object in its undo queue after removal.
    if path is None or not path.isValid():
        return False
    selection = om.MSelectionList()
    try:
        selection.add(path.fullPathName())
        return selection.getDependNode(0) == path.node()
    except RuntimeError:
        return False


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
            if tool.custom_points_active() and len(path) == 1:
                continue
            if len(path) >= 3:
                painter.drawPolygon(path)
            elif len(path) == 2:
                painter.drawPolyline(path)
            for point in path:
                painter.drawEllipse(point, 2, 2)
        if tool.mode == "Заполнить":
            painter.setBrush(QtGui.QColor(80, 175, 231, 53))
            painter.setPen(QtGui.QPen(QtGui.QColor("#79cbea"), 1.4))
            for path in tool.fill_frame:
                painter.drawPolygon(path)
            if tool.fill_error and tool.cursor is not None:
                painter.setPen(QtGui.QColor("#ffbc99"))
                painter.drawText(QtCore.QPointF(tool.cursor) + QtCore.QPointF(12, -9), tool.fill_error)
        if tool.custom_points_active():
            painter.setBrush(QtGui.QColor("#f5d147"))
            painter.setPen(QtGui.QPen(QtGui.QColor("#2b2416"), 1.))
            for path in tool.frame:
                if len(path) == 1:
                    painter.drawEllipse(path[0], 4, 4)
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
            elif kind == "loop":
                for segment in shape:
                    painter.drawLine(*segment)
            elif kind == "shell":
                painter.setBrush(QtGui.QColor(255, 80, 72, 65))
                for polygon in shape:
                    painter.drawPolygon(polygon)
            else:
                painter.setBrush(QtGui.QColor(255, 80, 72, 65))
                painter.drawPolygon(QtGui.QPolygonF(shape))
        if tool.cut_frame and tool.mode != "Нож":
            painter.setPen(QtGui.QPen(QtGui.QColor("#ffe14b" if tool.mode == "Скользить" else "#f2c599"), 2.5))
            for line in tool.cut_frame:
                painter.drawLine(*line)
        if tool.mode in STROKE_MODES:
            tool.paint_strokes(painter)
        if tool.mode in EDGE_CURSOR_MODES and tool.cursor is not None:
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.setPen(QtGui.QPen(QtGui.QColor("#e4d96e"), 1.2))
            radius = tool.panel.edge_radius
            painter.drawEllipse(QtCore.QPointF(tool.cursor), radius, radius)
            if tool.snap_marker:
                point, vertex = tool.snap_marker
                painter.setPen(QtGui.QPen(QtGui.QColor("#ff6660" if vertex else "#62e4ed"), 1.4))
                painter.drawEllipse(point, 5 if vertex else 3, 5 if vertex else 3)
        painter.setPen(QtGui.QPen(QtGui.QColor("#ffe34d"), 3.2))
        painter.setBrush(QtGui.QColor(255, 215, 30, 75))
        for polygon in tool.selection_faces:
            painter.drawPolygon(polygon)
        if tool.selection_lines:
            painter.drawLines(tool.selection_lines)
        painter.setPen(QtGui.QPen(QtGui.QColor("#3d3000"), 1.5))
        painter.setBrush(QtGui.QColor("#ffe34d"))
        for point in tool.selection_points:
            painter.drawEllipse(point, 5, 5)
        if tool.mode == "Нож":
            red = QtGui.QColor("#ff4545")
            painter.setPen(QtGui.QPen(red, 3.5))
            for line in tool.cut_frame:
                painter.drawLine(*line)
            if tool.edge_frame and tool.knife_hover:
                painter.drawLine(*tool.edge_frame)
            painter.setBrush(red)
            painter.setPen(QtCore.Qt.NoPen)
            for point in tool.knife_markers:
                painter.drawEllipse(point, 4, 4)
        if tool.mode in ("Перо", "Выделить") and tool.cursor is not None:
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
        self.point_face = None
        self.points_hover = None
        self.hover = None
        self.brush = None
        self.selection_stroke = None
        self.selection_points = []
        self.selection_lines = []
        self.selection_faces = []
        self.brush_reference = None
        self.brush_surface = None
        self.brush_surface_callbacks = []
        self.tracking = None
        self.saved_cursor = None
        self.work_cursor = None
        self.frame = []
        self.frame_pending = False
        self.edit_pending = False
        self.editing = False
        self.generation = 0
        self.edge = None
        self.edge_frame = None
        self.snap_marker = None
        self.border_frame = []
        self.border_target = None
        self.border_geometry = None
        self.border_callbacks = []
        self.fill_cache = {}
        self.fill_preview = None
        self.fill_frame = []
        self.fill_error = ""
        self.edge_pick = None
        self.edge_ring_hover = []
        self.detail = self.delete_pick = None
        self.knife = []
        self.knife_hover = None
        self.knife_bridge = None
        self.knife_steps = []
        self.knife_ring = []
        self.polygon_press = None
        self.last_polygon = None
        self.polygon_chain = None
        self.finish_polygon_chain = False
        self.knife_markers = []
        self.cut_frame = []
        self.delete_frame = None
        self.strokes = None
        self.stroke_frame = []
        self.stroke_projection_key = None
        self.stroke_projected = {}
        self.stroke_live = None
        self.smart_inputs = None
        self.smart_wire = ()
        self.smart_projected = None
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
        self.selection_finish()
        self.brush_finish()
        self.finish_polygon_press(cancel=True)
        if self.strokes is not None:
            self.strokes.cancel_drag()
            self.strokes.anchor = None
        self.strokes = None
        self.stroke_frame.clear()
        self.stroke_projected.clear()
        self.stroke_live = None
        self.reset_smart_preview()
        self.stroke_projection_key = None
        self.clear_brush_surface()
        self.clear_border_geometry()
        self.generation += 1
        self.frame.clear()
        self.selection_points.clear()
        self.selection_lines.clear()
        self.selection_faces.clear()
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
        self.point_face = None
        self.points_hover = None
        self.edge = self.edge_frame = self.snap_marker = None
        self.border_frame.clear()
        self.edge_pick = None
        self.edge_ring_hover.clear()
        self.detail = self.delete_pick = None
        self.knife = []
        self.knife_hover = None
        self.knife_bridge = None
        self.knife_steps.clear()
        self.knife_ring.clear()
        self.last_polygon = self.polygon_chain = None
        self.finish_polygon_chain = False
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

    def custom_points_active(self):
        return self.mode == "Узлы"

    def holes_visible(self):
        return self.panel.show_holes or self.mode == "Отверстия"

    def sync_canvas(self):
        if self.widget is None or not isValid(self.widget):
            return
        needed = (self.holes_visible() or self.mode in CUSTOM_MODES or self.custom_points_active()
                  or any(getattr(self.panel, "selection_mask", {}).values()))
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
        if self.widget is None or not isValid(self.widget) or not self.widget.isVisible():
            return
        try:
            if self.custom_points_active():
                position = QtGui.QCursor.pos()
                key = position, self.camera_key()
                if key != self.points_hover:
                    self.points_hover = key
                    widget = QtWidgets.QApplication.widgetAt(position)
                    camera_navigation = QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.AltModifier
                    if widget is not None and not camera_navigation and self.attach(position, widget):
                        self.update_points_preview(self.widget.mapFromGlobal(position))
                    elif self.point_face is not None:
                        self.point_face = None
                        self.refresh()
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
            self.update_selection_frame(projection, height)
            if self.strokes is not None:
                self.update_stroke_frame(projection, height)
            self.frame = [
                QtGui.QPolygonF([QtCore.QPointF(x, height - 1 - y)
                                for x, y in projection.polygon(points)])
                for points in self.draft_faces()
            ]
            self.fill_frame = []
            if self.mode == "Заполнить" and self.fill_preview is not None:
                patch = self.fill_preview
                vertices = [om.MPoint(*point) for point in patch.points]
                self.fill_frame = [QtGui.QPolygonF([QtCore.QPointF(x, height-1-y) for x, y in
                                                    projection.polygon([vertices[i] for i in face])])
                                   for face in patch.faces]
            line = projection.line(*(point for point, _ in self.edge)) if self.edge else None
            self.edge_frame = tuple(QtCore.QPointF(x, height - 1 - y) for x, y in line) if line else None
            self.snap_marker = None
            if (self.mode in EDGE_CURSOR_MODES and self.edge_pick and self.cursor is not None
                    and (self.mode != "Нож" or self.knife_hover)):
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
            segments = self.detail.get("segments", []) if self.detail else self.knife_ring
            if self.detail and self.detail.get("destination") is not None:
                point = self.detail["points"][self.detail["destination"]]
                x, y, visible = projection.point(point)
                if visible:
                    self.snap_marker = QtCore.QPointF(x, height - 1 - y), True
            knife = self.knife + ([self.knife_bridge] if self.knife_hover and self.knife_bridge else [])
            knife += [self.knife_hover] if self.knife_hover else []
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
                target, kind, indices, points = self.delete_pick
                if kind == "shell":
                    mesh = om.MFnMesh(target)
                    world = mesh.getPoints(om.MSpace.kWorld)
                    polygons = []
                    for face in indices:
                        shape = projection.polygon([world[v] for v in mesh.getPolygonVertices(face)])
                        if shape:
                            polygons.append(QtGui.QPolygonF([QtCore.QPointF(x, height-1-y) for x, y in shape]))
                    if polygons:
                        self.delete_frame = kind, polygons
                elif kind == "loop":
                    lines = [tuple(QtCore.QPointF(x, height-1-y) for x, y in line)
                             for a, b in points if (line := projection.line(a, b))]
                    if lines:
                        self.delete_frame = kind, lines
                else:
                    shape = projection.line(*points) if kind == "e" else projection.polygon(points)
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
            self.fill_frame = []
            self.delete_frame = None
            self.edge_frame = self.snap_marker = None
            self.knife_markers = []
            self.border_frame = []
            self.cut_frame = []
            self.stroke_frame = []
        rect = QtCore.QRect(self.widget.mapToGlobal(QtCore.QPoint()), self.widget.size())
        self.canvas.setGeometry(rect)
        if self.canvas.isHidden():
            self.canvas.show()
            self.canvas.raise_()
        self.canvas.update()

    def update_stroke_frame(self, projection, height):
        frame = []
        if self.stroke_projection_key != self.camera_state:
            self.stroke_projected.clear()
            self.stroke_live = None
            self.stroke_projection_key = self.camera_state

        def segment(a, b):
            line = projection.line(om.MPoint(*a), om.MPoint(*b))
            return tuple(QtCore.QPointF(x, height-1-y) for x, y in line) if line else None

        if self.mode == SMART_RETOPO:
            self.update_smart_preview()
            if self.smart_projected is None or self.smart_projected[0] != self.camera_state:
                lines = [[line for a, b in edges if (line := segment(a, b))] for edges in self.smart_wire]
                self.smart_projected = self.camera_state, lines
            colors = ("#64a4f5", "#e8c77d", "#b2ef95")
            frame.extend((color, lines, []) for color, lines in zip(colors, self.smart_projected[1]))

        caches = {}
        for index, guide in enumerate(self.strokes.guides):
            selected = index == self.strokes.selected
            cached = self.stroke_projected.get(id(guide))
            if cached is None:
                lines = [line for a, b in zip(guide.points, guide.points[1:]) if (line := segment(a,b))]
                controls = [QtCore.QPointF(x, height-1-y) for p in guide.controls
                            for x, y, visible in (projection.point(om.MPoint(*p)),) if visible]
                anchors = [QtCore.QPointF(x, height-1-y) for p, anchor in zip(guide.points[[0, -1]], guide.anchors)
                           if anchor is not None for x, y, visible in (projection.point(om.MPoint(*p)),) if visible]
                cached = guide, lines, controls, anchors
            caches[id(guide)] = cached
            frame.append(("#f2c599" if guide.closed else "#72e0df", cached[1], cached[2] if selected else []))
            if cached[3]:
                frame.append(("#b2ef95", [], cached[3]))
        self.stroke_projected = caches
        drag = self.strokes.drag
        if drag and drag["kind"] == "section":
            frame.append(("#ff565f", [(drag["start"], drag["end"])], []))
        elif drag and drag["kind"] == "surface":
            points = drag["points"]
            previous, count, lines = self.stroke_live or (None, 1, [])
            if previous is not drag:
                count, lines = 1, []
            lines.extend(line for a, b in zip(points[count-1:], points[count:]) if (line := segment(a,b)))
            self.stroke_live = drag, len(points), lines
            frame.append(("#72e0df", lines, []))
            if drag.get("start_anchor") is not None:
                x, y, visible = projection.point(om.MPoint(*points[0]))
                if visible:
                    frame.append(("#b2ef95", [], [QtCore.QPointF(x, height-1-y)]))
        else:
            self.stroke_live = None
        if self.strokes.anchor is not None and self.cursor is not None:
            _, point, anchor = self.strokes.anchor
            x, y, visible = projection.point(om.MPoint(*point))
            if visible:
                start = QtCore.QPointF(x, height-1-y)
                frame.append(("#e4d96e", [(start, QtCore.QPointF(self.cursor))], [start] if anchor is None else []))
                if anchor is not None:
                    frame.append(("#b2ef95", [], [start]))
        self.stroke_frame = frame

    def paint_strokes(self, painter):
        for color, lines, controls in self.stroke_frame:
            paint = QtGui.QColor(color)
            painter.setPen(QtGui.QPen(paint, 2.4 if controls else 1.7))
            for line in lines:
                painter.drawLine(*line)
            painter.setBrush(paint)
            painter.setPen(QtGui.QPen(QtGui.QColor("#202329"), 1.2))
            for control in controls:
                painter.drawEllipse(control, 3.8, 3.8)
        if self.mode == "Штрихи" and self.strokes and self.strokes.drag and self.strokes.drag["kind"] == "section":
            painter.setPen(QtGui.QColor("#f2c599"))
            painter.drawText(self.strokes.drag["end"] + QtCore.QPointF(12, -9),
                             str(self.panel.ring_segments))

    def screen(self, point):
        x, y, _ = Projection(self.view, self.widget.width(), self.widget.height()).point(point)
        return QtCore.QPointF(x, self.widget.height() - 1 - y)

    def view_ray(self, point):
        x = round(point.x() * self.view.portWidth() / self.widget.width())
        y = round((self.widget.height() - 1 - point.y()) * self.view.portHeight() / self.widget.height())
        origin, direction = om.MPoint(), om.MVector()
        self.view.viewToWorld(x, y, origin, direction)
        return origin, direction

    def hit(self, point, paths=None, *, ray=None):
        origin, direction = ray if ray is not None else self.view_ray(point)
        target = self.panel.session.target
        hidden = target if self.panel.depth_display.hides(target) else None
        return raycast(origin, direction, paths or self.panel.session.references, hidden_target=hidden)

    def corner(self, cursor):
        return self.placement_at(cursor, self.boundary_at(cursor))

    def placement_at(self, cursor, boundary):
        if boundary:
            vertex = self.close_vertex(cursor, boundary)
            if vertex is not None:
                return next(item for item in boundary if item[1] == vertex)
        snap = self.panel.snap_enabled.isChecked()
        hit = self.hit(cursor)
        if hit is None and (snap or not self.corners):
            return None
        if not snap:
            anchor = self.corners[0][0] if self.corners else hit.point
            normal = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
            point = intersect_plane(*self.view_ray(cursor), anchor, normal)
            return (point, None) if point is not None else None
        return hit.point, None

    def boundary_at(self, cursor):
        pick = self.pick_edit_edge(cursor, boundary_only=True)
        if pick is None:
            return None
        index, _, (first, last) = pick
        target = self.panel.session.target
        edge = om.MItMeshEdge(target)
        edge.setIndex(index)
        face = list(om.MFnMesh(target).getPolygonVertices(edge.getConnectedFaces()[0]))
        if face[(face.index(first[1])+1) % len(face)] == last[1]:
            return [last, first]
        return [first, last]

    def draft_faces(self):
        # Maya's Quad Draw context renders the LP. Only a new face goes here.
        if self.mode == "Узлы":
            for point, _ in self.free_points:
                yield [point]
            if self.point_face:
                yield [point for point, _ in self.point_face]
        elif self.mode == "Полигоны":
            corners = (self.corners or self.polygon_chain or []) + ([self.hover] if self.hover else [])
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
        self.clear_fill_preview()

    def invalidate_border_geometry(self, *_):
        self.border_geometry = None
        self.clear_fill_preview()
        self.refresh()

    def clear_fill_preview(self):
        self.fill_cache.clear()
        self.fill_preview = None
        self.fill_error = ""

    def update_fill_preview(self, pick):
        self.fill_preview, self.fill_error = None, ""
        if pick is None:
            return
        geometry = self.visible_border_geometry()
        if geometry is None:
            return
        loop = tuple(self.border_loop(geometry[1], pick[0]))
        snap = self.panel.snap_enabled.isChecked()
        key = loop, snap
        if key not in self.fill_cache:
            try:
                patch = build_fill(self.panel.session.target, loop, self.panel.session.references, snap)
                self.fill_cache[key] = patch, ""
            except (RuntimeError, ValueError) as error:
                self.fill_cache[key] = None, str(error)
        self.fill_preview, self.fill_error = self.fill_cache[key]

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

    def pick_edit_edge(self, cursor, boundary_only=False):
        geometry = self.visible_border_geometry() if boundary_only else self.edge_geometry()
        if not geometry:
            return None
        points, edges = geometry
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        height = self.widget.height()
        vertices = ({vertex for a, b, border in edges if border for vertex in (a, b)}
                    if boundary_only else range(len(points)))
        screen = {i: (QtCore.QPointF(x, height - 1 - y), visible)
                  for i in vertices for x, y, visible in [projection.point(points[i])]}
        precise = self.mode in EDGE_CURSOR_MODES or self.mode == "Выделить" or boundary_only
        allowed = self.knife_edge_mask(self.panel.session.target) if self.mode == "Нож" else None
        candidates = []
        for index, (a, b, border) in enumerate(edges):
            if allowed is not None and index not in allowed:
                continue
            if (self.mode == "Отверстия" or boundary_only) and not border:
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
            if distance <= (self.panel.edge_radius if precise and self.mode != "Выделить" else 10):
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
                    if hit and self.near_edge_hit(hit, points[a], points[b], position, boundary_only):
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

    @staticmethod
    def near_edge_hit(hit, a, b, position, boundary_only):
        direction = b-a
        if boundary_only:
            length_squared = direction*direction
            phase = max(0., min(1., ((hit.point-a)*direction) / length_squared))
            position = a + direction*phase
        return (position-hit.point).length() <= max(direction.length()*.15, hit.distance*.001)

    def close_vertex(self, cursor, endpoints):
        distance, vertex = min((QtCore.QLineF(self.screen(point), QtCore.QPointF(cursor)).length(), index)
                               for point, index in endpoints)
        return vertex if distance <= VERTEX_SNAP_RADIUS else None

    def knife_edge_mask(self, target):
        mask = getattr(self.panel, "selection_mask", {})
        if mask.get("e") and not (mask.get("vtx") or mask.get("f")):
            return mask["e"]
        selected = self.panel.selected_vertices()
        if selected is None:
            return None
        mesh = om.MFnMesh(target)
        return {i for i in range(mesh.numEdges) if set(mesh.getEdgeVertices(i)) <= selected}

    def knife_point(self, pick, cursor, stepped=False):
        index, phase, endpoints = pick
        (a, va), (b, vb) = endpoints
        vertex = self.close_vertex(cursor, endpoints)
        target = self.panel.session.target
        iterator = om.MItMeshEdge(target)
        choices = {}
        if vertex is not None:
            vtx = om.MItMeshVertex(target)
            vtx.setIndex(vertex)
            allowed = self.knife_edge_mask(target)
            for edge in vtx.getConnectedEdges():
                if allowed is not None and edge not in allowed:
                    continue
                iterator.setIndex(edge)
                choices[edge] = (float(iterator.vertexId(1) == vertex), set(iterator.getConnectedFaces()))
            point = a if vertex == va else b
        else:
            iterator.setIndex(index)
            if stepped:
                phase = round(phase * 10) / 10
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
            if (start - end).length() < 1e-8:
                return None
            paths = {edge: next((path + [(edge, *phase) if edge < 0 else (edge, phase)]
                                for previous, path in paths.items()
                                if (previous != edge or edge < 0) and a[previous][1] & faces), None)
                     for edge, (phase, faces) in b.items()}
            paths = {edge: path for edge, path in paths.items() if path is not None}
        path = next(iter(paths.values()), None)
        return [(-edge-1, *values) if edge < 0 else (edge, *values)
                for edge, *values in path] if path else None

    def update_knife_hover(self, pick, stepped=False):
        self.knife_hover = None
        self.knife_bridge = None
        if pick:
            candidate = self.knife_point(pick, self.cursor, stepped)
        elif self.knife:
            target = self.panel.session.target
            hit = self.hit(self.cursor, [target]) if target is not None else None
            if hit is None:
                return
            local = hit.point * target.inclusiveMatrixInverse()
            candidate = hit.point, {-hit.face-1: (tuple(local)[:3], {hit.face})}
        else:
            return
        if self.knife_path(self.knife + [candidate]):
            self.knife_hover = candidate
            return
        if self.knife:
            self.knife_bridge = self.knife_crossing(self.knife[-1], candidate)
            if self.knife_bridge and self.knife_path(self.knife + [self.knife_bridge, candidate]):
                self.knife_hover = candidate

    def knife_crossing(self, first, last):
        target = self.panel.session.target
        faces_a = set().union(*(faces for _, faces in first[1].values()))
        faces_b = set().union(*(faces for _, faces in last[1].values()))
        polygon, edge = om.MItMeshPolygon(target), om.MItMeshEdge(target)
        allowed = self.knife_edge_mask(target)
        guide = QtCore.QLineF(self.screen(first[0]), self.screen(last[0]))
        for face in faces_a:
            polygon.setIndex(face)
            for index in polygon.getEdges():
                if allowed is not None and index not in allowed:
                    continue
                edge.setIndex(index)
                faces = set(edge.getConnectedFaces())
                if not faces & faces_b or index in first[1] or index in last[1]:
                    continue
                a, b = (edge.point(i, om.MSpace.kWorld) for i in (0, 1))
                segment = QtCore.QLineF(self.screen(a), self.screen(b))
                intersection, point = guide.intersects(segment)
                if intersection == QtCore.QLineF.BoundedIntersection and segment.length() > 0:
                    phase = min(.999, max(.001, QtCore.QLineF(segment.p1(), point).length()/segment.length()))
                    return a+(b-a)*phase, {index: (phase, faces)}
        return None

    def preview_knife_ring(self, pick):
        if not pick:
            return []
        seed, phase, _ = pick
        points, edges = self.visible_border_geometry()
        target = self.panel.session.target
        flips, links = self.ring_graph(target, edges, seed, self.knife_edge_mask(target))
        positions = {}
        for index, flipped in flips.items():
            a, b, _ = edges[index]
            positions[index] = points[a]+(points[b]-points[a])*(1-phase if flipped else phase)
        return [(positions[a], positions[b]) for a in positions for b in links.get(a, {})
                if b in positions and b > a]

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

    def finish_knife(self, ring=None):
        if ring is None and len(self.knife) < 2:
            raise ValueError("Для разреза нужны хотя бы две точки.")
        target = self.panel.session.target
        if target is None or not target.isValid():
            return
        if ring is None and all(edge < 0 for edge in self.knife[-1][1]):
            raise ValueError("Завершите цепочку разреза на ребре или вершине LP.")
        path = self.knife_path(self.knife) if ring is None else None
        if path:
            edges = [index for index, *coords in path if len(coords) == 1]
            if len(edges) != len(set(edges)):
                raise ValueError("Разрез повторно проходит через то же ребро.")
        if path or ring is not None:
            if ring is None:
                cut_edges = [index for index, *coords in path if len(coords) == 1]
                cut_faces = [index for index, *coords in path if len(coords) != 1]
            else:
                _, geometry = self.edge_geometry()
                cut_edges = sorted(self.ring_graph(target, geometry, ring[0], self.knife_edge_mask(target))[0])
                cut_faces = []
            allowed = self.knife_edge_mask(target)
            if allowed is not None and not set(cut_edges) <= allowed:
                raise ValueError("Разрез пересекает ребро вне выделенной области.")
            mask = self.panel.selection_mask
            if not mask.get("e") or mask.get("f") or mask.get("vtx"):
                self.require_edit_mask(target, faces=cut_faces, edges=cut_edges)
            surfaces = self.edit_snap_surfaces()
            before = om.MFnMesh(target).numVertices
            changed = False
            cmds.undoInfo(openChunk=True, chunkName="Retop Cut")
            try:
                if ring is None:
                    cmds.polySplit(target.fullPathName(), insertpoint=path, constructionHistory=False)
                else:
                    seed, phase, _ = ring
                    indices = cut_edges
                    if len(indices) < 2:
                        raise ValueError("Для лупа нужна цепочка соседних квадов.")
                    components = [f"{target.fullPathName()}.e[{index}]" for index in indices]
                    cmds.polySplitRing(components, rootEdge=seed,
                                       splitType=1, weight=phase, constructionHistory=False)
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
            with without_undo():
                self.panel.clear_lp_selection()
            self.knife_steps.clear()
            self.knife_ring.clear()
            self.knife_bridge = None
            self.knife_hover = None
            self.edge = None

    @staticmethod
    def slide_loop(target, seed, boundary=None):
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
                    if boundary is not None and edge.onBoundary() != boundary:
                        continue
                    if not (faces & set(edge.getConnectedFaces())):
                        across.append(other)
                if len(across) == 1:
                    visited.add(across[0])
                    pending.append(across[0])
        return visited

    def update_slide_hover(self, loop):
        self.edge_ring_hover = []
        if self.detail or not loop or self.cursor is None:
            return
        self.edge_pick = self.pick_edit_edge(self.cursor)
        self.edge = self.edge_pick[2] if self.edge_pick else None
        if self.edge_pick:
            loop = sorted(self.slide_loop(self.panel.session.target, self.edge_pick[0]))
            if getattr(self.panel, "selection_allows", lambda *_: True)("e", loop):
                self.edge_ring_hover = loop

    def update_selection_frame(self, projection, height):
        mask = getattr(self.panel, "selection_mask", {})
        target = self.panel.session.target
        stroke = self.selection_stroke
        if not any(mask.values()) or target is None or not target.isValid():
            self.selection_points, self.selection_lines, self.selection_faces = [], [], []
            return
        cache = stroke.get("frame") if stroke else None
        if cache is None or cache[0] != self.camera_state:
            mesh = om.MFnMesh(target)
            points = mesh.getPoints(om.MSpace.kWorld)
            shapes = {kind: {} for kind in mask}
            dirty = mask
            if stroke:
                stroke["frame"] = self.camera_state, mesh, points, shapes
        else:
            _, mesh, points, shapes = cache
            dirty = {kind: () for kind in mask}
            dirty[self.panel.selection_kind] = stroke["frame_dirty"]
        for i in dirty["vtx"]:
            shapes["vtx"].pop(i, None)
            if i not in mask["vtx"]:
                continue
            if i < len(points):
                x, y, visible = projection.point(points[i])
                if visible:
                    shapes["vtx"][i] = QtCore.QPointF(x, height-1-y)
        for i in dirty["e"]:
            shapes["e"].pop(i, None)
            if i not in mask["e"]:
                continue
            if i < mesh.numEdges:
                a, b = mesh.getEdgeVertices(i)
                line = projection.line(points[a], points[b])
                if line:
                    shapes["e"][i] = QtCore.QLineF(*(QtCore.QPointF(x, height-1-y) for x, y in line))
        for i in dirty["f"]:
            shapes["f"].pop(i, None)
            if i not in mask["f"]:
                continue
            if i < mesh.numPolygons:
                polygon = projection.polygon([points[v] for v in mesh.getPolygonVertices(i)])
                if polygon:
                    shapes["f"][i] = QtGui.QPolygonF([QtCore.QPointF(x, height-1-y) for x, y in polygon])
        self.selection_points, self.selection_lines, self.selection_faces = (
            list(shapes[kind].values()) for kind in ("vtx", "e", "f"))
        if stroke:
            stroke["frame_dirty"].clear()

    def selection_visibility(self, target, mesh):
        camera = om.MFnCamera(self.view.getCamera())
        eye = camera.eyePoint(om.MSpace.kWorld)
        forward = camera.viewDirection(om.MSpace.kWorld).normal()
        near = camera.nearClippingPlane
        ortho = camera.isOrtho()
        bias = self.panel.depth_display.selection_bias()
        accel = om.MFnMesh.autoUniformGridParams()
        occluders = [(mesh, 0.)]
        occluders.extend((om.MFnMesh(p), bias) for p in self.panel.session.references
                         if p != target and p.isValid() and p.isVisible())

        def visible(point):
            if ortho:
                direction = forward
                length = (point-eye)*forward - near
                origin = point - direction*length
            else:
                delta = point-eye
                direction = delta.normal()
                near_ray = near / max(direction*forward, 1e-8)
                origin = eye + direction*near_ray
                length = delta.length() - near_ray
            tolerance = max(1e-6, length*2e-6)
            source, ray = om.MFloatPoint(origin), om.MFloatVector(direction)
            for other, offset in occluders:
                limit = length - tolerance - min(offset, max(length*.05, 0.))
                if limit > 0 and other.closestIntersection(source, ray, om.MSpace.kWorld, limit, False,
                                                             accelParams=accel, tolerance=1e-7):
                    return False
            return length > 0

        return visible

    @staticmethod
    def selection_distance(point, sweep):
        if sweep.isNull():
            return QtCore.QLineF(point, sweep.p1()).length()
        return StrokeDraft.point_on_line(point, sweep.p1(), sweep.p2())

    @staticmethod
    def selection_segment_phases(start, end, sweep):
        delta = end-start
        length = QtCore.QPointF.dotProduct(delta, delta)
        if not length:
            return (0.,)
        phases = [max(0., min(1., QtCore.QPointF.dotProduct(point-start, delta)/length))
                  for point in (sweep.p1(), sweep.p2())]
        intersection, point = sweep.intersects(QtCore.QLineF(start, end))
        if intersection == QtCore.QLineF.BoundedIntersection:
            phases.insert(0, QtCore.QPointF.dotProduct(point-start, delta)/length)
        return tuple(dict.fromkeys((*phases, 0., .5, 1.)))

    @staticmethod
    def selection_face_hit(triangles, sweep, radius, visible):
        def cross(a, b):
            return a.x()*b.y()-a.y()*b.x()

        for pixels, world, weights in triangles:
            a, b, c = pixels
            ab, ac = b-a, c-a
            area = cross(ab, ac)
            if abs(area) < 1e-8:
                continue
            center = (a+b+c)/3

            def probes():
                yield from (sweep.p2(), sweep.p1(), sweep.center(), center)
                for start, end in ((a, b), (b, c), (c, a)):
                    for phase in Viewport.selection_segment_phases(start, end, sweep):
                        point = start+(end-start)*phase
                        yield from (point, point*.97+center*.03, point*.75+center*.25)

            for point in probes():
                if Viewport.selection_distance(point, sweep) > radius:
                    continue
                u, v = cross(point-a, ac)/area, cross(ab, point-a)/area
                barycentric = (1-u-v, u, v)
                if min(barycentric) < -1e-8:
                    continue
                wa, wb, wc = (value*weight for value, weight in zip(barycentric, weights))
                scale = wa+wb+wc
                if visible(world[0]+((world[1]-world[0])*wb+(world[2]-world[0])*wc)/scale):
                    return True
        return False

    def selection_candidates(self, cursor):
        target = self.panel.session.target
        if target is None or not target.isValid():
            return []
        stroke = self.selection_stroke
        kind = self.panel.selection_kind
        radius = self.panel.radius
        data = stroke.get("projection_data") if stroke is not None else None
        if data is None or data[0] != kind:
            mesh = om.MFnMesh(target)
            points = mesh.getPoints(om.MSpace.kWorld)
            width, height = self.widget.width(), self.widget.height()
            projection = Projection(self.view, width, height)
            pixels, weights = {}, {}
            use_clip = isinstance(projection.matrix, om.MMatrix) and kind == "f"
            for index, point in enumerate(points):
                if use_clip:
                    clip = projection.clip_point(point)
                    visible = clip[3] > 1e-10
                    if visible:
                        x, y = projection.pixel(clip)
                        weights[index] = 1/clip[3]
                else:
                    x, y, visible = projection.point(point)
                if visible:
                    pixels[index] = QtCore.QPointF(x, height-1-y)
            samples = {}
            face_triangles = {}
            if kind == "vtx":
                samples = {i: (pixel, pixel, points[i], points[i]) for i, pixel in pixels.items()}
            elif kind == "e":
                edge = om.MItMeshEdge(target)
                while not edge.isDone():
                    a, b = edge.vertexId(0), edge.vertexId(1)
                    if a in pixels and b in pixels:
                        samples[edge.index()] = pixels[a], pixels[b], points[a], points[b]
                    edge.next()
            else:
                counts, vertices = mesh.getTriangles()
                offset = 0
                for i, count in enumerate(counts):
                    triangles = []
                    for start in range(offset, offset+3*count, 3):
                        ids = vertices[start:start+3]
                        if all(v in pixels for v in ids):
                            triangles.append((tuple(pixels[v] for v in ids), tuple(points[v] for v in ids),
                                              tuple(weights.get(v, 1.) for v in ids)))
                    offset += 3*count
                    if triangles:
                        outline = [point for triangle, _, _ in triangles for point in triangle]
                        a = QtCore.QPointF(min(p.x() for p in outline), min(p.y() for p in outline))
                        b = QtCore.QPointF(max(p.x() for p in outline), max(p.y() for p in outline))
                        samples[i] = a, b, None, None
                        face_triangles[i] = triangles
            cell_size = max(32, radius)
            cells = {}
            for i, (a, b, _, _) in samples.items():
                for x in range(max(-1, floor(min(a.x(), b.x())/cell_size)),
                               min(width//cell_size+1, floor(max(a.x(), b.x())/cell_size))+1):
                    for y in range(max(-1, floor(min(a.y(), b.y())/cell_size)),
                                   min(height//cell_size+1, floor(max(a.y(), b.y())/cell_size))+1):
                        cells.setdefault((x, y), []).append(i)
            data = kind, samples, cells, cell_size, self.selection_visibility(target, mesh), face_triangles
            if stroke is not None:
                stroke["projection_data"] = data
        _, samples, cells, cell_size, visible, face_triangles = data
        cursor = QtCore.QPointF(cursor)
        previous = stroke.get("previous", cursor) if stroke is not None else cursor
        sweep = QtCore.QLineF(previous, cursor)
        candidates = set()
        for x in range(floor((min(previous.x(), cursor.x())-radius)/cell_size),
                       floor((max(previous.x(), cursor.x())+radius)/cell_size)+1):
            for y in range(floor((min(previous.y(), cursor.y())-radius)/cell_size),
                           floor((max(previous.y(), cursor.y())+radius)/cell_size)+1):
                candidates.update(cells.get((x, y), ()))

        name = target.fullPathName()
        seen = stroke["seen"] if stroke is not None else set()
        selected = []
        for i in candidates:
            component = f"{name}.{kind}[{i}]"
            if component in seen:
                continue
            if kind == "f":
                if self.selection_face_hit(face_triangles[i], sweep, radius, visible):
                    selected.append(component)
                continue
            start, end, a, b = samples[i]
            phases = self.selection_segment_phases(start, end, sweep) if kind == "e" else (0.,)
            if any(self.selection_distance(start+(end-start)*phase, sweep) <= radius
                   and visible(a+(b-a)*phase) for phase in phases):
                selected.append(component)
        return selected

    def selection_start(self, cursor, modifiers):
        self.selection_finish()
        target = self.panel.session.target
        if target is None or not target.isValid():
            return
        original = {kind: indices.copy() for kind, indices in self.panel.selection_mask.items()}
        self.selection_stroke = {"target": target, "original": original, "frame_dirty": set(),
                                 "remove": bool(modifiers & QtCore.Qt.ControlModifier), "seen": set()}
        try:
            if not modifiers & (QtCore.Qt.ShiftModifier | QtCore.Qt.ControlModifier):
                self.panel.selection_mask = {kind: set() for kind in original}
                self.refresh()
            self.selection_move(cursor)
        except Exception:
            self.selection_stroke = None
            self.panel.selection_mask = original
            raise

    def selection_move(self, cursor):
        stroke = self.selection_stroke
        if stroke is None:
            return
        components = self.selection_candidates(cursor)
        stroke["previous"] = QtCore.QPointF(cursor)
        if components:
            stroke["seen"].update(components)
            panel = self.panel
            indices = {int(component.rsplit("[", 1)[1][:-1]) for component in components}
            mask = panel.selection_mask[panel.selection_kind]
            if stroke["remove"]:
                mask.difference_update(indices)
            else:
                mask.update(indices)
            stroke["frame_dirty"].update(indices)
            self.refresh()

    def selection_finish(self):
        stroke, self.selection_stroke = self.selection_stroke, None
        if stroke is None:
            return
        panel = self.panel
        target = stroke["target"]
        if target != panel.session.target or not target.isValid():
            return
        if panel.selection_mask == stroke["original"]:
            return
        components = panel.selection_components()
        syncing = panel._selection_syncing
        panel._selection_syncing = True
        cmds.undoInfo(openChunk=True, chunkName="Retop Select Brush")
        try:
            cmds.hilite(target.fullPathName())
            if components:
                cmds.select(components, replace=True)
            else:
                cmds.select(clear=True)
        finally:
            cmds.undoInfo(closeChunk=True)
            panel._selection_syncing = syncing
        panel.selection_changed()

    def require_edit_mask(self, target, vertices=(), edges=(), faces=(), adjacent=False):
        """Reject a complete operation before Maya can change protected LP geometry."""
        mask = getattr(self.panel, "selection_mask", {})
        if mask.get("e") and not (mask.get("vtx") or mask.get("f")) and not set(edges) <= mask["e"]:
            raise ValueError("Операция затрагивает ребро вне выделенной области.")
        selected = getattr(self.panel, "selected_vertices", lambda: None)()
        if selected is None:
            return
        touched = set(vertices)
        affected_faces = set(faces)
        edge = om.MItMeshEdge(target)
        for index in edges:
            edge.setIndex(index)
            touched.update((edge.vertexId(0), edge.vertexId(1)))
            if adjacent:
                affected_faces.update(edge.getConnectedFaces())
        if adjacent:
            vertex = om.MItMeshVertex(target)
            for index in tuple(touched):
                vertex.setIndex(index)
                affected_faces.update(vertex.getConnectedFaces())
        mesh = om.MFnMesh(target)
        for index in affected_faces:
            touched.update(mesh.getPolygonVertices(index))
        if not touched.issubset(selected):
            raise ValueError("Операция затрагивает LP вне выделенной области.")

    def start_detail(self, target, pick, loop=False):
        points, edges = self.edge_geometry()
        edge, _, endpoints = pick
        vertex = None if loop else self.close_vertex(self.cursor, endpoints)
        selected_edges = (self.slide_loop(target, edge) if loop else {edge}) if vertex is None else set()
        vertices = {v for i in selected_edges for v in edges[i][:2]} if vertex is None else {vertex}
        self.require_edit_mask(target, vertices=vertices, edges=selected_edges)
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
        self.require_edit_mask(target, vertices=(vertex,))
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
        selected = getattr(self.panel, "selected_vertices", lambda: None)()
        for i, neighbor in enumerate(points):
            if selected is not None and i not in selected:
                continue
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
                        destination = gesture.get("destination")
                        self.require_edit_mask(target, vertices=set(positions) | (
                            {destination} if destination is not None else set()), adjacent=destination is not None)
                        self.finish_vertex_move(target, positions, gesture.get("destination"))
                        if destination is not None:
                            with without_undo():
                                self.panel.clear_lp_selection()
                    else:
                        self.require_edit_mask(target, vertices=positions)
                        move_vertices(target, self.snap_edit_positions(positions, self.edit_snap_surfaces()), "Retop Slide")

    def ring_graph(self, target, edges, index, allowed=None):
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
        if allowed is not None and index not in allowed:
            return {}, adjacent
        orientation, todo = {index: False}, [index]
        while todo:
            edge = todo.pop()
            for other, flip in adjacent.get(edge, {}).items():
                if other not in orientation and (allowed is None or other in allowed):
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
        affected = (self.border_loop(edges, index) if mode in ("Отверстия", "Заполнить") else
                    self.split_ring(target, edges, index) if ring_collapse else [index])
        self.require_edit_mask(target, edges=affected)
        if mode == "Отверстия":
            if not self.border_loop(edges, index):
                raise ValueError("Нужен простой замкнутый контур LP.")
            cmds.polyCloseBorder(component, constructionHistory=False)
        elif mode == "Заполнить":
            patch = build_fill(target, self.border_loop(edges, index), self.panel.session.references,
                               self.panel.snap_enabled.isChecked())
            self.commit_patch("Retop Fill", patch.points, patch.faces, patch.bindings)
            self.clear_fill_preview()
        elif mode == "Коллапс":
            components = [f"{name}.e[{edge}]" for edge in affected]
            surfaces = self.edit_snap_surfaces()
            if surfaces:
                # Maya renumbers the vertices. Match untouched positions in object space
                # so only vertices produced by the collapse are snapped.
                affected_vertices = {vertex for edge in affected for vertex in edges[edge][:2]}
                before = om.MFnMesh(target).getPoints(om.MSpace.kObject)
                untouched = Counter(tuple(point)[:3] for i, point in enumerate(before)
                                    if i not in affected_vertices)
            syncing = self.panel._selection_syncing
            self.panel._selection_syncing = True
            try:
                # Maya can restore the old active components when the collapse is undone.
                with without_undo():
                    cmds.select(name, replace=True)
                cmds.undoInfo(openChunk=True, chunkName="Retop Collapse")
                try:
                    cmds.polyCollapseEdge(components, constructionHistory=False)
                    if surfaces:
                        after = om.MFnMesh(target).getPoints(om.MSpace.kObject)
                        if len(after) < len(before):
                            matrix = target.inclusiveMatrix()
                            positions = {}
                            for i, point in enumerate(after):
                                key = tuple(point)[:3]
                                if untouched[key]:
                                    untouched[key] -= 1
                                else:
                                    positions[i] = point*matrix
                            move_vertices(target, self.snap_edit_positions(positions, surfaces), "Retop Snap Collapse")
                finally:
                    cmds.undoInfo(closeChunk=True)
            finally:
                self.panel._selection_syncing = syncing
        self.edge_pick = self.edge = None
        with without_undo():
            self.panel.clear_lp_selection()
        self.edge_ring_hover = []

    def pick_delete_component(self, cursor, loop=False):
        target = self.panel.session.target
        if target is None or not target.isValid():
            return None
        if loop:
            component = self.pick_delete_component(cursor, loop=False)
            if component is not None and component[1] == "f":
                faces = self.face_island(target, component[2])
                mesh = om.MFnMesh(target)
                vertices = {vertex for face in faces for vertex in mesh.getPolygonVertices(face)}
                return target, "shell", sorted(faces), [mesh.getPoint(i, om.MSpace.kWorld) for i in sorted(vertices)]
            pick = self.pick_edit_edge(cursor)
            if pick is None:
                return None
            seed = pick[0]
            points, edges = self.visible_border_geometry()
            boundary = edges[seed][2]
            indices = (self.border_loop(edges, seed) if boundary else []) or self.slide_loop(
                target, seed, boundary=boundary)
            if len(indices) < 2:
                return None
            indices = sorted(indices)
            return target, "loop", indices, [(points[edges[i][0]], points[edges[i][1]]) for i in indices]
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

    @staticmethod
    def face_island(target, seed):
        """Faces connected through edges, excluding vertex-only contacts."""
        face = om.MItMeshPolygon(target)
        selected, pending = {seed}, [seed]
        while pending:
            face.setIndex(pending.pop())
            for other in face.getConnectedFaces():
                if other not in selected:
                    selected.add(other)
                    pending.append(other)
        return selected

    def delete_component(self, pick):
        target, kind, index, _ = pick
        if not target.isValid() or target != self.panel.session.target:
            return
        name = target.fullPathName()
        self.require_edit_mask(target, vertices=[index] if kind == "vtx" else (),
                               edges=index if kind == "loop" else [index] if kind == "e" else (),
                               faces=index if kind == "shell" else [index] if kind == "f" else ())
        if kind == "shell":
            cmds.delete([f"{name}.f[{face}]" for face in index])
            self.delete_pick = None
            with without_undo():
                self.panel.clear_lp_selection()
            return
        if kind == "loop":
            iterator = om.MItMeshEdge(target)
            iterator.setIndex(index[0])
            if iterator.onBoundary():
                faces = set()
                for edge in index:
                    iterator.setIndex(edge)
                    faces.update(iterator.getConnectedFaces())
                cmds.delete([f"{name}.f[{face}]" for face in sorted(faces)])
            else:
                cmds.polyDelEdge([f"{name}.e[{edge}]" for edge in index],
                                 cleanVertices=True, constructionHistory=False)
            self.delete_pick = None
            with without_undo():
                self.panel.clear_lp_selection()
            return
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
        with without_undo():
            self.panel.clear_lp_selection()

    def points_rim_vertex(self, cursor):
        geometry = self.visible_border_geometry()
        if not geometry:
            return None
        points, edges = geometry
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        scales = {}
        for a, b, boundary in edges:
            if boundary:
                length = (points[b]-points[a]).length()
                for i in (a, b):
                    scales[i] = max(scales.get(i, 0.), length)
        candidates = []
        cursor = QtCore.QPointF(cursor)
        for i in scales:
            x, y, visible = projection.point(points[i])
            if visible:
                pixel = QtCore.QPointF(x, projection.height-1-y)
                distance = QtCore.QLineF(cursor, pixel).length()
                if distance <= VERTEX_SNAP_RADIUS:
                    candidates.append((distance, i, pixel))
        for _, i, pixel in sorted(candidates, key=lambda item: item[:2]):
            hit = self.hit(pixel, [self.panel.session.target])
            origin, _ = self.view_ray(pixel)
            if hit is None or (points[i]-origin).length() <= hit.distance + .08*scales[i]:
                return points[i], i
        return None

    def add_free_point(self, cursor):
        vertex = None
        rim = self.points_rim_vertex(cursor)
        if rim is not None:
            point, vertex = rim
        elif self.panel.snap_enabled.isChecked():
            corner = self.corner(cursor)
            if corner is None:
                return
            point, vertex = corner
        else:
            origin, direction = self.view_ray(cursor)
            camera = om.MFnCamera(self.view.getCamera())
            normal = camera.viewDirection(om.MSpace.kWorld)
            if self.free_points:
                anchor = self.free_points[0][0]
            else:
                hit = self.hit(cursor)
                anchor = hit.point if hit else camera.eyePoint(om.MSpace.kWorld) + normal * camera.centerOfInterest
            point = intersect_plane(origin, direction, anchor, normal)
        if point is not None and all((point - other).length() > 1e-8 for other, _ in self.free_points):
            self.free_points.append((om.MPoint(point), vertex))

    def create_face(self, corners=None, bridge_edges=(), preserve_winding=False):
        chain = (corners is None and self.mode == "Полигоны" and self.panel.polygon_mode == "Quad Draw"
                 and not self.finish_polygon_chain)
        self.finish_polygon_chain = False
        if corners is None:
            if len(self.corners) < 3 or (self.panel.polygon_mode != "N-gon" and len(self.corners) > 4):
                return
            corners = self.order_corners(self.corners)
        points = [point for point, _ in corners]
        origin = points[0]
        normal = sum(((a-origin) ^ (b-origin) for a,b in zip(points, points[1:]+points[:1])), om.MVector())
        if normal.length() < 1e-8 or any((a-b).length() < 1e-8 for i,a in enumerate(points) for b in points[i+1:]):
            raise ValueError("Углы совпадают или грань вырождена.")
        if not self.seeded and not preserve_winding:
            facing = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
            if normal*facing > 0:
                corners = list(reversed(corners))
        target = self.panel.resolve_lp_target()
        if target is not None:
            anchors = [index for _, index in corners if index is not None]
            if not anchors and self.panel.selected_vertices() is not None:
                raise ValueError("Добавляйте сетку от выделенной области LP.")
            self.require_edit_mask(target, vertices=anchors)
        matrix = target.inclusiveMatrixInverse() if target is not None and target.isValid() else om.MMatrix()
        values = [(index,) if index is not None else tuple(ui_distance(v) for v in tuple(point*matrix)[:3])
                  for point, index in corners]
        if target is not None:
            with without_undo():
                cmds.select(target.fullPathName(), replace=True)
        cmds.undoInfo(openChunk=True, chunkName="Retop Polygon")
        try:
            if bridge_edges:
                cmds.polyBridgeEdge(*bridge_edges, divisions=0, constructionHistory=False)
            elif target is not None:
                cmds.polyAppendVertex(append=values, constructionHistory=False)
            else:
                mesh = cmds.polyCreateFacet(point=values, constructionHistory=False, name="LP_new")[0]
                target = path_for(cmds.listRelatives(mesh, shapes=True, fullPath=True)[0])
                self.panel.assign_lp_target(target)
                cmds.select(target.fullPathName(), replace=True)
        finally:
            cmds.undoInfo(closeChunk=True)
        self.corners.clear()
        with without_undo():
            self.panel.clear_lp_selection()
        self.seeded = False
        self.edge = self.hover = None
        if chain:
            mesh = om.MFnMesh(target)
            self.last_polygon = target, mesh.numPolygons
            vertices = list(mesh.getPolygonVertices(mesh.numPolygons-1))
            fresh = {min(vertices, key=lambda vid: (mesh.getPoint(vid, om.MSpace.kWorld)-point).length())
                     for point, index in corners if index is None}
            pair = max(zip(vertices, vertices[1:] + vertices[:1]), key=lambda edge: sum(v in fresh for v in edge))
            self.polygon_chain = [(mesh.getPoint(v, om.MSpace.kWorld), v) for v in reversed(pair)]

    def update_polygon_chain(self, boundary):
        if not self.last_polygon:
            return
        target, count = self.last_polygon
        if not lp_in_scene(target) or target != self.panel.session.target or om.MFnMesh(target).numPolygons != count:
            self.last_polygon = self.polygon_chain = None
            return
        vertices = list(om.MFnMesh(target).getPolygonVertices(count-1))
        if boundary:
            a, b = (vertex for _, vertex in boundary)
            if a in vertices and vertices[vertices.index(a)-1] == b:
                self.polygon_chain = boundary

    def move_polygon_press(self):
        press = self.polygon_press
        if press is None or QtCore.QLineF(press["cursor"], QtCore.QPointF(self.cursor)).length() < 4 and not press.get("moved"):
            return
        target, (before, vertex) = press["target"], press["corner"]
        if vertex is not None and lp_in_scene(target):
            self.require_edit_mask(target, vertices=[vertex])
        if self.panel.snap_enabled.isChecked():
            hit = self.hit(self.cursor)
            after = hit.point if hit else None
        else:
            direction = om.MFnCamera(self.view.getCamera()).viewDirection(om.MSpace.kWorld)
            after = intersect_plane(*self.view_ray(self.cursor), before, direction)
        if after is not None:
            press["moved"] = after
            if vertex is not None and lp_in_scene(target):
                update_points(target, {vertex: after})
                omui.M3dView.scheduleRefreshAllViews()
            self.refresh()

    def finish_polygon_press(self, cancel=False):
        press, self.polygon_press = self.polygon_press, None
        if not press:
            return
        before, vertex = press["corner"]
        target, after = press["target"], press.get("moved")
        if after is not None and vertex is not None and lp_in_scene(target):
            update_points(target, {vertex: before})
            if not cancel:
                self.require_edit_mask(target, vertices=[vertex])
                move_vertices(target, {vertex: after}, "Retop Move Polygon Vertex")
                self.polygon_chain = None
            return
        if not cancel and not press.get("drag_only"):
            self.add_polygon_corner((after, vertex) if after is not None else press["corner"], press["boundary"])

    def add_polygon_corner(self, corner, boundary):
        if not self.corners and boundary and not (corner and corner[1] is not None):
            self.corners = boundary[:]
            self.seeded = True
        elif corner is not None:
            if not self.corners and self.polygon_chain:
                self.corners = self.polygon_chain[:]
                self.seeded = True
            if all((point-corner[0]).length() > 1e-8 for point, _ in self.corners):
                self.corners.append(corner)
                finish = {"Quad Draw": 4, "Треугольники": 3}.get(self.panel.polygon_mode)
                if len(self.corners) == finish:
                    self.queue_edit(self.create_face)
        self.hover = self.edge = None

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
        allowed = getattr(self.panel, "selected_vertices", lambda: None)()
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
                if allowed is not None and index not in allowed:
                    continue
                self.index_relax_point(self.brush, index, point)
            return
        reach_squared = reach * reach
        radius_squared = radius * radius
        candidates = {}
        for index, point in enumerate(points):
            if allowed is not None and index not in allowed:
                continue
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
            if generation != self.generation or not isValid(self.panel):
                return
            self.edit_pending = False
            self.editing = True
            try:
                self.panel.run(edit)
            finally:
                self.editing = False
            if self.holes_visible():
                self.invalidate_border_geometry()
            else:
                self.refresh()

        QtCore.QTimer.singleShot(0, self, apply)

    def resize_cursor(self, wheel_delta):
        if self.mode in ("Перо", "Выделить"):
            field, limit = "radius", 350
        elif self.mode in EDGE_CURSOR_MODES:
            field, limit = "edge_radius", 160
        else:
            return False
        radius = max(8, min(limit, round(getattr(self.panel, field) * 1.15 ** (wheel_delta / 120))))
        setattr(self.panel, field, radius)
        setattr(self.panel.toolbox, "_retop_" + field, radius)
        return True

    @staticmethod
    def points_face_hit(origin, direction, world, triangles):
        hits = []
        for indices in triangles:
            a, b, c = (world[i] for i in indices)
            ab, ac = b-a, c-a
            normal = ab ^ ac
            area = normal*normal
            if area <= 1e-24:
                continue
            point = intersect_plane(origin, direction, a, normal.normal())
            if point is None or (point-origin)*direction < 0:
                continue
            u = ((point-a) ^ ac)*normal/area
            v = (ab ^ (point-a))*normal/area
            if min(u, v, 1-u-v) >= -1e-6:
                hits.append(((point-origin).length(), indices, point))
        return min(hits, key=lambda hit: hit[:2], default=None)

    @staticmethod
    def points_face_triangles(world, diagonal=None):
        if len(world) == 3:
            return ((0, 1, 2),)
        if diagonal is None:
            diagonal = min((0, 1), key=lambda i: (
                (world[i]-world[i+2]).length(),
                tuple(sorted((tuple(world[i])[:3], tuple(world[i+2])[:3])))))
        return tuple(tuple((diagonal+i) % 4 for i in triangle)
                     for triangle in ((0, 1, 2), (0, 2, 3)))

    @staticmethod
    def points_face_pick(origin, direction, world, triangles, pixels, cursor):
        hit = Viewport.points_face_hit(origin, direction, world, triangles)
        if hit:
            return 0., *hit
        nearby = []
        for i, start in enumerate(pixels):
            j = (i+1) % len(pixels)
            end = pixels[j]
            if start is None or end is None:
                continue
            delta = end-start
            length = QtCore.QPointF.dotProduct(delta, delta)
            phase = max(0., min(1., QtCore.QPointF.dotProduct(cursor-start, delta)/length)) if length else .5
            distance = QtCore.QLineF(cursor, start+delta*phase).length()
            if distance <= 8.:
                point = world[i]+(world[j]-world[i])*phase
                if (point-origin)*direction >= 0:
                    triangle = next(triangle for triangle in triangles if i in triangle and j in triangle)
                    nearby.append((distance, (point-origin).length(), triangle, point))
        return min(nearby, key=lambda pick: pick[:3], default=None)

    def points_view_ray(self, cursor, projection):
        if isinstance(projection.matrix, om.MMatrix):
            inverse = projection.matrix.inverse()
            x = 2*cursor.x()/projection.width-1
            y = 2*(projection.height-1-cursor.y())/projection.height-1
            near = om.MPoint(x, y, -1)*inverse
            far = om.MPoint(x, y, 0)*inverse
            if abs(near.w) > 1e-12 and abs(far.w) > 1e-12:
                near.cartesianize()
                far.cartesianize()
                return near, (far-near).normal()
        return self.view_ray(cursor)

    def points_opening_at(self, cursor):
        geometry = self.visible_border_geometry()
        if geometry is None:
            return None
        points, edges = geometry
        border = [dict() for _ in points]
        for index, (a, b, boundary) in enumerate(edges):
            if boundary:
                border[a][b] = border[b][a] = index
        projection = Projection(self.view, self.widget.width(), self.widget.height())
        cursor = QtCore.QPointF(cursor)
        origin, direction = self.points_view_ray(cursor, projection)
        target = self.panel.session.target
        edge = om.MItMeshEdge(target)
        mesh = om.MFnMesh(target)
        candidates = []
        boundary_winding = {}
        for a, neighbors in enumerate(border):
            for b, index in neighbors.items():
                if b <= a:
                    continue
                edge.setIndex(index)
                face = edge.getConnectedFaces()[0]
                vertices = list(mesh.getPolygonVertices(face))
                directed = (b, a) if vertices[(vertices.index(a)+1) % len(vertices)] == b else (a, b)
                boundary_winding[directed] = index, face

        def find_openings(chain):
            for vertex in border[chain[-1]]:
                if vertex == chain[0] and len(chain) >= 3:
                    if chain[1] < chain[-1]:
                        yield chain
                elif len(chain) < 4 and vertex > chain[0] and vertex not in chain:
                    yield from find_openings((*chain, vertex))

        for start, neighbors in enumerate(border):
            if not neighbors:
                continue
            for vertices in find_openings((start,)):
                pairs = tuple(zip(vertices, vertices[1:]+vertices[:1]))
                if pairs[0] not in boundary_winding:
                    vertices = vertices[::-1]
                    pairs = tuple(zip(vertices, vertices[1:]+vertices[:1]))
                if any(pair not in boundary_winding for pair in pairs):
                    continue
                joins, faces = zip(*(boundary_winding[pair] for pair in pairs))
                if len(set(faces)) == 1 or (len(vertices) == 4 and any(
                        (a, b) in boundary_winding or (b, a) in boundary_winding
                        for a, b in ((vertices[0], vertices[2]), (vertices[1], vertices[3])))):
                    continue
                world = [points[i] for i in vertices]
                sides = [b-a for a, b in zip(world, world[1:]+world[:1])]
                turns = [a ^ b for a, b in zip(sides, sides[1:]+sides[:1])]
                normal = sum(turns, om.MVector())
                if any((turn*normal) <= 0 for turn in turns):
                    continue
                pixels = [QtCore.QPointF(x, projection.height-1-y) if visible else None
                          for point in world for x, y, visible in (projection.point(point),)]
                hit = self.points_face_pick(origin, direction, world, self.points_face_triangles(world),
                                            pixels, cursor)
                if hit:
                    candidates.append((hit[0], hit[1], joins, vertices))
        if not candidates:
            return None
        _, distance, joins, vertices = min(candidates)
        lp_hit = self.hit(cursor, [target], ray=(origin, direction))
        if lp_hit and lp_hit.distance <= distance + max(1e-5, distance * .0001):
            return None
        return joins, [(points[vertex], vertex) for vertex in vertices]

    def close_points_opening(self, target, edges, corners):
        if target.isValid() and self.panel.session.target == target:
            self.require_edit_mask(target, edges=edges)
            self.finish_open_points_face((), corners)

    def open_points_edges(self, point):
        geometry = self.visible_border_geometry()
        if not geometry:
            return
        points, edges = geometry
        target = self.panel.session.target
        mesh = om.MFnMesh(target)
        edge = om.MItMeshEdge(target)
        # Find neighboring edges in world space. Cursor coverage is tested
        # on the assembled face, so zoom and foreshortening don't change reach.
        for index, (a, b, boundary) in enumerate(edges):
            if not boundary:
                continue
            world_edge = points[b]-points[a]
            square = world_edge*world_edge
            if square < 1e-16:
                continue
            phase = max(0., min(1., ((point-points[a])*world_edge) / square))
            offset = point-(points[a]+world_edge*phase)
            if offset*offset > 2.25*square:
                continue
            edge.setIndex(index)
            face = list(mesh.getPolygonVertices(edge.getConnectedFaces()[0]))
            endpoints = [(points[b], b), (points[a], a)] if face[(face.index(a)+1) % len(face)] == b else [
                (points[a], a), (points[b], b)]
            yield endpoints

    def open_points_face_at(self, cursor):
        geometry = self.visible_border_geometry()
        if not geometry and not self.free_points:
            return None
        points, edges = geometry or ([], [])
        cursor = QtCore.QPointF(cursor)
        by_vertex = {}
        connections = {}
        for index, (a, b, boundary) in enumerate(edges):
            connections[frozenset((a, b))] = boundary
            if boundary:
                by_vertex.setdefault(a, []).append((index, b))
                by_vertex.setdefault(b, []).append((index, a))

        projection = Projection(self.view, self.widget.width(), self.widget.height())
        projected = {}

        def screen(point):
            key = tuple(point)[:3]
            if key not in projected:
                x, y, visible = projection.point(point)
                projected[key] = QtCore.QPointF(x, projection.height-1-y) if visible else None
            return projected[key]

        best = None
        edge_drafts = {}
        target = self.panel.session.target
        origin, direction = self.points_view_ray(cursor, projection)
        lp_hit = self.hit(cursor, [target], ray=(origin, direction)) if geometry else None
        edge = om.MItMeshEdge(target) if edges else None
        mesh = om.MFnMesh(target) if edges else None
        vertex_it = om.MItMeshVertex(target) if edges else None
        face_iterator = om.MItMeshPolygon(target) if edges else None
        incident_faces = {}
        face_triangles = {}
        rim_winding = {}
        for a, adjacent in by_vertex.items():
            for index, b in adjacent:
                if a >= b:
                    continue
                edge.setIndex(index)
                face = list(mesh.getPolygonVertices(edge.getConnectedFaces()[0]))
                rim_winding[a, b] = face[(face.index(a)+1) % len(face)] != b
                rim_winding[b, a] = not rim_winding[a, b]

        def distance_to_ray(first, last):
            start = first-origin
            start -= direction*(start*direction)
            side = last-first
            side -= direction*(side*direction)
            square = side*side
            phase = max(0., min(1., -(start*side)/square)) if square > 1e-20 else .5
            return (start+phase*side).length()

        def available_diagonal(corners):
            options = []
            for i in (0, 1):
                a, va = corners[i]
                b, vb = corners[i+2]
                if frozenset((va, vb)) not in connections:
                    options.append(((a-b).length(), tuple(sorted((tuple(a)[:3], tuple(b)[:3]))), i))
            return min(options)[2] if options else None

        def overlaps_lp(corners, normal, sides):
            if vertex_it is None:
                return False
            nearby = {lp_hit.face} if lp_hit else set()
            for _, vertex in corners:
                if vertex is not None:
                    if vertex not in incident_faces:
                        vertex_it.setIndex(vertex)
                        incident_faces[vertex] = tuple(vertex_it.getConnectedFaces())
                    nearby.update(incident_faces[vertex])
            if not nearby:
                return False
            scale = min(side.length() for side in sides)
            if scale <= 1e-10:
                return True
            origin = corners[0][0]
            axis = sides[0].normal()
            normal = normal.normal()
            vertical = normal ^ axis

            def project(point):
                return QtCore.QPointF((point-origin)*axis/scale, (point-origin)*vertical/scale)

            def path(vertices):
                result = QtGui.QPainterPath()
                result.addPolygon(QtGui.QPolygonF([project(point) for point in vertices]))
                result.closeSubpath()
                return result

            def cross(a, b):
                return a.x()*b.y()-a.y()*b.x()

            candidate = path([point for point, _ in corners])
            for face in nearby:
                if face not in face_triangles:
                    face_iterator.setIndex(face)
                    face_triangles[face] = face_iterator.getTriangles(om.MSpace.kWorld)[0]
                vertices = face_triangles[face]
                for i in range(0, len(vertices), 3):
                    triangle = vertices[i:i+3]
                    heights = [(point-origin)*normal/scale for point in triangle]
                    if min(heights) > .12 or max(heights) < -.12:
                        continue
                    a, b, c = map(project, triangle)
                    area = cross(b-a, c-a)
                    if abs(area) < 1e-8:
                        continue
                    for overlap in candidate.intersected(path(triangle)).toFillPolygons():
                        ring = list(overlap)
                        if abs(sum(cross(p, q) for p, q in zip(ring, ring[1:]+ring[:1]))) <= 2e-5:
                            continue
                        depths = []
                        for point in ring:
                            u, v = cross(point-a, c-a)/area, cross(b-a, point-a)/area
                            depths.append(heights[0]*(1-u-v)+heights[1]*u+heights[2]*v)
                        # Evaluate depth inside the overlap, away from a shared seam.
                        center = sum(depths)/len(depths)
                        crosses_plane = min(depths) < -1e-5 and max(depths) > 1e-5
                        if abs(center) <= .12 or crosses_plane:
                            return True
            return False

        def consider(corners, indices, split_flat=False, split_rim=True):
            nonlocal best
            vertices = [vertex for _, vertex in corners if vertex is not None]
            if len(set(vertices)) != len(vertices):
                return
            joins = [connections.get(frozenset((a, b)))
                     for (_, a), (_, b) in zip(corners, corners[1:] + corners[:1])]
            if False in joins:
                return
            winding = {rim_winding[a, b] for (_, a), (_, b) in zip(corners, corners[1:]+corners[:1])
                       if (a, b) in rim_winding}
            if len(winding) > 1:
                return
            if winding == {False}:
                corners = corners[::-1]
                joins = joins[:-1][::-1]+joins[-1:]
            polygon = [screen(point) for point, _ in corners]
            world = [point for point, _ in corners]
            sides = [b-a for a, b in zip(world, world[1:] + world[:1])]
            for i, join in enumerate(joins):
                j = (i+1) % len(corners)
                if join is not None or not sides[i].length():
                    continue
                first, last = corners[i][1], corners[j][1]
                common = {v for _, v in by_vertex.get(first, ())}
                common.intersection_update(v for _, v in by_vertex.get(last, ()))
                for middle in sorted(common-set(vertices)):
                    offset = points[middle]-world[i]
                    span = sides[i].length()
                    phase = (offset*sides[i])/(span*span)
                    if not .03 < phase < .97 or (offset-sides[i]*phase).length() > .12*span:
                        continue
                    if len(corners) == 3 and split_rim:
                        apex = corners[(i+2) % 3]
                        anchor = points[middle], middle
                        for triangle in ([corners[i], anchor, apex], [anchor, corners[j], apex]):
                            used = tuple(k for k in indices
                                         if any(self.free_points[k][0] == point for point, _ in triangle))
                            consider(triangle, used, split_flat=True, split_rim=False)
                    return
            turns = [a ^ b for a, b in zip(sides, sides[1:] + sides[:1])]
            normal = sum(turns, om.MVector())
            if normal.length() < 1e-10 or any(turn * normal < -1e-8 for turn in turns):
                return
            if len(corners) == 4:
                flat = [(i+1) % 4 for i, (a, b) in enumerate(zip(sides, sides[1:]+sides[:1]))
                        if turns[i].length() <= 1e-5*a.length()*b.length()]
                if flat:
                    if len(flat) == 1:
                        a = flat[0]
                        for offsets in ((0, 1, 2), (0, 2, 3)):
                            triangle = [corners[(a+i) % 4] for i in offsets]
                            used = tuple(i for i in indices
                                         if any(self.free_points[i][0] == point for point, _ in triangle))
                            consider(triangle, used, split_flat=True)
                    return
            diagonal = available_diagonal(corners) if len(corners) == 4 else None
            triangles = self.points_face_triangles(world, diagonal)
            pick = self.points_face_pick(origin, direction, world, triangles, polygon, cursor)
            if pick is None:
                return
            margin, depth, half, contact = pick
            if overlaps_lp(corners, normal, sides):
                return
            if lp_hit:
                if len(vertices) == len(world) and set(vertices) <= set(mesh.getPolygonVertices(lp_hit.face)):
                    return
                allowance = .12 * min(edge.length() for edge in sides)
                if lp_hit.distance + allowance < depth:
                    return
            distances = [(contact-point).length() for point in world]
            # Prefer a local quad over its triangle, but don't reach much
            # farther just to gain a corner or reuse another LP edge.
            reach = max(distances) * (.9 if len(polygon) == 4 else 1.)
            if split_flat:
                # The triangle preserves the rim vertex that a wider quad skips.
                reach *= .8
            elif indices and any(dots[i][1] is not None for i in indices):
                reach *= .9
            score = (margin > 0, reach, sum(distances) / len(distances), -joins.count(True),
                     tuple(sorted(tuple(point)[:3] for point in world)))
            if best is None or score < best[0]:
                best = score, indices, corners, diagonal, half, contact

        dots = {}
        for point_index, (point, vertex) in enumerate(self.free_points):
            if vertex is not None and (vertex >= len(points) or (points[vertex]-point).length() > 1e-5):
                vertex = None
            apex = (point, vertex)
            dots[point_index] = apex
            for endpoints in self.open_points_edges(point):
                a, b = (item[1] for item in endpoints)
                consider(endpoints + [apex], (point_index,))
                edge_drafts.setdefault((a, b), []).append((point_index, apex))
                # The short leg of an L-shaped border can be far from the
                # new point. Follow topology from the nearby edge to find it.
                for shared, opposite in ((a, b), (b, a)):
                    for edge_index, other in by_vertex.get(shared, ()):
                        if other in (opposite, vertex):
                            continue
                        edge.setIndex(edge_index)
                        face = list(mesh.getPolygonVertices(edge.getConnectedFaces()[0]))
                        previous = face[(face.index(shared)+1) % len(face)] == other
                        if previous == (shared == a):
                            corner = points[other], other
                            chain = [corner, *endpoints] if shared == a else [*endpoints, corner]
                            consider(chain + [apex], (point_index,))

        for (a, b), drafts in edge_drafts.items():
            endpoints = [(points[a], a), (points[b], b)]
            reach = 2 * (points[a]-points[b]).length()
            local = dict(drafts)
            for i, first in drafts:
                for j, second in dots.items():
                    if j == i or (j in local and j < i) or (first[0]-second[0]).length() > reach:
                        continue
                    # Pair both dots with the edge in 3D before testing the cursor.
                    # The other pairing can cross at the center of the quad.
                    direct = (points[b]-first[0]).length() + (points[a]-second[0]).length()
                    reverse = (points[b]-second[0]).length() + (points[a]-first[0]).length()
                    ordered = [first, second] if direct <= reverse else [second, first]
                    consider(endpoints + ordered, (i, j))
        if len(dots) >= 3:
            nearest = sorted(dots, key=lambda i: (distance_to_ray(dots[i][0], dots[i][0]), i))[:4]
            for count in (4, 3):
                group = nearest[:count]
                if len(group) != count:
                    continue
                world = [dots[i][0] for i in group]
                center = sum((om.MVector(point) for point in world), om.MVector()) / count
                offsets = {i: om.MVector(dots[i][0])-center for i in group}
                axis = max(offsets.values(), key=lambda offset: offset.length()).normal()
                normal = max((axis ^ offset for offset in offsets.values()),
                             key=lambda vector: vector.length()).normal()
                across = normal ^ axis
                ordered = sorted(group, key=lambda i: atan2(offsets[i]*across, offsets[i]*axis))
                consider([dots[i] for i in ordered], ordered)

        local_edges = []
        for (a, b), forward in rim_winding.items():
            if not forward:
                continue
            span = (points[b]-points[a]).length()
            distance = distance_to_ray(points[a], points[b])
            if span > 1e-10 and distance <= 3*span:
                local_edges.append((distance, (a, b)))
        local_edges = sorted(local_edges)
        for i, (_, (a, b)) in enumerate(local_edges[:24]):
            for _, (c, d) in local_edges[i+1:24]:
                if len({a, b, c, d}) != 4:
                    continue
                first, second = points[b]-points[a], points[c]-points[d]
                span = max(first.length(), second.length())
                gap = max((points[b]-points[c]).length(), (points[d]-points[a]).length())
                across = points[d]+second*.5-(points[a]+first*.5)
                axis = (first+second).normal()
                if gap > 5*span or (gap > 2.5*span and (first*second <= 0 or abs(across*axis) > .65*span)):
                    continue
                consider([(points[j], j) for j in (a, b, c, d)], ())

        def follow(chain):
            for _, other in by_vertex[chain[-1]]:
                if other not in chain and rim_winding[chain[-1], other]:
                    yield (*chain, other)

        # Test contiguous rim chains even when a bridge candidate also exists.
        tested = set()
        for _, (a, b) in local_edges:
            starts = [(a, b)]
            starts.extend((other, a, b) for _, other in by_vertex[a]
                          if other != b and rim_winding[other, a])
            for chain in starts:
                triples = [chain] if len(chain) == 3 else list(follow(chain))
                for triple in triples:
                    for candidate in (triple, *follow(triple)):
                        if candidate in tested:
                            continue
                        tested.add(candidate)
                        consider([(points[i], i) for i in candidate], ())
        if best is None:
            return None
        _, indices, corners, diagonal, half, contact = best
        if diagonal is not None:
            a = corners[diagonal][0]
            axis = (corners[(diagonal+2) % 4][0]-a).normal()
            other = next(i for i in half if i not in (diagonal, (diagonal+2) % 4))
            offset = contact-a
            tip = corners[other][0]-a
            height = (tip-axis*(tip*axis)).length()
            if (offset-axis*(offset*axis)).length() > .22*height:
                triangle = [corners[i] for i in half]
                indices = [i for i in indices if any(dots[i][0] == point for point, _ in triangle)]
                corners = triangle
        return indices, corners

    def finish_open_points_face(self, indices, corners):
        used = [point for point, _ in corners]
        bridge_edges = ()
        target = self.panel.session.target
        preserve_winding = False
        if target is not None and any(i is not None for _, i in corners):
            _, edges = self.visible_border_geometry()
            vertices = [i for _, i in corners]
            rim = {frozenset((a, b)): i for i, (a, b, boundary) in enumerate(edges) if boundary}
            joins = [rim.get(frozenset((a, b))) for a, b in zip(vertices, vertices[1:]+vertices[:1])]
            attached = [i for i, edge in enumerate(joins) if edge is not None]
            preserve_winding = bool(attached)
            if len(corners) == 4 and attached in ([0, 2], [1, 3]):
                bridge_edges = tuple(f"{target.fullPathName()}.e[{joins[i]}]" for i in attached)
        self.create_face(corners, bridge_edges=bridge_edges, preserve_winding=preserve_winding)
        self.point_face = None
        self.free_points[:] = [(point, vertex) for i, (point, vertex) in enumerate(self.free_points)
                               if i not in indices and all((point-other).length() > 1e-8 for other in used)]
        self.sync_canvas()

    def update_points_preview(self, cursor):
        face = self.points_opening_at(cursor) or self.open_points_face_at(cursor)
        preview = face[1] if face else None
        if preview != self.point_face:
            self.point_face = preview
            self.refresh()

    def reset_smart_preview(self):
        self.smart_inputs = None
        self.smart_wire = ()
        self.smart_projected = None

    def build_smart_patch(self):
        panel = self.panel
        return smart_mesh(panel.smart_mode.currentText(), self.strokes.guides, panel.session.references,
                          panel.smart_u.value(), panel.smart_v.value(), panel.smart_width.value(),
                          panel.session.target)

    def update_smart_preview(self):
        panel = self.panel
        mode = panel.smart_mode.currentText()
        panel.sync_smart_density()
        if self.strokes.drag is not None:
            return
        guides = tuple(self.strokes.guides)
        inputs = (mode, panel.manual_smart_u(), panel.smart_v.value(), panel.smart_width.value(),
                  panel.session.target, tuple(map(id, guides)))
        if self.smart_inputs is not None and self.smart_inputs[0] == inputs:
            return
        self.smart_inputs = inputs, guides
        self.smart_wire = ()
        self.smart_projected = None
        panel.smart_apply.setEnabled(False)
        hint = {
            "Strip": "Нарисуйте один центральный штрих.",
            "Loft": "Нарисуйте два или больше параллельных штрихов.",
            "Quadrangulation": "Нарисуйте петлю или пересеките штрихи в углах.",
        }[mode]
        if not guides or (mode == "Loft" and len(guides) < 2):
            panel.set_smart_seam(None)
            panel.smart_hint.setText(hint)
            return
        seams = ()
        if mode == "Quadrangulation":
            try:
                _, seams = quad_outline(guides, panel.session.target)
            except (RuntimeError, ValueError) as error:
                panel.set_smart_seam(None)
                panel.smart_hint.setText(str(error))
                return
        panel.set_smart_seam(*(len(seam)-1 for seam in seams))
        try:
            points, faces, bindings = self.build_smart_patch()
        except (RuntimeError, ValueError) as error:
            panel.smart_hint.setText(str(error))
            return
        border = {tuple(sorted(edge)) for edge in boundary_edges(faces)}
        edges = {tuple(sorted((a, b))) for face in faces for a, b in zip(face, face[1:]+face[:1])}
        welded = {edge for edge in border if all(i in bindings for i in edge)}
        self.smart_wire = [[(points[a], points[b]) for a, b in group]
                           for group in (edges-border, border-welded, welded)]
        panel.smart_apply.setEnabled(True)
        if mode == "Quadrangulation":
            hint = {0: "Правьте контур и U/V.",
                    1: "Шаг вдоль шва задан LP. Настройте V.",
                    2: "U и V заданы краями LP."}[len(seams)]
            panel.smart_hint.setText(f"Квадов: {len(faces)}. {hint} Enter — применить.")
        else:
            panel.smart_hint.setText(f"Квадов: {len(faces)}. Enter — применить.")

    def apply_strokes(self):
        session = self.panel.session
        self.panel.resolve_lp_target()
        session.validate()
        smart = self.mode == SMART_RETOPO
        if smart:
            points, faces, bindings = self.build_smart_patch()
        else:
            points, faces, bindings = draft_mesh(self.strokes.guides, session.references,
                                                 self.panel.ring_segments, session.target)
            if not faces:
                raise ValueError("Штрихи не образуют замкнутые ячейки или кольца с продольным штрихом.")
        self.commit_patch("Smart Retopo" if smart else "Retop Strokes", points, faces, bindings)
        self.strokes.clear()
        self.reset_smart_preview()

    def commit_patch(self, name, points, faces, bindings):
        session = self.panel.session
        if session.target is not None:
            if not bindings and self.panel.selected_vertices() is not None:
                raise ValueError("Добавляйте сетку от выделенной области LP.")
            self.require_edit_mask(session.target, vertices=bindings.values())
        if not cmds.undoInfo(query=True, state=True):
            raise ValueError("Включите Undo в настройках Maya перед добавлением сетки.")
        # A failed first command must never undo a previous patch.
        if cmds.undoInfo(query=True, undoName=True) == name:
            name = f"{name} ({len(faces)})"
        cmds.undoInfo(openChunk=True, chunkName=name)
        try:
            try:
                target = append_faces(session.target, points, faces, bindings)
                if session.target is None:
                    self.panel.assign_lp_target(target)
                cmds.select(target.fullPathName(), replace=True)
            finally:
                cmds.undoInfo(closeChunk=True)
        except (RuntimeError, ValueError):
            if cmds.undoInfo(query=True, undoName=True) == name:
                cmds.undo()
            raise
        self.panel.update_lp_label()
        with without_undo():
            self.panel.clear_lp_selection()
        self.panel.sync_native_display()

    def stroke_key(self, watched, event):
        if (self.widget is None or not isValid(self.widget) or watched.window() is not self.widget.window()
                or isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                        QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))):
            return False
        draft = self.strokes
        if event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and draft.anchor is not None:
            return False
        if event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and draft.guides:
            action = lambda: self.queue_edit(self.apply_strokes)
        elif event.key() == QtCore.Qt.Key_Escape and draft.anchor is not None:
            action = draft.undo_last
        elif event.key() == QtCore.Qt.Key_Escape and (draft.guides or draft.drag):
            def action():
                draft.clear()
                self.reset_smart_preview()
        elif event.key() in (QtCore.Qt.Key_Delete, QtCore.Qt.Key_Backspace) and draft.selected is not None:
            action = draft.remove_selected
        elif event.matches(QtGui.QKeySequence.Undo) and (draft.undo or draft.drag or draft.anchor):
            action = draft.undo_last
        else:
            return False
        event.accept()
        if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
            action()
            self.refresh()
        return True

    def stroke_mouse(self, kind, event):
        draft = self.strokes
        modifiers = event.modifiers()
        if kind == QtCore.QEvent.Wheel and modifiers & QtCore.Qt.ControlModifier:
            delta = event.angleDelta().y()
            if not delta:
                return False
            direction = 1 if delta > 0 else -1
            if self.mode == SMART_RETOPO:
                spans = self.panel.smart_v if modifiers & QtCore.Qt.ShiftModifier else self.panel.smart_u
                if spans.isEnabled():
                    spans.setValue(spans.value() + direction)
            else:
                self.panel.ring_segments = max(3, min(64, self.panel.ring_segments + direction))
                cmds.optionVar(intValue=("ModelPack_RetopRingSegments", self.panel.ring_segments))
        elif modifiers & (QtCore.Qt.AltModifier | QtCore.Qt.ControlModifier):
            draft.cancel_drag()
            self.restore_cursor()
            self.refresh()
            return False
        elif kind == QtCore.QEvent.MouseMove:
            self.set_work_cursor(True)
            draft.move(self, self.cursor)
        elif kind == QtCore.QEvent.MouseButtonPress and not self.edit_pending:
            if event.button() == QtCore.Qt.LeftButton:
                draft.start(self, self.cursor)
                self.widget.setFocus(QtCore.Qt.MouseFocusReason)
            elif event.button() == QtCore.Qt.RightButton:
                pick = draft.pick(self, self.cursor, handles=False)
                draft.selected = pick[0] if pick else None
            else:
                return False
        elif kind == QtCore.QEvent.MouseButtonRelease and event.button() == QtCore.Qt.LeftButton:
            if draft.drag is not None:
                draft.move(self, self.cursor)
                self.queue_edit(lambda: draft.finish(self))
        elif kind not in (QtCore.QEvent.MouseButtonRelease, QtCore.QEvent.MouseButtonDblClick):
            return False
        self.refresh()
        return True

    def eventFilter(self, watched, event):
        if getattr(self.panel.toolbox, "retop_selection_owns_input", lambda: False)():
            return False
        kind = event.type()
        if (kind == QtCore.QEvent.ContextMenu and self.custom_points_active()
                and event.reason() == QtGui.QContextMenuEvent.Mouse and isinstance(watched, QtWidgets.QWidget)
                and self.attach(event.globalPos(), watched)):
            return True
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
                        QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress, QtCore.QEvent.KeyRelease):
            return False
        if (self.mode == SMART_RETOPO and self.strokes is not None
                and isinstance(watched, QtGui.QWindow) and self.widget is not None and isValid(self.widget)
                and watched is self.widget.window().windowHandle()
                and kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)):
            focus = QtWidgets.QApplication.focusWidget()
            if focus is not None:
                return self.stroke_key(focus, event)
        if (self.mode == "Нож" and self.knife
                and kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress, QtCore.QEvent.KeyRelease)
                and event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)
                and self.widget is not None and isValid(self.widget)):
            window = self.widget.window()
            focus = QtWidgets.QApplication.focusWidget()
            text_editors = (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                            QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox)
            if ((isinstance(watched, QtWidgets.QWidget) and watched.window() is window
                 and not isinstance(watched, text_editors))
                    or (isinstance(watched, QtGui.QWindow) and watched is window.windowHandle()
                        and not isinstance(focus, text_editors))):
                event.accept()
                if not event.isAutoRepeat():
                    # The deferred edit also deduplicates events from one key stroke.
                    self.queue_edit(self.finish_knife)
                return True
        if not isinstance(watched, QtWidgets.QWidget):
            return False
        try:
            point = event.globalPosition().toPoint() if hasattr(event, "globalPosition") else QtGui.QCursor.pos()
            if kind in (QtCore.QEvent.KeyPress, QtCore.QEvent.KeyRelease) and event.key() == QtCore.Qt.Key_Shift:
                if (self.mode in ("Удалить", "Скользить") and self.widget is not None and isValid(self.widget)
                        and watched.window() is self.widget.window()
                        and self.widget.rect().contains(self.widget.mapFromGlobal(point))):
                    self.cursor = self.widget.mapFromGlobal(point)
                    held = kind == QtCore.QEvent.KeyPress
                    if self.mode == "Скользить":
                        self.update_slide_hover(held)
                        self.set_work_cursor(self.edge_pick is not None)
                    else:
                        self.delete_pick = self.pick_delete_component(self.cursor, loop=held)
                        self.set_work_cursor(self.delete_pick is not None)
                    self.refresh()
                return False
            if kind == QtCore.QEvent.KeyRelease:
                return False
            if self.mode in STROKE_MODES and self.strokes is not None:
                if kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
                    return self.stroke_key(watched, event)
                if not self.attach(point, watched):
                    if kind == QtCore.QEvent.MouseButtonRelease and event.button() == QtCore.Qt.LeftButton:
                        self.strokes.cancel_drag()
                        self.refresh()
                    return False
                self.cursor = self.widget.mapFromGlobal(point)
                return self.stroke_mouse(kind, event)
            if self.mode not in CUSTOM_MODES and not self.custom_points_active():
                if kind == QtCore.QEvent.MouseMove and self.attach(point, watched):
                    if event.modifiers() & QtCore.Qt.AltModifier:
                        self.restore_cursor()
                    else:
                        local = self.widget.mapFromGlobal(point)
                        native = self.widget.cursor().shape()
                        available = self.hit(local) is not None and native != QtCore.Qt.ForbiddenCursor
                        self.set_work_cursor(available)
                return False
            if (self.mode == "Полигоны" and kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                    and event.key() == QtCore.Qt.Key_Escape and self.widget is not None and isValid(self.widget)
                    and watched.window() is self.widget.window()
                    and not isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                                 QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))):
                event.accept()
                if kind == QtCore.QEvent.KeyPress:
                    self.finish_polygon_press(cancel=True)
                    self.corners.clear()
                    self.seeded = self.finish_polygon_chain = False
                    self.last_polygon = self.polygon_chain = self.edge = self.hover = None
                    self.refresh()
                return True
            if (kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                    and ((self.mode == "Полигоны" and self.corners) or (self.mode == "Нож" and self.knife)
                         or (self.custom_points_active() and self.free_points and self.free_points[-1][1] is None))
                    and not isinstance(watched, (QtWidgets.QLineEdit, QtWidgets.QTextEdit,
                                                 QtWidgets.QPlainTextEdit, QtWidgets.QAbstractSpinBox))
                    and self.widget is not None and isValid(self.widget)
                    and watched.window() is self.widget.window()
                    and self.widget.rect().contains(self.widget.mapFromGlobal(point))
                    and event.matches(QtGui.QKeySequence.Undo)):
                if kind == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                    if self.custom_points_active():
                        self.free_points.pop()
                        self.point_face = None
                    elif self.mode == "Нож":
                        count = self.knife_steps.pop() if self.knife_steps else 1
                        del self.knife[-count:]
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
                    self.selection_finish()
                    self.finish_polygon_press(cancel=True)
                    if self.brush:
                        self.queue_edit(self.brush_finish)
                    self.detail = self.delete_pick = None
                    self.refresh()
                return False
            self.cursor = self.widget.mapFromGlobal(point)
            if kind == QtCore.QEvent.KeyPress:
                if event.key() == QtCore.Qt.Key_Escape:
                    self.selection_finish()
                    self.finish_polygon_press(cancel=True)
                    self.last_polygon = self.polygon_chain = None
                    self.free_points.clear()
                    self.point_face = None
                    self.corners.clear()
                    self.hover = None
                    if self.brush:
                        self.queue_edit(lambda: self.brush_finish(commit=False))
                    self.seeded = False
                    self.edge = None
                    self.detail = self.delete_pick = None
                    self.knife.clear()
                    self.knife_steps.clear()
                    self.knife_ring.clear()
                    self.knife_hover = None
                elif event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and self.mode == "Полигоны":
                    self.queue_edit(self.create_face)
                else:
                    return False
            elif (event.modifiers() & QtCore.Qt.AltModifier or
                  self.mode not in ("Нож", "Выделить") and event.modifiers() & QtCore.Qt.ControlModifier):
                self.selection_finish()
                if kind == QtCore.QEvent.MouseMove:
                    self.selection_finish()
                    self.restore_cursor()
                    self.hover = self.edge = None
                    self.point_face = None
                    self.edge_pick = None
                    self.edge_ring_hover = []
                    if self.mode == "Заполнить":
                        self.update_fill_preview(None)
                    self.delete_pick = None
                    self.knife_hover = None
                    self.refresh()
                return False
            elif kind == QtCore.QEvent.Wheel:
                self.selection_finish()
                if not self.resize_cursor(event.angleDelta().y()):
                    return False
            elif kind == QtCore.QEvent.MouseMove:
                if self.mode == "Выделить":
                    self.selection_move(self.cursor)
                    self.set_work_cursor(self.panel.session.target is not None)
                elif self.custom_points_active():
                    self.set_work_cursor(True)
                    self.update_points_preview(self.cursor)
                elif self.mode == "Полигоны":
                    if self.polygon_press:
                        self.move_polygon_press()
                        return True
                    boundary = self.boundary_at(self.cursor)
                    if not self.corners:
                        self.update_polygon_chain(boundary)
                    corner = self.placement_at(self.cursor, boundary)
                    self.edge = boundary if not self.corners and boundary and not (corner and corner[1] is not None) else None
                    self.hover = None if self.edge else corner
                    self.set_work_cursor(self.edge is not None or self.hover is not None)
                elif self.mode == "Удалить":
                    self.delete_pick = self.pick_delete_component(
                        self.cursor, loop=bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                    self.set_work_cursor(self.delete_pick is not None)
                elif self.mode == "Нож":
                    self.edge_pick = self.pick_edit_edge(self.cursor)
                    ring = not self.knife and bool(event.modifiers() & QtCore.Qt.ControlModifier)
                    self.knife_ring = self.preview_knife_ring(self.edge_pick) if ring else []
                    self.update_knife_hover(None if ring else self.edge_pick,
                                           bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                    self.edge = self.edge_pick[2] if self.edge_pick else None
                    self.set_work_cursor(bool(self.knife_hover or self.knife_ring))
                elif self.mode in EDGE_MODES:
                    if self.detail:
                        self.move_detail(self.cursor)
                    else:
                        self.edge_pick = self.pick_edit_edge(self.cursor, boundary_only=self.mode == "Заполнить")
                        if self.mode == "Заполнить":
                            self.update_fill_preview(self.edge_pick)
                        if self.mode == "Сдвинуть" and self.edge_pick and self.close_vertex(
                                self.cursor, self.edge_pick[2]) is None:
                            self.edge_pick = None
                        self.edge = (self.edge_pick[2] if self.edge_pick and
                                     self.mode != "Отверстия" else None)
                        self.edge_ring_hover = []
                        if self.mode == "Скользить":
                            self.update_slide_hover(bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                        if (self.edge_pick and self.mode == "Коллапс" and
                                event.modifiers() & QtCore.Qt.ShiftModifier):
                            _, edges = self.edge_geometry()
                            self.edge_ring_hover = self.split_ring(
                                self.panel.session.target, edges, self.edge_pick[0])
                    available = self.fill_preview is not None if self.mode == "Заполнить" else (
                        self.detail is not None or self.edge_pick is not None)
                    self.set_work_cursor(available)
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
            elif self.custom_points_active() and event.button() == QtCore.Qt.RightButton:
                if kind == QtCore.QEvent.MouseButtonPress and not self.edit_pending:
                    opening = self.points_opening_at(self.cursor)
                    if opening is not None:
                        target = self.panel.session.target
                        self.queue_edit(lambda: self.close_points_opening(target, *opening))
                    elif face := self.open_points_face_at(self.cursor):
                        self.queue_edit(lambda: self.finish_open_points_face(*face))
                return True
            elif event.button() != QtCore.Qt.LeftButton:
                return False
            elif kind == QtCore.QEvent.MouseButtonDblClick:
                if self.mode != "Полигоны":
                    return False
                self.finish_polygon_press(cancel=True)
                self.last_polygon = self.polygon_chain = None
                self.edge = self.hover = None
                if len(self.corners) >= 3:
                    self.finish_polygon_chain = True
                    self.queue_edit(self.create_face)
                else:
                    self.corners.clear()
                    self.seeded = False
            elif kind == QtCore.QEvent.MouseButtonPress:
                if self.edit_pending:
                    return True
                if self.mode == "Выделить":
                    self.selection_start(self.cursor, event.modifiers())
                elif self.custom_points_active():
                    self.add_free_point(self.cursor)
                    self.update_points_preview(self.cursor)
                elif self.mode == "Полигоны":
                    boundary = self.boundary_at(self.cursor)
                    corner = self.placement_at(self.cursor, boundary)
                    if not self.corners:
                        self.update_polygon_chain(boundary)
                    drag_only = False
                    if corner is None or corner[1] is None:
                        pick = self.pick_edit_edge(self.cursor)
                        if pick:
                            endpoints = pick[2]
                            vertex = self.close_vertex(self.cursor, endpoints)
                            if vertex is not None:
                                corner = next(item for item in endpoints if item[1] == vertex)
                                drag_only = True
                    if corner and corner[1] is not None:
                        self.polygon_press = {"target": self.panel.session.target, "corner": corner,
                                              "cursor": QtCore.QPointF(self.cursor), "boundary": boundary,
                                              "drag_only": drag_only}
                    else:
                        self.add_polygon_corner(corner, boundary)
                elif self.mode == "Нож":
                    pick = self.pick_edit_edge(self.cursor)
                    if pick and not self.knife and event.modifiers() & QtCore.Qt.ControlModifier:
                        self.queue_edit(lambda: self.finish_knife(ring=pick))
                    else:
                        self.update_knife_hover(pick, bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                        if self.knife_hover:
                            if self.knife_bridge:
                                self.knife.append(self.knife_bridge)
                            self.knife_steps.append(2 if self.knife_bridge else 1)
                            self.knife.append(self.knife_hover)
                            self.knife_hover = self.knife_bridge = None
                            self.widget.setFocus(QtCore.Qt.MouseFocusReason)
                elif self.mode == "Удалить":
                    pick = self.pick_delete_component(
                        self.cursor, loop=bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                    if pick:
                        self.queue_edit(lambda: self.delete_component(pick))
                elif self.mode in EDGE_MODES:
                    pick = self.pick_edit_edge(self.cursor, boundary_only=self.mode == "Заполнить")
                    if pick:
                        target, mode = self.panel.session.target, self.mode
                        if mode == "Сдвинуть":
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
            elif self.mode == "Выделить":
                self.selection_move(self.cursor)
                self.selection_finish()
            elif self.polygon_press:
                self.move_polygon_press()
                self.queue_edit(self.finish_polygon_press)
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
            self.selection_finish()
            self.corners.clear()
            if self.brush:
                self.queue_edit(lambda: self.brush_finish(commit=False))
            self.seeded = False
            self.edge = None
            cmds.warning(str(error))
            return True


class MeshLabel(QtWidgets.QLabel):
    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setPen(self.palette().color(QtGui.QPalette.WindowText))
        rect = self.contentsRect()
        text = self.fontMetrics().elidedText(self.text(), QtCore.Qt.ElideMiddle, rect.width())
        painter.drawText(rect, QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, text)


class Panel(QtWidgets.QGroupBox):
    def __init__(self, toolbox):
        super().__init__("Retop", toolbox)
        self.toolbox = toolbox
        self.session = Session()
        self.selection_mask = {kind: set() for kind in ("vtx", "e", "f")}
        self._selection_syncing = False
        self.viewport = Viewport(self)
        self.radius = getattr(toolbox, "_retop_radius", 55)
        self.edge_radius = getattr(toolbox, "_retop_edge_radius", EDGE_CURSOR_RADIUS)
        mode = cmds.optionVar(q="ModelPack_RetopPolygonMode") if cmds.optionVar(exists="ModelPack_RetopPolygonMode") else ""
        self.polygon_mode = mode if mode in POLYGON_MODES else POLYGON_MODES[0]
        self.save_callbacks = []
        self.lp_identity = None
        self.lp_sync = QtCore.QTimer(self)
        self._collapse_history_sync = False
        self.lp_sync.setSingleShot(True)
        self.lp_sync.timeout.connect(lambda: self.run(self.sync_lp_target))
        self.save_refresh_generation = None
        self.save_refresh = QtCore.QTimer(self)
        self.save_refresh.setSingleShot(True)
        self.save_refresh.timeout.connect(self.restore_display_after_save)
        self.save_refresh_late = QtCore.QTimer(self)
        self.save_refresh_late.setSingleShot(True)
        self.save_refresh_late.timeout.connect(self.restore_display_after_save)
        self.depth_display = DepthDisplay(self)
        self.isolation = RetopIsolation(self)
        self.depth_ready = False
        self.pending_draft = None
        layout = QtWidgets.QGridLayout(self)
        layout.setContentsMargins(5, 10, 5, 8)
        layout.setAlignment(QtCore.Qt.AlignTop)
        settings = QtWidgets.QWidget(self)
        settings.setObjectName("retopSettings")
        settings.setStyleSheet("""
            QWidget#retopSettings QWidget { font-size: 12px; }
            QWidget#retopSettings QPushButton { min-height: 28px; padding: 0 5px; }
            QWidget#retopSettings QPushButton[meshAssigned="true"] { border: 1px solid #c6a066; }
            QWidget#retopSettings QSpinBox { min-height: 18px; padding: 0 3px; }
            QWidget#retopSettings QCheckBox { spacing: 5px; }
            QWidget#retopSettings QSlider::groove:horizontal { height:4px; background:#444e53; border-radius:2px; }
            QWidget#retopSettings QSlider::sub-page:horizontal { background:#779786; border-radius:2px; }
            QWidget#retopSettings QSlider::handle:horizontal { width:9px; margin:-4px 0; background:#d3e4dd; border-radius:3px; }
            QWidget#retopSettings QSlider::handle:horizontal:disabled { background:#626b72; }
        """)
        fields = QtWidgets.QGridLayout(settings)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setHorizontalSpacing(7)
        fields.setVerticalSpacing(9)
        fields.setColumnStretch(0, 1)
        fields.setColumnStretch(1, 1)
        layout.addWidget(settings, 0, 0, 1, 2)
        self.labels = {}
        self.bind_buttons = {}
        mesh_row = QtWidgets.QHBoxLayout()
        mesh_row.setSpacing(7)
        fields.addLayout(mesh_row, 0, 0, 1, 3)
        for role in ("HP", "LP"):
            button = QtWidgets.QPushButton(role, settings)
            button.setFixedWidth(32)
            button.setToolTip("Назначить выбранную опорную сетку" if role == "HP" else "Назначить выбранную LP-сетку")
            button.clicked.connect(lambda checked=False, role=role: self.run(self.bind, role))
            label = MeshLabel("—", settings)
            label.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
            row = QtWidgets.QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(4)
            row.addWidget(button)
            row.addWidget(label, 1)
            mesh_row.addLayout(row, 1)
            self.labels[role] = label
            self.bind_buttons[role] = button
        from model_pack_tool_icons import icon, style_palette_button
        self.palette = None
        self.show_holes = False
        segments = "ModelPack_RetopRingSegments"
        self.ring_segments = (max(3, min(64, cmds.optionVar(query=segments)))
                              if cmds.optionVar(exists=segments) else 12)
        self.tool_strip = QtWidgets.QWidget(self)
        strip = QtWidgets.QGridLayout(self.tool_strip)
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(5)
        self.tool_buttons = {}
        self.brush_mode = "Перо"
        self.selection_kind = "vtx"
        for index, label in enumerate(TOOLS):
            button = QtWidgets.QPushButton(self.tool_strip)
            button.setAccessibleName(TOOL_NAMES[label])
            button.setIcon(icon("Retop " + {"Перо": "Двигать пером", "Нож": "Разрезать"}.get(label, label)))
            style_palette_button(button)
            button.setCheckable(True)
            guide = GUIDES.get(label)
            button.setToolTip(f"{label}\n{guide}" if guide else f"{label} — в разработке")
            button.setEnabled(guide is not None)
            if label == "Полигоны":
                button.clicked.connect(lambda: self.run(self.activate, "Полигоны"))
                button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _: self.run(self.cycle_polygon_mode))
            elif label == "Перо":
                button.clicked.connect(lambda: self.run(self.activate, self.brush_mode))
                button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _: self.run(self.cycle_brush_mode))
            elif label == "Отверстия":
                button.clicked.connect(lambda: self.run(self.toggle_holes))
                button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda _: self.run(self.activate, "Отверстия"))
            elif guide:
                button.clicked.connect(lambda checked=False, label=label: self.run(self.activate, label))
            strip.addWidget(button, index // 2, index % 2)
            self.tool_buttons[label] = button
        layout.addWidget(self.tool_strip, 2, 0, 1, 2, QtCore.Qt.AlignLeft)
        self.new_mesh = QtWidgets.QPushButton(settings)
        self.new_mesh.setIcon(icon("Retop Clear Selection"))
        self.new_mesh.setIconSize(QtCore.QSize(26, 26))
        self.new_mesh.setFixedWidth(30)
        self.new_mesh.setStyleSheet("padding: 0;")
        self.new_mesh.setAccessibleName("Сбросить HP и LP")
        self.new_mesh.setToolTip("Сбросить назначения HP и LP")
        self.new_mesh.clicked.connect(lambda: self.run(self.clear_target))
        mesh_row.addWidget(self.new_mesh)
        self.pause = QtWidgets.QPushButton(self.tool_strip)
        style_palette_button(self.pause)
        self.pause.clicked.connect(lambda: self.run(self.toggle_pause))
        strip.addWidget(self.pause, len(TOOLS) // 2, len(TOOLS) % 2)
        self.opacity = QtWidgets.QSlider(QtCore.Qt.Horizontal, settings)
        self.opacity.setRange(0, 100)
        self.opacity.setAccessibleName("Opacity")
        self.opacity.setToolTip("Непрозрачность заливки LP. При 0% остаётся только контур.")
        alpha_option = "ModelPack_RetopTransparency"
        previous = cmds.optionVar(q=alpha_option) if cmds.optionVar(exists=alpha_option) else 0
        self.opacity.setValue(round(100 - previous))
        self.opacity.valueChanged.connect(
            lambda value: self.change_display(alpha_option, 100 - value))
        self.z_offset = QtWidgets.QCheckBox("Z-offset", settings)
        self.z_offset.setToolTip(
            "Небольшое смещение глубины отрисовки LP к камере. Вершины остаются на месте.")
        depth_option = "ModelPack_RetopDepthOffset"
        self.z_offset.setChecked(bool(cmds.optionVar(q=depth_option)) if cmds.optionVar(exists=depth_option) else False)
        self.z_offset.toggled.connect(lambda checked: self.run(self.change_depth_offset, checked))
        fields.addWidget(self.z_offset, 1, 1)
        depth_row = QtWidgets.QHBoxLayout()
        depth_row.setSpacing(4)
        self.depth_amount = QtWidgets.QSlider(QtCore.Qt.Horizontal, settings)
        self.depth_amount.setRange(0, 100)
        key = "ModelPack_RetopDepthAmount"
        self.depth_amount.setValue(cmds.optionVar(q=key) if cmds.optionVar(exists=key) else 0)
        self.depth_amount.setAccessibleName("Z-offset depth")
        self.depth_amount.setToolTip("Глубина отрисовки LP. 0 — исходное смещение, 100 — тройное.")
        self.depth_amount.setEnabled(self.z_offset.isChecked())
        self.depth_value = QtWidgets.QLabel(str(self.depth_amount.value()), settings)
        self.depth_value.setMinimumWidth(21)
        self.depth_value.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        self.depth_amount.valueChanged.connect(lambda value: self.run(self.change_depth_amount, value))
        depth_row.addWidget(self.depth_amount, 1)
        depth_row.addWidget(self.depth_value)
        fields.addLayout(depth_row, 1, 2)
        display = QtWidgets.QHBoxLayout()
        label = QtWidgets.QLabel("Opacity", settings)
        label.setBuddy(self.opacity)
        display.setContentsMargins(2, 0, 0, 0)
        display.setSpacing(4)
        opacity_value = QtWidgets.QLabel(f"{self.opacity.value()}%", settings)
        opacity_value.setMinimumWidth(opacity_value.fontMetrics().horizontalAdvance("100%"))
        opacity_value.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        self.opacity.valueChanged.connect(lambda value: opacity_value.setText(f"{value}%"))
        display.addWidget(label)
        display.addWidget(self.opacity, 1)
        display.addWidget(opacity_value)
        fields.addLayout(display, 2, 0, 1, 3)
        self.snap_enabled = QtWidgets.QCheckBox("Auto Snap", settings)
        self.snap_enabled.setToolTip("Автоматически притягивать новые и перемещаемые вершины к HP.")
        setting = "ModelPack_RetopSnapToHP"
        self.snap_enabled.setChecked(bool(cmds.optionVar(q=setting)) if cmds.optionVar(exists=setting) else True)
        self.snap_enabled.toggled.connect(lambda enabled: self.run(self.set_snap_enabled, enabled))
        snap_row = QtWidgets.QHBoxLayout()
        snap_row.setContentsMargins(2, 0, 0, 0)
        snap_row.addWidget(self.snap_enabled)
        fields.addLayout(snap_row, 1, 0)
        self.stroke_settings = QtWidgets.QWidget(settings)
        stroke_row = QtWidgets.QHBoxLayout(self.stroke_settings)
        stroke_row.setContentsMargins(2, 0, 0, 0)
        stroke_row.setSpacing(5)
        density_label = QtWidgets.QLabel("Density", self.stroke_settings)
        self.stroke_density = QtWidgets.QSlider(QtCore.Qt.Horizontal, self.stroke_settings)
        self.stroke_density.setRange(2, 64)
        self.stroke_density.setTracking(False)
        key = "ModelPack_RetopStrokeDensity"
        self.stroke_density.setValue(cmds.optionVar(q=key) if cmds.optionVar(exists=key) else 16)
        tip = "Плотность точек вдоль штрихов. У более длинного штриха будет больше точек."
        self.stroke_density.setToolTip(tip)
        self.stroke_density.setAccessibleName("Stroke vertex density")
        density_label.setToolTip(tip)
        density_label.setBuddy(self.stroke_density)
        self.density_value = QtWidgets.QLabel(str(self.stroke_density.value()), self.stroke_settings)
        self.density_value.setMinimumWidth(16)
        self.stroke_density.sliderMoved.connect(lambda value: self.density_value.setText(str(value)))
        self.stroke_density.valueChanged.connect(self.change_stroke_density)
        smooth = QtWidgets.QPushButton("Smooth", self.stroke_settings)
        smooth.setToolTip("Сгладить выбранный штрих. Если ничего не выбрано — сгладить все.")
        smooth.clicked.connect(self.smooth_strokes)
        stroke_row.addWidget(density_label)
        stroke_row.addWidget(self.stroke_density, 1)
        stroke_row.addWidget(self.density_value)
        stroke_row.addWidget(smooth)
        self.stroke_separator = settings_separator(settings)
        fields.addWidget(self.stroke_separator, 3, 0, 1, 3)
        fields.addWidget(self.stroke_settings, 4, 0, 1, 3)
        self.smart_settings = QtWidgets.QWidget(settings)
        smart_layout = QtWidgets.QGridLayout(self.smart_settings)
        smart_layout.setContentsMargins(2, 0, 0, 0)
        smart_layout.setSpacing(4)
        self.smart_mode = QtWidgets.QComboBox(self.smart_settings)
        self.smart_mode.setAccessibleName("Smart Retopo mode")
        self.smart_mode.addItems(SMART_MODES)
        key = "ModelPack_RetopSmartMode"
        saved = cmds.optionVar(q=key) if cmds.optionVar(exists=key) else "Loft"
        self.smart_mode.setCurrentText(saved if saved in SMART_MODES else "Loft")
        smart_layout.addWidget(self.smart_mode, 0, 0, 1, 3)
        self.smart_apply = QtWidgets.QPushButton("Apply", self.smart_settings)
        self.smart_apply.setToolTip("Enter в окне проекции выполняет то же действие.")
        self.smart_apply.clicked.connect(lambda: self.viewport.queue_edit(self.viewport.apply_strokes))
        smart_layout.addWidget(self.smart_apply, 0, 3, 1, 3)
        for column, (attr, title, maximum, default, tip) in enumerate((
            ("smart_u", "U", 64, 12, "Число квадов вдоль направляющих или первой пары сторон."),
            ("smart_v", "V", 64, 4, "Число квадов поперёк. В Loft ряды распределяются по всей длине."),
            ("smart_width", "Width", 100, 25, "Полная ширина полосы в процентах от длины штриха."),
        )):
            label = QtWidgets.QLabel(title, self.smart_settings)
            if attr == "smart_v":
                label.setContentsMargins(12, 0, 0, 0)
            field = QtWidgets.QSpinBox(self.smart_settings)
            field.setRange(1, maximum)
            field.setKeyboardTracking(False)
            field.setAccessibleName(f"Smart Retopo {title}")
            field.setToolTip(tip)
            key = "ModelPack_RetopSmart" + title
            field.setValue(cmds.optionVar(q=key) if cmds.optionVar(exists=key) else default)
            field.valueChanged.connect(lambda value, key=key: self.change_smart_value(key, value))
            label.setBuddy(field)
            smart_layout.addWidget(label, 1, 2*column)
            smart_layout.addWidget(field, 1, 2*column+1)
            setattr(self, attr, field)
            if attr == "smart_width":
                self.smart_width_label = label
                field.setSuffix("%")
        self._smart_u_before_seam = None
        self._smart_v_before_seam = None
        self._smart_u_maximum = self.smart_u.maximum()
        self._smart_u_tooltip = self.smart_u.toolTip()
        self._smart_v_maximum = self.smart_v.maximum()
        self._smart_v_tooltip = self.smart_v.toolTip()
        self.smart_hint = QtWidgets.QLabel(self.smart_settings)
        self.smart_hint.setWordWrap(True)
        smart_layout.addWidget(self.smart_hint, 2, 0, 1, 6)
        self.smart_mode.currentTextChanged.connect(lambda mode: self.run(self.change_smart_mode, mode))
        fields.addWidget(self.smart_settings, 5, 0, 1, 3)
        snap_button = QtWidgets.QPushButton(self.tool_strip)
        snap_button.setAccessibleName("Snap LP")
        snap_button.setIcon(icon("Retop Snap LP"))
        style_palette_button(snap_button)
        snap_button.setToolTip("Притянуть вершины LP к ближайшей HP с учётом соседних вершин.")
        snap_button.clicked.connect(lambda: self.run(self.snap_lp))
        index = len(TOOLS) + 1
        strip.addWidget(snap_button, index // 2, index % 2)
        selection_row = self.selection_row = QtWidgets.QWidget(settings)
        selection_group = QtWidgets.QVBoxLayout(selection_row)
        selection_group.setContentsMargins(0, 0, 0, 0)
        selection_group.setSpacing(6)
        selection_group.addWidget(settings_separator(selection_row))
        selection_layout = QtWidgets.QHBoxLayout()
        selection_group.addLayout(selection_layout)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        selection_layout.setSpacing(8)
        self.selection_buttons = {}
        for title, kind, glyph in (("Вертексы", "vtx", "Vertices"), ("Полигоны", "f", "Faces"),
                                   ("Рёбра", "e", "Edges")):
            button = QtWidgets.QPushButton(selection_row)
            button.setIcon(icon("Retop Select " + glyph))
            button.setIconSize(QtCore.QSize(32, 32))
            button.setAccessibleName(title)
            button.setToolTip(title)
            button.setCheckable(True)
            button.setChecked(kind == self.selection_kind)
            button.setMinimumWidth(32)
            button.setStyleSheet("min-height: 40px; max-height: 40px; padding: 0;")
            button.clicked.connect(lambda checked=False, kind=kind: self.run(self.set_selection_kind, kind))
            selection_layout.addWidget(button, 1)
            self.selection_buttons[kind] = button
        clear = QtWidgets.QPushButton(selection_row)
        clear.setIcon(icon("Retop Reset"))
        clear.setIconSize(QtCore.QSize(32, 32))
        clear.setMinimumWidth(32)
        clear.setStyleSheet("min-height: 40px; max-height: 40px; padding: 0;")
        clear.setAccessibleName("Снять выделение LP")
        clear.setToolTip("Снять выделение LP")
        clear.clicked.connect(lambda: self.run(self.clear_lp_selection))
        selection_layout.addWidget(clear, 1)
        fields.addWidget(selection_row, 6, 0, 1, 3)
        if TRIPO_RETOPO_VISIBLE:
            from model_pack_retop_tripo import TripoPanel

            fields.addWidget(TripoPanel(self, settings), 7, 0, 1, 3)
        if not cmds.about(batch=True):
            selection_callback = om.MEventMessage.addEventCallback("SelectionChanged", self.sync_selection_mask)
            self.destroyed.connect(lambda: om.MMessage.removeCallback(selection_callback))
        self.sync_buttons()

    def set_snap_enabled(self, enabled):
        cmds.optionVar(intValue=("ModelPack_RetopSnapToHP", int(enabled)))
        if self.viewport.mode == "Заполнить":
            self.viewport.update_fill_preview(self.viewport.edge_pick)
            self.viewport.refresh()
        if self.session.context is not None:
            self.viewport.brush_finish()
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

    def before_scene_save(self, *_):
        self.scene_saving = True
        self.isolation.stop()
        self.save_refresh.stop()
        self.save_refresh_late.stop()
        self.resolve_lp_target()
        # Keep the VP2 draw node alive across serialization. Both preview
        # nodes have doNotWrite set, and the real LP must be visible in the file.
        if self.z_offset.isChecked():
            self.depth_display.suspend_for_save()
        if self.depth_ready:
            self.depth_ready = False
            plug = "hardwareRenderingGlobals.quadDrawOverrideTransparency"
            if plug in self.session.native_display:
                with without_undo():
                    cmds.setAttr(plug, self.session.native_display[plug])

    def after_scene_save(self, *_):
        self.save_refresh_generation = self.viewport.generation
        self.save_refresh.start(0)
        # Maya can rebuild the model panel once more after the save callback.
        self.save_refresh_late.start(120)

    def restore_display_after_save(self):
        self.scene_saving = False
        if self.viewport.mode is not None and self.viewport.generation == self.save_refresh_generation:
            self.run(self.refresh_native_display, True)
            self.isolation.start()

    def snap_lp(self):
        self.resolve_lp_target()
        self.session.validate()
        target = self.session.target
        if target is None:
            raise ValueError("Назначьте LP перед прилипанием.")
        self.viewport.brush_finish()
        positions = snap_positions(target, self.session.references)
        selected = self.selected_vertices()
        if selected is not None:
            positions = {index: point for index, point in positions.items() if index in selected}
        move_vertices(target, positions, "Retop Snap LP")
        self.viewport.refresh()

    def change_display(self, key, value):
        cmds.optionVar(intValue=(key, value))
        self.sync_native_display()
        self.viewport.refresh()

    def change_depth_offset(self, checked):
        try:
            self.switch_depth_context(checked)
            self.refresh_native_display()
        except RuntimeError:
            with QtCore.QSignalBlocker(self.z_offset):
                self.z_offset.setChecked(False)
            self.depth_amount.setEnabled(False)
            self.switch_depth_context(False)
            self.refresh_native_display()
            raise
        cmds.optionVar(intValue=("ModelPack_RetopDepthOffset", int(checked)))
        self.depth_amount.setEnabled(checked)

    def change_depth_amount(self, amount):
        self.depth_value.setText(str(amount))
        cmds.optionVar(intValue=("ModelPack_RetopDepthAmount", amount))
        if self.viewport.mode is not None and self.z_offset.isChecked():
            self.sync_depth_display()

    def change_stroke_density(self, density):
        self.density_value.setText(str(density))
        cmds.optionVar(intValue=("ModelPack_RetopStrokeDensity", density))
        if self.viewport.strokes is not None:
            self.viewport.strokes.update_density(self.stroke_spacing())
            self.viewport.refresh()

    def stroke_draft(self, smart_mode=None):
        drafts = getattr(self.toolbox, "_retop_stroke_drafts", None)
        if drafts is None:
            drafts = self.toolbox._retop_stroke_drafts = {}
        key = surface_key(self.session.references)
        if smart_mode is not None:
            key = (key, smart_mode)
        if key not in drafts:
            drafts[key] = StrokeDraft(join_guides=smart_mode in (None, "Quadrangulation"),
                                      snap_guides=smart_mode in (None, "Loft", "Quadrangulation"))
        return drafts[key]

    def change_smart_mode(self, mode):
        self.set_smart_seam(None)
        self.sync_smart_density()
        cmds.optionVar(stringValue=("ModelPack_RetopSmartMode", mode))
        self.smart_width.setVisible(mode == "Strip")
        self.smart_width_label.setVisible(mode == "Strip")
        if self.viewport.mode == SMART_RETOPO:
            self.activate(SMART_RETOPO)

    def manual_smart_u(self):
        if self._smart_u_before_seam is not None:
            return self._smart_u_before_seam
        return self.smart_u.value()

    def sync_smart_density(self):
        quad = self.smart_mode.currentText() == "Quadrangulation"
        minimum = 2 if quad else 1
        with QtCore.QSignalBlocker(self.smart_u), QtCore.QSignalBlocker(self.smart_v):
            if self._smart_u_before_seam is None:
                self.smart_u.setMinimum(minimum)
            if self.smart_v.isEnabled():
                self.smart_v.setMinimum(minimum)
        self.smart_apply.setHidden(quad)

    def set_smart_seam(self, spans=None, cross_spans=None):
        field = self.smart_u
        across = self.smart_v
        minimum = 2 if self.smart_mode.currentText() == "Quadrangulation" else 1
        was_cross_locked = not across.isEnabled()
        if spans is None and self._smart_u_before_seam is None:
            return
        with QtCore.QSignalBlocker(field), QtCore.QSignalBlocker(self.smart_v):
            if spans is None:
                field.setMinimum(minimum)
                field.setMaximum(self._smart_u_maximum)
                field.setValue(self._smart_u_before_seam)
                field.setToolTip(self._smart_u_tooltip)
                field.setEnabled(True)
                across.setMinimum(minimum)
                across.setMaximum(self._smart_v_maximum)
                across.setValue(self._smart_v_before_seam)
                self._smart_u_before_seam = None
                self._smart_v_before_seam = None
            else:
                if self._smart_u_before_seam is None:
                    self._smart_u_before_seam = field.value()
                    self._smart_v_before_seam = self.smart_v.value()
                    across.setValue(minimum)
                field.setEnabled(False)
                field.setMinimum(min(minimum, spans))
                field.setMaximum(max(self._smart_u_maximum, spans))
                field.setValue(spans)
                field.setToolTip("Число рёбер вдоль шва задано краем LP.")
            if cross_spans is not None:
                across.setMinimum(min(minimum, cross_spans))
                across.setMaximum(max(self._smart_v_maximum, cross_spans))
                across.setValue(cross_spans)
                across.setToolTip("Число рёбер вдоль второго шва задано краем LP.")
                across.setEnabled(False)
            elif was_cross_locked:
                across.setMinimum(minimum)
                across.setMaximum(self._smart_v_maximum)
                if spans is not None:
                    across.setValue(minimum)
                across.setToolTip(self._smart_v_tooltip)
                across.setEnabled(True)

    def change_smart_value(self, key, value):
        if key != "ModelPack_RetopSmartV" or self._smart_u_before_seam is None:
            cmds.optionVar(intValue=(key, value))
        self.viewport.refresh()

    def stroke_spacing(self):
        lengths = []
        for path in self.session.references:
            if path.isValid():
                box = om.MFnDagNode(path).boundingBox
                box.transformUsing(path.inclusiveMatrix())
                lengths.append((box.max-box.min).length())
        extent = max(lengths, default=1.)
        return max(extent, 1e-8) / (4 * self.stroke_density.value())

    def smooth_strokes(self):
        draft = self.viewport.strokes
        if draft is not None and draft.drag is None:
            self.viewport.queue_edit(lambda: draft.smooth(self.session.references))

    def native_context_enabled(self, depth=None):
        if depth is None:
            depth = self.z_offset.isChecked()
        return self.viewport.mode != "Выделить" and not depth

    def switch_depth_context(self, enabled):
        if self.viewport.mode is None:
            return
        self.viewport.selection_finish()
        self.viewport.brush_finish()
        if not enabled:
            self.depth_display.stop()
            self.depth_ready = False
        self.start_session(native=self.native_context_enabled(enabled))
        self.sync_snap_context()
        self.viewport.sync_canvas()

    def sync_depth_display(self):
        if getattr(self, "scene_saving", False):
            return
        if self.refresh_depth_snapshot():
            self.apply_native_display()

    def refresh_depth_snapshot(self):
        ready = self.depth_display.update(self.z_offset.isChecked(), self.session.target,
                                          self.opacity.value() / 100., self.depth_amount.value())
        self.isolation.sync()
        changed = self.depth_ready != ready
        self.depth_ready = ready
        return changed

    def sync_native_display(self, invalidate_opacity=False):
        if self.viewport.mode is None or getattr(self, "scene_saving", False):
            return
        self.refresh_depth_snapshot()
        self.apply_native_display(invalidate_opacity)

    def apply_native_display(self, invalidate_opacity=False):
        values = (
            ("quadDrawOverrideTransparency", 0. if self.depth_ready else self.opacity.value() / 100.),
            ("quadDrawAlwaysOnTop", False),
        )
        with without_undo():
            for attr, value in values:
                plug = "hardwareRenderingGlobals." + attr
                if cmds.objExists(plug):
                    if plug not in self.session.native_display:
                        self.session.native_display[plug] = cmds.getAttr(plug)
                    if invalidate_opacity and attr == "quadDrawOverrideTransparency":
                        cmds.setAttr(plug, 1. if value < .5 else 0.)
                    cmds.setAttr(plug, value)

    def toggle_pause(self):
        if self.viewport.mode:
            self.stop()
        elif self.pending_draft:
            self.activate(self.pending_draft[0])

    def save_draft(self):
        self.resolve_lp_target()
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
        target = linked_target(key)
        self.pending_draft = saved[2] if saved else None
        if saved and target is None and lp_in_scene(saved[1]):
            target = saved[1]
        self.assign_lp_target(target, link=False)
        if self.pending_draft:
            self.polygon_mode = self.pending_draft[1]
            self.sync_buttons()
        names = [path.partialPathName() for path in references]
        self.labels["HP"].setText((names[0] if len(names) == 1 else f"Мешей: {len(names)}") if names else "—")
        self.labels["HP"].setToolTip("\n".join(names))
        self.update_mesh_button("HP", bool(names))

    def assign_lp_target(self, target, link=True):
        if ((target is None) != (self.session.target is None)
                or target is not None and target != self.session.target):
            self.selection_mask = {kind: set() for kind in ("vtx", "e", "f")}
        self.session.target = target
        self.isolation.sync()
        self.lp_identity = om.MObjectHandle(target.node()) if target is not None else None
        self.viewport.invalidate_border_geometry()
        self.update_lp_label()
        if link:
            remember_target(target, surface_key(self.session.references))

    def resolve_lp_target(self):
        target = self.session.target
        if lp_in_scene(target):
            return target
        if self.lp_identity is not None and self.lp_identity.isValid():
            restored = om.MDagPath.getAPathTo(self.lp_identity.object())
            if lp_in_scene(restored):
                plug = f"{restored.fullPathName()}.{HP_LINK}"
                with without_undo():
                    self.assign_lp_target(restored, link=not cmds.objExists(plug))
                return restored
        if target is not None:
            self.session.target = None
            self.viewport.invalidate_border_geometry()
            self.update_lp_label()
        return None

    def schedule_lp_sync(self, *_, redo=False):
        name = cmds.undoInfo(query=True, **{"undoName" if redo else "redoName": True})
        self._collapse_history_sync |= name == "Retop Collapse"
        reset = getattr(self.toolbox, "_scene_reset_timer", None)
        if reset is not None and isValid(reset):
            reset.stop()
        self.lp_sync.start(0)

    def sync_lp_target(self):
        previous = self.session.target
        collapse, self._collapse_history_sync = self._collapse_history_sync, False
        if collapse:
            with without_undo():
                self.clear_lp_selection()
            self.viewport.edge_pick = self.viewport.edge = None
            self.viewport.edge_ring_hover = []
            self.viewport.invalidate_border_geometry()
            self.viewport.refresh()
        else:
            self.sync_selection_mask(force=self.viewport.mode == "Выделить")
        target = self.resolve_lp_target()
        self.viewport.update_polygon_chain(None)
        if self.viewport.mode == SMART_RETOPO:
            self.viewport.smart_inputs = None
            self.viewport.refresh()
        elif self.viewport.mode == "Заполнить":
            self.viewport.invalidate_border_geometry()
        if (self.viewport.mode is not None and self.session.context and cmds.currentCtx() != self.session.context
                and not getattr(self.toolbox, "retop_selection_owns_input", lambda: False)()):
            self.start_session(native=self.native_context_enabled())
        if target != previous and self.viewport.mode is not None:
            self.sync_native_display()

    def update_mesh_button(self, role, assigned):
        button = self.bind_buttons[role]
        if button.property("meshAssigned") != assigned:
            button.setProperty("meshAssigned", assigned)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def update_lp_label(self):
        target = self.session.target
        self.update_mesh_button("LP", lp_in_scene(target))
        label = self.labels["LP"]
        if not any(path.isValid() for path in self.session.references):
            label.setText("—")
            label.setToolTip("")
        elif not lp_in_scene(target):
            label.setText("LP_new")
            label.setToolTip("")
        else:
            label.setText(target.partialPathName())
            label.setToolTip(target.fullPathName())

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
        self.sync_selection_row()
        self.stroke_separator.setVisible(self.viewport.mode in STROKE_MODES)
        self.stroke_settings.setVisible(self.viewport.mode in STROKE_MODES)
        self.smart_settings.setVisible(self.viewport.mode == SMART_RETOPO)
        if self.viewport.mode != SMART_RETOPO:
            self.set_smart_seam(None)
        self.sync_smart_density()
        self.smart_width.setVisible(self.smart_mode.currentText() == "Strip")
        self.smart_width_label.setVisible(self.smart_mode.currentText() == "Strip")
        for label, button in self.tool_buttons.items():
            button.setChecked(self.viewport.holes_visible() if label == "Отверстия" else label == self.viewport.mode)
        brush = self.tool_buttons["Перо"]
        brush.setChecked(self.viewport.mode == self.brush_mode)
        brush.setIcon(icon("Select" if self.brush_mode == "Выделить" else "Retop Двигать пером"))
        brush.setAccessibleName("Select" if self.brush_mode == "Выделить" else "Move Brush")
        guide = "ЛКМ рисует выделение LP внутри круга. Shift добавляет, Ctrl убирает. Колесо меняет радиус." if self.brush_mode == "Выделить" else GUIDES[self.brush_mode]
        brush.setToolTip(f"{self.brush_mode}\n{guide}\nПКМ — сменить инструмент.")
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
        self.pending_draft = None
        self.assign_lp_target(target)

    def clear_target(self):
        self.stop()
        target = self.session.target
        if lp_in_scene(target):
            plug = f"{target.fullPathName()}.{HP_LINK}"
            if cmds.objExists(plug) and cmds.getAttr(plug) == surface_key(self.session.references):
                with without_undo():
                    cmds.setAttr(plug, "", type="string")
        key = surface_key(self.session.references)
        getattr(self.toolbox, "_retop_drafts", {}).pop(key, None)
        strokes = getattr(self.toolbox, "_retop_stroke_drafts", {})
        for draft_key in list(strokes):
            if draft_key == key or isinstance(draft_key, tuple) and draft_key[0] == key:
                strokes.pop(draft_key)
        self.toolbox._retop_last_hp = None
        self.pending_draft = None
        self.selection_mask = {kind: set() for kind in ("vtx", "e", "f")}
        self.session.references = []
        self.assign_lp_target(None, link=False)
        self.labels["HP"].setText("—")
        self.labels["HP"].setToolTip("")
        self.update_mesh_button("HP", False)
        self.sync_buttons()

    def stop(self):
        self.resolve_lp_target()
        self.lp_sync.stop()
        self.save_refresh.stop()
        self.save_refresh_late.stop()
        for callback in self.save_callbacks:
            om.MMessage.removeCallback(callback)
        self.save_callbacks.clear()
        self.depth_display.stop()
        self.isolation.stop()
        self.depth_ready = False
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
        if getattr(self.toolbox, "retop_selection_owns_input", lambda: False)():
            self.toolbox._finish_retop_select(resume=False)
        self.resolve_lp_target()
        self.sync_selection_mask()
        self.viewport.enable(mode)
        try:
            self.start_session(native=self.native_context_enabled())
            self.isolation.start()
            if mode in STROKE_MODES:
                smart_mode = self.smart_mode.currentText() if mode == SMART_RETOPO else None
                self.viewport.strokes = self.stroke_draft(smart_mode)
            if self.session.context is not None:
                self.sync_snap_context()
            if self.z_offset.isChecked():
                self.depth_display.invalidate()
            self.sync_native_display()
            if self.depth_ready:
                omui.M3dView.scheduleRefreshAllViews()
            if mode == "Отверстия":
                self.show_holes = True
            if (self.show_holes or any(self.selection_mask.values())
                    or mode in (*STROKE_MODES, "Узлы", "Заполнить", "Выделить")):
                self.viewport.bind_active_view()
            if not self.save_callbacks and not cmds.about(batch=True):
                self.save_callbacks = [
                    om.MSceneMessage.addCallback(om.MSceneMessage.kBeforeSave, self.before_scene_save),
                    om.MSceneMessage.addCallback(om.MSceneMessage.kAfterSave, self.after_scene_save),
                    om.MEventMessage.addEventCallback("Undo", self.schedule_lp_sync),
                    om.MEventMessage.addEventCallback("Redo", lambda *_: self.schedule_lp_sync(redo=True)),
                ]
        except Exception:
            self.depth_display.stop()
            self.isolation.stop()
            self.depth_ready = False
            self.viewport.close()
            self.session.stop()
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

    def start_session(self, native):
        self._selection_syncing = True
        try:
            self.session.start(native=native)
        finally:
            self._selection_syncing = False

    def selection_components(self):
        target = self.session.target
        if target is None or not target.isValid():
            return []
        return [f"{target.fullPathName()}.{kind}[{i}]"
                for kind, indices in self.selection_mask.items() for i in sorted(indices)]

    def selected_vertices(self):
        mask = self.selection_mask
        if not any(mask.values()):
            return None
        target = self.session.target
        if target is None or not target.isValid():
            return set()
        mesh = om.MFnMesh(target)
        vertices = {i for i in mask["vtx"] if i < mesh.numVertices}
        edge = om.MItMeshEdge(target)
        for i in mask["e"]:
            if i < mesh.numEdges:
                edge.setIndex(i)
                vertices.update((edge.vertexId(0), edge.vertexId(1)))
        for i in mask["f"]:
            if i < mesh.numPolygons:
                vertices.update(mesh.getPolygonVertices(i))
        return vertices

    def selection_allows(self, kind, indices):
        mask = self.selection_mask
        if kind == "e" and mask["e"] and not (mask["vtx"] or mask["f"]):
            return set(indices) <= mask["e"]
        selected = self.selected_vertices()
        if selected is None:
            return True
        mesh = om.MFnMesh(self.session.target)
        required = set()
        for i in indices:
            if kind == "vtx":
                required.add(i)
            elif kind == "e":
                required.update(mesh.getEdgeVertices(i))
            else:
                required.update(mesh.getPolygonVertices(i))
        return required <= selected

    def sync_selection_row(self):
        self.selection_row.setVisible(self.viewport.mode == "Выделить" or any(self.selection_mask.values()))

    def selection_changed(self):
        self.sync_selection_row()
        if self.viewport.mode is not None and any(self.selection_mask.values()):
            self.viewport.bind_active_view()
        self.viewport.refresh()

    def sync_selection_mask(self, *_, force=False):
        if (self._selection_syncing or self._collapse_history_sync
                or om.MGlobal.isUndoing() or om.MGlobal.isRedoing()):
            return
        target = self.session.target
        if target is None or not target.isValid():
            return
        names = {target.fullPathName(), om.MFnDagNode(target.transform()).fullPathName()}
        mask = {kind: set() for kind in ("vtx", "e", "f")}
        for item in cmds.ls(selection=True, long=True, flatten=True) or []:
            name, dot, component = item.partition(".")
            if dot and name in names:
                kind, bracket, index = component.partition("[")
                if kind in mask and bracket:
                    try:
                        mask[kind].add(int(index.rstrip("]")))
                    except ValueError:
                        pass
        if (force or any(mask.values()) or self.viewport.mode == "Выделить"
                or getattr(self.toolbox, "retop_selection_owns_input", lambda: False)()):
            self.selection_mask = mask
            self.selection_changed()

    def clear_lp_selection(self):
        self.selection_mask = {kind: set() for kind in ("vtx", "e", "f")}
        if hasattr(self, "selection_changed"):
            self.selection_changed()
        target = self.session.target
        if target is None or not target.isValid():
            return
        names = {target.fullPathName(), om.MFnDagNode(target.transform()).fullPathName()}
        selected = cmds.ls(selection=True, long=True) or []
        components = [item for item in selected if item.split(".", 1)[0] in names]
        if components:
            cmds.select(components, deselect=True)

    def set_selection_kind(self, kind):
        self.selection_kind = kind
        for key, button in self.selection_buttons.items():
            button.setChecked(key == kind)
        self.brush_mode = "Выделить"
        self.activate("Выделить")

    def cycle_brush_mode(self):
        self.brush_mode = "Выделить" if self.brush_mode == "Перо" else "Перо"
        self.sync_buttons()
        if self.viewport.mode in ("Перо", "Выделить"):
            self.activate(self.brush_mode)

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
        for name in ("_recurve_panel", "_edit_panel"):
            companion = getattr(toolbox, name, None)
            if companion is not None and isValid(companion) and not companion.isHidden():
                toolbox.layout().addWidget(companion, toolbox._panel_row, 0, 1, 2)
        toolbox.retop_button.setChecked(False)
        if toolbox._active_tool == KIND:
            toolbox._active_tool = None
        toolbox._sync_panel_separator()
