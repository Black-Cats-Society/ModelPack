"""LP Maker panel for the current High selection."""
from PySide6 import QtCore, QtWidgets

from maya import cmds

from model_pack_nonplanar_hp import selected_meshes
from model_pack_theme import show_cursor_panel
import model_pack_lp_core as core


TOOL_KIND = "lp_maker"


class Panel(QtWidgets.QGroupBox):
    def __init__(self, toolbox):
        super().__init__("LP Maker", toolbox)
        self.setObjectName("modelPackLPMaker")
        self._progress_open = False

        layout = QtWidgets.QVBoxLayout(self)
        self.status = QtWidgets.QLabel("Выделите High-меши для создания Low.", self)
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        layout.addWidget(self.status)

        self.apply_button = QtWidgets.QPushButton("Создать Low", self)
        self.apply_button.setProperty("primary", True)
        self.apply_button.setToolTip("Построить Low и сшить стыкующиеся оболочки. Ctrl+Z — отменить.")
        self.apply_button.clicked.connect(self.run)
        self._model_pack_apply = self.apply_button
        layout.addWidget(self.apply_button)

    def run(self):
        try:
            self.make_lp()
        except (RuntimeError, ValueError) as error:
            cmds.warning(str(error))
            self.status.setText(str(error))

    def progress(self, label, fraction):
        if not self._progress_open:
            self._progress_open = bool(cmds.progressWindow(
                title="LP Maker", progress=0, status=label, isInterruptable=True))
        if self._progress_open:
            if cmds.progressWindow(query=True, isCancelled=True):
                raise RuntimeError("LP Maker отменён.")
            cmds.progressWindow(edit=True, progress=int(fraction * 100), status=label)

    def make_lp(self):
        paths = selected_meshes()
        if not cmds.undoInfo(query=True, state=True):
            raise ValueError("Для отмены включите Undo в настройках Maya.")

        self.apply_button.setEnabled(False)
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        cmds.undoInfo(openChunk=True, chunkName="LP Maker")
        try:
            result = core.make_lp([path.fullPathName() for path in paths], progress=self.progress)
            cmds.select(result["name"], replace=True)
        finally:
            try:
                if self._progress_open:
                    cmds.progressWindow(endProgress=True)
            finally:
                self._progress_open = False
                cmds.undoInfo(closeChunk=True)
                QtWidgets.QApplication.restoreOverrideCursor()
                self.apply_button.setEnabled(True)

        topology = result["topology"]
        status = (f"High → Low   {result['hp_tris']} → {topology['triangles']} треугольников\n"
                  f"{topology['vertices']} вершин · {topology['faces']} граней "
                  f"({topology['quads']} quad, {topology['tri_faces']} tri)")
        if result["mode"] == "reference":
            status = "По эталону Example_01\n" + status
        if result["shells"] is not None:
            before, after = result["shells"]
            status += f"\nОболочки   {before} → {after}"
        if result["join_warning"]:
            status += f"\nСшивка пропущена. {result['join_warning']}"
        self.status.setText(status)
        return result

def toggle(toolbox):
    if getattr(toolbox, "_lp_maker_panel", None) is not None:
        close(toolbox)
        return
    toolbox._prepare_tool(TOOL_KIND)
    panel = Panel(toolbox)
    panel._model_pack_cancel = lambda: close(toolbox)
    toolbox._lp_maker_panel = panel
    show_cursor_panel(toolbox, panel, "LP Maker")
    toolbox.lp_maker_button.setChecked(True)
    toolbox.layout().activate()
    toolbox.resize(toolbox.width(), toolbox.sizeHint().height())


def close(toolbox):
    panel = getattr(toolbox, "_lp_maker_panel", None)
    if panel is None:
        return
    toolbox._lp_maker_panel = None
    panel.hide()
    toolbox.layout().removeWidget(panel)
    panel.deleteLater()
    toolbox.lp_maker_button.setChecked(False)
    if toolbox._active_tool == TOOL_KIND:
        toolbox._active_tool = None
    toolbox.layout().activate()
    toolbox.resize(toolbox.width(), toolbox.sizeHint().height())

