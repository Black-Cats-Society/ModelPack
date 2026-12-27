"""Local ReCurve-inspired appearance; never changes Maya's application palette."""
import math

from PySide6 import QtCore, QtGui, QtWidgets


def chamfer_path(rect, cut, radius):
    """Hard-surface outline: top-left and bottom-right chamfered, the other two corners rounded."""
    r = QtCore.QRectF(rect)
    left, top, right, bottom, d = r.left(), r.top(), r.right(), r.bottom(), 2 * radius
    path = QtGui.QPainterPath()
    path.moveTo(left + cut, top)
    path.lineTo(right - radius, top)
    path.arcTo(right - d, top, d, d, 90, -90)
    path.lineTo(right, bottom - cut)
    path.lineTo(right - cut, bottom)
    path.lineTo(left + radius, bottom)
    path.arcTo(left, bottom - d, d, d, 270, -90)
    path.lineTo(left, top + cut)
    path.closeSubpath()
    return path


class Dialog(QtWidgets.QDialog):
    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor('#34363a'), 1))
        frame = QtCore.QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        fill = QtGui.QLinearGradient(frame.topLeft(), frame.topLeft() + QtCore.QPointF(frame.width() * .55, frame.height() * .6))
        fill.setColorAt(0, QtGui.QColor('#2c2e32'))
        fill.setColorAt(1, QtGui.QColor('#232427'))
        painter.setBrush(fill)
        if getattr(self, '_model_pack_docked', False):
            # A dock owns the whole tab rectangle; cut corners would leak it.
            painter.drawRect(frame)
        else:
            painter.drawPath(chamfer_path(frame, 14, 14))
        painter.end()


STYLE = """
QDialog { background: #242528; border: 1px solid #34363a; border-radius: 13px; }
QWidget { color: #f1f1f1; font-family: 'Segoe UI'; font-size: 12px; }
QLabel { background: transparent; border: none; }
QPushButton, QToolButton {
    background: #3b3b3b; border: 1px solid #4b4b4b; border-radius: 9px;
    padding: 5px 9px; min-height: 20px;
}
QPushButton:hover, QToolButton:hover { background: #484848; border-color: #6d6d6d; }
QPushButton:pressed, QToolButton:pressed { background: #333333; }
QPushButton:checked, QPushButton[primary="true"], QToolButton#modelPackSelectionAngle:checked {
    background: #d3e4dd; color: #2a2a2a; border-color: #d3e4dd;
}
QPushButton:checked:hover, QPushButton[primary="true"]:hover, QToolButton#modelPackSelectionAngle:checked:hover { background: #e1eee8; }
QPushButton#modelPackTool { background:#2f3135; border-color:#2f3135; border-radius:7px; color:#d9dbde; font-family:Bahnschrift, 'Segoe UI'; font-size:13px; }
QPushButton#modelPackTool:hover { background:#3a3c41; border-color:#4a4d53; color:#ffffff; }
QPushButton#modelPackTool:pressed { background:#28292c; }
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
QLabel#modelPackTitle { font-family: Bahnschrift, 'Segoe UI'; font-size: 15px; font-weight: 600; color: #ffffff; }
QPushButton#modelPackClose { background: transparent; color: #a8a8a8; border: none; font-size: 20px; padding: 0; min-height: 24px; }
QPushButton#modelPackClose:hover { color: white; background: #484848; }
QToolButton#modelPackGridView, QToolButton#modelPackMenuSettings, QToolButton#modelPackUpdate, QToolButton#modelPackWindowMode { background: transparent; border: none; padding: 0; min-height: 24px; }
QToolButton#modelPackMenuSettings:hover, QToolButton#modelPackMenuSettings:pressed,
QToolButton#modelPackGridView:hover, QToolButton#modelPackGridView:pressed,
QToolButton#modelPackUpdate:hover, QToolButton#modelPackUpdate:pressed,
QToolButton#modelPackWindowMode:hover, QToolButton#modelPackWindowMode:pressed { background: #484848; }
"""


