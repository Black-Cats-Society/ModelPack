# Run with mayapy in an isolated MAYA_APP_DIR.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds as c
import tube_resection as t
from maya.api import OpenMaya as om
from model_pack_mirror_viewport import plane,overlay,pick
import model_pack_symmetry as sym
import math
box=t.ModelPackToolbox(parent=None)
c.undoInfo(state=True)
other=c.polyCube(ch=False)[0]
cube=c.polyCube(ch=False)[0]
c.move(5,2,0,cube+'.vtx[*]',r=True)
c.select(cube+'.vtx[0]')
assert box.tool_symmetry_edit()
w=box._symmetry_panel.options
g=w.guide
assert g.owner is box
print(plane.origin(g.pose),g.custom)
assert g.custom and plane.origin(g.pose).isEquivalent(om.MVector(5,2,0))
for comp in ['e[4]','f[4]','vtx[0]']:
 c.select(cube+'.'+comp)
 assert len(sym.component_ids(g.path))=={'e[4]':2,'f[4]':4,'vtx[0]':1}[comp]
g.begin_stroke()
c.move(-.2,.3,0,r=True)
g.stroke.sample()
g.finish_stroke()
def coords():return [round(n,4) for n in c.xform(cube+'.vtx[0:1]',q=True,t=True,ws=True)]
print(coords())
assert coords()==[4.3,1.8,.5,5.7,1.8,.5]
c.undo();print(coords());assert coords()==[4.5,1.5,.5,5.5,1.5,.5]
c.redo();assert coords()==[4.3,1.8,.5,5.7,1.8,.5]
c.undo()
from PySide6 import QtGui
from model_pack_mirror_viewport import Canvas
class Camera:
    def worldToView(self,p):
        return 200+20*(p.x-5), 180+20*(p.y-2), True
    def viewToWorld(self,x,y,p,v):
        p.x,p.y,p.z=(x-200)/20+5,(y-180)/20+2,10
        v.x,v.y,v.z=0,0,-1
host=QtWidgets.QWidget()
g.view=Camera()
g.canvas=Canvas(host,g)
g.canvas.resize(400,360)
g.canvas.sync_occlusion=lambda:QtGui.QRegion(g.canvas.rect())
image=QtGui.QImage(400,360,QtGui.QImage.Format_ARGB32)
paint=QtGui.QPainter(image)
try:g.canvas.paint_frame(paint)
finally:paint.end()
g.snap_mode=lambda:None
g.gizmo_size=1
before=coords()
assert g.press((255,180)) and g.dragging['kind']=='move'
g.move((275,180));g.release()
assert plane.origin(g.pose).isEquivalent(om.MVector(6,2,0))
assert coords()==before
g.recenter()
assert g.press((247,227)) and g.dragging['kind']=='rotate'
g.move((153,227));g.release()
assert plane.basis(g.pose)[0].isEquivalent(om.MVector(0,1,0),1e-5)
assert coords()==before
w.handles.click()
assert not g.press((200,180))

g.begin_stroke()

c.move(.1,-.3,0,r=True)
g.finish_stroke()
print(c.pointPosition(cube+'.vtx[2]'))
assert om.MPoint(c.pointPosition(cube+'.vtx[2]')).isEquivalent(om.MPoint(4.6,2.8,.5),1e-5)
c.undo()

c.move(-8,0,0,other)
c.select(other)
app.processEvents()
g.sync_selection()
assert g.paused and not g.closed
assert not g.layout(overlay.Projection(g.view,400,360))
g.begin_stroke()
assert g.stroke is None
c.select(cube+'.vtx[0]')
app.processEvents()
g.sync_selection()
assert not g.paused and g.custom
assert plane.origin(g.pose).isEquivalent(om.MVector(5,2,0))
assert plane.basis(g.pose)[0].isEquivalent(om.MVector(0,1,0),1e-5)
g.begin_stroke()
c.move(.1,-.3,0,r=True)
g.finish_stroke()
assert om.MPoint(c.pointPosition(cube+'.vtx[2]')).isEquivalent(om.MPoint(4.6,2.8,.5),1e-5)
box.close()
assert g.closed
print('OK')
