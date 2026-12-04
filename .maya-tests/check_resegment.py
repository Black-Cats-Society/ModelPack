"""ReSegments rectangular patch geometry and continued editing in Maya."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'))
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')

from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtWidgets

import recurve
from model_pack_selection.core import Mesh
from recurve_faces import SegmentGrid


class FaceSegmentsTests(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)

    def patch(self, triangulate):
        mesh = cmds.polyPlane(sx=4, sy=5, ch=False)[0]
        faces = [x+4*y for y in range(1,4) for x in range(1,3)]
        if triangulate:
            # Only one cell is triangulated, matching a mixed selected strip.
            cmds.polyTriangulate(mesh+'.f[9]', ch=False)
            faces = [x if x<9 else x+1 for x in faces] + [9]
        return mesh, sorted(faces)

    def test_mixed_quad_grid_rebuild_stitches_perimeter_and_preserves_uvs(self):
        for triangles in (False,True):
            with self.subTest(triangulated=triangles):
                mesh,faces = self.patch(triangles)
                fn = Mesh(mesh).fn
                grid = SegmentGrid(fn,faces)
                self.assertEqual(sorted(grid.counts),[2,3])
                for counts in ((4,6),(1,2)):
                    result,selected = grid.rebuild(recurve.snapshot(fn),counts,False)
                    out = om.MFnMesh(result)
                    self.assertTrue(selected)
                    self.assertEqual(list(out.getUVSetNames()),list(fn.getUVSetNames()))
                    self.assertEqual(len(out.getUvShellsIds()[1]),out.numUVs())
                    edges = om.MItMeshEdge(result)
                    boundary = []
                    while not edges.isDone():
                        if edges.onBoundary():
                            boundary.append(edges.index())
                        edges.next()
                    self.assertEqual(len(boundary),18)
                    self.assertTrue(all(len(out.getPolygonVertices(f))>=3 for f in selected))

    def test_two_counts_preview_apply_and_native_undo(self):
        mesh,faces = self.patch(False)
        fn = Mesh(mesh).fn
        original = tuple(fn.getVertices()[1])
        cmds.select([mesh+f'.f[{f}]' for f in faces],r=True)
        if not cmds.pluginInfo('recurve',q=True,loaded=True):
            cmds.loadPlugin(recurve.__file__,quiet=True)
        parent = QtWidgets.QWidget()
        session = recurve.start(parent,segment_faces=True)
        self.assertIsNotNone(session)
        session.rebuild_preview((4,5))
        self.assertEqual(session.face_counts,(4,5))
        session.finish(True)
        self.assertIsNone(recurve.SESSION)
        self.assertNotEqual(tuple(Mesh(mesh).fn.getVertices()[1]),original)
        cmds.undo()
        self.assertEqual(tuple(Mesh(mesh).fn.getVertices()[1]),original)
        cmds.redo()
        self.assertNotEqual(tuple(Mesh(mesh).fn.getVertices()[1]),original)

    def test_apply_button_reuses_open_panel_for_new_edges(self):
        import model_pack_recurve
        from unittest.mock import patch

        mesh,faces = self.patch(False)
        other = cmds.polyPlane(sx=4, sy=4, ch=False)[0]
        cmds.select([mesh+f'.f[{face}]' for face in faces],r=True)
        if not cmds.pluginInfo('recurve',q=True,loaded=True):
            cmds.loadPlugin(recurve.__file__,quiet=True)
        window = QtWidgets.QWidget()
        QtWidgets.QVBoxLayout(window)
        view = QtWidgets.QWidget(window)
        with patch.object(model_pack_recurve,'ENGINE',recurve):
            panel = model_pack_recurve.panel_type()(window,view)
            window.layout().addWidget(panel)
            recurve.MENU = panel
            window.show()
            try:
                panel.begin_preview()
                panel.watch_selection()
                self.assertTrue(panel.axis_v.isVisibleTo(panel))
                panel.count.setValue(4)
                panel.segment_v.spin.setValue(5)
                recurve.run_idle()
                self.assertEqual(recurve.SESSION.face_counts,(4,5))
                panel.apply.click()
                recurve.run_idle()
                self.assertFalse(panel.isHidden())
                self.assertIsNone(recurve.SESSION)
                cmds.select(other+'.e[0]',r=True)
                recurve.run_idle()
                self.assertEqual(recurve.SESSION.path,Mesh(other).name)
                self.assertEqual(panel.count.value(),1)
                self.assertFalse(panel.axis_v.isVisibleTo(panel))
                panel.count.setValue(2)
                recurve.run_idle()
                self.assertEqual(recurve.SESSION.count,2)
                panel.apply.click()
                recurve.run_idle()
                self.assertFalse(panel.isHidden())
                self.assertIsNone(recurve.SESSION)
            finally:
                panel.stop_watching_selection()
                if recurve.SESSION:recurve.SESSION.finish(False)
                recurve.MENU = None
                window.hide()


if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        maya.standalone.uninitialize()
