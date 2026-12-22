"""Atomic Retop edit boundaries for the persistent LP selection mask."""
import unittest
from types import SimpleNamespace
from unittest import mock

from maya import cmds
from maya.api import OpenMaya as om
from model_pack_draft.core import path_for
from model_pack_retop import Viewport


class RetopEditMaskTests(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)
        node = cmds.polyPlane(subdivisionsX=3, subdivisionsY=3)[0]
        self.target = path_for(cmds.listRelatives(node, shapes=True, fullPath=True)[0])
        self.selected = None
        self.panel = SimpleNamespace(session=SimpleNamespace(target=self.target),
                                     selected_vertices=lambda: self.selected,
                                     clear_lp_selection=mock.Mock())
        self.tool = SimpleNamespace(panel=self.panel)
        self.tool.require_edit_mask = lambda *a, **k: Viewport.require_edit_mask(self.tool, *a, **k)

    def test_empty_mask_preserves_unrestricted_edits(self):
        self.tool.require_edit_mask(self.target, vertices=[0], edges=[0], adjacent=True)
        Viewport.delete_component(self.tool, (self.target, "f", 0, []))
        self.assertEqual(om.MFnMesh(self.target).numPolygons, 8)

    def test_delete_face_is_blocked_before_mutation(self):
        face = set(om.MFnMesh(self.target).getPolygonVertices(0))
        self.selected = face - {min(face)}
        with self.assertRaises(ValueError):
            Viewport.delete_component(self.tool, (self.target, "f", 0, []))
        self.assertEqual(om.MFnMesh(self.target).numPolygons, 9)
        self.panel.clear_lp_selection.assert_not_called()

    def test_selected_face_delete_clears_stale_component_indices(self):
        self.selected = set(om.MFnMesh(self.target).getPolygonVertices(0))
        Viewport.delete_component(self.tool, (self.target, "f", 0, []))
        self.assertEqual(om.MFnMesh(self.target).numPolygons, 8)
        self.panel.clear_lp_selection.assert_called_once()

    def test_topology_requires_adjacent_face_vertices(self):
        edge = om.MItMeshEdge(self.target)
        edge.setIndex(0)
        self.selected = {edge.vertexId(0), edge.vertexId(1)}
        self.tool.require_edit_mask(self.target, edges=[0])
        with self.assertRaises(ValueError):
            self.tool.require_edit_mask(self.target, edges=[0], adjacent=True)

    def test_slide_operation_cannot_partially_cross_mask(self):
        self.selected = {0, 1}
        self.tool.require_edit_mask(self.target, vertices=[0, 1])
        with self.assertRaises(ValueError):
            self.tool.require_edit_mask(self.target, vertices=[0, 1, 2])

    def test_island_traversal_does_not_cross_disconnected_mesh_parts(self):
        other = cmds.polyPlane(subdivisionsX=1, subdivisionsY=1)[0]
        joined = cmds.polyUnite(self.target.fullPathName(), other, constructionHistory=False)[0]
        target = path_for(cmds.listRelatives(joined, shapes=True, fullPath=True)[0])
        self.assertEqual(len(Viewport.face_island(target, 0)), 9)
        self.assertEqual(len(Viewport.face_island(target, 9)), 1)

    def test_shell_delete_is_atomic_under_partial_mask(self):
        self.selected = set(om.MFnMesh(self.target).getPolygonVertices(0))
        faces = sorted(Viewport.face_island(self.target, 0))
        with self.assertRaises(ValueError):
            Viewport.delete_component(self.tool, (self.target, "shell", faces, []))
        self.assertEqual(om.MFnMesh(self.target).numPolygons, 9)


if __name__ == "__main__":
    unittest.main()
