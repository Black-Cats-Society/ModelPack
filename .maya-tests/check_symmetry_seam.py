# Run with mayapy in an isolated MAYA_APP_DIR.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds as c
# Thin mirrored rows inside Maya's seam tolerance must still form pairs.
import model_pack_symmetry as symmetry
from maya.api import OpenMaya as om
from PySide6 import QtCore
import model_pack_retop as retop
import tube_resection as t
import model_pack_mirror_plane as plane
import math

c.undoInfo(state=True)
c.symmetricModelling(seamTolerance=.01, preserveSeam=True, symmetry=False)
c.optionVar(intValue=('ModelPack_SymmetryAxis',0))
box=t.ModelPackToolbox(parent=None)
lp=c.polyCube(w=.004,ch=False)[0]
target=om.MSelectionList().add(lp).getDagPath(0)
target.extendToShape()
c.select(lp)
assert box.tool_symmetry_edit()
guide=box._symmetry_panel.options.guide
guide.options.lock.setChecked(True)
guide.options.tolerance.setValue(.1)
panel=box._retop_panel=retop.Panel(box)
panel.session.target=target
v=panel.viewport
v.enable('Перо')
def points():
    return om.MFnMesh(target).getPoints(om.MSpace.kWorld)
orig=points()
for i,j in ((0,1),(1,0)):
    pts=points()
    pairs=v.symmetry_pairs(target,pts)
    assert pairs.partner(i)==j and pairs.partner(j)==i
    v.brush=dict(points=pts,applied={},preview={},target=target,surface=None,
                 symmetry=pairs,smooth=False,origin=QtCore.QPointF(),
                 cursor=QtCore.QPointF(1,0),selected={i:1.0},horizontal=om.MVector(.0004,.05,0),
                 vertical=om.MVector(0,0,1))
    v.update_brush(v.brush)
    assert abs(points()[i].x-orig[i].x-.0004)<1e-6
    assert abs(points()[j].x-orig[j].x+.0004)<1e-6
    assert abs(points()[j].y-orig[j].y-.05)<1e-6
    v.brush_finish()
    c.undo()
    assert all(p.isEquivalent(q,1e-6) for p,q in zip(points(),orig))
    c.redo()
    assert abs(points()[j].y-orig[j].y-.05)<1e-6
    c.undo()
pose=plane.moved(plane.rotated(om.MMatrix(),om.MVector(0,0,1),.7),om.MVector(3,2,1))
guide.commit_pose([],pose,'test')
pts=[om.MPoint(x,0,0)*pose for x in (-.002,.000001,.0021)]
assert symmetry.matches(pts,{0,1},pose,0,.1,.01)==({2:0},{1})
pairs=v.symmetry_pairs(target,pts)
assert pairs.partner(1)==1 and pairs.partner(0)==2
nx=plane.basis(pose)[0]
out=pairs.expand({0:pts[0]-nx*.003,2:pts[2]-nx*.001,1:pts[1]+nx*.004})
assert out[1].isEquivalent(pts[1],1e-8)
assert out[2].isEquivalent(pts[2]+nx*.003,1e-8)
assert symmetry.RetopPairs(guide,pts,{0}).partner(0)==0
box.close()
print('Near-plane pairs and seam OK')
