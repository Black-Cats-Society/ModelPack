import os,sys,time
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
from PySide6 import QtWidgets as W,QtCore as Q,QtGui
app=W.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds
import model_pack_auto_merge as m
cmds.undoInfo(state=True)
owner=W.QWidget()
service=m.Service(owner)
warning='polyMergeVert49 (Poly Merge Vert): No vertices were merged. Tolerance too large - no geometry left after merge'
with m._merge_output() as messages:
    cmds.warning(warning)
    cmds.warning('Unrelated test warning')
assert len(messages)==1 and warning in messages[0]
original_merge=m.merge
def noisy_merge(*args):
    cmds.warning(warning)
    return original_merge(*args)
m.merge=noisy_merge
service.set_enabled(True)
planes=[]
for x in (0,1.0003,2.0011):
    plane=cmds.polyPlane(sx=1,sy=1)[0]
    cmds.move(x,0,0,plane)
    planes.append(plane)
mesh=cmds.polyUnite(*planes,ch=False)[0]
cmds.select(mesh)
menu=m.distance_menu(owner,service)
menu.show()
app.processEvents()
field=menu.findChild(m.DistanceField)
label=menu.findChild(m.DistanceLabel)
def check(v,n):
    field.setValue(v)
    time.sleep(.06);app.processEvents()
    print(v,cmds.polyEvaluate(mesh,v=True),service.last_count,cmds.undoInfo(q=True,undoName=True))
    assert cmds.polyEvaluate(mesh,v=True)==12-n and service.last_count==n
check(.0001,0)
check(.0005,2)
check(.001,4)
check(.0001,0)
def mouse(kind,x):
    pt=Q.QPointF(x,10)
    event=QtGui.QMouseEvent(kind,pt,pt,Q.Qt.LeftButton,Q.Qt.LeftButton,Q.Qt.NoModifier)
    app.sendEvent(label,event)
app.sendEvent(label,Q.QEvent(Q.QEvent.Leave))
previous=W.QApplication.overrideCursor()
def hover():
    pt=Q.QPointF(3,10)
    app.sendEvent(label,QtGui.QEnterEvent(pt,pt,pt))
    assert W.QApplication.overrideCursor().shape()==Q.Qt.SizeHorCursor
hover()
app.sendEvent(label,Q.QEvent(Q.QEvent.Leave))
assert W.QApplication.overrideCursor()==previous
hover()
mouse(Q.QEvent.MouseButtonPress,3)
app.sendEvent(label,Q.QEvent(Q.QEvent.Leave))
assert W.QApplication.overrideCursor().shape()==Q.Qt.SizeHorCursor
mouse(Q.QEvent.MouseMove,48)
time.sleep(.06);app.processEvents()
assert field.value()==.001,field.value()
mouse(Q.QEvent.MouseButtonRelease,48)
check(.0005,2)
menu.hide()
assert W.QApplication.overrideCursor()==previous
cmds.undo()
assert cmds.polyEvaluate(mesh,v=True)==12
cmds.redo()
assert cmds.polyEvaluate(mesh,v=True)==10
assert field.shifted(.001,10)==.006
assert field.shifted(.006,1)==.007
assert field.shifted(.007,-11)==.001
cmds.undo()
service.idle=lambda: True
service.set_distance(.001)
service.tick(force=True)
assert service.last_count==4 and cmds.polyEvaluate(mesh,v=True)==8
service.adjust_distance(.0005)
assert service.last_count==2 and cmds.polyEvaluate(mesh,v=True)==10
cmds.move(2,0,0,mesh,relative=True)
service.adjust_distance(.0001)
assert cmds.getAttr(mesh+'.tx')==2 and cmds.polyEvaluate(mesh,v=True)==10
m.merge=original_merge
# A native merge can create a history node without removing any vertices.
sphere=cmds.polySphere(ch=True)[0]
cmds.select(sphere)
service.set_distance(.0001)
history=cmds.listHistory(sphere)
service.weld(m.active_mesh(),[0,100])
assert service.last_count==0 and cmds.listHistory(sphere)==history
service.close()
print('PASS')
maya.standalone.uninitialize()
