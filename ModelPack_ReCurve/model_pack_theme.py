"""Local ReCurve-inspired appearance; never changes Maya's application palette."""
from PySide6 import QtCore, QtGui, QtWidgets


class Dialog(QtWidgets.QDialog):
    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor('#3a3a3a'), 1))
        painter.setBrush(QtGui.QColor('#2b2b2b'))
        frame = QtCore.QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        if getattr(self, '_model_pack_docked', False):
            # A dock owns the whole tab rectangle; rounded corners would leak it.
            painter.drawRect(frame)
        else:
            painter.drawRoundedRect(frame, 13, 13)
        painter.end()


STYLE = """
QDialog { background: #2b2b2b; border: 1px solid #3a3a3a; border-radius: 13px; }
QWidget { color: #f1f1f1; font-family: 'Segoe UI'; font-size: 12px; }
QLabel { background: transparent; border: none; }
QPushButton, QToolButton {
    background: #3b3b3b; border: 1px solid #4b4b4b; border-radius: 9px;
    padding: 5px 9px; min-height: 20px;
}
QPushButton:hover, QToolButton:hover { background: #484848; border-color: #6d6d6d; }
QPushButton:pressed, QToolButton:pressed { background: #333333; }
QPushButton:checked, QPushButton[primary="true"] {
    background: #d3e4dd; color: #2a2a2a; border-color: #d3e4dd;
}
QPushButton:checked:hover, QPushButton[primary="true"]:hover { background: #e1eee8; }
QPushButton#modelPackTool { background:#3b3b3b; border-color:#4b4b4b; border-radius:6px; }
QPushButton#modelPackTool:hover { background:#454545; border-color:#75867e; }
QPushButton#modelPackTool:checked { background:#3c514a; border-color:#779786; color:#e5e9e7; }
QPushButton#modelPackTool:checked:hover { background:#465b53; }
QWidget#modelPackOffsetSettings QSlider::groove:horizontal, QGroupBox#modelPackNonplanarHP QSlider::groove:horizontal { height:4px; background:#4b4b4b; border-radius:2px; }
QWidget#modelPackOffsetSettings QSlider::sub-page:horizontal, QGroupBox#modelPackNonplanarHP QSlider::sub-page:horizontal { background:#779786; border-radius:2px; }
QWidget#modelPackOffsetSettings QSlider::handle:horizontal, QGroupBox#modelPackNonplanarHP QSlider::handle:horizontal { width:9px; margin:-4px 0; background:#d3e4dd; border-radius:3px; }
QWidget#modelPackOffsetSettings QSlider::handle:horizontal:disabled { background:#676767; }
QWidget#modelPackOffsetSettings QSlider::sub-page:horizontal:disabled { background:#505050; }
QPushButton:disabled { color: #7d7d7d; background: #333333; border-color: #3e3e3e; }
QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {
    background: #3b3b3b; color: #f1f1f1; border: 1px solid #4b4b4b;
    border-radius: 9px; padding: 5px 8px; min-height: 20px;
    selection-background-color: #d3e4dd; selection-color: #2a2a2a;
}
QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus { border-color: #a6c7bb; }
QSpinBox::up-button, QDoubleSpinBox::up-button { width: 19px; border: none; }
QSpinBox::down-button, QDoubleSpinBox::down-button { width: 19px; border: none; }
QGroupBox { border: 1px solid #4b4b4b; border-radius: 9px; margin-top: 10px; padding: 9px; }
QGroupBox::title { subcontrol-origin: margin; left: 9px; padding: 0 4px; }
QListWidget { background: #333333; border: 1px solid #4b4b4b; border-radius: 9px; padding: 4px; }
QListWidget::item { padding: 5px; border-radius: 4px; }
QListWidget::item:selected { background: #d3e4dd; color: #2a2a2a; }
QCheckBox { spacing: 7px; background: transparent; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #6d6d6d; border-radius: 4px; background: #3b3b3b; }
QCheckBox::indicator:checked { background: #d3e4dd; border-color: #d3e4dd; }
QMenu { background: #2b2b2b; border: 1px solid #4b4b4b; padding: 6px; }
QMenu::item { padding: 6px 20px; border-radius: 5px; }
QMenu::item:selected { background: #484848; }
QMenu::separator { height: 1px; background: #4b4b4b; margin: 5px; }
QToolTip { background: #2b2b2b; color: #e9e9e9; border: 1px solid #5a5a5a; padding: 5px; }
QFrame#modelPackHeader { background: transparent; border: none; }
QLabel#modelPackTitle { font-size: 15px; }
QPushButton#modelPackClose { background: transparent; color: #a8a8a8; border: none; font-size: 20px; padding: 0; min-height: 24px; }
QPushButton#modelPackClose:hover { color: white; background: #484848; }
QToolButton#modelPackMenuSettings, QToolButton#modelPackUpdate, QToolButton#modelPackWindowMode { background: transparent; border: none; padding: 0; min-height: 24px; }
QToolButton#modelPackMenuSettings:hover, QToolButton#modelPackMenuSettings:pressed,
QToolButton#modelPackUpdate:hover, QToolButton#modelPackUpdate:pressed,
QToolButton#modelPackWindowMode:hover, QToolButton#modelPackWindowMode:pressed { background: #484848; }
"""


