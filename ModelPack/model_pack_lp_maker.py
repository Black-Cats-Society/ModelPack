"""LP Maker panel for the current High selection."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from PySide6 import QtCore, QtWidgets

from maya import cmds
from maya.api import OpenMaya as om

from model_pack_nonplanar_hp import selected_meshes
from model_pack_theme import show_cursor_panel
import model_pack_lp_core as core
import model_pack_lp_points as lp_points


TOOL_KIND = "lp_maker"
STRICTNESS = "ModelPack_LPStrictness"
TRIANGULATE = "ModelPack_LPTriangulate"
DUPLICATE = "ModelPack_LPDuplicate"
PREVIEW = "ModelPack_LPPreview"

# importlib.reload keeps the module dictionary. Release the live preview before
# replacing its implementation and callbacks.
_previous_preview = globals().get("_ACTIVE_PREVIEW")
if _previous_preview is not None:
    _previous_preview.shutdown_preview()
del _previous_preview
_ACTIVE_PREVIEW = None


@contextmanager
def _without_undo():
    enabled = cmds.undoInfo(query=True, state=True)
    if enabled:
        cmds.undoInfo(stateWithoutFlush=False)
    try:
        yield
    finally:
        if enabled:
            cmds.undoInfo(stateWithoutFlush=True)


_ISOLATION_SETS = {}


def _isolated_views(shapes):
    """Capture source membership before replacing a High or deleting its shape."""
    ancestors = set()
    for path in shapes:
        while path:
            ancestors.add(path)
            path = path.rpartition("|")[0]
    views = {}
    if cmds.about(batch=True):
        return views
    for panel in cmds.getPanel(type="modelPanel") or []:
        if not cmds.isolateSelect(panel, query=True, state=True):
            _ISOLATION_SETS.pop(panel, None)
            continue
        group = cmds.isolateSelect(panel, query=True, viewObjects=True)
        if group:
            _ISOLATION_SETS[panel] = (group, cmds.ls(group, uuid=True))
        else:
            # Maya 2027 can return an empty viewObjects after Redo even though
            # the original view set still exists. Do not guess its name.
            group, identity = _ISOLATION_SETS.get(panel, (None, None))
            if not group or cmds.ls(group, uuid=True) != identity:
                continue
        members = cmds.sets(group, query=True) or []
        nodes = set(cmds.ls(members, objectsOnly=True, long=True) or []) if members else set()
        if ancestors.intersection(nodes):
            views[panel] = group, nodes
    return views


def _include_low(views, name, *, temporary=False):
    for panel, (group, nodes) in views.items():
        if name in nodes or not cmds.objExists(group):
            continue
        if temporary:
            with _without_undo():
                cmds.sets(name, addElement=group)
                cmds.isolateSelect(panel, update=True)
        else:
            # Keep the new membership in the same Undo chunk as the final mesh.
            cmds.sets(name, addElement=group)


class Panel(QtWidgets.QGroupBox):
    def __init__(self, toolbox):
        super().__init__("LP Maker", toolbox)
        self.setObjectName("modelPackLPMaker")
        self._progress_open = False
        self._preview_active = False
        self._preview_busy = False
        self._preview_node = None
        self._hidden_sources = []
        self._finished_low = None
        self._pending_shading = None
        self._preview_callbacks = []
        self._preview_timer = QtCore.QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(85)
        self._preview_timer.timeout.connect(self.request_preview)
        self._executor = None
        self._work = None
        self._poll_timer = QtCore.QTimer(self)
        self._poll_timer.setInterval(10)
        self._poll_timer.timeout.connect(self._collect_preview)
        self._isolate_timer = QtCore.QTimer(self)
        self._isolate_timer.setInterval(300)
        self._isolate_timer.timeout.connect(self._sync_isolation)
        self._shade_timer = QtCore.QTimer(self)
        self._shade_timer.setSingleShot(True)
        self._shade_timer.setInterval(220)
        self._shade_timer.timeout.connect(self._advance_shading)
        self._shade_steps = None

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

        self.preview = self._option("Предпросмотр", PREVIEW, True,
            "Обновляет Low при изменении строгости. Создать Low записывает готовый результат в сцену.")
        layout.addWidget(self.preview)
        self.preview.toggled.connect(self._preview_toggled)
        self.strictness.valueChanged.connect(self._schedule_preview)
        self.strictness.sliderReleased.connect(self._schedule_preview)
        self.loop_first.toggled.connect(self._schedule_preview)
        self.triangulate.toggled.connect(self._schedule_preview)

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

    def activate_preview(self):
        """Enable the live scene lifecycle when the tool is opened."""
        global _ACTIVE_PREVIEW
        if self._preview_active:
            return
        if _ACTIVE_PREVIEW is not None and _ACTIVE_PREVIEW is not self:
            _ACTIVE_PREVIEW.shutdown_preview()
        _ACTIVE_PREVIEW = self
        self._preview_active = True
        self._preview_callbacks.append(
            om.MEventMessage.addEventCallback("SelectionChanged", self._preview_selection_changed))
        for event in ("Undo", "Redo"):
            self._preview_callbacks.append(
                om.MEventMessage.addEventCallback(event, self._preview_history_changed))
        for event in (om.MSceneMessage.kBeforeSave, om.MSceneMessage.kBeforeNew,
                      om.MSceneMessage.kBeforeOpen, om.MSceneMessage.kMayaExiting):
            self._preview_callbacks.append(
                om.MSceneMessage.addCallback(event, self._preview_scene_changed))
        # The High is hidden under its preview; a copy would stay hidden for good.
        self._preview_callbacks.append(
            om.MModelMessage.addBeforeDuplicateCallback(self._preview_selection_changed))
        self._schedule_preview()

    def shutdown_preview(self):
        global _ACTIVE_PREVIEW
        self._preview_active = False
        self.clear_preview()
        if self._executor is not None:
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = None
        for callback in self._preview_callbacks:
            om.MMessage.removeCallback(callback)
        self._preview_callbacks.clear()
        if _ACTIVE_PREVIEW is self:
            _ACTIVE_PREVIEW = None

    def _preview_scene_changed(self, *_):
        self.clear_preview()

    def _preview_history_changed(self, *_):
        if not self._preview_busy:
            self.clear_preview()

    def _preview_selection_changed(self, *_):
        if not self._preview_busy:
            self.clear_preview()
            self._schedule_preview()

    def _preview_toggled(self, on):
        if on:
            self._schedule_preview()
        else:
            self.clear_preview()

    def _on_finished_low(self):
        """The Low just made is not a High for the preview until another mesh is selected."""
        low = self._finished_low and self._node_path(self._finished_low)
        if not low:
            return False  # none yet, or undone: Redo brings the same shape back
        try:
            others = {path.fullPathName() for path in selected_meshes()} - {low}
        except ValueError:
            return True
        # Undo and Redo step through old selections while the Low still exists.
        if others and not (om.MGlobal.isUndoing() or om.MGlobal.isRedoing()):
            self._finished_low = None
        return not others

    def _schedule_preview(self, *_):
        self._cancel_work()
        self._shade_steps = None
        self._shade_timer.stop()
        finished = self._on_finished_low()  # also notes another mesh while the preview is off
        if self._preview_active and self.preview.isChecked() and not self._preview_busy and not finished:
            if not self.strictness.isSliderDown() or not self._preview_timer.isActive():
                self._preview_timer.start()

    def _cancel_work(self):
        self._poll_timer.stop()
        if self._work is not None:
            future, stop, *_ = self._work
            self._work = None
            stop.set()
            future.cancel()

    def request_preview(self):
        """Snapshot on the UI thread, leaving the last Low visible during calculation."""
        self._preview_timer.stop()
        self._cancel_work()
        if not self._preview_active or not self.preview.isChecked() or self._preview_busy:
            return
        try:
            selection = tuple(cmds.ls(selection=True, long=True) or ())
            if not selection or core.region_faces(list(selection)):
                return self.refresh_preview()
            highs = [path.fullPathName() for path in selected_meshes()]
            prepared = core.prepare_preview_work(highs, self.strictness.value(),
                                                 self.loop_first.isChecked())
            if prepared is None:
                return self.refresh_preview()
            token, work = prepared
            if token is None:
                return self.refresh_preview(prepared=work)
            if self._executor is None:
                self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="LPPreview")
            stop = Event()
            # Only numeric data crosses this boundary. No future callback touches Qt.
            future = self._executor.submit(core.run_preview_work, work, stop)
            self._work = future, stop, selection, token
            self._poll_timer.start()
            self.status.setText("Расчёт предпросмотра…")
        except (RuntimeError, ValueError) as error:
            self.clear_preview()
            self.status.setText(str(error))

    def _collect_preview(self):
        if self._work is None or not self._work[0].done():
            return
        future, stop, selection, token = self._work
        self._work = None
        self._poll_timer.stop()
        if stop.is_set() or not self._preview_active or not self.preview.isChecked():
            return
        if tuple(cmds.ls(selection=True, long=True) or ()) != selection:
            self.clear_preview()
            self._schedule_preview()
            return
        try:
            prepared = core.adopt_preview_work(token, future.result())
            if not prepared:
                self._schedule_preview()
                return
        except Exception as error:
            self.clear_preview()
            self.status.setText(f"Ошибка предпросмотра: {error}")
            return
        self.refresh_preview(prepared=prepared)

    @staticmethod
    def _node_path(handle):
        if handle.isAlive() and handle.isValid():
            return om.MDagPath.getAPathTo(handle.object()).fullPathName()
        return None

    def _sync_isolation(self):
        # Ctrl+1 can change viewport filters without changing the selection.
        if self._preview_busy or self._preview_node is None:
            return
        name = self._node_path(self._preview_node)
        if not name:
            self.clear_preview()
            return
        highs = [self._node_path(handle) for handle in self._hidden_sources]
        _include_low(_isolated_views(highs), name, temporary=True)

    def clear_preview(self):
        self._cancel_work()
        self._shade_steps = None
        self._isolate_timer.stop()
        self._preview_timer.stop()
        self._shade_timer.stop()
        self._pending_shading = None
        if self._preview_node is None and not self._hidden_sources:
            return
        was_busy = self._preview_busy
        self._preview_busy = True
        try:
            with _without_undo():
                if self._preview_node is not None:
                    name = self._node_path(self._preview_node)
                    if name:
                        cmds.delete(name)
                    self._preview_node = None
                for handle in self._hidden_sources:
                    name = self._node_path(handle)
                    if name:
                        plug = name + ".visibility"
                        if cmds.getAttr(plug, settable=True) and not cmds.getAttr(plug):
                            cmds.setAttr(plug, True)
                self._hidden_sources.clear()
        finally:
            self._preview_busy = was_busy

    def _advance_shading(self):
        if not self._pending_shading or self._preview_node is None:
            return
        highs, result = self._pending_shading
        self._preview_busy = True
        selection = om.MGlobal.getActiveSelectionList()
        try:
            with _without_undo():
                if (not self._node_path(self._preview_node) or not cmds.objExists(result["mesh"])
                        or not cmds.objExists(highs[0])):
                    self.clear_preview()
                    return
                if self._shade_steps is None:
                    high = core.dag_path(highs[0])
                    geometry = core._source_geometry(high)
                    self._shade_steps = core.lp_shading.shading_steps(high, core.dag_path(result["mesh"]))
                    # The cache session and undo suppression never span a Qt event.
                    with core.lp_shading.shading_session(high):
                        core.lp_shading.set_source_signature(high, geometry.signature, geometry.surface[0])
                        next(self._shade_steps)
                else:
                    next(self._shade_steps)
                self._shade_timer.start(1)
        except StopIteration:
            with _without_undo():
                om.MGlobal.setActiveSelectionList(selection)
            result["pending_shading"] = False
            self._pending_shading = self._shade_steps = None
        except (RuntimeError, ValueError):
            self.clear_preview()
        finally:
            self._preview_busy = False

    def _finish_preview_shading(self):
        self._shade_timer.stop()
        self._shade_steps = None
        pending = self._pending_shading
        self._pending_shading = None
        if not pending or self._preview_node is None:
            return
        highs, result = pending
        self._preview_busy = True
        try:
            with _without_undo():
                core.shade_preview(highs, result)
        except (RuntimeError, ValueError):
            self.clear_preview()
        finally:
            self._preview_busy = False

    def refresh_preview(self, prepared=None):
        """Build the latest requested preview without opening an Undo chunk."""
        self._preview_timer.stop()
        if not self._preview_active or not self.preview.isChecked() or self._preview_busy:
            return
        self._preview_busy = True
        selection = om.MGlobal.getActiveSelectionList()
        try:
            self.clear_preview()
            with _without_undo():
                region = core.region_faces(cmds.ls(selection=True))
                paths = [core.dag_path(region[0])] if region else selected_meshes()
                highs = [path.fullPathName() for path in paths]
                views = _isolated_views(highs)
                if not highs:
                    self.status.setText("Выделите High-меши для создания Low.")
                    return
                for path in paths:
                    plug = path.fullPathName() + ".visibility"
                    if (path.isInstanced() or not path.isVisible() or
                            not cmds.getAttr(plug, settable=True) or
                            cmds.listConnections(plug, source=True, destination=False)):
                        self.status.setText("Предпросмотр недоступен для скрытого, "
                                            "инстансированного меша или управляемой видимости.")
                        return
                if region:
                    result = core.clean_region(*region, strictness=self.strictness.value(),
                                               triangulate=self.triangulate.isChecked(), in_place=False)
                else:
                    result = core.make_preview(highs, prepared=prepared, strictness=self.strictness.value(),
                                               loop_first=self.loop_first.isChecked())
                target = core.dag_path(result["name"])
                self._preview_node = om.MObjectHandle(target.transform())
                if not region and self.triangulate.isChecked():
                    if result.get("pending_shading"):
                        core.shade_preview(highs, result)
                        result["pending_shading"] = False
                    result = core.finish_low(highs, result, triangulate=True)
                cmds.rename(result["name"], "LP_Preview#")
                name = self._node_path(self._preview_node)
                result.update(name=name, mesh=core.dag_path(name).fullPathName())
                cmds.setAttr(name + ".overrideEnabled", True)
                cmds.setAttr(name + ".overrideDisplayType", 2)
                _include_low(views, name, temporary=True)
                for path in paths:
                    plug = path.fullPathName() + ".visibility"
                    if cmds.getAttr(plug, settable=True) and cmds.getAttr(plug):
                        cmds.setAttr(plug, False)
                        self._hidden_sources.append(om.MObjectHandle(path.node()))
                self._isolate_timer.start()
                if result.get("pending_shading"):
                    self._pending_shading = highs, result
                    self._shade_timer.start(220)
                topology = result["topology"]
                self.status.setText(f"Предпросмотр  ·  {topology['vertices']} вершин / "
                                    f"{topology['triangles']} треугольников")
        except (RuntimeError, ValueError) as error:
            self.clear_preview()
            self.status.setText(str(error))
        finally:
            try:
                with _without_undo():
                    om.MGlobal.setActiveSelectionList(selection)
            finally:
                self._preview_busy = False

    def hideEvent(self, event):
        if self._preview_active:
            self._resume_preview = True
            self.shutdown_preview()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if getattr(self, "_resume_preview", False):
            self._resume_preview = False
            self.activate_preview()

    def closeEvent(self, event):
        self.shutdown_preview()
        super().closeEvent(event)

    def progress(self, label, fraction):
        if not self._progress_open:
            self._progress_open = bool(cmds.progressWindow(
                title="LP Maker", progress=0, status=label, isInterruptable=True))
        if self._progress_open:
            if cmds.progressWindow(query=True, isCancelled=True):
                raise RuntimeError("LP Maker отменён.")
            cmds.progressWindow(edit=True, progress=int(fraction * 100), status=label)

    def make_lp(self):
        self.clear_preview()
        self._preview_busy = True
        try:
            return self._make_lp()
        finally:
            self._preview_busy = False

    def _make_lp(self):
        selection = cmds.ls(selection=True)
        region = core.region_faces(selection)
        paths = None if region else selected_meshes()
        views = _isolated_views([core.dag_path(region[0]).fullPathName()] if region else
                                [path.fullPathName() for path in paths])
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
            if views:
                _include_low(views, result["mesh"].rsplit("|", 1)[0])
            cmds.select(result["name"], replace=True)
            # The shape, not the transform: undoing a replaced High keeps the transform.
            self._finished_low = om.MObjectHandle(core.dag_path(result["mesh"]).node())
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
    panel.activate_preview()


def close(toolbox):
    panel = getattr(toolbox, "_lp_maker_panel", None)
    if panel is None:
        return
    panel.shutdown_preview()
    toolbox._lp_maker_panel = None
    panel.hide()
    toolbox.layout().removeWidget(panel)
    panel.deleteLater()
    toolbox.lp_maker_button.setChecked(False)
    if toolbox._active_tool == TOOL_KIND:
        toolbox._active_tool = None
    toolbox.layout().activate()
    toolbox.resize(toolbox.width(), toolbox.sizeHint().height())

