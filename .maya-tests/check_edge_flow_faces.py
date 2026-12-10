"""Edge Flow Relax/Space on selected faces: interior grid evens out; Space also evens border sides along themselves."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'))
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
import model_pack_edge_flow as ef


def pts(mesh):
    return [tuple(round(c, 6) for c in cmds.pointPosition(f'{mesh}.vtx[{i}]', world=True))
            for i in range(cmds.polyEvaluate(mesh, vertex=True))]


class FaceFlow(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True)

    def plane(self):
        mesh = cmds.polyPlane(w=4, h=4, sx=4, sy=4, ch=False)[0]
        # Interior vertices of a 5x5 grid: indices with row/col in 1..3.
        cmds.move(0.35, 0, 0.2, f'{mesh}.vtx[6]', r=True)
        cmds.move(-0.3, 0, 0.1, f'{mesh}.vtx[12]', r=True)
        return mesh

    def test_space_restores_even_grid_and_keeps_border(self):
        mesh = self.plane(); before = pts(mesh)
        cmds.select(f'{mesh}.f[0:15]')
        self.assertGreater(ef.apply('space'), 0)
        after = pts(mesh)
        border = [i for i in range(25) if i // 5 in (0, 4) or i % 5 in (0, 4)]
        for i in border: self.assertEqual(before[i], after[i])
        for i in range(25):
            r, c = divmod(i, 5)
            self.assertAlmostEqual(after[i][0], -2 + c, places=4)
            self.assertAlmostEqual(after[i][2], 2 - r, places=4)
        self.assertEqual(cmds.ls(sl=True, fl=True)[:1], [f'{mesh}.f[0]'])

    def test_space_evens_strip_border_both_ways(self):
        # 4x2 strip: vertices row-major 5 per row, rows z=1,0,-1.
        mesh = cmds.polyPlane(w=4, h=2, sx=4, sy=2, ch=False)[0]
        cmds.move(0.4, 0, 0, f'{mesh}.vtx[1]', f'{mesh}.vtx[12]', r=True)
        cmds.move(0, 0, 0.3, f'{mesh}.vtx[7]', r=True)
        cmds.select(f'{mesh}.f[0:7]')
        self.assertGreater(ef.apply('space'), 0)
        after = pts(mesh)
        for i in range(15):
            r, c = divmod(i, 5)
            self.assertAlmostEqual(after[i][0], -2 + c, places=4)
            self.assertAlmostEqual(after[i][2], 1 - r, places=4)

    def test_space_one_face_strip(self):
        mesh = cmds.polyPlane(w=4, h=1, sx=4, sy=1, ch=False)[0]
        cmds.move(0.4, 0, 0, f'{mesh}.vtx[1]', r=True)
        cmds.select(f'{mesh}.f[0:3]')
        self.assertGreater(ef.apply('space'), 0)
        self.assertAlmostEqual(pts(mesh)[1][0], -1, places=4)

    def test_relax_moves_only_interior_and_undoes(self):
        mesh = self.plane(); before = pts(mesh)
        cmds.select(f'{mesh}.f[0:15]')
        ef.apply('relax'); after = pts(mesh)
        moved = {i for i in range(25) if before[i] != after[i]}
        self.assertTrue(moved and moved <= {6, 7, 8, 11, 12, 13, 16, 17, 18})
        cmds.undo(); self.assertEqual(pts(mesh), before)

    def test_closed_ring_on_cylinder(self):
        mesh = cmds.polyCylinder(sx=8, sy=3, sc=0, ch=False)[0]
        cmds.move(0.2, 0, 0, f'{mesh}.vtx[9]', r=True)
        cmds.select(f'{mesh}.f[0:23]')
        self.assertGreater(ef.apply('space'), 0)

    def test_edges_still_work(self):
        mesh = self.plane()
        cmds.select(f'{mesh}.e[1:2]', f'{mesh}.e[0]')
        ef.apply('space')


if __name__ == '__main__':
    result = unittest.main(exit=False, verbosity=1).result
    maya.standalone.uninitialize()
    sys.exit(not result.wasSuccessful())
