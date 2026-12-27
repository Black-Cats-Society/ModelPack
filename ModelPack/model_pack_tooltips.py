"""Tooltips anchored outside the visible toolbox rectangle."""
import weakref
from PySide6 import QtCore,QtGui,QtWidgets
from shiboken6 import isValid

def placement(panel,screen,size,y,gap=12):
    w,h=size.width(),size.height()
    y=max(screen.top(),min(y,screen.bottom()-h+1))
    candidates=[QtCore.QRect(panel.left()-gap-w,y,w,h),
                QtCore.QRect(panel.right()+gap+1,y,w,h),
                QtCore.QRect(max(screen.left(),min(panel.left(),screen.right()-w+1)),panel.top()-gap-h,w,h),
                QtCore.QRect(max(screen.left(),min(panel.left(),screen.right()-w+1)),panel.bottom()+gap+1,w,h)]
    return next((rect for rect in candidates if screen.contains(rect) and not panel.intersects(rect)),None)

def hide(controller):
    tip=getattr(controller,'_outside_tip',None)
    if tip is not None:tip.hide()
    controller._tip_owner=None

def leave(controller,widget):
    reference=getattr(controller,'_tip_owner',None)
    owner=reference() if reference is not None else None
    if owner is None or not isValid(owner):
        hide(controller);return
    if widget is not owner and not widget.isAncestorOf(owner):return
    # Layout animations can emit Leave while the pointer still belongs to the
    # same button. Decide after the geometry has settled, using the owner only.
    def verify():
        current=getattr(controller,'_tip_owner',None)
        if current is not reference:return
        target=reference()
        if target is None or not isValid(target) or not target.isVisible():
            hide(controller);return
        if not target.rect().contains(target.mapFromGlobal(QtGui.QCursor.pos())):
            hide(controller)
    QtCore.QTimer.singleShot(60,verify)

def show(controller,widget):
    tip=getattr(controller,'_outside_tip',None)
    reference=getattr(controller,'_tip_owner',None)
    owner=reference() if reference is not None else None
    if tip is not None and tip.isVisible() and owner is widget and tip.text()==widget.toolTip():
        return  # Repeated ToolTip events must not hide, move or recreate it.

    root=widget
    while root.parentWidget() is not None and not hasattr(root,'tool_groups'):
        root=root.parentWidget()
    anchor=getattr(root,'_dock_scroll',None) or root
    screen=widget.screen().availableGeometry()
    panel=QtCore.QRect(anchor.mapToGlobal(QtCore.QPoint()),anchor.size())
    if not hasattr(controller,'_outside_tip'):
        tip=controller._outside_tip=QtWidgets.QLabel(None,QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowDoesNotAcceptFocus)
        tip.setWordWrap(True)
        tip.setMargin(8)
        tip.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        tip.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        tip.setStyleSheet('QLabel {background:#2b2b2b;color:#e9e9e9;border:1px solid #5a5a5a;font-size:12px;}')
    tip=controller._outside_tip
    if not widget.toolTip():
        hide(controller);return
    side=max(panel.left()-screen.left(),screen.right()-panel.right())-24
    tip.setMaximumWidth(max(100,min(360,side if side>=100 else screen.width()-24)))
    tip.setText(widget.toolTip());tip.adjustSize()
    rect=placement(panel,screen,tip.size(),widget.mapToGlobal(QtCore.QPoint()).y())
    QtWidgets.QToolTip.hideText()
    if rect is not None:
        controller._tip_owner=weakref.ref(widget)
        tip.move(rect.topLeft());tip.show()
    else:hide(controller)
