"""Model Pack marking menu: saved layout, inline visual editor and adaptive popup.

Ported from the ShellShifter pie editor. Actions are Model Pack toolbox buttons,
keyed by their text; running an entry clicks the matching button.
"""
import copy
import json
import math
import uuid
import weakref

from maya import cmds
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid


OPTION = "ModelPack_PieLayout"
LEGACY_OPTION = "ModelPack_MarkingMenu"
MIME = "application/x-model-pack-pie"
DIRECTIONS = ("NW", "N", "NE", "W", "W2", "W3", "E", "E2", "E3", "SW", "S", "SE")
CLOCKWISE = ("N", "NE", "E", "E3", "E2", "SE", "S", "SW", "W2", "W3", "W", "NW")
RADIAL_RADIUS = 70.
PIE_SIZE = 18
DURATION = 320
DEFAULT_SLOTS = dict(zip(("N", "NE", "E", "SE", "S", "SW", "W", "NW"), (
    "Select", "Hard Edges", "Bevel", "Make Planar",
    "Nonplanar HP", "Reset Tube", "Mirror Cut", "Control Curve",
)))
_clients = globals().get("_clients", weakref.WeakSet())
_buttons = globals().get("_buttons", {})
CATALOG = globals().get("CATALOG", [])
_layout = globals().get("_layout")
_undo = globals().get("_undo", [])
_redo = globals().get("_redo", [])


def set_catalog(buttons, groups):
    """Bind the live toolbox buttons; the saved layout only stores their keys."""
    global _layout
    buttons = dict(buttons)  # the caller may pass _buttons itself
    _buttons.clear()
    _buttons.update(buttons)
    CATALOG[:] = [(key, group, key) for group, keys in groups.items() for key in keys if key in buttons]
    listed = {key for key, _, _ in CATALOG}
    CATALOG.extend((key, "", key) for key in buttons if key not in listed)
    _layout = load()


def entry(action=None, label=None, children=None):
    node = dict(id=uuid.uuid4().hex)
    if children is not None:
        node.update(kind="submenu", label=label or "Новое подменю", children=children)
    elif action:
        node.update(kind="action", action=action, label=label or action)
    else:
        node.update(kind="separator")
    return node


def default_layout(legacy=True):
    slots = DEFAULT_SLOTS
    if legacy and cmds.optionVar(exists=LEGACY_OPTION):
        # Keep the eight directions chosen in the previous Model Pack editor.
        try:
            saved = json.loads(cmds.optionVar(query=LEGACY_OPTION))
            if isinstance(saved, dict):
                slots = saved
        except (TypeError, ValueError):
            pass
    return dict(version=1, slots={d: entry(slots[d]) if slots.get(d) in _buttons else None
                                  for d in DIRECTIONS}, items=[])


def list_rows(nodes):
    """Pair adjacent tagged actions; each half remains independently editable."""
    rows = []
    for node in nodes:
        if (rows and len(rows[-1]) == 1 and node["kind"] == "action" and node.get("pair") and
                rows[-1][0]["kind"] == "action" and rows[-1][0].get("pair") == node["pair"]):
            rows[-1].append(node)
        else:
            rows.append([node])
    return rows


def validate(raw):
    """Only known toolbox keys and bounded menu trees may reach the popup."""
    if not isinstance(raw, dict) or raw.get("version") != 1:
        raise ValueError("Неподдерживаемая раскладка меню.")
    ids = set()
    count = [0]

    def clean(node, depth=0):
        if node is None:
            return None
        if not isinstance(node, dict) or depth > 4:
            raise ValueError("Неверный пункт меню.")
        count[0] += 1
        if count[0] > 200:
            raise ValueError("Слишком много пунктов меню.")
        kind = node.get("kind")
        if kind == "action" and node.get("action") not in _buttons:
            return None
        if kind not in ("action", "submenu", "separator"):
            raise ValueError("Неверный тип пункта меню.")
        identifier = node.get("id")
        if not isinstance(identifier, str) or not identifier or identifier in ids:
            identifier = uuid.uuid4().hex
        ids.add(identifier)
        result = dict(id=identifier, kind=kind)
        if kind != "separator":
            result["label"] = str(node.get("label", "")).strip()[:80] or "Новое подменю"
        if kind == "action":
            result["action"] = node["action"]
            pair = node.get("pair")
            if (isinstance(pair, str) and len(pair) == 36 and pair.startswith("row_") and
                    all(char in "0123456789abcdef" for char in pair[4:])):
                result["pair"] = pair
        if kind == "submenu":
            result["children"] = [value for child in node.get("children", [])
                                  if (value := clean(child, depth + 1)) is not None]
        return result

    slots = {direction: clean(raw.get("slots", {}).get(direction)) for direction in DIRECTIONS}
    slots = {direction: node if node is None or node["kind"] != "separator" else None
             for direction, node in slots.items()}
    items = [value for node in raw.get("items", []) if (value := clean(node)) is not None]
    return dict(version=1, slots=slots, items=items)


def load():
    try:
        if cmds.optionVar(exists=OPTION):
            return validate(json.loads(cmds.optionVar(query=OPTION)))
    except (ValueError, TypeError, AttributeError, KeyError):
        pass
    return default_layout()


def layout():
    return copy.deepcopy(_layout)


def radial_entries(value=None):
    """Stable clockwise order, with no vacant directions in the visible ring."""
    value = _layout if value is None else value
    return [(direction, value["slots"].get(direction)) for direction in CLOCKWISE
            if value["slots"].get(direction) is not None]


def radial_geometry(width, metrics, value=None):
    """Distribute occupied slots evenly while keeping their clockwise order."""
    center, regions, bottom = ring_geometry(width, metrics, radial_entries(value))
    if regions:
        bottom = max(center.y(), max(region["rect"].bottom() for region in regions)) + 14.
    return center, regions, bottom


def ring_geometry(width, metrics, nodes, angles=None):
    """Fit wrapped labels around fixed gesture anchors, identically on both surfaces."""
    width = max(200, width)
    reference = 256.
    cap = 104.
    radius = RADIAL_RADIUS
    center = QtCore.QPointF(reference * .5, radius + 24.)
    regions = []
    if not nodes:
        return QtCore.QPointF(width * .5, 30.), regions, 65.
    angles = angles if angles is not None else [-math.pi * .5 + i * math.tau / len(nodes)
                                                for i in range(len(nodes))]
    anchors = [center + QtCore.QPointF(math.cos(angle) * radius, math.sin(angle) * radius)
               for angle in angles]
    for index, (direction, node) in enumerate(nodes):
        angle = angles[index]
        padding = 48 if node["kind"] == "submenu" else 37
        requested = metrics.horizontalAdvance(node["label"]) + padding
        anchor = anchors[index]
        item_width = min(cap, max(62., requested))
        text_bounds = metrics.boundingRect(QtCore.QRect(0, 0, int(item_width - padding), 1000),
                                           QtCore.Qt.TextWordWrap, node["label"])
        height = max(20., text_bounds.height() + 6.)
        x = max(8., min(anchor.x() - item_width * .5, reference - 8. - item_width))
        rect = QtCore.QRectF(x, anchor.y() - height * .5, item_width, height)
        # Align the side rows into balanced columns, leaving the center dot clear.
        if math.cos(angle) < -.8:
            rect.moveRight(reference * .5 - 16.)
        elif math.cos(angle) > .8:
            rect.moveLeft(reference * .5 + 16.)
        elif math.cos(angle) < -.1:
            rect.moveRight(min(rect.right(), reference * .5 - 8.))
        elif math.cos(angle) > .1:
            rect.moveLeft(max(rect.left(), reference * .5 + 8.))
        regions.append(dict(rect=rect, anchor=anchor, node=node, direction=direction,
                            parent=None, before=None, angle=angle, wrap=True))
    # Tall labels expand away from the centre instead of losing words.
    ordered = sorted(regions, key=lambda region: abs(region["rect"].center().y() - center.y()))
    placed = []
    for region in ordered:
        rect = region["rect"]
        upward = region["anchor"].y() < center.y()
        for _ in range(len(regions) + 1):
            collisions = [other["rect"] for other in placed
                          if rect.adjusted(-3, -3, 3, 3).intersects(other["rect"])]
            if not collisions:
                break
            if upward:
                rect.moveBottom(min(other.top() for other in collisions) - 6.)
            else:
                rect.moveTop(max(other.bottom() for other in collisions) + 6.)
        placed.append(region)
    offset = QtCore.QPointF((width - reference) * .5, max(0., 8. - min(r["rect"].top() for r in regions)))
    center += offset
    for region in regions:
        region["rect"].translate(offset)
        region["anchor"] += offset
    return center, regions, max(center.y() + radius + 30., max(r["rect"].bottom() for r in regions) + 14.)


def publish(value, remember=True):
    global _layout
    value = validate(value)
    if remember:
        _undo.append(layout())
        del _undo[:-50]
        _redo.clear()
    cmds.optionVar(stringValue=(OPTION, json.dumps(value)))
    _layout = value
    for client in tuple(_clients):
        if isValid(client):
            client.refresh()
        else:
            _clients.discard(client)


def history(redo=False):
    source, destination = (_redo, _undo) if redo else (_undo, _redo)
    if source:
        value = source.pop()
        destination.append(layout())
        publish(value, remember=False)


def locate(value, identifier):
    """Return (container, key) for an entry, including nested submenu contents."""
    def search(container):
        keys = container.keys() if isinstance(container, dict) else range(len(container))
        for key in keys:
            node = container[key]
            if node is None:
                continue
            if node["id"] == identifier:
                return container, key
            if node["kind"] == "submenu":
                found = search(node["children"])
                if found:
                    return found
        return None
    return search(value["slots"]) or search(value["items"])


def node_by_id(identifier, value=None):
    found = locate(value or _layout, identifier)
    return found[0][found[1]] if found else None


def detach(container, key):
    if isinstance(container, dict):
        container[key] = None
    else:
        container.pop(key)


