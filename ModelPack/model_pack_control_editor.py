"""Mesh-centric editor for persistent Control Curve bindings."""
import heapq
import json
import math

from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtCore, QtWidgets

from model_pack_surface_fit_ui import Ramp
from recurve_controls import ControlCurves, DEFAULT_FALLOFF, curve_data, falloff_weight, fit_curve, lateral_binding, parameters, relative_matrix
from recurve_saved_curves import NODE_TYPE, ensure_plugin, topology


CURVE_TYPE_OPTION = 'ModelPack_ControlCurveLinear'


def selected_mesh():
    selection = om.MGlobal.getActiveSelectionList()
    if selection.length() != 1:
        raise ValueError('Select one mesh or an edge selection on one mesh.')
    path, component = selection.getComponent(0)
    if path.node().hasFn(om.MFn.kTransform):
        shapes = cmds.listRelatives(path.fullPathName(), shapes=True, noIntermediate=True,
                                   type='mesh', fullPath=True) or []
        if len(shapes) != 1:
            raise ValueError('Select an object with one visible mesh shape.')
        path = om.MSelectionList().add(shapes[0]).getDagPath(0)
    if not path.node().hasFn(om.MFn.kMesh):
        raise ValueError('Select one polygon mesh.')
    return path, component


def percent_binding(data, row, other_rows, percent, matrix, bridge=None):
    """Normalize each vertex against the next guide or open boundary."""
    if percent <= 0:
        return []
    fn = om.MFnMesh(data)
    points = [point * matrix for point in fn.getPoints()]
    seeds = set(row)
    barriers = {vertex for other in other_rows for vertex in other} - seeds
    iterator = om.MItMeshVertex(data)
    graph = {}
    boundary = set()
    while not iterator.isDone():
        vertex = iterator.index()
        graph[vertex] = [(other, (points[other] - points[vertex]).length())
                         for other in iterator.getConnectedVertices()]
        if vertex not in seeds and iterator.onBoundary():
            boundary.add(vertex)
        iterator.next()

    def distances(starts, stops):
        best = {vertex: (0., vertex) for vertex in starts}
        queue = [(0., vertex, vertex) for vertex in starts]
        heapq.heapify(queue)
        while queue:
            distance, origin, vertex = heapq.heappop(queue)
            if best[vertex] != (distance, origin) or vertex in stops:
                continue
            for neighbor, length in graph[vertex]:
                candidate = distance + length, origin
                if neighbor not in starts and candidate < best.get(neighbor, (math.inf, origin)):
                    best[neighbor] = candidate
                    heapq.heappush(queue, (*candidate, neighbor))
        return best

    outward = distances(seeds, barriers)
    # Open end edges can be closer than the opposing guide even inside a
    # strip. Prefer the opposing guide in regions separated by the guides.
    guide_distance = distances(barriers, seeds)
    edge_distance = distances(boundary, seeds | barriers)
    corridor = set()
    remaining = set(outward) - seeds - barriers
    while remaining:
        start = remaining.pop()
        region = {start}
        todo = [start]
        touches_guide = False
        while todo:
            vertex = todo.pop()
            for neighbor, _ in graph[vertex]:
                if neighbor in barriers:
                    touches_guide = True
                elif neighbor in remaining:
                    remaining.remove(neighbor)
                    region.add(neighbor)
                    todo.append(neighbor)
        if touches_guide:
            corridor.update(region)
    fallback = max((distance for distance, _ in outward.values()), default=0.)
    result = []
    for vertex, (distance, seed) in outward.items():
        if vertex in seeds or vertex in barriers:
            continue
        inward = guide_distance if vertex in corridor else edge_distance
        span = distance + inward[vertex][0] if vertex in inward else fallback
        limit = span * percent / 100.
        if distance < limit:
            result.append((vertex, seed, distance / limit))
            if bridge is not None and percent == 100 and vertex in corridor and vertex in guide_distance:
                bridge.append((vertex, guide_distance[vertex][1]))
    return result


