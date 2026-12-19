"""Interactive linear, radial and spline arrays."""
import math
import random
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtCore, QtWidgets as W

from model_pack_bevel.session import without_undo
from model_pack_draft.core import path_for
import model_pack_theme

_HOST = None
LOCAL = om.MSpace.kTransform


def shutdown():
    global _HOST
    host, _HOST = _HOST, None
    if host is not None:
        host.stop()


def toggle(window):
    from model_pack_tool_icons import icon
    button = window.duplicator_button
    menu = W.QMenu(button)
    menu.setObjectName('modelPackDuplicatorMenu')
    linear = menu.addAction(icon('Duplicator'), 'Линейный клонер')
    radial = menu.addAction(icon('Radial Array'), 'Радиальный клонер')
    spline = menu.addAction(icon('Spline Array'), 'Клонер по сплайну')
    edges = menu.addAction(icon('Edge Flow'), 'Клонер по рёбрам')
    try:
        action = menu.exec(button.mapToGlobal(QtCore.QPoint(0, button.height())))
        if action == edges:
            from model_pack_spline_array import EdgeArray
            start_array(window, array_type=EdgeArray)
        elif action == spline:
            from model_pack_spline_array import SplineArray
            start_array(window, array_type=SplineArray)
        elif action in (linear, radial):
            start_array(window, action == radial)
    finally:
        menu.deleteLater()


def start_array(window, radial=False, array_type=None):
    global _HOST
    if _HOST:
        shutdown()
    window._prepare_tool('duplicator')
    factory = array_type or (RadialArray if radial else LinearArray)
    _HOST = factory(window)
    try:
        _HOST.open()
    except Exception:
        shutdown()
        raise


def duplicate(source, name):
    return path_for(cmds.duplicate(source.fullPathName(), name=name,
                                   returnRootsOnly=True, fullPath=True)[0])


def live(path):
    return path is not None and path.isValid() and om.MObjectHandle(path.node()).isValid()


def pose(path):
    fn = om.MFnTransform(path)
    return fn.rotatePivot(om.MSpace.kWorld), fn.rotation(LOCAL, True), fn.scale()


def position(path, start, end, t):
    """Blend sibling transforms and align their actual rotate pivots in world space."""
    point, rotation, scale = start
    target, final_rotation, final_scale = end
    fn = om.MFnTransform(path)
    fn.setRotation(om.MQuaternion.slerp(rotation, final_rotation, t), LOCAL)
    fn.setScale([a+(b-a)*t for a,b in zip(scale, final_scale)])
    desired = point+(target-point)*t
    delta = desired-fn.rotatePivot(om.MSpace.kWorld)
    fn.setTranslation(fn.translation(LOCAL)+delta*path.exclusiveMatrixInverse(), LOCAL)


