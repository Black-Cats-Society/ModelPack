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
box=t.ModelPackToolbox(parent=None)
btn=next(b for b in box.findChildren(t.ModelPackButton) if b.text()=='Symmetry Edit')
c.undoInfo(state=True)
other=c.polyCube(ch=False)[0]
cube=c.polyCube(ch=False)[0]
c.select(cube+'.vtx[0]')
c.symmetricModelling(symmetry=False,axis='z',about='world')
btn.click()
assert btn.isChecked()
w=box._symmetry_panel.options
box._run_tool('Make Planar', lambda: box._show_edit_panel('make_planar'))
assert box._edit_kind=='make_planar' and btn.isChecked() and not w.handles.isChecked()
assert c.symmetricModelling(q=True,symmetry=True)
box._prepare_tool(None)
assert box._symmetry_panel.options is w and btn.isChecked()
c.select(other+'.vtx[0]',symmetry=True)
app.processEvents()
assert w.guide.paused and not c.symmetricModelling(q=True,symmetry=True)
assert len(c.ls(sl=True,fl=True))==1
c.move(-.2,.3,0,r=True)
assert abs(c.pointPosition(other+'.vtx[1]')[0]-.5)<1e-5
c.select([other,cube])
app.processEvents()
assert w.guide.paused
c.select(cube+'.vtx[0]')
app.processEvents()
assert not w.guide.paused and c.symmetricModelling(q=True,symmetry=True)
for axis in [1,2,0]:
 w.bg_axis.button(axis).click()
 print(axis,c.ls(sl=True,fl=True))
 assert len(c.ls(sl=True,fl=True))==2
c.move(-.2,.3,0,r=True)
p=c.xform(cube+'.vtx[0:1]',q=True,t=True)
print(p)
assert abs(p[0]+.7)<1e-5 and abs(p[3]-.7)<1e-5
btn.click()
assert not c.symmetricModelling(q=True,symmetry=True) and c.symmetricModelling(q=True,axis=True)=='z'
assert c.ls(sl=True)==[cube+'.vtx[0]']
c.undo()
assert abs(c.pointPosition(cube+'.vtx[0]')[0]+.5)<1e-5
assert c.polyEvaluate(cube,v=True)==8
c.redo()
assert abs(c.pointPosition(cube+'.vtx[0]')[0]+.7)<1e-5
cube=c.polyCube(ch=False)[0]
c.move(5,0,0,cube)
for comp in ['vtx[0]', 'e[4]', 'f[4]']:
 c.select(cube+'.'+comp)
 btn.click()
 w=box._symmetry_panel.options
 w.bg_space.button(1).click()
 print(comp,c.ls(sl=True,fl=True))
 assert len(c.ls(sl=True,fl=True))==2
 w.bg_space.button(0).click()
 # World now rotates the axes around the mesh center, not world zero.
 assert len(c.ls(sl=True,fl=True))==1
 assert w.guide.custom
 assert abs(w.guide.pose[12]-5)<1e-6
 box._prepare_tool(None)
 assert btn.isChecked() and w.guide.custom and not w.guide.closed
 btn.click()
 assert not btn.isChecked()
 assert not c.symmetricModelling(q=True,symmetry=True)
c.select(cube)
c.symmetricModelling(symmetry=True,axis='z',about='world',preserveSeam=False)
btn.click()
assert btn.isChecked()
box.close()
assert c.symmetricModelling(q=True,symmetry=True) and c.symmetricModelling(q=True,axis=True)=='z'
print('OK')