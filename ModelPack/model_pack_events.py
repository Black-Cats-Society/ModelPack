"""One application event filter for Model Pack's always-on listeners.

Every application filter is a Python call for every Qt event in Maya, viewport
orbits included. Listeners register only the event types they handle; any other
event costs one dictionary lookup instead of one Python call per listener.
"""
from PySide6 import QtCore, QtWidgets
from shiboken6 import isValid


class Dispatcher(QtCore.QObject):
    def __init__(self, app, routes=None):
        super().__init__(app)
        self.routes = routes or {}
        app.installEventFilter(self)

    def eventFilter(self, obj, event):
        handlers = self.routes.get(event.type())
        if handlers:
            for handler in tuple(handlers):
                try:
                    if handler(obj, event):
                        return True
                except RuntimeError:
                    if isValid(handler.__self__):
                        raise  # a real error inside the listener (Maya commands raise RuntimeError)
                    handlers.remove(handler)  # owner's C++ object already gone
        return False


def _dispatcher():
    app = QtWidgets.QApplication.instance()
    current = getattr(app, '_model_pack_events', None)
    if isinstance(current, Dispatcher):
        return current
    routes = None
    if current is not None:
        # A module reload builds a new class; keep the listeners, drop the old filter.
        routes = getattr(current, 'routes', None)
        try:
            app.removeEventFilter(current)
        except (RuntimeError, TypeError):
            pass
    current = app._model_pack_events = Dispatcher(app, routes)
    return current


def listen(owner, types):
    """Send events of these types to owner.eventFilter, newest listener first like Qt."""
    if QtWidgets.QApplication.instance() is None:
        return
    routes = _dispatcher().routes
    forget(owner)
    for kind in types:
        routes.setdefault(kind, []).insert(0, owner.eventFilter)
    owner.destroyed.connect(lambda *_: forget(owner))


def forget(owner):
    app = QtWidgets.QApplication.instance()
    current = getattr(app, '_model_pack_events', None) if app is not None else None
    for handlers in getattr(current, 'routes', {}).values():
        handlers[:] = [h for h in handlers if getattr(h, '__self__', None) is not owner]


E = QtCore.QEvent
KEYS = (E.ShortcutOverride, E.KeyPress, E.KeyRelease)
FOCUS = (E.ApplicationActivate, E.ApplicationDeactivate)
