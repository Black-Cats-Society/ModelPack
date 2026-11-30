"""Saved toolbox ordering and Maya marking menu for Model Pack."""

from functools import partial
import json

from maya import cmds
from PySide6 import QtCore, QtGui, QtWidgets

from model_pack_bevel.session import without_undo


ORDER = "ModelPack_ToolOrder"
MENU = "ModelPack_MarkingMenu"
TOOL_MIME = "application/x-model-pack-tool"
DIRECTIONS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
DEFAULT_MENU = dict(zip(DIRECTIONS, (
    "Select", "Hard Edges", "Bevel", "Make Planar",
    "Nonplanar HP", "Reset Tube", "Mirror Cut", "Control Curve",
)))
MENU_BINDING = dict(button=3, altModifier=True, ctrlModifier=True, shiftModifier=False)


def read_setting(key):
    if cmds.optionVar(exists=key):
        try:
            return json.loads(cmds.optionVar(query=key))
        except (TypeError, ValueError):
            pass
    return None


def write_setting(key, value):
    cmds.optionVar(stringValue=(key, json.dumps(value)))


class Customization(QtCore.QObject):
    def __init__(self, window, buttons, groups):
        super().__init__(window)
        self.window = window
        self.buttons = buttons
        self.groups = groups
        self.positions = {
            label: (group, index)
            for group, labels in groups.items()
            for index, label in enumerate(labels)
        }
        self.press = None
        self.menus = {}
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh_menus)
        for button in buttons.values():
            button.setAcceptDrops(True)
            button.installEventFilter(self)
        self.apply_order(read_setting(ORDER))
        if not cmds.about(batch=True):
            self.timer.start()
            self.refresh_menus()

    def apply_order(self, saved):
        default = [label for labels in self.groups.values() for label in labels]
        order = list(dict.fromkeys(label for label in saved if isinstance(label, str)
                                  and label in self.buttons)) if isinstance(saved, list) else []
        # New tools keep their default group and position when upgrading an existing layout.
        for index, label in enumerate(default):
            if label not in order:
                order.insert(index, label)
        self.order = order
        for body in (body for _, body in self.window.tool_groups.values()):
            layout = body.layout()
            while layout.count():
                layout.takeAt(0)
        for slot, name in zip(default, self.order):
            group, index = self.positions[slot]
            body = self.window.tool_groups[group][1]
            body.layout().addWidget(self.buttons[name], index // 2, index % 2)

    def swap(self, source, target):
        if source == target or source not in self.buttons or target not in self.buttons:
            return
        a, b = self.order.index(source), self.order.index(target)
        self.order[a], self.order[b] = self.order[b], self.order[a]
        self.apply_order(self.order)
        write_setting(ORDER, self.order)

    def eventFilter(self, button, event):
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
                    self.press = None
                    mime = QtCore.QMimeData()
                    mime.setData(TOOL_MIME, button.property("toolIcon").encode())
                    drag = QtGui.QDrag(button)
                    drag.setMimeData(mime)
                    drag.setPixmap(button.grab())
                    drag.exec(QtCore.Qt.MoveAction)
                return True
        if kind in (QtCore.QEvent.DragEnter, QtCore.QEvent.DragMove, QtCore.QEvent.Drop):
            if event.mimeData().hasFormat(TOOL_MIME) and event.source() in self.buttons.values():
                if kind == QtCore.QEvent.Drop:
                    source = event.source().property("toolIcon")
                    self.swap(source, button.property("toolIcon"))
                event.acceptProposedAction()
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
        dialog = QtWidgets.QDialog(self.window)
        dialog.setWindowTitle("Model Pack · Круговое меню")
        layout = QtWidgets.QVBoxLayout(dialog)
        layout.addWidget(QtWidgets.QLabel("В 3D-виде: Ctrl + Alt + ПКМ."))
        ring = QtWidgets.QGridLayout()
        layout.addLayout(ring)
        captions = ("↑", "↗", "→", "↘", "↓", "↙", "←", "↖")
        cells = ((0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0), (0, 0))
        current = self.menu_layout()
        fields = {}
        for direction, caption, (row, column) in zip(DIRECTIONS, captions, cells):
            field = QtWidgets.QComboBox()
            field.setAccessibleName(direction)
            field.addItem("—", "")
            for key, button in self.buttons.items():
                field.addItem(button.icon(), button.text(), key)
            field.setCurrentIndex(field.findData(current[direction]))
            ring.addWidget(QtWidgets.QLabel(caption), row * 2, column)
            ring.addWidget(field, row * 2 + 1, column)
            fields[direction] = field
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok |
                                         QtWidgets.QDialogButtonBox.Cancel)
        box.accepted.connect(dialog.accept)
        box.rejected.connect(dialog.reject)
        layout.addWidget(box)
        if dialog.exec() == QtWidgets.QDialog.Accepted:
            write_setting(MENU, {direction: field.currentData() for direction, field in fields.items()})
        dialog.deleteLater()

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
                           for flag, value in MENU_BINDING.items()) for menu in attached):
                    continue
                with without_undo():
                    menu = cmds.popupMenu(parent=control, markingMenu=True, **MENU_BINDING)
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
        for menu in self.menus.values():
            if cmds.popupMenu(menu, exists=True):
                with without_undo():
                    cmds.deleteUI(menu)
        self.menus.clear()
