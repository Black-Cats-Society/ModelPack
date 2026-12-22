"""Smart Retopo geometry, the Retop panel, and undo on a real Maya mesh."""

import unittest

import numpy as np
from maya import cmds
from PySide6 import QtCore, QtGui, QtWidgets

from model_pack_draft.core import path_for
from model_pack_retop import Panel, SMART_RETOPO
from model_pack_retop_smart import build, boundary_edges
from model_pack_retop_strokes import Guide, append_faces


class SmartRetopoTests(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)
        self.hp = self.path(cmds.polyPlane(width=20, height=20, constructionHistory=False)[0])

    @staticmethod
    def path(transform):
        return path_for(cmds.listRelatives(transform, shapes=True, fullPath=True)[0])

    def guide(self, points, closed=False, path=None):
        points = np.asarray(points, dtype=float)
        path = self.hp if path is None else path
        return Guide(path.fullPathName(), points[:-1] if closed else points, points, closed)

    def profile(self, z, reverse=False):
        points = [(-3, 0, z), (3, 0, z)]
        return self.guide(points[::-1] if reverse else points)

    def test_strip_is_centered_on_reference_shell(self):
        other = cmds.polyPlane(width=20, height=20, constructionHistory=False)[0]
        cmds.move(0, .02, 0, other)
        joined = cmds.polyUnite(self.hp.fullPathName(), other, constructionHistory=False)[0]
        path = self.path(joined)
        guide = self.guide([(-3, 0, 0), (3, 0, 0)], path=path)
        points, faces, _ = build("Strip", [guide], [path], 6, 2, 50)
        self.assertEqual(len(faces), 12)
        np.testing.assert_allclose(points[:, 1], 0)
        np.testing.assert_allclose(np.unique(points[:, 2]), [-1.5, 0, 1.5])

    def test_loft_sorts_profiles_and_spaces_rows_independently_of_strokes(self):
        guides = [self.profile(0), self.profile(4, True), self.profile(-2, True), self.profile(1)]
        points, faces, _ = build("Loft", guides, [self.hp], 6, 7, 25)
        self.assertEqual(len(faces), 42)
        rows = points.reshape(-1, 7, 3)
        z = rows[:, 0, 2]
        self.assertEqual(set(z[[0, -1]]), {-2, 4})
        self.assertFalse(np.any(np.isclose(z[:, None], [0, 1])))
        self.assertTrue(np.all(rows[:, 0, 0] == rows[0, 0, 0]))
        np.testing.assert_allclose(np.abs(np.diff(z)), 6/7, atol=1e-6)
        self.assertEqual(len(build("Loft", guides, [self.hp], 6, 1, 25)[1]), 6)

    def test_loft_bends_smoothly_between_offset_profiles(self):
        zs = [0, 1, 3, 6]
        shifts = [0, .8, -.25, 0]
        guides = [self.guide([(-3+x, 0, z), (3+x, 0, z)]) for x, z in zip(shifts, zs)]
        points, faces, _ = build("Loft", guides, [self.hp], 6, 24, 25)
        self.assertEqual(len(faces), 144)
        row_ends = points.reshape(-1, 7, 3)[:, [0, -1], :].mean(axis=1)
        linear = np.interp(row_ends[:, 2], zs, shifts)
        self.assertGreater(np.max(np.abs(row_ends[:, 0]-linear)), .1)
        step = np.linalg.norm(np.diff(row_ends, axis=0), axis=1)
        self.assertLess(np.ptp(step)/np.mean(step), .15)

    def test_loft_aligns_closed_profile_seams_on_a_cylinder(self):
        path = self.path(cmds.polyCylinder(radius=2, height=8, subdivisionsX=32,
                                          constructionHistory=False)[0])
        angles = np.arange(32)*2*np.pi/32
        x, z = 2*np.cos(angles), 2*np.sin(angles)
        rows = [np.column_stack((x, np.full(len(x), y), z)) for y in (-2, 0, 2)]
        rows[1] = np.roll(rows[1][::-1], 9, axis=0)
        rows[2] = np.roll(rows[2], 17, axis=0)
        guides = [self.guide(np.vstack((row, row[0])), True, path) for row in rows]
        points, faces, _ = build("Loft", guides, [path], 16, 5, 25)
        self.assertEqual(len(faces), 80)
        self.assertEqual(len(boundary_edges(faces)), 32)
        self.assertTrue(np.all(np.linalg.norm(points[:, [0, 2]], axis=1) > 1.98))

    def test_quadrangulation_fills_concave_contour_with_quads(self):
        border = [(0, 0, 0), (5, 0, 0), (5, 0, 2), (2, 0, 2), (2, 0, 5), (0, 0, 5), (0, 0, 0)]
        guide = self.guide(border, True)
        points, faces, _ = build("Quadrangulation", [guide], [self.hp], 8, 6, 25)
        self.assertTrue(all(len(set(face)) == 4 for face in faces))
        np.testing.assert_allclose(points[:, 1], 0)
        centers = points[np.asarray(faces)].mean(axis=1)
        self.assertTrue(np.all((centers[:, 0] < 2) | (centers[:, 2] < 2)))
        self.assertGreater(len(faces), len(build("Quadrangulation", [guide], [self.hp], 4, 3, 25)[1]))

    def test_quadrangulation_trims_overshooting_sides_at_crossings(self):
        guides = [self.guide(points) for points in (
            [(-1, 0, 0), (5, 0, 0)], [(4, 0, 4), (4, 0, -1)],
            [(5, 0, 3), (-1, 0, 3)], [(0, 0, -1), (0, 0, 4)],
        )]
        points, faces, _ = build("Quadrangulation", guides, [self.hp], 5, 8, 25)
        self.assertEqual(len(faces), 40)
        self.assertEqual(len(boundary_edges(faces)), 26)
        np.testing.assert_allclose(points.min(axis=0), (0, 0, 0), atol=1e-12)
        np.testing.assert_allclose(points.max(axis=0), (4, 0, 3), atol=1e-12)
        self.assertTrue(all(len(set(face)) == 4 for face in faces))
        with self.assertRaisesRegex(ValueError, "Замкните один контур"):
            build("Quadrangulation", guides[:-1], [self.hp], 5, 8, 25)

    def test_stitch_and_native_undo(self):
        lp = cmds.polyPlane(width=6, height=2, subdivisionsX=3, subdivisionsY=1,
                            axis=(0, 1, 0), constructionHistory=False)[0]
        cmds.move(0, 0, -1, lp)
        target = self.path(lp)
        points, faces, bindings = build("Loft", [self.profile(0), self.profile(2)], [self.hp], 3, 1, 25, target)
        self.assertEqual(len(bindings), 4)
        self.assertEqual(sum(a in bindings and b in bindings for a, b in boundary_edges(faces)), 3)
        cmds.undoInfo(openChunk=True, chunkName="Smart Retopo Test")
        try:
            append_faces(target, points, faces, bindings)
        finally:
            cmds.undoInfo(closeChunk=True)
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 6)
        self.assertEqual(cmds.polyEvaluate(lp, vertex=True), 12)
        cmds.undo()
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 3)
        cmds.redo()
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 6)

    def test_quadrangulation_closes_three_strokes_with_existing_lp_border(self):
        lp = cmds.polyPlane(width=6, height=2, subdivisionsX=3, subdivisionsY=1,
                            constructionHistory=False)[0]
        cmds.move(0, 0, -1, lp)
        target = self.path(lp)
        # The free sides overshoot one another at the far corners.
        guides = [self.guide(points) for points in (
            [(-3, 0, 0), (-3, 0, 3)], [(-3.2, 0, 2), (3.2, 0, 2)], [(3, 0, 3), (3, 0, 0)],
        )]
        points, faces, bindings = build("Quadrangulation", guides, [self.hp], 9, 2, 25, target)
        self.assertEqual(len(faces), 6)
        self.assertEqual(len(bindings), 4)
        self.assertTrue(all(len(face) == 4 for face in faces))
        window = QtWidgets.QWidget()
        self.addCleanup(window.close)
        panel = Panel(window)
        panel.session.references = [self.hp]
        panel.session.target = target
        panel.viewport.mode = SMART_RETOPO
        with (QtCore.QSignalBlocker(panel.smart_mode), QtCore.QSignalBlocker(panel.smart_u),
              QtCore.QSignalBlocker(panel.smart_v)):
            panel.smart_mode.setCurrentText("Quadrangulation")
            panel.smart_u.setValue(9)
            panel.smart_v.setValue(5)
        panel.viewport.strokes = panel.stroke_draft("Quadrangulation")
        panel.viewport.strokes.guides.extend(guides)
        panel.viewport.update_smart_preview()
        self.assertFalse(panel.smart_u.isEnabled())
        self.assertEqual(panel.smart_u.value(), 3)
        self.assertTrue(panel.smart_v.isEnabled())
        self.assertEqual(panel.smart_v.value(), 2)
        panel.smart_v.setValue(3)
        panel.viewport.update_smart_preview()
        self.assertEqual(panel.smart_v.value(), 3)
        panel.viewport.strokes.guides.clear()
        panel.viewport.update_smart_preview()
        self.assertTrue(panel.smart_u.isEnabled())
        self.assertEqual(panel.smart_u.value(), 9)
        self.assertEqual(panel.smart_v.value(), 5)
        joined = self.guide([(-3, 0, 0), (-3, 0, 2), (3, 0, 2), (3, 0, 0)])
        _, joined_faces, joined_bindings = build("Quadrangulation", [joined], [self.hp], 9, 2, 25, target)
        self.assertEqual(joined_faces, faces)
        self.assertEqual(joined_bindings, bindings)
        append_faces(target, points, faces, bindings)
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 9)
        self.assertEqual(cmds.polyEvaluate(lp, vertex=True), 16)
        self.assertEqual(cmds.polyEvaluate(lp, shell=True), 1)

    def test_quadrangulation_closes_two_strokes_with_adjacent_lp_sides(self):
        lp = cmds.polyPlane(width=6, height=4, subdivisionsX=6, subdivisionsY=4,
                            constructionHistory=False)[0]
        remove = []
        for i in range(24):
            face = f"{lp}.f[{i}]"
            vertices = cmds.polyListComponentConversion(face, fromFace=True, toVertex=True)
            center = np.asarray(cmds.xform(vertices, q=True, ws=True, t=True)).reshape(-1, 3).mean(axis=0)
            if center[0] > 0 and center[2] > 0:
                remove.append(face)
        cmds.delete(remove)
        target = self.path(lp)
        guides = [self.guide([(3, 0, 0), (3, 0, 2)]), self.guide([(3, 0, 2), (0, 0, 2)])]
        points, faces, bindings = build("Quadrangulation", guides, [self.hp], 9, 9, 25, target)
        self.assertEqual(len(faces), 6)
        self.assertEqual(len(bindings), 6)
        joined = self.guide([(3, 0, 0), (3, 0, 2), (0, 0, 2)])
        _, joined_faces, joined_bindings = build("Quadrangulation", [joined], [self.hp], 9, 9, 25, target)
        self.assertEqual(joined_faces, faces)
        self.assertEqual(joined_bindings, bindings)
        window = QtWidgets.QWidget()
        self.addCleanup(window.close)
        panel = Panel(window)
        panel.session.references = [self.hp]
        panel.session.target = target
        panel.viewport.mode = SMART_RETOPO
        with QtCore.QSignalBlocker(panel.smart_mode):
            panel.smart_mode.setCurrentText("Quadrangulation")
        panel.viewport.strokes = panel.stroke_draft("Quadrangulation")
        panel.viewport.strokes.guides.extend(guides)
        panel.viewport.update_smart_preview()
        self.assertTrue(panel.viewport.smart_wire)
        self.assertFalse(panel.smart_u.isEnabled())
        self.assertFalse(panel.smart_v.isEnabled())
        self.assertEqual((panel.smart_u.value(), panel.smart_v.value()), (3, 2))
        panel.viewport.strokes.guides.clear()
        panel.viewport.update_smart_preview()
        self.assertTrue(panel.smart_u.isEnabled())
        self.assertTrue(panel.smart_v.isEnabled())
        append_faces(target, points, faces, bindings)
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 24)
        self.assertEqual(cmds.polyEvaluate(lp, vertex=True), 35)
        self.assertEqual(cmds.polyEvaluate(lp, shell=True), 1)

    def test_strip_can_add_a_separate_patch_to_existing_lp(self):
        lp = cmds.polyPlane(width=2, height=2, subdivisionsX=1, subdivisionsY=1,
                            constructionHistory=False)[0]
        cmds.move(0, 0, -8, lp)
        target = self.path(lp)
        points, faces, bindings = build("Strip", [self.profile(0)], [self.hp], 4, 2, 20, target)
        self.assertFalse(bindings)
        append_faces(target, points, faces, bindings)
        self.assertEqual(cmds.polyEvaluate(lp, face=True), 9)
        self.assertEqual(cmds.polyEvaluate(lp, shell=True), 2)

    def test_quadrangulation_previews_automatically_and_applies_on_first_enter(self):
        window = QtWidgets.QWidget()
        panel = Panel(window)
        self.addCleanup(window.close)
        panel.session.references = [self.hp]
        panel.viewport.mode = SMART_RETOPO
        panel.smart_mode.blockSignals(True)
        panel.smart_mode.setCurrentText("Quadrangulation")
        panel.viewport.strokes = panel.stroke_draft("Quadrangulation")
        panel.viewport.strokes.guides.extend(self.guide(points) for points in (
            [(-1, 0, 0), (5, 0, 0)], [(4, 0, 4), (4, 0, -1)],
            [(5, 0, 3), (-1, 0, 3)], [(0, 0, -1), (0, 0, 4)],
        ))
        panel.viewport.widget = window
        panel.viewport.update_smart_preview()
        self.assertTrue(panel.smart_apply.isHidden())
        self.assertTrue(panel.viewport.smart_wire)
        self.assertEqual(panel.smart_u.minimum(), 2)
        self.assertEqual(panel.smart_v.minimum(), 2)
        self.assertIsNone(panel.session.target)

        def enter():
            event = QtGui.QKeyEvent(QtCore.QEvent.KeyPress, QtCore.Qt.Key_Return, QtCore.Qt.NoModifier)
            self.assertTrue(panel.viewport.stroke_key(window, event))
            QtWidgets.QApplication.processEvents()

        panel.smart_u.setValue(4)
        panel.smart_v.setValue(3)
        panel.viewport.update_smart_preview()
        self.assertTrue(panel.viewport.smart_wire)
        enter()
        self.assertEqual(cmds.polyEvaluate(panel.session.target.fullPathName(), face=True), 12)
        self.assertFalse(panel.viewport.smart_wire)


if __name__ == "__main__":
    import maya.standalone

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    maya.standalone.initialize(name="python")
    unittest.main()
