# Run with mayapy in an isolated MAYA_APP_DIR.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds as c
from unittest.mock import patch
from PySide6 import QtCore
import model_pack_mirror_viewport as v
import tube_resection as t

box = t.ModelPackToolbox(parent=None)
c.polyCube()
actual = c.about
def about(*args, **kw):
    return False if kw.get('batch') else actual(*args, **kw)

def initial_frame(guide):
    assert guide.matrix is not None and guide.pose is not None
    assert guide.options.guide is guide

def fail(guide):
    failed.append(guide)
    raise RuntimeError('forced first frame failure')

with patch.object(c, 'about', side_effect=about):
    failed = []
    with patch.object(v.Viewport.__base__, 'tick', fail):
        try:
            box.tool_symmetry_edit()
        except RuntimeError as error:
            assert 'forced first frame failure' in str(error)
        else:
            raise AssertionError('missing failure')
    assert box._symmetry_panel is None and not c.symmetricModelling(q=True,symmetry=True)
    assert failed[0].closed and not failed[0].callbacks and not failed[0].timer.isActive()
    with patch.object(v.Viewport.__base__,'tick',initial_frame):
        for _ in range(12):
            assert box.tool_symmetry_edit()
            guide = box._symmetry_panel.options.guide
            app.processEvents()
            def nested(target,event):
                assert not guide.eventFilter(target,event)
                return True
            with patch.object(guide,'_handle_event',nested):
                assert guide.eventFilter(box,QtCore.QEvent(QtCore.QEvent.User))
            assert not box.tool_symmetry_edit()
            assert guide.closed and not guide.callbacks and not guide.timer.isActive()
            QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
            app.processEvents()
box.close()
print('GUI startup / nested event / cleanup OK')
