"""ReNamer: group names, suffixes, numbering, clashes and undo, plus the panel offscreen."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ModelPack'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6 import QtWidgets, QtGui
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
for name in ('segoeui.ttf', 'segoeuisl.ttf', 'segoeuib.ttf'):
    QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/' + name)
app.setFont(QtGui.QFont('Segoe UI', 9))
import model_pack_renamer as renamer


def scene():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True)


def cubes(count, parent=None):
    made = [cmds.polyCube(ch=False)[0] for _ in range(count)]
    return [cmds.parent(cube, parent)[0] for cube in made] if parent else made


def children(group):
    return cmds.listRelatives(group, children=True, type='transform') or []


def run(name=None, suffix='LP', numbered=True):
    plan, skipped = renamer.build_plan(name, suffix, numbered)
    return renamer.apply_plan(plan), skipped


# Group title: nested meshes are included, the groups themselves keep their names.
scene()
engine = cmds.group(empty=True, name='Engine')
cubes(2, engine)
inner = cmds.group(empty=True, name='Inner', parent=engine)
cubes(1, inner)
wheel = cmds.group(empty=True, name='Wheel_LP')
cubes(2, wheel)
cmds.select(wheel, engine)
assert run() == (0, 0)
assert children(engine) == ['Engine_01_LP', 'Engine_02_LP', 'Inner'], children(engine)
assert children(inner) == ['Engine_03_LP'], children(inner)
assert children(wheel) == ['Wheel_01_LP', 'Wheel_02_LP'], children(wheel)
cmds.undo()
assert children(engine) == ['pCube1', 'pCube2', 'Inner'], children(engine)
cmds.redo()

# Outliner order decides numbers; existing names are exchanged without clashes.
cmds.reorder('Engine_02_LP', front=True)
cmds.select('Engine_01_LP', 'Engine_02_LP')
before = cmds.ls(children(engine)[:2], uuid=True)
assert run() == (0, 0)
assert children(engine)[:2] == ['Engine_01_LP', 'Engine_02_LP'], children(engine)
assert cmds.ls(children(engine)[:2], uuid=True) == before

# A mesh added later takes the next free number; a face selection means its mesh.
new = cubes(1, engine)[0]
cmds.select(new + '.f[0]')
assert run() == (0, 0)
assert children(engine)[-1] == 'Engine_03_LP', children(engine)

# Own name, no suffix, no numbering; root meshes have no group title.
scene()
first, second = cubes(2)
cmds.select(first, second)
assert run() == (0, 2)
assert run('Bolt', '_HP_') == (0, 0)
assert cmds.ls('Bolt_*', type='transform') == ['Bolt_01_HP', 'Bolt_02_HP']
assert run('Bolt', '', False)[0] == 1
assert run('', 'LP') == (0, 2)

# Nested mesh transforms, namespaces, and locked nodes.
scene()
cmds.namespace(add='kit')
outer = cmds.rename(cubes(1)[0], 'kit:outer')
child = cubes(1, outer)[0]
locked = cubes(1)[0]
cmds.lockNode(locked, lock=True)
cmds.select(outer, child, locked)
assert run('Part') == (0, 1)
assert cmds.objExists('|kit:Part_01_LP|Part_02_LP'), cmds.ls(type='transform', long=True)
cmds.lockNode(locked, lock=False)

# The toolbox button opens the panel, the panel renames, the button closes it.
scene()
engine = cmds.group(empty=True, name='Engine')
cubes(3, engine)
import tube_resection
window = tube_resection.ModelPackToolbox(parent=None)
window.show()
cmds.select(engine)
window.renamer_button.click()
app.processEvents()
panel = window._renamer_panel
assert panel.preview.count() == 3 and panel.name.text() == 'Engine' and panel.lp.isChecked()
panel.hp.click()
assert panel.suffix.text() == 'HP' and not panel.lp.isChecked()
if len(sys.argv) > 1:
    panel._model_pack_cursor_popup.grab().save(sys.argv[1])
panel.apply_button.click()
assert children(engine) == ['Engine_01_HP', 'Engine_02_HP', 'Engine_03_HP'], children(engine)
panel.by_name.click()
assert not panel.apply_button.isEnabled()
panel.name.setText('Bolt')
panel.name.textEdited.emit('Bolt')
panel.hp.click()
assert panel.suffix.text() == '' and panel.preview.item(0).text().endswith('Bolt_01')
window.renamer_button.click()
app.processEvents()
assert window._renamer_panel is None and not window.renamer_button.isChecked()
window.renamer_button.click()
window.close()
window.deleteLater()
app.processEvents()
cmds.select(clear=True)
print('CHECK_RENAMER OK', flush=True)
os._exit(0)
