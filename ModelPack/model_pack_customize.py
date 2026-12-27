"""Saved toolbox ordering and Maya marking menu for Model Pack."""

from functools import partial
import json
from weakref import ref

from maya import cmds
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid

from model_pack_bevel.session import without_undo
import model_pack_pie as pie


ORDER = "ModelPack_ToolOrder"
BINDING = "ModelPack_MarkingMenuBinding"
TOOL_MIME = "application/x-model-pack-tool"
MENU_BINDING = dict(button=3, altModifier=True, ctrlModifier=True, shiftModifier=True)
MODIFIERS = (("Ctrl", "ctrlModifier"), ("Shift", "shiftModifier"), ("Alt", "altModifier"))
MOUSE_BUTTONS = (("ЛКМ", 1), ("СКМ", 2), ("ПКМ", 3))
QT_BUTTONS = {1: QtCore.Qt.LeftButton, 2: QtCore.Qt.MiddleButton, 3: QtCore.Qt.RightButton}


def read_setting(key):
    if cmds.optionVar(exists=key):
        try:
            return json.loads(cmds.optionVar(query=key))
        except (TypeError, ValueError):
            pass
    return None


def write_setting(key, value):
    cmds.optionVar(stringValue=(key, json.dumps(value)))


def read_binding():
    saved = read_setting(BINDING)
    if not isinstance(saved, dict):
        return MENU_BINDING.copy()
    binding = {key: saved.get(key) is True for _, key in MODIFIERS}
    if not any(binding.values()) or saved.get("button") not in (1, 2, 3):
        return MENU_BINDING.copy()
    binding["button"] = saved["button"]
    return binding


def post_custom_menu(owner_ref, menu, *_):
    owner = owner_ref()
    if owner is not None and isValid(owner) and not owner.closed:
        owner.post_menu(menu)


def remove_custom_menus(menus):
    names = tuple(menus.values())
    menus.clear()
    for menu in names:
        try:
            if cmds.popupMenu(menu, exists=True):
                with without_undo():
                    cmds.deleteUI(menu)
        except RuntimeError:
            # The viewport can disappear while Maya is closing the workspace.
            continue


def defer_custom_menu_cleanup(menus, *_):
    if menus:
        from maya import utils
        utils.executeDeferred(partial(remove_custom_menus, menus))