def swap_list_entries(first, second, commit=True):
    value = layout()
    left, right = locate(value, first), locate(value, second)
    if left is None or right is None or left[0] is not right[0] or not isinstance(left[0], list):
        raise ValueError("Выберите два пункта одного списка.")
    nodes = left[0]
    nodes[left[1]], nodes[right[1]] = nodes[right[1]], nodes[left[1]]
    if commit:
        publish(value)
    return value


def clear_pair(value, identifier):
    found = locate(value, identifier)
    if not found:
        return
    container, index = found
    if isinstance(container, list):
        row = next(row for row in list_rows(container) if any(n["id"] == identifier for n in row))
        for node in row:
            node.pop("pair", None)
    else:
        container[index].pop("pair", None)


def pair_entries(source, target, side="right", commit=True):
    """Place two independent functions beside each other without losing old partners."""
    value = layout()
    if isinstance(source, dict):
        node, incoming = payload_node(source, value)
    else:
        incoming = locate(value, source)
        node = incoming[0][incoming[1]] if incoming else None
    destination = locate(value, target)
    if (node is None or destination is None or node["id"] == target or side not in ("left", "right") or
            not isinstance(destination[0], list) or node["kind"] != "action" or
            destination[0][destination[1]]["kind"] != "action"):
        raise ValueError("Перетащите функцию рядом с другой функцией списка.")
    clear_pair(value, node["id"])
    clear_pair(value, target)
    if incoming:
        detach(*incoming)
    container, index = locate(value, target)
    partner = container[index]
    node["pair"] = partner["pair"] = "row_" + uuid.uuid4().hex
    container.insert(index if side == "left" else index + 1, node)
    value = validate(value)
    if commit:
        publish(value)
    return value


def payload_node(payload, value):
    if "action" in payload:
        if payload["action"] not in _buttons:
            raise ValueError("Выберите доступную функцию.")
        node = entry(payload["action"])
        # A catalog drag keeps one ID as it previews several destinations.
        if payload.get("id"):
            node["id"] = payload["id"]
        return node, None
    found = locate(value, payload.get("id"))
    if not found:
        raise ValueError("Этого пункта меню больше нет.")
    return found[0][found[1]], found


def shift_ring(slots, direction):
    """Free a slot by moving ring entries toward the nearest vacant direction."""
    start, count = CLOCKWISE.index(direction), len(CLOCKWISE)
    for distance in range(1, count):
        for step in (1, -1):
            if slots.get(CLOCKWISE[(start + step * distance) % count]) is None:
                for offset in range(distance, 0, -1):
                    slots[CLOCKWISE[(start + step * offset) % count]] = \
                        slots.get(CLOCKWISE[(start + step * (offset - 1)) % count])
                slots[direction] = None
                return True
    return False


def put_slot(direction, payload, commit=True):
    value = layout()
    incoming, source = payload_node(payload, value)
    if incoming["kind"] == "separator":
        raise ValueError("Разделители размещаются в списках, а не в круге.")
    old = value["slots"][direction]
    if old and old["id"] == incoming["id"]:
        return value
    if old and (locate({"slots": {}, "items": [old]}, incoming["id"]) or
                locate({"slots": {}, "items": [incoming]}, old["id"])):
        raise ValueError("Сначала переместите вложенные пункты в пустую позицию.")
    from_slot = source is not None and source[0] is value["slots"]
    # Ring entries make room by shifting along the ring; none is pushed into the list.
    if old and not from_slot and not shift_ring(value["slots"], direction):
        raise ValueError("Круг заполнен. Сначала вытащите из него пункт.")
    if source:
        container, key = source
        if old and from_slot:
            container[key] = old  # Dragging between occupied positions swaps them.
        else:
            detach(container, key)
    value["slots"][direction] = incoming
    if commit:
        publish(value)
    return validate(value)


def insert(payload, parent=None, before=None, commit=True):
    value = layout()
    incoming, source = payload_node(payload, value)
    owner = node_by_id(parent, value) if parent else None
    if parent and (not owner or owner["kind"] != "submenu"):
        raise ValueError("Выберите подменю, чтобы добавить в него пункты.")
    if parent and locate({"slots": {}, "items": [incoming]}, parent):
        raise ValueError("Подменю не может содержать само себя.")
    if before == incoming["id"]:
        return value
    if source:
        detach(*source)
    target = owner["children"] if owner else value["items"]
    index = next((i for i, node in enumerate(target) if node["id"] == before), len(target))
    target.insert(index, incoming)
    if commit:
        publish(value)
    return validate(value)


def remove(identifier, commit=True):
    value = layout()
    found = locate(value, identifier)
    if found:
        detach(*found)
        if commit:
            publish(value)
    return validate(value)


def rename(identifier, title):
    value = layout()
    node = node_by_id(identifier, value)
    if node and node["kind"] != "separator" and title.strip():
        node["label"] = title.strip()[:80]
        publish(value)


def icon_key(node):
    if node["kind"] == "action":
        return node["action"]
    children = node.get("children", [])
    return icon_key(children[0]) if children else None


def button_icon(key):
    button = _buttons.get(key)
    if button is None or not isValid(button) or button.icon().isNull():
        return None
    return button.icon()


def checked(action):
    button = _buttons.get(action)
    if button is None or not isValid(button) or not button.isCheckable():
        return None
    return button.isChecked()


def action_enabled(action):
    button = _buttons.get(action)
    return button is not None and isValid(button) and button.isEnabled()


def run_action(action):
    button = _buttons.get(action)
    if button is not None and isValid(button):
        QtCore.QTimer.singleShot(0, button.click)


def mime_data(payload):
    data = QtCore.QMimeData()
    data.setData(MIME, json.dumps(payload).encode("utf-8"))
    return data


def read_drop(event):
    try:
        return json.loads(bytes(event.mimeData().data(MIME)))
    except (ValueError, TypeError, AttributeError):
        return {}


class PieFooterButton(QtWidgets.QToolButton):
    SIZE = 32

    def __init__(self, parent):
        super().__init__(parent)
        self.dragging = self.drop_active = False
        self.setObjectName("pieAddRemoveButton")
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.set_mode(False)
        self.hide()

    def set_mode(self, dragging, drop_active=False):
        self.dragging, self.drop_active = bool(dragging), bool(drop_active)
        title = "Отпустите здесь, чтобы удалить" if dragging else "Добавить функцию в меню"
        self.setToolTip(title)
        self.setAccessibleName(title)
        self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        rect = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(QtGui.QColor("#424242" if self.isDown() else
                                      "#626262" if self.underMouse() or self.drop_active else "#525252"))
        painter.drawEllipse(rect)
        pen = QtGui.QPen(QtGui.QColor("#eeeeee"), 1.6)
        pen.setCapStyle(QtCore.Qt.RoundCap)
        pen.setJoinStyle(QtCore.Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.NoBrush)
        center = rect.center()
        x, y = center.x(), center.y()
        if self.dragging:
            painter.drawLine(QtCore.QLineF(x - 6, y - 5, x + 6, y - 5))
            painter.drawRoundedRect(QtCore.QRectF(x - 2, y - 8, 4, 3), 1, 1)
            painter.drawRoundedRect(QtCore.QRectF(x - 4.5, y - 3, 9, 10), 1, 1)
            for offset in (-1.5, 1.5):
                painter.drawLine(QtCore.QLineF(x + offset, y - 1, x + offset, y + 4))
        else:
            painter.drawLine(QtCore.QLineF(x - 6, y, x + 6, y))
            painter.drawLine(QtCore.QLineF(x, y - 6, x, y + 6))
        if self.hasFocus():
            painter.setPen(QtGui.QPen(QtGui.QColor("#a0a0a0"), 1, QtCore.Qt.DashLine))
            painter.drawEllipse(rect.adjusted(2, 2, -2, -2))
        painter.end()


