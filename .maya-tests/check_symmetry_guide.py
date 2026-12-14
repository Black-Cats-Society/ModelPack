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
import model_pack_mirror_viewport as m
from maya.api import OpenMaya as om
from PySide6 import QtGui
box=t.ModelPackToolbox(parent=None)
cube=c.polyCube(ch=False)[0]
c.move(4,2,1,cube)
c.xform(cube,objectSpace=True,pivots=(.5,0,0))
c.rotate(0,0,30,cube)
c.select(cube+'.vtx[0]')
box.tool_symmetry_edit()
w=box._edit_panel.options
w.bg_space.button(1).click()
w.bg_axis.button(0).click()
g=m.SymmetryGuide(w)
w.guide=g
print(g.frames,c.ls(sl=True,fl=True))
assert len(g.frames)==1
p,u,v,label=g.frames[0]
a,b=[om.MPoint(c.pointPosition(cube+'.vtx[%s]'%i)) for i in [0,1]]
assert abs(((a-p)+(b-p))*(u^v))<1e-5
class Camera:
 def worldToView(self,x): return (200+(x.x-p.x)*20+(x.z-p.z)*8,180+(x.y-p.y)*20-(x.z-p.z)*7,True)
g.view=Camera()
host=QtWidgets.QWidget()
canvas=m.SymmetryCanvas(host,g)
canvas.resize(400,360)
g.canvas=canvas
image=QtGui.QImage(400,360,QtGui.QImage.Format_ARGB32)
canvas.sync_occlusion=lambda:QtGui.QRegion(canvas.rect())
paint=QtGui.QPainter(image)
try: canvas.paint_frame(paint)
finally: paint.end()
assert image.pixelColor(200,179).alpha()>100
for i in [1,2,0]:
 w.bg_axis.button(i).click()
 assert g.frames[0][3][0]=='XYZ'[i]
w.bg_space.button(0).click()
assert g.frames[0][0].distanceTo(om.MPoint())<1e-6
box.close()
assert g.canvas is None and not g.timer.isActive()
print('GUIDE OK')
