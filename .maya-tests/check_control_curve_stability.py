"""Exercise two persistent Control Curves with Blend and zero influence."""
import sys
from pathlib import Path
from unittest.mock import patch

from PySide6 import QtCore, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone

maya.standalone.initialize(name="python")
from maya import cmds

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ModelPack_ReCurve"))
import model_pack_recurve as host
import tube_resection
from model_pack_control_editor import CURVE_TYPE_OPTION
from maya.api import OpenMaya as om


def run(normal_locks, linear=False):
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True)
    cmds.optionVar(intValue=(CURVE_TYPE_OPTION, int(linear)))
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    try:
        mesh = cmds.polyPlane(width=8, height=4, subdivisionsX=8, subdivisionsY=4)[0]
        if normal_locks:
            cmds.polyNormalPerVertex(mesh + ".vtx[0:44]", freezeNormal=True)
        fn = host.ENGINE.mesh(mesh)
        original = fn.getPoints()
        edges = [i for i in range(fn.numEdges)
                 if any(all(abs(original[v].z - z) < 1e-6
                            for v in fn.getEdgeVertices(i)) for z in (-1, 1))]
        cmds.select([f"{mesh}.e[{i}]" for i in edges])
        with patch.object(host, "resolve_view", return_value=view):
            window.control_curve_button.click()
            host.ENGINE.run_idle()
            app.processEvents()
        editor = window._control_curve_editor
        assert editor is not None and editor.curves.count() == 2
        assert editor.curve_type.currentIndex() == int(linear)
        for i in range(2):
            shape = editor.curves.item(i).data(QtCore.Qt.UserRole)[2]
            curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
            assert (curve.degree, curve.numCVs) == ((1, 2) if linear else (3, 4))
        minimum = 2 if linear else 3
        assert editor.cv_count.minimum() == minimum
        editor.cv_count.setValue(5)
        app.processEvents()
        editor.cv_count.setValue(minimum)
        app.processEvents()
        shape = editor.active[2]
        curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        assert (curve.degree, curve.numCVs) == ((1, 2) if linear else (2, 3)), (
            curve.degree, curve.numCVs, editor.cv_count.value())
        editor.soft_mode.setCurrentIndex(1)
        editor.soft_radius.setValue(2.09)
        editor.distance.setValue(0)
        editor.profile.setCurrentIndex(0)
        editor.align.setChecked(False)
        editor.blend.setChecked(True)
        print("Configured two curves, locked normals:", normal_locks, flush=True)
        curves = [editor.curves.item(i).data(QtCore.Qt.UserRole)[2] for i in range(2)]
        for i in range(8):
            curve = curves[i % 2]
            cmds.move(0, .2, 0, curve + ".cv[1]", relative=True, objectSpace=True)
            fn = host.ENGINE.mesh(mesh)
            points = fn.getPoints()
            assert max((a - b).length() for a, b in zip(original, points)) > .01
        if normal_locks:
            corner = list(fn.getPolygonVertices(0)).index(0)
            assert fn.isNormalLocked(fn.getFaceNormalIds(0)[corner])
        for blend in (False, True):
            editor.blend.setChecked(blend)
            for mode, field, value in ((0, editor.distance, 1.5),
                                       (1, editor.edges, 2),
                                       (2, editor.percent, 100)):
                editor.mode.setCurrentIndex(mode)
                field.setValue(value)
                points = host.ENGINE.mesh(mesh).getPoints()
                assert max((a - b).length() for a, b in zip(original, points)) > .01
            before_rebuild = host.ENGINE.mesh(mesh).getPoints()
            for count in (7, minimum, 5):
                editor.cv_count.setValue(count)
                app.processEvents()
                after_rebuild = host.ENGINE.mesh(mesh).getPoints()
                assert max((a - b).length() for a, b in zip(before_rebuild, after_rebuild)) < 2e-5
            cmds.move(0, .15, 0, editor.active[2] + '.cv[1]', relative=True, objectSpace=True)
            edited = host.ENGINE.mesh(mesh).getPoints()
            assert max((a - b).length() for a, b in zip(before_rebuild, edited)) > .01
        editor.align.setChecked(True)
        aligned = host.ENGINE.mesh(mesh).getPoints()
        editor.cv_count.setValue(minimum)
        app.processEvents()
        rebuilt = host.ENGINE.mesh(mesh).getPoints()
        assert max((a - b).length() for a, b in zip(aligned, rebuilt)) > 1e-4
        editor.finish(False)
        restored = host.ENGINE.mesh(mesh).getPoints()
        assert max((a - b).length() for a, b in zip(original, restored)) < 2e-5
        print("PASS two-curve deformation and cancellation", flush=True)
    finally:
        window.close()
        view.close()
        app.processEvents()


