"""Maya autoload entry point for the fixed local Model Pack update bridge."""
import importlib.util
from pathlib import Path
import sys
from maya import cmds, utils
from maya.api import OpenMaya as om

ROOT = str(Path(globals().get('__file__', sys._getframe().f_code.co_filename)).resolve().parent)


def maya_useNewAPI():pass


def _recovery_pending():
    parent = Path(ROOT).parent
    if (parent / '.modelpack_install.lock').exists():return True
    try:return any(parent.glob('.modelpack-install-*'))
    except OSError:return True  # Cannot prove clean: attempt recovery, fail closed.


def _recover_before_loading():
    """Repair an interrupted release swap before any package module loads."""
    if not _recovery_pending():return []
    installer = Path(ROOT) / 'model_pack_release_install.py'
    if not installer.is_file():
        raise RuntimeError('Model Pack update recovery is needed but '
                           + str(installer) + ' is missing.')
    spec = importlib.util.spec_from_file_location(
        '_model_pack_release_install_startup', str(installer))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.recover_at_startup(Path(ROOT))


def initializePlugin(plugin):
    # This must stay before MFnPlugin and the deferred bridge import: a mixed
    # release must never load a toolbox or start the update service.
    _recover_before_loading()
    om.MFnPlugin(plugin, 'Model Pack', '1.0', 'Any')
    if ROOT in sys.path:sys.path.remove(ROOT)
    sys.path.insert(0, ROOT)
    if not cmds.about(batch=True):
        utils.executeDeferred('import model_pack_update_bridge; model_pack_update_bridge.startup()')


def uninitializePlugin(plugin):
    module = sys.modules.get('model_pack_update_bridge')
    if module is not None:module.stop()
