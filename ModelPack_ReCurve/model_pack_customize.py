"""Saved toolbox ordering and Maya marking menu for Model Pack."""

from functools import partial
import json

from maya import cmds
from PySide6 import QtCore, QtGui, QtWidgets

from model_pack_bevel.session import without_undo


ORDER = "ModelPack_ToolOrder"
MENU = "ModelPack_MarkingMenu"
BINDING = "ModelPack_MarkingMenuBinding"
TOOL_MIME = "application/x-model-pack-tool"
DIRECTIONS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
DEFAULT_MENU = dict(zip(DIRECTIONS, (
    "Select", "Hard Edges", "Bevel", "Make Planar",
    "Nonplanar HP", "Reset Tube", "Mirror Cut", "Control Curve",
)))
MENU_BINDING = dict(button=3, altModifier=True, ctrlModifier=True, shiftModifier=True)
MODIFIERS = (("Ctrl", "ctrlModifier"), ("Shift", "shiftModifier"), ("Alt", "altModifier"))
MOUSE_BUTTONS = (("ЛКМ", 1), ("СКМ", 2), ("ПКМ", 3))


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


class MenuSlot(QtWidgets.QComboBox):
    def __init__(self, customize):
        super().__init__()
        self.customize = customize
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        self.accept_tool(event)

    def dragMoveEvent(self, event):
        self.accept_tool(event)

    def dropEvent(self, event):
        if self.accept_tool(event):
            self.setCurrentIndex(self.findData(self.customize.drag_source))

    def accept_tool(self, event):
        label = self.customize.tool_from_drag(event)
        if not label or self.findData(label) < 0:
            return False
        self.customize.preview(None)
        event.setDropAction(QtCore.Qt.CopyAction)
        event.accept()
        return True


class Customization(QtCore.QObject):
    def __init__(self, window, buttons, groups):
        super().__init__(window)
        self.window = window
        self.buttons = buttons
        self.groups = groups
        self.bodies = {body: name for name, (_, body) in window.tool_groups.items()}
        self.press = None
        self.drag_source = None
        self.drop_position = None
        self.source_gap = self.create_gap()
        self.target_gap = self.create_gap("#779786")
        self.animation = None
        self.dialog = None
        self.menus = {}
        self.binding = read_binding()
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh_menus)
        for button in buttons.values():
            button.installEventFilter(self)
        for body in self.bodies:
            body.setAcceptDrops(True)
            body.setMinimumHeight(34)
            body.installEventFilter(self)
        self.apply_order(read_setting(ORDER))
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
                layout.addWidget(widget, index // 2, index % 2)
                widget.show()
        self.window.tool_container.layout().activate()
        for body in self.bodies:
            body.layout().activate()
        if animate:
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

    def menu_layout(self):
        saved = read_setting(MENU)
        if not isinstance(saved, dict):
            saved = DEFAULT_MENU
        slots = {}
        for direction in DIRECTIONS:
            key = saved.get(direction)
            slots[direction] = key if isinstance(key, str) and key in self.buttons else ""
        return slots

    def edit_menu(self):
        if self.dialog is not None:
            self.dialog.show()
            self.dialog.raise_()
            return
        dialog = self.dialog = QtWidgets.QDialog(self.window, QtCore.Qt.Tool)
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        dialog.finished.connect(self.editor_closed)
        dialog.setWindowTitle("Model Pack · Круговое меню")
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
        layout.addWidget(QtWidgets.QLabel("Перетащите кнопку из Model Pack в нужное направление."))
        ring = QtWidgets.QGridLayout()
        layout.addLayout(ring)
        captions = ("↑", "↗", "→", "↘", "↓", "↙", "←", "↖")
        cells = ((0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0), (0, 0))
        current = self.menu_layout()
        fields = {}
        for direction, caption, (row, column) in zip(DIRECTIONS, captions, cells):
            field = MenuSlot(self)
            field.setAccessibleName(direction)
            field.addItem("—", "")
            for key, button in self.buttons.items():
                field.addItem(button.icon(), button.text(), key)
            field.setCurrentIndex(field.findData(current[direction]))
            ring.addWidget(QtWidgets.QLabel(caption), row * 2, column)
            ring.addWidget(field, row * 2 + 1, column)
            fields[direction] = field
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Apply |
                                         QtWidgets.QDialogButtonBox.Close)
        box.rejected.connect(dialog.reject)
        layout.addWidget(box)
        status = QtWidgets.QLabel()
        layout.addWidget(status)

        def apply_settings():
            binding = {key: check.isChecked() for key, check in modifiers.items()}
            if not any(binding.values()):
                status.setText("Выберите хотя бы один модификатор.")
                return
            binding["button"] = mouse.currentData()
            write_setting(MENU, {direction: field.currentData() for direction, field in fields.items()})
            if binding != self.binding:
                self.delete_menus()
                self.binding = binding
                write_setting(BINDING, binding)
                if not cmds.about(batch=True):
                    self.refresh_menus()
            status.setText("Настройки сохранены.")

        box.button(QtWidgets.QDialogButtonBox.Apply).clicked.connect(apply_settings)
        dialog.adjustSize()
        bounds = self.window.screen().availableGeometry()
        origin = self.window.mapToGlobal(QtCore.QPoint())
        x = origin.x() - dialog.width() - 8
        if x < bounds.left():
            x = origin.x() + self.window.width() + 8
        dialog.move(min(max(bounds.left(), x), bounds.right() - dialog.width() + 1),
                    min(max(bounds.top(), origin.y()), bounds.bottom() - dialog.height() + 1))
        dialog.show()

    def editor_closed(self):
        self.dialog = None

    def refresh_menus(self):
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
                    menu = cmds.popupMenu(parent=control, markingMenu=True, **self.binding)
                    self.menus[control] = menu
                    cmds.popupMenu(menu, edit=True, postMenuCommand=partial(self.populate_menu, menu))
            except RuntimeError:
                # Retry on the next refresh if the control disappeared.
                continue

    def populate_menu(self, menu, *_):
        with without_undo():
            cmds.popupMenu(menu, edit=True, deleteAllItems=True)
            for direction, key in self.menu_layout().items():
                if key:
                    button = self.buttons[key]
                    cmds.menuItem(parent=menu, label=button.text(), radialPosition=direction,
                                  enable=button.isEnabled(), command=lambda *_args, b=button: b.click())

    def close(self):
        self.timer.stop()
        if self.dialog is not None:
            self.dialog.close()
        self.delete_menus()

    def delete_menus(self):
        for menu in self.menus.values():
            if cmds.popupMenu(menu, exists=True):
                with without_undo():
                    cmds.deleteUI(menu)
        self.menus.clear()
