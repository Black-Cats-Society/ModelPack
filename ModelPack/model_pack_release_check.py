"""Offer a public ModelPack release and install it after explicit confirmation.

The GitHub check and the release offer stay non-modal. Installation uses the
release installer's public API: only the verified archive download runs on a
worker QThread; staging, file replacement and the live toolbox reload stay on
Maya's Qt main thread. The offer, confirmation and download progress are all
closed before the installer's idle check, because the update bridge treats
modal dialogs and focused text editors as active user work.

Restart-sensitive releases are applied by an isolated worker after Maya exits.
"""

import importlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

from maya import cmds
from PySide6 import QtCore, QtGui, QtNetwork, QtWidgets
from shiboken6 import isValid


_FEED = "https://raw.githubusercontent.com/Black-Cats-Society/ModelPack/modelpack-update-feed/latest.json"
_RELEASE_PAGE = "https://github.com/Black-Cats-Society/ModelPack/releases/tag/"
_SEEN_PREF = "ModelPack_OfferedReleaseTags"
_MAX_RESPONSE = 1024 * 1024
_TIMEOUT_MS = 8000
_JOBS_ATTR = "_model_pack_release_install_jobs"
_INSTALLER_NAME = "model_pack_release_install"
_INSTALLER_STAMP_ATTR = "_model_pack_release_installer_source_stamp"
_MESSAGES = set()

_BUSY_REASONS = {
    "playback": "воспроизведение анимации",
    "mouse gesture": "нажата кнопка мыши",
    "dialog": "открыт диалог",
    "text editing": "идёт ввод текста",
    "Fast Draft drawing": "рисование Fast Draft",
}
_STAGE_LABELS = {
    "checking": "Проверка обновления…",
    "downloading": "Скачивание архива…",
    "validating": "Проверка SHA-256…",
    "installing": "Установка файлов…",
    "reloading": "Перезагрузка панели…",
    "done": "Готово",
}


def _busy_description(reason):
    text = str(reason or "Maya занята")
    return _BUSY_REASONS.get(text, text)


def _superseded_release(tag, root=None):
    """Return the installed version when this tag would reinstall or downgrade it."""
    manifest = (Path(root) if root is not None else Path(__file__).resolve().parent)
    try:
        installed = json.loads((manifest / "package_manifest.json").read_text(
            encoding="utf-8"))["version"]
    except (OSError, ValueError, TypeError, KeyError):
        return None
    if not isinstance(installed, str):
        return None
    candidate = tag.removeprefix("v")
    if candidate == installed.removeprefix("v"):
        return installed
    pattern = r"v?(\d{1,9})\.(\d{1,9})\.(\d{1,9})(?:[-+].+)?"
    local = re.fullmatch(pattern, installed)
    remote = re.fullmatch(pattern, tag)
    if local and remote and tuple(map(int, remote.groups())) < tuple(map(int, local.groups())):
        return installed
    return None


def _show_current_version(version):
    _show_result("Check for Updates", f"Установлен Model Pack {version}. "
                 "Более свежий релиз недоступен.",
                 icon=QtWidgets.QMessageBox.Icon.Information)


def _job_registry():
    """Return the install-job set stored on QApplication.

    The toolbox reload re-executes this module, so a module-level set would
    forget (and possibly garbage-collect) a download thread that is still
    running. The QApplication instance survives the reload.
    """
    app = QtWidgets.QApplication.instance()
    if app is None:
        return None
    jobs = getattr(app, _JOBS_ATTR, None)
    if jobs is None:
        jobs = set()
        setattr(app, _JOBS_ATTR, jobs)
    return jobs


def _install_running():
    return bool(_job_registry())


class _InstallerModuleError(RuntimeError):
    """The current installer module cannot be used safely."""


def _module_source(module):
    """Return (path, mtime_ns, size) for a module source, or None."""
    path = getattr(module, "__file__", None)
    if not path:
        return None
    try:
        stat = os.stat(path)
    except OSError:
        return None
    return (os.path.normcase(os.path.realpath(path)),
            stat.st_mtime_ns, stat.st_size)


def _reload_installer_module(module):
    """Reload one installer module; kept separate so tests can observe it."""
    return importlib.reload(module)


