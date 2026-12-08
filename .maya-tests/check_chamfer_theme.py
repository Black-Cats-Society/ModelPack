"""Offscreen check of the chamfer toolbox: cut corners, neon section tubes, hover trace, busy section."""
import os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ModelPack_ReCurve'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6 import QtWidgets, QtCore, QtGui
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
for name in ('segoeui.ttf', 'segoeuib.ttf', 'bahnschrift.ttf'):
    QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/' + name)
app.setFont(QtGui.QFont('Segoe UI', 9))
import model_pack_theme as theme
import model_pack_tool_icons as icons
import tube_resection

OUT = Path(os.environ.get('MODEL_PACK_SHOTS', ROOT / '.maya-tests' / 'chamfer-shots'))
OUT.mkdir(parents=True, exist_ok=True)
tag = cmds.about(version=True)


def wait(ms):
    end = time.time() + ms / 1000
    while time.time() < end:
        app.processEvents()
        time.sleep(.01)


def rgba(image, point):
    c = image.pixelColor(point)
    return c.red(), c.green(), c.blue(), c.alpha()


window = tube_resection.ModelPackToolbox(parent=None)
theme.set_docked(window, False)
window.resize(300, max(window.sizeHint().height(), 900))
window.show()
wait(1200)  # staggered ignition of all four tubes
shot = window.grab().toImage()
shot.save(str(OUT / f'{tag}-idle.png'))

# Floating frame: chamfered top-left and bottom-right, rounded others; all four leave the corner clear.
w, h = shot.width(), shot.height()
for point in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
    assert rgba(shot, QtCore.QPoint(*point))[3] == 0, ('corner painted', point)
assert rgba(shot, QtCore.QPoint(16, 2))[3] > 200, 'top edge after the chamfer must be painted'

