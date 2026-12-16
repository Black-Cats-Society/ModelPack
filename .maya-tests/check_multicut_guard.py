"""Run via Maya -script in a disposable, empty Maya GUI process.
Set MP_GUARD_ROOT to the package and MP_GUARD_LOG to a new log path.
MP_GUARD_COPY optionally points to a disposable Maya scene.
"""
from pathlib import Path
from maya import cmds as c,mel,utils
from maya.api import OpenMaya as om
from PySide6 import QtCore,QtWidgets,QtGui
import traceback,sys,os
base=Path(__file__).parent
log=Path(os.environ['MP_GUARD_LOG']).open('x')
def say(*s):print(*s,file=log,flush=True)
def later(fn,ms=850):
 def call():
  try:fn()
  except Exception:
   traceback.print_exc(file=log);log.flush();finish()
 QtCore.QTimer.singleShot(ms,call)
def finish():
 if cb:om.MMessage.removeCallback(cb)
 c.quit(force=True)
cb=None
events=[]
def run():
 global cb,off,win,mesh
 say('start')
 assert not c.file(q=True,sn=True) and not c.file(q=True,modified=True)
 sys.path.insert(0,os.environ['MP_GUARD_ROOT'])
 import launch_model_pack
 launch_model_pack.launch()
 import tube_resection as t,model_pack_offset as off
 win=t.model_pack_ui
 say(off.__file__)
 if os.environ.get('MP_GUARD_COPY'):
  root=Path(os.environ['MP_GUARD_ROOT'])
  for n in ('model_pack_modifier_nodes','model_pack_bevel/model_pack_gesture_bevel'):
   if not c.pluginInfo(n.split('/')[-1],q=True,loaded=True):
    c.loadPlugin((root/(n+'.py')).as_posix())
  c.file(Path(os.environ['MP_GUARD_COPY']).as_posix(),open=True,force=True,prompt=False,
         executeScriptNodes=False,loadReferenceDepth='none',ignoreVersion=True)
  say('scene',len(c.ls(type='mesh',ni=True)))
 mel.eval('ToggleModelingToolkit;')
 mesh=c.polyCube(ch=False)[0]
 c.select(mesh+'.f[0]')
 c.setToolTo('moveSuperContext')
 cb=om.MEventMessage.addEventCallback('ToolChanged',lambda *_:events.append(c.currentCtx()))
 later(first,5000)
def click(shelf):
 for w in QtWidgets.QApplication.allWidgets():
  if w.metaObject().className()!='QmayaIconTextControl' or not w.isVisible():continue
  button=off.MultiCutGuard.button(w)
  if button is None or button.objectName().startswith('shelfButton')!=shelf:continue
  say('click',button.objectName(),c.currentCtx())
  events.clear()
  pos=w.rect().center()
  qt=QtCore.Qt
  for kind,buttons in ((QtCore.QEvent.MouseButtonPress,qt.LeftButton),(QtCore.QEvent.MouseButtonRelease,qt.NoButton)):
   event=QtGui.QMouseEvent(kind,QtCore.QPointF(pos),QtCore.QPointF(w.mapToGlobal(pos)),qt.LeftButton,buttons,qt.NoModifier)
   QtWidgets.QApplication.sendEvent(w,event)
  return
 raise AssertionError('missing button')
def first():
 click(True)
 later(second,1600)
def check():
 say('events',events,'current',c.currentCtx())
 assert events[-1:] == ['selectSuperContext'] and len(events)==2, events
 assert c.currentCtx().startswith('nexMultiCut')
def second():
 check()
 c.setToolTo('moveSuperContext')
 c.select(mesh+'.f[0]')
 off.toggle(win)
 assert off.active()
 later(third)
def third():
 click(False)
 later(last)
def last():
 check()
 assert not off.active() and not c.ls('offsetPreview*')
 say('faces',c.polyEvaluate(mesh,f=True))
 assert c.polyEvaluate(mesh,f=True)>6
 c.setToolTo('moveSuperContext')
 win._multicut_guard.request()
 win._multicut_guard.pending=None
 later(done)
def done():
 assert c.currentCtx()=='moveSuperContext'
 guard=win._multicut_guard
 token=guard.pending=object()
 guard.launch(token,0)
 assert guard.pending is None and c.currentCtx()=='moveSuperContext'
 c.setToolTo('ShowManips')
 click(True)
 later(verify_show)
def verify_show():
 check()
 say('PASS')
 finish()
def start_empty():
 if c.file(q=True,sn=True) or c.file(q=True,modified=True):
  say('Skipped: expected a disposable empty session')
  return
 later(run,0)
utils.executeDeferred(lambda:QtCore.QTimer.singleShot(12000,start_empty))
