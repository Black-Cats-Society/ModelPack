"""Rename selected meshes, or the meshes of selected groups, with a suffix and numbering."""
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtCore, QtGui, QtWidgets

from model_pack_theme import cursor_popup_for


def short_name(path):
    return path.rsplit('|', 1)[-1].rsplit(':', 1)[-1]


def own_meshes(transform):
    return cmds.listRelatives(transform, shapes=True, noIntermediate=True, type='mesh', fullPath=True) or []


def selected_targets():
    """Return (mesh transform, group) pairs in Outliner order; group is None at the scene root."""
    groups = {}
    for node in cmds.ls(selection=True, objectsOnly=True, long=True) or []:
        if cmds.objectType(node, isAType='shape'):
            node = node.rsplit('|', 1)[0]
        if not cmds.objectType(node, isAType='transform'):
            continue
        if own_meshes(node):
            groups.setdefault(node, node.rsplit('|', 1)[0] or None)
            continue
        for child in cmds.listRelatives(node, allDescendents=True, type='transform', fullPath=True) or []:
            if own_meshes(child):
                groups[child] = node  # A selected group wins over the direct parent.
    if not groups:
        return []
    roots = {'|' + path.split('|')[1] for path in groups}
    roots = [path for path in cmds.ls(assemblies=True, long=True) if path in roots]
    ordered = cmds.ls(roots, dag=True, type='transform', long=True, allPaths=True)
    return [(path, groups[path]) for path in dict.fromkeys(ordered) if path in groups]


def build_plan(custom_name, suffix, numbered):
    """Return ([(path, new short name)], skipped count). custom_name None means group names."""
    suffix = suffix.strip('_')
    ending = f'_{suffix}' if suffix else ''
    targets, skipped = [], 0
    for path, group in selected_targets():
        base = short_name(group) if custom_name is None and group else custom_name or ''
        if ending and base.lower().endswith(ending.lower()):
            base = base[:-len(ending)]
        base = base.rstrip('_')
        if (not base or cmds.referenceQuery(path, isNodeReferenced=True)
                or cmds.lockNode(path, query=True, lock=True)[0]):
            skipped += 1
        else:
            targets.append((path, group if custom_name is None else None, base))
    moving = {path for path, _, _ in targets}
    plan, counters = [], {}
    for path, group, base in targets:
        parent, leaf = path.rsplit('|', 1)
        space = leaf.rpartition(':')[0]
        prefix = f'{space}:' if space else ''
        name = base + ending
        while numbered:
            counters[group] = counters.get(group, 0) + 1
            name = f'{base}_{counters[group]:02d}{ending}'
            taken = f'{parent}|{prefix}{name}'
            if taken in moving or not cmds.objExists(taken):
                break
        plan.append((path, prefix + name))
    return plan, skipped


def apply_plan(plan):
    """Rename in one undo step and return how many names Maya had to alter."""
    # MDagPath follows its node while parents above it are renamed.
    paths = [(om.MSelectionList().add(path).getDagPath(0), name)
             for path, name in plan if path.rsplit('|', 1)[-1] != name]
    cmds.undoInfo(openChunk=True, chunkName='ReNamer')
    failed = True
    try:
        # Temporary names let meshes exchange names without clashing.
        for path, _ in paths:
            cmds.rename(path.fullPathName(), 'modelPackRenamer_#')
        for path, name in paths:
            cmds.rename(path.fullPathName(), f':{name}')
        failed = False
    finally:
        cmds.undoInfo(closeChunk=True)
        if failed and cmds.undoInfo(query=True, state=True):
            cmds.undo()
    return sum(path.fullPathName().rsplit('|', 1)[-1] != name for path, name in paths)


