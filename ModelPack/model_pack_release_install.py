"""Safely install a published Model Pack release without a full Maya restart.

The automatic reload covers Python/UI updates.  It refreshes Python node
implementations in place; Maya cannot unload a live native plugin or nodes
retained by its undo queue, and this module never flushes undo.

This module is the only new release-time installer.  It is deliberately
independent of the update bridge: the bridge keeps watching the canonical
folder, while this module performs a user-requested GitHub release install.

Integration API (call on Maya's main thread after the release dialog closes):

    import model_pack_release_install as release_install
    try:
        result = release_install.install_release(release)
    except release_install.ReleaseBusy as error:
        ...  # a geometry tool is active; nothing was changed
    except release_install.ReleaseRestartRequired as error:
        ...  # a loaded native plugin must be replaced; restart Maya, then retry
    except release_install.ReleaseError as error:
        ...  # validation/download/install failed; nothing half-installed

`release` is the dictionary returned by the GitHub releases API.  Only
assets under the pinned repository URL are accepted.  The whole ZIP is
checked against the GitHub SHA-256 digest (or its .sha256 sidecar) before
any file is touched, then every manifest hash is checked again.  Files are
staged beside the canonical folder and swapped in with rollback on failure.
The canonical folder itself is never renamed, moved or deleted.  If a loaded
native `.mll`/`.so`/`.bundle` plugin file would be replaced, install stops
with ReleaseRestartRequired before any file is touched; restart Maya and retry.
Once files are in place `launch_model_pack.launch()` reloads the live UI using
the same reload path that the update bridge already exercises, so scene
geometry and selection are preserved and undo history is not flushed.  A stale
`.modelpack_updates/request.json` is moved aside after a successful install so
the fixed bridge does not compare its old digest with the new manifest.

Before the first canonical swap the installer refuses to continue when another
live Maya process is visible.  This is deliberately conservative: an older Maya
session cannot cooperate with the new installer, and it may be reading the
package at the same moment.  The check enumerates process names rather than
asking other sessions to opt in; an unreadable process table fails closed.

The journal records, per file, the original and installed SHA-256 before the
swap.  Recovery therefore finishes a restore that crashed after the bytes were
back in place but before the journal was rewritten, and refuses when the bytes
match neither recorded digest.  recover_at_startup(root) must run from the
loader/plugin before any package module is imported.

Public helpers:
    plan_release(release)            validate metadata and choose one asset
    download_release(plan, dir)      worker-thread download only (no scene access)
    install_release(...)             download + verify + install + reload
    apply_archive(...)              install an already downloaded archive
    reload_runtime(...)             reload the open toolbox only
    busy_reason()                   same idle rules as the update bridge
    recover_at_startup(root)        early crash recovery before package imports
    recover_interrupted_install(...) recover and report every staged install

No module-level Maya or Qt import is performed, so the validation helpers are
usable from tests without starting Maya.
"""

from contextlib import contextmanager
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile


ROOT = Path(__file__).resolve().parent
PACKAGE_NAME = "ModelPack"
PACKAGE_NAMES = (PACKAGE_NAME, "ModelPack_ReCurve")  # Legacy installs and update ZIPs

_GITHUB_REPO = "Black-Cats-Society/ModelPack"
_GITHUB_DOWNLOAD = ("https://github.com/" + _GITHUB_REPO +
                    "/releases/download/")
_GITHUB_PATH = urlsplit(_GITHUB_DOWNLOAD).path
_REDIRECT_HOSTS = frozenset({
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]*$")
_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
MAX_ENTRY_BYTES = 64 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 5000
MAX_RELATIVE_PATH = 240
DOWNLOAD_TIMEOUT = 20
_NATIVE_PLUGIN_SUFFIXES = (".mll", ".so", ".bundle", ".dylib")
_STATE_DIR = ".modelpack_updates"
_REQUEST_NAME = "request.json"
_STAGING_PREFIX = ".modelpack-install-"
_JOURNAL_NAME = "install-journal.json"
_JOURNAL_VERSION = 1
_INSTALL_LOCK_NAME = ".modelpack_install.lock"
_CANONICAL_MARKERS = ("launch_model_pack.py", "model_pack_update_bridge.py")
_IDENTITY_FILES = _CANONICAL_MARKERS + ("package_manifest.json",)
_QUARANTINE_DIR = "quarantine"
_LOCK_GUARD_NAME = "install-lock.guard"
_LOCK_TEMP_PREFIX = ".modelpack_install.tmp-"
_HELD_LOCK = None
_BOOTSTRAP_FIRST = (
    "model_pack_release_install.py",
    "model_pack_update_bridge.py",
    "model_pack_update_plugin.py",
)
_BRIDGE_SENSITIVE = frozenset({
    "model_pack_update_bridge.py",
    "model_pack_update_plugin.py",
})
# Exact exceptions the release archiver has historically left out of the
# manifest.  This is intentionally not a vendor/ wildcard: any new unlisted
# path must be reviewed and, preferably, added to package_manifest.json.
_UNLISTED_ALLOWED = frozenset({
    "vendor/extrudeX/extrudeX.py",
    "vendor/extrudeX/plug-ins/2025/extrudeX.mll",
    "vendor/extrudeX/plug-ins/2027/extrudeX.mll",
})
# Registration-sensitive sources are only a restart risk while the Maya
# plugin that owns their registered commands/nodes is actually loaded.  Keep
# the exact source -> plugin mapping here so an unloaded plugin never blocks an
# update, and a query failure fails closed.
_REGISTRATION_PLUGINS = {
    "recurve.py": ("recurve",),
    "model_pack_curve_nodes.py": ("model_pack_curve_nodes",),
    "model_pack_curve_mesh_node.py": ("model_pack_curve_mesh_node",),
    "model_pack_bevel/model_pack_gesture_bevel.py": (
        "model_pack_gesture_bevel",),
    "model_pack_bevel_junctions.py": ("model_pack_bevel_junctions",),
    "model_pack_modifier_nodes.py": ("model_pack_modifier_nodes",),
    # These helpers own the command classes registered by the modifier plugin.
    "model_pack_modifiers.py": ("model_pack_modifier_nodes",),
    "model_pack_mirror_session.py": ("model_pack_modifier_nodes",),
    "model_pack_fast_mirror_node.py": ("model_pack_fast_mirror_node",),
    "model_pack_floater_node.py": ("model_pack_floater_node",),
    "model_pack_floater_surface_node.py": (
        "model_pack_floater_surface_node",),
    "model_pack_surface_fit_node.py": ("model_pack_surface_fit_node",),
}
_REGISTRATION_SENSITIVE = frozenset(_REGISTRATION_PLUGINS)


class ReleaseError(RuntimeError):
    """A release could not be installed; canonical files were not left mixed."""


class ReleaseBusy(ReleaseError):
    """A geometry tool, dialog or playback is active; nothing was changed."""

    def __init__(self, reason):
        self.reason = str(reason)
        super().__init__("Model Pack is busy: " + self.reason + ".")


class ReleaseRestartRequired(ReleaseError):
    """A loaded native Maya plugin would be replaced; nothing was changed.

    Maya cannot unload a live native plugin (or nodes retained by its undo
    queue), so this release must wait for a Maya restart.  The release dialog
    may schedule an isolated installer after exit. Never unload live nodes.
    """

    def __init__(self, message, conflicts):
        self.conflicts = list(conflicts)
        super().__init__(message)


class ReleaseValidationError(ReleaseError):
    """The release metadata or archive failed a safety check."""


class ReleaseInstalledError(ReleaseError):
    """Files were installed but the live reload failed."""

    def __init__(self, message, result):
        self.result = result
        super().__init__(message)


class ReleaseRollbackError(ReleaseValidationError):
    """Installing failed and at least one original file could not be restored.

    The staging folder named by `staging` is intentionally preserved; it holds
    the backups that must be recovered manually before deleting it.
    """

    def __init__(self, message, staging):
        self.staging = str(staging)
        super().__init__(message)


class ReleaseStartupBlocked(ReleaseError):
    """An interrupted install cannot be recovered before package loading."""

    def __init__(self, message, staging=None, reports=None):
        self.staging = str(staging) if staging else None
        self.reports = list(reports or [])
        super().__init__(message)


def _fail(message):
    raise ReleaseValidationError(message)


def _notify(progress, stage, detail=None):
    if progress is None:
        return
    try:
        progress(stage, detail)
    except Exception:
        # A progress widget must never turn a safe install into a failure.
        pass


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()



def _fsync_directory(path):
    """Best-effort directory fsync; Windows may not allow opening a directory."""
    try:
        handle = os.open(str(path), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(handle)
    except OSError:
        pass
    finally:
        os.close(handle)


def _write_json_atomic(path, data):
    """Write JSON so a crash leaves either the old or the new file, never half."""
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp-" + str(os.getpid())
                               + "-" + str(time.time_ns()))
    try:
        with open(temporary, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temporary), str(path))
        _fsync_directory(path.parent)
    except Exception:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise


