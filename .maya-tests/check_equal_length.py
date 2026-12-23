from PySide6 import QtWidgets
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
from model_pack_tool_panels import EdgeFlowLength
from model_pack_edge_flow import EqualLength
cmds.undoInfo(state=True)
panel = QtWidgets.QWidget()
panel.preserve_shape = QtWidgets.QCheckBox(panel)
control = EdgeFlowLength(panel)
for preserve, bent in ((False, False), (True, True), (False, True)):
    cmds.file(new=True, force=True)
    obj = cmds.polyPlane(sx=6, sy=2, ch=False)[0]
    shape = cmds.listRelatives(obj, shapes=True)[0]
    fn = om.MFnMesh(om.MSelectionList().add(shape).getDagPath(0))
    pts = fn.getPoints()
    for i in range(len(pts)):
        j = i % 7
        pts[i] = om.MPoint([-1, 0, .1, .6, 3.8, 4, 5][j], .2 if bent and j >= 5 else 0, i//7)
    fn.setPoints(pts)
    edges = [i for i in range(fn.numEdges) if set(fn.getEdgeVertices(i)) <= set(range(8, 13))]
    assert len(edges) == 4
    cmds.select([shape+'.e[%s]' % i for i in edges])
    panel.preserve_shape.setChecked(preserve)
    control.equalize()
    after = fn.getPoints()
    for i in range(len(pts)):
        if i not in (9,10,11):
            assert pts[i].isEquivalent(after[i], 1e-6), i
    end = 11 if preserve else 12
    for i in range(8, end+1) if preserve or not bent else ():
        assert abs(after[i].x - (i-8)*pts[end].x/(end-8)) < 1e-6, (i, after[i])
    assert not control.slider.isEnabled()
    session = EqualLength.capture()
    try:
        session.apply(.9)
    except ValueError:
        pass
    else:
        raise AssertionError('manual edit moved pinned ends')
    cmds.undo()
    assert all(a.isEquivalent(b,1e-6) for a,b in zip(pts,fn.getPoints()))
    cmds.redo()
    assert all(a.isEquivalent(b,1e-6) for a,b in zip(after,fn.getPoints()))
control.stop()
print('EQUAL LENGTH OK')
