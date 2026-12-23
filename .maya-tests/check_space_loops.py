"""Run under mayapy with ModelPack on PYTHONPATH."""
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
from model_pack_edge_flow import apply
cmds.undoInfo(state=True)


def check(cylinder, rows, preserve=False):
    cmds.file(new=True, force=True)
    obj = (cmds.polyCylinder(sx=16, sy=4, h=4, ch=False) if cylinder else
           cmds.polyPlane(sx=6, sy=4, h=4, ch=False))[0]
    shape = cmds.listRelatives(obj, shapes=True)[0]
    fn = om.MFnMesh(om.MSelectionList().add(shape).getDagPath(0))
    points = fn.getPoints()
    axis = 1 if cylinder else 2
    levels = [round(p[axis]) for p in points]
    for i, level in enumerate(levels):
        if level in rows:
            points[i][axis] += .72
    fn.setPoints(points)
    edges = [e for e in range(fn.numEdges) for a,b in [fn.getEdgeVertices(e)]
             if levels[a] == levels[b] and levels[a] in rows]
    cmds.select([shape+'.e[%s]' % e for e in edges])
    selection = cmds.ls(sl=True, fl=True)
    before = fn.getPoints()
    count = apply('space', preserve_shape=preserve)
    assert count == sum(level in rows for level in levels), count
    assert cmds.ls(sl=True, fl=True) == selection
    after = fn.getPoints()
    for i,p in enumerate(after):
        expected = om.MPoint(before[i])
        expected[axis] = levels[i]
        assert expected.isEquivalent(p, 1e-6), (i, p, expected)
    cmds.undo()
    assert all(a.isEquivalent(b,1e-6) for a,b in zip(before,fn.getPoints()))
    cmds.redo()
    assert all(a.isEquivalent(b,1e-6) for a,b in zip(after,fn.getPoints()))


check(True, {0})
check(True, {0}, True)
check(True, {-1, 0})
check(False, {0})
print('SPACE OK')
