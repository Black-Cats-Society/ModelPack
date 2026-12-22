"""Native mesh and Retop panel regressions for Fill."""

import unittest
from unittest import mock

import numpy as np
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtWidgets

from model_pack_draft.core import path_for
import model_pack_retop_fill as fill_module
from model_pack_retop import Panel, Viewport
from model_pack_retop_fill import build_fill, four_side_patches, patch_score, boundary_angles, parameter_plane
from model_pack_retop_smart import boundary_edges, cross2
from model_pack_retop_strokes import append_faces, xyz


class RetopFillTests(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)

    def plane(self, columns, rows, width=None, height=None):
        node = cmds.polyPlane(width=width or columns, height=height or rows, subdivisionsX=columns,
                              subdivisionsY=rows, constructionHistory=False)[0]
        return path_for(cmds.listRelatives(node, shapes=True, fullPath=True)[0])

    def hole(self, cells):
        lp = self.plane(8, 8)
        cmds.delete([f"{lp.fullPathName()}.f[{row*8+col}]" for col, row in cells])
        return lp

    def ring_hole(self, boundary):
        ring = np.asarray(boundary, dtype=float)
        outer = ring.mean(axis=0) + (ring-ring.mean(axis=0))*1.55
        count = len(ring)
        connectivity = []
        for i in range(count):
            j = (i+1) % count
            connectivity.extend((i, i+count, j+count, j))
        mesh = om.MFnMesh()
        mesh.create([om.MPoint(*p) for p in np.vstack((ring, outer))], [4]*count, connectivity)
        return mesh.getPath()

    def inner_loop(self, path):
        edges = []
        it = om.MItMeshEdge(path)
        while not it.isDone():
            edges.append((it.vertexId(0), it.vertexId(1), it.onBoundary()))
            it.next()
        points = om.MFnMesh(path).getPoints(om.MSpace.kWorld)
        seed = min((i for i, (_, _, border) in enumerate(edges) if border),
                   key=lambda i: sum(np.linalg.norm(xyz(points[v])) for v in edges[i][:2]))
        return Viewport.border_loop(edges, seed)

    def check_boundary(self, lp, loop, patch):
        edges = om.MItMeshEdge(lp)
        expected = set()
        for i in loop:
            edges.setIndex(i)
            expected.add(frozenset((edges.vertexId(0), edges.vertexId(1))))
        found = {frozenset(patch.bindings[v] for v in edge) for edge in boundary_edges(patch.faces)}
        self.assertEqual(found, expected)
        mesh = om.MFnMesh(lp)
        for index, vertex in patch.bindings.items():
            np.testing.assert_array_equal(patch.points[index], xyz(mesh.getPoint(vertex, om.MSpace.kWorld)))

    def test_grid_matches_existing_lp_flow_and_undo(self):
        target = self.hole([(x, y) for x in (2, 3, 4) for y in (3, 4)])
        loop = self.inner_loop(target)
        patch = build_fill(target, loop)
        self.assertEqual(len(loop), 10)
        self.assertEqual(len(patch.faces), 6)
        self.assertEqual(len(patch.points)-len(patch.bindings), 2)
        self.check_boundary(target, loop, patch)
        window = QtWidgets.QWidget()
        panel = Panel(window)
        self.addCleanup(window.close)
        self.assertTrue(panel.tool_buttons["Заполнить"].isEnabled())
        panel.session.target = target
        view = panel.viewport
        view.mode = "Заполнить"
        p, e = view.edge_geometry()
        index = loop[0]
        pick = index, .5, tuple((p[v], v) for v in e[index][:2])
        view.update_fill_preview(pick)
        self.assertEqual(len(view.fill_preview.faces), 6)
        view.edit_edge(target, view.mode, pick)
        self.assertEqual(om.MFnMesh(target).numPolygons, 64)
        cmds.undo()
        self.assertEqual(om.MFnMesh(target).numPolygons, 58)
        cmds.redo()
        self.assertEqual(om.MFnMesh(target).numPolygons, 64)
        view.clear_border_geometry()

    def test_large_grid_with_one_split_boundary_edge(self):
        rim = [(x, 0, -2.5) for x in (-3, -2, -1, -.5, 0, 1, 2)]
        rim += [(3, 0, z) for z in np.arange(-2.5, 2.5)]
        rim += [(x, 0, 2.5) for x in range(3, -3, -1)]
        rim += [(-3, 0, z) for z in np.arange(2.5, -2.5, -1)]
        lp = self.ring_hole(rim)
        loop = self.inner_loop(lp)
        patch = build_fill(lp, loop)
        self.assertEqual(len(loop), 23)
        self.assertEqual(sum(len(face) == 4 for face in patch.faces), 30)
        self.assertEqual(sum(len(face) == 3 for face in patch.faces), 1)
        self.check_boundary(lp, loop, patch)

    def test_concave_hole_preserves_the_border_and_contains_only_quads(self):
        target = self.hole([(2, 2), (3, 2), (4, 2), (2, 3), (2, 4)])
        loop = self.inner_loop(target)
        patch = build_fill(target, loop)
        self.check_boundary(target, loop, patch)
        self.assertTrue(all(len(set(face)) == 4 for face in patch.faces))
        area = 0.
        for face in patch.faces:
            p = patch.points[list(face)][:, [0, 2]]
            area += abs(cross2(p, np.roll(p, -1, axis=0)).sum())*.5
        self.assertAlmostEqual(area, 5.)
        append_faces(target, patch.points, patch.faces, patch.bindings)
        self.assertEqual(len(self.inner_loop(target)), 32)
        self.assertEqual(cmds.polyInfo(target.fullPathName(), nonManifoldEdges=True), None)

    def test_triangular_hole_uses_an_interior_three_way_junction(self):
        target = self.ring_hole([(-2, 0, -1), (0, 0, -1.15), (2, 0, -1),
                                 (1.3, 0, .55), (.45, 0, 2.1), (-.95, 0, .6)])
        loop = self.inner_loop(target)
        patch = build_fill(target, loop)
        self.check_boundary(target, loop, patch)
        self.assertEqual(len(patch.faces), 3)
        center, = set(range(len(patch.points))) - patch.bindings.keys()
        self.assertTrue(all(center in face and len(face) == 4 for face in patch.faces))
        self.assertGreater(patch.points[center, 2], -.25)

    def test_wide_irregular_hole_uses_interior_rows(self):
        # A legal one-cell strip across this opening produces long thin quads.
        target = self.ring_hole([(2.75, .28, .17), (2.27, .30, 1.68), (1.42, .25, 2.15),
                                 (.53, .29, 2.73), (-.72, .28, 2.66), (-.71, .26, 2.53),
                                 (-3.07, .35, .19), (-3.04, .34, -.03), (-2.87, .31, -.25),
                                 (-1.86, .29, -2.12), (-1.66, .33, -2.48), (-.43, .24, -2.51),
                                 (1.85, .28, -2.05), (2.64, .31, -1.21)])
        loop = self.inner_loop(target)
        patch = build_fill(target, loop)
        self.check_boundary(target, loop, patch)
        self.assertGreaterEqual(len(patch.points)-len(patch.bindings), 2)
        self.assertTrue(all(len(face) == 4 for face in patch.faces))
        append_faces(target, patch.points, patch.faces, patch.bindings)
        self.assertEqual(len(self.inner_loop(target)), len(loop))
        self.assertIsNone(cmds.polyInfo(target.fullPathName(), nonManifoldEdges=True))

    def test_odd_boundary_adds_one_triangle_and_keeps_all_edges(self):
        source = cmds.polyCylinder(subdivisionsX=7, subdivisionsZ=1, constructionHistory=False)[0]
        target = path_for(cmds.listRelatives(source, shapes=True, fullPath=True)[0])
        mesh = om.MFnMesh(target)
        faces = [f"{source}.f[{i}]" for i in range(mesh.numPolygons)
                 if mesh.getPolygonNormal(i, om.MSpace.kWorld).y > .9]
        cmds.delete(faces)
        loop = self.inner_loop(target)
        patch = build_fill(target, loop)
        self.assertEqual(len(loop), 7)
        self.assertEqual(sum(len(face) == 3 for face in patch.faces), 1)
        self.assertTrue(all(len(face) in (3, 4) for face in patch.faces))
        self.check_boundary(target, loop, patch)

    def test_structured_odd_triangle_has_one_interior_triangle(self):
        corners = np.asarray([(-3., 0., -2.), (3., 0., -2.), (0., 0., 3.)])
        for counts in ((3, 3, 3), (4, 3, 4), (5, 5, 5)):
            with self.subTest(counts=counts):
                boundary = np.concatenate([np.linspace(corners[i], corners[(i+1) % 3], n+1)[:-1]
                                           for i, n in enumerate(counts)])
                target = self.ring_hole(boundary)
                loop = self.inner_loop(target)
                patch = build_fill(target, loop, snap=False)
                self.check_boundary(target, loop, patch)
                triangles = [face for face in patch.faces if len(face) == 3]
                self.assertEqual(len(triangles), 1)
                self.assertFalse(set(triangles[0]) & patch.bindings.keys())
                spans = sum(counts)//2-np.asarray(counts)
                self.assertEqual(len(patch.faces), int(spans @ np.roll(spans, 1)+spans.sum()+1))

    def test_four_side_reference_template_rotations_and_mirrors(self):
        corners = np.asarray([(-3., 0., -2.), (3., 0., -2.), (3., 0., 2.), (-3., 0., 2.)])
        counts = (4, 4, 3, 1)
        boundary = np.concatenate([np.linspace(corners[i], corners[(i+1) % 4], n+1)[:-1]
                                   for i, n in enumerate(counts)])
        for sign in (1, -1):
            for offset in range(4):
                rim = np.roll(boundary[::sign], offset, axis=0)
                axes, uv, direction, eps = parameter_plane(rim, np.empty((0, 3)))
                candidates = list(four_side_patches(rim, boundary_angles(uv, direction)))
                scores = [patch_score(item, axes, direction, eps, [[] for _ in rim]) for item in candidates]
                self.assertTrue(any(np.isfinite(scores)))
                best = candidates[int(np.argmax(scores))]
                self.assertEqual(len(best[1]), 12)
                self.assertTrue(all(len(face) == 4 for face in best[1]))
                target = self.ring_hole(rim)
                loop = self.inner_loop(target)
                self.check_boundary(target, loop, build_fill(target, loop, snap=False))

    def test_complete_four_side_atlas_has_valid_structured_candidates(self):
        corners = np.asarray([(-3., 0., -2.), (3., 0., -2.), (3., 0., 2.), (-3., 0., 2.)])
        atlas = ((5, 1, 3, 1), (4, 4, 3, 1), (4, 1, 2, 1), (4, 1, 1, 2),
                 (3, 1, 5, 1), (3, 1, 4, 4), (3, 2, 2, 3), (3, 1, 1, 1),
                 (2, 1, 4, 1), (2, 3, 3, 2), (2, 2, 1, 1), (1, 2, 4, 1),
                 (1, 1, 3, 1), (1, 1, 2, 2), (6, 1, 2, 1), (8, 1, 4, 1))
        for counts in atlas:
            with self.subTest(counts=counts):
                rim = np.concatenate([np.linspace(corners[i], corners[(i+1) % 4], n+1)[:-1]
                                      for i, n in enumerate(counts)])
                axes, uv, direction, eps = parameter_plane(rim, np.empty((0, 3)))
                scores = [patch_score(item, axes, direction, eps, [[] for _ in rim])
                          for item in four_side_patches(rim, boundary_angles(uv, direction))]
                self.assertTrue(any(np.isfinite(scores)))
                target = self.ring_hole(rim)
                loop = self.inner_loop(target)
                patch = build_fill(target, loop, snap=False)
                self.assertTrue(all(len(face) == 4 for face in patch.faces))
                self.check_boundary(target, loop, patch)

    def test_snaps_new_vertices_to_hp_and_leaves_existing_vertices_fixed(self):
        target = self.hole([(3, 3), (4, 3), (3, 4), (4, 4)])
        hp = self.plane(2, 2, 2, 2)
        cmds.move(0, .35, 0, f"{hp.fullPathName()}.vtx[4]", relative=True)
        loop = self.inner_loop(target)
        with mock.patch.object(fill_module, "Surface", wraps=fill_module.Surface) as surface:
            snapped = build_fill(target, loop, [hp])
            self.assertEqual(surface.call_count, 1)
        flat = build_fill(target, loop, [hp], snap=False)
        self.check_boundary(target, loop, snapped)
        interior, = set(range(len(snapped.points))) - snapped.bindings.keys()
        projected = om.MPoint(*snapped.points[interior])
        nearest, _ = om.MFnMesh(hp).getClosestPoint(projected, om.MSpace.kWorld)
        self.assertGreater(projected.y, .25)
        self.assertLess((projected-nearest).length(), 1e-6)
        self.assertAlmostEqual(flat.points[interior, 1], 0.)

    def test_rejects_outer_planar_rim(self):
        target = self.plane(4, 4)
        loop = self.inner_loop(target)
        with self.assertRaisesRegex(ValueError, "внешний край"):
            build_fill(target, loop)


if __name__ == "__main__":
    import maya.standalone

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    maya.standalone.initialize(name="python")
    unittest.main()