class TitleBar(QtWidgets.QFrame):
    """A compact title bar that can drag and close a floating window."""
    def __init__(self, window, check_updates=None, toggle_window_mode=None):
        super().__init__(window)
        self.setObjectName('modelPackHeader')
        self.setToolTip(_CURSOR_LOCK_TIP)
        self._window = window
        self._offset = None
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 7)
        layout.setSpacing(6)
        title = QtWidgets.QLabel('Model Pack', self)
        title.setObjectName('modelPackTitle')
        title.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        layout.addWidget(title)
        layout.addStretch()
        from model_pack_tool_icons import icon
        for name, tooltip, callback in (('_update', 'Check for Update', check_updates),
                                        ('_settings', 'Настроить сочетание и команды кругового меню',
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
            # Header icons never hold the keyboard: Space and Enter belong to the
            # panel, so a focused update button must not answer them.
            button.setFocusPolicy(QtCore.Qt.NoFocus)
            button.setIconSize(QtCore.QSize(18, 18))
            button.setIcon(icon(name))
            button.clicked.connect(lambda checked=False, action=callback: action())
            layout.addWidget(button)
        close = QtWidgets.QPushButton('\u00d7', self)
        close.setObjectName('modelPackClose')
        close.setFixedSize(24, 24)
        close.setToolTip('Закрыть')
        close.setFocusPolicy(QtCore.Qt.NoFocus)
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
        self.open=True;self.callbacks=[];self.label=label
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
            (field.toggled if isinstance(field,QtWidgets.QAbstractButton) else field.valueChanged).connect(self.record)
        QtWidgets.QApplication.instance().installEventFilter(self)
    def snapshot(self):
        return tuple(f.isChecked() if isinstance(f,QtWidgets.QAbstractButton) else f.value() for f in self.fields)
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
                field.setChecked(value) if isinstance(field,QtWidgets.QAbstractButton) else field.setValue(value)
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
        self._model_pack_routed = True
        self._route(False)

    def _route(self, dragging):
        # Mouse moves reach Python only while a label is being scrubbed.
        import model_pack_events as events
        E = QtCore.QEvent
        kinds = (E.Enter, E.MouseButtonPress)
        if dragging:
            kinds += (E.Close, E.ApplicationDeactivate, E.MouseMove, E.MouseButtonRelease, E.Hide)
        events.listen(self, kinds)

    def field(self, label):
        import shiboken6
        self.windows = [w for w in self.windows if shiboken6.isValid(w)]
        owner = next((w for w in reversed(self.windows) if w is label or w.isAncestorOf(label)), None)
        if owner is None or not isinstance(label, QtWidgets.QLabel):
            return None
        buddy = label.buddy()
        if isinstance(buddy, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
            return buddy if buddy.isEnabled() and not buddy.isReadOnly() else None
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
        self._route(False)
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
                    self._route(True)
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
    # Space and Enter belong to Model Pack, not to the focused child button.
    window._model_pack_keys = True
    register_parameter_drag(window)
    install_shortcuts()


def register_parameter_drag(window):
    app = QtWidgets.QApplication.instance()
    if app is None:
        return
    controller = getattr(app, '_model_pack_parameter_drag', None)
    if controller is not None and not getattr(controller, '_model_pack_routed', False):
        # Releases before 0.1.223 filtered every application event directly.
        app.removeEventFilter(controller)
        windows, controller = list(controller.windows), None
    else:
        windows = []
    if controller is None:
        controller = ParameterDrag(app)
        controller.windows.extend(windows)
        app._model_pack_parameter_drag = controller
    if window not in controller.windows:
        controller.windows.append(window)

# ---------------------------------------------------------------------------
# Cursor-following option popup
# ---------------------------------------------------------------------------

_CURSOR_OFFSET = (36, 44)
_CURSOR_EDGE = 8
_CURSOR_ALPHA = 190
_CURSOR_INTERVAL = 10
_CURSOR_TAU = 0.045
_CURSOR_SNAP = 280.0
_POPUP_POSITION_OPTION = 'ModelPack_PinnedMenuPosition'
_CURSOR_LOCK_TIP = ('Перетащите меню за заголовок. Пробел включает или выключает '
                    'следование за курсором. Enter — применить, Esc — отменить.')
_TEXT_EDITORS = (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit,
                 QtWidgets.QAbstractSpinBox, QtWidgets.QComboBox)


def _confirm_modifiers(event):
    """Enter applies with the main Return or the numeric keypad Enter."""
    return event.modifiers() in (QtCore.Qt.NoModifier, QtCore.Qt.KeypadModifier)


def _panel_key_modifiers(event, key):
    """Panel shortcuts reject Shift/Ctrl/Alt but accept the keypad Enter flag."""
    if key in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter):
        return _confirm_modifiers(event)
    return event.modifiers() == QtCore.Qt.NoModifier


def foreign_popup_open(app=None):
    """A menu, combo dropdown or modal dialog owns the keyboard right now."""
    app = app or QtWidgets.QApplication.instance()
    if app is None:
        return False
    return app.activePopupWidget() is not None or app.activeModalWidget() is not None


def _maya_main_window():
    """The Maya application window, if it is already created."""
    app = QtWidgets.QApplication.instance()
    if app is None:
        return None
    for widget in app.topLevelWidgets():
        try:
            if widget.objectName() == 'MayaWindow':
                return widget
        except RuntimeError:
            continue
    return None


def _mouse_global(event):
    try:
        return event.globalPosition().toPoint()
    except AttributeError:
        return event.globalPos()


# Shared keyboard routing for tool panels and native Maya viewports.

_TOOLBOX_WINDOW = 'ModelPackToolboxUI'
_CONFIRM_KEYS = (QtCore.Qt.Key_Space, QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)
_PANEL_KEYS = (*_CONFIRM_KEYS, QtCore.Qt.Key_Escape)
_KEY_EVENTS = (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress, QtCore.QEvent.KeyRelease)


def _is_model_pack_window(widget):
    return isinstance(widget, QtWidgets.QWidget) and (
        getattr(widget, '_model_pack_keys', False) or widget.objectName() == _TOOLBOX_WINDOW)


def _model_pack_owner(widget):
    while isinstance(widget, QtWidgets.QWidget):
        if isinstance(widget, CursorPopup):
            host = widget.host()
            if _is_model_pack_window(host):
                return host
            widget = host
            continue
        if _is_model_pack_window(widget):
            return widget
        if widget.isWindow():
            break
        widget = widget.parentWidget()
    return None


def _active_model_pack_window():
    """The Model Pack window that owns the focused widget, if any."""
    app = QtWidgets.QApplication.instance()
    if app is None:
        return None
    try:
        focus = app.focusWidget()
    except RuntimeError:
        focus = None
    if isinstance(focus, QtWidgets.QWidget):
        owner = _model_pack_owner(focus)
        if owner is not None:
            return owner
    try:
        window = app.activeWindow()
    except RuntimeError:
        return None
    return window if _is_model_pack_window(window) else None


def _cursor_popups(window=None):
    """Visible cursor popups for the active Model Pack window."""
    app = QtWidgets.QApplication.instance()
    if app is None:
        return []
    found = []
    for widget in app.topLevelWidgets():
        try:
            if isinstance(widget, CursorPopup) and widget.isVisible() and widget.panel() is not None:
                found.append(widget)
        except RuntimeError:
            continue
    if window is not None:
        owned = [popup for popup in found
                 if popup.host() is not None and (popup.host() is window or popup.host().window() is window)]
        focus = app.focusWidget()
        point = QtGui.QCursor.pos()
        return sorted(owned, key=lambda popup: (
            focus is not None and (focus is popup or popup.isAncestorOf(focus)),
            popup._rect().contains(point),
        ), reverse=True)
    return found


def _apply_target_for(node):
    """The callable that commits a panel or window, when it declares one."""
    return _panel_action(node, False)


def _viewport_receiver(widget):
    """Recognize the drawing widget even if the mouse has since moved away."""
    if not isinstance(widget, QtWidgets.QWidget) or isinstance(widget, _TEXT_EDITORS):
        return False
    from maya import cmds
    from maya.api import OpenMayaUI as omui
    from shiboken6 import wrapInstance
    for name in cmds.getPanel(type='modelPanel') or ():
        try:
            view = omui.M3dView.getM3dViewFromModelPanel(name)
            drawing = wrapInstance(int(view.widget()), QtWidgets.QWidget)
            if drawing is widget or drawing.isAncestorOf(widget):
                return True
        except (RuntimeError, TypeError):
            continue
    return False


def _panel_action(panel, cancel):
    """Use the declared operation or its exact button, including its enabled state."""
    declared = getattr(panel, '_model_pack_cancel' if cancel else '_model_pack_apply', None)
    if isinstance(declared, QtWidgets.QAbstractButton):
        return declared.click if declared.isVisible() and declared.isEnabled() else None
    if callable(declared):
        return declared
    label = 'cancel' if cancel else 'apply'
    for button in panel.findChildren(QtWidgets.QAbstractButton):
        if (button.isVisible() and button.isEnabled() and not button.isCheckable() and
                button.text().replace('&', '').strip().casefold() == label):
            return button.click
    return None


def _finish_editor(widget):
    """A keyboard confirmation commits the same field edit as clicking Apply."""
    if not isinstance(widget, _TEXT_EDITORS):
        return True
    editor = widget
    if isinstance(widget, QtWidgets.QLineEdit) and isinstance(widget.parentWidget(), QtWidgets.QAbstractSpinBox):
        editor = widget.parentWidget()
    if isinstance(editor, (QtWidgets.QAbstractSpinBox, QtWidgets.QLineEdit)):
        if not editor.hasAcceptableInput():
            return False
        if isinstance(editor, QtWidgets.QAbstractSpinBox):
            editor.interpretText()
    # Routes editingFinished and editable combobox focus-out to their normal slots.
    editor.clearFocus()
    return True


def _discard_editor(widget):
    """Prevent a pending number from being written back while Cancel closes the panel."""
    if isinstance(widget, QtWidgets.QLineEdit) and isinstance(widget.parentWidget(), QtWidgets.QAbstractSpinBox):
        widget = widget.parentWidget()
    if isinstance(widget, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
        widget.setValue(widget.value())
    elif isinstance(widget, QtWidgets.QLineEdit):
        widget.setModified(False)


def popup_owns_key(panel, event):
    """Embedded tools let the shared router scope all four keys, even outside Maya's viewport."""
    if panel is None or event.type() not in _KEY_EVENTS or event.key() not in _PANEL_KEYS:
        return False
    popup = getattr(panel, '_model_pack_cursor_popup', None)
    return popup is not None and popup.isVisible()


class _ShortcutRouter(QtCore.QObject):
    """Route Model Pack panel shortcuts and Repeat Last.

    Qt hands Space to the focused child button, so the toolbox header used to
    act as a keyboard target and Space opened the release dialog instead of
    pinning the floating panel.  The router keeps Space from pressing any
    button and turns Enter into the panel's own apply action.
    """

    def __init__(self, app):
        super().__init__(app)
        self._app = app
        self._swallow = set()

    # -- scope (replaced in tests) -----------------------------------------
    def active_window(self):
        return _active_model_pack_window()

    def focus_widget(self):
        return self._app.focusWidget()

    def popups(self, window):
        return _cursor_popups(window)

    # -- events ------------------------------------------------------------
    def eventFilter(self, obj, event):
        try:
            kind = event.type()
        except AttributeError:
            return False
        if kind == QtCore.QEvent.ApplicationDeactivate:
            self._swallow.clear()
        if kind not in _KEY_EVENTS:
            return False
        try:
            key = event.key()
            repeat = event.isAutoRepeat()
        except AttributeError:
            return False
        if kind == QtCore.QEvent.KeyRelease:
            if key in self._swallow:
                if not repeat:
                    self._swallow.discard(key)
                event.accept()
                return True
            return False
        if repeat:
            # A held shortcut must not toggle or apply a second time, and it
            # must not fall through to the focused button either.
            if key in self._swallow:
                event.accept()
                return True
            return False
        if key == QtCore.Qt.Key_G and event.modifiers() == QtCore.Qt.NoModifier:
            return self._repeat_last(obj, event)
        if key not in _PANEL_KEYS:
            return False
        if not _panel_key_modifiers(event, key):
            return False
        window = self.active_window()
        if window is None:
            return False
        if self._app.activePopupWidget() is not None:
            return False
        modal = self._app.activeModalWidget()
        if modal is not None and modal is not window:
            return False
        _neutralize_default_buttons(window)
        focus = self.focus_widget()
        popups = self.popups(window)
        if popups:
            _neutralize_default_buttons(popups[0])
        embedded = getattr(window, '_embedded_tool_settings', None)
        panels = ([embedded.itemAt(i).widget() for i in reversed(range(embedded.count()))]
                  if embedded is not None else [])
        panels = [panel for panel in panels if panel is not None and panel.isVisible()]
        settings = next((panel for panel in panels if focus is not None and panel.isAncestorOf(focus)),
                        panels[0] if panels else window)
        if key == QtCore.Qt.Key_Escape:
            if not popups:
                action = _panel_action(settings, True)
            else:
                action = popups[0].cancel_target()
            if action is None:
                return False
            return self._claim(event, action, discard_editor=focus)
        if isinstance(focus, (QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit,
                              QtWidgets.QComboBox)):
            return False
        if isinstance(focus, _TEXT_EDITORS):
            if key == QtCore.Qt.Key_Space:
                return False        # Typing a space stays typing.
            # Enter in a field confirms only that value; Apply needs a second Enter.
            return self._claim(event, lambda: _finish_editor(focus))
        if key == QtCore.Qt.Key_Space:
            if (isinstance(focus, (QtWidgets.QCheckBox, QtWidgets.QRadioButton))
                    and focus.isEnabled()):
                return False        # Real checkboxes keep their own Space.
            if (popups and isinstance(focus, QtWidgets.QAbstractButton)
                    and focus.isCheckable() and focus.isEnabled()
                    and popups[0].isAncestorOf(focus)):
                return False        # A popup's own toggle button keeps Space.
            # A focused group header would collapse on Space, so Space is taken.
            return self._claim(event, popups[0].toggle_pinned if popups else None)
        target = popups[0].apply_target() if popups else _apply_target_for(settings)
        if target is not None:
            return self._claim(event, target)
        # No commit action: keep Enter away from the header buttons.
        if (isinstance(focus, QtWidgets.QAbstractButton)
                or window.objectName() == _TOOLBOX_WINDOW):
            return self._claim(event)
        return False

    def _repeat_last(self, receiver, event):
        focus = self.focus_widget()
        if foreign_popup_open(self._app) or any(isinstance(widget, _TEXT_EDITORS)
                                                for widget in (receiver, focus)):
            return False
        toolbox = self.active_window()
        if not hasattr(toolbox, '_last_tool_action'):
            from maya import OpenMayaUI as omui
            from shiboken6 import wrapInstance

            pointer = omui.MQtUtil.mainWindow()
            maya = wrapInstance(int(pointer), QtWidgets.QWidget) if pointer else None
            in_maya = maya is not None and any(
                isinstance(widget, QtWidgets.QWidget) and (widget is maya or maya.isAncestorOf(widget))
                for widget in (receiver, focus, self._app.activeWindow()))
            if not (in_maya or _viewport_receiver(receiver) or _viewport_receiver(focus)):
                return False
            toolbox = next((widget for widget in self._app.allWidgets()
                            if widget.objectName() == _TOOLBOX_WINDOW and widget.isVisible()
                            and hasattr(widget, '_last_tool_action')), None)
        if toolbox is None or not toolbox.isVisible():
            return False
        from maya import cmds
        latest = (cmds.repeatLast(cl=1) or [''])[0]
        if (latest != getattr(toolbox, '_repeat_mark', None)
                and 'model_pack_update_bridge.open_toolbox' not in latest):
            return False    # A native Maya command is newer: Maya repeats it.
        action = toolbox._last_tool_action()
        if action is None or not toolbox._can_repeat_last():
            # Suppress Maya Repeat Last here: it can replay the shelf launcher.
            return self._claim(event)
        return self._claim(event, action)

    def _claim(self, event, action=None, discard_editor=None):
        event.accept()
        if event.type() == QtCore.QEvent.KeyPress:
            self._swallow.add(event.key())
            try:
                if discard_editor is not None:
                    _discard_editor(discard_editor)
                if action is not None:
                    action()
            except RuntimeError:
                pass
        return True


def _neutralize_default_buttons(window):
    """Enter applies through the router, never through a Qt default button.

    A default button also answers Enter that a number field ignores, which
    would apply a preview while the user is only confirming a value.
    """
    if getattr(window, '_model_pack_no_defaults', False):
        return
    window._model_pack_no_defaults = True
    for button in window.findChildren(QtWidgets.QPushButton):
        try:
            if button.autoDefault():
                button.setAutoDefault(False)
        except RuntimeError:
            continue


def install_shortcuts():
    """Install Model Pack's keyboard router once for this Maya session."""
    app = QtWidgets.QApplication.instance()
    if app is None:
        return None
    router = getattr(app, '_model_pack_shortcut_router', None)
    if router is not None and not isinstance(router, _ShortcutRouter):
        # A module reload builds new classes; the router left on the
        # application keeps the code it was created with, so replace it.
        try:
            app.removeEventFilter(router)
        except (RuntimeError, TypeError):
            pass
        import model_pack_events
        model_pack_events.forget(router)
        router = None
    if router is None:
        router = _ShortcutRouter(app)
        app._model_pack_shortcut_router = router
        import model_pack_events as events
        router._model_pack_routed = True
        events.listen(router, events.KEYS + (QtCore.QEvent.ApplicationDeactivate,))
    return router


class CursorPopup(QtWidgets.QWidget):
    """A translucent tool-settings window that stays beside the pointer.

    The panel keeps its own widgets; the popup only reparents it, paints the
    translucent backdrop and eases the panel towards the cursor.  The pointer
    can always reach the controls because the popup stops while the pointer is
    over it. It opens pinned, and Space toggles following the cursor.
    """

    OFFSET = QtCore.QPoint(*_CURSOR_OFFSET)
    EDGE = _CURSOR_EDGE

    def __init__(self, host, panel=None):
        flags = (QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint |
                 QtCore.Qt.NoDropShadowWindowHint)
        parent = host if isinstance(host, QtWidgets.QWidget) else None
        # Own the tool window to Maya itself, not to the toolbox, so it
        # stays above every Maya window without floating above other apps.
        maya_window = _maya_main_window()
        if isinstance(maya_window, QtWidgets.QWidget):
            parent = maya_window
        super().__init__(parent, flags)
        if isinstance(host, QtWidgets.QWidget) and parent is not host:
            host.destroyed.connect(self.deleteLater)
        self.setObjectName('modelPackCursorPopup')
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.setToolTip(_CURSOR_LOCK_TIP)
        # The panel widgets were styled by the toolbox stylesheet; after
        # reparenting they inherit from the popup, so it must carry it too.
        self.setStyleSheet(STYLE + '\nQWidget#modelPackCursorPopup { background: transparent; }\n')
        self._host = host
        self._model_pack_cursor_host = host
        self._maya_window_provider = _maya_main_window
        self._panel = None
        self._side = (1, 1)
        self._side_size = QtCore.QSize()
        self._body = QtWidgets.QVBoxLayout(self)
        self._body.setContentsMargins(10, 8, 10, 8)
        self._body.setSpacing(0)
        self._header = QtWidgets.QWidget(self)
        self._header.setObjectName('modelPackPopupHeader')
        self._header.setStyleSheet('''
            QWidget#modelPackPopupHeader { background: transparent; border-bottom: 1px solid #505050; }
            QLabel#modelPackPopupTitle { color: #ededed; font-weight: 600; background: transparent; }
            QToolButton#modelPackPopupClose { color: #c5c5c5; background: transparent; border: 0;
                                             border-radius: 4px; font-size: 18px; padding: 0; }
            QToolButton#modelPackPopupClose:hover { color: #ffffff; background: #823c3c; }
        ''')
        header_layout = QtWidgets.QHBoxLayout(self._header)
        header_layout.setContentsMargins(3, 0, 0, 3)
        self._title = QtWidgets.QLabel(self._header)
        self._title.setObjectName('modelPackPopupTitle')
        header_layout.addWidget(self._title, 1)
        self._close_button = QtWidgets.QToolButton(self._header)
        self._close_button.setObjectName('modelPackPopupClose')
        self._close_button.setText('×')
        self._close_button.setToolTip('Закрыть')
        self._close_button.setAccessibleName('Закрыть инструмент')
        self._close_button.setFixedSize(25, 24)
        self._close_button.setFocusPolicy(QtCore.Qt.NoFocus)
        self._close_button.clicked.connect(self.close_tool)
        header_layout.addWidget(self._close_button)
        self._body.addWidget(self._header)
        self._body.addSpacing(5)
        self._timer = QtCore.QTimer(self)
        self._timer.setTimerType(QtCore.Qt.PreciseTimer)
        self._timer.setInterval(_CURSOR_INTERVAL)
        self._timer.timeout.connect(self._tick)
        self._clock = QtCore.QElapsedTimer()
        self._clock.start()
        self._cursor_provider = lambda: QtGui.QCursor.pos()
        self._last = None
        self._locked = True
        self._inside = False
        self._dragging_panel = False
        self._drag_origin = None
        self._drag_window = None
        self._drag_moved = False
        self._space_swallow = False
        self._enter_swallow = False
        self._escape_swallow = False
        self._app_filter_installed = False
        self._revealing = False
        self._fitting = False
        self._fit_pending = False
        self._adopting = False
        if panel is not None:
            self.adopt(panel)

    # -- content -----------------------------------------------------------
    def adopt(self, panel):
        if panel is None or panel is self._panel:
            return
        previous = self._panel
        if previous is not None:
            try:
                self._body.removeWidget(previous)
            except RuntimeError:
                pass
            previous.removeEventFilter(self)
        parent = panel.parentWidget()
        if parent is not self:
            if parent is not None and parent.layout() is not None:
                parent.layout().removeWidget(panel)
            self._adopting = True
            try:
                panel.setParent(self)
            finally:
                self._adopting = False
        panel.installEventFilter(self)
        self._body.addWidget(panel)
        self._panel = panel
        self.set_title(panel.windowTitle() or 'Model Pack')
        self._compact()

    def release_panel(self):
        panel = self._panel
        if panel is not None:
            panel.removeEventFilter(self)
            self._body.removeWidget(panel)
            panel.setParent(self._host)
            self._panel = None
        self.suspend()
        self.deleteLater()

    def panel(self):
        return self._panel

    def host(self):
        return self._host

    def pinned(self):
        return self._locked

    def toggle_pinned(self):
        """Space: stop or resume following the pointer; returns the new state."""
        self._toggle_lock()
        return self._locked

    def apply_target(self):
        """Enter: commit the visible tool through its own action."""
        return _apply_target_for(self._panel)

    def cancel_target(self):
        """Esc: cancel the visible tool through its own action."""
        return _panel_action(self._panel, True) or self._panel.hide

    def set_title(self, title):
        self._title.setText(title)
        self.setWindowTitle(title)
        self.setAccessibleName(title)

    def close_tool(self):
        if self._panel is None:
            return
        action = getattr(self._panel, '_model_pack_close', None) or self.cancel_target()
        focus = self._focus_widget()
        if isinstance(focus, QtWidgets.QWidget) and self.isAncestorOf(focus):
            _discard_editor(focus)
        (action or self._panel.hide)()

    # -- geometry ----------------------------------------------------------
    def cursor(self):
        try:
            return self._cursor_provider()
        except RuntimeError:
            return QtGui.QCursor.pos()

    def _maya_window(self):
        provider = getattr(self, '_maya_window_provider', None)
        if provider is None:
            return None
        try:
            return provider()
        except Exception:
            return None

    def _maya_bounds_for(self, point):
        """The usable part of the Maya window, never the whole desktop."""
        maya = self._maya_window()
        screen = None
        if maya is not None:
            try:
                if not maya.isMinimized():
                    screen = maya.screen()
            except RuntimeError:
                maya = None
        if screen is None:
            screen = QtGui.QGuiApplication.screenAt(point)
        if screen is None:
            screen = QtGui.QGuiApplication.primaryScreen()
        if screen is None:
            area = QtCore.QRect(0, 0, 1920, 1080)
        else:
            area = screen.availableGeometry()
        if maya is None:
            return area
        try:
            frame = maya.geometry()
            if not frame.isValid() or frame.width() < 40 or frame.height() < 40:
                frame = maya.frameGeometry()
        except RuntimeError:
            return area
        if not frame.isValid() or frame.width() < 40 or frame.height() < 40:
            return area
        clipped = frame.intersected(area)
        if clipped.width() < 2 or clipped.height() < 2:
            return area
        if self._panel is not None and self._panel.property('keepAboveTimeline'):
            from maya import mel
            from maya import OpenMayaUI
            from shiboken6 import wrapInstance

            try:
                pointer = OpenMayaUI.MQtUtil.findControl(mel.eval('$mpSlider = $gPlayBackSlider'))
                if pointer:
                    timeline = wrapInstance(int(pointer), QtWidgets.QWidget)
                    top = timeline.mapToGlobal(QtCore.QPoint()).y()
                    if timeline.isVisible() and clipped.top() < top <= clipped.bottom():
                        clipped.setBottom(top-5)
            except (RuntimeError, TypeError):
                pass
        return clipped

    def _visible_tool_palettes(self):
        retop = getattr(self._host, '_retop_panel', None)
        return [palette.frameGeometry()
                for palette in (getattr(self._host, '_selection_palette', None),
                                getattr(retop, 'palette', None))
                if palette is not None and palette.isVisible()]

    def _toolbox_exclusion(self, anchor):
        bounds = QtCore.QRect(anchor.mapToGlobal(QtCore.QPoint()), anchor.size())
        for palette in self._visible_tool_palettes():
            bounds = bounds.united(palette)
        return bounds

    def _bounds_for(self, point):
        """Keep settings beside the toolbox, even when following the cursor."""
        host = self._host
        anchor = getattr(host, '_dock_scroll', None) or host
        reference = anchor.mapToGlobal(anchor.rect().center()) if anchor is not None else point
        area = self._maya_bounds_for(reference)
        if anchor is None or not anchor.isVisible():
            return area
        toolbox = self._toolbox_exclusion(anchor)
        if not area.intersects(toolbox):
            return area
        size = self.size().expandedTo(self._size_hint())
        # Prefer the viewport strip immediately to the left of the toolbox.
        # A floating toolbox near the left edge can use the right side instead.
        left = QtCore.QRect(area)
        left.setRight(toolbox.left() - 1)
        right = QtCore.QRect(area)
        right.setLeft(toolbox.right() + 1)
        above = QtCore.QRect(area)
        above.setBottom(toolbox.top() - 1)
        below = QtCore.QRect(area)
        below.setTop(toolbox.bottom() + 1)
        zones = (left, right, above, below)
        width = size.width() + 2 * self.EDGE + 1
        height = size.height() + 2 * self.EDGE + 1
        palettes = self._visible_tool_palettes()
        if palettes:
            dock_left = anchor.mapToGlobal(QtCore.QPoint()).x()
            above_palettes = QtCore.QRect(area)
            above_palettes.setRight(min(area.right(), dock_left - 1))
            above_palettes.setBottom(min(area.bottom(), min(p.top() for p in palettes) - 1))
            if above_palettes.width() >= width and above_palettes.height() >= height:
                # Match the dock edge; the popup ends above the fixed palettes.
                above_palettes.setLeft(above_palettes.right() - width + 1)
                return above_palettes
        for index, zone in enumerate(zones):
            if zone.width() >= width and zone.height() >= height:
                if index == 0:
                    zone.setLeft(max(zone.left(), zone.right() - width - 48))
                elif index == 1:
                    zone.setRight(min(zone.right(), zone.left() + width + 48))
                return zone
        # Even when the space is too narrow, keep the near edge outside
        # the toolbox; the popup may extend past the Maya window.
        return max(zones, key=lambda zone: max(0, zone.width()) * max(0, zone.height()))

    def _choose_side(self, point):
        """Pick one stable side for this reveal, so the popup never crosses
        the pointer when the cursor nears an edge."""
        size = self._size_hint()
        self._side_size = size
        area = self._bounds_for(point)
        left = area.left() + self.EDGE
        top = area.top() + self.EDGE
        right = area.right() - self.EDGE - size.width()
        bottom = area.bottom() - self.EDGE - size.height()
        sides = ((1, 1), (-1, 1), (1, -1), (-1, -1))
        best = sides[0]
        best_score = -1.0
        for sx, sy in sides:
            x = point.x() + self.OFFSET.x() if sx > 0 else point.x() - size.width() - self.OFFSET.x()
            y = point.y() + self.OFFSET.y() if sy > 0 else point.y() - size.height() - self.OFFSET.y()
            if left <= x <= right and top <= y <= bottom:
                return (sx, sy)
            rect = QtCore.QRect(int(x), int(y), size.width(), size.height())
            visible = rect.intersected(area)
            score = float(visible.width() * visible.height())
            if rect.contains(point):
                score -= 1000000000.0
            if score > best_score:
                best, best_score = (sx, sy), score
        return best

    def position_for(self, point):
        """Top-left for a cursor point, kept inside the Maya window."""
        size = self._size_hint()
        sx, sy = self._side
        x = point.x() + self.OFFSET.x() if sx > 0 else point.x() - size.width() - self.OFFSET.x()
        y = point.y() + self.OFFSET.y() if sy > 0 else point.y() - size.height() - self.OFFSET.y()
        return self._clamp_position(QtCore.QPoint(x, y), self._bounds_for(point))

    def _clamp_position(self, point, area):
        size = self.size().expandedTo(self._size_hint())
        left = area.left() + self.EDGE
        top = area.top() + self.EDGE
        right = area.right() - self.EDGE - size.width()
        bottom = area.bottom() - self.EDGE - size.height()
        x = max(left, min(point.x(), right))
        y = max(top, min(point.y(), bottom))
        anchor = getattr(self._host, '_dock_scroll', None) or self._host
        if anchor is not None and anchor.isVisible():
            origin = self._toolbox_exclusion(anchor).topLeft()
            if area.right() < origin.x():
                x = min(x, right)
            if area.bottom() < origin.y():
                y = min(y, bottom)
        return QtCore.QPoint(x, y)

    def _place_at_tool_button(self, point):
        host = self._host
        container = getattr(host, 'tool_container', None)
        if container is None:
            return False
        relative_top = getattr(self._panel, '_model_pack_popup_relative_top', None)
        if relative_top is not None:
            anchor = getattr(host, '_dock_scroll', None) or host
            origin = anchor.mapToGlobal(QtCore.QPoint())
            area = self._bounds_for(point)
            size = self.size().expandedTo(self._size_hint())
            x = (area.right() - size.width() - self.EDGE if area.right() < origin.x()
                 else area.left() + self.EDGE)
            y = origin.y() + round(anchor.height() * relative_top)
            self.move(self._clamp_position(QtCore.QPoint(x, y), area))
            return True
        title = self.windowTitle()
        button = next((button for button in container.findChildren(QtWidgets.QPushButton)
                       if button.text() == title and button.isVisible()), None)
        if button is None:
            return False
        area = self._bounds_for(point)
        size = self.size().expandedTo(self._size_hint())
        top = button.mapToGlobal(QtCore.QPoint()).y()
        dock_left = host.mapToGlobal(QtCore.QPoint()).x()
        x = area.right() - size.width() - self.EDGE if area.right() < dock_left else area.left() + self.EDGE
        self.move(self._clamp_position(QtCore.QPoint(x, top), area))
        return True

    def _restore_pinned_position(self, point):
        from maya import cmds

        area = self._bounds_for(point)
        if cmds.optionVar(exists=_POPUP_POSITION_OPTION):
            try:
                x, y = map(int, cmds.optionVar(query=_POPUP_POSITION_OPTION).split(','))
                self.move(self._clamp_position(area.topLeft() + QtCore.QPoint(x, y), area))
                return
            except (AttributeError, ValueError, OverflowError):
                pass
        self._side = self._choose_side(point)
        self.move(self.position_for(point))
        self._remember_pinned_position()

    def _avoid_open_popups(self):
        occupied = [popup._rect() for popup in _cursor_popups()
                    if popup is not self and popup.host() is self._host]
        if not any(self._rect().intersects(rect) for rect in occupied):
            return
        origin = self.pos()
        size = self.size()
        area = self._bounds_for(origin)
        candidates = [origin]
        for rect in occupied:
            candidates.extend((
                QtCore.QPoint(rect.right() + self.EDGE, origin.y()),
                QtCore.QPoint(rect.left() - self.EDGE - size.width(), origin.y()),
                QtCore.QPoint(origin.x(), rect.bottom() + self.EDGE),
                QtCore.QPoint(origin.x(), rect.top() - self.EDGE - size.height()),
            ))

        def score(point):
            placed = QtCore.QRect(point, size)
            overlap = sum(intersection.width() * intersection.height()
                          for intersection in (placed.intersected(rect) for rect in occupied))
            return overlap, (point - origin).manhattanLength()

        self.move(min((self._clamp_position(point, area) for point in candidates), key=score))

    def _remember_pinned_position(self):
        from maya import cmds

        position = self.pos()
        offset = position - self._bounds_for(position).topLeft()
        cmds.optionVar(stringValue=(_POPUP_POSITION_OPTION, f'{offset.x()},{offset.y()}'))

    def _size_hint(self):
        hint = self.sizeHint()
        return QtCore.QSize(max(hint.width(), 1), max(hint.height(), 1))

    def _compact(self):
        """Recompute the layout before sizing, so a panel stretched by the
        toolbox shrinks back to its own contents inside the popup."""
        panel = self._panel
        if panel is not None:
            layout = panel.layout()
            if layout is not None:
                layout.activate()
        self._body.activate()
        self.adjustSize()

    def _rect(self):
        return QtCore.QRect(self.x(), self.y(), self.width(), self.height())

    # -- lifecycle ---------------------------------------------------------
    def reveal(self):
        if self._panel is None:
            return
        if self.isVisible() and self._panel.isVisible():
            self.raise_()
            return
        self._revealing = True
        try:
            self._panel.show()
            self._compact()
            self._locked = True
            self._inside = False
            self._dragging_panel = False
            self._drag_origin = None
            self._drag_window = None
            self._drag_moved = False
            self._space_swallow = False
            self._enter_swallow = False
            self._escape_swallow = False
            point = self.cursor()
            if point is not None:
                if not self._place_at_tool_button(point):
                    self._restore_pinned_position(point)
                self._avoid_open_popups()
            self._last = point
            self.show()
            self.raise_()
            self._install_app_filter()
            self._clock.restart()
            self._schedule_fit()
        finally:
            self._revealing = False

    def suspend(self):
        self._timer.stop()
        self._remove_app_filter()
        self._locked = True
        self._inside = False
        self._dragging_panel = False
        self._drag_origin = None
        self._drag_window = None
        self._drag_moved = False
        self._space_swallow = False
        self._enter_swallow = False
        self._escape_swallow = False
        self._last = None
        if self.isVisible():
            self.hide()

    def closeEvent(self, event):
        self._timer.stop()
        self._remove_app_filter()
        self._drag_origin = None
        self._drag_window = None
        self._dragging_panel = False
        return super().closeEvent(event)

    def _install_app_filter(self):
        if self._app_filter_installed:
            return
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
            self._app_filter_installed = True

    def _remove_app_filter(self):
        if not self._app_filter_installed:
            return
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        self._app_filter_installed = False

    # -- following ---------------------------------------------------------
    def _popup_open(self):
        app = QtWidgets.QApplication.instance()
        if app is None:
            return False
        return app.activePopupWidget() is not None or app.activeModalWidget() is not None

    def _tick(self):
        if not self.isVisible() or self._panel is None:
            return
        if not self._dragging_panel:
            current = self.pos()
            safe = self._clamp_position(current, self._bounds_for(current))
            if safe != current:
                self.move(safe)
        if self._locked or self._dragging_panel:
            self._clock.restart()
            return
        dt = self._clock.restart() / 1000.0
        self._step(dt)

    def _step(self, dt=None):
        """Ease the popup towards the cursor; expose the step for tests."""
        if not self.isVisible() or self._panel is None:
            return
        if self._locked or self._dragging_panel:
            return
        if self._popup_open():
            if dt is None:
                self._clock.restart()
            return
        point = self.cursor()
        if point is None:
            return
        self._last = point
        if self._rect().contains(point):
            # Keep the controls still while the pointer is on them.
            self._inside = True
            if dt is None:
                self._clock.restart()
            return
        self._inside = False
        target = self.position_for(point)
        current = QtCore.QPoint(self.pos())
        dx = target.x() - current.x()
        dy = target.y() - current.y()
        distance = math.hypot(dx, dy)
        if distance < 0.6:
            if target != current:
                self.move(target)
            return
        if distance >= _CURSOR_SNAP:
            self.move(target)
            return
        if dt is None:
            dt = self._clock.restart() / 1000.0
        dt = max(0.001, min(float(dt), 0.08))
        alpha = min(1.0 - math.exp(-dt / _CURSOR_TAU), 0.65)
        nx = int(round(current.x() + dx * alpha))
        ny = int(round(current.y() + dy * alpha))
        if nx == current.x() and ny == current.y():
            # Rounding can stall a pixel short of the target; snap instead.
            self.move(target)
            return
        self.move(self._clamp_position(QtCore.QPoint(nx, ny), self._bounds_for(point)))

    def _toggle_lock(self):
        if self._panel is None:
            return
        self._locked = not self._locked
        if self._locked:
            self._timer.stop()
            self._remember_pinned_position()
        else:
            self._clock.restart()
            self._last = self.cursor()
            if self._last is not None:
                self._side = self._choose_side(self._last)
            self._timer.start()
        self.update()

    def _focus_widget(self):
        app = QtWidgets.QApplication.instance()
        return app.focusWidget() if app is not None else None

    def _space_scope(self, target=None):
        """Space can unpin after the pointer leaves the popup."""
        focus = self._focus_widget()
        if isinstance(focus, _TEXT_EDITORS):
            return False
        if isinstance(focus, QtWidgets.QAbstractButton) and focus.isCheckable():
            return False
        return self._key_scope(target, viewport_only=not self._locked)

    # -- content changes ---------------------------------------------------
    def _schedule_fit(self):
        if self._fit_pending or self._fitting:
            return
        self._fit_pending = True
        QtCore.QTimer.singleShot(0, self._fit)

    def _fit(self):
        self._fit_pending = False
        if not self.isVisible() or self._panel is None:
            return
        self._fitting = True
        try:
            self._compact()
        finally:
            self._fitting = False
        if self._locked and not self._dragging_panel:
            self.move(self._clamp_position(self.pos(), self._bounds_for(self.pos())))
        elif self._size_hint() != self._side_size and not self._dragging_panel:
            # The side was picked for a larger provisional size; place
            # the settled popup beside the pointer again.
            point = self._last if self._last is not None else self.cursor()
            if point is not None:
                self._side = self._choose_side(point)
                self.move(self.position_for(point))
        if not self._locked:
            self._clock.restart()

    def eventFilter(self, obj, event):
        if obj is self._panel:
            kind = event.type()
            if kind in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick,
                        QtCore.QEvent.MouseMove, QtCore.QEvent.MouseButtonRelease):
                return self._application_event(event, obj)
            if kind == QtCore.QEvent.Hide:
                self.suspend()
            elif kind == QtCore.QEvent.Show:
                if not self._revealing and not self._adopting:
                    self.reveal()
            elif kind == QtCore.QEvent.Destroy:
                self._panel = None
                self._timer.stop()
                self._remove_app_filter()
                self.hide()
            elif kind == QtCore.QEvent.LayoutRequest and self.isVisible():
                self._schedule_fit()
            return False
        return self._application_event(event, obj)

    def _escape_scope(self, target=None):
        """Esc cancels while the pointer is on the popup or inside Maya.

        A focused number or text field does not block cancel: the tool must be
        closable from the keyboard while its panel owns the pointer. An open
        menu, combo dropdown or modal dialog keeps its own Esc."""
        return self._key_scope(target)

    def _key_scope(self, target, viewport_only=False):
        if not self.isVisible() or self._panel is None or self._popup_open():
            return False
        app = QtWidgets.QApplication.instance()
        if app is None:
            return False
        try:
            if app.applicationState() != QtCore.Qt.ApplicationActive:
                return False
        except AttributeError:
            pass
        focus = self._focus_widget()
        maya = self._maya_window()
        host_window = self._host.window() if isinstance(self._host, QtWidgets.QWidget) else None
        if isinstance(focus, _TEXT_EDITORS) and not owns_widget(focus, self._host):
            return False
        if isinstance(focus, QtWidgets.QWidget) and focus.window() not in (self, maya, host_window):
            return False
        if isinstance(target, QtWidgets.QWidget) and target.window() not in (self, maya, host_window):
            return False
        if target is not None and (owns_widget(target, self._host) or _viewport_receiver(target)):
            return True
        if _viewport_receiver(focus):
            return True
        point = self.cursor()
        if point is None:
            return False
        if self._rect().contains(point):
            return True
        widget = QtWidgets.QApplication.widgetAt(point)
        if viewport_only:
            return _viewport_receiver(widget)
        if isinstance(widget, QtWidgets.QWidget):
            try:
                return maya is not None and widget.window() is maya
            except RuntimeError:
                return False
        return maya is not None and maya.frameGeometry().contains(point)

    def _drag_startable(self, target):
        """Start a move only on the pinned popup's title bar or title text."""
        return self._locked and target in (self._header, self._title)

    def _begin_popup_drag(self, point):
        self._drag_origin = QtCore.QPoint(point)
        self._drag_window = QtCore.QPoint(self.pos())
        self._drag_moved = False
        self._dragging_panel = True

    def _move_popup_drag(self, point):
        if self._drag_origin is None or self._drag_window is None:
            return False
        delta = point - self._drag_origin
        if not self._drag_moved and delta.manhattanLength() < QtWidgets.QApplication.startDragDistance():
            return True
        self._drag_moved = True
        target = self._drag_window + delta
        self.move(self._clamp_position(target, self._bounds_for(point)))
        return True

    def _end_popup_drag(self):
        moved = self._drag_moved
        self._drag_origin = None
        self._drag_window = None
        self._drag_moved = False
        self._dragging_panel = False
        self._clock.restart()
        if moved and self._locked:
            self._remember_pinned_position()
        return moved

    def _apply_scope(self, target=None):
        """Enter applies while the pointer is on the popup or the Maya viewport.

        Text fields keep Enter for themselves, and open menus or modal windows
        keep their own keyboard handling."""
        return not isinstance(self._focus_widget(), _TEXT_EDITORS) and self._key_scope(target)

    def _apply_target(self):
        """Return the callable that commits this panel, when it has one."""
        def commit():
            if _finish_editor(self._focus_widget()):
                action = self.apply_target()
                if action is not None:
                    action()
        return commit

    def _application_event(self, event, target=None):
        if not self.isVisible() or self._panel is None:
            return False
        kind = event.type()
        if (kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                and _active_model_pack_window() is not None):
            # The shared router owns Space, Enter and Esc while the toolbox or
            # one of its windows holds the keyboard; otherwise both paths act.
            return False
        if kind in (QtCore.QEvent.KeyPress, QtCore.QEvent.ShortcutOverride):
            key = event.key()
            if key not in _PANEL_KEYS or not _panel_key_modifiers(event, key):
                return False
            if event.isAutoRepeat():
                # Holding a key must not toggle pin, apply or cancel twice,
                # and the repeat must not reach the focused button.
                if ((key == QtCore.Qt.Key_Space and self._space_swallow) or
                        (key in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and self._enter_swallow) or
                        (key == QtCore.Qt.Key_Escape and self._escape_swallow)):
                    event.accept()
                    return True
                return False
            action = None
            if key == QtCore.Qt.Key_Space and self._space_scope(target):
                action, flag = self._toggle_lock, '_space_swallow'
            elif key == QtCore.Qt.Key_Escape and self._escape_scope(target):
                action, flag = self.cancel_target(), '_escape_swallow'
            elif key in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and self._apply_scope(target):
                action, flag = self._apply_target(), '_enter_swallow'
            if action is not None:
                event.accept()
                if kind == QtCore.QEvent.KeyPress:
                    setattr(self, flag, True)
                    if key == QtCore.Qt.Key_Escape:
                        _discard_editor(self._focus_widget())
                    action()
                return True
        elif kind == QtCore.QEvent.KeyRelease:
            if event.key() == QtCore.Qt.Key_Space and self._space_swallow:
                if not event.isAutoRepeat():
                    self._space_swallow = False
                event.accept()
                return True
            if (event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)
                    and self._enter_swallow):
                if not event.isAutoRepeat():
                    self._enter_swallow = False
                event.accept()
                return True
            if event.key() == QtCore.Qt.Key_Escape and self._escape_swallow:
                if not event.isAutoRepeat():
                    self._escape_swallow = False
                event.accept()
                return True
        elif kind in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick):
            try:
                point = _mouse_global(event)
            except Exception:
                point = None
            inside = bool(point is not None and self._rect().contains(point))
            self._dragging_panel = inside
            if (inside and event.button() == QtCore.Qt.LeftButton
                    and self._drag_startable(target)):
                self._begin_popup_drag(point)
                event.accept()
                return True
        elif kind == QtCore.QEvent.MouseMove:
            if self._drag_origin is not None:
                if event.buttons() & QtCore.Qt.LeftButton:
                    self._move_popup_drag(_mouse_global(event))
                    event.accept()
                    return True
                self._end_popup_drag()
        elif kind == QtCore.QEvent.MouseButtonRelease:
            if self._drag_origin is not None:
                self._end_popup_drag()
                event.accept()
                return True
            self._dragging_panel = False
        return False

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        frame = QtCore.QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        if self._locked:
            painter.setPen(QtGui.QPen(QtGui.QColor(211, 228, 221, 185), 1))
        else:
            painter.setPen(QtGui.QPen(QtGui.QColor(126, 149, 140, 90), 1))
        painter.setBrush(QtGui.QColor(43, 43, 43, _CURSOR_ALPHA))
        painter.drawRoundedRect(frame, 11, 11)
        painter.end()

