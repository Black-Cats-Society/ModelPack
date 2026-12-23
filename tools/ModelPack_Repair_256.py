"""Open Select and drop into Maya to repair the active Model Pack installation."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile
import urllib.request
import zipfile

VERSION = "0.1.256-recurve-fastdraft"
URL = "https://github.com/Black-Cats-Society/ModelPack/releases/download/v" + VERSION + "/ModelPack.zip"
DIGEST = "ae9fa043e917a5ea2e72b4e73e5b35bd10871beb75ccee31a44532589e26d0b1"


def _version(root):
    info = json.loads((root / "package_manifest.json").read_text(encoding="utf-8-sig"))
    value = info["version"]
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:-|$)", value)
    if not match:
        raise ValueError("Не удалось определить установленную версию.")
    return value, tuple(map(int, match.groups()))


def _download(folder):
    archive = folder / "ModelPack.zip"
    checksum = hashlib.sha256()
    with urllib.request.urlopen(URL, timeout=30) as reply, archive.open("xb") as out:
        while True:
            data = reply.read(65536)
            if not data:
                break
            if out.tell() + len(data) > 32 * 1024 * 1024:
                raise ValueError("Превышен размер архива.")
            out.write(data)
            checksum.update(data)
    if checksum.hexdigest() != DIGEST:
        raise ValueError("Контрольная сумма SHA-256 не совпадает. Повторите загрузку.")
    return archive


def _schedule(root, archive):
    if _version(root)[1] > (0, 1, 256):
        raise ValueError("Уже установлена более новая версия.")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Неверная контрольная сумма SHA-256.")
    # Use the verified release installer even when the running copy predates it.
    with zipfile.ZipFile(archive) as bundle:
        worker = archive.parent / "model_pack_release_install.py"
        worker.write_bytes(bundle.read("ModelPack/model_pack_release_install.py"))
    installer = runpy.run_path(str(worker))
    return installer["schedule_exit_install"](archive, root, DIGEST, VERSION)


PANEL_SHA = "0f9e03339e0f95d54a95d19fbd1c815a4d3d453f5988d8d2b20179a791c5d190"


def _active_panel():
    source = getattr(sys.modules.get("tube_resection"), "__file__", None)
    if not source:
        raise ValueError("Сначала откройте Model Pack и панель Select, затем перетащите файл снова.")
    root = Path(source).resolve().parent
    if not (root / "tube_resection.py").is_file() or not (root / "package_manifest.json").is_file():
        raise ValueError(f"Не найдены файлы активной установки в {root}.")
    return root


def _restore_controls():
    from PySide6 import QtCore, QtWidgets
    count = 0
    for panel in QtWidgets.QApplication.allWidgets():
        if panel.objectName() != "selectionActions":
            continue
        field = panel.findChild(QtWidgets.QDoubleSpinBox)
        if field is None:
            continue
        layout = field.layout()
        if layout is None:
            field.setMinimumWidth(84)
            field.setStyleSheet(field.styleSheet() + " QDoubleSpinBox { padding: 0 20px; }")
            layout = QtWidgets.QHBoxLayout(field)
            layout.setContentsMargins(1, 0, 1, 0)
            layout.setSpacing(0)
            layout.addStretch()
        if not isinstance(layout, QtWidgets.QHBoxLayout):
            continue
        for direction, symbol, action in ((QtCore.Qt.LeftArrow, "◀", field.stepDown),
                                           (QtCore.Qt.RightArrow, "▶", field.stepUp)):
            button = next((b for b in field.findChildren(QtWidgets.QToolButton)
                           if b.arrowType() == direction or b.text() == symbol), None)
            if button is None:
                button = QtWidgets.QToolButton(field)
                button.setFocusPolicy(QtCore.Qt.NoFocus)
                button.setAutoRepeat(True)
                button.clicked.connect(action)
                layout.insertWidget(0 if direction == QtCore.Qt.LeftArrow else layout.count(), button)
            button.setArrowType(QtCore.Qt.NoArrow)
            button.setText(symbol)
            button.setFixedSize(19, 20)
            button.setStyleSheet("QToolButton {background: transparent; color: #ddd; border: none; padding: 0; min-width: 0;}")
            button.show()
            button.raise_()
        count += 1
    return count


def onMayaDroppedPythonFile(*args):
    from PySide6 import QtCore, QtWidgets
    parent = QtWidgets.QApplication.activeWindow()
    box = QtWidgets.QMessageBox
    title = "Model Pack 0.1.256"
    try:
        root = _active_panel()
        current, number = _version(root)
        correct = hashlib.sha256((root / "tube_resection.py").read_bytes()).hexdigest() == PANEL_SHA
        report = f"Активная папка: {root}\nВерсия: {current}\n"
        print(report)
        if number > (0, 1, 256):
            box.information(parent, title, report + "Установлена более новая версия.")
            return
        if number == (0, 1, 256) and correct:
            restored = _restore_controls()
            box.information(parent, title, report + "Файл панели соответствует релизу. " +
                            ("Стрелки обновлены в текущем сеансе." if restored else
                             "Откройте Select и перетащите файл ещё раз."))
            return
        if root.name not in ("ModelPack", "ModelPack_ReCurve") or not (root/"model_pack_update_bridge.py").is_file():
            raise ValueError(report + "Нестандартная папка. Автоматическая замена недоступна.")
        status = root.parent / ".modelpack_updates" / (root.name + "-after-exit.json")
        if status.is_file():
            previous = json.loads(status.read_text(encoding="utf8"))
            if previous.get("state") == "failed":
                report += "Предыдущая ошибка: " + str(previous.get("error", ""))[:400] + "\n"
        if box.question(parent, title, report + "Восстановить эту установку из релиза 0.1.256?\n"
                        "Файлы будут заменены после закрытия всех сеансов Maya.") != box.StandardButton.Yes:
            return
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory(prefix="modelpack256-") as temp:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(_download, Path(temp))
                progress = QtWidgets.QProgressDialog("Загрузка и проверка Model Pack…", None, 0, 0, parent)
                progress.setWindowTitle(title)
                progress.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
                progress.setMinimumDuration(0)
                timer = QtCore.QTimer(progress)
                timer.timeout.connect(lambda: progress.accept() if future.done() else None)
                timer.start(100)
                try:
                    if progress.exec() != QtWidgets.QDialog.DialogCode.Accepted:
                        return
                finally:
                    timer.stop()
                    progress.deleteLater()
                _schedule(root, future.result())
        _restore_controls()
        box.information(parent, title, "Обновление подготовлено. Сохраните работу и закройте все сеансы Maya. "
                        "Установка завершится автоматически. При следующем открытии MP появится результат.")
    except Exception as error:
        box.warning(parent, title, "Не удалось подготовить обновление.\n" + str(error))
