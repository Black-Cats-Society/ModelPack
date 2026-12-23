"""Drop into Maya to upgrade an existing Model Pack installation to 0.1.257."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile
import urllib.request
import zipfile

VERSION = "0.1.257-recurve-fastdraft"
URL = "https://github.com/Black-Cats-Society/ModelPack/releases/download/v" + VERSION + "/ModelPack.zip"
DIGEST = "07fc6c9e3ab271e02d96c84e4eb70aadc6932f58b1fd88380aa8807b4d8c2e3f"


def _candidates(cmds):
    folders = set()

    def add(folder):
        path = Path(folder).resolve()
        if path.name in ("ModelPack", "ModelPack_ReCurve") and all(
                (path / f).is_file() for f in ("package_manifest.json", "launch_model_pack.py",
                                              "model_pack_update_bridge.py")):
            folders.add(path)

    for name in ("tube_resection", "model_pack_release_check", "model_pack_update_bridge", "recurve"):
        source = getattr(sys.modules.get(name), "__file__", None)
        if source:
            add(Path(source).parent)
    try:
        folder = cmds.moduleInfo(moduleName="ModelPack", path=True)
        if folder:
            add(folder)
    except RuntimeError:
        pass
    mod = Path(cmds.internalVar(userAppDir=True)) / "modules" / "ModelPack.mod"
    if mod.is_file():
        for line in mod.read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"^\s*\+\s+ModelPack\s+\S+\s+(.+)$", line)
            if match:
                add(mod.parent / match[1].strip().strip('"'))
    if not folders:
        for folder in sys.path:
            if folder and Path(folder).name in ("ModelPack", "ModelPack_ReCurve"):
                add(folder)
    return sorted(folders)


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
    if _version(root)[1] >= (0, 1, 257):
        raise ValueError("Эта или более новая версия уже установлена.")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Неверная контрольная сумма SHA-256.")
    # Use the verified release installer even when the running copy predates it.
    with zipfile.ZipFile(archive) as bundle:
        worker = archive.parent / "model_pack_release_install.py"
        worker.write_bytes(bundle.read("ModelPack/model_pack_release_install.py"))
    installer = runpy.run_path(str(worker))
    return installer["schedule_exit_install"](archive, root, DIGEST, VERSION)


def onMayaDroppedPythonFile(*args):
    from maya import cmds
    from PySide6 import QtCore, QtWidgets
    parent = QtWidgets.QApplication.activeWindow()
    box = QtWidgets.QMessageBox
    title = "Model Pack 0.1.257"
    try:
        paths = _candidates(cmds)
        if not paths:
            raise ValueError("Установка Model Pack не найдена. Откройте панель MP и перетащите файл снова.")
        if len(paths) == 1:
            root = paths[0]
        else:
            choice, ok = QtWidgets.QInputDialog.getItem(
                parent, title, "Какую установку обновить?", list(map(str, paths)), 0, False)
            if not ok:
                return
            root = Path(choice)
        current, number = _version(root)
        if number >= (0, 1, 257):
            box.information(parent, title, "Уже установлена версия " + current)
            return
        if box.question(parent, title, f"Обновить Model Pack {current} до 0.1.257?\n{root}\n\n"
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
        box.information(parent, title, "Обновление подготовлено. Сохраните работу и закройте все сеансы Maya. "
                        "Установка завершится автоматически. При следующем открытии MP появится результат.")
    except Exception as error:
        box.warning(parent, title, "Не удалось подготовить обновление.\n" + str(error))