def _installer_module():
    """Return the public installer module, refreshing stale source.

    The toolbox reload list refreshes this checker but not the installer
    module.  After an update replaces model_pack_release_install.py, the
    old module would otherwise keep serving plan/apply requests until Maya
    restarts.  Remember the source stamp on QApplication (which survives
    module reloads) and reload only when the file changed.
    """
    try:
        module = sys.modules.get(_INSTALLER_NAME)
        if module is None:
            module = importlib.import_module(_INSTALLER_NAME)
            _remember_installer_source(module)
            return module
        current = _module_source(module)
        if current is None:
            raise _InstallerModuleError(
                "Не удалось проверить файл модуля установки обновлений.")
        if getattr(module, "_HELD_LOCK", None) is not None:
            raise _InstallerModuleError(
                "Модуль установки обновлений уже выполняет установку или "
                "удерживает её блокировку. Дождитесь завершения; если установка "
                "не идёт, перезапустите Maya и повторите.")
        app = QtWidgets.QApplication.instance()
        previous = (getattr(app, _INSTALLER_STAMP_ATTR, None)
                    if app is not None else None)
        if previous is not None and current != previous:
            module = _reload_installer_module(module)
        _remember_installer_source(module)
        return module
    except _InstallerModuleError:
        raise
    except Exception as error:
        raise _InstallerModuleError(str(error)) from error


def _remember_installer_source(module):
    app = QtWidgets.QApplication.instance()
    source = _module_source(module)
    if app is not None and source is not None:
        setattr(app, _INSTALLER_STAMP_ATTR, source)


def _fresh_installer_for_ui():
    """Test seam: give tests one place to intercept module loading."""
    return _installer_module()


def _maya_main_window():
    try:
        from maya import OpenMayaUI
        from shiboken6 import wrapInstance
        pointer = int(OpenMayaUI.MQtUtil.mainWindow())
    except Exception:
        return None
    if not pointer:
        return None
    try:
        return wrapInstance(pointer, QtWidgets.QWidget)
    except Exception:
        return None


def _drop_stale_focus():
    """Clear focus held by a just-closed dialog before the idle check.

    A hidden QPlainTextEdit would otherwise make the update bridge report
    "text editing" and postpone the install for no real reason.
    """
    app = QtWidgets.QApplication.instance()
    if app is None:
        return
    widget = app.focusWidget()
    if widget is None or not isValid(widget):
        return
    window = widget.window()
    if window is None or not isValid(window):
        widget.clearFocus()
        return
    if isinstance(window, QtWidgets.QDialog) and not window.isVisible():
        widget.clearFocus()


def _show_result(title, text, *, detail=None, icon=QtWidgets.QMessageBox.Icon.Warning):
    """Show a non-modal result dialog that survives the toolbox reload."""
    if QtWidgets.QApplication.instance() is None:
        return None
    box = QtWidgets.QMessageBox(_maya_main_window())
    box.setWindowTitle(title)
    box.setIcon(icon)
    box.setTextFormat(QtCore.Qt.TextFormat.PlainText)
    box.setText(text)
    box.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Close)
    box.button(QtWidgets.QMessageBox.StandardButton.Close).setText("Close")
    if detail:
        box.setDetailedText(str(detail))
    box.setWindowModality(QtCore.Qt.WindowModality.NonModal)
    box.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
    _MESSAGES.add(box)
    box.finished.connect(lambda *_: _MESSAGES.discard(box))
    box.show()
    return box


class _ProgressDialog(QtWidgets.QDialog):
    """Indeterminate download progress; it cannot be dismissed or cancelled."""

    def __init__(self, parent, version):
        super().__init__(parent)
        self.setObjectName("modelPackInstallProgress")
        self.setWindowTitle("Installing Model Pack")
        self.setWindowModality(QtCore.Qt.WindowModality.NonModal)
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowType.WindowCloseButtonHint)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        self._dismissed = False
        layout = QtWidgets.QVBoxLayout(self)
        self._label = QtWidgets.QLabel(f"Скачивание Model Pack {version}…", self)
        self._label.setWordWrap(True)
        layout.addWidget(self._label)
        bar = QtWidgets.QProgressBar(self)
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        layout.addWidget(bar)
        note = QtWidgets.QLabel("Загрузка идёт в фоне; Maya остаётся отзывчивой.", self)
        note.setWordWrap(True)
        layout.addWidget(note)
        self.setFixedWidth(380)

    def set_stage(self, text):
        self._label.setText(text)

    def dismiss(self):
        self._dismissed = True
        self.close()

    def reject(self):
        if self._dismissed:
            super().reject()

    def closeEvent(self, event):
        if self._dismissed:
            event.accept()
        else:
            event.ignore()


