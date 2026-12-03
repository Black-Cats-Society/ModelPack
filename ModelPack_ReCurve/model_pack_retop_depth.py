"""Depth-tested Viewport 2.0 preview for Model Pack retopology."""

from pathlib import Path
from time import monotonic
from typing import NamedTuple

import numpy as np
from maya import cmds
from maya.api import OpenMaya as om, OpenMayaRender as omr, OpenMayaUI as omui
from PySide6 import QtCore

from model_pack_bevel.session import without_undo


NODE_NAME = "modelPackRetopDepthPreview"
NODE_ID = om.MTypeId(0x0013B311)
CLASSIFICATION = "drawdb/geometry/modelPackRetopDepthPreview"
REGISTRANT = "ModelPackRetopDepthPreview"
_snapshot = None


def maya_useNewAPI():
    pass


class Topology(NamedTuple):
    key: tuple
    triangles: om.MUintArray
    edges: om.MUintArray
    edge_samples: np.ndarray


class Snapshot(NamedTuple):
    shape: str
    points: np.ndarray
    triangles: om.MUintArray
    edges: om.MUintArray
    bias: float
    opacity: float
    amount: int = 0


def offset_points(points, eye, forward, perspective, bias):
    """Move render samples along the view ray without changing projected XY."""
    rays = points - eye
    depth = rays @ forward
    shift = np.minimum(bias, np.maximum(depth * .05, 0.))
    if perspective:
        ratio = np.divide(shift, depth, out=np.zeros_like(depth), where=depth > 0)
        return points - rays * ratio[:, None]
    return points - shift[:, None] * forward


