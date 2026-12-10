"""Check locked normals and convert normal breaks to hard edges."""
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtCore, QtWidgets

from model_pack_theme import cursor_popup_for


def hard_edges_from_normals(mesh):
    path = om.MSelectionList().add(mesh).getDagPath(0)
    fn = om.MFnMesh(path)
    hard = []
    iterator = om.MItMeshEdge(path)
    while not iterator.isDone():
        faces = iterator.getConnectedFaces()
        if len(faces) == 2:
            first, second = faces
            if any((fn.getFaceVertexNormal(first, v) - fn.getFaceVertexNormal(second, v)).length() > 1e-5
                   for v in (iterator.vertexId(0), iterator.vertexId(1))):
                hard.append(f'{mesh}.e[{iterator.index()}]')
        iterator.next()
    return hard


class Panel(QtWidgets.QWidget):
    def __init__(self, toolbox):
        super().__init__(toolbox)
        self.toolbox = toolbox
        self.setMinimumWidth(285)
        layout = QtWidgets.QVBoxLayout(self)
        group = QtWidgets.QGroupBox('Check Normals', self)
        layout.addWidget(group)
        controls = QtWidgets.QVBoxLayout(group)

        scan = QtWidgets.QPushButton('Проверить выделение', group)
        scan.setToolTip('Проверить выделенные меши и меши внутри выделенных групп.')
        scan.clicked.connect(self.scan)
        controls.addWidget(scan)
        self.summary = QtWidgets.QLabel('Проверено: 0 · С залоченными нормалями: 0', group)
        self.summary.setWordWrap(True)
        controls.addWidget(self.summary)
        self.results = QtWidgets.QListWidget(group)
        self.results.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.results.setMinimumHeight(100)
        self.results.itemDoubleClicked.connect(self.select_mesh)
        controls.addWidget(self.results)

        self.apply_button = QtWidgets.QPushButton('Преобразовать в Hard/Soft Edges', group)
        self.apply_button.setToolTip('Разблокировать нормали и сделать жёсткими рёбра с разрывом нормалей.')
        self.apply_button.setProperty('primary', True)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.convert)
        controls.addWidget(self.apply_button)
        self._model_pack_apply = self.apply_button
        self._model_pack_cancel = self.dismiss
        self._model_pack_close = self.dismiss

    def scan(self):
        selected = cmds.ls(selection=True, objectsOnly=True, long=True) or []
        meshes = cmds.ls(selected, dag=True, type='mesh', long=True, noIntermediate=True) if selected else []
        self.show_results(list(dict.fromkeys(meshes or [])))

    def show_results(self, meshes):
        self.results.clear()
        for mesh in meshes:
            if not cmds.objExists(mesh):
                continue
            path = om.MSelectionList().add(mesh).getDagPath(0)
            fn = om.MFnMesh(path)
            if any(fn.isNormalLocked(i) for i in range(fn.numNormals)):
                item = QtWidgets.QListWidgetItem(mesh.rsplit('|', 2)[-2])
                item.setData(QtCore.Qt.UserRole, mesh)
                item.setToolTip(mesh)
                self.results.addItem(item)
        count = self.results.count()
        self.summary.setText(f'Проверено: {len(meshes)} · С залоченными нормалями: {count}')
        self.apply_button.setEnabled(bool(count))

    def select_mesh(self, item):
        mesh = item.data(QtCore.Qt.UserRole)
        if cmds.objExists(mesh):
            cmds.select(mesh, replace=True)

    def convert(self):
        items = self.results.selectedItems() or [self.results.item(i) for i in range(self.results.count())]
        meshes = [item.data(QtCore.Qt.UserRole) for item in items]
        meshes = [mesh for mesh in meshes if cmds.objExists(mesh)]
        if not meshes:
            return
        cmds.undoInfo(openChunk=True, chunkName='Check Normals')
        try:
            for mesh in meshes:
                hard = hard_edges_from_normals(mesh)
                cmds.polyNormalPerVertex(mesh, unFreezeNormal=True)
                cmds.polySoftEdge(mesh, angle=180)
                if hard:
                    cmds.polySoftEdge(hard, angle=0)
        except (RuntimeError, ValueError) as error:
            cmds.warning(f'Check Normals: {error}')
        finally:
            cmds.undoInfo(closeChunk=True)
            self.show_results(meshes)

    def dismiss(self):
        self.toolbox._check_normals_panel = None
        self.toolbox.check_normals_button.setChecked(False)
        self.hide()
        self.deleteLater()


def toggle(toolbox):
    panel = getattr(toolbox, '_check_normals_panel', None)
    if panel is not None:
        panel.dismiss()
        return
    toolbox._check_normals_panel = panel = Panel(toolbox)
    try:
        popup = cursor_popup_for(toolbox, panel)
        popup.set_title('Check Normals')
        popup.reveal()
    except Exception:
        panel.dismiss()
        raise
    toolbox.check_normals_button.setChecked(True)