class _DownloadWorker(QtCore.QObject):
    """Download one verified release archive; never touches Maya or widgets."""

    succeeded = QtCore.Signal(object)
    failed = QtCore.Signal(str)
    progress = QtCore.Signal(str, str)

    def __init__(self, installer, plan, directory):
        super().__init__()
        self._installer = installer
        self._plan = plan
        self._directory = directory

    def _report(self, stage, detail=None):
        self.progress.emit(str(stage), "" if detail is None else str(detail))

    @QtCore.Slot()
    def run(self):
        try:
            result = self._installer.download_release(
                self._plan, self._directory, self._report)
        except Exception as error:
            message = str(error).strip() or error.__class__.__name__
            self.failed.emit(message)
            return
        if (not isinstance(result, dict) or not result.get("path")
                or not result.get("sha256")):
            self.failed.emit("The release installer returned an invalid download result.")
            return
        self.succeeded.emit(result)


class _InstallJob(QtCore.QObject):
    """Own one download thread and finish the install on the main thread."""

    finished = QtCore.Signal(object)

    def __init__(self, installer, plan, root, window):
        super().__init__()
        self._installer = installer
        self._plan = dict(plan)
        self._root = str(root)
        self._window = window
        self._directory = None
        self._thread = None
        self._worker = None
        self._progress = None
        self._outcome = None
        self._stopped = False
        self._released = False
        self.dialog = None

    def start(self):
        try:
            self._directory = tempfile.mkdtemp(prefix="modelpack-release-")
        except OSError as error:
            self._finish("failed", "Обновление не установлено",
                         "Не удалось создать временную папку для загрузки.",
                         detail=str(error))
            return
        parent = self._window if self._window is not None and isValid(self._window) else None
        self._progress = _ProgressDialog(parent, self._plan.get("version", ""))
        self._progress.show()
        self._thread = QtCore.QThread()
        self._thread.setObjectName("ModelPackReleaseDownload")
        self._worker = _DownloadWorker(self._installer, self._plan, self._directory)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.succeeded.connect(self._downloaded)
        self._worker.failed.connect(self._download_failed)
        self._worker.progress.connect(self._download_progress)
        self._worker.succeeded.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._worker.succeeded.connect(self._worker.deleteLater)
        self._worker.failed.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread_stopped)
        self._thread.start()

    @QtCore.Slot(str, str)
    def _download_progress(self, stage, detail):
        progress = self._progress
        if progress is None or not isValid(progress):
            return
        text = _STAGE_LABELS.get(stage, stage)
        if detail:
            text = text + " " + detail
        progress.set_stage(text)

    @QtCore.Slot(object)
    def _downloaded(self, download):
        self._close_progress()
        _drop_stale_focus()
        try:
            reason = self._installer.busy_reason()
        except Exception as error:
            self._finish("failed", "Обновление не установлено",
                         "Не удалось проверить, свободна ли Maya; установка не начата.",
                         detail=str(error))
            return
        if reason:
            self._finish("busy", "Model Pack Is Busy",
                         "Установка не начата: " + _busy_description(reason)
                         + ". Скачанный архив удалён; файлы Model Pack не изменены.",
                         icon=QtWidgets.QMessageBox.Icon.Information)
            return
        self._apply(str(download.get("path")), str(download.get("sha256")))

    @QtCore.Slot(str)
    def _download_failed(self, message):
        self._finish("download-failed", "Обновление не установлено",
                     "Не удалось скачать архив обновления. Файлы Model Pack не изменены.",
                     detail=message)

    def _apply(self, archive, sha256):
        version = str(self._plan.get("version") or "")
        try:
            result = self._installer.apply_archive(
                archive, root=self._root, expected_sha256=sha256,
                expected_version=version or None, reload_ui=True)
        except self._installer.ReleaseRestartRequired as error:
            try:
                self._installer.schedule_exit_install(archive, self._root, sha256, version)
            except Exception as failure:
                self._finish("failed", "Не удалось отложить обновление",
                             "Файлы плагина не изменены. Повторите установку.",
                             detail=str(failure))
                return
            self._finish("scheduled", "Обновление после выхода из Maya",
                         f"Model Pack {version} скачан. Сохраните работу и закройте все сеансы Maya. "
                         "Установка начнётся автоматически. Повторно нажимать Install не нужно.",
                         detail="\n".join(str(item.get("process") or item.get("relative", "")) for item in error.conflicts),
                         icon=QtWidgets.QMessageBox.Icon.Information)
        except self._installer.ReleaseBusy as error:
            reason = getattr(error, "reason", "") or "Maya занята"
            self._finish("busy", "Model Pack Is Busy",
                         "Установка не начата: " + _busy_description(reason)
                         + ". Файлы Model Pack не изменены.",
                         icon=QtWidgets.QMessageBox.Icon.Information)
        except self._installer.ReleaseInstalledError as error:
            result = getattr(error, "result", None)
            if not isinstance(result, dict):
                result = {}
            if result.get("rolled_back"):
                self._finish(
                    "reload-failed", "Обновление не применено",
                    "Живая перезагрузка панели не удалась, поэтому установщик вернул "
                    "прежние файлы. Обновление не применено. Закройте активные "
                    "инструменты и повторите установку; если ошибка повторится, "
                    "перезапустите Maya.", detail=str(error), result=result)
            else:
                installed = result.get("version") or version
                self._finish(
                    "reload-failed", "Обновление установлено, но панель не перезагрузилась",
                    f"Файлы Model Pack {installed} установлены, однако панель не "
                    "перезагрузилась. Перезапустите Maya, чтобы применить обновление.",
                    detail=str(error), result=result)
        except self._installer.ReleaseRollbackError as error:
            self._finish("rollback-failed", "Нужна ручная проверка установки",
                         "Установка не завершена, и автоматический откат не удался. "
                         "Файлы Model Pack могут быть в промежуточном состоянии; "
                         "резервные копии сохранены. Подробности ниже.",
                         detail=str(error), icon=QtWidgets.QMessageBox.Icon.Critical)
        except self._installer.ReleaseError as error:
            self._finish("failed", "Обновление не установлено",
                         "Установка прервана; файлы Model Pack не оставлены в "
                         "промежуточном состоянии. Подробности ниже.",
                         detail=str(error))
        except Exception as error:
            self._finish("failed", "Обновление не установлено",
                         "Неожиданная ошибка установки; подробности ниже.",
                         detail=f"{type(error).__name__}: {error}",
                         icon=QtWidgets.QMessageBox.Icon.Critical)
        else:
            self._applied(result, version)

    def _applied(self, result, version):
        if not isinstance(result, dict):
            result = {}
        reload = result.get("reload")
        installed = result.get("version") or version
        if reload == "reloaded":
            self._finish("installed", "Обновление установлено",
                         f"Model Pack {installed} установлен; панель Model Pack "
                         "перезагружена.",
                         icon=QtWidgets.QMessageBox.Icon.Information, result=result)
        elif reload == "deferred":
            reason = result.get("reload_reason") or "Maya занята"
            self._finish(
                "deferred", "Обновление установлено, но панель не перезагружена",
                f"Файлы Model Pack {installed} установлены. Живая перезагрузка "
                f"отложена: {_busy_description(reason)}. Закройте активный инструмент "
                "и снова откройте Model Pack с полки MP; если панель не обновилась, "
                "перезапустите Maya.",
                icon=QtWidgets.QMessageBox.Icon.Information, result=result)
        elif reload == "failed":
            error = result.get("reload_error") or "неизвестная ошибка"
            self._finish("reload-failed", "Обновление установлено, но панель не перезагрузилась",
                         f"Файлы Model Pack {installed} установлены, однако панель не "
                         "перезагрузилась. Перезапустите Maya, чтобы применить обновление.",
                         detail=error, result=result)
        else:
            self._finish("installed-no-reload", "Обновление установлено",
                         f"Файлы Model Pack {installed} установлены, но панель не "
                         "перезагружалась. Перезапустите Maya или откройте Model Pack заново.",
                         icon=QtWidgets.QMessageBox.Icon.Information, result=result)

    def _finish(self, state, title, text, *, detail=None,
                icon=QtWidgets.QMessageBox.Icon.Warning, result=None):
        if self._outcome is not None:
            return
        self._close_progress()
        self._cleanup()
        version = str(self._plan.get("version") or "")
        if isinstance(result, dict) and result.get("version"):
            version = str(result["version"])
        self._outcome = {"state": state, "title": title, "text": text,
                         "detail": detail, "version": version, "result": result}
        self.dialog = _show_result(title, text, detail=detail, icon=icon)
        self.finished.emit(dict(self._outcome))
        self._release_if_done()

    def _close_progress(self):
        progress, self._progress = self._progress, None
        if progress is not None and isValid(progress):
            progress.dismiss()

    def _cleanup(self):
        directory, self._directory = self._directory, None
        if directory:
            shutil.rmtree(directory, ignore_errors=True)

    @QtCore.Slot()
    def _thread_stopped(self):
        self._stopped = True
        self._release_if_done()

    def _release_if_done(self):
        if self._outcome is None or self._released:
            return
        if self._thread is not None and not self._stopped:
            return
        jobs = _job_registry()
        if jobs is not None:
            jobs.discard(self)
        self._released = True