class LinearArray:
    title = 'Линейный клонер'
    prefix = 'linear'

    def __init__(self, window):
        self.window = window
        self.source = self.end = None
        self.copies = []
        self.versions = []
        self.history_changed = False
        self.saved = None
        self.hidden = []
        self.saved_signature = None
        self.callbacks = []
        self.signature = None
        self.panel = W.QGroupBox(self.title, window)
        self.panel.setProperty('keepAboveTimeline', True)
        layout = W.QVBoxLayout(self.panel)
        self.status = W.QLabel('Выделите один объект.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.pick = W.QPushButton('Взять выделенный объект')
        self.pick.clicked.connect(self.begin)
        layout.addWidget(self.pick)
        self.next_object = W.QPushButton('Взять новый объект')
        self.next_object.clicked.connect(self.restart)
        self.next_object.hide()
        layout.addWidget(self.next_object)
        self.count = W.QSpinBox()
        self.count.setKeyboardTracking(False)
        self.controls(layout)
        self.total = W.QLabel()
        layout.addWidget(self.total)
        self.count.valueChanged.connect(self.update_total)
        self.update_total()
        actions = W.QHBoxLayout()
        self.cancel = cancel = W.QPushButton('Отмена')
        cancel.clicked.connect(shutdown)
        self.apply = W.QPushButton('Создать')
        self.apply.setEnabled(False)
        self.apply.clicked.connect(self.finish)
        actions.addWidget(cancel)
        actions.addWidget(self.apply)
        layout.addLayout(actions)
        self.panel._model_pack_apply = self.apply
        self.panel._model_pack_cancel = shutdown
        self.timer = QtCore.QTimer(self.panel)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.update)

    def controls(self, layout):
        row = W.QHBoxLayout()
        row.addWidget(W.QLabel('Между ними'))
        self.count.setRange(0, 500)
        self.count.setValue(3)
        self.count.setToolTip('Число промежуточных копий')
        row.addWidget(self.count)
        layout.addLayout(row)

    def update_total(self):
        self.total.setText('Всего с оригиналом   %d' % (self.count.value()+2))

    def open(self):
        self.begin()
        if hasattr(model_pack_theme, 'show_cursor_panel'):
            model_pack_theme.show_cursor_panel(self.window, self.panel, 'Duplicator')
        else:
            layout = self.window.layout()
            layout.addWidget(self.panel, layout.rowCount(), 0, 1, 2)
            self.panel.show()
        for event in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen):
            self.callbacks.append(om.MSceneMessage.addCallback(event, lambda *_: shutdown()))
        self.callbacks.append(om.MSceneMessage.addCallback(
            om.MSceneMessage.kBeforeSave, self.before_save))

        for event in ('Undo','Redo'):
            self.callbacks.append(om.MEventMessage.addEventCallback(event,self.history_event))

    def history_event(self,*_):
        self.history_changed = True

    def sync_history(self):
        if not self.history_changed or not self.versions:
            return
        self.history_changed = False
        for handles,signature in reversed(self.versions):
            if any(h.isValid() and h.isAlive() for h in handles):
                if handles is not self.saved:
                    self.reveal()
                    self.saved,self.saved_signature = handles,signature
                    self.signature = None
                break

    def reveal(self):
        for handle in self.hidden:
            if handle.isValid() and handle.isAlive():
                plug = om.MFnDependencyNode(handle.object()).findPlug('visibility',False)
                if not plug.isLocked and not plug.isDestination:
                    plug.setBool(True)
        self.hidden.clear()

    def resume_preview(self,signature):
        if self.saved is None:
            return True
        if signature == self.saved_signature:
            if self.copies:
                with without_undo():
                    self.trim(0)
            self.reveal()
            self.signature = signature
            self.apply.setEnabled(False)
            return False
        if not self.hidden:
            for handle in self.saved:
                if handle.isValid() and handle.isAlive():
                    plug = om.MFnDependencyNode(handle.object()).findPlug('visibility',False)
                    if plug.asBool() and not plug.isLocked and not plug.isDestination:
                        plug.setBool(False)
                        self.hidden.append(handle)
        return True

    def replace_result(self):
        # Only replace the transforms created by this session, never namesakes.
        self.reveal()
        previous = [om.MFnDagNode(h.object()).fullPathName() for h in self.saved or ()
                    if h.isValid() and h.isAlive()]
        if previous:
            cmds.delete(previous)

    def committed(self,nodes):
        self.saved = [om.MObjectHandle(path_for(n).node()) for n in nodes]
        with without_undo():
            self.trim(0)
        self.saved_signature = self.signature
        self.versions.append((self.saved,self.saved_signature))
        self.apply.setText('Обновить')
        self.apply.setEnabled(False)
        self.cancel.setText('Закрыть')
        self.next_object.setVisible(self.end is not None)

    def detach(self):
        self.reveal()
        self.versions.clear()
        self.saved = self.saved_signature = self.signature = None
        self.next_object.hide()
        self.apply.setText('Создать')
        self.cancel.setText('Отмена')

    def restart(self):
        selected = cmds.ls(sl=True,long=True,objectsOnly=True) or []
        if len(selected)!=1 or cmds.nodeType(selected[0])!='transform':
            self.status.setText('Выделите один новый объект или группу.')
            return
        if live(self.end) and self.prefix=='radial' and selected[0]==self.end.fullPathName():
            self.status.setText('Выберите объект вместо центра вращения.')
            return
        self.timer.stop()
        with without_undo():
            self.trim(0)
        self.release_handle()
        self.detach()
        self.begin()

    def before_save(self, *_):
        self.reveal()
        # Keep the editable end transform and omit disposable preview geometry.
        with without_undo():
            self.trim(0)
        self.signature = None

    def begin(self):
        if live(self.end):
            cmds.select(self.end.fullPathName(), replace=True)
            return
        selected = cmds.ls(sl=True, long=True, objectsOnly=True) or []
        if len(selected)!=1 or cmds.nodeType(selected[0])!='transform':
            self.status.setText('Выделите один объект или группу.')
            return
        if not cmds.undoInfo(q=True, state=True):
            self.status.setText('Включите Undo в Maya.')
            return
        self.source = path_for(selected[0])
        try:
            self.create_handle()
            cmds.select(self.end.fullPathName(), replace=True)
            cmds.setToolTo('Move')
            self.timer.start()
            self.update()
        except Exception as exc:
            self.status.setText(str(exc))

    def create_handle(self):
        self.end = duplicate(self.source, 'linearEnd#')
        self.pick.setText('Выделить конечную копию')
        self.status.setText('Перемещайте, вращайте или масштабируйте конечную копию.')

    def trim(self, count):
        while len(self.copies)>count:
            path = self.copies.pop()
            if live(path):
                cmds.delete(path.fullPathName())

    def layout_state(self):
        start, end = pose(self.source), pose(self.end)
        return tuple(tuple(v) for v in (*start, *end))

    def arrange(self):
        start, end = pose(self.source), pose(self.end)
        for i,path in enumerate(self.copies, 1):
            position(path, start, end, i/(len(self.copies)+1))

    def update(self):
        if not live(self.source) or not live(self.end):
            self.timer.stop()
            self.apply.setEnabled(False)
            with without_undo():
                self.trim(0)
            self.status.setText('Исходный объект или копия удалены.')
            return
        try:
            self.sync_history()
            count = self.count.value()
            signature = self.layout_state() + (count,)
            if not self.resume_preview(signature):
                return
            if self.signature == signature and len(self.copies)==count and all(live(p) for p in self.copies):
                return
            self.signature = None
            self.copies = [p for p in self.copies if live(p)]
            with without_undo():
                self.trim(count)
                if len(self.copies)<count:
                    selection = om.MGlobal.getActiveSelectionList()
                    try:
                        while len(self.copies)<count:
                            path = duplicate(self.copy_source(), self.prefix+'Preview#')
                            self.copies.append(path)
                            om.MFnDependencyNode(path.node()).setDoNotWrite(True)
                            cmds.setAttr(path.fullPathName()+'.overrideEnabled', True)
                            cmds.setAttr(path.fullPathName()+'.overrideDisplayType', 2)
                    finally:
                        om.MGlobal.setActiveSelectionList(selection)
                self.arrange()
            self.signature = signature
            self.apply.setEnabled(True)
        except Exception as exc:
            self.reveal()
            self.timer.stop()
            self.apply.setEnabled(False)
            self.status.setText(str(exc))

    def copy_source(self):
        return self.source

    def finish(self):
        self.update()
        if not self.apply.isEnabled():
            return
        token = self.prefix.title()+' Duplicator'
        cmds.undoInfo(openChunk=True, chunkName=token)
        nodes = []
        try:
            for preview in self.copies:
                node = duplicate(self.copy_source(), self.prefix+'Copy#').fullPathName()
                nodes.append(node)
                om.MFnDependencyNode(path_for(node).node()).setDoNotWrite(False)
                transfer_pose(preview,node)
            selection = self.results(nodes)
            self.replace_result()
            cmds.select(selection,replace=True)
        except Exception as exc:
            cmds.undoInfo(closeChunk=True)
            if nodes and cmds.undoInfo(q=True,undoName=True)==token:
                cmds.undo()
            self.status.setText(str(exc))
            return
        cmds.undoInfo(closeChunk=True)
        self.committed(nodes)

    def results(self, nodes):
        return nodes+[self.end.fullPathName()]

    def release_handle(self):
        self.end = None

    def stop(self):
        self.timer.stop()
        self.reveal()
        for callback in self.callbacks:
            om.MMessage.removeCallback(callback)
        with without_undo():
            self.trim(0)
        if self.saved is None and live(self.end):
            cmds.delete(self.end.fullPathName())
            if live(self.source):
                cmds.select(self.source.fullPathName(), replace=True)
        self.panel.hide()
        popup = getattr(self.panel,'_model_pack_cursor_popup',None)
        if popup is not None:
            popup.release_panel()
        self.window.layout().removeWidget(self.panel)
        self.panel.deleteLater()
        if self.window._active_tool == 'duplicator':
            self.window._active_tool = None


