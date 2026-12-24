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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ModelPack"))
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

    def _l_profile(self, section=((0, 1), (0.8, 1), (0.95, 0.95), (1, 0.8), (1, 0))):
        # top y=1, two strips between, side x=1; depth z 0..2. The default is a rounding.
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

    def test_support_loops_are_merged_but_roundings_stay(self):
        # support strips bend 3° off their faces, the corner between them takes 84°
        cage = self._l_profile(((0, 1), (0.9, 1), (0.995, 0.995), (1, 0.9), (1, 0)))
        for (points, faces, regions), support in ((cage, True), (self._l_profile(), False)):
            with self.subTest(support=support):
                result, moved = core._without_support_loops(points, faces, regions, [[1, 2]], None)
                self.assertEqual(len(result), 2 if support else 4)
                self.assertEqual(moved, {} if support else {k: k for k in range(4)})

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

    def test_roundings_fold_instead_of_merging_as_support_loops(self):
        cube = self._bevelled_cube()
        path = core.dag_path(cube)
        materials = core._materials(mesh_fn(cube), path.instanceNumber())
        _, shape = core._feature_low(path, materials, "loopEnds", core._ShapeCheck(path),
                                     lambda *_: None, support=True)
        # a two-segment round bevel is a rounding, not support loops: it folds as
        # without support removal (merged into the faces it left 32 vertices, bent)
        self.assertEqual(core._topology(shape)["vertices"], 48)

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
            _, shape = core._feature_low(path, materials, "plainLow", core._ShapeCheck(path),
                                         lambda *_: None, support=False)
            expected = core._faces(mesh_fn(shape)), world_points(mesh_fn(shape))
            core._feature_quads = quads
            core._ShapeCheck.accepts = (lambda check, *a, **k:
                                        bool(checks.append(1)) or (len(checks) > 2 and accepts(check, *a, **k)))
            faces, coords = cleanup("fallbackLow")
        finally:
            core._feature_quads, core._ShapeCheck.accepts = original, accepts
        self.assertEqual(calls, [True, False])
        self.assertEqual(faces, expected[0])
        np.testing.assert_allclose(coords, expected[1], atol=1e-6)

    def test_points_reduce_a_subdivided_cube_to_its_corners(self):
        cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                             subdivisionsZ=4, constructionHistory=False)[0]
        result = core.make_lp(cube)
        self.assertEqual(result["topology"]["vertices"], 8)
        self.assertEqual(result["topology"]["quads"], 6)

    def _open_box(self, crack=False):
        """Subdivided box without a bottom; crack: one edge is split on one side only."""
        cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                             subdivisionsZ=4, constructionHistory=False)[0]
        fn = mesh_fn(cube)
        points = [om.MPoint(point) for point in fn.getPoints()]
        faces = [list(face) for face in core._faces(fn)
                 if any(points[vertex].y > -1.99 for vertex in face)]
        if crack:
            top = next(face for face in faces if all(points[v].y > 1.99 and abs(points[v].x) < 1.01
                                                     and abs(points[v].z) < 1.01 for v in face))
            points.append(om.MPoint((om.MVector(points[top[0]]) + om.MVector(points[top[1]])) / 2))
            top.insert(1, len(points) - 1)
        used = sorted({vertex for face in faces for vertex in face})
        index = {vertex: number for number, vertex in enumerate(used)}
        node = cmds.createNode("transform", name="open")
        om.MFnMesh().create([points[vertex] for vertex in used], [len(face) for face in faces],
                            [index[vertex] for face in faces for vertex in face],
                            parent=om.MSelectionList().add(node).getDependNode(0))
        cmds.sets(node, edit=True, forceElement="initialShadingGroup")
        cmds.delete(cube)
        return node

    def test_straight_crack_in_the_high_does_not_block_the_clean_low(self):
        plain = core.make_lp(self._open_box(), loop_first=False)["topology"]
        high = self._open_box(crack=True)
        self.assertEqual(core._surface_topology(core.dag_path(high))[:3], (1, 0, 2))
        self.assertEqual(core._surface_topology(core.dag_path(high), seal=True)[:3], (1, 1, 1))
        result = core.make_lp(high, loop_first=False)
        self.assertEqual(result["topology"], plain)
        self.assertEqual(core._surface_topology(core.dag_path(result["mesh"]))[:3], (1, 1, 1))
        # An opening with area is still part of the shape.
        check = core._ShapeCheck(core.dag_path(high))
        cmds.delete(high + ".f[0]")
        self.assertFalse(check.accepts(high))

    def test_low_folded_over_the_flat_high_is_rejected(self):
        high = cmds.polyPlane(width=4, height=4, subdivisionsX=4, subdivisionsY=4,
                              constructionHistory=False)[0]
        low = cmds.duplicate(high)[0]
        check = core._ShapeCheck(core.dag_path(high))
        self.assertTrue(check.accepts(low, check_curves=False))
        cmds.move(1.5, 0, 0, low + ".vtx[12]", relative=True)  # stays on the High, flips its faces
        self.assertFalse(check.accepts(low, check_curves=False))
        # The same folds in the High are not a defect of the Low.
        self.assertTrue(core._ShapeCheck(core.dag_path(low)).accepts(low, check_curves=False))

    def test_panel_triangulates_and_replaces_the_high_in_place(self):
        cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                             subdivisionsZ=4, name="box", constructionHistory=False)[0]
        cmds.xform(cube, translation=(3, 1, -2), rotation=(0, 30, 0))
        before = world_points(mesh_fn(cube))
        panel = Panel(None)
        try:
            panel.triangulate.setChecked(True)
            panel.duplicate.setChecked(False)
            cmds.select(cube, replace=True)
            result = panel.make_lp()
        finally:
            panel.triangulate.setChecked(False)
            panel.duplicate.setChecked(True)
        self.assertEqual(cmds.ls(type="mesh", noIntermediate=True, long=True), [result["mesh"]])
        self.assertEqual(result["name"], "|box")
        self.assertEqual(result["mesh"], "|box|boxShape")
        self.assertEqual((result["topology"]["faces"], result["topology"]["quads"]), (6, 6))
        after = world_points(mesh_fn(cube))
        np.testing.assert_allclose(after.min(axis=0), before.min(axis=0), atol=1e-5)
        np.testing.assert_allclose(after.max(axis=0), before.max(axis=0), atol=1e-5)
        cmds.undo()
        self.assertEqual(mesh_fn(cube).numVertices, len(before))

    def test_replacing_a_high_with_history_removes_its_old_mesh(self):
        def meshes():
            return sorted(cmds.ls(type="mesh", long=True))

        panel = Panel(None)
        panel.duplicate.setChecked(False)
        self.addCleanup(lambda: panel.duplicate.setChecked(True))
        for region in (False, True):
            cmds.file(new=True, force=True)
            boxes = []
            for number in range(1 if region else 2):
                boxes.append(cmds.polyCube(subdivisionsX=6, subdivisionsY=6, subdivisionsZ=6,
                                           constructionHistory=False)[0])
                cmds.polyExtrudeFacet(boxes[-1] + ".f[10]", localTranslateZ=0.4)
                cmds.move(8 * number, 0, 0, boxes[-1])
            before = meshes()
            self.assertEqual(len(before), 2 * len(boxes))
            cmds.select(boxes[0] + ".f[36:71]" if region else boxes, replace=True)
            result = panel.make_lp()
            self.assertEqual(meshes(), [result["mesh"]])
            self.assertFalse([box for box in boxes[1:] if cmds.objExists(box)])
            cmds.undo()
            self.assertEqual(meshes(), before)
            cmds.redo()
            self.assertEqual(meshes(), [result["mesh"]])

        # An original mesh that still drives another object stays.
        cmds.file(new=True, force=True)
        box = cmds.polyCube(subdivisionsX=6, subdivisionsY=6, subdivisionsZ=6, constructionHistory=False)[0]
        cmds.polyExtrudeFacet(box + ".f[10]", localTranslateZ=0.4)
        original = next(shape for shape in cmds.listRelatives(box, shapes=True, fullPath=True)
                        if cmds.getAttr(shape + ".intermediateObject"))
        user = cmds.createNode("mesh")
        cmds.connectAttr(original + ".worldMesh[0]", user + ".inMesh")
        cmds.select(box, replace=True)
        panel.make_lp()
        self.assertTrue(cmds.objExists(original))
        self.assertEqual(cmds.polyEvaluate(user, vertex=True), 218)

    def test_repeated_cleanups_of_one_mesh_undo_and_redo_step_by_step(self):
        for in_place in (False, True):
            cmds.file(new=True, force=True)
            parts = [cmds.polyCube(width=2, height=2, depth=2, subdivisionsX=3, subdivisionsY=3,
                                   subdivisionsZ=3, constructionHistory=False)[0] for _ in range(2)]
            cmds.move(4, 0, 0, parts[1])
            # Two shells: a shell that cannot shrink further is copied, so repeats succeed.
            cube = cmds.polyUnite(parts, name="box", constructionHistory=False)[0]
            panel = Panel(None)
            states = [(cmds.ls(dagObjects=True, long=True), mesh_fn(cube).numVertices)]
            try:
                panel.duplicate.setChecked(not in_place)
                for strictness in (10, 5, 1):
                    panel.strictness.setValue(strictness)
                    cmds.undoInfo(stateWithoutFlush=False)  # keep the selection out of the queue
                    cmds.select(cube, replace=True)
                    cmds.undoInfo(stateWithoutFlush=True)
                    panel.make_lp()
                    states.append((cmds.ls(dagObjects=True, long=True), mesh_fn(cube).numVertices))
            finally:
                panel.duplicate.setChecked(True)
            for state in reversed(states[:-1]):
                cmds.undo()
                self.assertEqual((cmds.ls(dagObjects=True, long=True), mesh_fn(cube).numVertices),
                                 state, f"undo, in_place={in_place}")
            for state in states[1:]:
                cmds.redo()
                self.assertEqual((cmds.ls(dagObjects=True, long=True), mesh_fn(cube).numVertices),
                                 state, f"redo, in_place={in_place}")

    def test_failed_repeat_cleanup_leaves_no_undo_step(self):
        cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                             subdivisionsZ=4, name="box", constructionHistory=False)[0]
        source = mesh_fn(cube).numVertices
        panel = Panel(None)
        try:
            panel.duplicate.setChecked(False)
            for _ in range(2):  # the second run has nothing left to reduce and fails
                cmds.select(cube, replace=True)
                panel.run()
        finally:
            panel.duplicate.setChecked(True)
        self.assertEqual(mesh_fn(cube).numVertices, 8)
        self.assertIn("Не удалось", panel.status.text())
        cmds.undo()  # the select above
        cmds.undo()
        self.assertEqual(mesh_fn(cube).numVertices, source)

    def _region_box(self):
        cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                             subdivisionsZ=4, name="box", constructionHistory=False)[0]
        cmds.xform(cube, translation=(3, 1, -2), rotation=(0, 30, 0), scale=(1, 2, 1))
        shape = core.dag_path(cube).fullPathName()
        fn = mesh_fn(cube)
        top = [i for i in range(fn.numPolygons) if fn.getPolygonNormal(i).y > 0.9]
        return cube, shape, top

    @staticmethod
    def _polygons(node):
        """World loop of every polygon -> (shader, its hard edges), comparable across rebuilds."""
        path = core.dag_path(node)
        fn = om.MFnMesh(path)
        pts = [tuple(p) for p in np.round(world_points(fn), 4)]
        shaders, face_shaders = core._materials(fn, path.instanceNumber())
        hard = {frozenset((pts[a], pts[b])) for a, b in
                (fn.getEdgeVertices(e) for e in range(fn.numEdges) if not fn.isEdgeSmooth(e))}
        out = {}
        for index in range(fn.numPolygons):
            loop = list(fn.getPolygonVertices(index))
            edges = {frozenset((pts[a], pts[b])) for a, b in zip(loop, loop[1:] + loop[:1])}
            shader = shaders[face_shaders[index]] if face_shaders[index] >= 0 else None
            out[tuple(sorted(pts[v] for v in loop))] = (shader, frozenset(edges & hard))
        return out

    def test_region_cleans_only_selected_faces_and_keeps_its_border(self):
        cube, shape, top = self._region_box()
        before = self._polygons(cube)
        fn = mesh_fn(cube)
        pts = [tuple(p) for p in np.round(world_points(fn), 4)]
        region = {tuple(sorted(pts[v] for v in fn.getPolygonVertices(i))) for i in top}
        outside = {loop: value for loop, value in before.items() if loop not in region}
        cmds.select([f"{shape}.f[{i}]" for i in top], replace=True)
        self.assertEqual(core.region_faces(cmds.ls(selection=True)), (shape, top))
        cmds.undoInfo(openChunk=True)  # the panel's chunk
        try:
            result = core.clean_region(shape, top)
        finally:
            cmds.undoInfo(closeChunk=True)
        self.assertEqual(result["name"], "|box")
        self.assertEqual(result["before"], 16)
        self.assertLess(result["after"], 16)
        after = self._polygons(result["name"])
        self.assertEqual({loop: after.get(loop) for loop in outside}, outside)
        fn = mesh_fn(result["name"])
        self.assertEqual(fn.numVertices, 98 - 9)
        self.assertEqual(fn.numPolygons, len(outside) + result["after"])
        self.assertFalse(cmds.polyInfo(result["mesh"], nonManifoldEdges=True))
        self.assertEqual(cmds.polyEvaluate(result["mesh"], shell=True), 1)
        self.assertFalse(core._has_boundary(core.dag_path(result["mesh"])))
        cmds.undo()
        self.assertEqual(mesh_fn(cube).numPolygons, 96)

    def test_region_converts_vertices_and_edges_without_growing(self):
        cube, shape, top = self._region_box()
        faces = [f"{shape}.f[{i}]" for i in top]
        cmds.select(cmds.polyListComponentConversion(faces, toVertex=True), replace=True)
        self.assertEqual(core.region_faces(cmds.ls(selection=True)), (shape, top))
        cmds.select(cmds.polyListComponentConversion(faces, toEdge=True), replace=True)
        self.assertEqual(core.region_faces(cmds.ls(selection=True)), (shape, top))
        cmds.select(cube, replace=True)
        self.assertIsNone(core.region_faces(cmds.ls(selection=True)))
        other = cmds.polyCube(constructionHistory=False)[0]
        cmds.select([faces[0], f"{other}.f[0]"], replace=True)
        with self.assertRaisesRegex(ValueError, "одного меша"):
            core.region_faces(cmds.ls(selection=True))

    def test_region_keeps_outside_hard_edges_materials_and_ngons(self):
        cube, shape, top = self._region_box()
        fn = mesh_fn(cube)
        bottom = [i for i in range(fn.numPolygons) if fn.getPolygonNormal(i).y < -0.9]
        side = next(i for i in range(fn.numPolygons) if fn.getPolygonNormal(i).x > 0.9)
        shader = cmds.shadingNode("lambert", asShader=True)
        group = cmds.sets(renderable=True, noSurfaceShader=True, empty=True)
        cmds.connectAttr(shader + ".outColor", group + ".surfaceShader")
        cmds.sets(f"{shape}.f[{side}]", edit=True, forceElement=group)
        cmds.polySoftEdge([f"{shape}.f[{i}]" for i in bottom], angle=0, constructionHistory=False)
        shared = set(fn.getPolygonVertices(bottom[0])) & set(fn.getPolygonVertices(bottom[1]))
        edge = next(e for e in range(fn.numEdges) if set(fn.getEdgeVertices(e)) == shared)
        cmds.polyDelEdge(f"{shape}.e[{edge}]", cleanVertices=False, constructionHistory=False)
        fn = mesh_fn(cube)
        top = [i for i in range(fn.numPolygons) if fn.getPolygonNormal(i).y > 0.9]
        before = self._polygons(cube)
        pts = [tuple(p) for p in np.round(world_points(fn), 4)]
        region = {tuple(sorted(pts[v] for v in fn.getPolygonVertices(i))) for i in top}
        outside = {loop: value for loop, value in before.items() if loop not in region}
        self.assertTrue(any(len(loop) > 4 for loop in outside))
        result = core.clean_region(shape, top, triangulate=True)
        after = self._polygons(result["name"])
        self.assertEqual({loop: after.get(loop) for loop in outside}, outside)

    def test_region_does_not_merge_coincident_vertices_outside(self):
        planes = []
        for offset in (0, 2):
            plane = cmds.polyPlane(width=2, height=2, subdivisionsX=4, subdivisionsY=4,
                                   constructionHistory=False)[0]
            cmds.move(offset, 0, 0, plane)
            planes.append(plane)
        sheet = cmds.polyUnite(planes, name="sheet", constructionHistory=False)[0]
        shape = core.dag_path(sheet).fullPathName()
        fn = mesh_fn(sheet)
        first = [i for i in range(fn.numPolygons)
                 if np.mean(world_points(fn)[list(fn.getPolygonVertices(i)), 0]) < 1]
        result = core.clean_region(shape, first)
        self.assertEqual(cmds.polyEvaluate(result["mesh"], shell=True), 2)

    def test_region_welds_to_its_own_shell_at_a_coincident_rim(self):
        planes = []
        for offset in (0, 2):
            plane = cmds.polyPlane(width=2, height=2, subdivisionsX=4, subdivisionsY=4,
                                   constructionHistory=False)[0]
            cmds.move(offset, 0, 0, plane)
            planes.append(plane)
        sheet = cmds.polyUnite(planes, name="sheet", constructionHistory=False)[0]
        shape = core.dag_path(sheet).fullPathName()
        fn = mesh_fn(sheet)
        pts = world_points(fn)
        # second sheet, touching the rim it shares (by position only) with the first
        region = [i for i in range(fn.numPolygons)
                  if 1 < pts[list(fn.getPolygonVertices(i)), 0].mean() < 2.5
                  and pts[list(fn.getPolygonVertices(i)), 2].mean() < 0.5]
        result = core.clean_region(shape, region)
        self.assertEqual(cmds.polyEvaluate(result["mesh"], shell=True), 2)
        self.assertFalse(cmds.polyInfo(result["mesh"], nonManifoldEdges=True))

    def test_region_keeps_a_soft_seam_soft(self):
        cube, shape, top = self._region_box()
        cmds.polySoftEdge(cube, angle=180, constructionHistory=False)
        result = core.clean_region(shape, top)
        fn = mesh_fn(result["name"])
        self.assertTrue(all(fn.isEdgeSmooth(e) for e in range(fn.numEdges)))

    def test_region_from_uvs_and_vertex_faces(self):
        cube, shape, top = self._region_box()
        faces = [f"{shape}.f[{i}]" for i in top]
        for target in ("toUV", "toVertexFace"):
            cmds.select(cmds.polyListComponentConversion(faces, **{target: True}), replace=True)
            self.assertEqual(core.region_faces(cmds.ls(selection=True)), (shape, top), target)

    def test_region_of_a_whole_shell_needs_no_seam(self):
        cube, shape, _ = self._region_box()
        cmds.group(cube, name="grp")
        copy = core.clean_region("|grp" + shape, list(range(96)), in_place=False)
        self.assertEqual(copy["name"], "|grp|box_LP")
        result = core.clean_region("|grp" + shape, list(range(96)))
        self.assertEqual(result["topology"]["vertices"], 8)

    def test_panel_cleans_the_selected_region_in_one_undo_step(self):
        cube, shape, top = self._region_box()
        panel = Panel(None)
        try:
            panel.duplicate.setChecked(False)
            cmds.select([f"{shape}.f[{i}]" for i in top], replace=True)
            panel.make_lp()
        finally:
            panel.duplicate.setChecked(True)
        self.assertRegex(panel.status.text().splitlines()[0], r"^Участок: 16 → \d+ полигонов$")
        self.assertEqual(mesh_fn(cube).numVertices, 89)
        cmds.undo()
        self.assertEqual(mesh_fn(cube).numPolygons, 96)

    def test_region_with_nothing_to_reduce_leaves_mesh_untouched(self):
        cube = cmds.polyCube(name="box", constructionHistory=False)[0]
        shape = core.dag_path(cube).fullPathName()
        with self.assertRaisesRegex(ValueError, "Не удалось сократить участок"):
            core.clean_region(shape, [0])
        self.assertEqual(mesh_fn(cube).numPolygons, 6)
        self.assertEqual(cmds.ls(type="mesh"), ["boxShape"])

    def test_triangulates_ngons_and_bad_quads_only(self):
        cylinder = cmds.polyCylinder(subdivisionsAxis=8, subdivisionsCaps=0,
                                     constructionHistory=False)[0]
        topology = core.finish_low(cylinder, {"name": cylinder}, triangulate=True)["topology"]
        self.assertEqual((topology["quads"], topology["tri_faces"], topology["faces"]), (8, 12, 20))
        square = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
        self.assertFalse(core.bad_quad(square))
        self.assertTrue(core.bad_quad([(0, 0, 0), (1, 0, 0), (0.3, 0.3, 0), (0, 1, 0)]))  # concave
        self.assertFalse(core.bad_quad([(0, 0, 0), (1, 0, 0), (1, 1, 0.5), (0, 1, 0)]))  # non-planar
        self.assertTrue(core.bad_quad([(0, 0, 0), (1, 0, 0), (2, 0.1, 0), (0, 1, 0)]))  # sliver corner

    def test_pairs_triangles_into_quads_but_not_across_features(self):
        V = [(0, 0, 0), (1, 0, 0), (1, 1, 0.05), (0, 1, 0)]
        tris = [(0, 1, 2), (0, 2, 3)]
        polygons, labels = core.pair_triangles(V, tris, [0, 0], set(), 8.0)
        self.assertEqual([len(p) for p in polygons], [4])
        self.assertEqual(len(core.pair_triangles(V, tris, [0, 0], {(2, 0)}, 8.0)[0]), 2)
        self.assertEqual(len(core.pair_triangles(V, tris, [0, 1], set(), 8.0)[0]), 2)
        self.assertEqual(len(core.pair_triangles([(0, 0, 0), (1, 0, 0), (1, 1, 1), (0, 1, 0)],
                                                 tris, [0, 0], set(), 8.0)[0]), 2)

    def test_loop_first_keeps_complete_cross_sections_and_protected_rows(self):
        from model_pack_lp_loops import loop_first
        sides, rings = 12, 9
        angles = np.arange(sides) * 2 * np.pi / sides
        points = np.array([(np.cos(a), np.sin(a), z) for z in range(rings) for a in angles])
        faces = [(z*sides+i, z*sides+j, (z+1)*sides+j, (z+1)*sides+i)
                 for z in range(rings-1) for i in range(sides)
                 for j in [(i+1) % sides]]
        locked = {(3*sides, 3*sides+1)}
        low = loop_first(points, faces, 1e-6, locked, {6*sides})
        self.assertTrue(low)
        self.assertTrue(all(len(face) == 4 for face in low))
        self.assertEqual({i for face in low for i in face},
                         {z*sides+i for z in (0, 3, 6, 8) for i in range(sides)})

    def test_loop_first_protects_short_rows_and_corners(self):
        from model_pack_lp_loops import loop_first
        points = np.array([(x, y, 0.) for x in range(4) for y in range(4)])
        faces = [(i, i+1, i+5, i+4) for i in range(12) if i % 4 != 3]
        self.assertIsNone(loop_first(points, faces, 0.1))

    def test_strictness_sphere_and_shape_limits(self):
        high = cmds.polySphere(sx=24, sy=16, constructionHistory=False)[0]
        original = world_points(mesh_fn(high))
        counts = []
        for level in (1, 5, 10):
            low = core.make_lp(high, strictness=level)
            path = core.dag_path(low["mesh"])
            self.assertEqual(core._surface_topology(path), (1, 2, 0, 0, 0))
            self.assertFalse(cmds.polyInfo(low["mesh"], laminaFaces=True))
            fn = om.MFnMesh(path)
            check = core._ShapeCheck(core.dag_path(high), level)
            # Independent upper bounds for two-way surface error at each setting.
            typical, peak = {1: (.0121, .024), 5: (.0081, .020), 10: (.0045, .011)}[level]
            self.assertTrue(core._within_tolerance(
                check.surface, core._surface(fn, core._points(fn)),
                check.diagonal * typical, check.diagonal * peak))
            counts.append(low["topology"]["triangles"])
            cmds.delete(low["name"])
        self.assertLess(counts[0], counts[1])
        self.assertLess(counts[1], counts[2])
        self.assertLess(counts[2], 720)
        np.testing.assert_array_equal(original, world_points(mesh_fn(high)))

    def test_loose_strictness_still_rejects_damage(self):
        high = cmds.polySphere(sx=24, sy=16, constructionHistory=False)[0]
        low = cmds.duplicate(high)[0]
        check = core._ShapeCheck(core.dag_path(high), 1)
        cmds.move(0, 1, 0, low + ".vtx[20]", relative=True)
        self.assertFalse(check.accepts(low, check_curves=False))
        cmds.delete(low + ".f[10]")
        self.assertFalse(check.accepts(low, check_curves=False))

    def test_strictness_keeps_more_of_a_rounded_edge(self):
        counts = []
        for strictness in (1, 10):
            cube = cmds.polyCube(width=10, height=10, depth=10, constructionHistory=False)[0]
            cmds.polyBevel3(f"{cube}.e[0]", fraction=0.6, segments=8, constructionHistory=False)
            cmds.polySoftEdge(cube, angle=180, constructionHistory=False)
            counts.append(core.make_lp(cube, strictness=strictness)["topology"]["triangles"])
            cmds.delete(cube)
        self.assertLess(counts[0], counts[1])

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