class Customization(QtCore.QObject):
    def __init__(self, window, buttons, groups):
        super().__init__(window)
        self.window = window
        self.buttons = buttons
        self.groups = groups
        self.bodies = {body: name for name, (_, body) in window.tool_groups.items()}
        pie.set_catalog({**buttons, 'Angle Select': window.selection_actions['Angle Select']},
                        {**groups, 'Select': ('Angle Select',)})
        self.press = None
        self.drag_source = None
        self.drop_position = None
        self.source_gap = self.create_gap()
        self.target_gap = self.create_gap("#779786")
        self.animation = None
        self.dialog = None
        self.popup = None
        self.popup_request = 0
        self.menus = {}
        self.closed = False
        self.destroyed.connect(partial(defer_custom_menu_cleanup, self.menus))
        self.binding = read_binding()
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh_menus)
        for button in buttons.values():
            button.installEventFilter(self)
        for body in self.bodies:
            body.setAcceptDrops(True)
            # Reserve a drop target even in an empty section. Let Qt sum all rows.
            body.layout().setRowMinimumHeight(0, 34)
            body.installEventFilter(self)
        saved = read_setting(ORDER)
        mesh_order_revision = 'ModelPack_MeshOrder20261206'
        if not cmds.optionVar(exists=mesh_order_revision):
            if isinstance(saved, list):
                labels = iter(saved)
                saved = {group: [next(labels, None) for _ in defaults]
                         for group, defaults in self.groups.items()}
            if isinstance(saved, dict):
                mesh_tools = set(self.groups['Mesh'])
                saved = {group: [label for label in labels if isinstance(label, str) and label not in mesh_tools]
                         for group, labels in saved.items() if isinstance(labels, list)}
                saved['Mesh'] = list(self.groups['Mesh'])
                write_setting(ORDER, saved)
            cmds.optionVar(intValue=(mesh_order_revision, 1))
        self.apply_order(saved)
        if not cmds.about(batch=True):
            self.timer.start()
            self.refresh_menus()

    def apply_order(self, saved):
        if isinstance(saved, list):
            # Older releases stored the order of fixed slots as a single list.
            offset = 0
            legacy = {}
            for group, labels in self.groups.items():
                legacy[group] = saved[offset:offset + len(labels)]
                offset += len(labels)
            saved = legacy
        if not isinstance(saved, dict):
            saved = {}
        order = {group: [] for group in self.groups}
        seen = set()
        for group, labels in order.items():
            candidates = saved.get(group, [])
            for label in candidates if isinstance(candidates, list) else []:
                if isinstance(label, str) and label in self.buttons and label not in seen:
                    seen.add(label)
                    labels.append(label)
        for group, defaults in self.groups.items():
            for index, label in enumerate(defaults):
                if label not in seen:
                    order[group].insert(index, label)
        self.order = order
        self.render(order, animate=False)

    def create_gap(self, border=None):
        gap = QtWidgets.QFrame(self.window)
        gap.setMinimumSize(100, 34)
        gap.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        if border:
            gap.setStyleSheet(f"border: 1px dashed {border}; border-radius: 6px;")
        gap.hide()
        return gap

    def render(self, order, animate=True):
        if self.animation is not None:
            self.animation.stop()
            self.animation.deleteLater()
            self.animation = None
        visible = {button: (button.parentWidget(), button.geometry())
                   for button in self.buttons.values() if button.isVisible()}
        self.source_gap.hide()
        self.target_gap.hide()
        for body, group in self.bodies.items():
            layout = body.layout()
            while layout.count():
                layout.takeAt(0)
            for index, name in enumerate(order[group]):
                widget = self.buttons[name] if isinstance(name, str) else name
                columns = body.property('gridColumns') or 2
                if columns > 2:
                    layout.addWidget(widget, index // columns, index % columns, QtCore.Qt.AlignCenter)
                else:
                    layout.addWidget(widget, index // columns, index % columns)
                widget.show()
        self.window.tool_container.layout().activate()
        for body in self.bodies:
            body.layout().activate()
        view=getattr(self.window,'_icon_view',None)
        if view is not None and view.enabled:
            view.arrange()
        elif animate:
            self.animate_buttons(visible)

    def animate_buttons(self, visible):
        motion = QtCore.QParallelAnimationGroup(self)
        for button, (parent, start) in visible.items():
            finish = button.geometry()
            if parent is button.parentWidget() and button.isVisible() and start != finish:
                step = QtCore.QPropertyAnimation(button, b"geometry", motion)
                step.setDuration(140)
                step.setEasingCurve(QtCore.QEasingCurve.OutCubic)
                step.setStartValue(start)
                step.setEndValue(finish)
                motion.addAnimation(step)
        self.animation = motion
        motion.start()

    def source_position(self):
        return next((group, labels.index(self.drag_source)) for group, labels in self.order.items()
                    if self.drag_source in labels)

    def preview(self, position):
        if self.drop_position == position:
            return
        self.drop_position = position
        if position is None:
            self.render(self.order)
            return
        source_group, source_index = self.source_position()
        order = {group: labels[:] for group, labels in self.order.items()}
        self.buttons[self.drag_source].hide()
        order[source_group].pop(source_index)
        if position is not False:
            group, index = position
            order[group].insert(index, self.target_gap)
        order[source_group].insert(source_index, self.source_gap)
        self.render(order)

    def move_tool(self, group, index):
        source_group, source_index = self.source_position()
        self.order[source_group].pop(source_index)
        self.order[group].insert(index, self.drag_source)
        self.drop_position = None
        self.render(self.order)
        write_setting(ORDER, self.order)

    def tool_from_drag(self, event):
        if self.drag_source and event.mimeData().hasFormat(TOOL_MIME):
            if bytes(event.mimeData().data(TOOL_MIME)) == self.drag_source.encode():
                return self.drag_source
        return None

    def insert_position(self, body, point):
        group = self.bodies[body]
        labels = self.order[group]
        count = len(labels)
        if not count:
            return group, 0
        grid = body.layout()
        columns = body.property('gridColumns') or 2
        if columns > 2:
            cells = [(grid.itemAt(i).widget().geometry(), i) for i in range(min(count,grid.count()))]
            rect, index = min(cells, key=lambda entry: (entry[0].center()-point).manhattanLength())
            index += int(point.x() >= rect.center().x())
            source_group, source_index = self.source_position()
            if group == source_group and index > source_index:index -= 1
            return group, min(count, index)
        cell = grid.cellRect(0, 0)
        pitch = max(1, cell.height() + grid.verticalSpacing())
        row = max(0, (point.y() - cell.top()) // pitch)
        first_center = cell.center().x()
        second_center = first_center + cell.width() + grid.horizontalSpacing()
        column = int(point.x() >= first_center) + int(point.x() >= second_center)
        index = min(count, 2 * row + column)
        source_group, source_index = self.source_position()
        if group == source_group and index > source_index:
            index -= 1
        return group, index

    def filter_group(self, body, event):
        kind = event.type()
        if kind == QtCore.QEvent.DragLeave and self.drag_source:
            self.preview(None)
            return True
        if kind not in (QtCore.QEvent.DragEnter, QtCore.QEvent.DragMove, QtCore.QEvent.Drop):
            return False
        if not self.tool_from_drag(event):
            return False
        position = self.insert_position(body, event.position().toPoint())
        if kind == QtCore.QEvent.Drop:
            self.move_tool(*position)
        else:
            self.preview(position)
        # Modifier keys still held by the user can propose Copy or Link.
        event.setDropAction(QtCore.Qt.MoveAction)
        event.accept()
        return True

    def start_drag(self, button, hotspot):
        label = button.property("toolIcon")
        self.drag_source = label
        mime = QtCore.QMimeData()
        mime.setData(TOOL_MIME, label.encode())
        # The button is hidden during the preview, so keep the native drag
        # owned by the visible toolbox until the drop or cancellation.
        drag = QtGui.QDrag(self.window)
        drag.setMimeData(mime)
        pixmap = button.grab()
        drag.setPixmap(pixmap)
        drag.setHotSpot(hotspot)
        self.animate_pickup(button, pixmap)
        self.preview(False)
        try:
            drag.exec(QtCore.Qt.MoveAction | QtCore.Qt.CopyAction, QtCore.Qt.MoveAction)
        finally:
            self.preview(None)
            self.drag_source = None

    def animate_pickup(self, button, pixmap):
        ghost = QtWidgets.QLabel(button.parentWidget())
        ghost.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        ghost.setPixmap(pixmap)
        ghost.setGeometry(button.geometry())
        effect = QtWidgets.QGraphicsOpacityEffect(ghost)
        ghost.setGraphicsEffect(effect)
        lift = QtCore.QPropertyAnimation(effect, b"opacity", ghost)
        lift.setDuration(110)
        lift.setStartValue(0.95)
        lift.setEndValue(0.0)
        lift.finished.connect(ghost.deleteLater)
        ghost.show()
        ghost.raise_()
        lift.start()

    def eventFilter(self, button, event):
        if button in self.bodies:
            return self.filter_group(button, event)
        kind = event.type()
        if kind == QtCore.QEvent.MouseButtonPress and event.button() == QtCore.Qt.LeftButton:
            modifiers = QtCore.Qt.ShiftModifier | QtCore.Qt.ControlModifier
            if event.modifiers() == modifiers:
                self.press = button, event.position().toPoint()
                return True
        if self.press and self.press[0] is button:
            if kind == QtCore.QEvent.MouseButtonRelease:
                self.press = None
                return True
            if kind == QtCore.QEvent.MouseMove and event.buttons() & QtCore.Qt.LeftButton:
                distance = (event.position().toPoint() - self.press[1]).manhattanLength()
                if distance >= QtWidgets.QApplication.startDragDistance():
                    hotspot = self.press[1]
                    self.press = None
                    self.start_drag(button, hotspot)
                return True
        return False

    def edit_menu(self):
        from model_pack_theme import cursor_popup_for

        if self.dialog is not None:
            cursor_popup_for(self.window, self.dialog).reveal()
            return
        dialog = self.dialog = QtWidgets.QWidget(self.window)
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        dialog.destroyed.connect(self.editor_closed)
        dialog.setWindowTitle("Круговое меню")
        dialog._model_pack_popup_relative_top = .14
        dialog._model_pack_close = dialog.close
        dialog._model_pack_cancel = dialog.close
        dialog.setMinimumWidth(300)
        layout = QtWidgets.QVBoxLayout(dialog)
        layout.addWidget(QtWidgets.QLabel("Сочетание в 3D-виде"))
        binding_row = QtWidgets.QHBoxLayout()
        layout.addLayout(binding_row)
        modifiers = {}
        for text, key in MODIFIERS:
            check = QtWidgets.QCheckBox(text)
            check.setChecked(self.binding[key])
            binding_row.addWidget(check)
            modifiers[key] = check
        mouse = QtWidgets.QComboBox()
        mouse.setAccessibleName("Кнопка мыши для кругового меню")
        for text, value in MOUSE_BUTTONS:
            mouse.addItem(text, value)
        mouse.setCurrentIndex(mouse.findData(self.binding["button"]))
        binding_row.addWidget(mouse)
        status = QtWidgets.QLabel()
        status.setWordWrap(True)
        status.hide()
        layout.addWidget(status)

        def fill(binding):
            for key, check in modifiers.items():
                check.setChecked(binding[key])
            mouse.setCurrentIndex(mouse.findData(binding["button"]))

        def apply_settings():
            binding = {key: check.isChecked() for key, check in modifiers.items()}
            if not any(binding.values()):
                status.setText("Выберите хотя бы один модификатор.")
                status.show()
                return
            binding["button"] = mouse.currentData()
            if binding != self.binding:
                self.delete_menus()
                self.binding = binding
                write_setting(BINDING, binding)
                if not cmds.about(batch=True):
                    self.refresh_menus()
            status.setText("Сочетание сохранено.")
            status.show()

        def restore_defaults():
            # The layout is saved at once; the shortcut still waits for Apply.
            fill(MENU_BINDING)
            pie.publish(pie.default_layout(legacy=False))
            status.setText("Нажмите «Применить сочетание», чтобы сохранить сочетание.")
            status.show()

        apply_button = QtWidgets.QPushButton("Применить сочетание")
        apply_button.clicked.connect(apply_settings)
        layout.addWidget(apply_button)
        reset = QtWidgets.QPushButton("Восстановить по умолчанию")
        reset.setToolTip("Вернуть сочетание и раскладку меню по умолчанию.")
        reset.clicked.connect(restore_defaults)
        layout.addWidget(reset)
        editor = pie.InlinePieEditor(dialog)
        layout.addWidget(editor)
        editor.set_editing(True)
        hint = QtWidgets.QLabel("Перетаскивайте пункты мышью. ПКМ — действия, двойной щелчок — "
                                "переименовать. Изменения сохраняются сразу.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #92a3a6;")
        layout.addWidget(hint)
        dialog._model_pack_apply = apply_button
        popup = cursor_popup_for(self.window, dialog)
        dialog.adjust_popup_size = popup._schedule_fit
        popup.reveal()

    def editor_closed(self):
        self.dialog = None

    def refresh_menus(self):
        if self.closed:
            return
        controls = set()
        for panel in cmds.getPanel(type="modelPanel") or []:
            try:
                control = cmds.modelPanel(panel, query=True, control=True)
                if control and cmds.control(control, exists=True):
                    controls.add(control)
            except RuntimeError:
                # Maya may rebuild a workspace while its panels are enumerated.
                continue
        for control, menu in list(self.menus.items()):
            exists = cmds.popupMenu(menu, exists=True)
            if control not in controls or not exists:
                if exists:
                    with without_undo():
                        cmds.deleteUI(menu)
                del self.menus[control]
        for control in controls - self.menus.keys():
            try:
                attached = cmds.control(control, query=True, popupMenuArray=True) or []
                if any(all(cmds.popupMenu(menu, query=True, **{flag: True}) == value
                           for flag, value in self.binding.items()) for menu in attached):
                    continue
                with without_undo():
                    # Maya owns the viewport shortcut. Qt supplies the themed radial buttons.
                    menu = cmds.popupMenu(parent=control, markingMenu=False, **self.binding)
                    self.menus[control] = menu
                    cmds.popupMenu(menu, edit=True, postMenuCommand=partial(post_custom_menu, ref(self), menu))
            except RuntimeError:
                # Retry on the next refresh if the control disappeared.
                continue

    def post_menu(self, menu, *_):
        self.popup_request += 1
        request = self.popup_request
        point = QtGui.QCursor.pos()
        mouse_button = QT_BUTTONS[self.binding["button"]]
        app = QtWidgets.QApplication.instance()

        def show():
            if request != self.popup_request or menu not in self.menus.values():
                return
            if app.activeModalWidget() or not app.mouseButtons() & mouse_button:
                return
            native = app.activePopupWidget()
            if native is not None:
                native.close()
            self.open_popup(point, mouse_button)

        QtCore.QTimer.singleShot(0, self, show)

    def open_popup(self, point, mouse_button):
        if not pie.radial_entries() and not pie.layout()["items"]:
            return
        if self.popup is not None:
            self.popup.close()
        import maya.OpenMayaUI as omui
        from shiboken6 import wrapInstance
        pointer = omui.MQtUtil.mainWindow()
        parent = wrapInstance(int(pointer), QtWidgets.QWidget) if pointer else self.window.window()
        popup = self.popup = pie.PiePopup(parent, mouse_button)
        popup.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        popup.destroyed.connect(lambda: self.clear_popup(popup))
        popup.open_at(point)

    def clear_popup(self, popup):
        if self.popup is popup:
            self.popup = None

    def close(self):
        if self.closed or not isValid(self):
            return
        self.closed = True
        self.timer.stop()
        self.delete_menus()
        for widget in (*self.buttons.values(), *self.bodies):
            if isValid(widget):
                widget.removeEventFilter(self)
        if self.dialog is not None and isValid(self.dialog):
            self.dialog.close()
        self.dialog = None

    def delete_menus(self):
        self.popup_request += 1
        if self.popup is not None:
            if isValid(self.popup):
                self.popup.close()
            self.popup = None
        remove_custom_menus(self.menus)