def create_tool_palette(toolbox, parent, panel, name):
    """Create a viewport palette with the same frame used by tool popups."""
    flags = QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint | QtCore.Qt.NoDropShadowWindowHint
    palette = QtWidgets.QFrame(parent, flags)
    palette.setAttribute(QtCore.Qt.WA_TranslucentBackground)
    palette.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
    palette.setObjectName(name)
    palette.setFocusPolicy(QtCore.Qt.NoFocus)
    palette.setStyleSheet(toolbox.styleSheet() + f"""
        QFrame#{name} {{
            background: rgba(43, 43, 43, {_CURSOR_ALPHA});
            border: 1px solid rgba(211, 228, 221, 185); border-radius: 11px;
        }}
    """)
    layout = QtWidgets.QVBoxLayout(palette)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSizeConstraint(QtWidgets.QLayout.SetFixedSize)
    layout.addWidget(panel)
    toolbox.destroyed.connect(palette.hide)
    toolbox.destroyed.connect(palette.deleteLater)
    return palette


def owns_widget(widget, host):
    """True when a widget belongs to host, even inside a reparented cursor popup."""
    if not isinstance(widget, QtWidgets.QWidget) or host is None:
        return False
    node = widget
    while node is not None:
        if node is host:
            return True
        try:
            owner = getattr(node, '_model_pack_cursor_host', None)
        except RuntimeError:
            return False
        if owner is host:
            return True
        node = node.parentWidget()
    return False