def check_closed_curve():
    cmds.file(new=True, force=True)
    cmds.optionVar(intValue=(CURVE_TYPE_OPTION, 1))
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    try:
        mesh = cmds.polyPlane(subdivisionsX=1, subdivisionsY=1)[0]
        cmds.select(mesh + ".e[0:3]")
        with patch.object(host, "resolve_view", return_value=view):
            window.control_curve_button.click()
            host.ENGINE.run_idle()
            app.processEvents()
        editor = window._control_curve_editor
        assert editor is not None and editor.curves.count() == 1
        shape = editor.active[2]
        curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        assert (curve.form, curve.degree, curve.numCVs - curve.degree) == (curve.kPeriodic, 1, 3)
        assert editor.cv_count.minimum() == 3
        editor.finish(False)
    finally:
        window.close()
        view.close()
        app.processEvents()


def check_apply_choices():
    cmds.file(new=True, force=True)
    cmds.optionVar(intValue=(CURVE_TYPE_OPTION, 0))
    mesh = cmds.polyPlane(width=8, height=4, subdivisionsX=8, subdivisionsY=4)[0]
    fn = host.ENGINE.mesh(mesh)
    original = fn.getPoints()
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    saved = None
    try:
        for z, button_name in ((-1, 'Apply and Save Curves'), (1, 'Apply')):
            edges = [i for i in range(fn.numEdges)
                     if all(abs(original[v].z - z) < 1e-6 for v in fn.getEdgeVertices(i))]
            cmds.select([f'{mesh}.e[{i}]' for i in edges])
            with patch.object(host, 'resolve_view', return_value=view):
                window.control_curve_button.click()
                host.ENGINE.run_idle()
                app.processEvents()
            editor = window._control_curve_editor
            node, _, curve = editor.curves.item(editor.curves.count() - 1).data(QtCore.Qt.UserRole)
            cmds.move(0, .5, 0, curve + '.cv[1]', relative=True, objectSpace=True)
            expected = host.ENGINE.mesh(mesh).getPoints()
            button = next(b for b in editor.findChildren(QtWidgets.QPushButton)
                          if b.text() == button_name)
            button.click()
            assert window._control_curve_editor is None, editor.status.text()
            actual = host.ENGINE.mesh(mesh).getPoints()
            assert max((a - b).length() for a, b in zip(actual, expected)) < 2e-5
            if saved is None:
                assert cmds.objExists(curve) and node in cmds.listHistory(mesh)
                saved = curve
            else:
                assert not cmds.objExists(curve) and not cmds.objExists(node)
                assert cmds.objExists(saved)
                cmds.undo()
                assert not cmds.objExists(curve) and cmds.objExists(saved)
                cmds.redo()
                redone = host.ENGINE.mesh(mesh).getPoints()
                assert max((a - b).length() for a, b in zip(actual, redone)) < 2e-5
                cmds.move(0, .4, 0, saved + '.cv[1]', relative=True, objectSpace=True)
                edited = host.ENGINE.mesh(mesh).getPoints()
                assert max((a - b).length() for a, b in zip(actual, edited)) > .01
        print('PASS Apply seals new curves and keeps existing curves editable', flush=True)
    finally:
        window.close()
        view.close()
        app.processEvents()


try:
    run(False)
    run(True)
    run(True, linear=True)
    check_closed_curve()
    check_apply_choices()
finally:
    maya.standalone.uninitialize()
