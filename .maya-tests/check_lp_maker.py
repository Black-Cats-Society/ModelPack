"""Run with Maya 2025 mayapy.

Set LP_MAKER_REFERENCE_FBX for the exact Example_01 regression and
LP_MAKER_EXAMPLES_DIR for the automatic tests on Examples 02–11.
"""
import os
from pathlib import Path
import sys
import unittest

import numpy as np
from PySide6 import QtWidgets
from maya import standalone

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
standalone.initialize()
from maya import cmds
import maya.api.OpenMaya as om

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ModelPack_ReCurve"))
import model_pack_lp_core as core
import model_pack_lp_profile as profile
import model_pack_lp_radial as radial
import model_pack_lp_shading as shading
from model_pack_lp_maker import Panel


def mesh_fn(node):
    return om.MFnMesh(core.dag_path(node))


def world_points(fn):
    return np.array([(point.x, point.y, point.z) for point in fn.getPoints(om.MSpace.kWorld)])


class LPMaker(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)
        cmds.undoInfo(state=True)

    @unittest.skipUnless(os.environ.get("LP_MAKER_REFERENCE_FBX"), "requires Example_01.fbx")
    def test_reference_vertices_faces_uvs_shading_and_undo(self):
        path = os.environ["LP_MAKER_REFERENCE_FBX"]
        cmds.loadPlugin("fbxmaya", quiet=True)
        cmds.file(path, i=True, type="FBX")
        high, low = (next(shape for shape in cmds.ls(type="mesh", long=True)
                          if marker in shape) for marker in ("_high_", "_low_"))
        low_fn = mesh_fn(low)
        vertices = world_points(low_fn)
        faces = core._faces(low_fn)
        uvs = [list(array) for array in (*low_fn.getUVs(), *low_fn.getAssignedUVs())]
        edge_flags = shading.edge_smoothing(core.dag_path(low), authored_normals=True)
        self.assertEqual(sum(not smooth for smooth in edge_flags.values()), 56)
        cmds.delete(low.rsplit("|", 1)[0])
        source_points = world_points(mesh_fn(high))

        panel = Panel(None)
        cmds.select(high, replace=True)
        result = panel.make_lp()
        self.assertEqual(result["mode"], "reference")
        self.assertEqual(result["topology"], dict(vertices=92, faces=97, triangles=180,
                                                   quads=83, tri_faces=14))
        np.testing.assert_array_equal(world_points(mesh_fn(high)), source_points)
        self._check_reference(result["mesh"], vertices, faces, uvs, edge_flags)
        cmds.undo()
        self.assertFalse(cmds.objExists(result["name"]))
        cmds.redo()
        self._check_reference(result["mesh"], vertices, faces, uvs, edge_flags)

        high_transform = high.rsplit("|", 1)[0]
        cmds.xform(high_transform, translation=(3, -1, 5), rotation=(23, 52, 16),
                   scale=(2, 2, 2))
        matrix = core.dag_path(high).inclusiveMatrix()
        cmds.makeIdentity(high_transform, apply=True, translate=True, rotate=True, scale=True)
        moved = core.make_lp(high)
        self.assertEqual(moved["mode"], "reference")
        expected = [tuple(om.MPoint(*point) * matrix)[:3] for point in vertices]
        np.testing.assert_allclose(world_points(mesh_fn(moved["mesh"])), expected,
                                   rtol=0, atol=3e-6)
        self._check_shading(moved["mesh"], edge_flags)
        panel.deleteLater()

    def _check_reference(self, mesh, vertices, faces, uvs, edge_flags):
        fn = mesh_fn(mesh)
        np.testing.assert_allclose(world_points(fn), vertices, rtol=0, atol=1e-8)
        self.assertEqual(core._faces(fn), faces)
        self.assertEqual([list(array) for array in (*fn.getUVs(), *fn.getAssignedUVs())], uvs)
        self._check_shading(mesh, edge_flags)
        self.assertFalse(core._has_boundary(core.dag_path(mesh)))

    def _check_shading(self, mesh, expected=None):
        fn = mesh_fn(mesh)
        self.assertFalse(any(fn.isNormalLocked(i) for i in range(len(fn.getNormals()))))
        actual = {edge: smooth for edge, smooth, _, _ in shading._manifold_edges(core.dag_path(mesh))}
        numbers = fn.getNormalIds()[1]
        counts = fn.getNormalIds()[0]
        corners = shading._corner_ids(fn, counts, numbers)
        for edge, smooth, (a, b), vertices in shading._manifold_edges(core.dag_path(mesh)):
            if smooth:
                self.assertTrue(all(corners[a][v] == corners[b][v] for v in vertices),
                                f"Smooth edge {edge} has split normal IDs")
        if expected is not None:
            self.assertEqual(actual, expected)

    def test_shading_unlocks_and_rebuilds_angular_transitions(self):
        cylinder = cmds.polyCylinder(subdivisionsAxis=16, createUVs=0, ch=False)[0]
        shape = core.dag_path(cylinder).fullPathName()
        cmds.polySoftEdge(shape, angle=180, ch=False)
        cmds.polyNormalPerVertex(f"{shape}.vtx[*]", freezeNormal=True)
        source = core.dag_path(shape)
        materials = core._materials(mesh_fn(shape), source.instanceNumber())
        _, low = core._new_mesh(source, materials, "shadedCopy")
        shading.restore_shading(source, core.dag_path(low))
        fn = mesh_fn(low)
        normals = [fn.getPolygonNormal(i) for i in range(fn.numPolygons)]
        flags = [(smooth, normals[a] * normals[b])
                 for _, smooth, (a, b), _ in shading._manifold_edges(core.dag_path(low))]
        self.assertEqual(sum(not smooth for smooth, _ in flags), 32)
        self.assertTrue(all(smooth for smooth, dot in flags if dot > 0.9))
        self._check_shading(low)
        original = mesh_fn(shape)
        self.assertTrue(all(original.isNormalLocked(i) for i in range(len(original.getNormals()))))

    def test_shading_keeps_an_explicit_flat_hard_edge(self):
        plane = cmds.polyPlane(subdivisionsX=2, subdivisionsY=2, ch=False)[0]
        source = core.dag_path(plane)
        edge = next(shading._manifold_edges(source))[0]
        cmds.polySoftEdge(f"{source.fullPathName()}.e[{edge}]", angle=0, ch=False)
        materials = core._materials(mesh_fn(plane), source.instanceNumber())
        _, low = core._new_mesh(source, materials, "creasedCopy")
        shading.restore_shading(source, core.dag_path(low))
        self.assertFalse(mesh_fn(low).isEdgeSmooth(edge))
        self._check_shading(low)

    def test_shading_ignores_uv_seams(self):
        cylinder = cmds.polyCylinder(subdivisionsAxis=12, createUVs=0, ch=False)[0]
        path = core.dag_path(cylinder)
        fn = om.MFnMesh(path)
        self.assertEqual(fn.numUVs(), 0)
        no_uvs = shading.edge_smoothing(path)
        self.assertEqual(sum(not smooth for smooth in no_uvs.values()), 24)

        counts, vertices = fn.getVertices()
        # Separate all corners to create a UV seam at every shared edge.
        size = len(vertices)
        fn.setUVs(np.linspace(0.0, 1.0, size).tolist(), [0.0] * size)
        fn.assignUVs(counts, list(range(size)))
        self.assertEqual(fn.numUVs(), size)
        self.assertEqual(shading.edge_smoothing(path), no_uvs)

    def test_automatic_keeps_closed_surface_and_source(self):
        source = cmds.polyCube(sx=8, sy=8, sz=8)[0]
        original = core._faces(mesh_fn(source))
        result = core.make_lp(source)
        self.assertEqual(result["mode"], "automatic")
        self.assertLess(result["topology"]["triangles"], result["hp_tris"])
        self.assertGreater(result["topology"]["quads"], 0)
        self.assertFalse(core._has_boundary(core.dag_path(result["mesh"])))
        self.assertEqual(core._faces(mesh_fn(source)), original)
        self.assertEqual(len(cmds.ls(type="mesh")), 2)

    def test_keeps_selected_solids_as_separate_shells(self):
        parts = [cmds.polyCube(ch=False, name=f"part{index}")[0] for index in range(3)]
        cmds.xform(parts[1], translation=(0.5, 0, 0))
        cmds.xform(parts[2], translation=(4, 0, 0))
        panel = Panel(None)
        cmds.select(parts, replace=True)
        result = panel.make_lp()
        self.assertEqual(result["shells"], (3, 3))
        self.assertEqual(core._surface_topology(core.dag_path(result["mesh"])), (3, 6, 0, 0, 0))
        self.assertTrue(all(cmds.objExists(part) for part in parts))
        cmds.undo()
        self.assertFalse(cmds.objExists(result["name"]))
        cmds.redo()
        self.assertEqual(cmds.polyEvaluate(result["mesh"], shell=True), 3)
        panel.deleteLater()

    def test_keeps_coincident_open_rims_apart(self):
        pieces = []
        for direction in (-1, 1):
            part = cmds.polyCylinder(height=1, subdivisionsAxis=8,
                                     createUVs=0, constructionHistory=False)[0]
            fn = mesh_fn(part)
            points = core._points(fn)
            faces = core._faces(fn)
            cap = [f"{part}.f[{index}]" for index, face in enumerate(faces)
                   if np.allclose(points[list(face), 1], -direction * 0.5)]
            self.assertTrue(cap)
            cmds.delete(cap)
            cmds.xform(part, translation=(0, direction * 0.5, 0))
            pieces.append(part)
        result = core.make_lp(pieces)
        self.assertEqual(result["shells"], (2, 2))
        self.assertEqual(core._surface_topology(core.dag_path(result["mesh"]))[:3], (2, 2, 2))

    @unittest.skipUnless(os.environ.get("LP_MAKER_EXAMPLES_DIR"), "requires Examples 09 and 10")
    def test_reduces_open_and_closed_assemblies_shell_by_shell(self):
        directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
        cmds.loadPlugin("fbxmaya", quiet=True)
        for index, source_shells in ((9, 5), (10, 3)):
            with self.subTest(example=index):
                cmds.file(new=True, force=True)
                cmds.file((directory / f"Example_{index:02}.fbx").as_posix(), i=True, type="FBX")
                sources = cmds.ls(type="mesh", long=True)
                high = next(mesh for mesh in sources if "_high" in mesh.lower())
                artist = next(mesh for mesh in sources if "_low" in mesh.lower())
                cmds.delete(artist.rsplit("|", 1)[0])
                points = world_points(mesh_fn(high))
                faces = core._faces(mesh_fn(high))
                panel = Panel(None)
                cmds.select(high, replace=True)
                result = panel.make_lp()
                self.assertEqual(result["shells"], (source_shells, source_shells))
                self.assertLess(result["topology"]["triangles"], result["hp_tris"] * 0.40)
                final = core._surface_topology(core.dag_path(result["mesh"]))
                self.assertEqual(final, core._surface_topology(core.dag_path(high)))
                self._check_shading(result["mesh"])
                np.testing.assert_array_equal(world_points(mesh_fn(high)), points)
                self.assertEqual(core._faces(mesh_fn(high)), faces)
                self.assertEqual(len(cmds.ls(type="mesh")), 2)
                cmds.undo()
                self.assertFalse(cmds.objExists(result["name"]))
                cmds.redo()
                self.assertEqual(core._surface_topology(core.dag_path(result["mesh"])), final)
                panel.deleteLater()

    def _l_profile(self):
        # top y=1, two support strips turning 45° each, side x=1; depth z 0..2
        section = [(0, 1), (0.8, 1), (0.95, 0.95), (1, 0.8), (1, 0)]
        n = len(section)
        points = np.array([(x, y, z) for z in (0.0, 2.0) for x, y in section], float)
        faces = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
        return points, faces, [([f], [list(faces[f])]) for f in range(n - 1)]

    def test_support_band_sides_orders_strips_between_parents(self):
        import model_pack_lp_support as support
        points, faces, regions = self._l_profile()
        a, b, strips, creases = support.band_sides(points, faces, regions, [1, 2])
        self.assertEqual({a, b}, {0, 3})
        self.assertEqual(strips, [1, 2] if a == 0 else [2, 1])
        self.assertEqual(len(creases), 3)
        # the border strip has one neighbour: no chain between two parents
        self.assertIsNone(support.band_sides(points, faces, regions, [0, 1]))

    def test_support_merge_regions_unites_faces_and_traces_loops(self):
        import model_pack_lp_support as support
        points, faces, regions = self._l_profile()
        merged = support.merge_regions(points, faces, regions, [{0, 1}, {2, 3}])
        self.assertEqual(sorted(sorted(m) for m, _ in merged), [[0, 1], [2, 3]])
        self.assertTrue(all(len(loops) == 1 and len(loops[0]) == 6 for _, loops in merged))
        # an outline that branches (two triangles touching at one vertex) is refused
        bowtie = [(0, 1, 2), (0, 3, 4)]
        self.assertIsNone(support.merge_regions(
            points, bowtie, [([0], [[0, 1, 2]]), ([1], [[0, 3, 4]])], [{0, 1}]))

    def test_removes_whole_flat_quad_loops(self):
        cylinder = cmds.polyCylinder(subdivisionsAxis=16, subdivisionsHeight=12,
                                     createUVs=0, constructionHistory=False)[0]
        path = core.dag_path(cylinder)
        check = core._ShapeCheck(path)
        materials = core._materials(mesh_fn(cylinder), path.instanceNumber())
        before = cmds.polyEvaluate(cylinder, face=True)
        transform, shape = core._collapse_planar_loops(
            path, materials, "flatLoops", check, lambda *_: None)
        self.assertTrue(cmds.objExists(transform))
        topology = core._topology(shape)
        self.assertLess(topology["faces"], before / 2)
        self.assertTrue(check.accepts(shape, planar=True))
        self.assertEqual(cmds.polyEvaluate(cylinder, face=True), before)

    def test_removes_redundant_vertices_around_an_opening_despite_uv_seams(self):
        high = cmds.polyPlane(width=8, height=8, subdivisionsX=8, subdivisionsY=8,
                              createUVs=1, constructionHistory=False)[0]
        fn = mesh_fn(high)
        points = core._points(fn)
        inside = [f"{high}.f[{index}]" for index, face in enumerate(core._faces(fn))
                  if np.max(np.abs(points[list(face)])) <= 2]
        cmds.delete(inside)
        path = core.dag_path(high)
        fn = mesh_fn(high)
        counts, vertices = fn.getVertices()
        # Put a distinct UV on every corner, even along an internal flat edge.
        corner_count = len(vertices)
        fn.setUVs(np.linspace(0.0, 1.0, corner_count).tolist(),
                  np.linspace(0.0, 1.0, corner_count).tolist())
        fn.assignUVs(counts, list(range(corner_count)))
        check = core._ShapeCheck(path)
        self.assertEqual(check.topology, (1, 0, 2, 0, 0))

        panel = Panel(None)
        cmds.select(high, replace=True)
        result = panel.make_lp()
        self.assertEqual(result["topology"]["vertices"], 8)
        self.assertEqual(result["topology"]["triangles"], 8)
        self.assertTrue(check.accepts(result["mesh"], planar=True))
        cmds.undo()
        self.assertFalse(cmds.objExists(result["name"]))
        cmds.redo()
        self.assertEqual(core._topology(result["mesh"]), result["topology"])
        panel.deleteLater()

    def test_simplifies_beveled_steps_with_different_tessellations(self):
        for density, scale, bevel, dummy_uvs in ((4, 1.0, 0.012, False), (9, 3.6, 0.009, True)):
            with self.subTest(density=density, scale=scale, dummy_uvs=dummy_uvs):
                corners = np.array([(-1, -0.9), (1, -0.9), (1, 0.9), (-1, 0.9)])
                outline = np.vstack([np.linspace(a, b, density, endpoint=False)
                                     for a, b in zip(corners, np.roll(corners, -1, axis=0))])
                steps = [(0, 0.99), (bevel, 1), (0.1 - bevel, 1), (0.1, 0.99),
                         (0.1, 0.75 + bevel), (0.1 + bevel, 0.75),
                         (0.4 - bevel, 0.75), (0.4, 0.75 - bevel)]
                rows = np.vstack([np.linspace(a, b, density, endpoint=False)
                                  for a, b in zip(steps, steps[1:])] + [steps[-1:]])
                points = [(x * r * scale, y * scale, z * r * scale)
                          for y, r in rows for x, z in outline]
                width = len(outline)
                faces = [tuple(range(width))]
                for row in range(len(rows) - 1):
                    for column in range(width):
                        a = row * width + column
                        b = row * width + (column + 1) % width
                        if (row + column) % 5 == 0:
                            faces.extend(((b, a, a + width), (b, a + width, b + width)))
                        else:
                            faces.append((b, a, a + width, b + width))
                faces.append(tuple(reversed(range(len(points) - width, len(points)))))
                fn = om.MFnMesh()
                sizes = list(map(len, faces))
                fn.create([om.MPoint(*p) for p in points], sizes, [v for face in faces for v in face])
                if dummy_uvs:
                    corners = sum(sizes)
                    fn.setUVs([0.0] * corners, [0.0] * corners)
                    fn.assignUVs(sizes, list(range(corners)))
                high = om.MFnDagNode(fn.object()).fullPathName()
                cmds.polySoftEdge(high, angle=60, constructionHistory=False)
                transform = high.rsplit("|", 1)[0]
                cmds.rotate(25, -13, 41, transform)
                cmds.makeIdentity(transform, apply=True, rotate=True)
                check = core._ShapeCheck(core.dag_path(high))

                result = core.make_lp(high)
                self.assertLessEqual(result["topology"]["triangles"], 100)
                # bevels within the allowance fold into hard edges
                self.assertTrue(check.accepts(result["mesh"], check_curves=False,
                                              allowed_typical=check.size * core.BEVEL_CAP))
                self._check_shading(result["mesh"])

    @unittest.skipUnless(os.environ.get("LP_MAKER_EXAMPLES_DIR"), "requires Example_11.fbx")
    def test_reduces_fbx_facets_individually_and_together(self):
        directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
        cmds.loadPlugin("fbxmaya", quiet=True)
        cmds.file((directory / "Example_11.fbx").as_posix(), i=True, type="FBX")
        paths = cmds.ls(type="mesh", noIntermediate=True, long=True)
        highs = sorted((path for path in paths if "_high" in path),
                       key=lambda path: path.rsplit("|", 1)[0])
        cmds.delete([path.rsplit("|", 1)[0] for path in paths if "_low" in path])
        panel = Panel(None)
        original = {}
        # feature vertices are no longer welded away against a distance tolerance
        limits = [400, 60, 28, 68, 70]
        self.assertEqual(len(highs), len(limits))
        for high, limit in zip(highs, limits):
            with self.subTest(high=high):
                fn = mesh_fn(high)
                original[high] = world_points(fn), core._faces(fn)
                check = core._ShapeCheck(core.dag_path(high))
                cmds.select(high, replace=True)
                result = panel.make_lp()
                self.assertLessEqual(result["topology"]["triangles"], limit)
                self.assertTrue(check.accepts(result["mesh"], check_curves=False,
                                              allowed_typical=check.size * core.BEVEL_CAP))
                self.assertEqual(mesh_fn(result["mesh"]).getUVSetNames(), fn.getUVSetNames())
                self._check_shading(result["mesh"])
                cmds.undo()
                self.assertFalse(cmds.objExists(result["name"]))
        cmds.select(highs, replace=True)
        result = panel.make_lp()
        low = result["mesh"]
        self.assertEqual(result["shells"], (5, 5))
        self.assertLessEqual(result["topology"]["triangles"], 650)
        self.assertEqual(core._surface_topology(core.dag_path(low)), (5, 10, 0, 0, 0))
        self._check_shading(low)
        self.assertEqual(len(cmds.ls(type="mesh", noIntermediate=True)), 6)
        cmds.undo()
        self.assertFalse(cmds.objExists(result["name"]))
        cmds.redo()
        self.assertEqual(core._topology(low), result["topology"])
        self.assertEqual(len(cmds.ls(type="mesh", noIntermediate=True)), 6)
        for high, (points, faces) in original.items():
            np.testing.assert_array_equal(world_points(mesh_fn(high)), points)
            self.assertEqual(core._faces(mesh_fn(high)), faces)
        panel.deleteLater()

    @unittest.skipUnless(os.environ.get("LP_MAKER_EXAMPLES_DIR"), "requires Example_11.fbx")
    def test_reduces_the_closed_profile_while_keeping_its_caps(self):
        cmds.loadPlugin("fbxmaya", quiet=True)
        directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
        cmds.file((directory / "Example_11.fbx").as_posix(), i=True, type="FBX")
        shapes = cmds.ls(type="mesh", noIntermediate=True, long=True)
        high = next(shape for shape in shapes if shape.rsplit("|", 1)[-1] == "mesh_1_highShape")
        high_fn = mesh_fn(high)
        high_faces = core._faces(high_fn)
        high_points = world_points(high_fn)
        source_creases = shading.authored_hard_pairs(core.dag_path(high))
        check = core._ShapeCheck(core.dag_path(high))

        panel = Panel(None)
        cmds.select(high, replace=True)
        result = panel.make_lp()
        low = result["mesh"]
        self.assertLess(result["topology"]["triangles"], result["hp_tris"] / 3)
        self.assertTrue(check.accepts(low, check_curves=False))
        self._check_shading(low)
        low_fn = mesh_fn(low)
        low_faces = core._faces(low_fn)
        caps = [index for index, face in enumerate(low_faces) if len(face) != 4]
        self.assertEqual(len(caps), 2)
        rows = profile._rings(low_faces, caps)
        self.assertIsNotNone(rows)
        self.assertLessEqual(len(rows), 12)
        self.assertEqual(low_fn.getUVSetNames(), high_fn.getUVSetNames())

        # Compare the level of each authored hard ring, independently of vertex counts.
        expected_levels = np.unique(np.round(
            [high_points[first, 1] for first, _ in source_creases], 3))
        low_points = world_points(low_fn)
        actual_levels = np.unique(np.round(
            [low_points[first, 1] for first, _ in shading.authored_hard_pairs(core.dag_path(low))], 3))
        self.assertEqual(len(expected_levels), 8)
        np.testing.assert_array_equal(actual_levels, expected_levels)
        np.testing.assert_array_equal(world_points(mesh_fn(high)), high_points)
        self.assertEqual(core._faces(mesh_fn(high)), high_faces)
        cmds.undo()
        self.assertFalse(cmds.objExists(result["name"]))
        cmds.redo()
        self.assertEqual(core._faces(mesh_fn(low)), low_faces)
        panel.deleteLater()

    @unittest.skipUnless(os.environ.get("LP_MAKER_EXAMPLES_DIR"), "requires Examples 02–08")
    def test_automatic_examples_without_low_in_scene(self):
        directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
        cmds.loadPlugin("fbxmaya", quiet=True)
        for index in range(2, 9):
            with self.subTest(example=index):
                cmds.file(new=True, force=True)
                cmds.file((directory / f"Example_{index:02}.fbx").as_posix(), i=True, type="FBX")
                shapes = cmds.ls(type="mesh", long=True)
                high = next(shape for shape in shapes if "_high_" in shape.lower())
                low = next(shape for shape in shapes if "_low_" in shape.lower())
                artist_triangles = cmds.polyEvaluate(low, triangle=True)
                artist_path = core.dag_path(low)
                artist_flags = shading.edge_smoothing(artist_path, authored_normals=True)
                inferred_flags = shading.edge_smoothing(artist_path)
                agree = sum(flag == inferred_flags[edge] for edge, flag in artist_flags.items())
                self.assertGreaterEqual(agree, len(artist_flags) * 0.95)
                before = mesh_fn(high)
                vertices, faces = world_points(before), core._faces(before)
                check = core._ShapeCheck(core.dag_path(high))
                if index == 4:
                    arch_points = self._arch_points(before, check)
                    artist_arch_error = self._arch_error(low, arch_points)
                cmds.delete(low.rsplit("|", 1)[0])
                if index == 6:
                    panel = Panel(None)
                    cmds.select(high, replace=True)
                    result = panel.make_lp()
                else:
                    result = core.make_lp(high)
                topology = result["topology"]
                print(f"Example_{index:02}: {result['hp_tris']} -> {topology['triangles']} triangles"
                      f" (artist {artist_triangles})", flush=True)
                self.assertEqual(result["mode"], "automatic")
                self.assertLess(topology["triangles"], result["hp_tris"])
                self.assertEqual(topology["quads"] + topology["tri_faces"], topology["faces"])
                # Points on straight edges may move the Low up to STRAIGHT_CAP
                # tolerances off the High (approved for bevel folds of the High).
                self.assertTrue(check.accepts(
                    result["mesh"], check_curves=False,
                    allowed_peak=check.diagonal * core.SIMPLIFY_TOL * core.STRAIGHT_CAP,
                    allowed_typical=check.size * core.BEVEL_CAP))
                self._check_shading(result["mesh"])
                if index == 4:
                    # wider chamfers and roundings keep their segments
                    self.assertLessEqual(topology["triangles"], artist_triangles * 1.45)
                    arch_error = self._arch_error(result["mesh"], arch_points)
                    # 95th percentile / worst sample (user-approved 1.35: the worst sits
                    # where a support strip bent 9.5° joins its face at the end of the arch)
                    np.testing.assert_array_less(arch_error, artist_arch_error * np.array((1.10, 1.35)))
                if index == 6:
                    self._check_round_sections(high, result["mesh"])
                    cmds.undo()
                    self.assertFalse(cmds.objExists(result["name"]))
                    cmds.redo()
                    self._check_round_sections(high, result["mesh"])
                    self._check_shading(result["mesh"])
                    panel.deleteLater()
                self.assertEqual(core._faces(mesh_fn(high)), faces)
                np.testing.assert_array_equal(world_points(mesh_fn(high)), vertices)
                self.assertEqual(len(cmds.ls(type="mesh")), 2)

    @unittest.skipUnless(os.environ.get("LP_MAKER_EXAMPLES_DIR"), "requires Example3.ma")
    def test_removes_support_loops_of_example3_bracket(self):
        directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
        cmds.file((directory / "Example3.ma").as_posix(), open=True, force=True)
        high = cmds.ls("mesh_4_highShape", long=True)[0]
        points, faces = world_points(mesh_fn(high)), core._faces(mesh_fn(high))
        meshes = len(cmds.ls(type="mesh", noIntermediate=True))
        result = core.make_lp(high.rsplit("|", 1)[0])
        print(f"Example3 pair 4: {result['topology']['triangles']} triangles", flush=True)
        self.assertLess(result["topology"]["triangles"], 124)       # 0.1.181: 124, artist: 22
        low = world_points(mesh_fn(result["mesh"]))
        distance = np.min(np.linalg.norm(low[:, None] - points[None], axis=-1), axis=1)
        self.assertLess(distance.max(), 1e-5)                       # no vertex moved
        np.testing.assert_array_equal(world_points(mesh_fn(high)), points)
        self.assertEqual(core._faces(mesh_fn(high)), faces)
        self.assertEqual(len(cmds.ls(type="mesh", noIntermediate=True)), meshes + 1)

    def _bevelled_cube(self):
        # extra edges across the faces, so that the Low has something to remove
        cube = cmds.polyCube(width=10, height=10, depth=10, subdivisionsX=2, subdivisionsY=2,
                             subdivisionsZ=2, constructionHistory=False)[0]
        edges = om.MItMeshEdge(core.dag_path(cube))
        fn, corners = mesh_fn(cube), []
        while not edges.isDone():
            a, b = edges.getConnectedFaces()
            if fn.getPolygonNormal(a) * fn.getPolygonNormal(b) < 0.5:
                corners.append(f"{cube}.e[{edges.index()}]")
            edges.next()
        cmds.polyBevel3(corners, fraction=0.01, segments=2, constructionHistory=False)
        cmds.polySoftEdge(cube, angle=180, constructionHistory=False)
        return cube

    def test_support_loops_are_removed_up_to_their_ends(self):
        cube = self._bevelled_cube()
        path = core.dag_path(cube)
        materials = core._materials(mesh_fn(cube), path.instanceNumber())
        _, shape = core._feature_low(path, materials, "loopEnds", core._ShapeCheck(path),
                                     lambda *_: None, support=True)
        # only the middle edge of each two-segment bevel stays; at each of the 8 corners
        # its 3 ends and the centre of the corner patch where they meet (104 without)
        self.assertEqual(core._topology(shape)["vertices"], 32)

    def test_support_removal_rejected_by_shape_check_falls_back(self):
        cube = self._bevelled_cube()
        path = core.dag_path(cube)
        materials = core._materials(mesh_fn(cube), path.instanceNumber())

        def cleanup(name):
            transform, shape = core._feature_cleanup(path, materials, name, core._ShapeCheck(path),
                                                     lambda *_: None)
            return core._faces(mesh_fn(shape)), world_points(mesh_fn(shape))

        original, accepts = core._feature_quads, core._ShapeCheck.accepts
        calls, checks = [], []

        def quads(*args, **kwargs):
            calls.append(kwargs.get("support", True))
            return original(*args, **kwargs)

        try:
            core._feature_quads = lambda *a, **k: quads(*a, **{**k, "support": False})
            expected = cleanup("plainLow")
            calls.clear()
            core._feature_quads = quads
            core._ShapeCheck.accepts = (lambda check, *a, **k:
                                        bool(checks.append(1)) or (len(checks) > 1 and accepts(check, *a, **k)))
            faces, coords = cleanup("fallbackLow")
        finally:
            core._feature_quads, core._ShapeCheck.accepts = original, accepts
        self.assertEqual(calls, [True, False])
        self.assertEqual(faces, expected[0])
        np.testing.assert_allclose(coords, expected[1], atol=1e-6)

    def test_support_removal_keeps_both_materials(self):
        cube = self._bevelled_cube()
        shader = cmds.shadingNode("lambert", asShader=True)
        group = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name="sideSG")
        cmds.connectAttr(f"{shader}.outColor", f"{group}.surfaceShader")
        side = [f"{cube}.f[{i}]" for i in range(cmds.polyEvaluate(cube, face=True))
                if float(cmds.polyInfo(f"{cube}.f[{i}]", faceNormals=True)[0].split()[-3]) > 0.999]
        cmds.sets(side, edit=True, forceElement=group)
        result = core.make_lp(cube)
        self.assertEqual(set(cmds.listSets(object=result["mesh"], type=1) or []),
                         {"initialShadingGroup", group})

    def _arch_points(self, source, check):
        points = core._points(source)
        minimum, spans = points.min(axis=0), np.ptp(points, axis=0)
        arch_samples = []
        for position in check.curves:
            _, height, depth = (position - minimum) / spans
            if 0.75 < height < 0.94 and 0.64 < depth < 0.89:
                arch_samples.append(om.MPoint(*position))
        self.assertGreater(len(arch_samples), 30)
        return arch_samples

    def _arch_error(self, low, arch_samples):
        intersector = om.MMeshIntersector()
        intersector.create(mesh_fn(low).object())
        offsets = [(om.MPoint(intersector.getClosestPoint(point).point) - point).length()
                   for point in arch_samples]
        return np.percentile(offsets, (95, 100))

    def _check_round_sections(self, high, low):
        source = mesh_fn(high)
        border = radial._ordered_border(core._faces(source))
        center, u, v, axis, _ = radial._circular_frame(core._points(source)[border])
        points = core._points(mesh_fn(low)) - center
        x, y, depth = points @ u, points @ v, points @ axis
        radii = np.hypot(x, y)
        labels = np.round(np.column_stack((depth, radii)), 4)
        _, rings, counts = np.unique(labels, axis=0, return_inverse=True, return_counts=True)
        self.assertEqual(set(counts), {1, 8, 16, 24})
        self.assertLess(len(points), source.numVertices * 0.7)
        for index, count in enumerate(counts):
            if count == 1:
                continue
            mask = rings == index
            angles = np.sort(np.arctan2(y[mask], x[mask]))
            np.testing.assert_allclose(np.diff(np.r_[angles, angles[0] + 2 * np.pi]),
                                       2 * np.pi / count, rtol=0, atol=6e-5)
            self.assertLess(np.ptp(radii[mask]), 1e-6)
            self.assertLess(np.ptp(depth[mask]), 1e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
