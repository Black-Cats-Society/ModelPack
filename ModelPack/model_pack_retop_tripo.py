"""Run Tripo quad retopology on an explicitly selected Maya mesh."""

from concurrent.futures import Future
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

from maya import cmds, mel
from maya.api import OpenMaya as om
from PySide6 import QtCore, QtWidgets

from model_pack_nonplanar_hp import selected_meshes
from model_pack_draft.core import ui_distance


API = "https://openapi.tripo3d.ai/v3"
MAX_SIZE = 150_000_000
QUAD_CREDITS = 30


def api_error(endpoint, status=None, payload=None):
    payload = payload if isinstance(payload, dict) else {}
    stage = {"/account/balance": "Проверка ключа", "/files": "Загрузка HP",
             "/mesh/decimate": "Запуск ретопологии"}.get(endpoint, "Проверка задачи")
    code = payload.get("code")
    if code == 2010:
        detail = f"недостаточно API-кредитов. Для запуска нужно {QUAD_CREDITS}."
    elif status == 401:
        detail = "ключ не принят. Проверьте ключ из Tripo Developer Console."
    elif status == 403 and not payload:
        detail = "ответ HTTP 403 без данных Tripo. Проверьте подключение к API."
    elif status == 403:
        detail = "доступ запрещён. Проверьте права ключа и баланс API."
    else:
        detail = "Tripo отклонил запрос."
    tags = [f"HTTP {status}"] if status else []
    if isinstance(code, int):
        tags.append(f"код {code}")
    request_id = payload.get("request_id")
    if isinstance(request_id, str) and len(request_id) <= 80 and all(c.isalnum() or c in "-_" for c in request_id):
        tags.append(f"ID {request_id}")
    return RuntimeError(f"{stage} — {detail}" + (f" ({', '.join(tags)})" if tags else ""))


def submit(function, *args):
    future = Future()

    def run():
        try:
            future.set_result(function(*args))
        except Exception as error:
            future.set_exception(error)

    Thread(target=run, daemon=True, name="TripoRetop").start()
    return future


def api(key, endpoint, data=None, content_type="application/json"):
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    request = Request(API + endpoint, data=data,
                      headers={"Authorization": "Bearer " + key, "Content-Type": content_type})
    try:
        with urlopen(request, timeout=90) as response:
            result = json.load(response)
    except HTTPError as error:
        with error:
            try:
                payload = json.loads(error.read(65536))
            except (ValueError, OSError):
                payload = None
        raise api_error(endpoint, error.code, payload) from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError("Не удалось получить ответ от Tripo.") from None
    if result.get("code") != 0:
        raise api_error(endpoint, payload=result)
    return result["data"]


def credits(key):
    balance = api(key, "/account/balance").get("balance")
    if not isinstance(balance, (int, float)):
        raise RuntimeError("Tripo не вернул баланс API.")
    return balance


def quad_retopology(key, obj, count, progress):
    progress("Проверка ключа и баланса…")
    balance = credits(key)
    if balance < QUAD_CREDITS:
        raise RuntimeError(f"Недостаточно API-кредитов. Доступно {balance:g}, нужно {QUAD_CREDITS}.")
    boundary = uuid4().hex
    header = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
              'filename="hp.obj"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    progress("Загрузка HP…")
    upload = api(key, "/files", header + obj + f"\r\n--{boundary}--\r\n".encode(),
                 f"multipart/form-data; boundary={boundary}")
    task = api(key, "/mesh/decimate", {"input": upload["file_token"], "model": "v2.0",
                                     "quad": True, "bake": False, "face_limit": count})["task_id"]
    deadline = monotonic() + 1800
    while monotonic() < deadline:
        state = api(key, "/tasks/" + quote(task, safe=""))
        status = state.get("status")
        if status == "success":
            break
        if status in ("failed", "cancelled", "banned", "expired"):
            raise RuntimeError(f"Задача Tripo {status} (код {state.get('error_code', '—')}).")
        progress(f"Ретопология Tripo… {state.get('progress') or 0}%")
        sleep(3)
    else:
        raise RuntimeError(f"Время ожидания истекло. ID задачи Tripo: {task}")
    url = (state.get("output") or {}).get("model_url", "")
    if urlsplit(url).scheme != "https":
        raise RuntimeError("Tripo не вернул HTTPS-ссылку на LP.")
    progress("Скачивание LP…")
    try:
        with urlopen(url, timeout=90) as response:
            data = response.read(MAX_SIZE+1)
    except (URLError, TimeoutError):
        raise RuntimeError("Не удалось скачать LP из Tripo.") from None
    if not data or len(data) > MAX_SIZE:
        raise RuntimeError("Скачанный LP пуст или превышает лимит файла.")
    if not data.startswith((b"Kaydara FBX Binary", b"; FBX")):
        raise RuntimeError("Ожидался FBX с квадами. Проверьте результат задачи в Tripo.")
    return data