class PieDragOverlay(QtWidgets.QWidget):
    """Stable drag targets: neighbours glide to the proposed layout as you move."""
    cleared = QtCore.Signal()

    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        self.source = None
        self.external = None
        self.pointer_owner = None
        self.settling = False
        self.proposal = None
        self.spec = None
        self.entries = {}
        self.hit_regions = []
        self.hit_panels = []
        self.positions = {}
        self.placeholder = QtCore.QRectF()
        self.floating = QtCore.QRectF()
        self.footer_rect = QtCore.QRectF()
        self.original_height = 0
        self.floating_opacity = 1.
        self.group = QtCore.QParallelAnimationGroup(self)
        self.group.finished.connect(self.animation_finished)
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.hide()

    def begin(self, region, point):
        self.cancel()
        self.positions = {r["node"]["id"]: QtCore.QRectF(r["rect"]) for r in self.canvas.regions if r["node"]}
        self.hit_regions = [dict(r, rect=QtCore.QRectF(r["rect"])) for r in self.canvas.regions]
        self.hit_panels = [dict(panel, rect=QtCore.QRectF(panel["rect"])) for panel in self.canvas.panels]
        self.entries = {r["node"]["id"]: dict(r) for r in self.hit_regions if r["node"]}
        self.source = region["node"]["id"]
        self.offset = point - region["rect"].topLeft()
        self.floating = QtCore.QRectF(region["rect"])
        self.placeholder = QtCore.QRectF(region["rect"])
        self.original = layout()
        self.footer_rect = QtCore.QRectF(self.canvas.footer.geometry())
        self.original_height = self.canvas.height()
        self.setGeometry(self.canvas.rect())
        self.show()
        self.raise_()
        QtWidgets.QApplication.instance().installEventFilter(self)
        self.canvas.setCursor(QtCore.Qt.ClosedHandCursor)
        self.canvas.update_footer()
        self.canvas.update()

    def begin_external(self, action, point, pointer_owner=None):
        node = entry(action)
        metrics = QtGui.QFontMetrics(self.canvas.menu_font())
        width = min(290, max(90, metrics.horizontalAdvance(node["label"]) + 38))
        rect = QtCore.QRectF(point.x() - width * .5, point.y() - 14, width, 28)
        region = dict(node=node, rect=rect, direction=None, parent=None, before=None)
        self.begin(region, point)
        self.external = node
        self.pointer_owner = pointer_owner
        self.entries[node["id"]] = region
        self.positions[node["id"]] = QtCore.QRectF(rect)
        self.move_entry(point)

    def animate(self, start, end, setter):
        if start == end:
            setter(end)
            return
        animation = QtCore.QVariantAnimation()
        animation.setDuration(DURATION)
        animation.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.valueChanged.connect(setter)
        self.group.addAnimation(animation)

    def set_position(self, identifier, value):
        self.positions[identifier] = value
        self.update()

    def set_placeholder(self, value):
        self.placeholder = value
        self.update()

    def set_floating(self, value):
        self.floating = value
        self.update()

    def set_floating_opacity(self, value):
        self.floating_opacity = value
        self.update()

    def move_entry(self, point):
        if not self.source or self.settling:
            return
        self.floating.moveTopLeft(point - self.offset)
        spec = self.canvas.drop_spec(point)
        target = self.hit(point)
        if spec != self.spec:
            self.spec = spec
            try:
                payload = (dict(action=self.external["action"], id=self.source) if self.external
                           else dict(id=self.source))
                self.proposal = self.canvas.propose_drop(payload, spec) if spec else None
            except ValueError:
                self.proposal = None
            self.canvas.reflow()
            self.entries.update({r["node"]["id"]: dict(r) for r in self.canvas.regions if r["node"]})
            target_rects = {r["node"]["id"]: r["rect"] for r in self.canvas.regions if r["node"]}
            destination = target_rects.get(self.source, target["rect"] if target else self.positions[self.source])
            self.group.stop()
            self.group.clear()
            for identifier in self.positions:
                if identifier != self.source:
                    self.animate(self.positions[identifier], target_rects.get(identifier, self.positions[identifier]),
                                 lambda value, identifier=identifier: self.set_position(identifier, value))
            self.animate(self.placeholder, QtCore.QRectF(destination), self.set_placeholder)
            self.group.start()
        self.canvas.update_footer(bool(spec and spec[0] == "remove"))
        self.update()

    def finish(self):
        if not self.source or self.settling:
            return
        if self.proposal is None or self.proposal == self.original:
            self.cancel()
            return
        # Publishing a proposal is a single editor history step, never a scene edit.
        value = self.proposal
        removing = self.spec and self.spec[0] == "remove"
        self.settling = True
        self.proposal = None
        publish(value)
        self.entries.update({r["node"]["id"]: dict(r) for r in self.canvas.regions if r["node"]})
        target = next((r["rect"] for r in self.canvas.regions if r["node"] and r["node"]["id"] == self.source),
                      self.placeholder)
        if removing:
            center = self.footer_rect.center()
            target = QtCore.QRectF(center.x() - 3, center.y() - 3, 6, 6)
        self.group.stop()
        self.group.clear()
        for region in self.canvas.regions:
            node = region["node"]
            if node and node["id"] in self.positions and node["id"] != self.source:
                identifier = node["id"]
                self.animate(self.positions[identifier], region["rect"],
                             lambda value, identifier=identifier: self.set_position(identifier, value))
        if not removing:
            self.animate(self.placeholder, QtCore.QRectF(target), self.set_placeholder)
        else:
            self.animate(self.floating_opacity, 0., self.set_floating_opacity)
        self.animate(self.floating, QtCore.QRectF(target), self.set_floating)
        if self.group.animationCount():
            self.group.start()
        else:
            self.clear()

    def animation_finished(self):
        if self.settling:
            self.clear()

    def clear(self):
        had_source = bool(self.source)
        self.group.stop()
        self.group.clear()
        self.source = None
        self.external = None
        self.pointer_owner = None
        self.settling = False
        self.proposal = self.spec = None
        self.footer_rect = QtCore.QRectF()
        self.original_height = 0
        self.floating_opacity = 1.
        self.positions.clear()
        self.entries.clear()
        self.hit_regions.clear()
        self.hit_panels.clear()
        self.hide()
        QtWidgets.QApplication.instance().removeEventFilter(self)
        self.canvas.setCursor(QtCore.Qt.OpenHandCursor)
        self.canvas.origin = self.canvas.pressed = None
        self.canvas.reflow()
        self.canvas.editor.updateGeometry()
        if hasattr(self.canvas.editor.window, "adjust_popup_size"):
            self.canvas.editor.window.adjust_popup_size()
        if had_source:
            self.cleared.emit()

    def cancel(self):
        self.clear()

    def hit(self, point):
        return next((region for region in self.hit_regions if region["rect"].contains(point)), None)

    def panel_at(self, point):
        return next((panel for panel in self.hit_panels if panel["rect"].contains(point)), None)

    def eventFilter(self, watched, event):
        if self.pointer_owner is not None:
            return False  # The catalog owns pointer/keyboard cleanup for this drag.
        if self.source and not self.settling and watched is self.canvas.footer:
            if event.type() == QtCore.QEvent.MouseMove:
                point = QtCore.QPointF(self.canvas.mapFromGlobal(event.globalPosition().toPoint()))
                self.move_entry(point)
                event.accept()
                return True
            if event.type() == QtCore.QEvent.MouseButtonRelease and event.button() == QtCore.Qt.LeftButton:
                point = QtCore.QPointF(self.canvas.mapFromGlobal(event.globalPosition().toPoint()))
                self.move_entry(point)
                self.canvas.editor.edit(self.finish)
                event.accept()
                return True
        if (event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress) and
                event.key() == QtCore.Qt.Key_Escape):
            event.accept()
            if event.type() == QtCore.QEvent.KeyPress:
                external = bool(self.external)
                self.cancel()
                if external:
                    return False  # Let the native QDrag loop cancel too.
            return True
        return False

    def paintEvent(self, event):
        if not self.source:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        removing = self.spec and self.spec[0] == "remove"
        if not removing:
            painter.setPen(QtGui.QPen(QtGui.QColor("#727272"), 1, QtCore.Qt.DashLine))
            painter.setBrush(QtGui.QColor("#404040"))
            rect = self.placeholder.adjusted(1, 1, -1, -1)
            painter.drawRoundedRect(rect, self.canvas.entry_radius(rect), self.canvas.entry_radius(rect))
        for identifier, region in self.entries.items():
            if identifier != self.source:
                self.canvas.paint_entry(painter, dict(region, rect=self.positions[identifier]))
        if self.external and not self.settling:
            painter.end()
            return  # The catalog ghost paints the pill across window boundaries.
        painter.setOpacity((1. if self.settling else .92) * self.floating_opacity)
        self.canvas.paint_entry(painter, dict(self.entries[self.source], rect=self.floating), hovered=True)
        painter.setOpacity(self.floating_opacity if removing else 1.)
        painter.setPen(QtGui.QPen(QtGui.QColor("#a0a0a0"), 1))
        painter.setBrush(QtCore.Qt.NoBrush)
        rect = self.floating.adjusted(1, 1, -1, -1)
        painter.drawRoundedRect(rect, self.canvas.entry_radius(rect), self.canvas.entry_radius(rect))
        painter.end()