def cursor_popup_for(host, panel):
    """Return the popup hosting this panel, creating and adopting one if needed."""
    if host is None or panel is None:
        return None
    popup = getattr(panel, '_model_pack_cursor_popup', None)
    valid = False
    try:
        import shiboken6
        valid = popup is not None and shiboken6.isValid(popup)
    except Exception:
        valid = popup is not None
    if not valid:
        popup = CursorPopup(host, panel)
        try:
            panel._model_pack_cursor_popup = popup
        except Exception:
            pass
        try:
            import shiboken6

            def _forget(*_):
                if shiboken6.isValid(popup):
                    popup.deleteLater()
            panel.destroyed.connect(_forget)
        except Exception:
            pass
    else:
        popup.adopt(panel)
    return popup


def show_cursor_panel(host, panel, title=None):
    """Detach an option panel from the toolbox and show it beside the cursor."""
    register_parameter_drag(panel)
    floating = getattr(host, '_floating_tool_settings', None)
    if floating is not None and not floating():
        popup = getattr(panel, '_model_pack_cursor_popup', None)
        if popup is not None:
            popup.release_panel()
            panel._model_pack_cursor_popup = None
        host._embed_tool_settings(panel)
        return None
    popup = cursor_popup_for(host, panel)
    if popup is not None:
        if title:
            popup.set_title(title)
        popup.reveal()
    return popup


def adopt_cursor_panel(host, panel):
    """Attach a hidden option panel to its popup without showing it."""
    return cursor_popup_for(host, panel)
