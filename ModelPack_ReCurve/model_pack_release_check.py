"""Offer public ModelPack releases; never download or install an update."""

import json
import re
from urllib.parse import quote

from maya import cmds
from PySide6 import QtCore, QtGui, QtNetwork, QtWidgets
from shiboken6 import isValid


_API = "https://api.github.com/repos/Black-Cats-Society/ModelPack/releases?per_page=10"
_RELEASE_PAGE = "https://github.com/Black-Cats-Society/ModelPack/releases/tag/"
_SEEN_PREF = "ModelPack_OfferedReleaseTags"
_MAX_RESPONSE = 1024 * 1024
_TIMEOUT_MS = 8000


def _latest_release(payload):
    """Select the most recently published public release, including prereleases."""
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError("Expected a GitHub release list")
    releases = []
    for item in data:
        if not isinstance(item, dict) or item.get("draft") is not False:
            continue
        tag, published = item.get("tag_name"), item.get("published_at")
        if (not isinstance(tag, str) or not tag or len(tag) > 255 or ".." in tag
                or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in tag)
                or any(char in tag for char in "~^:?*[\\")
                or any(not part or part.startswith(".") or part.endswith(".lock") for part in tag.split("/"))
                or not isinstance(published, str)
                or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", published)):
            continue
        # Verify the tag can be encoded into one GitHub URL path component.
        try:
            quote(tag, safe="")
        except UnicodeError:
            continue
        releases.append(item)
    return max(releases, key=lambda item: item["published_at"], default=None)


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
        if self._reply is not None:
            self._manual = self._manual or manual
            return
        self._manual = manual
        request = QtNetwork.QNetworkRequest(QtCore.QUrl(_API))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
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
        reply.deleteLater()
        window = self.parent()
        if window is None or not window.isVisible():
            return
        if payload is None:
            self._error("Не удалось проверить релизы. Проверьте подключение к GitHub и попробуйте снова.")
            return
        try:
            release = _latest_release(payload)
        except (ValueError, RecursionError):
            self._error("GitHub вернул данные о релизах в неожиданном формате.")
            return
        if release is None:
            self._error("Опубликованных релизов не найдено.")
            return
        tag = release["tag_name"]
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

    def _error(self, text):
        if not self._manual:
            return
        dialog = QtWidgets.QMessageBox(self.parent())
        dialog.setWindowTitle("Check for Updates")
        dialog.setIcon(QtWidgets.QMessageBox.Icon.Warning)
        dialog.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        dialog.setText(text)
        dialog.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Close)
        dialog.button(QtWidgets.QMessageBox.StandardButton.Close).setText("Close")
        self._show(dialog)

    def _offer(self, release):
        dialog = QtWidgets.QDialog(self.parent())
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

        tip = QtWidgets.QLabel("Установка не запускается. Кнопка откроет страницу релиза на GitHub.", dialog)
        tip.setWordWrap(True)
        layout.addWidget(tip)
        buttons = QtWidgets.QDialogButtonBox(dialog)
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

        show_release.clicked.connect(open_release)
        self._show(dialog)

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
    checker = getattr(window, "_model_pack_release_check", None)
    if checker is None or not isValid(checker):
        checker = window._model_pack_release_check = _ReleaseCheck(window)
    checker.request(bool(manual))