class NativePieCanvas(QtWidgets.QWidget):
    """Draw/hit-test menu entries in the staggered radial arrangement."""
    ROW = 24
    BUTTON_RADIUS = 12.
    INSERT_SNAP = 8.
    INSERT_SIDE = 10.

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setMinimumWidth(240)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setContextMenuPolicy(QtCore.Qt.PreventContextMenu)
        self.regions = []
        self.panels = []
        self.origin = None
        self.pressed = None
        self.hover = None
        self.drop_target = None
        self.expanded = []
        self.states = {}
        self.background = None
        self.footer = PieFooterButton(self)
        self.footer.clicked.connect(self.add_from_footer)
        self.drag = PieDragOverlay(self)
        self.refresh()

    def menu_font(self):
        font = QtGui.QFont(self.font())
        font.setPixelSize(11)
        return font

    def refresh(self):
        self.expanded = [identifier for identifier in self.expanded if node_by_id(identifier)]
        self.states = {}

        def scan(nodes):
            for node in nodes:
                if not node:
                    continue
                if node["kind"] == "action":
                    self.states[node["id"]] = checked(node["action"])
                elif node["kind"] == "submenu":
                    scan(node["children"])
        scan(list(_layout["slots"].values()) + _layout["items"])
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def hideEvent(self, event):
        self.drag.cancel()
        super().hideEvent(event)

    def reflow(self):
        width = max(240, self.width())
        metrics = QtGui.QFontMetrics(self.menu_font())
        self.regions, self.panels = [], []
        value = self.drag.proposal if hasattr(self, "drag") and self.drag.proposal is not None else _layout
        self.pie_center, self.regions, y = radial_geometry(width, metrics, value)
        if not self.regions and self.editor.editing:
            # One add target for an empty ring, never holes among active entries.
            self.pie_center = QtCore.QPointF(width * .5, 30)
            self.regions.append(dict(rect=QtCore.QRectF(width * .5 - 17, 20, 34, 20),
                                     node=None, direction="N", parent=None, before=None))
            y = 65
        self.radial_bottom = y
        # Open submenu panels are part of this same draggable canvas.
        for identifier in self.expanded:
            node = node_by_id(identifier, value)
            if not node or node["kind"] != "submenu":
                continue
            y = self.add_panel(node["children"], y, identifier, node["label"], metrics)
            y += 12
        y = self.add_panel(value["items"], y, None, None, metrics)
        if self.editor.editing:
            # Keep the trash target still while the existing live preview moves.
            if self.drag.source and not self.drag.footer_rect.isEmpty():
                rect = self.drag.footer_rect
                height = int(max(y + 20, self.drag.original_height, rect.bottom() + 12))
            else:
                rect = QtCore.QRectF((self.width() - self.footer.SIZE) * .5, y + 20,
                                     self.footer.SIZE, self.footer.SIZE)
                height = int(rect.bottom() + 12)
            self.footer.setGeometry(rect.toRect())
            self.footer.show()
        else:
            height = int(y + 20)
            self.footer.hide()
        if height != self.height():
            self.setFixedHeight(height)
            self.updateGeometry()
        if hasattr(self, "drag"):
            self.drag.setGeometry(self.rect())
        self.update_footer()
        self.update()

    def add_from_footer(self):
        if self.editor.editing and not self.drag.source:
            self.editor.add_to_list()

    def update_footer(self, drop_active=False):
        self.footer.set_mode(bool(self.drag.source), drop_active)
        if self.editor.editing:
            self.footer.raise_()

    def trash_hit(self, point):
        if not self.editor.editing or self.footer.isHidden():
            return False
        rect = self.drag.footer_rect if self.drag.source else QtCore.QRectF(self.footer.geometry())
        delta = point - rect.center()
        return delta.x() ** 2 + delta.y() ** 2 <= (rect.width() * .5 + 6) ** 2

    def add_panel(self, nodes, y, parent, title, metrics):
        rows = list_rows(nodes)

        def requested(node):
            return metrics.horizontalAdvance(node.get("label", "")) + 46
        widths = [requested(row[0]) if len(row) == 1 else 2 * max(requested(n) for n in row) + 10 for row in rows]
        width = min(self.width() - 24, max([155] + widths))
        x = (self.width() - width) * .5
        header = 21 if title else 0
        heights = []
        for row in rows:
            if len(row) == 1:
                heights.append(self.ROW)
                continue
            cell_width = (width - 10) * .5
            text_heights = []
            for node in row:
                padding = 34 if button_icon(icon_key(node)) else 12
                bounds = metrics.boundingRect(QtCore.QRect(0, 0, int(cell_width - padding), 1000),
                                              QtCore.Qt.TextWordWrap, node["label"])
                text_heights.append(bounds.height() + 6)
            heights.append(max([20] + text_heights) + 4)
        height = header + (sum(heights) if rows else self.ROW) + 8
        rect = QtCore.QRectF(x, y, width, height)
        self.panels.append(dict(rect=rect, parent=parent, title=title))
        indices = {node["id"]: index for index, node in enumerate(nodes)}
        row_y = y + header + 4
        for i, row in enumerate(rows):
            cell_width = (width - 6 - (4 if len(row) == 2 else 0)) / len(row)
            for column, node in enumerate(row):
                index = indices[node["id"]]
                self.regions.append(dict(rect=QtCore.QRectF(x + 3 + column * (cell_width + 4), row_y + 2,
                                                            cell_width, heights[i] - 4),
                                         node=node, direction=None, parent=parent, paired=len(row) == 2,
                                         wrap=len(row) == 2,
                                         before=nodes[index + 1]["id"] if index + 1 < len(nodes) else None))
            row_y += heights[i]
        return y + height

    def hit(self, point):
        return next((region for region in self.regions if region["rect"].contains(point)), None)

    def panel_at(self, point):
        return next((panel for panel in self.panels if panel["rect"].contains(point)), None)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        self.paint_contents(painter)
        painter.end()

    def paint_contents(self, painter):
        if self.background:
            painter.fillRect(self.rect(), QtGui.QColor(self.background))
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setFont(self.menu_font())
        self.paint_underlay(painter)
        painter.setPen(QtGui.QPen(QtGui.QColor("#151515"), 1))
        painter.setBrush(QtGui.QColor("#777777"))
        painter.drawEllipse(self.pie_center, 5, 5)
        for panel in self.panels:
            if panel["title"]:
                painter.setPen(QtGui.QColor("#94bbd6"))
                painter.drawText(panel["rect"].adjusted(8, 0, -8, -panel["rect"].height() + 20),
                                 QtCore.Qt.AlignVCenter,
                                 QtGui.QFontMetrics(painter.font()).elidedText(
                                     panel["title"], QtCore.Qt.ElideRight, int(panel["rect"].width() - 16)))
        for region in self.regions:
            node, rect = region["node"], region["rect"]
            if node is not None and self.drag.source:
                continue
            selected = (region["direction"] == self.editor.direction if region["direction"] else
                        node is not None and node["id"] == self.editor.identifier)
            hovered = region is self.hover or (self.hover is not None and self.hover.get("node") is node)
            if node is None:
                if self.editor.editing or self.drop_target:
                    painter.setPen(QtGui.QPen(QtGui.QColor("#61727f"), 1, QtCore.Qt.DashLine))
                    painter.setBrush(QtGui.QColor("#363b40"))
                    painter.drawRoundedRect(rect, self.entry_radius(rect), self.entry_radius(rect))
                    painter.setPen(QtGui.QColor("#91b8d4"))
                    painter.drawText(rect, QtCore.Qt.AlignCenter, "+")
                continue
            self.paint_entry(painter, region, selected, hovered)
        if self.drop_target:
            rect, inside, below = self.drop_target
            painter.setPen(QtGui.QPen(QtGui.QColor("#727272"), 1, QtCore.Qt.DashLine))
            painter.setBrush(QtCore.Qt.NoBrush)
            if inside:
                painter.drawRoundedRect(rect, self.entry_radius(rect), self.entry_radius(rect))
            else:
                y = rect.bottom() if below else rect.top()
                painter.drawLine(QtCore.QLineF(rect.left(), y, rect.right(), y))

    def entry_radius(self, rect):
        return min(self.BUTTON_RADIUS, rect.width() * .5, rect.height() * .5)

    def paint_entry(self, painter, region, selected=False, hovered=False):
        """Draw labels and icons at their native size, including during a drag."""
        node, rect = region["node"], region["rect"]
        painter.save()
        painter.setClipRect(rect.adjusted(-1, -1, 1, 1), QtCore.Qt.IntersectClip)
        painter.setFont(self.menu_font())
        if node["kind"] == "separator":
            painter.setPen(QtGui.QColor("#6a6a6a"))
            painter.drawLine(QtCore.QLineF(rect.left() + 7, rect.center().y(), rect.right() - 7, rect.center().y()))
            painter.restore()
            return
        state = self.states.get(node["id"])
        border = "#85bbdd" if selected else "#8bbc9a" if state else "#111111"
        fill = ("#486080" if selected else "#527d60" if state and hovered else
                "#486b53" if state else "#5a6066" if hovered else "#494949")
        painter.setPen(QtGui.QPen(QtGui.QColor(border), 1))
        painter.setBrush(QtGui.QColor(fill))
        painter.drawRoundedRect(rect, self.entry_radius(rect), self.entry_radius(rect))
        start = rect.left() + 6
        icon = button_icon(icon_key(node))
        enabled = self.entry_enabled(node)
        if icon is not None:
            icon.paint(painter, QtCore.QRectF(start, rect.center().y() - PIE_SIZE * .5,
                                              PIE_SIZE, PIE_SIZE).toRect(),
                       QtCore.Qt.AlignCenter, QtGui.QIcon.Normal if enabled else QtGui.QIcon.Disabled)
            start += PIE_SIZE + 4
        right = rect.right() - 6
        if node["kind"] == "submenu":
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(QtGui.QColor("#d6d6d6"))
            painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(right - 4, rect.center().y() - 3),
                                                 QtCore.QPointF(right, rect.center().y()),
                                                 QtCore.QPointF(right - 4, rect.center().y() + 3)]))
            right -= 10
        painter.setPen(QtGui.QColor("#e9edf1" if enabled else "#858585"))
        text_rect = QtCore.QRectF(start, rect.top(), max(1, right - start), rect.height())
        if region.get("wrap"):
            painter.drawText(text_rect, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft |
                             QtCore.Qt.TextWordWrap, node["label"])
        else:
            title = QtGui.QFontMetrics(painter.font()).elidedText(node["label"], QtCore.Qt.ElideRight,
                                                                  int(text_rect.width()))
            painter.drawText(text_rect, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft, title)
        painter.restore()

    def entry_enabled(self, node):
        return True

    def paint_underlay(self, painter):
        pass

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.origin = event.position().toPoint()
            self.pressed = self.hit(event.position())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag.source and not self.drag.settling:
            self.drag.move_entry(event.position())
            event.accept()
            return
        target = self.hit(event.position())
        if (self.editor.editing and self.pressed and self.pressed["node"] and self.origin is not None and
                event.buttons() & QtCore.Qt.LeftButton and
                (event.position().toPoint() - self.origin).manhattanLength() >=
                QtWidgets.QApplication.startDragDistance()):
            self.drag.begin(self.pressed, QtCore.QPointF(self.origin))
            self.origin = None
            self.pressed = None
            self.drag.move_entry(event.position())
            return
        self.hover = target
        self.setCursor(QtCore.Qt.OpenHandCursor if target and self.editor.editing and target["node"]
                       else QtCore.Qt.ArrowCursor)
        if self.editor.editing:
            title = (target["node"].get("label", "Разделитель") if target and target["node"]
                     else "Пустая позиция")
            self.setToolTip(title + "\nПеретащите, чтобы переместить; на корзину — чтобы удалить."
                            "\nПКМ — действия, двойной щелчок — переименовать.")
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton and self.drag.source and not self.drag.settling:
            self.drag.move_entry(event.position())
            self.editor.edit(self.drag.finish)
            event.accept()
            return
        if event.button() == QtCore.Qt.RightButton and self.editor.editing and not self.drag.source:
            menu = self.editor.context_menu(event.position().toPoint())
            chosen = menu.exec(event.globalPosition().toPoint())
            if chosen is not None and callable(chosen.data()):
                chosen.data()()
            event.accept()
            return
        target = self.hit(event.position())
        if event.button() == QtCore.Qt.LeftButton and self.origin is not None:
            if target:
                self.editor.select(target)
                node = target["node"]
                if node and node["kind"] == "submenu":
                    identifier = node["id"]
                    if identifier in self.expanded:
                        self.expanded.remove(identifier)
                    else:
                        self.expanded.append(identifier)
                    self.reflow()
                elif node is None and self.editor.editing:
                    self.editor.add_function()
            elif (panel := self.panel_at(event.position())):
                self.editor.direction = None
                self.editor.identifier = panel["parent"]
                self.editor.container = panel["parent"]
                self.editor.refresh()
        self.origin = self.pressed = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        target = self.hit(event.position())
        if target and target["node"] and target["node"]["kind"] != "separator" and self.editor.editing:
            self.editor.select(target)
            self.editor.rename_selected()

    def contextMenuEvent(self, event):
        event.accept()

    def insertion_boundary(self, point):
        """Larger invisible row targets; drawing and animation stay unchanged."""
        dragging = self.drag.source and not self.drag.settling
        regions = self.drag.hit_regions if dragging else self.regions
        panels = self.drag.hit_panels if dragging else self.panels
        candidates = []
        for panel in panels:
            rect = panel["rect"]
            if not rect.left() - self.INSERT_SIDE <= point.x() <= rect.right() + self.INSERT_SIDE:
                continue
            rows = {}
            for region in regions:
                if (region["node"] is not None and not region["direction"] and
                        region["parent"] == panel["parent"] and rect.contains(region["rect"].center())):
                    rows.setdefault(region["rect"].top(), []).append(region)
            rows = [sorted(row, key=lambda item: item["rect"].left()) for _, row in sorted(rows.items())]
            for index in range(len(rows) + 1) if rows else ():
                top = rows[index][0]["rect"].top() if index < len(rows) else None
                bottom = max(r["rect"].bottom() for r in rows[index - 1]) if index else None
                y = (top + bottom) * .5 if index and index < len(rows) else top - 2 if not index else bottom + 2
                if abs(point.y() - y) <= self.INSERT_SNAP:
                    candidates.append(dict(parent=panel["parent"],
                                           before=rows[index][0]["node"]["id"] if index < len(rows) else None,
                                           rect=QtCore.QRectF(rect.left() + 3, y, rect.width() - 6, 0)))
        return min(candidates, key=lambda item: abs(point.y() - item["rect"].top()), default=None)

    def drop_spec(self, point):
        dragging = self.drag.source and not self.drag.settling
        if dragging and self.trash_hit(point):
            return ("remove", self.drag.source)
        boundary = self.insertion_boundary(point)
        if boundary:
            return ("list", boundary["parent"], boundary["before"])
        target = self.drag.hit(point) if dragging else self.hit(point)
        if target:
            if target["direction"]:
                return ("slot", target["direction"])
            node, rect = target["node"], target["rect"]
            source = self.drag.external or (node_by_id(self.drag.source) if self.drag.source else None)
            if (target.get("paired") and source and source.get("pair") == node.get("pair") and
                    source["id"] != node["id"]):
                source_location = locate(_layout, source["id"])
                target_location = locate(_layout, node["id"])
                if source_location[0] is target_location[0] and isinstance(source_location[0], list):
                    return ("swap", node["id"])
            relative = (point.y() - rect.top()) / rect.height()
            horizontal = (point.x() - rect.left()) / rect.width()
            if (source and source["kind"] == "action" and node["kind"] == "action" and
                    source["id"] != node["id"] and .25 <= relative <= .75):
                return ("pair", node["id"], "left" if horizontal < .5 else "right")
            if node["kind"] == "submenu" and .25 <= relative <= .75:
                return ("list", node["id"], None)
            return ("list", target["parent"], target["before"] if relative > .5 else node["id"])
        empty = self.ring_drop_direction(point)
        if empty:
            return ("slot", empty)
        panel = self.drag.panel_at(point) if dragging else self.panel_at(point)
        return ("list", panel["parent"], None) if panel else None

    def ring_drop_direction(self, point):
        if point.y() > self.radial_bottom - 12 or point.y() < 8:
            return None
        delta = point - self.pie_center
        distance = (delta.x() ** 2 + delta.y() ** 2) ** .5
        radius = max(58., self.pie_center.y() - 24.)
        if 18 < distance < radius + 25:
            return next((direction for direction in CLOCKWISE if _layout["slots"][direction] is None), None)
        return None

    def propose_drop(self, payload, spec):
        if spec[0] == "remove":
            return layout() if "action" in payload else remove(payload["id"], commit=False)
        if spec[0] == "slot":
            return put_slot(spec[1], payload, commit=False)
        if spec[0] == "swap":
            return swap_list_entries(payload["id"], spec[1], commit=False)
        if spec[0] == "pair":
            return pair_entries(payload if "action" in payload else payload["id"], spec[1], spec[2], commit=False)
        return insert(payload, spec[1], spec[2], commit=False)

    def leaveEvent(self, event):
        self.hover = None
        self.update()
        super().leaveEvent(event)