def transfer_pose(preview, node):
    for channel in ('translate','rotate','scale','shear'):
        value = cmds.getAttr(preview.fullPathName()+'.'+channel)[0]
        if value != cmds.getAttr(node+'.'+channel)[0]:
            cmds.setAttr(node+'.'+channel, *value)


def place_local(path, local):
    fn = om.MFnTransform(path)
    transform = om.MTransformationMatrix(local)
    fn.setScale(transform.scale(LOCAL))
    fn.setShear(transform.shear(LOCAL))
    orientation = fn.rotateOrientation(LOCAL)
    fn.setRotation(orientation.inverse()*transform.rotation(asQuaternion=True), LOCAL)
    # Account for nonzero rotate and scale pivots on the duplicate.
    delta = om.MPoint()*local - om.MPoint()*fn.transformation().asMatrix()
    fn.setTranslation(fn.translation(LOCAL)+delta,LOCAL)

class RadialArray(LinearArray):
    title = 'Радиальный клонер'
    prefix = 'radial'

    def controls(self, layout):
        self.original_preview = None
        form = W.QFormLayout()
        self.axis = W.QComboBox()
        self.axis.addItems(['X', 'Y', 'Z'])
        self.axis.setCurrentIndex(1)
        form.addRow('Мировая ось', self.axis)
        self.orientation = W.QComboBox()
        self.orientation.addItems(['Текущий', 'По касательной', 'Случайный'])
        form.addRow('Поворот', self.orientation)
        self.forward = W.QComboBox()
        self.forward.addItems(['X', 'Y', 'Z'])
        form.addRow('Ось детали', self.forward)
        self.seed = W.QSpinBox()
        self.seed.setRange(0, 99999)
        form.addRow('Вариант', self.seed)
        self.orientation.currentIndexChanged.connect(self.orientation_changed)
        self.orientation_changed(0)
        self.angle = W.QDoubleSpinBox()
        self.angle.setRange(-360,360)
        self.angle.setDecimals(2)
        self.angle.setSingleStep(5)
        self.angle.setSuffix('°')
        self.angle.setValue(360)
        form.addRow('Угол', self.angle)
        self.count.setRange(1,500)
        self.count.setValue(7)
        form.addRow('Копии', self.count)
        layout.addLayout(form)
        self.angle.valueChanged.connect(self.update_total)

    def orientation_changed(self, mode):
        self.forward.setEnabled(mode == 1)
        self.seed.setEnabled(mode == 2)

    def detect_axis(self):
        from model_pack_spline_array import longitudinal_axis
        shapes = cmds.listRelatives(self.source.fullPathName(), shapes=True,
                                    type='mesh', noIntermediate=True, fullPath=True)
        if shapes and len(shapes) == 1:
            self.forward.setCurrentIndex(longitudinal_axis(path_for(shapes[0])))
        else:
            box = om.MFnDagNode(self.source).boundingBox
            sizes = (box.width, box.height, box.depth)
            self.forward.setCurrentIndex(max(range(3), key=sizes.__getitem__))

    def update_total(self):
        self.total.setText('Всего с оригиналом   %d' % (self.count.value()+1))

    def create_handle(self):
        self.detect_axis()
        point = pose(self.source)[0]
        box = om.MFnDagNode(self.source).boundingBox
        box.transformUsing(self.source.inclusiveMatrix())
        size = max(box.width,box.height,box.depth, .001)
        # Keep a nonzero radius for all three axes on first launch.
        offset = om.MVector(size,0,size)
        with without_undo():
            name = cmds.spaceLocator(name='radialCenter#')[0]
            self.end = path_for(name)
            fn = om.MFnTransform(self.end)
            fn.setTranslation(om.MVector(point)+offset,om.MSpace.kWorld)
            fn.setDoNotWrite(True)
            shape = om.MFnDependencyNode(fn.child(0))
            shape.setDoNotWrite(True)
            for axis in 'XYZ':
                shape.findPlug('localScale'+axis,False).setDouble(size*.2)
        self.pick.setText('Выделить центр вращения')
        self.status.setText('Перемещайте центр во вьюпорте инструментом Move (W).')

    def layout_state(self):
        return (tuple(self.source.inclusiveMatrix()),tuple(self.end.inclusiveMatrix()),
                self.angle.value(),self.axis.currentIndex(),self.orientation.currentIndex(),
                self.forward.currentIndex(),self.seed.value())

    def copy_source(self):
        return self.original_preview if live(self.original_preview) else self.source

    def update(self):
        if self.original_preview is not None and not live(self.original_preview):
            self.restore_original()
        super().update()
        if not self.apply.isEnabled():
            self.restore_original()

    def restore_original(self):
        if self.original_preview is None:
            return
        with without_undo():
            if live(self.source):
                om.MFnDependencyNode(self.source.node()).findPlug('visibility',False).setBool(True)
            if live(self.original_preview):
                cmds.delete(self.original_preview.fullPathName())
        self.original_preview = None
        self.signature = None

    def preview_original(self, matrix):
        if not live(self.original_preview):
            visibility = om.MFnDependencyNode(self.source.node()).findPlug('visibility',False)
            if visibility.isDestination or visibility.isLocked or not visibility.asBool():
                return
            selection = om.MGlobal.getActiveSelectionList()
            try:
                self.original_preview = duplicate(self.source,'radialStartPreview#')
                om.MFnDependencyNode(self.original_preview.node()).setDoNotWrite(True)
                visibility.setBool(False)
            finally:
                om.MGlobal.setActiveSelectionList(selection)
        place_local(self.original_preview,matrix*self.source.exclusiveMatrixInverse())

    def before_save(self, *_):
        self.restore_original()
        super().before_save()

    def arrange(self):
        axis = (om.MVector.kXaxisVector,om.MVector.kYaxisVector,
                om.MVector.kZaxisVector)[self.axis.currentIndex()]
        center = om.MFnTransform(self.end).translation(om.MSpace.kWorld)
        shift = om.MTransformationMatrix()
        shift.setTranslation(center,LOCAL)
        origin = shift.asMatrix()
        source = self.source.inclusiveMatrix()*origin.inverse()
        mode = self.orientation.currentIndex()
        pivot = pose(self.source)[0]
        radius = om.MVector(pivot)-center
        correction = om.MQuaternion()
        if mode == 1:
            axes = (om.MVector.kXaxisVector, om.MVector.kYaxisVector, om.MVector.kZaxisVector)
            forward = (axes[self.forward.currentIndex()]*source).normal()
            tangent = axis ^ radius
            if tangent.length() > 1e-8:
                tangent.normalize()
                projected = forward-axis*(forward*axis)
                if projected.length() > 1e-8:
                    # Keep the original roll when the part lies in the orbit plane.
                    flat = projected.normal()
                    yaw = math.atan2(axis*(flat^tangent), flat*tangent)
                    correction = forward.rotateTo(flat)*om.MQuaternion(yaw,axis)
                else:
                    correction = forward.rotateTo(tangent)
        rng = random.Random(self.seed.value())
        angle = self.angle.value()
        # A closed circle shares its last position with the original.
        divisions = len(self.copies) + int(abs(angle)==360)
        step = math.radians(angle)/divisions
        if mode != 1:
            self.restore_original()
        for i,path in enumerate([self.source]+self.copies):
            if not i and mode != 1:
                continue
            orbit = om.MQuaternion(i*step,axis)
            if mode == 2:
                correction = om.MQuaternion(rng.uniform(-math.pi, math.pi), axis)
            # Spin around the object's pivot independently of its orbit.
            matrix = source*(correction*orbit).asMatrix()
            delta = radius.rotateBy(orbit)-radius.rotateBy(correction*orbit)
            values = list(matrix)
            for j in range(3):
                values[12+j] += delta[j]
            world = om.MMatrix(values)*origin
            if i == 0:
                self.preview_original(world)
            else:
                place_local(path,world*path.exclusiveMatrixInverse())

    def results(self, nodes):
        if live(self.original_preview):
            transfer_pose(self.original_preview,self.source.fullPathName())
        return nodes

    def committed(self,nodes):
        self.restore_original()
        self.signature = self.layout_state() + (self.count.value(),)
        super().committed(nodes)

    def release_handle(self):
        self.restore_original()
        if live(self.end):
            with without_undo():
                cmds.delete(self.end.fullPathName())
        self.end = None

    def stop(self):
        self.restore_original()
        if live(self.end):
            self.release_handle()
            if self.saved is None and live(self.source):
                with without_undo():
                    cmds.select(self.source.fullPathName(),replace=True)
        super().stop()
