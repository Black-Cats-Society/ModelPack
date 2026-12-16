"""Model Pack Lattice: a cage conformed to the object's shape, edited with Maya's own Move tool."""
import weakref
import numpy as np
from pathlib import Path
from maya import cmds
from maya.api import OpenMaya as om, OpenMayaUI as omui
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid, wrapInstance
from model_pack_offset import transient
from model_pack_theme import owns_widget, show_cursor_panel, _confirm_modifiers, foreign_popup_open
from model_pack_conform_lattice_geometry import Cage, Binding, to_maya_order, principal_axes, order_axes, tightest

ORIENTATIONS = ("Object", "World", "Auto")
S_AXES = ("Auto", "X", "Y", "Z")

KIND = 'conform_lattice'
_HOST = None


def _transform(node):
    return cmds.listRelatives(node, parent=True, fullPath=True)[0] if cmds.nodeType(node) == 'mesh' else node


def _vertex_ids(components):
    return {int(v.rsplit('[', 1)[1][:-1])
            for v in cmds.ls(cmds.polyListComponentConversion(components, toVertex=True), flatten=True)}


def selected_vertices():
    """[(shape, vertex ids or None for the whole mesh)] for every selected mesh, e.g. high and low poly together."""
    selection = cmds.ls(selection=True, long=True) or []
    groups = {}
    for n in selection:
        groups.setdefault(_transform(n.split('.')[0]), []).append(n)
    result = []
    for transform, names in groups.items():
        shapes = cmds.listRelatives(transform, shapes=True, type='mesh', noIntermediate=True, fullPath=True)
        if not shapes:
            continue
        components = [n for n in names if '.' in n]
        result.append((shapes[0], sorted(_vertex_ids(components)) if components else None))
    if not result:
        raise ValueError('Lattice: выберите меш(и) или их компоненты.')
    return result


