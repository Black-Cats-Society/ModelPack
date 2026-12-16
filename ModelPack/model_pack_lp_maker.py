"""LP Maker panel for the current High selection."""
from PySide6 import QtCore, QtWidgets

from maya import cmds

from model_pack_nonplanar_hp import selected_meshes
from model_pack_theme import show_cursor_panel
import model_pack_lp_core as core
import model_pack_lp_points as lp_points


TOOL_KIND = "lp_maker"
STRICTNESS = "ModelPack_LPStrictness"
TRIANGULATE = "ModelPack_LPTriangulate"
DUPLICATE = "ModelPack_LPDuplicate"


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

        saved = cmds.optionVar(query=STRICTNESS) if cmds.optionVar(exists=STRICTNESS) else None
        row = QtWidgets.QHBoxLayout()
        label = QtWidgets.QLabel("Строгость", self)
        self.strictness = QtWidgets.QSlider(QtCore.Qt.Horizontal, self)
        self.strictness.setRange(1, 10)
        self.strictness.setPageStep(1)
        self.strictness.setValue(saved if isinstance(saved, int) and 1 <= saved <= 10
                                 else lp_points.DEFAULT_STRICTNESS)
        value = QtWidgets.QLabel(str(self.strictness.value()), self)
        value.setMinimumWidth(value.fontMetrics().horizontalAdvance("10"))
        self.strictness.valueChanged.connect(lambda number: value.setText(str(number)))
        self.strictness.valueChanged.connect(
            lambda number: cmds.optionVar(intValue=(STRICTNESS, number)))
        hint = ("Сколько формы может унести удалённая точка High. Мягче — меньше полигонов, "
                "строже — сохраняются скругления и мелкие детали.")
        label.setToolTip(hint)
        self.strictness.setToolTip(hint)
        label.setBuddy(self.strictness)
        row.addWidget(label)
        row.addWidget(self.strictness, 1)
        row.addWidget(value)
        layout.addLayout(row)

        self.loop_first = self._option("Loop First", "ModelPack_LPLoopFirst", True,
            "Для целых мешей сначала упрощать ряды квадов. Если не подходит, использовать обычное упрощение.")
        layout.addWidget(self.loop_first)
        self.triangulate = self._option("Триангулировать n-гоны", TRIANGULATE, False,
                                        "И проблемные квады: вогнутые или с углом острее 10°. "
                                        "Непланарные и хорошие квады не меняются.")
        self.duplicate = self._option("Дублировать меш", DUPLICATE, True,
                                      "Выкл — Low заменяет выделенный High (Ctrl+Z — вернуть).")
        layout.addWidget(self.triangulate)
        layout.addWidget(self.duplicate)

        self.apply_button = QtWidgets.QPushButton("Создать Low", self)
        self.apply_button.setProperty("primary", True)
        self.apply_button.setToolTip("Построить Low и сшить стыкующиеся оболочки. С выделенными "
                                     "полигонами/рёбрами/вершинами — чистит только участок, "
                                     "его граница не меняется. Ctrl+Z — отменить.")
        self.apply_button.clicked.connect(self.run)
        self._model_pack_apply = self.apply_button
        layout.addWidget(self.apply_button)

    def _option(self, text, key, default, hint):
        box = QtWidgets.QCheckBox(text, self)
        box.setChecked(bool(cmds.optionVar(query=key)) if cmds.optionVar(exists=key) else default)
        box.setToolTip(hint)
        box.toggled.connect(lambda on: cmds.optionVar(intValue=(key, int(on))))
        return box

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
        selection = cmds.ls(selection=True)
        region = core.region_faces(selection)
        paths = None if region else selected_meshes()
        if not cmds.undoInfo(query=True, state=True):
            raise ValueError("Для отмены включите Undo в настройках Maya.")

        self.apply_button.setEnabled(False)
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        cmds.undoInfo(openChunk=True, chunkName="LP Maker")
        done = False
        try:
            # Never an empty chunk, so a failed run can always be undone as one step below.
            cmds.select(selection, replace=True)
            if region:
                result = core.clean_region(*region, strictness=self.strictness.value(),
                                           triangulate=self.triangulate.isChecked(),
                                           in_place=not self.duplicate.isChecked(),
                                           progress=self.progress)
            else:
                highs = [path.fullPathName() for path in paths]
                result = core.make_lp(highs, progress=self.progress, loop_first=self.loop_first.isChecked(),
                                      strictness=self.strictness.value())
                result = core.finish_low(highs, result, triangulate=self.triangulate.isChecked(),
                                         in_place=not self.duplicate.isChecked())
            cmds.select(result["name"], replace=True)
            done = True
        finally:
            try:
                if self._progress_open:
                    cmds.progressWindow(endProgress=True)
            finally:
                self._progress_open = False
                cmds.undoInfo(closeChunk=True)
                # A failed repeat must not leave a no-op step that swallows the next Ctrl+Z.
                if not done:
                    cmds.undo()
                QtWidgets.QApplication.restoreOverrideCursor()
                self.apply_button.setEnabled(True)

        topology = result["topology"]
        totals = (f"{topology['vertices']} вершин · {topology['faces']} граней "
                  f"({topology['quads']} quad, {topology['tri_faces']} tri)")
        if region:
            self.status.setText(f"Участок: {result['before']} → {result['after']} полигонов\n{totals}")
            return result
        status = (f"High → Low   {result['hp_tris']} → {topology['triangles']} треугольников\n"
                  + totals)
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