def mesh_bounds(mesh):
    points = mesh.getPoints(om.MSpace.kWorld)
    if not len(points):
        raise ValueError("Меш пуст.")
    bbox = om.MBoundingBox()
    for point in points:
        bbox.expand(point)
    size = max(bbox.width, bbox.height, bbox.depth)
    if size <= 1e-10:
        raise ValueError("Размер меша равен нулю.")
    return points, bbox.center, size


def export_hp(path):
    mesh = om.MFnMesh(path)
    points, center, size = mesh_bounds(mesh)
    if not mesh.numPolygons:
        raise ValueError("В HP нет полигонов.")
    obj = bytearray()
    for point in points:
        x, y, z = (point-center)/size
        obj.extend(f"v {x:.9g} {y:.9g} {z:.9g}\n".encode())
    counts, ids = mesh.getVertices()
    offset = 0
    for count in counts:
        face = " ".join(str(ids[i]+1) for i in range(offset, offset+count))
        obj.extend(f"f {face}\n".encode())
        offset += count
        if len(obj) > MAX_SIZE:
            raise ValueError("Экспорт HP превышает лимит Tripo в 150 МБ.")
    return obj, center, size


def import_lp(data, center, size, source):
    if not source.isValid() or not source.isAlive():
        raise RuntimeError("Исходный HP больше не находится в открытой сцене.")
    if not cmds.pluginInfo("fbxmaya", query=True, loaded=True):
        cmds.loadPlugin("fbxmaya", quiet=True)
    namespace = "TripoImport_" + uuid4().hex
    before = set(cmds.ls(type="mesh", long=True, noIntermediate=True) or [])
    import_mode = mel.eval("FBXImportMode -q")
    shapes = []
    try:
        with TemporaryDirectory(prefix="tripo-retop-") as temp:
            file = Path(temp, "result.fbx")
            file.write_bytes(data)
            mel.eval('FBXImportMode -v "add"')
            cmds.file(file.as_posix(), i=True, type="FBX", namespace=namespace)
        shapes = sorted(set(cmds.ls(type="mesh", long=True, noIntermediate=True) or []) - before)
        if len(shapes) != 1:
            raise RuntimeError("Ожидался один меш LP в ответе Tripo.")
        sel = om.MSelectionList().add(shapes[0])
        target = sel.getDagPath(0)
        mesh = om.MFnMesh(target)
        counts, _ = mesh.getVertices()
        if not len(counts) or not any(count == 4 for count in counts):
            raise RuntimeError("В результате Tripo не найдено квадов.")
        _, lp_center, lp_size = mesh_bounds(mesh)
        transform = om.MDagPath(target)
        transform.pop()
        name = transform.fullPathName()
        scale = size/lp_size
        cmds.scale(scale, scale, scale, name, relative=True, worldSpace=True, pivot=(0, 0, 0))
        delta = [ui_distance(center[i]-lp_center[i]*scale) for i in range(3)]
        cmds.move(*delta, name, relative=True, worldSpace=True)
        cmds.rename(transform.fullPathName(), ":LP_Tripo#")
        if cmds.namespace(exists=namespace):
            cmds.namespace(removeNamespace=namespace, mergeNamespaceWithRoot=True)
        return om.MDagPath.getAPathTo(mesh.object()), len(counts), sum(count == 4 for count in counts)
    except Exception:
        if cmds.namespace(exists=namespace):
            cmds.namespace(removeNamespace=namespace, deleteNamespaceContent=True)
        else:
            for name in shapes:
                parents = cmds.listRelatives(name, parent=True, fullPath=True) or []
                if parents:
                    cmds.delete(parents)
        raise
    finally:
        if import_mode in ("add", "merge", "exmerge"):
            mel.eval(f'FBXImportMode -v "{import_mode}"')