class Session:
    def __init__(self):
        from recurve import mesh, snapshot
        self.parts = []; points = []; indices = []; offset = 0  # one shared point array over every mesh
        for shape, verts in selected_vertices():
            fn = mesh(shape); path = fn.dagPath(); name = path.fullPathName()
            if path.isInstanced() or cmds.referenceQuery(name, isNodeReferenced=True):
                raise ValueError('Lattice: нужен локальный меш без instances.')
            if om.MFnDependencyNode(path.node()).findPlug('inMesh', False).isLocked:
                raise ValueError('Lattice: меш заблокирован.')
            world = np.array(fn.getPoints(om.MSpace.kWorld))[:, :3]
            self.parts.append(dict(mesh=name, transform=_transform(name), fn=fn, before=snapshot(fn),
                                   matrix=path.inclusiveMatrix(), start=offset, stop=offset + len(world)))
            points.append(world)
            indices.append(np.arange(len(world)) + offset if verts is None else np.array(verts, int) + offset)
            offset += len(world)
        self.matrix = self.parts[0]['matrix']  # Object orientation follows the first mesh
        self.selection = om.MGlobal.getActiveSelectionList(); self.hilite = om.MGlobal.getHiliteList()
        self.original = np.concatenate(points)
        self.indices = np.concatenate(indices)
        self.current = self.original.copy()
        self.frozen_verts = np.zeros(len(self.indices), bool)  # over self.indices; survives rebuilds
        self.lattice = self.shape = None; self.closed = False

    def axes(self, points, orientation='Object', s_axis='Auto', divisions=(4, 3, 2), padding=.05, follow=True):
        if orientation == 'World':
            base = np.eye(3)
        elif orientation == 'Object':
            base = np.array(list(self.matrix)).reshape(4, 4)[:3, :3]
        else:
            base = principal_axes(points)
        if s_axis == 'Auto':
            return tightest(points, base, divisions, padding, follow)
        return order_axes(points, base, 'XYZ'.index(s_axis))

    def build(self, divisions, padding, influence, orientation='Object', s_axis='Auto', follow=True):
        """(Re)conform the cage around the current shape; earlier cage edits stay baked in."""
        self.remove_lattice()
        points = self.current[self.indices]
        self.cage = Cage(points, divisions, padding, self.axes(points, orientation, s_axis, divisions, padding, follow), follow)
        self.binding = Binding(points, self.cage, influence); self.last = None; self.editing = False
        self.base = self.current.copy()
        self.frozen_cage = np.zeros(self.cage.points.shape[:3], bool)  # lattice indices change on rebuild
        with transient():
            self.lattice = cmds.createNode('transform', name='mpLattice#', skipSelect=True)
            self.shape = cmds.createNode('lattice', name=self.lattice + 'Shape', parent=self.lattice, skipSelect=True)
            for axis, count in zip('stu', divisions):
                cmds.setAttr('%s.%sDivisions' % (self.shape, axis), count)
            flat = to_maya_order(self.cage.points)
            for i, p in enumerate(flat):
                cmds.setAttr('%s.controlPoints[%d]' % (self.shape, i), *p, type='double3')
            for panel in cmds.getPanel(type='modelPanel') or []:
                if cmds.isolateSelect(panel, q=True, state=True):
                    group = cmds.isolateSelect(panel, q=True, viewObjects=True)
                    if group:
                        cmds.sets(self.lattice, add=group)
        self.reset_history()
        self.select_lattice()

    def reset_history(self):
        """Z/Shift+Z inside the tool step through settled cage states; cleared when indices or rest change."""
        self.undo_stack, self.redo_stack, self.mark = [], [], None

    def settle(self):
        cage = self.cage_points()
        if self.mark is not None and not np.array_equal(cage, self.mark):
            self.undo_stack.append(self.mark); self.redo_stack = []
        self.mark = cage

    def step(self, redo=False):
        self.settle()
        source, target = (self.redo_stack, self.undo_stack) if redo else (self.undo_stack, self.redo_stack)
        if not source:
            return False
        target.append(self.mark); self.mark = source.pop()
        changed = np.any(np.abs(self.cage_points() - self.mark) > 1e-12, axis=3)
        with transient():
            for i, j, k in zip(*np.nonzero(changed)):
                cmds.xform('%s.pt[%d][%d][%d]' % (self.shape, i, j, k), worldSpace=True,
                           translation=tuple(self.mark[i, j, k]))
        self.update()
        return True

    def select_lattice(self):
        with transient():
            cmds.select(self.lattice, replace=True); cmds.hilite(self.lattice, replace=True)
            cmds.selectType(latticePoint=True)
            cmds.setToolTo('moveSuperContext')

    def freeze(self, on=True):
        """Freeze (or release) the selected lattice points and object vertices."""
        selection = cmds.ls(selection=True, flatten=True, long=True) or []
        cage = [n for n in selection if '.pt[' in n and n.split('.')[0].rsplit('|', 1)[-1] in (self.lattice, self.shape)]
        for name in cage:
            i, j, k = (int(x) for x in name.split('.pt[', 1)[1].rstrip(']').split(']['))
            self.frozen_cage[i, j, k] = on
        count = 0
        for part in self.parts:
            parts = [n for n in selection if '.' in n and '.pt[' not in n
                     and n.split('.')[0] in (part['transform'], part['mesh'])]
            if parts:
                verts = [v + part['start'] for v in _vertex_ids(parts)]
                self.frozen_verts[np.isin(self.indices, verts)] = on; count += len(parts)
        self.last = None
        return len(cage), count

    def edit_cage(self, on):
        """While on, lattice moves reshape the cage itself; turning off makes that shape the new rest."""
        if not on and self.editing:
            self.binding.reshape(self.current[self.indices], self.cage_points())
            self.base = self.current.copy(); self.last = None
        if on != self.editing:  # states from the other mode would deform (or reshape) by mistake
            self.reset_history()
        self.editing = on

    def unfreeze_all(self):
        self.frozen_cage[:] = False; self.frozen_verts[:] = False; self.last = None

    def cage_points(self):
        flat = cmds.xform(self.shape + '.pt[*][*][*]', q=True, worldSpace=True, translation=True)
        ns, nt, nu = self.cage.divisions
        return np.asarray(flat, float).reshape(nu, nt, ns, 3).transpose(2, 1, 0, 3)

    def update(self):
        if self.closed or not self.shape or not cmds.objExists(self.shape):
            return
        if self.editing:
            return False
        cage = self.cage_points(); rest = self.binding.cage_rest
        drift = self.frozen_cage & np.any(np.abs(cage - rest) > 1e-9, axis=3)
        if drift.any():  # frozen lattice points snap back to their rest place
            cage[drift] = rest[drift]
            with transient():
                for i, j, k in zip(*np.nonzero(drift)):
                    cmds.xform('%s.pt[%d][%d][%d]' % (self.shape, i, j, k), worldSpace=True,
                               translation=tuple(rest[i, j, k]))
        if self.last is not None and np.array_equal(cage, self.last):
            return False
        self.last = cage
        self.current = self.base.copy()
        moved = self.binding.deform(cage)
        moved[self.frozen_verts] = self.base[self.indices][self.frozen_verts]
        self.current[self.indices] = moved
        self.write(self.current)
        return True

    def write(self, world):
        with transient():
            for part in self.parts:
                part['fn'].setPoints(om.MPointArray(world[part['start']:part['stop']].tolist()), om.MSpace.kWorld)

    def remove_lattice(self):
        with transient():
            if self.lattice and cmds.objExists(self.lattice):
                # Drop the Move manipulator off the lattice points before the node goes away.
                cmds.select(clear=True); cmds.hilite(self.lattice, unHilite=True)
                cmds.delete(self.lattice)
        self.lattice = self.shape = None

    def restore(self):
        self.remove_lattice(); self.write(self.original)
        with transient():
            om.MGlobal.setHiliteList(self.hilite); om.MGlobal.setActiveSelectionList(self.selection)

    def cancel(self):
        if not self.closed:
            self.restore(); self.closed = True

    def commit(self):
        if self.closed:
            return
        final = self.current.copy(); self.restore(); self.closed = True
        if np.abs(final - self.original).max() <= 1e-9:
            return
        if not cmds.undoInfo(q=True, state=True):
            raise ValueError('Lattice: включите Undo для применения.')
        import recurve
        from recurve import copy_mesh_data
        if recurve.SESSION is not None:
            raise ValueError('Завершите текущий Control Curve.')
        if not cmds.pluginInfo('recurve', q=True, loaded=True):
            cmds.loadPlugin(str(Path(__file__).with_name('recurve.py')))
        cmds.undoInfo(openChunk=True, chunkName='Lattice')  # every mesh undoes in one step
        try:
            for part in self.parts:
                points = final[part['start']:part['stop']]
                if np.abs(points - self.original[part['start']:part['stop']]).max() <= 1e-9:
                    continue
                inverse = part['matrix'].inverse()
                after = copy_mesh_data(part['before'])
                om.MFnMesh(after).setPoints([om.MPoint(*p) * inverse for p in points], om.MSpace.kObject)
                recurve.PENDING = (part['mesh'], part['before'], after, self.selection, self.selection)
                cmds.recurveApply()
        finally:
            recurve.PENDING = None; cmds.undoInfo(closeChunk=True)