def _begin_install(window, release, root=None):
    """Validate, check idle and start one background download.

    Called after the offer and confirmation dialogs have been closed. Returns
    the _InstallJob, or None when installation could not start.
    """
    if QtWidgets.QApplication.instance() is None:
        return None
    jobs = _job_registry()
    if jobs:
        _show_result("Update In Progress", "Установка обновления уже выполняется.",
                     icon=QtWidgets.QMessageBox.Icon.Information)
        return None
    try:
        installer = _fresh_installer_for_ui()
    except _InstallerModuleError as error:
        _show_result(
            "Нужен перезапуск Maya",
            "Модуль установки обновлений устарел или не может быть безопасно "
            "перезагружен. Перезапустите Maya и повторите установку; ничего не "
            "скачано и не изменено.", detail=str(error))
        return None
    except Exception as error:
        _show_result("Обновление не установлено",
                     "Модуль установки обновлений недоступен.", detail=str(error))
        return None
    try:
        plan = installer.plan_release(release)
    except Exception as error:
        _show_result("Обновление не установлено",
                     "Релиз не прошёл проверку; ничего не скачано и не изменено.",
                     detail=str(error))
        return None
    installed = _superseded_release(release["tag_name"], root)
    if installed:
        _show_current_version(installed)
        return None
    _drop_stale_focus()
    try:
        reason = installer.busy_reason()
    except Exception as error:
        _show_result("Обновление не установлено",
                     "Не удалось проверить, свободна ли Maya; установка не начата.",
                     detail=str(error))
        return None
    if reason:
        _show_result("Model Pack Is Busy",
                     "Установка не начата: " + _busy_description(reason)
                     + ". Ничего не скачано и не изменено.",
                     icon=QtWidgets.QMessageBox.Icon.Information)
        return None
    job = _InstallJob(installer, plan, root if root is not None else installer.ROOT, window)
    jobs.add(job)
    job.start()
    return job


