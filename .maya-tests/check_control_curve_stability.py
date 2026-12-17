"""Exercise two persistent Control Curves with Blend and zero influence."""
import json
import math
import sys
from pathlib import Path
from unittest.mock import patch

from PySide6 import QtCore, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone

maya.standalone.initialize(name="python")
from maya import cmds

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ModelPack"))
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
            assert (curve.degree, curve.numCVs) == ((1, 2) if linear else (2, 3))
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


def check_selected_curves_influence():
    cmds.file(new=True, force=True)
    cmds.optionVar(intValue=(CURVE_TYPE_OPTION, 0))
    mesh = cmds.polyPlane(width=8, height=8, subdivisionsX=8, subdivisionsY=8)[0]
    fn = host.ENGINE.mesh(mesh)
    original = fn.getPoints()
    edges = [i for i in range(fn.numEdges)
             if any(all(abs(original[v].z - z) < 1e-6
                        for v in fn.getEdgeVertices(i)) for z in (-2, 2))]
    cmds.select([f'{mesh}.e[{i}]' for i in edges])
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    try:
        with patch.object(host, 'resolve_view', return_value=view):
            window.control_curve_button.click()
            host.ENGINE.run_idle()
            app.processEvents()
        editor = window._control_curve_editor
        guides = [editor.curves.item(i).data(QtCore.Qt.UserRole) for i in range(2)]
        for node, index, shape in guides:
            cmds.move(0, 2, 0, shape + '.cv[1]', relative=True, objectSpace=True)
        cmds.select([shape + '.cv[1]' for _, _, shape in guides])
        app.processEvents()
        assert len(editor.curves.selectedItems()) == 2
        neighbors = [next(i for i, point in enumerate(original) if point.x == 0 and point.z == z)
                     for z in (-1, 1)]

        def heights():
            points = host.ENGINE.mesh(mesh).getPoints()
            return [points[i].y for i in neighbors]

        assert max(map(abs, heights())) < 1e-6
        for mode, field, extent in ((0, editor.distance, 2.5), (1, editor.edges, 2),
                                    (2, editor.percent, 90)):
            editor.mode.setCurrentIndex(mode)
            field.setValue(extent)
            linear = heights()
            assert min(linear) > .1, (mode, linear, editor.status.text())
            editor.profile.setCurrentIndex(2)
            assert all(after - before > .05 for before, after in zip(linear, heights()))
            editor.profile.setCurrentIndex(0)
            field.setValue(0)
            assert max(map(abs, heights())) < 1e-6, (mode, heights())
        for node, index, _ in guides:
            settings = json.loads(cmds.getAttr(node + '.binding'))['guides'][str(index)]
            assert settings['influence']['percent'] == 0
        # Typing the displayed value can still change another selected curve.
        cmds.select(guides[1][2] + '.cv[1]')
        app.processEvents()
        editor.percent.setValue(90)
        assert max(heights()) > .1
        cmds.select([shape + '.cv[1]' for _, _, shape in guides])
        app.processEvents()
        assert editor.percent.value() == 0
        editor.percent.lineEdit().textEdited.emit('0')
        editor.percent.editingFinished.emit()
        assert max(map(abs, heights())) < 1e-6
        editor.finish(False)
        print('PASS smooth multi-curve influence on neighboring vertices', flush=True)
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
        editor.cv_count.setValue(7)
        app.processEvents()
        curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        assert (curve.form, curve.degree, curve.numCVs - curve.degree) == (curve.kPeriodic, 1, 7)
        editor.finish(False)
    finally:
        window.close()
        view.close()
        app.processEvents()


def check_refit_follows_bent_edges(linear):
    cmds.file(new=True, force=True)
    cmds.optionVar(intValue=(CURVE_TYPE_OPTION, int(linear)))
    mesh = cmds.polyPlane(width=8, height=2, subdivisionsX=16, subdivisionsY=2)[0]
    fn = host.ENGINE.mesh(mesh)
    points = fn.getPoints()
    edges = [edge for edge in range(fn.numEdges)
             if all(abs(points[v].z) < 1e-6 for v in fn.getEdgeVertices(edge))]
    for vertex, point in enumerate(points):
        y = 2 * math.sin((point.x + 4) * math.pi / 8)
        cmds.move(0, y, 0, f'{mesh}.vtx[{vertex}]', relative=True, objectSpace=True)
    original = host.ENGINE.mesh(mesh).getPoints()
    cmds.select([f'{mesh}.e[{edge}]' for edge in edges])
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    try:
        with patch.object(host, 'resolve_view', return_value=view):
            window.control_curve_button.click()
            host.ENGINE.run_idle()
            app.processEvents()
        editor = window._control_curve_editor
        shape = editor.active[2]
        uuid = cmds.ls(shape, uuid=True)[0]
        curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        assert (curve.degree, curve.numCVs) == ((1, 2) if linear else (2, 3))
        if linear:
            assert max(abs(point.y) for point in curve.cvPositions()) < 1e-5
        editor.cv_count.setValue(9)
        app.processEvents()
        curve = om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))
        assert curve.numCVs == 9 and cmds.ls(shape, uuid=True)[0] == uuid
        start, end = curve.knotDomain
        assert curve.getPointAtParam((start + end) / 2).y > 1.9
        actual = host.ENGINE.mesh(mesh).getPoints()
        assert max((a - b).length() for a, b in zip(original, actual)) < 2e-5
        editor.finish(False)
        print('PASS refit follows bent edges, linear:', linear, flush=True)
    finally:
        window.close()
        view.close()
        app.processEvents()


def check_cable_sections():
    cmds.file(new=True, force=True)
    window = tube_resection.ModelPackToolbox(parent=None)
    view = QtWidgets.QWidget()
    window.show()
    try:
        mesh = cmds.polyCylinder(sx=12, sy=12, sz=0, h=.16, r=.003, ch=False)[0]
        fn = host.ENGINE.mesh(mesh)
        points = fn.getPoints()
        for p in points:
            angle = p.y * 12
            p.x, p.y = (.083+p.x)*math.cos(angle), (.083+p.x)*math.sin(angle)
        fn.setPoints(points)
        edges = [i for i in range(fn.numEdges) if all(v % 12 == 0 for v in fn.getEdgeVertices(i))]
        cmds.select([f"{mesh}.e[{i}]" for i in edges])
        with patch.object(host, "resolve_view", return_value=view):
            window.control_curve_button.click()
            host.ENGINE.run_idle()
            app.processEvents()
        editor = window._control_curve_editor
        cmds.move(.02, 0, 0, editor.active[2]+'.cv[1]', relative=True, objectSpace=True)
        app.processEvents()
        result = host.ENGINE.mesh(mesh).getPoints()
        assert (result[72]-points[72]).length() > .005
        for i in range(156):
            j = i - 11 if i % 12 == 11 else i + 1
            assert abs((result[i]-result[j]).length() - (points[i]-points[j]).length()) < 1e-6
        print("PASS cable section preservation")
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
    check_selected_curves_influence()
    run(True)
    run(True, linear=True)
    check_closed_curve()
    check_refit_follows_bent_edges(True)
    check_refit_follows_bent_edges(False)
    check_apply_choices()
    check_cable_sections()
finally:
    maya.standalone.uninitialize()