def _windows_pid_alive(pid):
    """True when the Windows process is alive; never signals or terminates it."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    # PROCESS_SYNCHRONIZE is enough to observe exit without touching the
    # process.  Do NOT use os.kill(pid, 0) on Windows: Python maps signal 0
    # through TerminateProcess, which would kill another Maya session.
    synchronize = 0x00100000
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL,
                                   wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.OpenProcess(synchronize, False, int(pid))
    if not handle:
        error = ctypes.get_last_error()
        # ERROR_INVALID_PARAMETER means the PID does not exist.  Access
        # denied means it exists but is protected: fail closed.
        return error != 87
    try:
        status = kernel.WaitForSingleObject(handle, 0)
    finally:
        kernel.CloseHandle(handle)
    if status == 0x00000102:  # WAIT_TIMEOUT: still running
        return True
    if status == 0x00000000:  # WAIT_OBJECT_0: already exited
        return False
    return True  # WAIT_FAILED or unexpected: fail closed


def _pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        return _windows_pid_alive(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


_MAYA_PROCESS = re.compile(
    r"^(maya|mayapy|mayabatch|mayarender|mayacmd|mayaascii)(\d{4})?$")


def _is_maya_process_name(name):
    """Conservative process-name test; only Autodesk Maya executables count."""
    base = os.path.basename(str(name or "")).strip().casefold()
    if base.endswith(".exe"):
        base = base[:-4]
    return bool(_MAYA_PROCESS.match(base))


def _windows_processes():
    import ctypes
    from ctypes import wintypes

    class ProcessEntry32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32FirstW.argtypes = [wintypes.HANDLE,
                                       ctypes.POINTER(ProcessEntry32W)]
    kernel.Process32FirstW.restype = wintypes.BOOL
    kernel.Process32NextW.argtypes = [wintypes.HANDLE,
                                      ctypes.POINTER(ProcessEntry32W)]
    kernel.Process32NextW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.CreateToolhelp32Snapshot(0x00000002, 0)
    if handle == wintypes.HANDLE(-1).value or not handle:
        raise OSError("Cannot enumerate Maya processes (Toolhelp snapshot failed).")
    found = []
    try:
        entry = ProcessEntry32W()
        entry.dwSize = ctypes.sizeof(ProcessEntry32W)
        ok = kernel.Process32FirstW(handle, ctypes.byref(entry))
        while ok:
            found.append({"pid": int(entry.th32ProcessID),
                          "name": entry.szExeFile})
            ok = kernel.Process32NextW(handle, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(handle)
    return found


def _posix_processes():
    proc = Path("/proc")
    if proc.is_dir():
        found = []
        try:
            entries = list(proc.iterdir())
        except OSError as error:
            raise OSError("Cannot enumerate Maya processes: " + str(error))
        for entry in entries:
            if not entry.name.isdigit():
                continue
            try:
                name = (entry / "comm").read_text(encoding="utf-8",
                                                  errors="replace").strip()
            except OSError:
                continue
            if name:
                found.append({"pid": int(entry.name), "name": name})
        return found
    import subprocess
    try:
        completed = subprocess.run(["ps", "-eo", "pid=,comm="],
                                   capture_output=True, text=True,
                                   timeout=5, check=False)
    except (OSError, ValueError) as error:
        raise OSError("Cannot enumerate Maya processes: " + str(error))
    if completed.returncode != 0:
        raise OSError("Cannot enumerate Maya processes (ps failed).")
    found = []
    for line in completed.stdout.splitlines():
        fields = line.split(None, 1)
        if len(fields) != 2 or not fields[0].isdigit():
            continue
        found.append({"pid": int(fields[0]), "name": fields[1].strip()})
    return found


def _other_maya_processes():
    """Return live Maya processes other than this one.

    Raises OSError when the process table cannot be read, so the caller can
    fail closed before touching canonical files.  An old Maya session cannot
    opt out: it is detected by executable name, not by cooperating with us.
    """
    found = _windows_processes() if os.name == "nt" else _posix_processes()
    current = os.getpid()
    return [item for item in found
            if int(item.get("pid") or 0) != current
            and _is_maya_process_name(item.get("name"))]


def _other_maya_reason(*, defer_live=False):
    """None when safe, else a conservative reason to refuse the install."""
    try:
        others = _other_maya_processes()
    except OSError as error:
        return ("Cannot verify that no other Maya session is reading the "
                "package, so the update was not installed. " + str(error))
    live = []
    for item in others:
        pid = int(item.get("pid") or 0)
        if pid > 0 and pid != os.getpid() and _pid_alive(pid):
            live.append(str(item.get("name") or "Maya") + " (pid " + str(pid) + ")")
    if not live:
        return None
    sessions = sorted(set(live))
    reason = "Открыты другие сеансы Maya: " + ", ".join(sessions)
    if defer_live:
        raise ReleaseRestartRequired(reason, [
            {"kind": "maya-session", "process": session} for session in sessions
        ])
    return reason



def _batch_maya():
    """True/False in Maya, None when Maya cannot be queried."""
    try:
        from maya import cmds
        return bool(cmds.about(batch=True))
    except Exception:
        return None


def _no_ui():
    try:
        from PySide6 import QtWidgets
        return QtWidgets.QApplication.instance() is None
    except Exception:
        return False


def _idle_reason():
    """Return an idle-blocking reason, or None only when idleness is proven.

    In an interactive Maya session an unavailable or broken update bridge is
    treated as busy.  Batch or a process without a QApplication has no
    interactive tools, so the fallback is safe there; every other environment
    fails closed.
    """
    if __name__ == "__main__" and sys.flags.isolated and sys.flags.no_site:
        return None
    batch = _batch_maya()
    no_ui = batch is True or _no_ui()
    try:
        import model_pack_update_bridge as bridge
    except Exception as error:
        if no_ui:
            return None
        return ("the update bridge is unavailable; cannot confirm that no "
                "geometry tool is active (" + type(error).__name__ + ")")
    try:
        return bridge.busy_reason()
    except Exception as error:
        if no_ui:
            return None
        return ("the update bridge could not verify idle state ("
                + type(error).__name__ + ")")


def _guard_root(root):
    """Reject anything except the canonical Model Pack source folder."""
    raw = Path(root)
    try:
        if raw.is_symlink():
            _fail("Refusing to install into a symbolic link: " + str(raw) + ".")
    except OSError as error:
        _fail("Cannot inspect the canonical folder: " + str(error))
    try:
        resolved = raw.resolve(strict=True)
    except OSError as error:
        _fail("Canonical folder does not exist: " + str(root) + " (" + str(error) + ").")
    if resolved.name not in PACKAGE_NAMES:
        _fail("Refusing to install into a folder not named " + PACKAGE_NAME + ".")
    if resolved.parent == resolved:
        _fail("Refusing to install into a filesystem root.")
    for marker in _CANONICAL_MARKERS:
        path = resolved / marker
        if path.is_symlink() or not path.is_file():
            _fail("Refusing to install: canonical marker is missing: " + marker + ".")
    return resolved


def _guard_recovery_root(root):
    """Validate a recovery root without requiring intact commit markers.

    A crash can leave a marker temporarily moved into the staging backup.  That
    must not prevent startup recovery from restoring it, so only the folder
    identity and at least one surviving Model Pack file are required here.
    """
    raw = Path(root)
    try:
        if raw.is_symlink():
            _fail("Refusing to recover a symbolic link: " + str(raw) + ".")
    except OSError as error:
        _fail("Cannot inspect the canonical folder: " + str(error))
    try:
        resolved = raw.resolve(strict=True)
    except OSError as error:
        _fail("Canonical folder does not exist: " + str(root) + " (" + str(error) + ").")
    if not resolved.is_dir():
        _fail("Refusing to recover: canonical folder is not a directory.")
    if resolved.name not in PACKAGE_NAMES:
        _fail("Refusing to recover a folder not named " + PACKAGE_NAME + ".")
    if resolved.parent == resolved:
        _fail("Refusing to recover a filesystem root.")
    if not any((resolved / name).is_file() and
               not (resolved / name).is_symlink() for name in _IDENTITY_FILES):
        _fail("Refusing to recover: canonical folder has no identifiable "
              "Model Pack files.")
    return resolved


def _status_path(root):
    return Path(root).resolve().parent / _STATE_DIR / (
        "release-install-" + str(os.getpid()) + ".json")


def _record_bridge_status(root, state, **fields):
    """Best-effort release status beside the bridge state; never fails install."""
    path = _status_path(root)
    data = {"state": state, "pid": os.getpid(), "time": time.time()}
    data.update(fields)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_json_atomic(path, data)
    except OSError as error:
        return {"state": "error", "error": str(error)}
    return {"state": state, "path": str(path)}


def _native_plugin_conflicts(changed, root, cmds=None):
    """Return loaded native plugins whose files this release would replace.

    Enumeration is deliberately fail-closed: if Maya reports an error (or an
    unexpected result) while listing loaded plugins or their paths, the
    installer cannot prove that replacing a native file is safe, so it aborts
    before any canonical byte changes.  Outside Maya no plugins are loaded, so
    the import failure is the only accepted non-Maya case.
    """
    if not changed:
        return []
    if cmds is None:
        try:
            from maya import cmds as maya_cmds
        except Exception:
            return []
        cmds = maya_cmds
    root = Path(root).resolve()
    changed_keys = {str(item).replace("\\", "/").casefold() for item in changed}
    try:
        # Importing maya.cmds succeeds before standalone or interactive Maya is
        # initialized, but the command module is then an empty stub.  No plugin
        # can be loaded in that state, so there is nothing to enumerate.
        plugin_info = cmds.pluginInfo
    except AttributeError:
        return []
    try:
        names = plugin_info(query=True, listPlugins=True) or []
    except Exception as error:
        raise ReleaseValidationError(
            "Cannot enumerate the loaded Maya plugins, so the update was not "
            "installed. No files were changed. " + str(error)) from error
    if not isinstance(names, (list, tuple)):
        raise ReleaseValidationError(
            "Maya returned an unexpected plugin list, so the update was not "
            "installed. No files were changed.")
    conflicts = []
    for name in names:
        try:
            path = cmds.pluginInfo(name, query=True, path=True)
        except Exception as error:
            raise ReleaseValidationError(
                "Cannot read the path of the loaded Maya plugin "
                + repr(name) + ", so the update was not installed. "
                "No files were changed. " + str(error)) from error
        if path is None or path == "":
            # A loaded plugin without a file path cannot be one of the files
            # this release replaces, so it is not a conflict.
            continue
        if not isinstance(path, str):
            raise ReleaseValidationError(
                "Maya returned an invalid path for loaded plugin "
                + repr(name) + ", so the update was not installed. "
                "No files were changed.")
        try:
            plugin = Path(path).resolve()
        except (OSError, ValueError) as error:
            raise ReleaseValidationError(
                "Cannot resolve the path of loaded Maya plugin "
                + repr(name) + ", so the update was not installed. "
                "No files were changed. " + str(error)) from error
        try:
            relative = plugin.relative_to(root).as_posix()
        except ValueError:
            continue
        if plugin.suffix.lower() not in _NATIVE_PLUGIN_SUFFIXES:
            continue
        if relative.casefold() not in changed_keys:
            continue
        conflicts.append({"plugin": str(name), "relative": relative,
                          "path": str(plugin)})
    return conflicts




def _plugin_query_cmds():
    """Return Maya's command module when it has a real plugin registry.

    Importing maya.cmds succeeds before standalone/interactive Maya exists, but
    the module is then an empty stub.  No plugin can be loaded in that state,
    so returning None is not an uncertainty: there is nothing to query.
    """
    try:
        from maya import cmds as maya_cmds
    except ModuleNotFoundError:
        # No Maya installation exists in this interpreter, so no Maya plugin
        # can be loaded and there is nothing to query.
        return None
    except Exception as error:
        # Maya exists but its command module cannot be inspected.  This is an
        # uncertain live-plugin state, not proof that nothing is loaded.
        raise ReleaseValidationError(
            "Cannot inspect the Maya plugin registry, so the update was not "
            "installed. No files were changed. " + str(error)) from error
    if not hasattr(maya_cmds, "pluginInfo"):
        # maya.cmds is the pre-initialization stub: it has no plug-in registry,
        # so nothing can be loaded in this process.
        return None
    return maya_cmds


def _plugin_loaded(cmds, name):
    """Return the verified loaded state of one Maya plugin.

    A missing plugin simply queries as falsy in Maya, but an exception or an
    unexpected return value leaves the installer unable to prove whether a
    live registration exists.  That case fails closed before any file change.
    """
    try:
        loaded = cmds.pluginInfo(name, query=True, loaded=True)
    except Exception as error:
        raise ReleaseValidationError(
            "Cannot determine whether the Maya plugin " + repr(name)
            + " is loaded, so the update was not installed. "
            "No files were changed. " + str(error)) from error
    if not isinstance(loaded, bool):
        raise ReleaseValidationError(
            "Maya returned an unexpected loaded state for the plugin "
            + repr(name) + ", so the update was not installed. "
            "No files were changed.")
    return loaded


def _reload_sensitive_conflicts(changed, cmds=None):
    """Return changed files that need a restart before their code can be live.

    Registration sources are only a restart risk while their owning Python
    plugin is loaded: if the plugin is not loaded, nothing from that source is
    registered in Maya and replacing the file is safe.  Loaded state is read
    from Maya for each mapped plugin; a query error fails closed.

    The update bridge/loader is deliberately not auto-reloaded.  Its timer,
    pending release state, recovery guard and Maya plug-in lifecycle cannot be
    swapped atomically while a tool job or scene is live, so any bridge change
    still requires a restart.
    """
    conflicts = []
    registration = []
    for relative in changed:
        key = str(relative).replace("\\", "/").casefold()
        if key in _BRIDGE_SENSITIVE:
            conflicts.append({"kind": "bridge", "relative": relative,
                              "plugin": "update bridge"})
        elif key in _REGISTRATION_PLUGINS:
            registration.append((relative, key))
    if not registration:
        return conflicts
    if cmds is None:
        cmds = _plugin_query_cmds()
    if cmds is None:
        # No Maya plugin registry exists in this process, so none of the
        # registration sources can be live.
        return conflicts
    states = {}
    for relative, key in registration:
        loaded_plugin = None
        for plugin in _REGISTRATION_PLUGINS[key]:
            if plugin not in states:
                states[plugin] = _plugin_loaded(cmds, plugin)
            if states[plugin]:
                loaded_plugin = plugin
                break
        if loaded_plugin is not None:
            conflicts.append({"kind": "plugin-source", "relative": relative,
                              "plugin": loaded_plugin})
    return conflicts


def _plan_bridge_request(root):
    """Decide what to do with the bridge request before any archive happens."""
    state = Path(root).resolve().parent / _STATE_DIR
    request = state / _REQUEST_NAME
    if not request.is_file() or request.is_symlink():
        return {"state": "absent"}
    manifest = Path(root) / "package_manifest.json"
    try:
        current = _sha256_file(manifest)
    except OSError as error:
        return {"state": "error", "error": str(error)}
    recorded = None
    reason = "manifest digest changed"
    try:
        data = json.loads(request.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            recorded = data.get("manifest_sha256")
    except (OSError, UnicodeDecodeError, ValueError):
        reason = "unreadable bridge request"
    if recorded == current:
        return {"state": "matching"}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = state / ("request-superseded-" + stamp + "-" + str(os.getpid()))
    archived = base.with_suffix(".json")
    counter = 1
    while archived.exists():
        archived = state / (base.name + "-" + str(counter) + ".json")
        counter += 1
    return {"state": "archiving", "request": str(request),
            "archived": str(archived), "reason": reason}


def _reconcile_bridge_request(root, intent=None):
    """Archive a bridge request that cannot match the newly installed manifest.

    The fixed bridge compares its request digest with the canonical manifest on
    every tick.  After an out-of-band GitHub install an older pending request
    would therefore report an error forever; moving it aside keeps the bridge
    quiet without executing or rewriting anything.  A request that still
    matches is left untouched for the bridge to apply normally.

    Callers must journal the intent before calling this function so a crash
    between the journal write and the rename is recoverable.
    """
    if intent is None:
        intent = _plan_bridge_request(root)
    if not isinstance(intent, dict) or intent.get("state") != "archiving":
        return dict(intent) if isinstance(intent, dict) else {
            "state": "error", "error": "invalid bridge request intent"}
    request = Path(intent.get("request", ""))
    archived = Path(intent.get("archived", ""))
    try:
        os.replace(str(request), str(archived))
    except FileNotFoundError:
        return {"state": "error", "reason": intent.get("reason"),
                "error": "the bridge request disappeared before it could be archived"}
    except OSError as error:
        return {"state": "error", "reason": intent.get("reason"),
                "error": str(error)}
    result = {"state": "archived", "archived": str(archived)}
    if intent.get("reason"):
        result["reason"] = intent["reason"]
    return result




def _finalize_bridge_request(report, root):
    """Finish archiving a request after the new files were committed.

    A committed install must not put an old request back: its digest no longer
    matches the installed manifest and the bridge would report it forever.  If
    the crash happened after journaling the intent but before the rename, the
    archive is completed here; if it happened after the rename, the archive is
    simply left in place.  Unknown or conflicting layouts are preserved and
    reported, never overwritten.
    """
    if not isinstance(report, dict) or report.get("state") not in (
            "archived", "archiving"):
        return report
    archived_value = report.get("archived")
    if not isinstance(archived_value, str) or not archived_value:
        result = dict(report)
        result["finalize_error"] = "archived bridge request path is missing"
        return result
    path = Path(archived_value)
    state = Path(root).resolve().parent / _STATE_DIR
    request = state / _REQUEST_NAME
    result = dict(report)
    try:
        if path.is_symlink():
            raise OSError("archived bridge request is a symbolic link")
        if request.is_symlink():
            raise OSError("bridge request is a symbolic link")
        resolved = path.resolve()
        if (resolved.parent != state
                or not resolved.name.startswith("request-superseded-")):
            raise OSError("archived bridge request is outside the update state")
        archive_exists = path.is_file()
        request_exists = request.is_file()
        if archive_exists and not request_exists:
            result["state"] = "archived"
        elif archive_exists and request_exists:
            result["finalize_error"] = (
                "both the bridge request and its archive exist; refusing to "
                "overwrite either file")
        elif not archive_exists and request_exists:
            os.replace(str(request), str(path))
            result["state"] = "archived"
            result["archived"] = str(path)
            result["completed"] = True
        else:
            result["finalize_error"] = (
                "bridge request and its archive are both missing")
    except OSError as error:
        result["finalize_error"] = str(error)
    return result


def _restore_bridge_request(report, root=None):
    """Put an archived (or planned) request back without touching unknown data.

    Both journal states are handled.  'archiving' means the intent was
    journaled but the rename may or may not have happened; 'archived' means the
    rename was recorded.  The request is restored only from a regular,
    non-symlink file named request-superseded-* inside the update state.
    """
    if not isinstance(report, dict) or report.get("state") not in (
            "archived", "archiving"):
        return report
    archived = report.get("archived")
    if not isinstance(archived, str) or not archived:
        result = dict(report)
        result["restore_error"] = "archived bridge request path is missing"
        return result
    path = Path(archived)
    state = (Path(root).resolve().parent / _STATE_DIR
             if root is not None else path.parent)
    request = state / _REQUEST_NAME
    result = dict(report)
    try:
        if path.is_symlink():
            raise OSError("archived bridge request is a symbolic link")
        if request.is_symlink():
            raise OSError("bridge request is a symbolic link")
        if root is not None:
            resolved = path.resolve()
            if (resolved.parent != state
                    or not resolved.name.startswith("request-superseded-")):
                raise OSError("archived bridge request is outside the update state")
        elif not path.name.startswith("request-superseded-"):
            raise OSError("archived bridge request has an unexpected name")
        archive_exists = path.is_file()
        request_exists = request.is_file()
        if archive_exists and not request_exists:
            os.replace(str(path), str(request))
            result["state"] = "restored"
            result["restored"] = str(request)
        elif archive_exists and request_exists:
            result["restore_error"] = (
                "both the bridge request and its archive exist; refusing to "
                "overwrite either file")
        elif not archive_exists and request_exists:
            # The crash happened after the intent was journaled but before the
            # rename (or the bridge recreated its request).  Nothing to move.
            result["state"] = "intact"
        else:
            result["restore_error"] = "bridge request and its archive are both missing"
    except OSError as error:
        result["restore_error"] = str(error)
    return result




def _journal_path(staging):
    return Path(staging) / _JOURNAL_NAME


def _new_journal(root, staging):
    return {"version": _JOURNAL_VERSION, "root": str(Path(root).resolve()),
            "staging": str(Path(staging).resolve()), "pid": os.getpid(),
            "created": time.time(), "phase": "preparing",
            "actions": [], "created_dirs": [], "bridge_request": None}


def _write_journal(staging, journal):
    _write_json_atomic(_journal_path(staging), journal)


def _read_journal(staging):
    path = _journal_path(staging)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != _JOURNAL_VERSION:
        return None
    if not isinstance(data.get("actions"), list):
        return None
    if not isinstance(data.get("created_dirs", []), list):
        return None
    return data


def _recover_journal(staging, journal, root):
    """Restore canonical files from one interrupted commit journal."""
    backup_root = Path(staging) / "backup"
    errors = []
    actions = journal.get("actions") or []
    for action in reversed(actions):
        if not isinstance(action, dict):
            errors.append("invalid journal action")
            continue
        relative = action.get("relative")
        try:
            parts, is_directory = _safe_relative(relative, package_prefix=False)
            if is_directory:
                raise ReleaseValidationError("journal path is a directory")
            relative = "/".join(parts)
            target = _target_path(root, relative)
            kind = action.get("kind")
            if kind == "replaced":
                backup = backup_root.joinpath(*parts)
                error = _restore_action(action, relative, target, backup,
                                        journal=journal, staging=staging)
            elif kind == "created":
                error = _restore_action(action, relative, target, None,
                                        journal=journal, staging=staging)
            else:
                error = "unknown journal action"
            if error:
                errors.append(relative + ": " + error)
        except (OSError, ReleaseError) as error:
            errors.append(str(relative) + ": " + str(error))
    created_dirs = journal.get("created_dirs") or []
    for relative in reversed(created_dirs):
        try:
            parts, is_directory = _safe_relative(relative, package_prefix=False)
            if is_directory:
                continue
            directory = Path(root).joinpath(*parts)
            if directory.is_dir() and not directory.is_symlink():
                directory.rmdir()
        except (OSError, ReleaseError):
            pass
    if not errors:
        request = journal.get("bridge_request")
        if isinstance(request, dict) and request.get("state") in (
                "archived", "archiving"):
            journal["bridge_request"] = _restore_bridge_request(request, root)
    return errors


def _journal_state(staging):
    """Return (missing|invalid|ok, journal); missing is provably pre-commit."""
    path = _journal_path(staging)
    if not path.exists():
        return "missing", None
    if not path.is_file():
        return "invalid", None
    journal = _read_journal(staging)
    if journal is None:
        return "invalid", None
    return "ok", journal


def _journal_digest(value):
    if isinstance(value, str) and _SHA256.fullmatch(value.lower()):
        return value.lower()
    return None


def _verify_committed_release(root, journal):
    """Prove that the canonical folder really is the release before cleanup.

    A committed/complete journal is written before the staging backups are
    deleted.  A power loss can still lose a file rename or its data after that
    journal write, so recovery must compare the installed package manifest
    with the digest recorded before the commit, then re-hash every file listed
    by that manifest.  Any mismatch keeps the backups and fails closed instead
    of deleting the only copy of the previous release.
    """
    root = Path(root)
    recorded = _journal_digest(journal.get("manifest_sha256"))
    from_action = None
    actions = journal.get("actions") or []
    for action in actions:
        if not isinstance(action, dict):
            return ["the journal contains an invalid action"]
        relative = str(action.get("relative") or "").replace("\\", "/").casefold()
        if relative == "package_manifest.json":
            digest = _journal_digest(action.get("installed_sha256"))
            if digest is not None:
                from_action = digest
    if recorded is not None and from_action is not None and recorded != from_action:
        return ["the journal records two different manifest hashes"]
    expected = recorded or from_action
    if expected is None:
        return ["the journal has no recorded installed-manifest hash, so the "
                "installed release cannot be verified"]
    manifest_path = root / "package_manifest.json"
    try:
        if manifest_path.is_symlink() or not manifest_path.is_file():
            return ["the canonical package manifest is missing"]
        if _sha256_file(manifest_path) != expected:
            return ["the canonical package manifest does not match the release "
                    "recorded in the journal"]
        manifest = _read_manifest(root)
    except ReleaseError as error:
        return [str(error)]
    except OSError as error:
        return ["cannot verify the installed release: " + str(error)]
    version = journal.get("manifest_version")
    if isinstance(version, str) and version and manifest["version"] != version:
        return ["the installed manifest version " + repr(manifest["version"])
                + " does not match the journal version " + repr(version)]
    errors = []
    for action in actions:
        # Every changed file is recorded with the digest written into the new
        # release.  The manifest covers listed files; this also covers the small
        # whitelist of unlisted vendor files.
        installed = _journal_digest(action.get("installed_sha256"))
        if installed is None:
            continue
        status = action.get("status")
        if status not in (None, "done"):
            errors.append(str(action.get("relative") or "?")
                          + ": journal action is not complete")
            continue
        relative = action.get("relative")
        try:
            parts, is_directory = _safe_relative(relative, package_prefix=False)
            if is_directory:
                raise ReleaseValidationError("journal path is a directory")
            relative = "/".join(parts)
            target = _target_path(root, relative)
            if target.is_symlink() or not target.is_file():
                errors.append(relative + ": installed file is missing")
            elif _sha256_file(target) != installed:
                errors.append(relative + ": installed bytes do not match the "
                              "release recorded in the journal")
        except (OSError, ReleaseError) as error:
            errors.append(str(relative) + ": " + str(error))
    return errors


def _quarantine_staging(staging, root):
    """Move a pre-journal staging folder aside without deleting its contents."""
    state = Path(root).resolve().parent / _STATE_DIR / _QUARANTINE_DIR
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = Path(staging).name + "-" + stamp + "-" + str(os.getpid())
    target = state / base
    counter = 1
    while target.exists():
        target = state / (base + "-" + str(counter))
        counter += 1
    try:
        state.mkdir(parents=True, exist_ok=True)
        os.replace(str(staging), str(target))
    except OSError as error:
        return None, str(error)
    return target, None


def _remove_staging(staging):
    try:
        shutil.rmtree(staging)
    except OSError as error:
        return str(error)
    return None


def recover_interrupted_install(root=ROOT, *, guard=True):
    """Recover staging folders left by a crashed install.

    Journals are only trusted for the canonical root they name.  An active
    install owned by another live process is skipped here; startup recovery
    checks the lock and fails closed instead.  Returns one report per staging
    folder; a failed report leaves the backups in place for manual recovery.
    A staging folder with no journal is provably pre-commit (the journal is
    written before any canonical file moves), so it is quarantined rather than
    treated as corrupt evidence.  This function never flushes undo and never
    runs downloaded code.
    """
    root = _guard_root(root) if guard else _guard_recovery_root(root)
    reports = []
    pattern = _STAGING_PREFIX + "*"
    for staging in sorted(Path(root).parent.glob(pattern)):
        if not staging.is_dir() or staging.is_symlink():
            continue
        state, journal = _journal_state(staging)
        if state == "missing":
            target, error = _quarantine_staging(staging, root)
            if target is not None:
                reports.append({"staging": str(staging), "status": "quarantined",
                                "phase": "no-journal", "quarantine": str(target),
                                "errors": []})
            else:
                reports.append({"staging": str(staging), "status": "orphaned",
                                "phase": "no-journal", "errors": [error]})
            continue
        if state == "invalid":
            reports.append({"staging": str(staging), "status": "failed",
                            "phase": "invalid", "errors": ["unreadable journal"]})
            continue
        try:
            recorded_root = Path(journal.get("root", "")).resolve()
        except (OSError, ValueError):
            recorded_root = None
        if recorded_root != root:
            reports.append({"staging": str(staging), "status": "foreign",
                            "phase": str(journal.get("phase") or "unknown"),
                            "errors": []})
            continue
        phase = str(journal.get("phase") or "unknown")
        pid = journal.get("pid")
        if phase not in ("rollback-failed",) and pid != os.getpid() and _pid_alive(pid):
            reports.append({"staging": str(staging), "status": "active",
                            "phase": phase, "errors": []})
            continue
        if phase in ("committed", "complete"):
            verification = _verify_committed_release(root, journal)
            if verification:
                reports.append({"staging": str(staging), "status": "failed",
                                "phase": phase, "errors": verification})
                continue
        if phase in ("committed", "complete", "rolled-back"):
            # A crashed install can leave the bridge intent in either state:
            # journaled before the rename, or archived after it.  A committed
            # install keeps the new files, so an old request must stay archived;
            # a rolled-back install returns to the old manifest, so its request
            # is put back.  Neither path overwrites an unknown request.
            request = journal.get("bridge_request")
            if isinstance(request, dict) and request.get("state") in (
                    "archived", "archiving"):
                if phase == "rolled-back":
                    journal["bridge_request"] = _restore_bridge_request(
                        request, root)
                else:
                    journal["bridge_request"] = _finalize_bridge_request(
                        request, root)
                try:
                    _write_journal(staging, journal)
                except OSError:
                    pass
            elif phase in ("committed", "complete"):
                # The crash can also happen after the commit but before the
                # bridge intent was journaled at all.  Compare the request with
                # the now-installed manifest and finish the archive, journaling
                # the intent before any rename.
                intent = _plan_bridge_request(root)
                if isinstance(intent, dict) and intent.get("state") == "archiving":
                    journal["bridge_request"] = intent
                    try:
                        _write_journal(staging, journal)
                    except OSError as error:
                        intent = {"state": "error",
                                  "error": "cannot journal the bridge intent: "
                                           + str(error)}
                    else:
                        intent = _finalize_bridge_request(intent, root)
                        journal["bridge_request"] = intent
                        try:
                            _write_journal(staging, journal)
                        except OSError:
                            pass
                journal["bridge_request"] = intent
            error = _remove_staging(staging)
            reports.append({"staging": str(staging), "status": "finalized",
                            "phase": phase, "errors": [error] if error else [],
                            "bridge_request": journal.get("bridge_request")})
            continue
        if phase == "preparing" and not journal.get("actions"):
            error = _remove_staging(staging)
            reports.append({"staging": str(staging), "status": "discarded",
                            "phase": phase, "errors": [error] if error else []})
            continue
        if phase not in ("preparing", "committing", "reloading", "rollback-failed"):
            reports.append({"staging": str(staging), "status": "failed",
                            "phase": phase, "errors": ["unknown journal phase"]})
            continue
        errors = _recover_journal(staging, journal, root)
        if errors:
            journal["phase"] = "rollback-failed"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
            reports.append({"staging": str(staging), "status": "failed",
                            "phase": "rollback-failed", "errors": errors})
        else:
            journal["phase"] = "rolled-back"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
            error = _remove_staging(staging)
            reports.append({"staging": str(staging), "status": "restored",
                            "phase": phase, "errors": [error] if error else [],
                            "bridge_request": journal.get("bridge_request")})
    return reports


def _recover_before_install(root):
    reports = recover_interrupted_install(root)
    active = [item for item in reports if item["status"] == "active"]
    if active:
        raise ReleaseBusy("another release install still owns "
                          + active[0]["staging"])
    failed = [item for item in reports if item["status"] == "failed"]
    if failed:
        first = failed[0]
        raise ReleaseRollbackError(
            "An earlier interrupted install could not be recovered automatically: "
            + "; ".join(first.get("errors") or ["unknown error"])
            + ". Its backups were kept in " + first["staging"] + ".",
            first["staging"],
        )
    return reports


def recover_at_startup(root=ROOT):
    """Repair an interrupted release swap before any package code loads.

    Safe to call from the loader plugin's initializePlugin, before Maya imports
    any package module: this module only uses the standard library at import
    time.  It takes the install lock so a concurrent installer is never
    recovered underneath, restores journaled files, and quarantines a staging
    folder that has no journal (provably pre-commit: the journal is written
    before the first canonical file moves).  Returns the recovery reports.

    Raises ReleaseBusy when a live install lock or live journal belongs to
    another process, ReleaseStartupBlocked when the canonical folder cannot be
    proven consistent, and ReleaseRollbackError only through the install path.
    The caller must let these exceptions abort plugin import: starting the
    bridge or package over a mixed release is worse than refusing to load.
    """
    root = _guard_recovery_root(root)
    parent = Path(root).parent
    lock_path = parent / _INSTALL_LOCK_NAME
    staging = []
    for candidate in parent.glob(_STAGING_PREFIX + "*"):
        if candidate.is_dir() and not candidate.is_symlink():
            staging.append(candidate)
    if not staging and not lock_path.exists():
        return []
    lock = _acquire_install_lock(root)
    try:
        reports = recover_interrupted_install(root, guard=False)
    finally:
        _release_install_lock(lock)
    active = [item for item in reports if item["status"] == "active"]
    if active:
        raise ReleaseBusy("another release install is still running (pid from "
                          + active[0]["staging"] + ")")
    failed = [item for item in reports if item["status"] == "failed"]
    if failed:
        first = failed[0]
        errors = first.get("errors") or ["unknown error"]
        raise ReleaseStartupBlocked(
            "A previous Model Pack update was interrupted and could not be "
            "safely restored: " + "; ".join(errors)
            + ". The original files and backups were kept in "
            + str(first.get("staging")) + ". Repair or remove that staging "
            "folder before starting Maya again; loading the package now could "
            "mix two releases.",
            first.get("staging"),
            reports,
        )
    return reports


def _lock_state(path):
    """Return (absent|invalid|active|stale, pid, detail) for the install lock."""
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "absent", None, None
    except OSError as error:
        return "invalid", None, str(error)
    try:
        data = json.loads(raw)
    except (UnicodeDecodeError, ValueError) as error:
        return "invalid", None, str(error)
    if not isinstance(data, dict):
        return "invalid", None, "install lock is not a JSON object"
    try:
        pid = int(data.get("pid"))
    except (TypeError, ValueError):
        return "invalid", None, "install lock has no valid pid"
    if pid <= 0:
        return "invalid", pid, "install lock has no valid pid"
    if pid == os.getpid():
        return "stale", pid, None
    return ("active" if _pid_alive(pid) else "stale"), pid, None


@contextmanager
def _install_lock_guard(parent):
    """Serialize lock-file decisions without leaving a crash-persistent guard.

    An OS byte-range lock is released by Windows when the owning process dies,
    so a crash can never leave this guard permanently held.  The guard only
    covers short lock-file metadata operations; the install lock itself still
    proves ownership across the whole install.
    """
    state = Path(parent) / _STATE_DIR
    try:
        state.mkdir(parents=True, exist_ok=True)
        guard = state / _LOCK_GUARD_NAME
        handle = os.open(str(guard), os.O_CREAT | os.O_RDWR, 0o600)
    except OSError as error:
        raise ReleaseBusy("cannot open the install-lock guard: " + str(error))
    locked = False
    try:
        if os.name == "nt":
            import msvcrt
            try:
                os.lseek(handle, 0, os.SEEK_SET)
                msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
                locked = True
            except OSError as error:
                raise ReleaseBusy("another process is updating the install lock: "
                                  + str(error))
        else:
            import fcntl
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
            except OSError as error:
                raise ReleaseBusy("another process is updating the install lock: "
                                  + str(error))
        yield
    finally:
        if locked:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(handle, 0, os.SEEK_SET)
                    msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(handle)


def _publish_install_lock(path):
    """Publish a fully written lock atomically; never expose an empty lock.

    The payload is written to a unique temporary file first and hard-linked to
    the canonical lock name.  The link either fails because another owner
    exists or succeeds with complete JSON already in place; there is no window
    where an O_EXCL-created lock can be empty after a crash.
    """
    path = Path(path)
    handle, temporary = tempfile.mkstemp(
        prefix=_LOCK_TEMP_PREFIX, dir=str(path.parent))
    try:
        payload = json.dumps({"pid": os.getpid(), "time": time.time()}).encode(
            "utf-8")
        view = memoryview(payload)
        while view:
            written = os.write(handle, view)
            if not written:
                raise OSError("cannot write the complete install lock")
            view = view[written:]
        os.fsync(handle)
    finally:
        os.close(handle)
    try:
        try:
            os.link(temporary, str(path))
        except FileExistsError:
            return False
        return True
    finally:
        try:
            os.unlink(temporary)
        except OSError:
            pass


def _quarantine_install_lock(path, parent):
    """Preserve an unreadable lock instead of deleting unknown data."""
    path = Path(path)
    state = Path(parent) / _STATE_DIR / _QUARANTINE_DIR
    try:
        state.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        target = state / ("install-lock-invalid-" + stamp + "-"
                          + str(os.getpid()) + ".json")
        counter = 1
        while target.exists():
            target = state / ("install-lock-invalid-" + stamp + "-"
                              + str(os.getpid()) + "-" + str(counter) + ".json")
            counter += 1
        os.replace(str(path), str(target))
        return target
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ReleaseBusy("cannot quarantine an unreadable install lock: "
                          + str(error))


def _acquire_install_lock(root):
    global _HELD_LOCK
    path = Path(root).parent / _INSTALL_LOCK_NAME
    if _HELD_LOCK is not None:
        if str(path) == _HELD_LOCK:
            raise ReleaseBusy("this process is already installing a release")
        raise ReleaseBusy("this process already holds an install lock elsewhere")
    with _install_lock_guard(path.parent):
        for _ in range(4):
            try:
                if _publish_install_lock(path):
                    _HELD_LOCK = str(path)
                    return path
            except OSError as error:
                raise ReleaseBusy("cannot create the install lock: " + str(error))
            state, pid, detail = _lock_state(path)
            if state == "active":
                raise ReleaseBusy("another release install is already running "
                                  "(pid " + str(pid) + ")")
            if state == "invalid":
                # Empty or corrupt JSON is a legacy crash artifact, not a live
                # owner.  Preserve the unknown bytes for inspection, then retry.
                _quarantine_install_lock(path, path.parent)
                continue
            try:
                path.unlink()
            except FileNotFoundError:
                continue
            except OSError as error:
                raise ReleaseBusy("cannot clear a stale install lock: " + str(error))
        raise ReleaseBusy("another release install is already running")


def _release_install_lock(path):
    global _HELD_LOCK
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("pid") == os.getpid():
            Path(path).unlink()
    except (OSError, UnicodeDecodeError, ValueError):
        pass
    finally:
        if _HELD_LOCK == str(path):
            _HELD_LOCK = None


def _check_component(part):
    if part in ("", ".", ".."):
        _fail("Unsafe archive path component: " + repr(part) + ".")
    if part[-1] in " .":
        _fail("Archive path component ends with a dot or space: " + repr(part) + ".")
    if any(character in part for character in '<>:"|?*'):
        _fail("Unsafe archive filename: " + repr(part) + ".")
    if any(ord(character) < 32 or ord(character) == 127 for character in part):
        _fail("Control character in archive path.")
    if part.split(".")[0].upper() in _RESERVED_NAMES:
        _fail("Windows reserved archive name: " + repr(part) + ".")


def _safe_relative(name, *, package_prefix):
    """Return safe forward-slash relative parts for a release member or manifest entry."""
    if not isinstance(name, str) or not name:
        _fail("Empty release path.")
    if "\\" in name:
        _fail("Backslashes are not allowed in release paths: " + repr(name) + ".")
    if "\x00" in name:
        _fail("NUL byte in release path.")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        _fail("Absolute release path: " + repr(name) + ".")
    trailing_slash = name.endswith("/")
    core = name[:-1] if trailing_slash else name
    if not core or core.endswith("/"):
        _fail("Empty release path segment: " + repr(name) + ".")
    parts = core.split("/")
    for part in parts:
        _check_component(part)
    if package_prefix:
        if parts[0] not in PACKAGE_NAMES:
            _fail("Release entry is outside " + PACKAGE_NAME + ": " + repr(name) + ".")
        parts = parts[1:]
    if len("/".join(parts)) > MAX_RELATIVE_PATH:
        _fail("Release path is too long: " + repr(name) + ".")
    return parts, trailing_slash


def _validate_release_url(url):
    """Accept only the pinned GitHub release-download URL shape."""
    _validate_url_common(url)
    parts = urlsplit(url)
    if parts.hostname.lower() != "github.com":
        _fail("Release URL is not hosted on github.com.")
    if parts.query or parts.fragment:
        _fail("Release URL must not contain a query or fragment.")
    if not unquote(parts.path).startswith(unquote(_GITHUB_PATH)):
        _fail("Release URL points at a different repository.")


def _validate_url_common(url):
    if not isinstance(url, str) or any(ord(c) < 32 or ord(c) == 127 for c in url):
        _fail("Invalid download URL.")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        _fail("Invalid download URL: " + str(error))
    if parts.scheme != "https":
        _fail("Download URL must use HTTPS.")
    if not parts.hostname or parts.username or parts.password:
        _fail("Download URL must not contain credentials.")
    if port not in (None, 443):
        _fail("Download URL uses an unexpected port.")
    decoded_path = unquote(parts.path)
    if any(ord(c) < 32 or ord(c) == 127 for c in decoded_path):
        _fail("Download URL path contains control characters.")
    if "\\" in decoded_path:
        _fail("Backslash in download URL path.")
    if any(segment in (".", "..") for segment in decoded_path.split("/")):
        _fail("Download URL path contains a relative segment.")


def _validate_redirect_url(url):
    """Accept GitHub release redirects only."""
    _validate_url_common(url)
    parts = urlsplit(url)
    host = parts.hostname.lower()
    if host not in _REDIRECT_HOSTS:
        _fail("Download redirected to an untrusted host: " + host + ".")
    if host == "github.com" and not unquote(parts.path).startswith(unquote(_GITHUB_PATH)):
        _fail("Download redirected outside the pinned repository.")
    if not parts.path:
        _fail("Download redirected to an empty path.")


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        target = urljoin(request.full_url, new_url)
        _validate_redirect_url(target)
        return super().redirect_request(request, file_pointer, code, message, headers, target)


def _open_url(request, timeout=DOWNLOAD_TIMEOUT):
    opener = build_opener(_SafeRedirectHandler())
    return opener.open(request, timeout=timeout)


def _asset_digest(asset):
    digest = asset.get("digest")
    if digest is None:
        return None
    if not isinstance(digest, str) or not digest.lower().startswith("sha256:"):
        _fail("Release asset has an unsupported digest.")
    value = digest.split(":", 1)[1].strip().lower()
    if not _SHA256.fullmatch(value):
        _fail("Release asset digest is not a SHA-256 value.")
    return value


def plan_release(release):
    """Validate a GitHub release dictionary and return one install plan.

    The plan is a plain dictionary with version, tag, asset name/URL/size and
    the SHA-256 of the ZIP (or a sidecar asset from which to read it).
    Nothing is downloaded here.
    """
    if not isinstance(release, dict):
        _fail("GitHub release metadata is missing.")
    if release.get("draft") is True:
        _fail("Draft releases cannot be installed.")
    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag or len(tag) > 160 or ".." in tag:
        _fail("Release tag is invalid.")
    version = tag[1:] if tag.startswith("v") else tag
    if not _VERSION.fullmatch(version):
        _fail("Release version is invalid: " + repr(version) + ".")
    expected_name = "ModelPack_" + version + ".zip"
    assets = release.get("assets")
    if not isinstance(assets, list):
        _fail("Release has no asset list.")
    matches = [asset for asset in assets
               if isinstance(asset, dict) and asset.get("name") == expected_name]
    if len(matches) != 1:
        _fail("Release must contain exactly one " + expected_name + " asset.")
    asset = matches[0]
    if asset.get("state", "uploaded") != "uploaded":
        _fail("Release asset is not uploaded.")
    size = asset.get("size")
    if not isinstance(size, int) or size <= 0 or size > MAX_ARCHIVE_BYTES:
        _fail("Release archive size is outside the allowed range.")
    url = asset.get("browser_download_url")
    expected_url = (_GITHUB_DOWNLOAD + quote(tag, safe="") + "/"
                    + quote(expected_name, safe=""))
    if url != expected_url:
        _fail("Release asset URL does not match the pinned repository.")
    _validate_release_url(url)
    digest = _asset_digest(asset)
    sidecar = None
    sidecar_name = expected_name + ".sha256"
    sidecar_assets = [item for item in assets
                      if isinstance(item, dict) and item.get("name") == sidecar_name]
    if len(sidecar_assets) > 1:
        _fail("Release contains more than one SHA-256 sidecar.")
    if sidecar_assets:
        item = sidecar_assets[0]
        sidecar_size = item.get("size")
        if not isinstance(sidecar_size, int) or sidecar_size <= 0 or sidecar_size > 4096:
            _fail("Release SHA-256 sidecar has an invalid size.")
        sidecar_url = item.get("browser_download_url")
        expected_sidecar_url = (_GITHUB_DOWNLOAD + quote(tag, safe="") + "/"
                                + quote(sidecar_name, safe=""))
        if sidecar_url != expected_sidecar_url:
            _fail("Release SHA-256 sidecar URL does not match the pinned repository.")
        _validate_release_url(sidecar_url)
        sidecar = {"url": sidecar_url, "size": sidecar_size,
                   "sha256": _asset_digest(item)}
    if digest is None and sidecar is None:
        _fail("Release has no SHA-256 digest; refusing an unverified update.")
    return {"version": version, "tag": tag, "name": expected_name,
            "url": url, "size": size, "sha256": digest, "sidecar": sidecar}


def _validate_asset_url(url):
    parts = urlsplit(url)
    if parts.hostname and parts.hostname.lower() == "github.com" and \
            unquote(parts.path).startswith(unquote(_GITHUB_PATH)):
        _validate_release_url(url)
    else:
        _validate_redirect_url(url)


def _download_bytes(url, maximum, expected_sha256=None):
    _validate_asset_url(url)
    request = Request(url, headers={"User-Agent": "ModelPack-Maya",
                                    "Accept": "application/octet-stream"})
    try:
        with _open_url(request) as response:
            _validate_redirect_url(response.geturl())
            length = response.headers.get("Content-Length")
            if length is not None and int(length) > maximum:
                _fail("Downloaded response is larger than allowed.")
            data = response.read(maximum + 1)
    except ReleaseValidationError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        _fail("Download failed: " + str(error))
    if len(data) > maximum:
        _fail("Downloaded response is larger than allowed.")
    if expected_sha256 is not None and hashlib.sha256(data).hexdigest() != expected_sha256:
        _fail("Downloaded SHA-256 sidecar does not match its published digest.")
    return data


def _download_plan(plan, directory, progress=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    expected = plan["sha256"]
    if expected is None:
        sidecar = plan["sidecar"]
        data = _download_bytes(sidecar["url"], 4096, sidecar.get("sha256"))
        match = re.match(rb"\s*([0-9a-fA-F]{64})(?:\s|\*|$)", data)
        if match is None:
            _fail("The release SHA-256 sidecar is not readable.")
        expected = match.group(1).decode("ascii").lower()
    target = directory / plan["name"]
    partial = directory / (plan["name"] + ".part")
    digest = hashlib.sha256()
    received = 0
    request = Request(plan["url"], headers={"User-Agent": "ModelPack-Maya",
                                            "Accept": "application/zip"})
    _validate_release_url(plan["url"])
    try:
        with _open_url(request) as response:
            _validate_redirect_url(response.geturl())
            length = response.headers.get("Content-Length")
            if length is not None and int(length) != plan["size"]:
                _fail("Release archive size does not match GitHub metadata.")
            with open(partial, "wb") as stream:
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > plan["size"] or received > MAX_ARCHIVE_BYTES:
                        _fail("Release archive exceeds its published size.")
                    digest.update(chunk)
                    stream.write(chunk)
    except ReleaseValidationError:
        try:
            partial.unlink()
        except OSError:
            pass
        raise
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        try:
            partial.unlink()
        except OSError:
            pass
        _fail("Download failed: " + str(error))
    if received != plan["size"]:
        try:
            partial.unlink()
        except OSError:
            pass
        _fail("Release archive download is incomplete.")
    if digest.hexdigest() != expected:
        try:
            partial.unlink()
        except OSError:
            pass
        _fail("Release archive SHA-256 does not match GitHub metadata.")
    os.replace(partial, target)
    return dict(plan, sha256=expected, path=str(target))




def download_release(plan, directory, progress=None):
    """Download one plan_release() result; safe to call from a QThread worker.

    Verifies the pinned URL, exact byte count and SHA-256 (or its published
    sidecar) and returns a copy of the plan with path and sha256.  This
    function performs no Maya, Qt, scene, or canonical-folder work, so the UI
    may call it off the main thread and then apply the returned path on the
    main thread.
    """
    if not isinstance(plan, dict):
        _fail("Release plan must be a dictionary.")
    required = ("version", "tag", "name", "url", "size", "sha256")
    for key in required:
        if key not in plan:
            _fail("Release plan is missing " + key + ".")
    if not isinstance(plan.get("size"), int) or plan["size"] <= 0:
        _fail("Release plan has an invalid size.")
    _validate_release_url(plan["url"])
    directory = Path(directory)
    if not directory.exists():
        directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        _fail("Download directory is not a folder.")
    return _download_plan(plan, directory, progress)


def _extract_archive(archive, destination):
    """Extract only regular, safe members under one supported package root."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    files = []
    seen = set()
    total = 0
    try:
        with zipfile.ZipFile(archive) as bundle:
            members = bundle.infolist()
            if len(members) > MAX_ENTRIES:
                _fail("Release archive contains too many entries.")
            prefix = None
            for member in members:
                mode = member.external_attr >> 16
                if stat.S_ISLNK(mode):
                    _fail("Release archive contains a symbolic link.")
                if member.flag_bits & 0x1:
                    _fail("Release archive contains an encrypted entry.")
                parts, is_directory = _safe_relative(member.filename, package_prefix=True)
                folder = member.filename.split("/", 1)[0]
                if prefix is not None and folder != prefix:
                    _fail("Release contains multiple package roots.")
                prefix = folder
                if is_directory or member.is_dir():
                    if parts:
                        (destination.joinpath(*parts)).mkdir(parents=True, exist_ok=True)
                    continue
                if stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                    _fail("Release archive contains a non-regular file.")
                if not parts:
                    _fail("Release archive contains an empty file path.")
                relative = "/".join(parts)
                key = relative.casefold()
                if key in seen:
                    _fail("Release archive contains duplicate paths: " + relative + ".")
                seen.add(key)
                if member.file_size > MAX_ENTRY_BYTES:
                    _fail("Release member is too large: " + relative + ".")
                if member.compress_size > MAX_ENTRY_BYTES:
                    _fail("Compressed release member is too large: " + relative + ".")
                total += member.file_size
                if total > MAX_UNCOMPRESSED_BYTES:
                    _fail("Release archive expands beyond the allowed size.")
                output = destination.joinpath(*parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(member) as source, open(output, "xb") as stream:
                    written = 0
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        written += len(chunk)
                        if written > member.file_size:
                            _fail("Release member is larger than declared: " + relative + ".")
                        stream.write(chunk)
                    if written != member.file_size:
                        _fail("Release member is truncated: " + relative + ".")
                files.append(relative)
    except zipfile.BadZipFile as error:
        _fail("Release archive is not a valid ZIP: " + str(error))
    except ReleaseValidationError:
        raise
    except (OSError, RuntimeError) as error:
        _fail("Could not extract the release archive: " + str(error))
    if not files:
        _fail("Release archive contains no files.")
    return files


def _read_manifest(package):
    path = Path(package) / "package_manifest.json"
    if not path.is_file():
        _fail("Release archive has no package_manifest.json.")
    if path.stat().st_size > MAX_MANIFEST_BYTES:
        _fail("Release manifest is too large.")
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        _fail("Release manifest is not valid JSON: " + str(error))
    if not isinstance(info, dict):
        _fail("Release manifest is not an object.")
    version = info.get("version")
    if not isinstance(version, str) or not version:
        _fail("Release manifest has no version.")
    entries = info.get("files")
    if not isinstance(entries, dict) or not entries:
        _fail("Release manifest has no file hashes.")
    if len(entries) > MAX_ENTRIES:
        _fail("Release manifest lists too many files.")
    checked = {}
    seen = set()
    for name, expected in entries.items():
        parts, _ = _safe_relative(name, package_prefix=False)
        relative = "/".join(parts)
        if relative == "package_manifest.json":
            _fail("Release manifest must not hash itself.")
        key = relative.casefold()
        if key in seen:
            _fail("Release manifest contains duplicate paths: " + relative + ".")
        seen.add(key)
        if not isinstance(expected, str) or not _SHA256.fullmatch(expected.lower()):
            _fail("Release manifest hash is invalid for " + relative + ".")
        member = Path(package).joinpath(*parts)
        if not member.is_file() or member.is_symlink():
            _fail("Release manifest file is missing: " + relative + ".")
        if _sha256_file(member) != expected.lower():
            _fail("Release file does not match its manifest hash: " + relative + ".")
        checked[relative] = expected.lower()
    return {"version": version, "files": checked}


def _installed_members(package):
    package = Path(package)
    found = []
    for directory, directories, files in os.walk(package, followlinks=False):
        current = Path(directory)
        for name in directories:
            if (current / name).is_symlink():
                _fail("Release extraction contains a symbolic link.")
        for name in files:
            path = current / name
            if path.is_symlink():
                _fail("Release extraction contains a symbolic link.")
            found.append(path.relative_to(package).as_posix())
    return sorted(found)


def _verify_installed_members(installed, manifest):
    """Reject any archive member that is neither listed nor a known vendor extra."""
    listed = manifest["files"]
    unlisted = [relative for relative in installed
                if relative != "package_manifest.json"
                and relative not in listed
                and relative not in _UNLISTED_ALLOWED]
    if unlisted:
        shown = ", ".join(unlisted[:5])
        if len(unlisted) > 5:
            shown += " (+%d more)" % (len(unlisted) - 5)
        _fail("Release archive contains files that are not in its manifest: "
              + shown + ".")


def _current_manifest(root):
    path = Path(root) / "package_manifest.json"
    if not path.is_file():
        _fail("Canonical folder has no package_manifest.json: " + str(root) + ".")
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        _fail("Canonical package manifest is not valid JSON: " + str(error))
    if not isinstance(info, dict):
        _fail("Canonical package manifest is not an object.")
    return info


def _target_path(root, relative):
    parts = relative.split("/")
    current = root
    for part in parts[:-1]:
        current = current / part
        if current.is_symlink():
            _fail("Canonical folder contains a symbolic link: " + str(current) + ".")
        if current.exists() and not current.is_dir():
            _fail("A release path collides with a file: " + str(current) + ".")
    target = current / parts[-1]
    if target.is_symlink():
        _fail("Canonical target is a symbolic link: " + str(target) + ".")
    if target.exists() and target.is_dir():
        _fail("A release path collides with a directory: " + str(target) + ".")
    parent = target.parent.resolve()
    if parent != root and root not in parent.parents:
        _fail("Release target escapes the canonical folder: " + relative + ".")
    if target.exists():
        resolved = target.resolve()
        if resolved != root and root not in resolved.parents:
            _fail("Release target escapes the canonical folder: " + relative + ".")
    return target


def _same_file(left, right):
    try:
        if left.stat().st_size != right.stat().st_size:
            return False
        return _sha256_file(left) == _sha256_file(right)
    except OSError:
        return False


def _changed_members(package, root, members):
    changed = []
    for relative in members:
        source = Path(package).joinpath(*relative.split("/"))
        target = _target_path(root, relative)
        if target.exists() and _same_file(source, target):
            continue
        changed.append(relative)
    return changed


def _ensure_parent(root, target, created):
    current = root
    for part in target.relative_to(root).parts[:-1]:
        current = current / part
        if current.exists():
            if current.is_symlink() or not current.is_dir():
                _fail("Cannot create release folder: " + str(current) + ".")
        else:
            current.mkdir()
            created.append(current)


def _replace_file(source, target):
    os.replace(str(source), str(target))


def _restore_action(action, relative, target, backup, *, journal=None,
                   staging=None):
    """Restore one action, idempotently, using recorded digests.

    A crash can happen after the original bytes are back in place but before
    the action status is journaled.  The original SHA-256 recorded before the
    swap proves that case, so a retry finishes instead of declaring the backup
    lost.  Bytes that match neither the original nor the installed release are
    ambiguous and fail closed instead of being guessed at.
    """
    try:
        kind = action.get("kind")
        if kind == "replaced":
            if backup is not None and backup.is_symlink():
                return "journal backup is a symbolic link"
            if backup is not None and backup.is_file():
                original = action.get("original_sha256")
                if original and _sha256_file(backup) != original:
                    return ("backup bytes do not match the recorded original; "
                            "refusing to restore them")
                if target.exists() or target.is_symlink():
                    if target.is_symlink() or not target.is_file():
                        return "canonical target is not a regular file"
                    target.unlink()
                _replace_file(backup, target)
            elif backup is not None and backup.exists():
                return "journal backup is not a regular file"
            elif not target.exists() and not target.is_symlink():
                return "original and backup are both missing"
            else:
                original = action.get("original_sha256")
                if not original:
                    return ("backup is missing after the swap and no original "
                            "digest was recorded; the original file cannot be "
                            "verified")
                if target.is_symlink() or not target.is_file():
                    return ("backup is missing and the target is not a regular "
                            "file; refusing to guess")
                actual = _sha256_file(target)
                if actual != original:
                    installed = action.get("installed_sha256")
                    if installed and actual == installed:
                        return ("backup is missing after the swap and the target "
                                "still contains the new release")
                    return ("backup is missing and target bytes match neither "
                            "the recorded original nor the installed release; "
                            "refusing to guess")
                # Already restored by the crashed process: finish idempotently.
        elif kind == "created":
            if target.exists() or target.is_symlink():
                if target.is_symlink() or not target.is_file():
                    return "created target is not a regular file"
                installed = action.get("installed_sha256")
                if not installed:
                    return ("created file digest was not recorded; refusing to "
                            "delete unverified bytes")
                if _sha256_file(target) != installed:
                    return ("created file bytes changed after the install; "
                            "refusing to delete them")
                target.unlink()
        else:
            return "unknown rollback action"
    except OSError as error:
        return str(error)
    action["status"] = "restored"
    if journal is not None and staging is not None:
        # Digest-based idempotence makes this journal write an optimization,
        # not a correctness requirement.  A crash before it is still safe.
        try:
            _write_journal(staging, journal)
        except OSError:
            pass
    return None


def _rollback(actions, created, staging=None, journal=None):
    """Restore actions recorded in the in-memory/on-disk journal."""
    errors = []
    for action in reversed(actions):
        if not isinstance(action, dict):
            errors.append("invalid rollback action")
            continue
        relative = str(action.get("relative") or "")
        target = Path(action.get("target") or "")
        backup = Path(action.get("backup") or "") if action.get("backup") else None
        error = _restore_action(action, relative, target, backup,
                                journal=journal, staging=staging)
        if error:
            errors.append(relative + ": " + error)
    for directory in reversed(created):
        try:
            directory.rmdir()
        except OSError:
            pass
    return errors


def _commit_order(members):
    """Install the new bootstrap files first and the manifest last.

    A crash after a bootstrap file is swapped leaves a loader/installer that
    can repair the rest at the next Maya startup.  The manifest is last so it
    never advertises a release whose files are not all in place.
    """
    remaining = [item for item in members if item != "package_manifest.json"]
    first = [item for item in _BOOTSTRAP_FIRST if item in remaining]
    rest = [item for item in remaining if item not in _BOOTSTRAP_FIRST]
    return first + rest + ["package_manifest.json"]


def _obsolete_modules(root, members):
    current = {name.casefold() for name in members}
    old = _current_manifest(root).get("files", {})
    if not isinstance(old, dict):
        return {}
    obsolete = {}
    for name, digest in old.items():
        key = name.casefold()
        if (key in current or key.startswith("vendor/") or
                not key.endswith((".py", ".mll", ".bundle", ".so", ".pyd"))):
            continue
        _safe_relative(name, package_prefix=False)
        path = _target_path(root, name)
        if path.is_file() and _sha256_file(path) == digest:
            obsolete[name] = digest
    return obsolete


def _commit(package, root, members, staging, journal):
    backup_root = Path(staging) / "backup"
    actions = journal["actions"]
    created = []
    changed = []
    unchanged = []
    ordered = _commit_order(members)
    try:
        journal["phase"] = "committing"
        _write_journal(staging, journal)
        reason = busy_reason()
        if reason:
            raise ReleaseBusy(reason)
        # An older session cannot cooperate with our lock.  Refuse before the
        # first canonical byte changes instead of letting two Maya processes
        # load/rewrite the same package concurrently.
        maya_reason = _other_maya_reason(defer_live=True)
        if maya_reason:
            raise ReleaseBusy(maya_reason)
        # Journal retirements as replacements with no new file. The same
        # backup recovery works across crashes and failed live reloads.
        for relative, digest in journal.get("obsolete", {}).items():
            target = _target_path(root, relative)
            if _sha256_file(target) != digest:
                _fail("Obsolete module changed during installation: " + relative)
            backup = backup_root / relative
            backup.parent.mkdir(parents=True, exist_ok=True)
            action = dict(kind="replaced", relative=relative, target=str(target),
                          backup=str(backup), original_sha256=digest,
                          installed_sha256=None, status="pending")
            actions.append(action)
            _write_journal(staging, journal)
            _replace_file(target, backup)
            action["status"] = "done"
            _write_journal(staging, journal)
            changed.append(relative)
        for relative in ordered:
            source = Path(package).joinpath(*relative.split("/"))
            target = _target_path(root, relative)
            before_dirs = len(created)
            _ensure_parent(root, target, created)
            if len(created) > before_dirs:
                for directory in created[before_dirs:]:
                    journal["created_dirs"].append(
                        directory.relative_to(root).as_posix())
                _write_journal(staging, journal)
            if target.exists() and _same_file(source, target):
                unchanged.append(relative)
                continue
            installed_digest = _sha256_file(source)
            if target.exists():
                backup = backup_root.joinpath(*relative.split("/"))
                backup.parent.mkdir(parents=True, exist_ok=True)
                action = {"kind": "replaced", "relative": relative,
                          "target": str(target), "backup": str(backup),
                          "original_sha256": _sha256_file(target),
                          "installed_sha256": installed_digest,
                          "status": "pending"}
                actions.append(action)
                _write_journal(staging, journal)
                _replace_file(target, backup)
                _replace_file(source, target)
                action["status"] = "done"
                _write_journal(staging, journal)
            else:
                action = {"kind": "created", "relative": relative,
                          "target": str(target), "backup": None,
                          "original_sha256": None,
                          "installed_sha256": installed_digest,
                          "status": "pending"}
                actions.append(action)
                _write_journal(staging, journal)
                _replace_file(source, target)
                action["status"] = "done"
                _write_journal(staging, journal)
            changed.append(relative)
        journal["phase"] = "committed"
        _write_journal(staging, journal)
    except (ReleaseBusy, ReleaseRestartRequired):
        raise
    except Exception as error:
        rollback_errors = _rollback(actions, created,
                                    staging=staging, journal=journal)
        if rollback_errors:
            journal["phase"] = "rollback-failed"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
            raise ReleaseRollbackError(
                "Installing the release failed (" + str(error)
                + ") and rollback was incomplete: " + "; ".join(rollback_errors)
                + ". Backups were kept in " + str(staging) + ".",
                staging,
            ) from error
        journal["phase"] = "rolled-back"
        try:
            _write_journal(staging, journal)
        except OSError:
            pass
        raise ReleaseValidationError(
            "Installing the release failed and all changed files were restored: "
            + str(error) + "."
        ) from error
    return changed, unchanged


def apply_archive(archive, root=ROOT, *, expected_sha256, expected_version=None,
                  reload_ui=True, progress=None, _exit_baseline=None):
    """Install a downloaded release ZIP into the canonical folder.

    Must run on Maya's Qt main thread.  The archive is re-hashed before any
    canonical file is touched; files are staged beside the canonical folder
    and journaled so a crash can restore them.  When reload_ui is true the
    toolbox is reloaded through launch_model_pack.launch() only after an
    immediate idle check.  A failed reload restores the previous files and
    raises ReleaseInstalledError; if that rollback is incomplete it raises
    ReleaseRollbackError and keeps the staging backups.
    """
    archive = Path(archive)
    root = _guard_root(root)
    if not archive.is_file():
        _fail("Release archive does not exist.")
    if not isinstance(expected_sha256, str) or not _SHA256.fullmatch(expected_sha256.lower()):
        _fail("A published SHA-256 is required before installing.")
    expected_sha256 = expected_sha256.lower()
    _notify(progress, "validating", "Checking archive SHA-256")
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        _fail("Release archive is larger than allowed.")
    if _sha256_file(archive) != expected_sha256:
        _fail("Release archive SHA-256 does not match the published digest.")

    reason = busy_reason()
    if reason:
        raise ReleaseBusy(reason)
    lock = _acquire_install_lock(root)
    staging = None
    journal = None
    preserve_staging = False
    try:
        _recover_before_install(root)
        if _exit_baseline is not None and _sha256_file(root / "package_manifest.json") != _exit_baseline:
            _fail("Пока Maya закрывалась, версия Model Pack изменилась. Повторите проверку.")
        _current_manifest(root)
        try:
            staging = Path(tempfile.mkdtemp(
                prefix=_STAGING_PREFIX, dir=str(root.parent)))
        except OSError as error:
            _fail("Cannot create a staging folder next to the canonical folder: "
                  + str(error))
        journal = _new_journal(root, staging)
        _write_journal(staging, journal)
        package = staging / "package"
        package.mkdir()
        members = _extract_archive(archive, package)
        manifest = _read_manifest(package)
        journal["manifest_sha256"] = _sha256_file(
            package / "package_manifest.json")
        journal["manifest_version"] = manifest["version"]
        _write_journal(staging, journal)
        if expected_version is not None and manifest["version"] != expected_version:
            _fail("Release manifest version " + repr(manifest["version"])
                  + " does not match release " + repr(expected_version) + ".")
        installed = _installed_members(package)
        if "package_manifest.json" not in installed:
            _fail("Release archive has no package_manifest.json.")
        _verify_installed_members(installed, manifest)
        changed_members = _changed_members(package, root, installed)
        journal["obsolete"] = _obsolete_modules(root, installed)
        changed_members.extend(journal["obsolete"])
        native_conflicts = _native_plugin_conflicts(changed_members, root)
        sensitive_conflicts = _reload_sensitive_conflicts(changed_members)
        conflicts = native_conflicts + sensitive_conflicts
        if _exit_baseline is not None and __name__ == "__main__" and sys.flags.isolated and not _other_maya_reason():
            conflicts = [item for item in conflicts if item.get("kind") != "bridge"]
        if conflicts:
            labels = []
            for item in conflicts:
                labels.append(str(item.get("plugin") or item.get("relative"))
                              + " (" + str(item.get("relative")) + ")")
            raise ReleaseRestartRequired(
                "Cannot install this release while the loaded native Maya plugin(s) "
                "or restart-sensitive file(s) " + "; ".join(labels)
                + " would be replaced. Maya cannot unload a live native plugin, "
                "its undo-retained nodes, or guarantee that a reloaded bridge or "
                "node registration takes effect. Restart Maya, then install again. "
                "No files were changed.",
                conflicts,
            )
        reason = busy_reason()
        if reason:
            raise ReleaseBusy(reason)
        _notify(progress, "installing", manifest["version"])
        changed, unchanged = _commit(package, root, installed, staging, journal)
        result = {"ok": True, "version": manifest["version"], "root": str(root),
                  "updated": changed, "unchanged": len(unchanged),
                  "reload": "skipped"}
        result["bridge_status"] = _record_bridge_status(
            root, "installing", version=manifest["version"])
        # Journal the intent before touching request.json: a crash between the
        # intent and the rename (or between the rename and the next journal
        # write) is then recoverable from either state.
        intent = _plan_bridge_request(root)
        journal["bridge_request"] = intent
        try:
            _write_journal(staging, journal)
        except OSError as error:
            raise ReleaseError(
                "Cannot journal the bridge request state before archiving it: "
                + str(error)) from error
        try:
            result["bridge_request"] = _reconcile_bridge_request(root, intent)
        except Exception as error:
            result["bridge_request"] = {"state": "error", "error": str(error)}
        journal["bridge_request"] = result["bridge_request"]
        try:
            _write_journal(staging, journal)
        except OSError:
            pass
        if reload_ui:
            reason = busy_reason()
            if reason:
                result["reload"] = "deferred"
                result["reload_reason"] = str(reason)
                journal["phase"] = "complete"
                try:
                    _write_journal(staging, journal)
                except OSError:
                    pass
                result["bridge_status"] = _record_bridge_status(
                    root, "deferred", version=manifest["version"],
                    reason=str(reason))
                _notify(progress, "done", result)
                return result
            _notify(progress, "reloading", manifest["version"])
            journal["phase"] = "reloading"
            _write_journal(staging, journal)
            try:
                result["reload"] = reload_runtime(root)
            except Exception as error:
                created = [root / relative for relative in journal.get("created_dirs", [])]
                rollback_errors = _rollback(journal["actions"], created,
                                            staging=staging, journal=journal)
                if rollback_errors:
                    journal["phase"] = "rollback-failed"
                    try:
                        _write_journal(staging, journal)
                    except OSError:
                        pass
                    result["bridge_request"] = _restore_bridge_request(
                        result.get("bridge_request"), root)
                    result["ok"] = False
                    result["reload"] = "failed"
                    result["reload_error"] = str(error)
                    _record_bridge_status(root, "rollback-failed",
                                          version=manifest["version"],
                                          error=str(error))
                    raise ReleaseRollbackError(
                        "Model Pack " + manifest["version"]
                        + " was installed but the live reload failed: " + str(error)
                        + ". Restoring the previous files also failed: "
                        + "; ".join(rollback_errors)
                        + ". Backups were kept in " + str(staging) + ".",
                        staging,
                    ) from error
                journal["phase"] = "rolled-back"
                try:
                    _write_journal(staging, journal)
                except OSError:
                    pass
                result["ok"] = False
                result["reload"] = "failed"
                result["reload_error"] = str(error)
                result["rolled_back"] = True
                result["bridge_request"] = _restore_bridge_request(
                    result.get("bridge_request"), root)
                _record_bridge_status(root, "rolled-back",
                                      version=manifest["version"],
                                      error=str(error))
                raise ReleaseInstalledError(
                    "Model Pack " + manifest["version"]
                    + " was installed but the live reload failed: " + str(error)
                    + ". The previous files were restored; reopen the Model Pack "
                    "toolbox after resolving the reload error.",
                    result,
                ) from error
            journal["phase"] = "complete"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
            result["bridge_status"] = _record_bridge_status(
                root, "reloaded", version=manifest["version"],
                reload=result["reload"])
        else:
            journal["phase"] = "complete"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
            result["bridge_status"] = _record_bridge_status(
                root, "installed", version=manifest["version"], reload="skipped")
        _notify(progress, "done", result)
        return result
    except ReleaseInstalledError:
        raise
    except ReleaseRollbackError:
        preserve_staging = True
        raise
    except ReleaseBusy:
        raise
    except Exception as error:
        if journal is not None and journal.get("phase") in ("committed", "reloading"):
            created = [root / relative for relative in journal.get("created_dirs", [])]
            rollback_errors = _rollback(journal["actions"], created,
                                        staging=staging, journal=journal)
            if rollback_errors:
                journal["phase"] = "rollback-failed"
                try:
                    _write_journal(staging, journal)
                except OSError:
                    pass
                preserve_staging = True
                raise ReleaseRollbackError(
                    "Installing the release failed (" + str(error)
                    + ") and rollback was incomplete: " + "; ".join(rollback_errors)
                    + ". Backups were kept in " + str(staging) + ".",
                    staging,
                ) from error
            journal["bridge_request"] = _restore_bridge_request(
                journal.get("bridge_request"), root)
            journal["phase"] = "rolled-back"
            try:
                _write_journal(staging, journal)
            except OSError:
                pass
        raise
    finally:
        try:
            _release_install_lock(lock)
        except Exception:
            pass
        if staging is not None and not preserve_staging:
            shutil.rmtree(staging, ignore_errors=True)


def busy_reason():
    """Return an idle-blocking reason, or None only when idleness is proven.

    In interactive Maya an unavailable or broken bridge is busy (fail closed),
    because a release install must never interrupt an active tool.
    """
    return _idle_reason()


_PACKAGES = ("model_pack_bevel", "model_pack_draft", "model_pack_selection",
             "model_pack_linear_shift", "slide_for_maya")


def _rebase_source(root):
    location = str(root)
    if location in sys.path:
        sys.path.remove(location)
    sys.path.insert(0, location)
    for name in _PACKAGES:
        package = sys.modules.get(name)
        if package is not None:
            package.__path__ = [str(Path(root) / name)]
            if getattr(package, "__spec__", None) is not None:
                package.__spec__.submodule_search_locations = package.__path__
    importlib.invalidate_caches()


def reload_runtime(root=ROOT):
    """Reload the open Model Pack toolbox without clearing the scene.

    Returns "reloaded", or "deferred" in batch/headless Maya.  The actual
    reload is the existing `launch_model_pack.launch()` path, which finishes
    live histories first, preserves scene geometry and selection, and never
    flushes undo.
    """
    from maya import cmds
    from PySide6 import QtWidgets
    if cmds.about(batch=True) or QtWidgets.QApplication.instance() is None:
        return "deferred"
    root = Path(root).resolve()
    if root.name not in PACKAGE_NAMES:
        raise ReleaseValidationError("Refusing to reload from " + str(root) + ".")
    _rebase_source(root)
    launcher = importlib.import_module("launch_model_pack")
    importlib.reload(launcher).launch()
    return "reloaded"


def install_release(release, root=ROOT, *, reload_ui=True, progress=None):
    """Download, verify, install and reload one GitHub release.

    Call on Maya's main thread.  The release dialog should be closed before
    this call because the reload closes and rebuilds the toolbox.  On success
    returns the `apply_archive` result plus version, tag and URL.  Raises
    ReleaseBusy before touching anything when a tool is active, and
    ReleaseError for every validation, download or install failure.
    """
    plan = plan_release(release)
    _notify(progress, "checking", plan["version"])
    reason = busy_reason()
    if reason:
        raise ReleaseBusy(reason)
    with tempfile.TemporaryDirectory(prefix="modelpack-download-") as directory:
        _notify(progress, "downloading", plan["name"])
        downloaded = download_release(plan, directory, progress)
        reason = busy_reason()
        if reason:
            raise ReleaseBusy(reason)
        result = apply_archive(
            downloaded["path"], root,
            expected_sha256=downloaded["sha256"],
            expected_version=plan["version"],
            reload_ui=reload_ui,
            progress=progress,
        )
    result.update(version=plan["version"], tag=plan["tag"], url=plan["url"])
    return result


def _exit_status(root):
    return root.parent / _STATE_DIR / (root.name + "-after-exit.json")


def exit_status(root=ROOT):
    path = _exit_status(Path(root).resolve())
    try:
        job = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if job.get("state") == "waiting" and not _pid_alive(job.get("pid")):
        job.update(state="failed", error="Установщик был прерван. Повторите обновление.")
    return job


def schedule_exit_install(archive, root, digest, version):
    """Keep the verified download beyond the dialog's temporary directory."""
    import subprocess
    root = _guard_root(root)
    exe = Path(sys.executable).with_name("mayapy.exe" if os.name == "nt" else "mayapy")
    if not exe.is_file():
        _fail("Не найден mayapy рядом с Maya.")
    lock = _acquire_install_lock(root)
    try:
        if exit_status(root).get("state") == "waiting":
            raise ReleaseBusy("Обновление уже ожидает закрытия Maya.")
        status = _exit_status(root)
        status.parent.mkdir(exist_ok=True)
        if status.parent.is_symlink():
            _fail("Invalid update state directory.")
        folder = Path(tempfile.mkdtemp(prefix="exit-", dir=str(status.parent)))
        try:
            saved = folder / "release.zip"
            shutil.copyfile(archive, saved)
            if _sha256_file(saved) != digest:
                _fail("Archive checksum mismatch.")
            baseline = _sha256_file(root / "package_manifest.json")
            args = [str(exe), "-I", "-S", str(Path(__file__).resolve()), "--after-exit",
                    str(root), str(saved), digest, version, baseline, str(os.getpid())]
            options = ({"creationflags": subprocess.CREATE_NO_WINDOW}
                       if os.name == "nt" else {"start_new_session": True})
            process = subprocess.Popen(args, cwd=str(folder.parent), stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options)
            # Detect a missing Python runtime or failed import before confirming.
            for _ in range(100):
                if (folder / "ready").exists():
                    break
                if process.poll() is not None:
                    _fail("Не удалось запустить фоновый установщик mayapy.")
                time.sleep(.025)
            else:
                _fail("Фоновый установщик не подтвердил запуск.")
            job = dict(state="waiting", version=version, pid=process.pid, folder=folder.name)
            _write_json_atomic(status, job)
            return job
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
    finally:
        _release_install_lock(lock)


def _after_exit(root, saved, digest, version, baseline, owner):
    root, saved = Path(root), Path(saved)
    status = _exit_status(root)
    if saved.parent.parent != status.parent or not saved.parent.name.startswith("exit-"):
        _fail("Invalid deferred archive location.")
    (saved.parent / "ready").touch()
    # The parent publishes ownership only after the worker starts.
    for _ in range(100):
        job = exit_status(root)
        if job.get("pid") == os.getpid() and job.get("folder") == saved.parent.name:
            break
        time.sleep(.1)
    else:
        return
    try:
        while _pid_alive(owner):
            time.sleep(.4)
        while _other_maya_processes():
            time.sleep(1)
        if exit_status(root) != job:
            return
        apply_archive(saved, root, expected_sha256=digest, expected_version=version,
                      reload_ui=False, _exit_baseline=baseline)
        job.update(state="installed")
    except Exception as error:
        job.update(state="failed", error=str(error))
    finally:
        try:
            saved.unlink(missing_ok=True)
            (saved.parent / "ready").unlink(missing_ok=True)
            saved.parent.rmdir()
        except OSError:
            pass
    _write_json_atomic(status, job)


if __name__ == "__main__" and sys.argv[1:2] == ["--after-exit"]:
    _after_exit(*sys.argv[2:])
