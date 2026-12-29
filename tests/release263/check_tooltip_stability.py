import os,sys
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
from PySide6 import QtCore,QtWidgets,QtGui
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import model_pack_help as help_module
root=QtWidgets.QWidget();root.tool_groups={};root.setGeometry(500,100,250,250)
button=QtWidgets.QPushButton('Combine',root);button.setGeometry(10,30,90,40)
button.setToolTip('���������� ����. ��� � ����������� ����������.')
root.show();app.processEvents();help_module.install(root)
controller=app._model_pack_russian_help
def request():
    point=button.rect().center()
    event=QtGui.QHelpEvent(QtCore.QEvent.ToolTip,point,button.mapToGlobal(point))
    assert controller.eventFilter(button,event)
request();app.processEvents()
tip=controller._outside_tip
assert tip.isVisible(),'Tooltip did not appear'
geometry=QtCore.QRect(tip.geometry())
panel=QtCore.QRect(root.mapToGlobal(QtCore.QPoint()),root.size())
assert not panel.intersects(tip.frameGeometry())
class Counter(QtCore.QObject):
    def __init__(self):super().__init__();self.events=[]
    def eventFilter(self,obj,event):
        if event.type() in (QtCore.QEvent.Show,QtCore.QEvent.Hide,QtCore.QEvent.Move):self.events.append(event.type())
        return False
counter=Counter();tip.installEventFilter(counter)
unrelated=QtWidgets.QWidget()
for _ in range(40):
    request()
    controller.eventFilter(unrelated,QtCore.QEvent(QtCore.QEvent.Leave))
    app.processEvents()
    assert tip.isVisible() and tip.geometry()==geometry
assert not counter.events,counter.events
controller.eventFilter(button,QtCore.QEvent(QtCore.QEvent.MouseButtonPress))
assert not tip.isVisible()
request();assert tip.isVisible()
controller.eventFilter(root,QtCore.QEvent(QtCore.QEvent.ApplicationDeactivate))
assert not tip.isVisible()
root.close()
print('PASS: 40 repeated tooltip requests without Hide/Show/Move; unrelated Leave ignored; outside panel; click/deactivate dismiss')