def capture_mesh(shape, path, opacity, topology=None):
    mesh = om.MFnMesh(path)
    samples = mesh.getPoints(om.MSpace.kWorld)
    if not samples or not mesh.numPolygons:
        return None, None
    points = np.asarray([tuple(point)[:3] for point in samples], dtype=np.float64)
    counts, vertices = mesh.getVertices()
    key = len(samples), tuple(counts), tuple(vertices)
    if topology is None or topology.key != key:
        _, triangles = mesh.getTriangles()
        wire = []
        iterator = om.MItMeshEdge(path)
        while not iterator.isDone():
            wire.extend((iterator.vertexId(0), iterator.vertexId(1)))
            iterator.next()
        pairs = np.asarray(wire).reshape(-1, 2)
        samples = pairs[::max(1, len(pairs) // 256)]
        topology = Topology(key, om.MUintArray(list(triangles)), om.MUintArray(wire), samples)
    pairs = topology.edge_samples
    lengths = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1)
    diagonal = np.linalg.norm(points.max(axis=0) - points.min(axis=0))
    # Restrict the bias to near-coincident surfaces, in world units. The viewport
    # still depth-tests every sample against the rest of the scene.
    bias = float(min(diagonal * .002, np.median(lengths) * .04))
    return Snapshot(shape, points, topology.triangles, topology.edges, bias, opacity), topology


class PreviewLocator(omui.MPxLocatorNode):
    def postConstructor(self):
        self.setDoNotWrite(True)

    def excludeAsLocator(self):
        return False

    def getShapeSelectionMask(self):
        return om.MSelectionMask()


class DrawData(om.MUserData):
    def __init__(self):
        super().__init__(False)
        self.snapshot = None
        self.camera_key = None
        self.points = None


class DepthDraw(omr.MPxDrawOverride):
    def __init__(self, obj):
        super().__init__(obj, None, True)

    def supportedDrawAPIs(self):
        return omr.MRenderer.kOpenGL | omr.MRenderer.kOpenGLCoreProfile | omr.MRenderer.kDirectX11

    def isBounded(self, obj_path, camera_path):
        return False

    def hasUIDrawables(self):
        return True

    def prepareForDraw(self, obj_path, camera_path, context, old_data):
        # The command and draw plug-in can be loaded under distinct module names.
        import model_pack_retop_depth
        snapshot = model_pack_retop_depth._snapshot
        if snapshot is None or snapshot.shape != obj_path.fullPathName():
            return None
        camera = context.getMatrix(omr.MFrameContext.kViewMtx)
        projection = context.getMatrix(omr.MFrameContext.kProjectionMtx)
        if camera is None or projection is None:
            return None
        key = tuple(camera), projection[15]
        data = old_data if isinstance(old_data, DrawData) else DrawData()
        old = data.snapshot
        if (old is None or old.points is not snapshot.points or old.amount != snapshot.amount
                or data.camera_key != key):
            inverse = camera.inverse()
            eye = np.asarray(tuple(om.MPoint() * inverse)[:3])
            forward = np.asarray(tuple((om.MVector(0, 0, -1) * inverse).normal()))
            bias = snapshot.bias * (1 + 2 * snapshot.amount / 100.)
            points = offset_points(snapshot.points, eye, forward, abs(projection[15]) < 1e-8, bias)
            data.points = om.MPointArray([om.MPoint(*point) for point in points])
            data.camera_key = key
        data.snapshot = snapshot
        return data

    def addUIDrawables(self, obj_path, manager, context, data):
        if not isinstance(data, DrawData) or data.snapshot is None:
            return
        snapshot = data.snapshot
        manager.beginDrawable(omr.MUIDrawManager.kNonSelectable)
        try:
            if snapshot.opacity > 0:
                manager.setColor(om.MColor((.37, .54, .62, snapshot.opacity)))
                manager.mesh(omr.MUIDrawManager.kTriangles, data.points, index=snapshot.triangles)
            manager.setColor(om.MColor((.07, .10, .13, 1.)))
            manager.mesh(omr.MUIDrawManager.kLines, data.points, index=snapshot.edges)
        finally:
            manager.endDrawable()


def initializePlugin(plugin):
    fn = om.MFnPlugin(plugin, "Black Cats Society", "1.0", "Any")
    fn.registerNode(NODE_NAME, NODE_ID, PreviewLocator, lambda: None,
                    om.MPxNode.kLocatorNode, CLASSIFICATION)
    try:
        omr.MDrawRegistry.registerDrawOverrideCreator(CLASSIFICATION, REGISTRANT, DepthDraw)
    except Exception:
        fn.deregisterNode(NODE_ID)
        raise


def uninitializePlugin(plugin):
    omr.MDrawRegistry.deregisterDrawOverrideCreator(CLASSIFICATION, REGISTRANT)
    om.MFnPlugin(plugin).deregisterNode(NODE_ID)


AUTO_ISOLATE_RETOP = False


class RetopIsolation(QtCore.QObject):
    """Temporarily own model-panel isolate sets without changing DAG visibility."""

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.saved = {}
        self.locked = set()
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.sync)

    def start(self):
        if AUTO_ISOLATE_RETOP and not cmds.about(batch=True):
            self.timer.start()
            self.sync()

    def sync(self):
        if not self.timer.isActive():
            return
        paths = list(self.panel.session.references)
        if self.panel.session.target is not None:
            paths.append(self.panel.session.target)
        members = {path.fullPathName() for path in paths if path.isValid()}
        proxy = self.panel.depth_display.transform
        if proxy and cmds.objExists(proxy):
            members.add(proxy)
        with without_undo():
            for panel in cmds.getPanel(type="modelPanel") or []:
                try:
                    editor = cmds.modelPanel(panel, query=True, modelEditor=True)
                    group = cmds.isolateSelect(panel, query=True, viewObjects=True)
                    if panel not in self.saved:
                        self.saved[panel] = (
                            bool(cmds.isolateSelect(panel, query=True, state=True)),
                            list(cmds.sets(group, query=True) or []) if group else [],
                            bool(cmds.modelEditor(editor, query=True, viewSelected=True)),
                        )
                    if not group and panel not in self.locked:
                        cmds.editor(editor, edit=True, lockMainConnection=True, mainListConnection="activeList")
                        self.locked.add(panel)
                        cmds.modelEditor(editor, edit=True, viewSelected=True)
                    if not cmds.isolateSelect(panel, query=True, state=True):
                        cmds.isolateSelect(panel, state=True)
                    group = cmds.isolateSelect(panel, query=True, viewObjects=True)
                    if not group:
                        continue
                    entries = cmds.sets(group, query=True) or []
                    current = set(cmds.ls(entries, long=True) or []) if entries else set()
                    if current != members:
                        cmds.sets(clear=group)
                        for member in sorted(members):
                            cmds.isolateSelect(panel, addDagObject=member)
                        cmds.isolateSelect(panel, update=True)
                        omui.M3dView.scheduleRefreshAllViews()
                except (RuntimeError, ValueError):
                    # A model panel can disappear while a workspace is rebuilt.
                    continue

    def stop(self):
        self.timer.stop()
        saved, self.saved = self.saved, {}
        locked, self.locked = self.locked, set()
        if not saved:
            return
        panels = set(cmds.getPanel(type="modelPanel") or [])
        with without_undo():
            for panel, (enabled, members, view_selected) in saved.items():
                if panel not in panels:
                    continue
                try:
                    cmds.isolateSelect(panel, state=True)
                    group = cmds.isolateSelect(panel, query=True, viewObjects=True)
                    if group:
                        cmds.sets(clear=group)
                        surviving = [member for member in members if cmds.objExists(member)]
                        if surviving:
                            cmds.sets(surviving, addElement=group)
                        cmds.isolateSelect(panel, update=True)
                    cmds.isolateSelect(panel, state=enabled)
                    editor = cmds.modelPanel(panel, query=True, modelEditor=True)
                    cmds.modelEditor(editor, edit=True, viewSelected=view_selected)
                    if panel in locked:
                        cmds.editor(editor, edit=True, unlockMainConnection=True)
                except (RuntimeError, ValueError):
                    continue