class FunctionButton(QtWidgets.QToolButton):
    def __init__(self, palette, action, group, title):
        super().__init__(palette.contents)
        self.palette, self.action, self.group = palette, action, group
        self.node = entry(action)
        self.origin = None
        self.setText(title)
        self.setAccessibleName(title)
        self.setToolTip((group + " · " if group else "") + title +
                        "\nПеретащите в меню или щёлкните, чтобы добавить.")
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.setFixedHeight(28)
        self.setCursor(QtCore.Qt.OpenHandCursor)
        self.clicked.connect(lambda: palette.choose(action))

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        self.palette.editor.canvas.paint_entry(
            painter, dict(node=self.node, rect=QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)),
            hovered=self.underMouse() or self.isDown())
        painter.end()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.origin = event.position().toPoint()
            self.setDown(True)
            self.setFocus(QtCore.Qt.MouseFocusReason)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (self.origin is not None and event.buttons() & QtCore.Qt.LeftButton and
                (event.position().toPoint() - self.origin).manhattanLength() >=
                QtWidgets.QApplication.startDragDistance()):
            self.origin = None
            self.setDown(False)
            self.palette.start_drag(self, event.globalPosition().toPoint())
            event.accept()
            return
        if self.origin is not None and event.buttons() & QtCore.Qt.LeftButton:
            self.setDown(self.rect().contains(event.position().toPoint()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            clicked = self.origin is not None and self.rect().contains(event.position().toPoint())
            self.origin = None
            self.setDown(False)
            event.accept()
            if clicked:
                self.click()
            return
        self.origin = None
        super().mouseReleaseEvent(event)


class FunctionDragGhost(QtWidgets.QWidget):
    """Input-transparent pill follows the pointer without a native drag loop."""
    def __init__(self, palette, node, width):
        flags = (QtCore.Qt.ToolTip | QtCore.Qt.FramelessWindowHint | QtCore.Qt.NoDropShadowWindowHint |
                 QtCore.Qt.WindowTransparentForInput | QtCore.Qt.WindowDoesNotAcceptFocus)
        super().__init__(palette, flags)
        self.canvas = palette.editor.canvas
        self.node = node
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        self.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.setFixedSize(width, 28)

    def follow(self, point):
        self.move(point - QtCore.QPoint(self.width() // 2, 14))
        if self.isHidden():
            self.show()
        self.raise_()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), QtCore.Qt.transparent)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setOpacity(.92)
        rect = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        self.canvas.paint_entry(painter, dict(node=self.node, rect=rect), hovered=True)
        painter.setOpacity(1.)
        painter.setPen(QtGui.QPen(QtGui.QColor("#a0a0a0"), 1))
        painter.setBrush(QtCore.Qt.NoBrush)
        painter.drawRoundedRect(rect, self.canvas.entry_radius(rect), self.canvas.entry_radius(rect))
        painter.end()


class FunctionPicker(QtWidgets.QDialog):
    """A frameless tool window that closes on an outside click, like a popup.

    Not Qt.Popup: the Model Pack editor is a Tool window, and the activation that
    follows a click on it would close a real popup the moment it appears.
    """
    def __init__(self, editor, callback, title="Функции меню"):
        super().__init__(editor, QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint |
                         QtCore.Qt.NoDropShadowWindowHint)
        self.editor, self.callback = editor, callback
        self.dragging = False
        self.ghost = self.source_button = None
        self.cursor_override = False
        editor.canvas.drag.cleared.connect(self.overlay_cleared)
        self.setWindowTitle(title)
        self.setModal(False)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_NoMouseReplay)
        self.setAutoFillBackground(False)
        self.setFixedWidth(326)
        self.setStyleSheet(
            "QLabel { color: #eeeeee; background: transparent; border: none; }"
            'QLabel[heading="true"] { color: #aaaaaa; padding-top: 9px; padding-bottom: 2px; }'
            "QLineEdit { background: #474747; color: #eeeeee; border: 1px solid #555555; "
            "border-radius: 7px; padding: 5px 7px; min-height: 18px; }"
            "QScrollArea, QWidget#pieCatalogContents { background: transparent; border: 0; }"
            "QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }"
            "QScrollBar::handle:vertical { background: #666666; border-radius: 4px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QToolButton#pieCatalogClose { background: #494949; color: #eeeeee; border: 0; border-radius: 11px; }"
            "QToolButton#pieCatalogClose:hover { background: #626262; }")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        header = QtWidgets.QHBoxLayout()
        self.title = QtWidgets.QLabel(title)
        self.title.setAlignment(QtCore.Qt.AlignCenter)
        header.addWidget(self.title, 1)
        close = QtWidgets.QToolButton()
        close.setObjectName("pieCatalogClose")
        close.setText("×")
        close.setFixedSize(22, 22)
        close.setToolTip("Закрыть")
        close.clicked.connect(self.close)
        header.addWidget(close)
        layout.addLayout(header)
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Поиск функций...")
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.contents = QtWidgets.QWidget()
        self.contents.setObjectName("pieCatalogContents")
        rows = QtWidgets.QVBoxLayout(self.contents)
        rows.setContentsMargins(0, 0, 4, 0)
        rows.setSpacing(4)
        self.buttons = []
        self.groups = {}
        for action, group, label in CATALOG:
            if group not in self.groups:
                heading = QtWidgets.QLabel(group)
                heading.setProperty("heading", True)
                heading.setVisible(bool(group))
                rows.addWidget(heading)
                self.groups[group] = [heading, []]
            button = FunctionButton(self, action, group, label)
            self.buttons.append(button)
            self.groups[group][1].append(button)
            rows.addWidget(button)
        self.empty = QtWidgets.QLabel("Нет подходящих функций")
        self.empty.setAlignment(QtCore.Qt.AlignCenter)
        self.empty.hide()
        rows.addWidget(self.empty)
        rows.addStretch()
        self.scroll.setWidget(self.contents)
        layout.addWidget(self.scroll, 1)
        self.search.textChanged.connect(self.filter_functions)
        self.resize(self.width(), 480)

    def filter_functions(self, text):
        text = text.casefold().strip()
        for button in self.buttons:
            button.setVisible(text in (button.group + " " + button.text()).casefold())
        for group, (heading, buttons) in self.groups.items():
            heading.setVisible(bool(group) and any(not button.isHidden() for button in buttons))
        self.empty.setVisible(all(button.isHidden() for button in self.buttons))
        self.scroll.verticalScrollBar().setValue(0)

    def open_at(self, anchor):
        screen = QtGui.QGuiApplication.screenAt(anchor.center()) or QtGui.QGuiApplication.primaryScreen()
        available = screen.availableGeometry()
        self.resize(self.width(), min(480, available.height() - 24))
        x = anchor.right() + 8
        if x + self.width() > available.right():
            x = anchor.left() - self.width() - 8
        x = max(available.left() + 4, min(x, available.right() - self.width() - 4))
        y = max(available.top() + 4, min(anchor.top(), available.bottom() - self.height() - 4))
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        self.search.setFocus()
        QtWidgets.QApplication.instance().installEventFilter(self)

    def choose(self, action):
        if not self.dragging and self.editor.editing:
            self.callback(action)
            self.close()

    def start_drag(self, button, global_point=None):
        if self.dragging or not self.editor.editing:
            return
        canvas = self.editor.canvas
        if canvas.drag.source:
            canvas.drag.cancel()
        global_point = global_point if global_point is not None else button.mapToGlobal(button.rect().center())
        canvas.drag.begin_external(button.action, QtCore.QPointF(canvas.mapFromGlobal(global_point)),
                                   pointer_owner=self)
        self.dragging = True
        self.source_button = button
        button.setDown(False)
        button.origin = None
        try:
            self.ghost = FunctionDragGhost(self, canvas.drag.external, int(canvas.drag.floating.width()))
            QtWidgets.QApplication.instance().installEventFilter(self)
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.ClosedHandCursor)
            self.cursor_override = True
            self.move_pointer(global_point)
        except Exception:
            canvas.drag.cancel()
            self.cleanup_pointer()
            raise

    def over_canvas(self, global_point):
        canvas = self.editor.canvas
        if not isValid(canvas) or not canvas.isVisible() or not self.editor.editing:
            return False
        point = canvas.mapFromGlobal(global_point)
        return canvas.visibleRegion().contains(point) and not self.frameGeometry().contains(global_point)

    def move_pointer(self, global_point):
        if not self.dragging:
            return
        canvas = self.editor.canvas
        if not isValid(canvas) or not canvas.drag.external or canvas.drag.settling:
            self.cleanup_pointer()
            return
        if self.ghost is not None and isValid(self.ghost):
            self.ghost.follow(global_point)
        point = (QtCore.QPointF(canvas.mapFromGlobal(global_point)) if self.over_canvas(global_point)
                 else QtCore.QPointF(-10000, -10000))
        canvas.drag.move_entry(point)

    def finish_pointer(self, global_point=None, cancel=False):
        if not self.dragging:
            return
        canvas = self.editor.canvas
        try:
            if isValid(canvas) and canvas.drag.external and not canvas.drag.settling:
                if cancel:
                    canvas.drag.cancel()
                else:
                    self.move_pointer(global_point)
                    if not self.editor.edit(canvas.drag.finish):
                        canvas.drag.cancel()
        finally:
            self.cleanup_pointer()

    def cleanup_pointer(self):
        self.dragging = False
        if self.cursor_override:
            QtWidgets.QApplication.restoreOverrideCursor()
            self.cursor_override = False
        if self.source_button is not None and isValid(self.source_button):
            self.source_button.setDown(False)
            self.source_button.origin = None
            if QtWidgets.QWidget.mouseGrabber() is self.source_button:
                self.source_button.releaseMouse()
        self.source_button = None
        if self.ghost is not None and isValid(self.ghost):
            self.ghost.hide()
            self.ghost.deleteLater()
        self.ghost = None

    def overlay_cleared(self):
        if self.dragging:
            self.cleanup_pointer()

    def eventFilter(self, watched, event):
        kind = event.type()
        if not self.dragging:
            if not self.isVisible():
                return False
            if (kind == QtCore.QEvent.MouseButtonPress and isinstance(watched, QtWidgets.QWidget) and
                    watched.window() is not self):
                self.close()  # The outside click still reaches its target.
            elif (kind == QtCore.QEvent.KeyPress and event.key() == QtCore.Qt.Key_Escape and
                    isinstance(watched, QtWidgets.QWidget) and watched.window() is self):
                self.close()
                return True
            return False
        if kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress) and event.key() == QtCore.Qt.Key_Escape:
            if kind == QtCore.QEvent.KeyPress:
                self.finish_pointer(cancel=True)
            event.accept()
            return True
        # Let QWidgetWindow update Qt's implicit mouse grab before handling the
        # forwarded mouse event.
        if kind != QtCore.QEvent.ApplicationDeactivate and not isinstance(watched, QtWidgets.QWidget):
            return False
        if kind == QtCore.QEvent.MouseMove:
            if event.buttons() & QtCore.Qt.LeftButton:
                self.move_pointer(event.globalPosition().toPoint())
            else:
                self.finish_pointer(cancel=True)
            event.accept()
            return True
        if kind == QtCore.QEvent.MouseButtonRelease and event.button() == QtCore.Qt.LeftButton:
            self.finish_pointer(event.globalPosition().toPoint())
            event.accept()
            return True
        if kind == QtCore.QEvent.MouseButtonPress:
            if event.button() == QtCore.Qt.RightButton:
                self.finish_pointer(cancel=True)
            event.accept()
            return True
        if kind == QtCore.QEvent.Wheel:
            event.accept()
            return True
        if kind == QtCore.QEvent.ApplicationDeactivate:
            self.finish_pointer(cancel=True)
        return False

    def hideEvent(self, event):
        if self.dragging:
            self.finish_pointer(cancel=True)
        QtWidgets.QApplication.instance().removeEventFilter(self)
        super().hideEvent(event)
        self.deleteLater()

    def closeEvent(self, event):
        if self.dragging:
            self.finish_pointer(cancel=True)
        QtWidgets.QApplication.instance().removeEventFilter(self)
        super().closeEvent(event)
        self.deleteLater()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), QtCore.Qt.transparent)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(QtGui.QColor("#303030"))
        painter.drawRoundedRect(QtCore.QRectF(self.rect()), 14, 14)
        painter.end()