class TripoPanel(QtWidgets.QWidget):
    def __init__(self, panel, parent):
        super().__init__(parent)
        self.panel = panel
        self.job = None
        self.status_message = ""
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.toggle = QtWidgets.QToolButton(self)
        self.toggle.setText("Tripo Retopo")
        self.toggle.setCheckable(True)
        layout.addWidget(self.toggle)
        body = QtWidgets.QWidget(self)
        form = QtWidgets.QFormLayout(body)
        form.setContentsMargins(0, 0, 0, 0)
        self.key = QtWidgets.QLineEdit(body)
        self.key.setEchoMode(QtWidgets.QLineEdit.Password)
        self.key.setPlaceholderText("Ключ Tripo API")
        self.count = QtWidgets.QSpinBox(body)
        self.count.setRange(500, 10000)
        self.count.setValue(5000)
        self.apply = QtWidgets.QPushButton("HP → Tripo → LP", body)
        self.check = QtWidgets.QPushButton("Проверить ключ и баланс", body)
        self.apply.setToolTip("Отправляет геометрию выделенного HP в Tripo. Квады v2.0, 30 кредитов.")
        self.status = QtWidgets.QLabel("Загрузка HP в Tripo · 30 API-кредитов.", body)
        self.status.setWordWrap(True)
        form.addRow("API-ключ", self.key)
        form.addRow("Цель (грани)", self.count)
        form.addRow(self.check)
        form.addRow(self.apply)
        form.addRow(self.status)
        layout.addWidget(body)
        body.hide()
        self.toggle.toggled.connect(body.setVisible)
        self.apply.clicked.connect(self.launch)
        self.check.clicked.connect(self.check_account)
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.poll)

    def launch(self):
        key = self.key.text().strip()
        try:
            if not key:
                raise ValueError("Введите API-ключ Tripo.")
            paths = selected_meshes()
            if len(paths) != 1:
                raise ValueError("Выделите один исходный меш HP в сцене.")
            target, = paths
            data, center, size = export_hp(target)
        except (RuntimeError, ValueError) as error:
            self.status.setText(str(error))
            return
        self.status_message = "Отправка геометрии HP в Tripo…"
        self.job = (submit(quad_retopology, key, data, self.count.value(), self.set_progress),
                    center, size, om.MObjectHandle(target.node()))
        self.start_polling()

    def check_account(self):
        key = self.key.text().strip()
        if not key:
            self.status.setText("Введите API-ключ Tripo.")
            return
        self.status_message = "Проверка ключа и баланса…"
        self.job = submit(credits, key), None, None, None
        self.start_polling()

    def start_polling(self):
        self.apply.setEnabled(False)
        self.check.setEnabled(False)
        self.timer.start()

    def set_progress(self, message):
        self.status_message = message

    def poll(self):
        future, center, size, source = self.job
        if not future.done():
            self.status.setText(self.status_message)
            return
        self.timer.stop()
        self.job = None
        self.apply.setEnabled(True)
        self.check.setEnabled(True)
        try:
            data = future.result()
            if source is None:
                self.status.setText(f"Ключ принят. Баланс API: {data:g} кредитов.")
                return
            cmds.undoInfo(openChunk=True, chunkName="Tripo Retopo")
            try:
                lp, total, quads = import_lp(data, center, size, source)
            finally:
                cmds.undoInfo(closeChunk=True)
            session = self.panel.session
            if (session.target is None and len(session.references) == 1
                    and session.references[0].isValid() and session.references[0].node() == source.object()):
                self.panel.assign_lp_target(lp)
                self.panel.sync_native_display()
            self.status.setText(f"{lp.partialPathName()} · {quads} квадов из {total} граней")
        except (RuntimeError, ValueError, KeyError) as error:
            self.status.setText(str(error))
