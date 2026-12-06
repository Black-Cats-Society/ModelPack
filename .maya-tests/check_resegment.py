"""ReSegments rectangular patch geometry and continued editing in Maya."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack_ReCurve'))
from PySide6.QtWidgets import QApplication
app=QApplication.instance() or QApplication([])
import maya.standalone
maya.standalone.initialize()

from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtWidgets

import recurve
from model_pack_selection.core import Mesh
from recurve_faces import SegmentGrid


class FaceSegmentsTests(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)

    def patch(self):
        mesh = cmds.polyPlane(sx=4, sy=5, ch=False)[0]
        faces = [x+4*y for y in range(1,4) for x in range(1,3)]
        return mesh, faces

    def test_quad_grid_rebuild_stitches_perimeter_and_preserves_uvs(self):
        mesh,faces = self.patch()
        fn = Mesh(mesh).fn
        grid = SegmentGrid(fn,faces)
        self.assertEqual(sorted(grid.counts),[2,3])
        for counts in ((4,6),(1,2)):
            result,selected = grid.rebuild(recurve.snapshot(fn),counts)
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
            self.assertTrue(all(len(out.getPolygonVertices(f))==4 for f in selected))

    def test_both_axes_rebuild_adjacent_triangle_fans_without_extra_seam_vertices(self):
        mesh, _ = self.patch()
        # Triangles outside the face grid have diagonals ending at the seam.
        cmds.polyTriangulate([mesh+f'.f[{f}]' for f in (4,8,12,7,11,15)],ch=False)
        fn = Mesh(mesh).fn
        faces = []
        iterator = om.MItMeshPolygon(fn.dagPath())
        while not iterator.isDone():
            center = iterator.center()
            if abs(center.x)<.24 and abs(center.z)<.3:
                faces.append(iterator.index())
            iterator.next()
        self.assertEqual(len(faces),6)
        points = fn.getPoints()
        for point in points:
            point.y = .3*point.z**2 + .2*point.x*point.z
        fn.setPoints(points)
        grid = SegmentGrid(fn,faces)
        source = recurve.snapshot(fn)
        for counts in ((1,1),(3,2),(4,6)):
            with self.subTest(counts=counts):
                result, selected = grid.rebuild(source,counts)
                out = om.MFnMesh(result)
                self.assertEqual(len(selected),counts[0]*counts[1])
                self.assertTrue(all(len(out.getPolygonVertices(f))==4 for f in selected))
                inner = set(selected)
                seam = []
                boundary = []
                iterator = om.MItMeshEdge(result)
                while not iterator.isDone():
                    adjacent = set(iterator.getConnectedFaces())
                    self.assertLessEqual(len(adjacent),2)
                    if len(adjacent)==1:
                        boundary.append(iterator.index())
                    if adjacent & inner and adjacent - inner:
                        seam.append(iterator.index())
                        a,b = out.getEdgeVertices(iterator.index())
                        for vertex in (a,b):
                            self.assertEqual(len({out.getPolygonUVid(face,list(out.getPolygonVertices(face)).index(vertex))
                                                  for face in adjacent}),1)
                    iterator.next()
                self.assertEqual(len(seam),2*sum(counts))
                self.assertEqual(len(boundary),18)
                iterator = om.MItMeshPolygon(result)
                while not iterator.isDone():
                    self.assertGreater(iterator.getArea(),1e-8)
                    iterator.next()

    def test_two_counts_preview_apply_and_native_undo(self):
        mesh,faces = self.patch()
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

    def test_bulk_preview_keeps_unedited_corner_attributes(self):
        mesh,faces = self.patch()
        fn = Mesh(mesh).fn
        vertices = list(fn.getPolygonVertices(0))
        normal = om.MVector(.2,1,0).normal()
        fn.setFaceVertexNormals([normal],[0],[vertices[0]])
        fn.createColorSet('paint',False,fn.kRGBA)
        color = om.MColor((.25,.5,.75,1.))
        fn.setColors([color],'paint')
        fn.assignColors([0]*len(fn.getVertices()[1]),'paint')
        result,_ = SegmentGrid(fn,faces).rebuild(recurve.snapshot(fn),(4,5))
        out = om.MFnMesh(result)
        self.assertIn('paint',out.getColorSetNames())
        self.assertEqual(list(out.getColors('paint')), [color])
        self.assertTrue(out.isNormalLocked(out.getFaceNormalIds(0)[0]))
        output_vertex = out.getPolygonVertices(0)[0]
        self.assertLess((out.getFaceVertexNormal(0,output_vertex)-normal).length(),1e-6)

    def test_triangle_selection_is_rejected_without_dumping_the_mesh(self):
        from unittest.mock import patch

        mesh = cmds.polyPlane(sx=1,sy=1,ch=False)[0]
        cmds.polyTriangulate(mesh,ch=False)
        errors = []
        view = QtWidgets.QWidget()
        with patch.object(recurve,'record_error') as report:
            for selection in (mesh+'.f[0]',mesh+'.f[0:1]'):
                cmds.select(selection,r=True)
                self.assertIsNone(recurve.start(view,segment_faces=True,on_grid_error=errors.append))
                self.assertEqual(cmds.ls(sl=True),[selection])
            report.assert_not_called()
        self.assertEqual(len(errors),2)

    def test_apply_button_reuses_open_panel_for_new_edges(self):
        import model_pack_recurve
        from unittest.mock import patch

        mesh,faces = self.patch()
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
                panel.mode.setCurrentIndex(1)
                panel.begin_preview()
                panel.watch_selection()
                self.assertTrue(panel.axis_v.isVisibleTo(panel))
                self.assertTrue(panel.mode.isHidden())
                panel.resize(286,panel.sizeHint().height())
                panel.layout().activate()
                self.assertEqual(panel.segment_field.y(),panel.segment_v.y())
                self.assertLess(panel.segment_field.geometry().right(),panel.segment_v.x())
                for field in (panel.segment_field,panel.segment_v):
                    field.layout().activate()
                    self.assertLess(field.minus.geometry().right(),field.spin.x())
                    self.assertLess(field.spin.geometry().right(),field.plus.x())
                    self.assertLess(field.plus.geometry().right(),field.width())
                session = recurve.SESSION
                with patch.object(session,'rebuild_preview',wraps=session.rebuild_preview) as preview:
                    panel.count.setValue(4)
                    panel.segment_v.spin.setValue(5)
                    recurve.run_idle()
                    preview.assert_called_once_with((4,5))
                self.assertEqual(recurve.SESSION.face_counts,(4,5))
                out = om.MFnMesh(recurve.SESSION.after)
                self.assertTrue(all(len(out.getPolygonVertices(face))==4 for face in recurve.SESSION.face_ids))
                panel.apply.click()
                recurve.run_idle()
                self.assertFalse(panel.isHidden())
                self.assertIsNone(recurve.SESSION)
                cmds.select(other+'.e[0]',r=True)
                recurve.run_idle()
                self.assertEqual(recurve.SESSION.path,Mesh(other).name)
                self.assertEqual(panel.count.value(),1)
                self.assertFalse(panel.axis_u.isVisibleTo(panel))
                self.assertFalse(panel.axis_v.isVisibleTo(panel))
                self.assertFalse(panel.segment_v.isVisibleTo(panel))
                self.assertTrue(panel.mode.isVisibleTo(panel))
                self.assertEqual(panel.mode.currentIndex(),1)
                self.assertTrue(panel.segment_field.mark.isVisibleTo(panel))
                self.assertEqual(panel.segment_field.minus.width(),22)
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