class TitleBar(QtWidgets.QFrame):
    """A compact title bar that can drag and close a floating window."""
    def __init__(self, window, check_updates=None, toggle_window_mode=None):
        super().__init__(window)
        self.setObjectName('modelPackHeader')
        self._window = window
        self._offset = None
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 7)
        title = QtWidgets.QLabel('Model Pack', self)
        title.setObjectName('modelPackTitle')
        title.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        layout.addWidget(title)
        layout.addStretch()
        from model_pack_tool_icons import icon
        for name, tooltip, callback in (('_update', 'Check for Update', check_updates),
                                        ('_settings', 'Настроить круговое меню · Ctrl + Alt + ПКМ в 3D-виде',
                                         lambda: window._customize.edit_menu()),
                                        ('_window_mode', 'Docked / Floating', toggle_window_mode)):
            if callback is None:
                continue
            button = QtWidgets.QToolButton(self)
            button.setObjectName({'_update': 'modelPackUpdate', '_settings': 'modelPackMenuSettings',
                                  '_window_mode': 'modelPackWindowMode'}[name])
            button.setAccessibleName(tooltip)
            button.setToolTip(tooltip)
            button.setFixedSize(24, 24)
            button.setIconSize(QtCore.QSize(18, 18))
            button.setIcon(icon(name))
            button.clicked.connect(lambda checked=False, action=callback: action())
            layout.addWidget(button)
        close = QtWidgets.QPushButton('\u00d7', self)
        close.setObjectName('modelPackClose')
        close.setFixedSize(24, 24)
        close.setToolTip('Закрыть')
        close.setAutoDefault(False)
        close.clicked.connect(window.close)
        layout.addWidget(close)
        self._close_button = close

    def set_docked(self, docked):
        self._offset = None
        self._close_button.setVisible(not docked)

    def mousePressEvent(self, event):
        if self._window.isWindow() and event.button() == QtCore.Qt.LeftButton:
            self._offset = event.globalPosition().toPoint() - self._window.pos()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._offset is not None and event.buttons() & QtCore.Qt.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._offset = None
        super().mouseReleaseEvent(event)


class UndoGroup:
    """Native commands stay stepwise while open and collapse when finished."""
    def __init__(self, label, on_scene_close=None):
        from maya import cmds
        from maya.api import OpenMaya as om
        self.open=True;self.callbacks=[]
        cmds.undoInfo(openChunk=True,chunkName=label)
        if on_scene_close is not None:
            self.callbacks=[om.MSceneMessage.addCallback(kind,lambda *_:on_scene_close()) for kind in
                (om.MSceneMessage.kBeforeNew,om.MSceneMessage.kBeforeOpen,om.MSceneMessage.kMayaExiting)]
    def close(self):
        if not self.open:return
        self.open=False
        controller=getattr(QtWidgets.QApplication.instance(),'_model_pack_parameter_drag',None)
        if controller is not None:controller.finish()
        from maya import cmds
        from maya.api import OpenMaya as om
        for callback in self.callbacks:om.MMessage.removeCallback(callback)
        self.callbacks=[];cmds.undoInfo(closeChunk=True)


