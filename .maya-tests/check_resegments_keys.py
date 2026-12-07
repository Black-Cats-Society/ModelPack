"""ReSegments opened from the toolbox closes with Esc (cancel) and Enter (apply)."""
import sys, unittest
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets
_source = Path(__file__).with_name('check_recurve_focus.py')
_text = _source.read_text(encoding='utf-8').split("print('MAYA RECURVE FOCUS CHECKS'")[0]
focus = {'__file__': str(_source), '__name__': 'focus_base'}
exec(compile(_text, str(_source), 'exec'), focus)
Base, recurve, geometry, app = focus['RecurveFocusChecks'], focus['recurve'], focus['geometry'], focus['app']


def key(target, code, kind=QtCore.QEvent.KeyPress):
    QtWidgets.QApplication.sendEvent(target, QtGui.QKeyEvent(kind, code, QtCore.Qt.NoModifier))


class Keys(Base):
    def press(self, target, code):
        key(target, code, QtCore.QEvent.ShortcutOverride); key(target, code)
        key(target, code, QtCore.QEvent.KeyRelease); self.drain()

    def run_case(self, target_name, code, commit):
        shape = self.strip(); original = geometry(shape)
        session, panel = self.open('segments'); panel.count.setValue(6); self.drain()
        preview = geometry(shape)
        target = {'embedded': None, 'view': self.view, 'panel': panel, 'count': panel.count,
                  'popup': getattr(panel, '_model_pack_cursor_popup', None) or panel}[target_name]
        if target_name == 'count': panel.count.setFocus()
        if target_name == 'embedded':
            # Settings embedded in the toolbox: no visible popup, ReSegments' own key filter acts.
            panel._model_pack_cursor_popup = None
            for kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
                self.assertTrue(recurve.LISTENER.eventFilter(self.view, QtGui.QKeyEvent(kind, code, QtCore.Qt.NoModifier)))
            self.drain()
        else:self.press(target, code)
        self.assertIsNone(recurve.SESSION, f'{target_name}: session still open')
        self.assertEqual(geometry(shape), preview if commit else original)
        popup = getattr(panel, '_model_pack_cursor_popup', None)
        self.assertFalse(panel.isVisible() or (popup is not None and popup.isVisible()), 'panel still visible')

    def test_escape(self):
        for name in ('view', 'panel', 'popup', 'count', 'embedded'):
            with self.subTest(name):
                self.run_case(name, QtCore.Qt.Key_Escape, False); self.tearDown(); self.setUp()

    def test_enter(self):
        for name in ('view', 'panel', 'popup', 'embedded'):
            with self.subTest(name):
                self.run_case(name, QtCore.Qt.Key_Return, True); self.tearDown(); self.setUp()

    def test_typed_count_then_enter_twice(self):
        shape = self.strip(); session, panel = self.open('segments'); panel._model_pack_cursor_popup = None
        panel.count.setFocus(); panel.count.lineEdit().selectAll()
        from PySide6 import QtTest
        QtTest.QTest.keyClicks(panel.count.lineEdit(), '5')
        enter = lambda: [recurve.LISTENER.eventFilter(panel.count.lineEdit(), QtGui.QKeyEvent(kind, QtCore.Qt.Key_Return, QtCore.Qt.NoModifier))
                         for kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)]
        enter(); self.drain()
        self.assertIs(recurve.SESSION, session); self.assertEqual(panel.count.value(), 5)
        preview = geometry(shape)
        enter(); self.drain()
        self.assertIsNone(recurve.SESSION); self.assertEqual(geometry(shape), preview); self.assertFalse(panel.isVisible())


if __name__ == '__main__':
    suite = unittest.TestSuite([Keys('test_escape'), Keys('test_enter'), Keys('test_typed_count_then_enter_twice')])
    sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