def _feed_release(payload):
    """Read the static feed and use the installer's release validation."""
    release = json.loads(payload)
    if not isinstance(release, dict) or release.get("draft") is not False:
        raise ValueError("Expected a published Model Pack release")
    installer = importlib.import_module(_INSTALLER_NAME)
    if not installer.plan_release(release)["sha256"]:
        raise ValueError("The release manifest must include the archive SHA-256")
    return release


def _plain_notes(body):
    if not isinstance(body, str):
        body = ""
    lines = []
    for line in body.splitlines():
        line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", lambda match: match[1], line.strip())
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^[-*+]\s+", "• ", line)
        line = line.replace("**", "").replace("`", "")
        if line and line not in {"---", "***", "___"}:
            lines.append(line)
    text = "\n".join(lines[:8])
    if len(text) > 850:
        return text[:849].rstrip() + "…"
    if len(lines) > 8:
        return text + "\n…"
    return text or "Описание изменений не опубликовано. Подробности — на странице релиза."


class _ReleaseCheck(QtCore.QObject):
    def __init__(self, window):
        super().__init__(window)
        self._network = QtNetwork.QNetworkAccessManager(self)
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._abort)
        self._reply = None
        self._dialog = None
        self._manual = False
        self._seen = set()

    def request(self, manual):
        if self._dialog is not None and isValid(self._dialog) and self._dialog.isVisible():
            if manual:
                self._dialog.raise_()
                self._dialog.activateWindow()
            return
        if _install_running():
            if manual:
                _show_result("Update In Progress",
                             "Сначала дождитесь завершения установки обновления.",
                             icon=QtWidgets.QMessageBox.Icon.Information)
            return
        if self._reply is not None:
            self._manual = self._manual or manual
            return
        self._manual = manual
        request = QtNetwork.QNetworkRequest(QtCore.QUrl(_FEED))
        request.setRawHeader(b"Accept", b"application/json")
        request.setRawHeader(b"User-Agent", b"ModelPack-Maya")
        request.setAttribute(
            QtNetwork.QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QtNetwork.QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        self._reply = self._network.get(request)
        self._reply.setReadBufferSize(_MAX_RESPONSE + 1)
        self._reply.readyRead.connect(self._limit_response)
        self._reply.finished.connect(self._finished)
        self._timer.start(_TIMEOUT_MS)

    @QtCore.Slot()
    def _abort(self):
        if self._reply is not None:
            self._reply.abort()

    @QtCore.Slot()
    def _limit_response(self):
        if self._reply is not None and self._reply.bytesAvailable() > _MAX_RESPONSE:
            self._abort()

    @QtCore.Slot()
    def _finished(self):
        reply, self._reply = self._reply, None
        self._timer.stop()
        if reply is None:
            return
        status = reply.attribute(QtNetwork.QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        ok = (status == 200 and reply.error() == QtNetwork.QNetworkReply.NetworkError.NoError
              and reply.bytesAvailable() <= _MAX_RESPONSE)
        payload = bytes(reply.readAll()) if ok else None
        rate_limited = (
            status == 429 or (
                status == 403 and (
                    reply.rawHeader("X-RateLimit-Remaining") == b"0"
                    or reply.hasRawHeader("Retry-After")
                )
            )
        )
        detail = f"HTTP {status}. {reply.errorString()}" if status else reply.errorString()
        reply.deleteLater()
        window = self.parent()
        if window is None or not window.isVisible():
            return
        if payload is None:
            if rate_limited:
                self._error("GitHub временно ограничил число запросов. "
                            "Попробуйте проверить обновления позже.", detail)
            else:
                self._error("Не удалось получить список релизов с GitHub.", detail)
            return
        try:
            release = _feed_release(payload)
        except (ValueError, RuntimeError, ImportError, RecursionError) as error:
            self._error("Не удалось прочитать манифест обновлений Model Pack.", str(error))
            return
        tag = release["tag_name"]
        installed = _superseded_release(tag)
        if installed:
            if self._manual:
                _show_current_version(installed)
            return
        self._load_seen()
        if not self._manual and tag in self._seen:
            return
        self._offer(release)
        if tag not in self._seen:
            self._seen.add(tag)
            try:
                cmds.optionVar(stringValue=(_SEEN_PREF, json.dumps(sorted(self._seen))))
            except RuntimeError:
                pass

    def _load_seen(self):
        try:
            if cmds.optionVar(exists=_SEEN_PREF):
                values = json.loads(cmds.optionVar(query=_SEEN_PREF))
                if isinstance(values, list):
                    self._seen.update(value for value in values if isinstance(value, str))
        except (RuntimeError, ValueError, TypeError):
            pass

    def _error(self, text, detail=None):
        if not self._manual:
            return
        dialog = QtWidgets.QMessageBox(self.parent())
        dialog.setWindowTitle("Check for Updates")
        dialog.setIcon(QtWidgets.QMessageBox.Icon.Warning)
        dialog.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        dialog.setText(text)
        if detail:
            dialog.setDetailedText(detail)
        dialog.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Close)
        dialog.button(QtWidgets.QMessageBox.StandardButton.Close).setText("Close")
        self._show(dialog)

    def _offer(self, release):
        dialog = QtWidgets.QDialog(self.parent())
        dialog.setObjectName("modelPackWhatsNew")
        dialog.setWindowTitle("What’s New")
        dialog.resize(470, 300)
        layout = QtWidgets.QVBoxLayout(dialog)
        kind = "Pre-release" if release.get("prerelease") else "Release"
        tag = release["tag_name"]
        heading = QtWidgets.QLabel(f"{kind}: {tag}", dialog)
        heading.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        heading.setWordWrap(True)
        layout.addWidget(heading)

        notes = QtWidgets.QPlainTextEdit(dialog)
        notes.setReadOnly(True)
        notes.setPlainText(_plain_notes(release.get("body")))
        layout.addWidget(notes)

        tip = QtWidgets.QLabel(
            "Обновление можно установить прямо здесь. Архив скачивается с GitHub "
            "и проверяется по SHA-256. Обычно Maya перезапускать не нужно, но "
            "некоторые обновления (например, замена загруженного нативного "
            "плагина) требуют перезапуска Maya: установщик остановится до "
            "изменения файлов, и установку нужно будет повторить после "
            "перезапуска.", dialog)
        tip.setWordWrap(True)
        layout.addWidget(tip)
        buttons = QtWidgets.QDialogButtonBox(dialog)
        install = buttons.addButton("Install Update", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        install.setObjectName("modelPackInstallRelease")
        install.setToolTip("Скачать и установить этот релиз (с подтверждением).")
        show_release = buttons.addButton("Open on GitHub", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        show_release.setToolTip("Открыть страницу этого релиза в браузере.")
        close = buttons.addButton("Close", QtWidgets.QDialogButtonBox.ButtonRole.RejectRole)
        close.setDefault(True)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        url = QtCore.QUrl.fromEncoded((_RELEASE_PAGE + quote(tag, safe="")).encode("ascii"))

        def open_release():
            if QtGui.QDesktopServices.openUrl(url):
                dialog.accept()
            else:
                tip.setText("Не удалось открыть страницу релиза в браузере.")

        def ask_install():
            if isValid(dialog):
                self._confirm_install(release, dialog)

        show_release.clicked.connect(open_release)
        install.clicked.connect(ask_install)
        self._show(dialog)

    def _confirm_install(self, release, offer):
        window = self.parent()
        if window is None or not isValid(window):
            return
        box = QtWidgets.QMessageBox(window)
        box.setObjectName("modelPackInstallConfirm")
        box.setWindowTitle("Install Update")
        box.setIcon(QtWidgets.QMessageBox.Icon.Question)
        box.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        tag = release.get("tag_name") or "?"
        box.setText(f"Установить Model Pack {tag}?")
        box.setInformativeText(
            "Архив будет проверен по SHA-256. Если Maya использует файлы плагина, "
            "обновление установится автоматически после закрытия всех сеансов Maya. "
            "Устаревшие модули из прежнего пакета будут удалены, если они не изменялись. "
            "Сохраните работу и завершите активные инструменты."
        )
        install = box.addButton("Install", QtWidgets.QMessageBox.ButtonRole.AcceptRole)
        install.setObjectName("modelPackConfirmInstall")
        cancel = box.addButton("Cancel", QtWidgets.QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)

        def clicked(button):
            if button is None or button.objectName() != "modelPackConfirmInstall":
                return
            if isValid(offer):
                offer.close()
            if isValid(box):
                box.close()
            self._dialog = None
            QtCore.QTimer.singleShot(0, lambda: _begin_install(window, release))

        box.buttonClicked.connect(clicked)
        self._show(box)

    def _show(self, dialog):
        self._dialog = dialog
        dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowModality(QtCore.Qt.WindowModality.NonModal)
        if not self._manual:
            dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        dialog.show()


def check(window, manual=False):
    """Request an update check from the Maya Qt thread without blocking it."""
    if window is None or not isValid(window):
        return
    try:
        installer = _fresh_installer_for_ui()
        status = installer.exit_status()
        state = status.get("state")
        if state == "waiting":
            if manual:
                _show_result("Обновление ожидает выхода", "Закройте все сеансы Maya для установки.",
                             icon=QtWidgets.QMessageBox.Icon.Information)
            return
        if state in ("installed", "failed"):
            installer._exit_status(installer.ROOT).unlink(missing_ok=True)
            if state == "failed":
                _show_result("Обновление не завершено", "Проверьте детали и повторите установку.",
                             detail=status.get("error"))
            else:
                _show_result("Обновление установлено", "Model Pack " + status["version"],
                             icon=QtWidgets.QMessageBox.Icon.Information)
            if not manual:
                return
    except (OSError, ValueError, AttributeError, _InstallerModuleError):
        pass
    checker = getattr(window, "_model_pack_release_check", None)
    # A toolbox reload re-executes this module and defines a new _ReleaseCheck
    # class.  Do not reuse an instance made by the previous module generation.
    if (checker is None or type(checker) is not _ReleaseCheck
            or not isValid(checker)):
        checker = window._model_pack_release_check = _ReleaseCheck(window)
    checker.request(bool(manual))