class PreviewHistory(QtCore.QObject):
    """Undo settings on transient previews without touching older scene edits."""
    def __init__(self, host, fields, apply):
        super().__init__(host);self.host=host;self.fields=tuple(fields);self.apply=apply
        self.undo=[];self.redo=[];self.group=False;self.restoring=False;self.closed=False
        self.current=self.snapshot()
        for field in self.fields:
            (field.toggled if isinstance(field,QtWidgets.QCheckBox) else field.valueChanged).connect(self.record)
        QtWidgets.QApplication.instance().installEventFilter(self)
    def snapshot(self):
        return tuple(f.isChecked() if isinstance(f,QtWidgets.QCheckBox) else f.value() for f in self.fields)
    def record(self,*_):
        if self.restoring or self.closed or self.group:return
        state=self.snapshot()
        if state!=self.current:self.undo.append(self.current);self.redo=[];self.current=state
    def begin(self):
        if not self.group:self.record();self.group=True
    def end(self):
        self.group=False;self.record()
    def restore(self,redo=False):
        controller=getattr(QtWidgets.QApplication.instance(),'_model_pack_parameter_drag',None)
        if controller is not None and controller.drag is not None:controller.finish()
        if hasattr(self.host,'finish_drag'):self.host.finish_drag()
        if hasattr(self.host,'anchor'):self.host.anchor=None
        self.end();source=self.redo if redo else self.undo;target=self.undo if redo else self.redo
        if not source:return
        state=source.pop();target.append(self.current);self.restoring=True
        try:
            blockers=[QtCore.QSignalBlocker(field) for field in self.fields]
            for field,value in zip(self.fields,state):
                field.setChecked(value) if isinstance(field,QtWidgets.QCheckBox) else field.setValue(value)
            del blockers
            self.apply()
            if not self.closed:self.current=self.snapshot()
        finally:self.restoring=False
    def eventFilter(self,obj,event):
        if self.closed or self.host.stopped:return False
        kind=event.type();window=self.host.window()
        belongs=isinstance(obj,QtWidgets.QWidget) and window is not None and (obj is window or window.isAncestorOf(obj))
        if kind==QtCore.QEvent.MouseButtonPress and belongs and event.button()==QtCore.Qt.LeftButton:self.begin()
        elif kind==QtCore.QEvent.MouseButtonRelease and self.group:QtCore.QTimer.singleShot(0,self.end)
        elif kind==QtCore.QEvent.ApplicationDeactivate:self.end()
        if kind not in (QtCore.QEvent.KeyPress,QtCore.QEvent.ShortcutOverride):return False
        inputs=(QtWidgets.QLineEdit,QtWidgets.QAbstractSpinBox,QtWidgets.QTextEdit,QtWidgets.QPlainTextEdit)
        if isinstance(obj,inputs) or isinstance(QtWidgets.QApplication.focusWidget(),inputs):return False
        undo=event.matches(QtGui.QKeySequence.Undo) or (event.key()==QtCore.Qt.Key_Z and not event.modifiers())
        redo=event.matches(QtGui.QKeySequence.Redo) or (event.key()==QtCore.Qt.Key_Z and event.modifiers()==QtCore.Qt.ShiftModifier)
        if not (undo or redo):return False
        if not belongs:
            from model_pack_tube_viewport import viewport_widget
            belongs=viewport_widget(obj,QtGui.QCursor.pos()) is not None
        if not belongs:return False
        if kind==QtCore.QEvent.KeyPress and not event.isAutoRepeat():self.restore(redo)
        event.accept();return True
    def close(self):
        if self.closed:return
        controller=getattr(QtWidgets.QApplication.instance(),'_model_pack_parameter_drag',None)
        if controller is not None:controller.finish()
        self.end();self.closed=True
        QtWidgets.QApplication.instance().removeEventFilter(self)


