import unittest
from time import perf_counter

from maya import cmds
from maya.api import OpenMaya as om

from model_pack_draft.core import path_for
from model_pack_retop import HPCache, HPIndex, Viewport


class HPReferences(unittest.TestCase):
    def test_reuse_and_invalidation(self):
        cmds.file(new=True, force=True)
        cache = HPCache()
        self.addCleanup(cache.clear)
        plane = cmds.polyPlane(sx=500, sy=500, ch=False)[0]
        path = path_for(cmds.listRelatives(plane, shapes=True)[0])
        other = path_for(cmds.listRelatives(cmds.polyCube()[0], shapes=True)[0])
        points = {i: om.MPoint(i/250, .001, 0) for i in range(100)}

        def project():
            return Viewport.snap_edit_positions(points, [cache.get(path).surface()])

        start = perf_counter()
        first = project()
        cold = perf_counter() - start
        index = cache.get(path)
        second = cache.get(other)
        start = perf_counter()
        for _ in range(20):
            warm = project()
        print('250k quads, 100 points, first %.3f ms, repeat %.3f ms' %
              (cold*1000, (perf_counter()-start)*50))
        self.assertIs(cache.get(path), index)
        baseline = Viewport.snap_edit_positions(points, [HPIndex(path).surface()])
        for i in first:
            self.assertTrue(baseline[i].isEquivalent(warm[i]))
            self.assertTrue(first[i].isEquivalent(warm[i]))
        cmds.setAttr(plane + '.ty', 2)
        points = {0: om.MPoint(0, 2.001, 0)}
        self.assertAlmostEqual(project()[0].y, 2)
        moved = cache.get(path)
        cmds.move(0, .25, 0, plane + '.vtx[125500]', relative=True)
        self.assertIsNot(cache.get(path), moved)
        self.assertIs(cache.get(other), second)
        cache.clear()
        self.assertFalse(cache.entries)


    def test_far_sphere_and_shell_cache(self):
        import numpy as np
        from model_pack_retop_smart import Surface
        from model_pack_retop_strokes import Guide

        cmds.file(new=True, force=True)
        a = cmds.polySphere(sx=128, sy=100, ch=False)[0]
        b = cmds.polyCube(ch=False)[0]
        cmds.move(4, 0, 0, b)
        joined = cmds.polyUnite(a, b, ch=False)[0]
        path = path_for(cmds.listRelatives(joined, shapes=True)[0])
        cache = HPCache()
        self.addCleanup(cache.clear)
        guide = Guide(path.fullPathName(), None, np.array([[0., 1., 0.], [1., 0., 0.]]))
        tree = Surface(path, [guide], cache).tree
        self.assertIs(tree, Surface(path, [guide], cache).tree)
        self.assertIsNone(tree.blocks)
        tree.native_budget = 0  # Exercise block search independent of machine speed.
        for q in [[4., 0., 0.], *np.random.default_rng(16).normal(size=(20, 3))*3]:
            point = om.MPoint(*q)
            expected = om.MPoint(tree.native.getClosestPoint(point).point)
            actual = om.MPoint(tree.getClosestPoint(point).point)
            self.assertAlmostEqual((point-actual).length(), (point-expected).length(), delta=2e-6)
        self.assertIsNotNone(tree.blocks)
        self.assertGreater(cache.get(path).tree.getClosestPoint(om.MPoint(4, 0, 0)).point.x, 3)

    def test_quadrangulation_dense_hp(self):
        import numpy as np
        from model_pack_retop_smart import build
        from model_pack_retop_strokes import Guide

        cmds.file(new=True, force=True)
        a = cmds.polyPlane(sx=500, sy=500, ch=False)[0]
        path = path_for(cmds.listRelatives(a, shapes=True)[0])
        cache = HPCache()
        self.addCleanup(cache.clear)
        guides = [Guide(path.fullPathName(), p, p) for p in np.array([
            [(-1, 0, 0), (5, 0, 0)], [(4, 0, 4), (4, 0, -1)],
            [(5, 0, 3), (-1, 0, 3)], [(0, 0, -1), (0, 0, 4)]])/12]
        tree = cache.get(path).tree
        points = {i: om.MPoint(i/250, 1, 0) for i in range(100)}
        start = perf_counter()
        projected = Viewport.snap_edit_positions(points, [cache.get(path).surface()])
        print('100 distant plane points, ms', (perf_counter()-start)*1000)
        for i, p in projected.items():
            self.assertTrue(p.isEquivalent(om.MPoint(i/250, 0, 0), 1e-6))
        for i in range(11):
            if i == 1:
                start = perf_counter()
            _, faces, _ = build('Quadrangulation', guides, [path], 4, 3+i%2, 50, cache=cache)
            self.assertEqual(len(faces), 4*(3+i%2))
        print('Quadrangulation warm ms', (perf_counter()-start)*100)
        self.assertIsNone(tree.blocks)
