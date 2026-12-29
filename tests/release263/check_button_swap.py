exec((__import__('pathlib').Path(__file__).with_name('setup_ui.py')).read_text())
import copy
def wait():
    loop=Q.QEventLoop();Q.QTimer.singleShot(230,loop.quit);loop.exec();app.processEvents()
class Drag:
    def __init__(self,parent):pass
    def setMimeData(self,mime):self.mime=mime
    def setPixmap(self,pix):pass
    def setHotSpot(self,pt):pass
    def exec(self,*args):
        group,index=next((g,names.index(target)) for g,names in before.items() if target in names)
        body=w.tool_groups[group][1]
        point=next(rect.center() for name,rect in custom._drag_slots[group] if name==target)
        enter=QtGui.QDragEnterEvent(point,Q.Qt.MoveAction,self.mime,Q.Qt.LeftButton,Q.Qt.AltModifier)
        app.sendEvent(body,enter);assert enter.isAccepted()
        for _ in range(3):
            assert custom.insert_position(body,point)==(False if target=='Combine' else ('swap',target))
            move=QtGui.QDragMoveEvent(point,Q.Qt.MoveAction,self.mime,Q.Qt.LeftButton,Q.Qt.AltModifier)
            app.sendEvent(body,move);assert move.isAccepted()
            wait()
        sg,si=next((g,names.index('Combine')) for g,names in before.items() if 'Combine' in names)
        if target!='Combine':
            assert custom.rendered_order[sg][si]==target
            assert custom.rendered_order[group][index] is custom.target_gap
            assert len(custom.rendered_order[group])==len(before[group])
        if not cancel:
            event=QtGui.QDropEvent(Q.QPointF(point),Q.Qt.MoveAction,self.mime,Q.Qt.LeftButton,Q.Qt.AltModifier)
            app.sendEvent(body,event);assert event.isAccepted()
        return Q.Qt.IgnoreAction if cancel else Q.Qt.MoveAction
for grid in (False,True):
    w._icon_view.switch.setChecked(grid);app.processEvents();wait()
    for target,cancel in [('Retop',False),('Auto Merge',False),('Curve Editor',True),('Combine',False)]:
        custom.apply_order(None);wait();before=copy.deepcopy(custom.order)
        button._choice=1
        for timer in button.findChildren(Q.QTimer):timer.timeout.emit()
        assert button.property('toolIcon')=='Separate'
        with patch.object(mod.QtGui,'QDrag',Drag):custom.start_drag(button,Q.QPoint(8,8))
        wait()
        expected=copy.deepcopy(before)
        if not cancel and target!='Combine':
            sg,si=next((g,n.index('Combine')) for g,n in before.items() if 'Combine' in n)
            tg,ti=next((g,n.index(target)) for g,n in before.items() if target in n)
            expected[sg][si],expected[tg][ti]=target,'Combine'
        assert custom.order==expected,(grid,target,custom.order,expected)
        if not cancel and target!='Combine':assert mod.read_setting(mod.ORDER)==expected
        assert custom.drag_source is None and not custom.target_gap.isVisible()
        for body in custom.bodies:
            widgets=[body.layout().itemAt(i).widget() for i in range(body.layout().count())]
            for i,a in enumerate(widgets):
                for b in widgets[i+1:]:assert not a.geometry().intersects(b.geometry())
w.close();print('PASS: list/grid swaps within and between sections, stationary target stability, paired identity, unchanged other slots, saved order, cancel, self-drop, no overlaps')
maya.standalone.uninitialize()