# Every tube is lit after the opening sequence and glows in its section colour.
for name, tube in window.tool_tubes.items():
    assert tube.lit == 1.0 and tube.reveal == 1.0, (name, tube.lit, tube.reveal)
    image = tube.grab().toImage()
    core = rgba(image, QtCore.QPoint(image.width() // 2, image.height() // 2 + 1))
    hue = QtGui.QColor(icons.SECTION_COLORS[name][0])
    assert abs(core[0] - hue.red()) + abs(core[1] - hue.green()) + abs(core[2] - hue.blue()) < 120, (name, core, hue.name())

# Tool buttons: chamfered corners show the panel through, edges carry the section colour when running.
buttons = {b.text(): b for b in window.findChildren(tube_resection.ModelPackButton) if b.objectName() == 'modelPackTool'}
bevel = buttons['Bevel']
corner = rgba(shot, bevel.mapTo(window, QtCore.QPoint(1, 1)))
outside = rgba(shot, bevel.mapTo(window, QtCore.QPoint(-2, 1)))
face = rgba(shot, bevel.mapTo(window, QtCore.QPoint(bevel.width() // 2, 3)))
assert sum(abs(a - b) for a, b in zip(corner, outside)) < 12, ('button corner not cut', corner, outside)
assert sum(abs(a - b) for a, b in zip(face, outside)) > 12, ('button face missing', face, outside)

# Hover traces the pictogram again in the section colour.
QtWidgets.QApplication.sendEvent(bevel, QtGui.QEnterEvent(QtCore.QPointF(5, 5), QtCore.QPointF(5, 5), QtCore.QPointF(5, 5)))
wait(120)
assert bevel._draw is not None and 0 < bevel._draw < 1, bevel._draw
wait(1100)
assert bevel._draw == 1.0, bevel._draw
QtWidgets.QApplication.sendEvent(bevel, QtCore.QEvent(QtCore.QEvent.Leave))
assert bevel._draw is None

# A running tool brightens its section's tube and dims the others.
runner = window.tool_groups['Edges'][1].findChildren(QtWidgets.QPushButton)[0]
runner.setCheckable(True)
runner.setChecked(True)  # paints only: the tool command is wired to clicked, not toggled
# The toolbox unchecks buttons whose tool is not really running; hold the state for the check.
hold = QtWidgets.QPushButton.setChecked
runner.setChecked = lambda value: hold(runner, True)
assert [t._target for t in window.tool_tubes.values()] == [0, 2, 0, 0]
wait(600)
assert window.tool_tubes['Edges'].level == 2, window.tool_tubes['Edges'].level
assert all(window.tool_tubes[n].level == 0 for n in ('Mesh', 'Curves', 'Surface'))
window.grab().toImage().save(str(OUT / f'{tag}-busy.png'))

# Object mode while Edge Flow runs: Mesh and Edges both light, the rest dim.
window.selection_timer.stop()
window.selection_section = 'Mesh'
window.refresh_sections(animate=False)
assert [t.level for t in window.tool_tubes.values()] == [2, 2, 0, 0], [t.level for t in window.tool_tubes.values()]
window.grab().toImage().save(str(OUT / f'{tag}-both.png'))
window.selection_section = None
window.refresh_sections(animate=False)

# Collapsing a section puts its tube out and keeps the running tool's name in the header.
head = window.tool_groups['Edges'][0]
head.setChecked(False)
wait(300)
assert window.tool_tubes['Edges'].lit == 0, window.tool_tubes['Edges'].lit
assert runner.text() in head.text(), head.text()
window.grab().toImage().save(str(OUT / f'{tag}-collapsed.png'))
head.setChecked(True)
del runner.setChecked
runner.setChecked(False)
wait(700)
assert all(t.level == 1 for t in window.tool_tubes.values())
window.close()
print('chamfer theme ok', tag, OUT)

# Selection mode picks the section to light: fake Maya answers for every mode.
class FakeCmds:
    def __init__(self, mode, mask=(), hilite=False, shapes=()):
        self.mode, self.mask, self.hilite, self.shapes = mode, set(mask), hilite, shapes
    def ls(self, hilite=False, **kw):
        return (['pCube1'] if self.hilite else []) if hilite else ['pCube1']
    def selectMode(self, q=True, component=False, object=False):
        return self.mode == 'component' if component else self.mode == 'object'
    def selectType(self, q=True, ocm=False, **flags):
        assert ocm == self.hilite, 'hilited objects must be read through the -ocm mask'
        return next(iter(flags)) in self.mask
    def listRelatives(self, nodes, **kw):
        return [f'shape{i}' for i, _ in enumerate(self.shapes)]
    def nodeType(self, shape):
        return self.shapes[int(shape[5:])]
cases = [
    (FakeCmds('object', shapes=('mesh',)), 'Mesh'),
    (FakeCmds('object', shapes=('nurbsCurve', 'nurbsCurve')), 'Curves'),
    (FakeCmds('object', hilite=True, mask=('polymeshEdge',)), 'Edges'),
    (FakeCmds('object', hilite=True, mask=('polymeshFace',)), 'Surface'),
    (FakeCmds('object', hilite=True, mask=('polymeshVertex',)), None),
    (FakeCmds('object', hilite=True, mask=('polymeshVertex', 'polymeshEdge', 'polymeshFace')), None),
    (FakeCmds('component', mask=('polymeshEdge',)), 'Edges'),
    (FakeCmds('component', mask=('controlVertex',)), 'Curves'),
]
for fake, expected in cases:
    assert icons.selection_context(fake) == expected, (vars(fake), icons.selection_context(fake), expected)

window = tube_resection.ModelPackToolbox(parent=None)
window.resize(300, 900)
window.selection_timer.stop()  # standalone Maya has no selection mode to follow
window.show()
wait(900)
# A selection-mode switch repaints each tube once and restyles no header.
class Count(QtCore.QObject):
    def __init__(self):
        super().__init__(); self.paints = self.styles = 0
    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.Paint and isinstance(obj, icons.NeonTube): self.paints += 1
        if event.type() == QtCore.QEvent.StyleChange: self.styles += 1
        return False
count = Count()
watched = list(window.tool_tubes.values()) + [head for head, _ in window.tool_groups.values()]
for widget in watched: widget.installEventFilter(count)
window.selection_section = 'Surface'
window.refresh_sections(animate=False)
assert [t.level for t in window.tool_tubes.values()] == [0, 0, 0, 2], [t.level for t in window.tool_tubes.values()]
wait(500)
for widget in watched: widget.removeEventFilter(count)
assert count.paints <= 2 * len(window.tool_tubes), count.paints
assert count.styles == 0, count.styles
surface = window.tool_groups['Surface'][0]
assert surface._model_pack_color == '#ea9a4c', surface._model_pack_color
# The colour must reach the pixels.
text = window.grab(QtCore.QRect(surface.mapTo(window, QtCore.QPoint(0, 0)), surface.size())).toImage()
hot = [QtGui.QColor(text.pixel(x, y)) for x in range(text.width()) for y in range(text.height())]
assert any(c.red() > 150 and c.red() - c.blue() > 60 for c in hot), 'Surface header text is not orange'
# Viewport orbits: no Model Pack listener takes mouse moves while nothing is dragged.
routes = QtWidgets.QApplication.instance()._model_pack_events.routes
assert not routes.get(QtCore.QEvent.MouseMove), routes.get(QtCore.QEvent.MouseMove)
window.grab().toImage().save(str(OUT / f'{tag}-context.png'))
window.selection_section = None
window.refresh_sections()
wait(500)
assert all(round(t.level) == 1 for t in window.tool_tubes.values())
window.close()
print('selection context ok', tag)