class Editor(QtWidgets.QWidget):
    def __init__(self, window, engine, view):
        super().__init__(window)
        path, _ = selected_mesh()
        self.mesh = om.MObjectHandle(path.node())
        self.window = window
        self.engine = engine
        self.view = view
        self.active = None
        self.editable_guides = []
        self.typed_influence = set()
        self.closed = False
        self.updating = False
        self.graph_chunk = False
        self.created_bindings = {}
        self.created_groups = set()
        self.before_points = None
        self.previous_soft_selection = None
        self.original_selection = om.MGlobal.getActiveSelectionList().getSelectionStrings()
        self.original_mode = om.MGlobal.selectionMode()
        self.original_mask = om.MGlobal.componentSelectionMask()
        self.original_hilite = om.MGlobal.getHiliteList().getSelectionStrings()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 0)
        self.curves = QtWidgets.QListWidget()
        self.curves.setMaximumHeight(110)
        self.curves.setViewMode(QtWidgets.QListView.IconMode)
        self.curves.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOn)
        self.curves.setSpacing(0)
        self.curves.setUniformItemSizes(True)
        self.curves.setTextElideMode(QtCore.Qt.ElideRight)
        self.curves.setFlow(QtWidgets.QListView.LeftToRight)
        self.curves.setWrapping(True)
        self.curves.setSpacing(0)
        self.curves.setResizeMode(QtWidgets.QListView.Adjust)
        self.curves.setMovement(QtWidgets.QListView.Static)
        self.curves.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.curves.itemSelectionChanged.connect(self.choose)
        self.curves.itemClicked.connect(self.choose)
        self.curves.itemDoubleClicked.connect(self.rename_curve)
        self.drag_x = None
        QtWidgets.QApplication.instance().installEventFilter(self)
        layout.addWidget(self.curves)
        curve_type_row = QtWidgets.QHBoxLayout()
        curve_type_label = QtWidgets.QLabel('Curve Type')
        self.curve_type = QtWidgets.QComboBox()
        self.curve_type.addItems(['Smooth (3+ CVs)', 'Linear (2+ CVs)'])
        if cmds.optionVar(exists=CURVE_TYPE_OPTION):
            self.curve_type.setCurrentIndex(int(bool(cmds.optionVar(query=CURVE_TYPE_OPTION))))
        self.curve_type.currentIndexChanged.connect(self.save_curve_type)
        curve_type_label.setBuddy(self.curve_type)
        curve_type_row.addWidget(curve_type_label)
        curve_type_row.addWidget(self.curve_type, 1)
        layout.addLayout(curve_type_row)
        add = QtWidgets.QPushButton('Add Curve from Edges')
        add.clicked.connect(self.add_curves)
        layout.addWidget(add)
        self.rebind = QtWidgets.QPushButton('Rebind to Selected Edges')
        self.rebind.clicked.connect(self.rebind_curve)
        self.rebind.hide()
        layout.addWidget(self.rebind)
        settings_grid = QtWidgets.QGridLayout()
        settings_grid.setContentsMargins(0, 0, 0, 0)
        settings_grid.setHorizontalSpacing(6)
        settings_grid.setColumnStretch(2, 1)
        self.soft_label = QtWidgets.QLabel('CV Soft Select')
        self.soft_label.setFixedWidth(96)

        self.soft_mode = QtWidgets.QComboBox()
        self.soft_mode.addItems(['Use Maya', 'Volume', 'Surface'])

        self.soft_radius = QtWidgets.QDoubleSpinBox()
        self.soft_radius.setRange(.001, 1e6)
        self.soft_radius.setValue(cmds.softSelect(query=True, softSelectDistance=True))
        self.soft_radius.setEnabled(False)

        self.soft_label.setBuddy(self.soft_radius)
        self.soft_radius.setKeyboardTracking(False)
        self.soft_radius.setSingleStep(.1)
        self.soft_mode.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.soft_mode.setMinimumContentsLength(7)
        self.soft_mode.setMinimumWidth(76)
        self.soft_mode.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
        self.soft_radius.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)

        self.soft_mode.currentIndexChanged.connect(self.change_soft_selection)
        self.soft_radius.valueChanged.connect(self.change_soft_selection)
        self.form = QtWidgets.QWidget()
        form = QtWidgets.QVBoxLayout(self.form)
        form.setContentsMargins(0, 0, 0, 0)
        self.mode = QtWidgets.QComboBox()
        self.mode.addItems(['Distance', 'Edge Count', 'Percent'])
        self.distance = QtWidgets.QDoubleSpinBox()
        self.distance.setRange(0, 1e6)
        self.distance.setDecimals(4)
        self.distance.setKeyboardTracking(False)
        self.edges = QtWidgets.QSpinBox()
        self.edges.setRange(0, 100000)
        self.edges.setKeyboardTracking(False)

        self.mode.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.mode.setMinimumContentsLength(8)
        self.mode.setFixedWidth(96)
        self.soft_mode.setFixedWidth(96)
        self.percent = QtWidgets.QSpinBox()
        self.percent.setRange(0, 100)
        self.percent.setSuffix(' %')
        self.percent.setKeyboardTracking(False)
        for field in (self.distance, self.edges, self.percent):
            field.setMinimumWidth(68)
            field.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

        self.influence_label = QtWidgets.QLabel('Influence')

        self.align = QtWidgets.QCheckBox('Align to Curve')
        self.profile = QtWidgets.QComboBox()
        self.profile.addItems(['Linear', 'Smooth', 'Slow Start', 'Fast Start'])

        self.profile.setFixedWidth(96)
        self.profile.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)

        self.ramp = Ramp(self)
        form.addWidget(self.ramp)
        self.cv_count = QtWidgets.QSpinBox(self)
        self.cv_count.setRange(3, 32)
        self.cv_count.setKeyboardTracking(False)
        self.cv_count.hide()
        self.cv_count.valueChanged.connect(self.change_count)
        for field in (self.distance, self.edges, self.percent):
            field.valueChanged.connect(lambda _, field=field: self.change_influence_value(field))
            field.lineEdit().textEdited.connect(lambda _, field=field: self.typed_influence.add(field))
            field.editingFinished.connect(lambda field=field: self.finish_influence_edit(field))
        self.mode.currentIndexChanged.connect(self.change_influence_mode)
        self.mode.activated.connect(self.change_influence_mode)
        self.align.toggled.connect(lambda value: self.write_settings(align=value))
        self.profile.currentIndexChanged.connect(self.change_profile)
        self.profile.activated.connect(self.change_profile)
        self.ramp.started.connect(self.start_graph)
        self.ramp.changed.connect(lambda: self.write_settings(falloff=self.ramp.knots))
        self.ramp.finished.connect(self.end_graph)
        layout.addWidget(self.form)
        self.blend = QtWidgets.QCheckBox('Blend Overlap')
        self.blend.setToolTip('Компенсировать перекрывающиеся веса Control Curve вместо сложения смещений.')
        self.blend.toggled.connect(self.change_blend)

        self.blend.setText('Blend')
        self.align.setFixedWidth(96)
        self.influence_label.setFixedWidth(96)
        self.soft_radius.setMinimumWidth(68)
        self.soft_radius.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        for widget, row, column in (
                (self.soft_label, 0, 0), (self.soft_mode, 0, 1), (self.soft_radius, 0, 2),
                (self.influence_label, 1, 0), (self.mode, 1, 1),
                (self.align, 2, 0), (self.profile, 2, 1), (self.blend, 2, 2)):
            settings_grid.addWidget(widget, row, column)
        self.influence_fields = QtWidgets.QStackedWidget()
        self.influence_fields.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        for field in (self.distance, self.edges, self.percent):
            self.influence_fields.addWidget(field)
        settings_grid.addWidget(self.influence_fields, 1, 2)
        layout.insertLayout(layout.indexOf(self.form), settings_grid)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        save = QtWidgets.QPushButton('Apply and Save Curves')
        save.setToolTip('Применить изменения и сохранить редактируемые кривые в сцене.')
        save.clicked.connect(lambda: self.finish(True))
        layout.addWidget(save)
        row = QtWidgets.QHBoxLayout()
        for name, action in (('Apply', self.apply_without_new_curves),
                             ('Cancel', lambda: self.finish(False))):
            button = QtWidgets.QPushButton(name)
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        tips = {
            self.curves: 'Клик — выбрать CV кривой. Ctrl — добавить к выделению, Shift — диапазон. Двойной клик — переименовать. Del — удалить. Список читается слева направо и сверху вниз.',
            self.curve_type: 'Тип новых кривых. Smooth — плавная кривая, Linear — ломаная. Для замкнутой кривой нужно минимум три CV.',
            add: 'Создать кривые из выделенных цепочек рёбер текущего меша.',
            self.rebind: 'Перепривязать выбранную кривую к одной выделенной цепочке рёбер.',
            self.soft_label: 'Радиус мягкого выделения CV. Тяните подпись с зажатой ЛКМ. Shift — точнее, Ctrl — быстрее.',
            self.soft_mode: 'Мягкое выделение CV. Use Maya — настройки Maya, Volume — по объёму, Surface — вдоль поверхности.',
            self.soft_radius: 'Радиус мягкого выделения точек кривой в единицах сцены.',
            self.influence_label: 'Ширина влияния кривой на меш. Тяните подпись с зажатой ЛКМ для изменения значения.',
            self.mode: 'Distance — расстояние вдоль сетки. Edge Count — число шагов по рёбрам. Percent — доля пролёта до другой кривой или края.',
            self.distance: 'Дистанция влияния на соседние вершины вдоль рёбер меша.',
            self.edges: 'Количество рядов соседних вершин, затронутых кривой.',
            self.percent: 'Процент пролёта до соседней кривой или открытого края. 100% — полный пролёт.',
            self.align: 'Поместить вершины исходной цепочки точно на кривую и защитить их от смещений других кривых.',
            self.profile: 'Профиль затухания. Linear — линейный, Smooth — плавный, Slow Start — медленное начало, Fast Start — быстрое начало.',
            self.ramp: 'Затухание от кривой до границы влияния. ЛКМ — добавить или переместить точку. ПКМ — удалить внутреннюю точку.',
            self.blend: 'Blend Overlap — смешивать пересекающиеся влияния кривых, компенсируя суммирование смещений.',
        }
        for widget, text in tips.items():
            widget.setToolTip(text)
        for button in self.findChildren(QtWidgets.QPushButton):
            if button.text() == 'Apply':
                button.setToolTip('Применить деформацию, удалить новые кривые и сохранить ранее созданные связи.')
            elif button.text() == 'Cancel':
                button.setToolTip('Отменить изменения текущего сеанса, включая движения CV и настройки кривых.')
        ensure_plugin()
        if not cmds.undoInfo(query=True, state=True):
            raise ValueError('Enable Maya Undo before editing Control Curves.')
        cmds.undoInfo(openChunk=True, chunkName='Control Curve Editor')
        self.callbacks = [om.MEventMessage.addEventCallback(event, self.schedule_refresh)
                          for event in ('SelectionChanged', 'Undo', 'Redo')]
        self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.curves.viewport().width()
        columns = max(4, width // 85)
        self.curves.setGridSize(QtCore.QSize(max(1, (width - 24) // columns), 26))

    def save_curve_type(self, index):
        cmds.optionVar(intValue=(CURVE_TYPE_OPTION, index))

    def eventFilter(self, obj, event):
        if self.closed:
            return False
        kind = event.type()
        if isinstance(obj, QtWidgets.QWidget) and kind == QtCore.QEvent.KeyPress and event.key() == QtCore.Qt.Key_Delete:
            if obj is self.curves or self.curves.isAncestorOf(obj):
                self.delete_curves()
                return True
        if kind == QtCore.QEvent.MouseButtonRelease and self.drag_x is not None and event.button() == QtCore.Qt.MiddleButton:
            self.drag_x = None
            return True
        if kind not in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseMove, QtCore.QEvent.Wheel):
            return False
        modifiers = QtCore.Qt.ShiftModifier | QtCore.Qt.ControlModifier
        if not self.active or not self.form.isEnabled() or not self.cv_count.isEnabled():
            return False
        if kind == QtCore.QEvent.MouseMove and self.drag_x is not None:
            x = event.globalPosition().x()
            steps = int((x - self.drag_x) / 18)
            if steps:
                self.drag_x += steps * 18
                self.cv_count.setValue(self.cv_count.value() + steps)
            return True
        if event.modifiers() != modifiers:
            return False
        if isinstance(obj, QtWidgets.QWidget) and (obj is self or self.isAncestorOf(obj)):
            return False
        in_view = isinstance(obj, QtWidgets.QWidget) and (obj is self.view or self.view.isAncestorOf(obj))
        if not in_view and self.engine.event_viewport(obj, event) is None:
            return False
        if kind == QtCore.QEvent.MouseButtonPress and event.button() == QtCore.Qt.MiddleButton and event.modifiers() == modifiers:
            self.drag_x = event.globalPosition().x()
            return True
        if kind == QtCore.QEvent.Wheel and event.modifiers() == modifiers:
            self.cv_count.setValue(self.cv_count.value() + int(event.angleDelta().y() / 120))
            return True
        return False

    def delete_curves(self):
        shapes = [item.data(QtCore.Qt.UserRole)[2] for item in self.curves.selectedItems()]
        if not shapes:
            return
        cmds.undoInfo(openChunk=True, chunkName='Delete Control Curves')
        try:
            cmds.delete(list(dict.fromkeys(shape.rsplit('|', 1)[0] for shape in shapes)))
            self.update_percent_bindings()
        finally:
            cmds.undoInfo(closeChunk=True)
        self.refresh()

    edit_soft_selection = staticmethod(ControlCurves.edit_soft_selection)
    restore_soft_selection = ControlCurves.restore_soft_selection

    def change_soft_selection(self, *_):
        mode = self.soft_mode.currentIndex()
        self.soft_radius.setEnabled(bool(mode))
        ControlCurves.set_soft_selection(self, mode, self.soft_radius.value())

    def mesh_path(self):
        if not self.mesh.isAlive() or not self.mesh.isValid():
            raise ValueError('The edited mesh was removed.')
        return om.MDagPath.getAPathTo(self.mesh.object())

    def schedule_refresh(self, *_):
        QtCore.QTimer.singleShot(0, self.refresh)

    def blend_node(self):
        shape = self.mesh_path().fullPathName()
        source = cmds.listConnections(shape + '.inMesh', source=True, destination=False) or []
        if source and cmds.nodeType(source[0]) == NODE_TYPE:
            return source[0]
        return None

    def change_blend(self, enabled):
        node = self.blend_node()
        if node is None:
            return
        state = json.loads(cmds.getAttr(node + '.binding'))
        if state.get('region') is not None:
            return
        cmds.undoInfo(openChunk=True, chunkName='Blend Control Curve Overlap')
        try:
            if enabled:
                self.update_percent_bindings()
                state = json.loads(cmds.getAttr(node + '.binding'))
            state['blend_overlap'] = enabled
            cmds.setAttr(node + '.binding', json.dumps(state, separators=(',', ':')), type='string')
            upstream = cmds.listConnections(node + '.inputMesh', source=True, destination=False) or []
            while upstream and cmds.nodeType(upstream[0]) == NODE_TYPE:
                prior = upstream[0]
                previous = json.loads(cmds.getAttr(prior + '.binding'))
                if previous.get('region') is not None or previous['topology'] != state['topology']:
                    break
                if previous.pop('blend_overlap', False):
                    cmds.setAttr(prior + '.binding', json.dumps(previous, separators=(',', ':')), type='string')
                upstream = cmds.listConnections(prior + '.inputMesh', source=True, destination=False) or []
        finally:
            cmds.undoInfo(closeChunk=True)

    def refresh(self):
        if self.closed or self.updating or self.graph_chunk:
            return
        try:
            mesh = self.mesh_path()
        except ValueError:
            self.finish(True)
            return
        blend_node = self.blend_node()
        blend_state = json.loads(cmds.getAttr(blend_node + '.binding')) if blend_node else {}
        with QtCore.QSignalBlocker(self.blend):
            self.blend.setEnabled(bool(blend_state) and blend_state.get('region') is None)
            self.blend.setChecked(bool(blend_state.get('blend_overlap')))
        current_topology = topology(om.MFnMesh(mesh))
        selection = {name.split('.', 1)[0] for name in cmds.ls(selection=True, long=True) or []}
        selected = []
        entries = []
        for node in reversed(cmds.listHistory(mesh.fullPathName()) or []):
            if cmds.nodeType(node) != NODE_TYPE:
                continue
            state = json.loads(cmds.getAttr(node + '.binding'))
            valid = state['topology'] == current_topology
            for index in range(len(state['rows'])):
                shapes = cmds.listConnections(f'{node}.controlCurve[{index}]', source=True,
                                              destination=False, shapes=True) or []
                if not shapes:
                    continue
                shape = cmds.ls(shapes[0], long=True)[0]
                transform = shape.rsplit('|', 1)[0]
                key = (node, index, shape)
                if shape in selection or transform in selection:
                    selected.append(key)
                label = transform.rsplit('|', 1)[-1]
                if label.startswith('recurveControl'):
                    label = f'Curve{len(entries) + 1:02d}'
                entries.append((key, label, valid))
        desired = selected[0] if len(selected) == 1 else self.active if not selected else None
        with QtCore.QSignalBlocker(self.curves):
            self.curves.clear()
            for key, label, valid in entries:
                item = QtWidgets.QListWidgetItem(label if valid else label + ' · Needs Rebind')
                item.setData(QtCore.Qt.UserRole, key)
                self.curves.addItem(item)
                if tuple(desired or ()) == key:
                    self.curves.setCurrentItem(item)
                if key in selected:
                    item.setSelected(True)
            if not selected and self.curves.currentItem() is None and entries:
                self.curves.setCurrentRow(0)
        self.load_selection(self.curves.selectedItems())

    def rename_curve(self, item):
        node, index, shape = item.data(QtCore.Qt.UserRole)
        label = item.text().removesuffix(' · Needs Rebind')
        name, accepted = QtWidgets.QInputDialog.getText(self, 'Rename Curve', 'Name', text=label)
        if not accepted or not name.strip() or name.strip() == label:
            return
        try:
            transform = cmds.rename(shape.rsplit('|', 1)[0], name.strip())
            new_shape = cmds.listRelatives(transform, shapes=True, fullPath=True)[0]
            self.active = (node, index, new_shape)
            self.refresh()
        except RuntimeError as error:
            self.status.setText(str(error))

    def choose(self):
        items = self.curves.selectedItems()
        self.load_selection(items)
        if not items:
            return
        components = []
        hilite = om.MSelectionList()
        for item in items:
            shape = item.data(QtCore.Qt.UserRole)[2]
            path = om.MSelectionList().add(shape).getDagPath(0)
            curve = om.MFnNurbsCurve(path)
            count = curve.numCVs - (curve.degree if curve.form == curve.kPeriodic else 0)
            hilite.add(shape.rsplit('|', 1)[0])
            components.append(f'{shape}.cv[0:{count - 1}]')
        om.MGlobal.setSelectionMode(om.MGlobal.kSelectComponentMode)
        om.MGlobal.setComponentSelectionMask(om.MSelectionMask.kSelectCVs)
        om.MGlobal.setHiliteList(hilite)
        cmds.select(components, replace=True)
        cmds.setToolTo('Move')

    def load_selection(self, items):
        self.typed_influence.clear()
        keys = [tuple(item.data(QtCore.Qt.UserRole)) for item in items]
        self.active = keys[0] if len(keys) == 1 else None
        invalid = any(item.text().endswith('Needs Rebind') for item in items)
        states = {node: json.loads(cmds.getAttr(node + '.binding'))
                  for node in dict.fromkeys(key[0] for key in keys)}
        self.editable_guides = keys if not invalid and all(
            state.get('region') is None for state in states.values()) else []
        editable = bool(self.editable_guides)
        if len(keys) > 1:
            self.status.setText('Changes apply to selected curves. Showing settings for ' + items[0].text() + '.'
                                if editable else 'Select curves with valid edge bindings to edit Influence.')
        else:
            self.status.setText('' if self.curves.count() else 'Select mesh edges, then add a curve.')
        self.updating = True
        try:
            for widget in (self.form, self.influence_label, self.mode, self.influence_fields,
                           self.align, self.profile):
                widget.setEnabled(editable)
            self.cv_count.setEnabled(editable and self.active is not None)
            self.rebind.setVisible(invalid and self.active is not None)
            if not keys:
                self.update_display()
                return
            node, index, shape = keys[0]
            state = states[node]
            settings = state.get('guides', {}).get(str(index), state)
            influence = settings.get('influence', state.get('influence', {}))
            distance = om.MDistance(influence.get('distance', 0), om.MDistance.kCentimeters)
            self.distance.setValue(distance.asUnits(om.MDistance.uiUnit()))
            self.edges.setValue(influence.get('edges', 0))
            self.percent.setValue(influence.get('percent', 100))
            self.mode.setCurrentIndex(influence.get('mode', int(influence.get('by_edges', False))))
            self.profile.setCurrentIndex(int(settings.get('smooth', state.get('smooth', 0))))
            self.align.setChecked(settings.get('align', state['align']))
            self.ramp.knots = [list(point) for point in settings.get('falloff', state.get('falloff', DEFAULT_FALLOFF))]
            curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
            self.cv_count.setMinimum(2 if curve.degree == 1 and curve.form == curve.kOpen else 3)
            self.cv_count.setValue(curve.numCVs - (curve.degree if curve.form == curve.kPeriodic else 0))
            self.update_display()
        finally:
            self.updating = False

    def update_display(self):
        fields = (self.distance, self.edges, self.percent)
        current = fields[self.mode.currentIndex()]
        self.influence_fields.setCurrentIndex(self.mode.currentIndex())
        for field in fields:
            field.setVisible(field is current)
        self.influence_label.setBuddy(current)
        profile = self.profile.currentIndex()
        self.ramp.interpolator = lambda x, knots: falloff_weight(x, knots, profile)
        self.ramp.update()

    def influence_binding(self, data, row, node, index, mesh, stored=None):
        mode = self.mode.currentIndex()
        distance = om.MDistance(self.distance.value(), om.MDistance.uiUnit()).asCentimeters()
        edges, percent = self.edges.value(), self.percent.value()
        if stored is not None:
            mode = stored['mode']
            distance, edges, percent = stored['distance'], stored['edges'], stored['percent']
        matrix = mesh.inclusiveMatrix()
        bridge = []
        if mode == 2:
            other_rows = []
            expected = topology(om.MFnMesh(data))
            for binding in cmds.listHistory(mesh.fullPathName()) or []:
                if cmds.nodeType(binding) != NODE_TYPE:
                    continue
                state = json.loads(cmds.getAttr(binding + '.binding'))
                if state['topology'] != expected:
                    continue
                for i, other in enumerate(state['rows']):
                    if (binding, i) != (node, index) and cmds.connectionInfo(
                            f'{binding}.controlCurve[{i}]', isDestination=True):
                        other_rows.append(other)
            # Use the undistorted input of the consecutive curve stack.
            rest = data
            plug = om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0)).findPlug('inputMesh', False)
            while not plug.source().isNull:
                upstream = om.MFnDependencyNode(plug.source().node())
                if upstream.typeName != NODE_TYPE:
                    break
                plug = upstream.findPlug('inputMesh', False)
                candidate = plug.asMObject()
                if candidate.isNull() or topology(om.MFnMesh(candidate)) != expected:
                    break
                rest = candidate
            weights = percent_binding(rest, row, other_rows, percent, matrix, bridge)
        else:
            weights = lateral_binding(data, [row], edges if mode == 1 else distance, matrix, mode == 1)
        return weights, dict(mode=mode, by_edges=mode == 1, distance=distance,
                             edges=edges, percent=percent, bridge=bridge)

    def update_percent_bindings(self):
        mesh = self.mesh_path()
        for node in cmds.listHistory(mesh.fullPathName()) or []:
            if cmds.nodeType(node) != NODE_TYPE:
                continue
            state = json.loads(cmds.getAttr(node + '.binding'))
            guides = [(int(index), settings) for index, settings in state.get('guides', {}).items()
                      if settings.get('influence', {}).get('mode') == 2]
            if not guides:
                continue
            fn = om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0))
            data = fn.findPlug('inputMesh', False).asMObject()
            if data.isNull() or topology(om.MFnMesh(data)) != state['topology']:
                continue
            for index, settings in guides:
                settings['lateral'], settings['influence'] = self.influence_binding(
                    data, state['rows'][index], node, index, mesh, settings['influence'])
            cmds.setAttr(node + '.binding', json.dumps(state, separators=(',', ':')), type='string')

    def change_influence_mode(self, mode):
        self.update_display()
        if self.write_settings(influence_mode=mode) and mode == 2 and self.blend.isEnabled():
            self.blend.setChecked(True)

    def change_influence_value(self, field):
        self.typed_influence.discard(field)
        if field is self.influence_fields.currentWidget():
            self.write_settings(influence_mode=self.mode.currentIndex())

    def finish_influence_edit(self, field):
        if field in self.typed_influence:
            self.change_influence_value(field)

    def change_profile(self, profile):
        self.update_display()
        self.write_settings(smooth=profile)

    def write_settings(self, influence_mode=None, **changes):
        if self.updating or not self.editable_guides:
            return
        mesh = self.mesh_path()
        by_node = {}
        for node, index, _ in self.editable_guides:
            by_node.setdefault(node, []).append(index)
        if influence_mode is not None:
            field = ('distance', 'edges', 'percent')[influence_mode]
            distance = om.MDistance(self.distance.value(), om.MDistance.uiUnit()).asCentimeters()
            value = (distance, self.edges.value(), self.percent.value())[influence_mode]
        updated = False
        for node, indices in by_node.items():
            state = json.loads(cmds.getAttr(node + '.binding'))
            fn = om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0))
            data = fn.findPlug('inputMesh', False).asMObject()
            if data.isNull() or state.get('region') is not None or topology(om.MFnMesh(data)) != state['topology']:
                continue
            guides = state.setdefault('guides', {})
            dirty = False
            for index in indices:
                settings = guides.setdefault(str(index), {})
                if influence_mode is None and all(settings.get(key, state.get(key)) == value
                                                  for key, value in changes.items()):
                    continue
                if influence_mode is not None:
                    influence = settings.get('influence', state.get('influence', {}))
                    previous = dict(distance=0., edges=0, percent=100)
                    previous.update(influence)
                    previous.setdefault('mode', int(previous.get('by_edges', False)))
                    if previous['mode'] == influence_mode and previous[field] == value:
                        continue
                    previous.update(mode=influence_mode)
                    previous[field] = value
                    settings['lateral'], settings['influence'] = self.influence_binding(
                        data, state['rows'][index], node, index, mesh, previous)
                settings.update(changes)
                dirty = True
            if dirty:
                cmds.setAttr(node + '.binding', json.dumps(state, separators=(',', ':')), type='string')
                updated = True
        return updated

    def change_count(self, count):
        if self.updating or not self.active:
            return
        try:
            self.refit_curve(count)
        except (RuntimeError, ValueError) as error:
            self.status.setText(str(error))
        self.schedule_refresh()

    def refit_curve(self, count):
        node, index, shape = self.active
        curve_path = om.MSelectionList().add(shape).getDagPath(0)
        curve = om.MFnNurbsCurve(curve_path)
        periodic = curve.form == curve.kPeriodic
        binding = node + '.binding'
        state = json.loads(cmds.getAttr(binding))
        key = str(index)
        row = state['rows'][index]
        samples = state['parameters'][index]
        matrix = relative_matrix(curve_path, self.mesh_path())
        inverse = matrix.inverse()
        node_fn = om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0))
        source = om.MFnMesh(node_fn.findPlug('inputMesh', False).asMObject())
        if topology(source) != state['topology']:
            raise ValueError('Cannot refit the curve after its source topology changed.')

        def sample_points(fn, transform):
            start, end = fn.knotDomain
            return [fn.getPointAtParam(start + t * (end - start)) * transform for t in samples]

        before = sample_points(curve, matrix)
        baseline_data, baseline = curve_data(**state['baselines'][index])
        neutral = sample_points(baseline, om.MMatrix())
        offsets = state.setdefault('resample_offsets', {})
        previous = offsets.get(key, [(0., 0., 0.)] * len(samples))
        displacement = [current - initial + om.MVector(*offset)
                        for current, initial, offset in zip(before, neutral, previous)]
        mesh_offsets = state.get('offsets')
        points = []
        for vertex, delta in zip(row, displacement):
            point = source.getPoint(vertex) + delta
            if mesh_offsets is not None:
                point += om.MVector(*mesh_offsets[vertex])
            points.append(tuple(point * inverse)[:3])
        cvs, knots, degree = fit_curve(points, count, periodic, linear=curve.degree == 1)
        from recurve_controls import command_cvs
        cmds.curve(shape.rsplit('|', 1)[0], replace=True, point=command_cvs(cvs), knot=knots,
                   degree=degree, periodic=periodic)
        # Keep the existing deformation in delta mode when the guide changes shape.
        fitted = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        offsets[key] = [tuple(a - b + om.MVector(*offset))
                        for a, b, offset in zip(before, sample_points(fitted, matrix), previous)]
        cmds.setAttr(binding, json.dumps(state, separators=(',', ':')), type='string')

    def start_graph(self):
        if not self.graph_chunk:
            cmds.undoInfo(openChunk=True, chunkName='Control Curve Falloff')
            self.graph_chunk = True

    def end_graph(self):
        if self.graph_chunk:
            cmds.undoInfo(closeChunk=True)
            self.graph_chunk = False

    def rebind_curve(self):
        if not self.active:
            return
        try:
            node, index, shape = self.active
            state = json.loads(cmds.getAttr(node + '.binding'))
            if len(state['rows']) != 1 or state.get('region') is not None:
                raise ValueError('Rebind supports a single edge guide per binding.')
            path, component = selected_mesh()
            if path.node() != self.mesh_path().node() or not component.hasFn(om.MFn.kMeshEdgeComponent):
                raise ValueError('Select a replacement edge chain on the edited mesh.')
            node_fn = om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0))
            data = node_fn.findPlug('inputMesh', False).asMObject()
            source = om.MFnMesh(data)
            if topology(source) != topology(om.MFnMesh(path)):
                raise ValueError('The mesh topology changes after this binding. Rebind requires matching input and output topology.')
            chains = self.engine.selected_chains(source, om.MFnSingleIndexedComponent(component).getElements())
            if len(chains) != 1:
                raise ValueError('Select one connected replacement chain.')
            curve_path = om.MSelectionList().add(shape).getDagPath(0)
            curve = om.MFnNurbsCurve(curve_path)
            matrix = relative_matrix(curve_path, path)
            row = chains[0]
            state.pop('resample_offsets', None)
            state.update(topology=topology(source), rows=[row], offsets=None, align=False,
                         parameters=[parameters([tuple(source.getPoint(v))[:3] for v in row])],
                         baselines=[dict(cvs=[tuple(p * matrix)[:3] for p in curve.cvPositions()],
                                         knots=list(curve.knots()), degree=curve.degree,
                                         closed=curve.form == curve.kPeriodic)])
            binding, influence = self.influence_binding(data, row, node, index, path)
            state['guides'] = {str(index): dict(
                align=False, smooth=self.profile.currentIndex(), falloff=self.ramp.knots,
                lateral=binding, influence=influence,
            )}
            cmds.setAttr(node + '.binding', json.dumps(state, separators=(',', ':')), type='string')
            self.refresh()
        except (RuntimeError, ValueError) as error:
            self.status.setText(str(error))

    def remember_mesh_state(self, path):
        """Store the mesh shape so Cancel can restore it without Maya undo."""
        if self.before_points is not None:
            return
        self.before_points = om.MFnMesh(path).getPoints()

    def cleanup_created_groups(self):
        """Delete only this editor's empty control groups, matched by UUID."""
        groups = [group for group_id in self.created_groups
                  for group in cmds.ls(group_id, long=True) or []]
        leftover = [group for group in groups if cmds.objExists(group)
                    and not (cmds.listRelatives(group, children=True) or [])]
        if leftover:
            cmds.delete(leftover)

    def discard_created(self):
        """Delete curves this session created when the undo entry does not cover them."""
        nodes = {node: curve_id for node_id, curve_id in self.created_bindings.items()
                 for node in cmds.ls(node_id) or []}
        curves = [curve for curve_id in self.created_bindings.values()
                  for curve in cmds.ls(curve_id, long=True) or []]
        groups = [group for group_id in self.created_groups
                  for group in cmds.ls(group_id, long=True) or []]
        if not nodes and not curves and not groups:
            return
        enabled = cmds.undoInfo(query=True, state=True)
        if enabled:
            cmds.undoInfo(state=False)
        try:
            mesh = self.mesh_path()
            destination = mesh.fullPathName() + ".inMesh"
            source = cmds.connectionInfo(destination, sourceFromDestination=True)
            while source and source.split(".", 1)[0] in nodes:
                node = source.split(".", 1)[0]
                source = cmds.connectionInfo(node + ".inputMesh", sourceFromDestination=True)
            if source:
                cmds.connectAttr(source, destination, force=True)
            cmds.delete([*nodes, *curves])
            self.cleanup_created_groups()
            if self.before_points is not None:
                previous = self.before_points
                current = om.MFnMesh(mesh).getPoints()
                if len(current) == len(previous) and max(
                        ((a - b).length() for a, b in zip(current, previous)), default=0.) > 2e-5:
                    om.MFnMesh(mesh).setPoints(previous)
        except (RuntimeError, ValueError):
            pass
        finally:
            if enabled:
                cmds.undoInfo(state=True)

    def add_curves(self):
        try:
            path, component = selected_mesh()
            if path.node() != self.mesh_path().node() or not component.hasFn(om.MFn.kMeshEdgeComponent):
                raise ValueError('Select edges on the mesh being edited.')
            blend_enabled = self.blend.isChecked()
            context = cmds.currentCtx()
            selection = om.MGlobal.getActiveSelectionList()
            hilite = om.MGlobal.getHiliteList()
            mode = om.MGlobal.selectionMode()
            mask = om.MGlobal.componentSelectionMask()
            chains = self.engine.selected_chains(om.MFnMesh(path), om.MFnSingleIndexedComponent(component).getElements())
            linear = self.curve_type.currentIndex() == 1
            try:
                self.remember_mesh_state(path)
                for chain in chains:
                    session = self.engine.Session(path.fullPathName(), chain, self.view)
                    session.cable_mode = len(chains)==1 and not self.curves.count()
                    try:
                        session.create_controls(2 if linear else 3, linear=linear)
                        transform = session.controls.paths()[0].fullPathName().rsplit('|', 1)[0]
                        parent = cmds.listRelatives(transform, parent=True, fullPath=True) or []
                        if parent:
                            self.created_groups.update(cmds.ls(parent[0], uuid=True) or [])
                        number = self.curves.count() + 1
                        while cmds.objExists(f'Curve{number:02d}'):
                            number += 1
                        transform = cmds.rename(transform, f'Curve{number:02d}')
                        curve_id = cmds.ls(transform, uuid=True)[0]
                        node = session.save_curves()
                        self.created_bindings[cmds.ls(node, uuid=True)[0]] = curve_id
                        if blend_enabled:
                            self.change_blend(True)
                        self.update_percent_bindings()
                        self.refresh()
                    except Exception:
                        session.finish(False)
                        raise
                self.refresh()
            finally:
                if cmds.currentCtx() != context:
                    cmds.setToolTo(context)
                om.MGlobal.setSelectionMode(mode)
                om.MGlobal.setComponentSelectionMask(mask)
                om.MGlobal.setHiliteList(hilite)
                om.MGlobal.setActiveSelectionList(selection)
        except (RuntimeError, ValueError) as error:
            self.status.setText(str(error))

    def apply_without_new_curves(self):
        if self.closed:
            return
        nodes = {node: curve_id for node_id, curve_id in self.created_bindings.items()
                 for node in cmds.ls(node_id) or []}
        if not nodes:
            self.cleanup_created_groups()
            self.finish(True)
            return
        self.end_graph()
        try:
            mesh = self.mesh_path()
            destination = mesh.fullPathName() + '.inMesh'
            original = cmds.connectionInfo(destination, sourceFromDestination=True)
            source = original
            consumed = set()
            target = destination
            while source and source.split('.', 1)[0] in nodes:
                node = source.split('.', 1)[0]
                output = om.MSelectionList().add(source).getPlug(0)
                expected = om.MSelectionList().add(target).getPlug(0)
                if node in consumed or tuple(output.destinations()) != (expected,):
                    raise ValueError('Новые кривые используются в другой цепочке истории.')
                consumed.add(node)
                target = node + '.inputMesh'
                source = cmds.connectionInfo(target, sourceFromDestination=True)
            if consumed != nodes.keys() or not source:
                raise ValueError('История меша изменилась. Сохраните кривые через Apply and Save Curves.')
            before = om.MFnMesh(mesh).getPoints()
            tweak = None
            try:
                cmds.connectAttr(source, destination, force=True)
                after = om.MFnMesh(mesh).getPoints()
                if len(before) != len(after):
                    raise ValueError('Не удалось применить деформацию: изменилась топология меша.')
                offsets = [(i, a - b) for i, (a, b) in enumerate(zip(before, after))
                           if (a - b).length() > 1e-8]
                if offsets:
                    tweak = cmds.createNode('polyTweak', name='modelPackCurveTweak#', skipSelect=True)
                    for index, delta in offsets:
                        cmds.setAttr(f'{tweak}.tweak[{index}]', *delta, type='double3')
                    cmds.connectAttr(source, tweak + '.inputPolymesh')
                    cmds.connectAttr(tweak + '.output', destination, force=True)
                result = om.MFnMesh(mesh).getPoints()
                if max(((a - b).length() for a, b in zip(before, result)), default=0.) > 2e-5:
                    raise ValueError('Применённая деформация отличается от предпросмотра.')
                curves = [curve for curve_id in nodes.values()
                          for curve in cmds.ls(curve_id, long=True) or []]
                cmds.delete([*nodes, *curves])
                self.cleanup_created_groups()
            except (RuntimeError, ValueError):
                cmds.connectAttr(original, destination, force=True)
                if tweak and cmds.objExists(tweak):
                    cmds.delete(tweak)
                raise
        except (RuntimeError, ValueError) as error:
            self.status.setText(str(error))
            return
        self.finish(True)

    def finish(self, apply):
        if self.closed:
            return
        self.closed = True
        QtWidgets.QApplication.instance().removeEventFilter(self)
        for callback in self.callbacks:
            om.MMessage.removeCallback(callback)
        self.end_graph()
        cmds.undoInfo(closeChunk=True)
        if not apply:
            if cmds.undoInfo(query=True, undoName=True) == 'Control Curve Editor':
                cmds.undo()
            self.discard_created()
        self.restore_soft_selection()
        # CV editing replaced Maya's selection state; Apply must return it as Cancel does.
        om.MGlobal.setSelectionMode(self.original_mode)
        om.MGlobal.setComponentSelectionMask(self.original_mask)
        hilite = om.MSelectionList()
        for name in self.original_hilite:
            if cmds.objExists(name):
                hilite.add(name)
        om.MGlobal.setHiliteList(hilite)
        # Not cmds.select: an undo entry here would make the first Undo skip Apply.
        selection = om.MSelectionList()
        for name in self.original_selection:
            if cmds.objExists(name):
                selection.add(name)
        om.MGlobal.setActiveSelectionList(selection)
        self.window._control_curve_editor = None
        if self.window._active_tool == 'recurve':
            self.window._active_tool = None
        self.window.control_curve_button.setChecked(False)
        self.hide()
        self.window.layout().removeWidget(self)
        self.window.adjustSize()
        self.deleteLater()