def active():
    return _HOST is not None and not _HOST.stopped


def shutdown(apply=False):
    global _HOST
    host, _HOST = _HOST, None
    if host is not None and isValid(host):
        host.stop(apply)


def toggle(window):
    global _HOST
    if active() and _HOST.window() is window:
        shutdown(apply=True); return
    shutdown(); window._prepare_tool(KIND)
    _HOST = Host(window)
    try:
        _HOST.start()
    except Exception as exc:
        shutdown(); cmds.warning(str(exc))


def sync(window):
    button = getattr(window, 'conform_lattice_button', None)
    checked = active() and _HOST.window() is window
    if button is not None and button.isChecked() != checked:
        button.setChecked(checked)


class Host(QtCore.QObject):
    def __init__(self, window):
        super().__init__(window); self.window_ref = weakref.ref(window); self.panel = None; self.session = None
        self.compact_size = QtCore.QSize(window.size()); self.stopped = False; self.callbacks = []; self.node_callbacks = []
        self.undo_was_on = False
        # Poll the cage: Move-manipulator drags on lattice points do not reliably send attribute callbacks.
        self.timer = QtCore.QTimer(self); self.timer.setInterval(40); self.timer.timeout.connect(self.refresh)
        # Spin-box arrows auto-repeat while Maya is busy: rebuild once after the value settles.
        self.rebuild_timer = QtCore.QTimer(self); self.rebuild_timer.setSingleShot(True); self.rebuild_timer.setInterval(250)
        self.rebuild_timer.timeout.connect(self.rebuild)

    def window(self):
        w = self.window_ref(); return w if w is not None and isValid(w) else None

    def start(self):
        self.session = Session(); window = self.window()
        # Cage drags and lattice-point picks stay out of Maya's queue: Z there would reach scene edits
        # made before the session, or later hit the deleted lattice. Apply adds one 'Lattice' step.
        self.undo_was_on = cmds.undoInfo(q=True, state=True)
        if self.undo_was_on:
            cmds.undoInfo(stateWithoutFlush=False)
        self.panel = QtWidgets.QWidget(window); self.panel.setObjectName('modelPackLatticeSettings')
        layout = QtWidgets.QVBoxLayout(self.panel); layout.setContentsMargins(0, 5, 0, 0); layout.setSpacing(6)
        self.divisions = []
        for title, value in (('S Divisions', 4), ('T Divisions', 3), ('U Divisions', 2)):
            field = QtWidgets.QSpinBox(self.panel); field.setRange(2, 16); field.setValue(value); field.setKeyboardTracking(False)
            self.divisions.append(field); self.row(layout, title, field)
        self.influence = QtWidgets.QDoubleSpinBox(self.panel); self.influence.setRange(.6, 8.); self.influence.setSingleStep(.25)
        self.influence.setValue(1.5); self.influence.setKeyboardTracking(False)
        self.influence.setToolTip('Чувствительность: радиус влияния точки решётки в ячейках (как Local Influence у Maya lattice).')
        self.padding = QtWidgets.QDoubleSpinBox(self.panel); self.padding.setRange(0., .5); self.padding.setSingleStep(.01)
        self.padding.setValue(.05); self.padding.setKeyboardTracking(False)
        self.padding.setToolTip('Зазор между решёткой и поверхностью (доля размера объекта).')
        self.row(layout, 'Influence', self.influence); self.row(layout, 'Padding', self.padding)
        self.orientation = QtWidgets.QComboBox(self.panel); self.orientation.addItems(ORIENTATIONS)
        self.orientation.setToolTip('Оси решётки: Object — оси объекта, World — мировые, Auto — главные оси формы.')
        self.s_axis = QtWidgets.QComboBox(self.panel); self.s_axis.addItems(S_AXES)
        self.s_axis.setToolTip('Ось S (вдоль формы). Auto — ось, при которой решётка плотнее всего охватывает выделение.')
        self.follow = QtWidgets.QCheckBox('Follow Bend', self.panel); self.follow.setChecked(True)
        self.follow.setToolTip('Сечения идут по изгибу формы. Выключено — прямая решётка по выбранным осям.')
        self.row(layout, 'Orientation', self.orientation); self.row(layout, 'S Axis', self.s_axis); layout.addWidget(self.follow)
        row = QtWidgets.QHBoxLayout()
        self.freeze_button = QtWidgets.QPushButton('Freeze', self.panel); self.unfreeze_button = QtWidgets.QPushButton('Unfreeze', self.panel)
        self.freeze_button.setToolTip('Заморозить выбранное: точки решётки остаются на месте, вершины объекта не двигаются.')
        self.unfreeze_button.setToolTip('Снять заморозку с выбранного; без выделения — со всего.')
        for button, on in ((self.freeze_button, True), (self.unfreeze_button, False)):
            button.setAutoDefault(False); row.addWidget(button)
            button.clicked.connect(lambda _=False, on=on: self.freeze(on))
        layout.addLayout(row)
        self.edit_button = QtWidgets.QPushButton('Edit Cage', self.panel); self.edit_button.setCheckable(True)
        self.edit_button.setAutoDefault(False)
        self.edit_button.setToolTip('Подправить форму решётки вручную: точки двигаются без деформации объекта. '
                                    'Отожмите кнопку — новая форма станет исходной.')
        self.edit_button.toggled.connect(self.edit_cage); layout.addWidget(self.edit_button)
        self.frozen_label = QtWidgets.QLabel(self.panel); self.frozen_label.setAlignment(QtCore.Qt.AlignCenter)
        self.frozen_label.setStyleSheet('color:#a4adb7;font-size:10px;'); layout.addWidget(self.frozen_label)
        hint = QtWidgets.QLabel('S — вдоль формы, T/U — сечение\nW — двигать точки · Enter в поле — подтвердить значение\n'
                                'Freeze — выделите точки решётки или вершины объекта\n'
                                'Z / Shift+Z — отмена/повтор движений решётки\nEnter — Apply · Esc — Cancel\n'
                                'Смена делений сохраняет текущую деформацию', self.panel)
        hint.setWordWrap(True); hint.setAlignment(QtCore.Qt.AlignCenter); hint.setStyleSheet('color:#a4adb7;font-size:10px;')
        layout.addWidget(hint)
        row = QtWidgets.QHBoxLayout()
        self.apply_button = QtWidgets.QPushButton('Apply', self.panel); self.cancel_button = QtWidgets.QPushButton('Cancel', self.panel)
        for button in (self.apply_button, self.cancel_button):
            button.setAutoDefault(False); button.setMinimumHeight(30); row.addWidget(button)
        self.apply_button.setProperty('primary', True); self.apply_button.clicked.connect(lambda: shutdown(apply=True))
        self.cancel_button.clicked.connect(lambda: shutdown()); layout.addLayout(row)
        for field in self.divisions + [self.padding]:
            field.valueChanged.connect(lambda *_: self.rebuild_timer.start())
        for field in (self.orientation, self.s_axis):
            field.currentIndexChanged.connect(lambda *_: self.rebuild_timer.start())
        self.follow.toggled.connect(lambda *_: self.rebuild_timer.start())
        self.influence.valueChanged.connect(self.set_influence)
        self.rebuild(); self.timer.start()
        show_cursor_panel(window, self.panel, 'Lattice')
        self.callbacks = [om.MSceneMessage.addCallback(kind, lambda *_: shutdown())
                          for kind in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen, om.MSceneMessage.kMayaExiting)]
        QtWidgets.QApplication.instance().installEventFilter(self); sync(window)
        window.layout().activate(); window.resize(window.width(), window.sizeHint().height())

    def row(self, layout, title, field):
        row = QtWidgets.QHBoxLayout(); row.addWidget(QtWidgets.QLabel(title, self.panel)); row.addWidget(field); layout.addLayout(row)

    def rebuild(self, *_):
        if self.stopped:
            return
        for callback in self.node_callbacks:
            om.MMessage.removeCallback(callback)
        self.node_callbacks = []
        try:
            self.session.build([f.value() for f in self.divisions], self.padding.value(), self.influence.value(),
                               self.orientation.currentText(), self.s_axis.currentText(), self.follow.isChecked())
        except Exception as exc:
            cmds.warning(str(exc)); return
        self.edit_button.blockSignals(True); self.edit_button.setChecked(False); self.edit_button.blockSignals(False)
        self.show_frozen()
        for name in (self.session.lattice, self.session.shape):
            node = om.MSelectionList().add(name).getDependNode(0)
            self.node_callbacks.append(om.MNodeMessage.addNodePreRemovalCallback(node, lambda *_: QtCore.QTimer.singleShot(0, self.lost)))

    def lost(self):
        if not self.stopped and self.session.lattice and not cmds.objExists(self.session.lattice):
            shutdown()

    def edit_cage(self, on):
        if self.stopped:
            return
        try:
            self.session.edit_cage(on)
        except Exception as exc:
            cmds.warning(str(exc))

    def freeze(self, on):
        if self.stopped:
            return
        try:
            cage, parts = self.session.freeze(on)
            if not on and not cage and not parts:
                self.session.unfreeze_all()
            elif not cage and not parts:
                cmds.warning('Lattice: выделите точки решётки или вершины объекта для заморозки.')
            self.session.select_lattice()
            self.show_frozen(); self.refresh()
        except Exception as exc:
            cmds.warning(str(exc))

    def show_frozen(self):
        cage, verts = int(self.session.frozen_cage.sum()), int(self.session.frozen_verts.sum())
        self.frozen_label.setText('Frozen: %d lattice pts · %d verts' % (cage, verts) if cage or verts else '')

    def set_influence(self, value):
        if not self.stopped:
            self.session.binding.set_influence(value); self.session.last = None; self.refresh()

    def refresh(self):
        if self.stopped:
            return
        try:
            if self.session.update():
                cmds.refresh(currentView=True)
            if QtWidgets.QApplication.mouseButtons() == QtCore.Qt.NoButton:
                self.session.settle()
        except Exception as exc:
            cmds.warning(str(exc))

    def owns_input(self, target):
        # Keys reach the QWindow first; isAncestorOf(non-widget) can abort Maya inside shiboken.
        if not isinstance(target, QtWidgets.QWidget):
            return False
        window = self.window()
        if window is not None and (target is window or window.isAncestorOf(target) or owns_widget(target, window)):
            return True
        for panel in cmds.getPanel(type='modelPanel') or []:
            try:
                widget = wrapInstance(int(omui.M3dView.getM3dViewFromModelPanel(panel).widget()), QtWidgets.QWidget)
                if target is widget or widget.isAncestorOf(target):
                    return True
            except (RuntimeError, ValueError):
                pass
        return False

    def eventFilter(self, target, event):
        if self.stopped or not active() or event.type() not in (QtCore.QEvent.KeyPress, QtCore.QEvent.ShortcutOverride):
            return False
        inputs = (QtWidgets.QLineEdit, QtWidgets.QAbstractSpinBox, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit)
        if isinstance(target, inputs) or isinstance(QtWidgets.QApplication.instance().focusWidget(), inputs) or foreign_popup_open():
            return False
        key = event.key()
        undo = event.matches(QtGui.QKeySequence.Undo) or (key == QtCore.Qt.Key_Z and event.modifiers() == QtCore.Qt.NoModifier)
        redo = event.matches(QtGui.QKeySequence.Redo) or (key == QtCore.Qt.Key_Z and event.modifiers() == QtCore.Qt.ShiftModifier)
        if undo or redo:
            if not self.owns_input(target):
                return False
            if event.type() == QtCore.QEvent.KeyPress:
                try:
                    if self.session.step(redo):
                        cmds.refresh(currentView=True)
                except Exception as exc:
                    cmds.warning(str(exc))
            event.accept(); return True
        if key in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter):
            if not _confirm_modifiers(event):
                return False
        elif key != QtCore.Qt.Key_Escape or event.modifiers() != QtCore.Qt.NoModifier:
            return False
        if not self.owns_input(target):
            return False
        if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
            self.timer.stop(); self.refresh(); shutdown(apply=key != QtCore.Qt.Key_Escape)
        event.accept(); return True

    def stop(self, apply=False):
        if self.stopped:
            return
        self.stopped = True; self.timer.stop(); self.rebuild_timer.stop()
        app = QtWidgets.QApplication.instance()
        if app:
            app.removeEventFilter(self)
        for callback in self.callbacks + self.node_callbacks:
            om.MMessage.removeCallback(callback)
        self.callbacks = self.node_callbacks = []
        try:
            if self.undo_was_on:
                self.undo_was_on = False; cmds.undoInfo(stateWithoutFlush=True)
            if self.session is not None:
                if apply:
                    try:
                        self.session.update(); self.session.commit()
                    except Exception as exc:
                        self.session.cancel(); cmds.warning(str(exc))
                else:
                    self.session.cancel()
        finally:
            window = self.window()
            if self.panel is not None and isValid(self.panel):
                self.panel.hide()
                if window is not None:
                    window.layout().removeWidget(self.panel)
                self.panel.deleteLater()
            if window is not None:
                if window._active_tool == KIND:
                    window._active_tool = None
                button = getattr(window, 'conform_lattice_button', None)
                if button is not None:
                    button.setChecked(False)
                window.layout().activate(); window.resize(self.compact_size)
            self.deleteLater()
