"""Model Pack host for the initial native Maya Retop workflow."""

from maya import cmds, mel
from maya.api import OpenMaya as om
from PySide6 import QtWidgets

from model_pack_bevel.session import without_undo
from model_pack_nonplanar_hp import selected_meshes


KIND = "retop"
GUIDES = {
    "Узлы": "ЛКМ ставит точки. Shift + ЛКМ по предпросмотру создаёт грань.",
    "Полигоны": "Tab + перетаскивание открытого ребра достраивает квад.",
    "Двигать пером": "Перетащите точку или вершину. Shift + перетаскивание сглаживает сетку.",
    "Отверстия": "Наведите курсор с Shift на отверстие из трёх или четырёх рёбер и нажмите ЛКМ.",
}


def live_objects():
    return set(cmds.ls(live=True, long=True) or [])


class Session:
    def __init__(self):
        self.references = []
        self.target = None
        self.context = None
        self.previous_live = None
        self.owned_live = set()

    def validate(self):
        if not self.references or not all(path.isValid() for path in self.references):
            raise ValueError("Назначьте опорную поверхность HP.")
        if self.target is not None:
            if not self.target.isValid():
                raise ValueError("Сетка LP удалена. Назначьте её заново.")
            if any(self.target.node() == path.node() for path in self.references):
                raise ValueError("Назначьте разные меши для HP и LP.")

    def start(self):
        if cmds.about(batch=True):
            raise RuntimeError("Quad Draw доступен в рабочем окне Maya.")
        self.validate()
        if self.context is not None and cmds.currentCtx() == self.context:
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
                if not cmds.pluginInfo("modelingToolkit", query=True, loaded=True):
                    cmds.loadPlugin("modelingToolkit", quiet=True)
                mel.eval("dR_quadDrawTool")
                self.context = cmds.currentCtx()
                if self.context == "selectSuperContext":
                    raise RuntimeError("Maya не открыла Quad Draw.")
        except Exception:
            self.stop()
            om.MGlobal.setActiveSelectionList(previous_selection)
            raise

    def stop(self):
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


class Panel(QtWidgets.QGroupBox):
    def __init__(self, toolbox):
        super().__init__("Retop", toolbox)
        self.toolbox = toolbox
        self.session = Session()
        layout = QtWidgets.QGridLayout(self)
        self.labels = {}
        for row, role in enumerate(("HP", "LP")):
            button = QtWidgets.QPushButton("Set " + role, self)
            button.clicked.connect(lambda checked=False, role=role: self.run(self.bind, role))
            label = QtWidgets.QLabel("—" if role == "HP" else "Новая сетка", self)
            label.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
            layout.addWidget(button, row, 0)
            layout.addWidget(label, row, 1)
            self.labels[role] = label
        self.guide = QtWidgets.QLabel("Назначьте HP и запустите Quad Draw.", self)
        self.guide.setWordWrap(True)
        for index, (label, guide) in enumerate(GUIDES.items()):
            button = QtWidgets.QPushButton(label, self)
            button.setToolTip(guide)
            button.clicked.connect(lambda checked=False, guide=guide: self.run(self.activate, guide))
            layout.addWidget(button, 2 + index // 2, index % 2)
        self.new_mesh = QtWidgets.QPushButton("Новая LP", self)
        self.new_mesh.clicked.connect(lambda: self.run(self.clear_target))
        layout.addWidget(self.new_mesh, 4, 0)
        start = QtWidgets.QPushButton("Quad Draw", self)
        start.setProperty("primary", True)
        start.clicked.connect(lambda: self.run(self.activate, GUIDES["Узлы"]))
        layout.addWidget(start, 4, 1)
        layout.addWidget(self.guide, 5, 0, 1, 2)

    def run(self, callback, *args):
        try:
            callback(*args)
        except (RuntimeError, ValueError) as error:
            self.guide.setText(str(error))
            cmds.warning(str(error))

    def bind(self, role):
        meshes = selected_meshes()
        if role == "LP" and len(meshes) != 1:
            raise ValueError("Выберите один меш LP.")
        reference = meshes if role == "HP" else self.session.references
        target = meshes[0] if role == "LP" else self.session.target
        if target is not None and any(path.node() == target.node() for path in reference):
            raise ValueError("Назначьте разные меши для HP и LP.")
        self.session.stop()
        self.session.references, self.session.target = reference, target
        names = [path.partialPathName() for path in meshes]
        self.labels[role].setText(names[0] if len(names) == 1 else f"Мешей: {len(names)}")
        self.labels[role].setToolTip("\n".join(names))

    def clear_target(self):
        self.session.stop()
        self.session.target = None
        self.labels["LP"].setText("Новая сетка")
        self.labels["LP"].setToolTip("")

    def activate(self, guide):
        self.session.start()
        self.guide.setText(guide)


def toggle(toolbox):
    if getattr(toolbox, "_retop_panel", None) is not None:
        close(toolbox)
        return
    toolbox._prepare_tool(KIND)
    panel = toolbox._retop_panel = Panel(toolbox)
    toolbox.layout().addWidget(panel, toolbox._panel_row, 0, 1, 2)
    panel.show()
    toolbox.retop_button.setChecked(True)
    toolbox._sync_panel_separator()
    toolbox.resize(toolbox.size().expandedTo(toolbox.sizeHint()))


def close(toolbox):
    panel = getattr(toolbox, "_retop_panel", None)
    if panel is None:
        return
    toolbox._retop_panel = None
    try:
        panel.session.stop()
    finally:
        panel.hide()
        toolbox.layout().removeWidget(panel)
        panel.deleteLater()
        toolbox.retop_button.setChecked(False)
        if toolbox._active_tool == KIND:
            toolbox._active_tool = None
        toolbox._sync_panel_separator()
