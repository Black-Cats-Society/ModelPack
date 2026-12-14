# Run with mayapy in an isolated MAYA_APP_DIR.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds as c
from maya.api import OpenMaya as om
from PySide6 import QtCore
import tube_resection as t
import model_pack_retop as retop
import model_pack_mirror_plane as plane
import math
c.undoInfo(state=True)
box=t.ModelPackToolbox(parent=None)
hp=c.polyCube(ch=False)[0]
lp=c.polyCube(ch=False)[0]
def shape(name):
    p=om.MSelectionList().add(name).getDagPath(0)
    p.extendToShape()
    return p
target=shape(lp)
ref=shape(hp)
def points(path=target):
    return om.MFnMesh(path).getPoints(om.MSpace.kWorld)
def same(p,q):
    return p.isEquivalent(q,1e-5)
orig=points()
c.select(lp)
box.tool_symmetry_edit()
g=box._symmetry_panel.options.guide
panel=box._retop_panel=retop.Panel(box)
panel.session.target=target
panel.session.references=[ref]
v=panel.viewport
c.select(clear=True)
v.enable('Перо')
app.processEvents()
assert g.in_retop and not g.paused
assert not c.symmetricModelling(q=True,symmetry=True)
from types import SimpleNamespace
from unittest.mock import patch
from maya.api import OpenMaya as om
class View:
    def getCamera(self):
        return shape('front')
    def worldToView(self,p):
        return (50+(p.x+.5)*100,49+(p.y+.5)*100,True)
class Widget:
    def width(self):return 100
    def height(self):return 100
def ray(pos):
    return om.MPoint(-.5+(pos.x()-50)*.01,-.5+(50-pos.y())*.01,10),om.MVector(0,0,-1)
def hit(pos,*args):
    return SimpleNamespace(point=om.MPoint(-.5,-.5,.5),path=ref if not args else target)
v.view=View()
panel.radius=25
panel.snap_enabled.setChecked(True)
with patch.object(v,'hit',hit),patch.object(v,'view_ray',ray),patch.object(v,'widget',Widget()):
    v.brush_start(QtCore.QPointF(50,50),False)
    assert v.brush['symmetry']
    v.brush['cursor']=QtCore.QPointF(54,47)
    v.update_brush(v.brush)
    assert same(points()[1],om.MPoint(.46,-.47,.5)),points()[1]
    v.brush_finish(False)
    panel.snap_enabled.setChecked(False)
    v.brush_start(QtCore.QPointF(50,50),True)
    st=v.brush
    st['neighbors'][0]=(1,2,6)
    st['border'][0]=()
    with patch.object(v,'relax_vertices',return_value={0:0}):
        v.relax_stamp(st,QtCore.QPointF(50,50),25)
    v.apply_brush_preview(st)
    assert not same(points()[0],orig[0])
    assert abs(points()[0].x+points()[1].x)<1e-5
    assert abs(points()[0].y-points()[1].y)<1e-5
    v.brush_finish(False)
assert all(same(p,q) for p,q in zip(points(),orig))
panel.session.target=ref
v.sync_symmetry()
assert g.paused and v.symmetry_pairs(ref,points(ref)) is None
panel.session.target=target
v.sync_symmetry()
assert not g.paused
print('SNAP RELAX LP OK')
for vertex_mode in (True,False):
    gesture=dict(target=target,points=points())
    if vertex_mode:
        gesture['vertex']=0
    gesture['positions']=v.symmetric_detail(gesture,{0:om.MPoint(-.6,-.3,.5)})
    v.detail=gesture
    v.finish_detail()
    assert same(points()[1],om.MPoint(.6,-.3,.5))
    c.undo()
    assert all(same(p,q) for p,q in zip(points(),orig))
def stroke():
    pts=points()
    v.brush=dict(points=pts,applied={},preview={},target=target,surface=None,
                 symmetry=v.symmetry_pairs(target,pts),smooth=False,origin=QtCore.QPointF(),
                 cursor=QtCore.QPointF(1,0),selected={0:1.0},horizontal=om.MVector(-.2,.1,0),
                 vertical=om.MVector(0,0,1))
    v.update_brush(v.brush)
stroke()
assert same(points()[1],om.MPoint(.7,-.4,.5))
assert same(points(ref)[1],orig[1])
v.brush_finish()
c.undo()
assert all(same(p,q) for p,q in zip(points(),orig))
c.redo()
assert same(points()[1],om.MPoint(.7,-.4,.5))
c.undo()
g.commit_pose([],plane.rotated(g.pose,om.MVector(0,0,1),math.pi/2),'Test')
stroke()
assert same(points()[2],om.MPoint(-.7,.4,.5))
v.brush_finish(commit=False)
assert all(same(p,q) for p,q in zip(points(),orig))
panel.selection_mask['vtx']={0}
stroke()
assert same(points()[2],orig[2])
v.brush_finish(commit=False)
panel.selection_mask['vtx'].clear()
assert v.symmetry_pairs(ref,points(ref)) is None
v.close()
box._stop_symmetry()
v.enable('Перо')
c.select(clear=True)
assert box.tool_symmetry_edit()
assert box._symmetry_panel.options.guide.path==target
box.close()
print('RETOP OK')
