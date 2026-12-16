"""Keys reach app event filters as QWindow first; passing that to isAncestorOf aborts Maya.

shiboken re-imports every binary module while building the TypeError and calls Py_FatalError
if one of them cannot be imported, so a regression kills this process instead of failing a test."""
import sys, types, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'))
from PySide6 import QtCore, QtGui, QtWidgets
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
import numpy as np
import model_pack_conform_lattice as lattice
import model_pack_floater as floater
import model_pack_offset as offset
import model_pack_quad_dome as quad_dome

broken = types.ModuleType('mp_gone.binary'); broken.__file__ = 'binary.pyd'


def press(target, key, modifiers=QtCore.Qt.NoModifier):
    app.postEvent(target, QtGui.QKeyEvent(QtCore.QEvent.KeyPress, key, modifiers)); app.processEvents()


class KeyWindowTarget(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True, force=True); cmds.undoInfo(state=True)
        self.window = QtWidgets.QWidget(); self.window.show(); app.processEvents()
        sys.modules['mp_gone.binary'] = broken

    def tearDown(self):
        sys.modules.pop('mp_gone.binary', None); self.window.close()

    def test_owns_input(self):
        for module in (lattice, offset, quad_dome):
            host = types.SimpleNamespace(window=lambda: self.window)
            self.assertFalse(module.Host.owns_input(host, self.window.windowHandle()), module.__name__)
            self.assertTrue(module.Host.owns_input(host, self.window), module.__name__)

    def test_floater_enter(self):
        event = QtGui.QKeyEvent(QtCore.QEvent.KeyPress, QtCore.Qt.Key_Return, QtCore.Qt.NoModifier)
        host = types.SimpleNamespace(stopped=False, drag=None, window=lambda: self.window)
        self.assertFalse(floater.Host.eventFilter(host, self.window.windowHandle(), event))

    def test_lattice_undo_redo(self):
        cube = cmds.polyCube(sx=3, sy=3, sz=3, ch=False)[0]
        read = lambda: np.array(cmds.xform(cube + '.vtx[*]', q=True, ws=True, t=True))
        cmds.select(cube); rest = read()
        host = lattice.Host(self.window); host.session = lattice.Session()
        host.session.build((4, 3, 2), .05, 1.5)
        host.refresh()
        cmds.move(0, 1, 0, host.session.shape + '.pt[0][2][0]', relative=True, worldSpace=True); host.refresh()
        moved = read(); self.assertGreater(np.abs(moved - rest).max(), .05)
        app.installEventFilter(host)
        try:
            with mock.patch.object(lattice, '_HOST', host), mock.patch.object(cmds, 'refresh'):
                handle = self.window.windowHandle()
                press(handle, QtCore.Qt.Key_Z); np.testing.assert_allclose(read(), rest, atol=1e-6)
                press(handle, QtCore.Qt.Key_Z)  # nothing left to undo
                press(handle, QtCore.Qt.Key_Z, QtCore.Qt.ShiftModifier); np.testing.assert_allclose(read(), moved, atol=1e-6)
                press(handle, QtCore.Qt.Key_Z, QtCore.Qt.ControlModifier); np.testing.assert_allclose(read(), rest, atol=1e-6)
        finally:
            app.removeEventFilter(host); host.session.cancel()
        self.assertTrue(cmds.objExists(cube)); self.assertFalse(cmds.ls(type='lattice'))


if __name__ == '__main__':
    result = unittest.main(exit=False, verbosity=2).result
    sys.stdout.flush(); sys.stderr.flush()
    import os; os._exit(not result.wasSuccessful())  # skip mayapy's own teardown
