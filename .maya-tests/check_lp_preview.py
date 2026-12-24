"""Run with isolated mayapy, never inside an artist's Maya session."""
from pathlib import Path
import os
import sys
import tempfile
import numpy as np
from PySide6 import QtCore, QtWidgets
from maya import standalone

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
sys.path.insert(0, os.environ.get("LP_ROOT", str(Path(__file__).resolve().parents[1]/"ModelPack")))
import model_pack_lp_core as core
from model_pack_lp_maker import Panel


def wait(ms):
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(ms, loop.quit)
    loop.exec()


def snapshot(node):
    fn = om.MFnMesh(core.dag_path(node))
    return [np.array(x) for x in (fn.getPoints(), *fn.getVertices(), fn.getNormals(),
                                  *fn.getNormalIds(), [fn.isEdgeSmooth(i) for i in range(fn.numEdges)])]


def same(a,b):
    for x,y in zip(a,b):
        np.testing.assert_array_equal(x,y)


def preview():
    assert panel._preview_node is not None, panel.status.text()
    return panel._node_path(panel._preview_node)


def clean():
    assert not panel._preview_node and not panel._pending_shading
    assert cmds.getAttr(shape+".visibility")
    assert cmds.undoInfo(q=True,state=True)


panel = Panel(None)
try:
    node = cmds.polySphere(sx=24,sy=16,ch=False)[0]
    shape = core.dag_path(node).fullPathName()
    original = snapshot(node)
    panel.preview.setChecked(True)
    panel.duplicate.setChecked(True)
    panel.loop_first.setChecked(True)
    panel.triangulate.setChecked(False)
    cmds.select(node,r=True)
    panel.show()
    panel.activate_preview()
    calls = []
    real = core.make_preview
    def counted(*args,**kwargs):
        calls.append(kwargs["strictness"])
        return real(*args,**kwargs)
    core.make_preview = counted
    import threading
    worker = core.run_preview_work
    entered, release = threading.Event(), threading.Event()
    cancelled = []
    def held(work, stop):
        assert threading.current_thread() != threading.main_thread()
        entered.set()
        release.wait(3)
        cancelled.append(stop.is_set())
        return worker(work, stop)
    core.run_preview_work = held
    try:
        panel.strictness.setValue(2)
        panel.request_preview()
        assert entered.wait(1)
        panel.strictness.setValue(3)
        assert panel._work is None
    finally:
        release.set()
        core.run_preview_work = worker
    for value in (1,3,7,9,6):
        panel.strictness.setValue(value)
    wait(800)
    assert cancelled == [True], cancelled
    assert calls == [6], calls
    first = snapshot(preview())
    assert not panel._pending_shading and not cmds.getAttr(shape+".visibility")
    assert cmds.ls(sl=True) == [node]
    panel.strictness.setValue(1)
    wait(800)
    second = snapshot(preview())
    assert len(second[0]) < len(first[0])
    assert len(cmds.ls(type="mesh",ni=True)) == 2
    panel.preview.setChecked(False)
    clean()
    same(original,snapshot(node))
    panel.preview.setChecked(True)
    panel.refresh_preview()
    with tempfile.TemporaryDirectory() as folder:
        cmds.file(rename=str(Path(folder)/"test.ma"))
        cmds.file(save=True, type="mayaAscii", force=True)
        clean()
        assert "LP_Preview" not in (Path(folder)/"test.ma").read_text(errors="ignore")
    cmds.select(node,r=True)
    panel.refresh_preview()
    preview()
    result = panel.make_lp()
    clean()
    same(second, snapshot(result["mesh"]))
    cmds.undo()
    wait(350)
    assert len(cmds.ls(type="mesh",ni=True)) == 1
    same(original,snapshot(node))
    cmds.redo()
    wait(350)
    same(second, snapshot(result["mesh"]))
    assert len(cmds.ls(type="mesh",ni=True)) == 2
    # The new Low is not previewed as a High until another mesh was selected.
    def previews(*items):
        cmds.select(items,r=True) if items else cmds.select(clear=True)
        panel._preview_selection_changed()  # Maya sends the event on idle, not in batch
        return panel._preview_timer.isActive()
    low = result["mesh"]
    cmds.polyDelEdge(low+".e[20]",cv=True)
    assert not previews(low) and not previews() and not previews(low+".e[5]")
    panel.loop_first.toggled.emit(True)
    assert not panel._preview_timer.isActive()
    assert previews(node) and previews(low)
    panel.make_lp()
    low = cmds.ls(sl=True,long=True)[0]
    assert not previews(low)
    panel.preview.setChecked(False)
    assert not previews(node)
    panel.preview.setChecked(True)
    assert previews(low)
    cmds.undo()
    panel.duplicate.setChecked(False)
    cmds.select(node,r=True)
    panel.make_lp()
    assert not previews(node)
    cmds.undo()
    cmds.undo()
    assert previews(node), "the restored High is previewed again"
    panel.duplicate.setChecked(True)
    panel.clear_preview()
    same(original,snapshot(node))
    # A copy made while the preview hides the High must be visible.
    cmds.select(node,r=True)
    panel.refresh_preview()
    preview()
    copy = core.dag_path(cmds.duplicate(node,rr=True)[0]).fullPathName()
    assert cmds.getAttr(copy+".visibility"), "the copy of a previewed High is hidden"
    clean()
    same(original,snapshot(copy))
    assert panel._preview_timer.isActive(), "the preview returns after duplicating"
    cmds.undo()
    assert not cmds.objExists(copy) and cmds.getAttr(shape+".visibility")
    cmds.select(node,r=True)
    panel.triangulate.setChecked(True)
    panel.refresh_preview()
    preview()
    panel.clear_preview()
    panel.triangulate.setChecked(False)
    cube = cmds.polyCube(sx=4,sy=4,sz=4,ch=False)[0]
    cmds.move(4,0,0,cube)
    cube_before = snapshot(cube)
    cmds.select([node,cube],r=True)
    panel.refresh_preview()
    preview()
    panel.clear_preview()
    clean()
    cmds.select(cube+".f[0:15]",r=True)
    panel.refresh_preview()
    preview()
    panel.clear_preview()
    same(cube_before,snapshot(cube))
    cmds.select(cube+".f[0]",r=True)
    panel.refresh_preview()
    assert panel._preview_node is None
    cmds.select(node,r=True)
    cmds.setAttr(shape+".visibility",lock=True)
    panel.refresh_preview()
    clean()
    cmds.setAttr(shape+".visibility",lock=False)
    panel.strictness.setSliderDown(True)
    panel.strictness.setValue(3)
    wait(400)
    assert calls[-1] == 3
    panel.strictness.setValue(8)
    panel.strictness.setSliderDown(False)
    wait(600)
    assert calls[-1] == 8
    preview()
    panel.hide()
    clean()
    panel.show()
    panel.refresh_preview()
    preview()
    panel.shutdown_preview()
    wait(350)
    clean()
    assert not panel._preview_callbacks
    if len(sys.argv)>1:
        cmds.file(Path(sys.argv[1]).resolve().as_posix(), open=True, force=True,
                  prompt=False, executeScriptNodes=False, loadReferenceDepth="none", ignoreVersion=True)
        high = max(cmds.ls(type="mesh", ni=True, long=True),key=lambda x: cmds.polyEvaluate(x,v=True))
        cmds.select(high,r=True)
        panel.strictness.setValue(5)
        panel.activate_preview()
        panel.refresh_preview()
        panel._finish_preview_shading()
        shown = snapshot(preview())
        assert cmds.polyEvaluate(preview(),triangle=True) == 2516
        applied = panel.make_lp()
        same(shown,snapshot(applied["mesh"]))
        assert cmds.getAttr(high+".visibility")
        print("LOFT_PREVIEW_OK",flush=True)
    print("LP_PREVIEW_UI_OK",flush=True)
finally:
    panel.shutdown_preview()
    panel.close()
    standalone.uninitialize()