class InlinePieEditor(QtWidgets.QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.editing = False
        self.direction = self.identifier = self.container = None
        self.force_list = False
        self.last_error = ""
        self.function_picker = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.canvas = NativePieCanvas(self)
        layout.addWidget(self.canvas)
        _clients.add(self)
        self.refresh()
        self.hide()

    def set_editing(self, enabled):
        self.editing = bool(enabled)
        if not enabled:
            self.canvas.drag.cancel()
        self.setVisible(self.editing)
        self.refresh()

    def hideEvent(self, event):
        self.close_functions()
        super().hideEvent(event)

    def close_functions(self):
        if self.function_picker is not None and isValid(self.function_picker):
            self.function_picker.close()

    def open_functions(self, callback):
        if not self.editing:
            return None
        self.close_functions()
        picker = FunctionPicker(self, callback)
        self.function_picker = picker
        anchor = QtCore.QRect(self.canvas.mapToGlobal(QtCore.QPoint()), self.canvas.size())
        picker.open_at(anchor)
        return picker

    def refresh(self):
        if self.direction:
            node = _layout["slots"][self.direction]
            self.identifier = node["id"] if node else None
        if self.identifier and node_by_id(self.identifier) is None:
            self.identifier = self.container = None
        self.canvas.refresh()
        self.updateGeometry()
        if hasattr(self.window, "adjust_popup_size") and not self.canvas.drag.source:
            self.window.adjust_popup_size()

    def edit(self, operation):
        try:
            operation()
            self.last_error = ""
            return True
        except (ValueError, RuntimeError) as error:
            self.last_error = str(error)
            QtWidgets.QToolTip.showText(QtGui.QCursor.pos(), self.last_error, self.canvas)
            return False

    def context_menu(self, point):
        region = self.canvas.hit(QtCore.QPointF(point))
        panel = self.canvas.panel_at(QtCore.QPointF(point))
        if region:
            self.select(region)
        else:
            self.direction = None
            self.identifier = self.container = panel["parent"] if panel else None
            self.force_list = panel is not None
            self.refresh()
        node = node_by_id(self.identifier) if self.identifier else None
        menu = QtWidgets.QMenu(self.canvas)
        menu.setStyleSheet("QMenu { background: #353535; color: #ededed; border: 1px solid #686868; }"
                           "QMenu::item { padding: 6px 18px; } QMenu::item:selected { background: #486080; }"
                           "QMenu::item:disabled { color: #888888; }")

        def item(title, callback, enabled=True, parent=menu):
            action = parent.addAction(title)
            action.setEnabled(enabled)
            action.setData(callback)
            return action
        item("Добавить функцию в подменю..." if node and node["kind"] == "submenu" else "Добавить функцию...",
             self.add_function if (node and node["kind"] == "submenu") or panel else self.add_radial_function)
        item("Добавить в нижний список...", self.add_to_list)
        item("Добавить подменю...", self.add_submenu)
        if (region and not region["direction"]) or panel:
            item("Добавить разделитель", self.add_separator)
        if node:
            if node["kind"] == "action":
                item("Заменить функцию...", self.replace_function)
            item("Переименовать...", self.rename_selected, node["kind"] != "separator")
            item("Удалить", self.remove_selected)
            positions = menu.addMenu("Переместить в позицию")
            for direction in DIRECTIONS:
                item(direction, lambda direction=direction, identifier=node["id"]:
                     self.edit(lambda: put_slot(direction, dict(id=identifier))), parent=positions,
                     enabled=node["kind"] != "separator")
            item("Переместить в нижний список",
                 lambda identifier=node["id"]: self.edit(lambda: insert(dict(id=identifier))))
        menu.addSeparator()
        item("Отменить правку", lambda: history(), bool(_undo))
        item("Повторить правку", lambda: history(True), bool(_redo))
        item("Восстановить меню по умолчанию", lambda: self.edit(lambda: publish(default_layout(False))))
        return menu

    def replace_function(self):
        identifier = self.identifier

        def replace(action):
            def operation():
                value = layout()
                found = locate(value, identifier)
                if found:
                    replacement = entry(action)
                    if found[0][found[1]].get("pair"):
                        replacement["pair"] = found[0][found[1]]["pair"]
                    found[0][found[1]] = replacement
                    publish(value)
            self.edit(operation)
        return self.open_functions(replace)

    def add_separator(self):
        value = layout()
        owner = node_by_id(self.container, value) if self.container else None
        (owner["children"] if owner else value["items"]).append(entry())
        self.edit(lambda: publish(value))

    def select(self, region):
        self.direction = region["direction"]
        node = region["node"]
        self.identifier = node["id"] if node else None
        self.container = self.identifier if node and node["kind"] == "submenu" else region["parent"]
        self.force_list = region["direction"] is None
        self.refresh()

    def add_node(self, node):
        def operation():
            value = layout()
            if self.direction and not self.container:
                old = value["slots"][self.direction]
                if old:
                    value["items"].append(old)
                value["slots"][self.direction] = node
            elif self.container:
                owner = node_by_id(self.container, value)
                if owner and owner["kind"] == "submenu":
                    owner["children"].append(node)
            elif self.force_list:
                value["items"].append(node)
            else:
                empty = next((direction for direction in DIRECTIONS if value["slots"][direction] is None), None)
                if empty:
                    value["slots"][empty] = node
                else:
                    value["items"].append(node)
            publish(value)
        self.edit(operation)

    def add_function(self):
        return self.open_functions(lambda action: self.add_node(entry(action)))

    def add_radial_function(self):
        direction = self.direction

        def add(action):
            value = layout()
            empty = (direction if direction in DIRECTIONS and value["slots"][direction] is None else
                     next((slot for slot in CLOCKWISE if value["slots"][slot] is None), None))
            node = entry(action)
            if empty:
                value["slots"][empty] = node
                self.direction, self.container = empty, None
            else:
                value["items"].append(node)
            self.edit(lambda: publish(value))
        return self.open_functions(add)

    def add_to_list(self):
        return self.open_functions(lambda action: self.edit(lambda: insert(dict(action=action))))

    def add_submenu(self):
        title, accepted = QtWidgets.QInputDialog.getText(self, "Добавить подменю", "Название подменю:")
        if accepted and title.strip():
            self.add_node(entry(label=title.strip(), children=[]))

    def remove_selected(self):
        if self.identifier:
            self.edit(lambda: remove(self.identifier))

    def rename_selected(self):
        node = node_by_id(self.identifier) if self.identifier else None
        if node and node["kind"] != "separator":
            title, accepted = QtWidgets.QInputDialog.getText(self, "Переименовать пункт", "Подпись:",
                                                             text=node["label"])
            if accepted and title.strip():
                self.edit(lambda: rename(node["id"], title))


class RuntimePieCanvas(NativePieCanvas):
    def __init__(self, popup):
        self._runtime_reflow = False
        super().__init__(popup)
        self.background = None
        self.setObjectName("modelPackRuntimePieCanvas")
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAutoFillBackground(False)

    def resizeEvent(self, event):
        # Geometry is set explicitly for each page.
        QtWidgets.QWidget.resizeEvent(self, event)

    def showEvent(self, event):
        QtWidgets.QWidget.showEvent(self, event)

    def reflow(self):
        if self._runtime_reflow:
            return
        self._runtime_reflow = True
        try:
            self.setFixedWidth(480)
            page = self.editor.pages[-1] if self.editor.pages else None
            if not page or page["owner"] is None:
                super().reflow()
                return
            children = page["owner"]["children"]
            radial = [node for node in children if node["kind"] != "separator"][:8]
            radial_ids = {node["id"] for node in radial}
            lower = [node for node in children if node["id"] not in radial_ids]
            metrics = QtGui.QFontMetrics(self.menu_font())
            # Small nested menus use the forward/right and bottom slots.
            angles = ([0.] if len(radial) == 1 else [0., math.pi * .5] if len(radial) == 2 else
                      [-math.pi * .5, 0., math.pi * .5] if len(radial) == 3 else None)
            self.pie_center, self.regions, y = ring_geometry(
                480, metrics, [("child" + str(index), node) for index, node in enumerate(radial)], angles)
            self.panels = []
            self.radial_bottom = y
            if any(node["kind"] != "separator" for node in lower):
                y = self.add_panel(lower, y, page["owner"]["id"], None, metrics)
            # Keep previous centers visible even across a chain of upward moves.
            trail = [self.pie_center + QtCore.QPointF(previous["center"] - page["center"])
                     for previous in self.editor.pages[:-1]]
            bounds = QtCore.QRectF(0, 0, 480, y + 20)
            for point in trail:
                bounds = bounds.united(QtCore.QRectF(point.x() - 6, point.y() - 6, 12, 12))
            offset = QtCore.QPointF(max(0., 12 - bounds.left()), max(0., 12 - bounds.top()))
            self.pie_center += offset
            self.radial_bottom += offset.y()
            for region in self.regions:
                region["rect"].translate(offset)
                if "anchor" in region:
                    region["anchor"] += offset
            for panel in self.panels:
                panel["rect"].translate(offset)
            self.setFixedSize(int(bounds.width() + 24), int(bounds.height() + 24))
            if hasattr(self, "drag"):
                self.drag.setGeometry(self.rect())
            self.update()
        finally:
            self._runtime_reflow = False

    def paintEvent(self, event):
        # Repaint alpha as well as the entries so cursor lines leave no trails.
        painter = QtGui.QPainter(self)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), QtCore.Qt.transparent)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        if self.editor.transition_image is not None:
            painter.setOpacity(1. - self.editor.page_opacity)
            painter.drawPixmap(self.mapFromGlobal(self.editor.transition_origin), self.editor.transition_image)
        painter.setOpacity(self.editor.page_opacity)
        self.paint_contents(painter)
        painter.end()

    def guide_pen(self):
        pen = QtGui.QPen(QtGui.QColor.fromRgbF(0.22, 0.79, 1.0), 2.)
        pen.setCosmetic(True)
        pen.setCapStyle(QtCore.Qt.RoundCap)
        return pen

    def paint_underlay(self, painter):
        centers = self.editor.trail_points()
        painter.setPen(self.guide_pen())
        painter.setBrush(QtGui.QColor("#777777"))
        for index, center in enumerate(centers[:-1]):
            painter.drawLine(QtCore.QLineF(center, centers[index + 1]))
            painter.drawEllipse(center, 5, 5)
        point = self.editor.cursor_point
        if point is None:
            return
        vector = point - self.pie_center
        length = math.hypot(vector.x(), vector.y())
        if length <= 6:
            return
        painter.setPen(self.guide_pen())
        # Start outside the center dot; entries paint over the line's end.
        painter.drawLine(QtCore.QLineF(self.pie_center + vector * (6. / length), point))

    def entry_enabled(self, node):
        return self.editor.selectable(node)

    def mouseMoveEvent(self, event):
        self.editor.track(event.position())
        event.accept()

    def mousePressEvent(self, event):
        self.editor.record_press(event.position(), event.button())
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == self.editor.button:
            self.editor.finish_gesture(event.position())
            event.accept()
            return
        region = self.hit(event.position())
        if region is None or region["node"]["kind"] == "separator":
            self.editor.close()
        else:
            self.editor.activate(region)
        event.accept()

    def contextMenuEvent(self, event):
        event.accept()

    def mouseDoubleClickEvent(self, event):
        event.accept()


