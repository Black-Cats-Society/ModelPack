"""Register completed Model Pack commands with Maya's native Repeat Last list."""
import base64
from functools import partial
import importlib
import json

from maya import cmds


_running = False
_last_payload = globals().get('_last_payload')


def remember(label, callback, *args, **kwargs):
    """Freeze the applied settings. The callback obtains its targets at replay time."""
    global _last_payload
    if _running:
        return
    # Each Recent Commands entry owns its arguments, even after a panel reload.
    # ASCII encoding keeps curve data, quotes and Unicode out of the MEL source.
    entry = [label, callback.__module__, callback.__qualname__, args, kwargs]
    payload = base64.urlsafe_b64encode(json.dumps(entry, separators=(',', ':')).encode()).decode('ascii')
    _last_payload = payload
    command = 'python("import model_pack_repeat; model_pack_repeat.run(\'{}\')")'.format(payload)
    cmds.repeatLast(addCommand=command, addCommandLabel='Model Pack · ' + label)


def last_action():
    """Return the latest completed Model Pack action for the G shortcut."""
    if _last_payload is not None and not _running:
        return partial(run, _last_payload)
    return None


def run(payload):
    """Called by Maya's Repeat Last command and Edit > Recent Commands."""
    global _running
    if _running:
        return
    label, module, name, args, kwargs = json.loads(base64.urlsafe_b64decode(payload))
    _running = True
    try:
        callback = importlib.import_module(module)
        for part in name.split('.'):
            callback = getattr(callback, part)
        return callback(*args, **kwargs)
    except Exception as error:
        # A repeat must never leave Maya's Repeat Last machinery raising a
        # Python traceback. The current selection may simply not fit the
        # frozen operation anymore; report it and keep the previous result.
        cmds.warning(f'{label}: {error}')
    finally:
        _running = False