class DepthDisplay(QtCore.QObject):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.shape = None
        self.transform = None
        self.target_key = None
        self.topology = None
        self.callbacks = []
        self.dirty = True
        self.isolate_panels = set()
        self.hidden_source = None
        self.next_panel_check = 0.
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(45)
        self.timer.timeout.connect(self.tick)

    def invalidate(self, *_):
        # Maya's dirty events can arrive during an evaluation. Read the mesh on
        # the next UI timer tick, never while VP2 is drawing.
        self.dirty = True

    def attribute_changed(self, message, *_):
        if message & (om.MNodeMessage.kAttributeSet | om.MNodeMessage.kConnectionMade |
                      om.MNodeMessage.kConnectionBroken):
            self.invalidate()

    def clear_callbacks(self):
        for callback in self.callbacks:
            try:
                om.MMessage.removeCallback(callback)
            except RuntimeError:
                pass
        self.callbacks.clear()

    def create_preview(self):
        plugin = str(Path(__file__).resolve())
        if not cmds.pluginInfo(plugin, query=True, loaded=True):
            cmds.loadPlugin(plugin, quiet=True)
        with without_undo():
            self.shape = cmds.createNode(NODE_NAME, name="modelPackRetopDepthPreviewShape",
                                         skipSelect=True)
            self.transform = cmds.listRelatives(self.shape, parent=True, fullPath=True)[0]
            self.shape = cmds.ls(self.shape, long=True)[0]
            cmds.setAttr(self.transform + ".hiddenInOutliner", True)
            selection = om.MSelectionList()
            selection.add(self.transform)
            om.MFnDependencyNode(selection.getDependNode(0)).setDoNotWrite(True)

    def hides(self, path):
        return path is not None and self.hidden_source is not None and path == self.hidden_source

    def selection_bias(self):
        if _snapshot is None or _snapshot.shape != self.shape:
            return 0.
        return _snapshot.bias * (1 + 2 * _snapshot.amount / 100.)

    def hide_source(self, path):
        if self.hides(path):
            return
        node = om.MFnDependencyNode(path.node())
        if node.isFromReferencedFile:
            raise RuntimeError("Z-offset доступен для локального LP. Выберите локальную копию меша.")
        visibility = node.findPlug("visibility", False)
        if visibility.isLocked or visibility.isDestination:
            raise RuntimeError("Z-offset: видимость LP заблокирована или управляется другим узлом.")
        visibility.setBool(False)
        self.hidden_source = om.MDagPath(path)

    def restore_source(self):
        path, self.hidden_source = self.hidden_source, None
        if path is not None and path.isValid():
            om.MFnDependencyNode(path.node()).findPlug("visibility", False).setBool(True)

    def sync_isolate(self, target):
        if cmds.about(batch=True):
            return
        name = target.fullPathName()
        panels = set()
        for panel in cmds.getPanel(type="modelPanel") or []:
            group = cmds.isolateSelect(panel, query=True, viewObjects=True)
            if not group:
                continue
            members = cmds.sets(group, query=True) or []
            paths = set(cmds.ls(members, long=True, objectsOnly=True) or []) if members else set()
            if any(name == path or name.startswith(path + "|") for path in paths):
                panels.add(panel)
                if self.transform not in paths and self.shape not in paths:
                    with without_undo():
                        cmds.isolateSelect(panel, addDagObject=self.transform)
            elif panel in self.isolate_panels and (self.transform in paths or self.shape in paths):
                with without_undo():
                    cmds.isolateSelect(panel, removeDagObject=self.transform)
        self.isolate_panels = panels

    def update(self, enabled, target, opacity, amount=0):
        global _snapshot
        if not enabled:
            self.stop()
            return False
        if not self.timer.isActive():
            self.timer.start()
        if not self.hides(target):
            self.restore_source()
        if target is None or not target.isValid() or (not self.hides(target) and not target.isVisible()):
            if _snapshot is not None:
                _snapshot = None
                omui.M3dView.scheduleRefreshAllViews()
            return False
        parent = om.MDagPath(target)
        parent.pop()
        if not parent.isVisible():
            if _snapshot is not None:
                _snapshot = None
                self.dirty = True
                omui.M3dView.scheduleRefreshAllViews()
            return False
        if self.shape is None or not cmds.objExists(self.shape):
            self.create_preview()
            self.dirty = True
        if self.target_key is None or target != self.target_key[0]:
            self.clear_callbacks()
            node = target.node()
            self.topology = None
            self.callbacks.append(om.MNodeMessage.addNodeDirtyCallback(node, self.invalidate))
            self.callbacks.append(om.MNodeMessage.addAttributeChangedCallback(node, self.attribute_changed))
            self.dirty = True
        key = om.MDagPath(target), tuple(target.inclusiveMatrix())
        now = monotonic()
        isolation = getattr(self.panel, "isolation", None)
        if isolation is not None and isolation.timer.isActive():
            self.isolate_panels.clear()
        elif now >= self.next_panel_check or key != self.target_key:
            self.sync_isolate(target)
            self.next_panel_check = now + .25
        if self.dirty or key != self.target_key:
            self.dirty = False
            self.target_key = key
            _snapshot, self.topology = capture_mesh(self.shape, target, opacity, self.topology)
            if _snapshot is not None:
                _snapshot = _snapshot._replace(amount=amount)
                self.hide_source(target)
            else:
                self.restore_source()
            omui.M3dView.scheduleRefreshAllViews()
        elif _snapshot is not None and (_snapshot.opacity != opacity or _snapshot.amount != amount):
            _snapshot = _snapshot._replace(opacity=opacity, amount=amount)
            omui.M3dView.scheduleRefreshAllViews()
        return _snapshot is not None

    def tick(self):
        if not self.panel.z_offset.isChecked() or self.panel.viewport.mode is None:
            self.stop()
            return
        try:
            self.panel.sync_depth_display()
        except (RuntimeError, ValueError) as error:
            self.panel.z_offset.setChecked(False)
            cmds.warning(f"Retop Z-offset: {error}")

    def stop(self):
        global _snapshot
        self.timer.stop()
        self.clear_callbacks()
        _snapshot = None
        self.target_key = None
        self.topology = None
        self.isolate_panels.clear()
        self.next_panel_check = 0.
        self.restore_source()
        if self.transform is not None and cmds.objExists(self.transform):
            with without_undo():
                cmds.delete(self.transform)
            omui.M3dView.scheduleRefreshAllViews()
        self.shape = self.transform = None

    def suspend_for_save(self):
        global _snapshot
        self.timer.stop()
        _snapshot = None
        self.dirty = True
        self.restore_source()