class PiePopup(QtWidgets.QWidget):
    """Hold to navigate radial levels; release the bound button to finish."""
    TRANSITION_DURATION = 320

    def __init__(self, parent=None, button=QtCore.Qt.RightButton):
        super().__init__(parent, QtCore.Qt.Popup | QtCore.Qt.FramelessWindowHint | QtCore.Qt.NoDropShadowWindowHint)
        self.setObjectName("modelPackAdaptivePie")
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_NoMouseReplay)
        self.setAutoFillBackground(False)
        self.setStyleSheet("QWidget#modelPackAdaptivePie, QWidget#modelPackRuntimePieCanvas {"
                           " background: transparent; border: none; }")
        self.setMouseTracking(True)
        self.editing = False
        self.direction = self.identifier = self.container = None
        self.button = button
        self.holding = True
        self.executed = False
        self.submenu_id = None
        self.pages = []
        self.hover_id = None
        self.cursor_point = None
        self.cancel_button = None
        self.page_opacity = 1.
        self.transition_image = None
        self.transition_origin = QtCore.QPoint()
        self.transition_cursor = None
        self.frame_bounds = QtCore.QRect()
        self.page_animation = QtCore.QVariantAnimation(self)
        self.page_animation.setDuration(self.TRANSITION_DURATION)
        self.page_animation.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        self.page_animation.setStartValue(0.)
        self.page_animation.setEndValue(1.)
        self.page_animation.valueChanged.connect(self.animate_page)
        self.page_animation.finished.connect(self.stop_transition)
        self.submenu_timer = QtCore.QTimer(self)
        self.submenu_timer.setSingleShot(True)
        self.submenu_timer.setInterval(400)
        self.submenu_timer.timeout.connect(self.open_hover_submenu)
        self.back_timer = QtCore.QTimer(self)
        self.back_timer.setSingleShot(True)
        self.back_timer.setInterval(400)
        self.back_timer.timeout.connect(self.back)
        self.canvas = RuntimePieCanvas(self)
        self.canvas.setFixedWidth(480)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(QtCore.Qt.AlignTop | QtCore.Qt.AlignLeft)
        layout.addWidget(self.canvas)
        self.adjustSize()

    def selectable(self, node):
        return (node["kind"] == "separator" or
                node["kind"] == "action" and action_enabled(node["action"]) or
                any(self.selectable(child) for child in node.get("children", [])))

    def open_at(self, global_point):
        self.stop_transition()
        self.frame_bounds = QtCore.QRect()
        self.transition_cursor = None
        self.pages = [dict(owner=None, center=QtCore.QPoint(global_point))]
        self.canvas.refresh()
        self.position_page()
        self.show()
        self.pages[0]["center"] = self.canvas.mapToGlobal(self.canvas.pie_center.toPoint())
        self.raise_()
        QtWidgets.QApplication.instance().installEventFilter(self)

    def capture_page(self):
        bounds = QtCore.QRect(self.canvas.mapToGlobal(QtCore.QPoint()), self.canvas.size())
        return self.canvas.grab(), bounds

    def prepare_transition(self):
        snapshot = self.capture_page() if self.isVisible() else None
        cursor = self.canvas.mapToGlobal(self.cursor_point.toPoint()) if self.cursor_point is not None else None
        self.stop_transition()
        self.transition_cursor = cursor
        if snapshot is not None:
            self.transition_image, bounds = snapshot
            self.transition_origin = bounds.topLeft()
            self.page_opacity = 0.
        return snapshot

    def start_transition(self, snapshot):
        if snapshot is None:
            return
        self.page_animation.start()
        self.canvas.update()

    def animate_page(self, value):
        self.page_opacity = float(value)
        self.canvas.update()

    def stop_transition(self):
        self.page_animation.stop()
        self.transition_image = None
        self.page_opacity = 1.
        if hasattr(self, "canvas"):
            self.canvas.update()

    def translate_canvas(self, offset):
        self.canvas.pie_center += offset
        self.canvas.radial_bottom += offset.y()
        for region in self.canvas.regions:
            region["rect"].translate(offset)
            if "anchor" in region:
                region["anchor"] += offset
        for panel in self.canvas.panels:
            panel["rect"].translate(offset)

    def position_page(self):
        global_point = self.pages[-1]["center"]
        position = global_point - self.canvas.pie_center.toPoint()
        target_size = self.canvas.size()
        screen = QtGui.QGuiApplication.screenAt(global_point) or QtGui.QGuiApplication.primaryScreen()
        if screen:
            available = screen.availableGeometry()
            position.setX(max(available.left(), min(position.x(), available.right() - target_size.width() + 1)))
            position.setY(max(available.top(), min(position.y(), available.bottom() - target_size.height() + 1)))
        target_bounds = QtCore.QRect(position, target_size)
        # Retain the frame extent for this gesture, so finishing a fade never
        # resizes or moves the native window. Both pages paint into this canvas.
        bounds = self.frame_bounds.united(target_bounds) if not self.frame_bounds.isEmpty() else target_bounds
        self.translate_canvas(QtCore.QPointF(position - bounds.topLeft()))
        self.frame_bounds = bounds
        self.canvas.setFixedSize(bounds.size())
        self.setFixedSize(bounds.size())
        self.layout().activate()
        self.move(bounds.topLeft())
        self.pages[-1]["center"] = self.canvas.mapToGlobal(self.canvas.pie_center.toPoint())
        self.cursor_point = (QtCore.QPointF(self.canvas.mapFromGlobal(self.transition_cursor))
                             if self.transition_cursor is not None else QtCore.QPointF(self.canvas.pie_center))

    def trail_points(self):
        if not self.pages:
            return [self.canvas.pie_center]
        return [QtCore.QPointF(self.canvas.mapFromGlobal(page["center"])) for page in self.pages]

    def eventFilter(self, watched, event):
        if not self.isVisible():
            return False
        kind = event.type()
        if kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress) and event.key() == QtCore.Qt.Key_Escape:
            event.accept()
            if kind == QtCore.QEvent.KeyPress:
                self.close()
            return True
        if kind == QtCore.QEvent.MouseButtonRelease and event.button() == self.cancel_button:
            self.close()
            event.accept()
            return True
        if self.cancel_button is not None and kind == QtCore.QEvent.MouseMove:
            event.accept()
            return True
        if kind == QtCore.QEvent.MouseButtonPress:
            point = QtCore.QPointF(self.canvas.mapFromGlobal(event.globalPosition().toPoint()))
            if self.record_press(point, event.button()):
                event.accept()
                return True
        if kind == QtCore.QEvent.MouseMove and self.holding:
            self.track(QtCore.QPointF(self.canvas.mapFromGlobal(event.globalPosition().toPoint())))
            event.accept()
            return True
        if kind == QtCore.QEvent.MouseButtonRelease and event.button() == self.button:
            point = QtCore.QPointF(self.canvas.mapFromGlobal(event.globalPosition().toPoint()))
            self.finish_gesture(point)
            event.accept()
            return True
        return False

    def record_press(self, point, button):
        region = self.canvas.hit(point)
        if region is None or region["node"]["kind"] == "separator":
            self.cancel_button = button
            return True
        return False

    def track(self, point):
        global_point = QtCore.QPointF(point) + QtCore.QPointF(self.canvas.mapToGlobal(QtCore.QPoint()))
        self.ensure_cursor_frame(global_point)
        point = global_point - QtCore.QPointF(self.canvas.mapToGlobal(QtCore.QPoint()))
        self.cursor_point = point
        if len(self.pages) > 1 and self.canvas.hit(point) is None:
            previous = self.trail_points()[-2]
            if (point - previous).manhattanLength() < 14:
                self.submenu_timer.stop()
                self.hover_id = None
                self.canvas.hover = None
                if not self.back_timer.isActive():
                    self.back_timer.start()
                self.canvas.update()
                return
        self.back_timer.stop()
        region = self.region_at(point, gesture=self.holding)
        self.canvas.hover = region
        node = region["node"] if region else None
        self.canvas.setToolTip(node.get("label", "") if node else "")
        identifier = node["id"] if node else None
        if identifier != self.hover_id:
            self.hover_id = identifier
            self.submenu_timer.stop()
            if node and node["kind"] == "submenu" and self.selectable(node):
                self.submenu_timer.start()
        self.canvas.update()

    def ensure_cursor_frame(self, global_point):
        """Make room for the complete ray without moving menu hit targets."""
        if self.frame_bounds.isEmpty():
            return
        target = QtCore.QRectF(global_point - QtCore.QPointF(4, 4), QtCore.QSizeF(8, 8)).toAlignedRect()
        bounds = QtCore.QRect(self.frame_bounds)
        # Grow in chunks rather than moving/resizing the popup on every pixel.
        step = 128
        if target.left() < bounds.left():
            bounds.setLeft(bounds.left() - math.ceil((bounds.left() - target.left()) / step) * step)
        if target.top() < bounds.top():
            bounds.setTop(bounds.top() - math.ceil((bounds.top() - target.top()) / step) * step)
        if target.right() > bounds.right():
            bounds.setRight(bounds.right() + math.ceil((target.right() - bounds.right()) / step) * step)
        if target.bottom() > bounds.bottom():
            bounds.setBottom(bounds.bottom() + math.ceil((target.bottom() - bounds.bottom()) / step) * step)
        if bounds == self.frame_bounds:
            return
        offset = QtCore.QPointF(self.frame_bounds.topLeft() - bounds.topLeft())
        self.translate_canvas(offset)
        if self.cursor_point is not None:
            self.cursor_point += offset
        self.frame_bounds = bounds
        self.canvas.setFixedSize(bounds.size())
        self.setFixedSize(bounds.size())
        self.layout().activate()
        self.move(bounds.topLeft())

    def finish_gesture(self, point):
        self.holding = False
        self.submenu_timer.stop()
        self.back_timer.stop()
        region = self.region_at(point, gesture=True)
        node = region["node"] if region else None
        if node and node["kind"] == "action" and self.selectable(node):
            self.run(node["action"])
        else:
            self.close()

    def back(self):
        self.back_timer.stop()
        if len(self.pages) < 2:
            return
        snapshot = self.prepare_transition()
        self.pages.pop()
        self.hover_id = None
        self.canvas.hover = None
        self.submenu_timer.stop()
        self.submenu_id = self.pages[-1]["owner"]["id"] if self.pages[-1]["owner"] else None
        self.canvas.reflow()
        self.position_page()
        self.start_transition(snapshot)

    def region_at(self, point, gesture=False):
        vector = point - self.canvas.pie_center
        if gesture and math.hypot(vector.x(), vector.y()) < 18:
            return None
        region = self.canvas.hit(point)
        if region or not gesture or point.y() >= self.canvas.radial_bottom:
            return region
        radial = [region for region in self.canvas.regions if region["direction"] and region["node"]]
        angle = math.atan2(vector.y(), vector.x())
        return (min(radial, key=lambda region: abs((region["angle"] - angle + math.pi) % math.tau - math.pi))
                if radial else None)

    def open_hover_submenu(self):
        region = next((region for region in self.canvas.regions if region["node"] and
                       region["node"]["id"] == self.hover_id), None)
        if self.isVisible() and region and region["node"]["kind"] == "submenu":
            self.open_submenu(region)

    def activate(self, region):
        if not region or not region["node"]:
            return
        node = region["node"]
        if not self.selectable(node) or node["kind"] == "separator":
            return
        if node["kind"] == "submenu":
            self.open_submenu(region)
        else:
            self.run(node["action"])

    def open_submenu(self, region):
        node = region["node"]
        if self.submenu_id == node["id"]:
            return
        self.submenu_id = node["id"]
        point = (self.cursor_point if self.hover_id == node["id"] and self.cursor_point is not None
                 else region["rect"].center())
        anchor = self.canvas.mapToGlobal(point.toPoint())
        snapshot = self.prepare_transition()
        self.submenu_timer.stop()
        self.pages.append(dict(owner=node, center=anchor))
        self.back_timer.stop()
        self.hover_id = None
        self.canvas.hover = None
        self.canvas.reflow()
        self.position_page()
        self.start_transition(snapshot)

    def run(self, action):
        if self.executed:
            return
        self.executed = True
        self.close()
        run_action(action)

    def hideEvent(self, event):
        self.stop_transition()
        self.submenu_timer.stop()
        self.back_timer.stop()
        self.cursor_point = None
        self.cancel_button = None
        QtWidgets.QApplication.instance().removeEventFilter(self)
        super().hideEvent(event)

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key_Escape:
            self.close()
        event.accept()
