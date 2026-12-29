exec((__import__('pathlib').Path(__file__).with_name('setup_ui.py')).read_text())
import model_pack_tool_icons as icons
def wait():
 loop=Q.QEventLoop()
 Q.QTimer.singleShot(230,loop.quit)
 loop.exec()
 app.processEvents()
start=w._icon_view.switch.isChecked()
for grid in (False,True):
 w._icon_view.switch.setChecked(grid);wait()
 seen=set()
 for key in list(icons.TOOL_MOTION):
  if key not in custom.buttons:continue
  b=custom.buttons[key]
  pos=Q.QPointF(8,8)
  app.sendEvent(b,QtGui.QEnterEvent(pos,pos,pos));wait()
  for i in range(2 if hasattr(b,'_choice') else 1):
   name=b.property('toolIcon')
   seen.add(name)
   m=b._tool_motion
   assert m.currentTime()>0,name
   frames=[]
   for t in (0,200,440,800,1020,1240,1480,1600,2400):
    m.setCurrentTime(t)
    frames.append(b.grab().toImage())
   assert frames[0]!=frames[2 if name=="Floater Fit" else 3] and frames[3]==frames[-1],name
   if hasattr(b,'_choice'):
    b.customContextMenuRequested.emit(Q.QPoint(3,3));wait()
  app.sendEvent(b,Q.QEvent(Q.QEvent.Leave))
  assert m.state()==Q.QAbstractAnimation.Stopped
 assert seen==set(list(icons.TOOL_MOTION)),seen
 print('PASS',grid,len(seen))
w._icon_view.switch.setChecked(start)
w.close()
maya.standalone.uninitialize()