class Panel(QtWidgets.QWidget):
    def __init__(self, toolbox):
        super().__init__(toolbox)
        self.toolbox = toolbox
        self.setMinimumWidth(310)
        layout = QtWidgets.QVBoxLayout(self)
        box = QtWidgets.QGroupBox('ReNamer', self)
        layout.addWidget(box)
        controls = QtWidgets.QVBoxLayout(box)
        controls.setSpacing(7)

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(5)
        self.by_group = QtWidgets.QPushButton('По имени группы', box)
        self.by_group.setToolTip('Меши получают название выделенной группы или группы, в которой лежат.')
        self.by_name = QtWidgets.QPushButton('Своё имя', box)
        self.by_name.setToolTip('Выделенные меши получают введённое имя.')
        self.mode = QtWidgets.QButtonGroup(self)
        for button in (self.by_group, self.by_name):
            button.setCheckable(True)
            self.mode.addButton(button)
            row.addWidget(button, 1)
        self.by_group.setChecked(True)
        controls.addLayout(row)

        self.name = self.add_field(controls, box, 'Имя', (), '([A-Za-z_][A-Za-z0-9_]*)?')
        self.lp = QtWidgets.QPushButton('LP', box)
        self.hp = QtWidgets.QPushButton('HP', box)
        self.suffix = self.add_field(controls, box, 'Суффикс', (self.lp, self.hp), '[A-Za-z0-9_]*')
        self.suffix.setText('LP')
        self.suffix.setPlaceholderText('без суффикса')
        for button in (self.lp, self.hp):
            button.setCheckable(True)
            button.clicked.connect(lambda *_, source=button:
                                   self.suffix.setText(source.text() if source.isChecked() else ''))
        self.numbered = QtWidgets.QCheckBox('Нумерация _01, _02 …', box)
        self.numbered.setChecked(True)
        controls.addWidget(self.numbered)

        self.preview = QtWidgets.QListWidget(box)
        self.preview.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.preview.setMinimumHeight(105)
        controls.addWidget(self.preview)
        self.summary = QtWidgets.QLabel(box)
        self.summary.setWordWrap(True)
        controls.addWidget(self.summary)
        self.apply_button = QtWidgets.QPushButton('Переименовать', box)
        self.apply_button.setProperty('primary', True)
        self.apply_button.clicked.connect(self.rename)
        controls.addWidget(self.apply_button)
        self._model_pack_apply = self.apply_button
        self._model_pack_cancel = self.dismiss
        self._model_pack_close = self.dismiss

        self.custom_name = ''
        self.name.textEdited.connect(self.name_edited)
        self.by_group.toggled.connect(self.refresh)
        self.suffix.textChanged.connect(self.refresh)
        self.numbered.toggled.connect(self.refresh)
        callbacks = [om.MEventMessage.addEventCallback(event, self.refresh)
                     for event in ('SelectionChanged', 'Undo', 'Redo')]
        self.destroyed.connect(lambda *_: om.MMessage.removeCallbacks(callbacks))
        self.refresh()

    def add_field(self, controls, box, title, buttons, pattern):
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(5)
        label = QtWidgets.QLabel(title, box)
        label.setFixedWidth(62)
        row.addWidget(label)
        for button in buttons:
            row.addWidget(button)
        field = QtWidgets.QLineEdit(box)
        field.setAccessibleName(title)
        field.setToolTip('Латинские буквы, цифры и подчёркивание.')
        field.setValidator(QtGui.QRegularExpressionValidator(QtCore.QRegularExpression(pattern), field))
        row.addWidget(field, 1)
        controls.addLayout(row)
        return field

    def name_edited(self, text):
        self.custom_name = text
        self.refresh()

    def plan(self):
        custom = None if self.by_group.isChecked() else self.custom_name
        return build_plan(custom, self.suffix.text(), self.numbered.isChecked())

    def refresh(self, *_):
        by_group = self.by_group.isChecked()
        self.name.setEnabled(not by_group)
        if by_group:
            names = dict.fromkeys(short_name(group) for _, group in selected_targets() if group)
            self.name.setText(', '.join(names))
        elif self.name.text() != self.custom_name:
            self.name.setText(self.custom_name)
        for button in (self.lp, self.hp):
            button.setChecked(self.suffix.text().strip('_') == button.text())
        plan, skipped = self.plan()
        self.preview.clear()
        self.preview.addItems([f"{path.rsplit('|', 1)[-1]}  →  {name}" for path, name in plan])
        text = f'Будет переименовано: {len(plan)}'
        if skipped:
            text += f' · Пропущено (нет имени или группы, референс, блокировка): {skipped}'
        self.summary.setText(text)
        self.apply_button.setEnabled(bool(plan))

    def rename(self):
        try:
            altered = apply_plan(self.plan()[0])
            if altered:
                cmds.warning(f'ReNamer: имена заняты, Maya добавила цифру — {altered}.')
        except (RuntimeError, ValueError) as error:
            cmds.warning(f'ReNamer: {error}')
        finally:
            self.refresh()

    def dismiss(self):
        self.toolbox._renamer_panel = None
        self.toolbox.renamer_button.setChecked(False)
        self.hide()
        self.deleteLater()


def toggle(toolbox):
    panel = getattr(toolbox, '_renamer_panel', None)
    if panel is not None:
        panel.dismiss()
        return
    toolbox._renamer_panel = panel = Panel(toolbox)
    try:
        popup = cursor_popup_for(toolbox, panel)
        popup.set_title('ReNamer')
        popup.reveal()
    except Exception:
        panel.dismiss()
        raise
    toolbox.renamer_button.setChecked(True)
