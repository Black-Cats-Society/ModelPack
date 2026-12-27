import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets,QtCore,QtGui
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/segoeui.ttf')
QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/bahnschrift.ttf')
import maya.standalone
maya.standalone.initialize()
from maya import cmds
import tube_resection
w=tube_resection.ModelPackToolbox();w.resize(360,900);w.show();app.processEvents()
view=w._icon_view;view.switch.setChecked(True);app.processEvents();view.arrange();app.processEvents()
def wait():
    loop=QtCore.QEventLoop();QtCore.QTimer.singleShot(230,loop.quit);loop.exec();app.processEvents()
rects={name:QtCore.QRect(body.parentWidget().geometry()) for name,(_,body) in w.tool_groups.items()}
def check():
    for name,(head,body) in w.tool_groups.items():
        assert body.parentWidget().geometry()==rects[name],name
        grid=body.layout()
        widgets=[grid.itemAt(i).widget() for i in range(grid.count())]
        for i,a in enumerate(widgets):
            assert body.rect().contains(a.geometry()),(name,a.text(),a.geometry(),body.rect())
            for b in widgets[i+1:]:assert not a.geometry().intersects(b.geometry()),(a.text(),b.text())
for button in w._customize.buttons.values():
    assert button.width()==button.height()==50,(button.text(),button.size())
for name in ('Combine','Duplicator','Nonplanar','Auto Merge','Curve Editor','Weld Floater'):
    button=w._customize.buttons[name]
    view.eventFilter(button,QtCore.QEvent(QtCore.QEvent.Enter));wait();check()
    assert button.width()>50 and button.height()>50,(name,button.size())
    if name=='Nonplanar':None
    view.eventFilter(button,QtCore.QEvent(QtCore.QEvent.Leave));wait();check()
mesh=w.tool_groups['Mesh'][1].layout()
curve=w.tool_groups['Curves'][1].layout()
for col in range(4):assert mesh.itemAt(col).widget().x()==curve.itemAt(col).widget().x()
for name in ('Mesh','Edges','Surface'):
    head=w.tool_groups[name][0]
    assert head.height()-head.fontMetrics().horizontalAdvance(head.text())>=66,(name,head.height())
view.switch.setChecked(False);app.processEvents()
assert all(body.layout().isEnabled() for _,body in w.tool_groups.values())
view.switch.setChecked(True);app.processEvents();view.arrange();app.processEvents()
rects={name:QtCore.QRect(body.parentWidget().geometry()) for name,(_,body) in w.tool_groups.items()}
check()
w.close();print('PASS: square defaults; stable section boundaries; no overlaps at six hover targets; alignment; room for rails; list/grid switch')
maya.standalone.uninitialize()