class ParameterDrag(QtCore.QObject):
    """Shared label scrubbing for numeric controls, including dynamic panels."""
    def __init__(self, app):
        super().__init__(app)
        self.windows = []
        self.drag = None
        app.installEventFilter(self)

    def field(self, label):
        import shiboken6
        self.windows = [w for w in self.windows if shiboken6.isValid(w)]
        owner = next((w for w in self.windows if w is label or w.isAncestorOf(label)), None)
        if owner is None or not isinstance(label, QtWidgets.QLabel):
            return None
        buddy = label.buddy()
        if isinstance(buddy, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
            return buddy
        # Layout geometry also handles several label/field pairs in one row.
        rect = QtCore.QRect(label.mapTo(owner, QtCore.QPoint()), label.size())
        candidates = []
        for field in owner.findChildren(QtWidgets.QAbstractSpinBox):
            if not isinstance(field, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
                continue
            if not field.isVisible() or not field.isEnabled() or field.isReadOnly():
                continue
            box = QtCore.QRect(field.mapTo(owner, QtCore.QPoint()), field.size())
            if box.left() >= rect.right() - 2 and abs(box.center().y() - rect.center().y()) <= 12:
                candidates.append((box.left() - rect.right(), field))
        return min(candidates, key=lambda item:item[0])[1] if candidates else None

    def finish(self):
        if self.drag is None:
            return
        label, field, *_ = self.drag
        self.drag = None
        import shiboken6
        if shiboken6.isValid(label):
            label.releaseMouse()
        from maya import cmds
        cmds.undoInfo(closeChunk=True)

    def eventFilter(self, obj, event):
        kind = event.type()
        if self.drag is not None:
            label, field, start, value = self.drag
            import shiboken6
            if kind == QtCore.QEvent.Close and isinstance(obj, QtWidgets.QWidget) and obj.isAncestorOf(label):
                self.finish()
                return False
            if not shiboken6.isValid(field) or kind == QtCore.QEvent.ApplicationDeactivate:
                self.finish()
                return False
            if obj is label and kind == QtCore.QEvent.MouseMove:
                factor = .1 if event.modifiers() & QtCore.Qt.ShiftModifier else 1.
                if event.modifiers() & QtCore.Qt.ControlModifier:
                    factor *= 10.
                amount = (event.globalPosition().x() - start) / 8. * field.singleStep() * factor
                result = value + amount
                field.setValue(round(result) if isinstance(field, QtWidgets.QSpinBox) else result)
                return True
            if obj is label and kind == QtCore.QEvent.MouseButtonRelease:
                self.finish()
                return True
            if obj is label and kind == QtCore.QEvent.Hide:
                self.finish()
        if isinstance(obj, QtWidgets.QLabel):
            if kind == QtCore.QEvent.Enter:
                if self.field(obj) is not None:
                    obj.setCursor(QtCore.Qt.SizeHorCursor)
                else:
                    obj.unsetCursor()
            elif kind == QtCore.QEvent.MouseButtonPress and event.button() == QtCore.Qt.LeftButton:
                field = self.field(obj)
                if field is not None:
                    from maya import cmds
                    cmds.undoInfo(openChunk=True, chunkName='Model Pack parameter')
                    self.drag = (obj, field, event.globalPosition().x(), field.value())
                    obj.grabMouse()
                    return True
        return False


def set_docked(window, docked):
    """Docked panels fill their tab; floating windows keep the rounded frame."""
    window._model_pack_docked = bool(docked)
    window.update()


def apply(window):
    from model_pack_help import install
    install(window)
    window.setWindowFlag(QtCore.Qt.FramelessWindowHint, True)
    window.setAttribute(QtCore.Qt.WA_TranslucentBackground)
    window.setStyleSheet(STYLE)
    app = QtWidgets.QApplication.instance()
    controller = getattr(app, '_model_pack_parameter_drag', None)
    if controller is None:
        controller = ParameterDrag(app)
        app._model_pack_parameter_drag = controller
    controller.windows.append(window)
