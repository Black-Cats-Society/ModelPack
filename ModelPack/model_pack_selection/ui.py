"""Maya entry points and a click-to-fill polygon region context."""
import math

from maya import cmds,mel
from maya.api import OpenMaya as om,OpenMayaUI as omui
from PySide6 import QtCore,QtGui,QtWidgets
from shiboken6 import isValid,wrapInstance
from model_pack_bevel.session import without_undo
from slide_for_maya.core import _mesh_fn
from . import core,path_mode,repeat

CONTEXT="modelPackSelectionRegionContext"
_BOUNDARIES={}
_IDENTITIES={}
_ANCHOR=None
_BUTTON=1
_MODIFIERS=None
_MOVED=False
_HOVER=None
_GROW_MODE=None
_GROW_IDENTITIES={}
_GROW_STATES={}
_ANGLE_MODE=None
ANGLE_DEFAULT=0
ANGLE_STEP=1
COMPONENT_MASKS={'vertex':'polymeshVertex','edge':'polymeshEdge','face':'polymeshFace'}


def _reset_growth():
    global _GROW_MODE,_GROW_IDENTITIES,_GROW_STATES
    _GROW_MODE=None;_GROW_IDENTITIES={};_GROW_STATES={}


def _growth_key(selection):
    return tuple((mesh,frozenset(faces)) for mesh,faces in sorted(selection.items()))


def targets(*,faces_only=False):
    result={}
    items=om.MGlobal.getActiveSelectionList()
    for i in range(items.length()):
        try:path,component=items.getComponent(i)
        except RuntimeError:continue
        if path.node().hasFn(om.MFn.kTransform):
            if faces_only:raise ValueError("Выберите полигоны для этой операции.")
            names=cmds.listRelatives(path.fullPathName(),shapes=True,noIntermediate=True,type="mesh",fullPath=True) or []
        elif path.node().hasFn(om.MFn.kMesh):names=[path.fullPathName()]
        else:continue
        if not component.isNull() and not component.hasFn(om.MFn.kMeshPolygonComponent):
            raise ValueError("Инструмент работает с полигонами. Выберите их в режиме F11.")
        if component.isNull() and faces_only:raise ValueError("Выберите полигоны для этой операции.")
        faces=set(om.MFnSingleIndexedComponent(component).getElements()) if not component.isNull() else set()
        for name in names:result.setdefault(name,set()).update(faces)
    if not result:raise ValueError("Выберите меш или его полигоны.")
    return result


def _apply(results,title,*,kind='face',configure=True):
    """All targets are preflighted before one native, undoable selection."""
    cmds.undoInfo(openChunk=True,chunkName=title)
    try:
        if configure:
            cmds.selectMode(component=True)
            cmds.selectType(allComponents=False);cmds.selectType(**{COMPONENT_MASKS[kind]:True})
            parents=[]
            for mesh in results:
                path=_mesh_fn(mesh).dagPath();path.pop();parents.append(path.fullPathName())
            if parents:cmds.hilite(parents,replace=True)
        suffix={'vertex':'vtx','edge':'e','face':'f'}[kind]
        faces=[mesh+f".{suffix}[{f}]" for mesh,ids in results.items() for f in sorted(ids)]
        if faces:cmds.select(faces,replace=True)
        else:cmds.select(clear=True)
    finally:cmds.undoInfo(closeChunk=True)


def path_targets():
    message='Path: выберите ровно две вершины, два ребра или два полигона одного меша.'
    items=om.MGlobal.getActiveSelectionList();target=None;kind=None;ids=set()
    kinds={om.MFn.kMeshVertComponent:'vertex',om.MFn.kMeshEdgeComponent:'edge',om.MFn.kMeshPolygonComponent:'face'}
    for index in range(items.length()):
        try:dag,component=items.getComponent(index)
        except RuntimeError:raise ValueError(message) from None
        if component.isNull() or not dag.node().hasFn(om.MFn.kMesh) or component.apiType() not in kinds:
            raise ValueError(message)
        name=dag.fullPathName();current=kinds[component.apiType()]
        if target is not None and (name!=target or kind!=current):raise ValueError(message)
        target=name;kind=current;ids.update(om.MFnSingleIndexedComponent(component).getElements())
    if len(ids)!=2:raise ValueError(message)
    return target,kind,sorted(ids)


def path():
    try:
        mesh,kind,(start,end)=path_targets()
        selected=core.shortest_path(_mesh_fn(mesh),kind,start,end)
        # Failed/ambiguous requests leave selection, context and Undo intact.
        shutdown()
        _apply({mesh:selected},'Selection Path',kind=kind)
        return True
    except (ValueError,RuntimeError) as error:
        cmds.warning('Выделение: '+str(error));return False


def toggle_path(window):
    if path_mode.enabled():path_mode.shutdown();return False
    shutdown()
    if cmds.currentCtx() not in path_mode.NATIVE_CONTEXTS:cmds.setToolTo('selectSuperContext')
    return path_mode.enable(window)


def path_enabled():return path_mode.enabled()


def grow(*,shrink=False,modifiers=None):
    global _GROW_MODE,_GROW_IDENTITIES,_GROW_STATES
    shutdown(clear_growth=False)
    try:
        modifiers=cmds.getModifiers() if modifiers is None else modifiers
        if modifiers&4 and modifiers&1:raise ValueError("Ctrl — широкое направление, Shift — узкое. Зажмите один из них.")
        kind,components=periodic_targets() if cmds.filterExpand(selectionMask=(31,32)) else ('face',{})
        if kind != 'face' and not modifiers&5:
            _reset_growth()
            results={mesh:repeat.grow_components(core.Mesh(mesh),ids,kind,shrink=shrink,
                     narrow=bool(modifiers&1) if modifiers&5 else None) for mesh,ids in components.items()}
            _apply(results,'Selection shrink' if shrink else 'Selection grow',kind=kind)
            return True
        if not modifiers&5:
            _reset_growth()
            # Use the same traversal as Maya's PolySelectTraverse, restoring
            # the user's persistent constraint settings afterwards.
            if not cmds.filterExpand(selectionMask=(31,32,34,35)):
                raise ValueError("Выберите компоненты меша.")
            original=om.MGlobal.getActiveSelectionList()
            state=cmds.polySelectConstraint(query=True,stateString=True)
            masks={31:1,32:0x8000,34:8,35:0x10}
            mask=next(kind for kind in masks if cmds.filterExpand(selectionMask=kind))
            with without_undo():
                try:
                    cmds.polySelectConstraint(disable=True)
                    cmds.polySelectConstraint(propagate=2 if shrink else 1,type=masks[mask])
                    selected=cmds.ls(selection=True,flatten=True,long=True) or []
                finally:
                    mel.eval(state);om.MGlobal.setActiveSelectionList(original)
            if selected:cmds.select(selected,replace=True)
            else:cmds.select(clear=True)
        else:
            selection=components or targets(faces_only=True)
            data={mesh:core.Mesh(mesh) for mesh in selection}
            identities={mesh:mesh_data.identity for mesh,mesh_data in data.items()}
            narrow=bool(modifiers&1);key=_growth_key(selection);mode=(kind,narrow)
            # Keep recent selections so Undo/Redo can resume the same axes.
            states=_GROW_STATES.copy() if mode==_GROW_MODE and identities==_GROW_IDENTITIES else {}
            if key not in states:states={}
            directions={mesh:dict(states.get(key,{}).get(mesh,{})) for mesh in selection}
            results={}
            for mesh,ids in selection.items():
                options=dict(narrow=narrow,shrink=shrink,directions=directions[mesh])
                results[mesh]=(core.grow(data[mesh],ids,**options) if kind=='face'
                               else repeat.grow_components(data[mesh],ids,kind,**options))
            _apply(results,"Selection shrink" if shrink else "Selection grow",kind=kind)
            states.setdefault(key,{mesh:{f:axis for f,axis in directions[mesh].items() if f in selection[mesh]}
                                   for mesh in selection})
            states[_growth_key(results)]={mesh:{f:directions[mesh][f] for f in faces} for mesh,faces in results.items()}
            while len(states)>32:states.pop(next(iter(states)))
            _GROW_MODE=mode;_GROW_IDENTITIES=identities;_GROW_STATES=states
        return True
    except (ValueError,RuntimeError) as error:
        cmds.warning("Выделение: "+str(error));return False


def periodic_targets():
    result={};kind=None
    kinds={om.MFn.kMeshVertComponent:'vertex',om.MFn.kMeshEdgeComponent:'edge',om.MFn.kMeshPolygonComponent:'face'}
    # A single Maya selection entry can contain both face and edge components
    # on one DAG object; getComponent alone exposes only one of those types.
    # Resolve its serialized component ranges separately before choosing a kind.
    names=om.MGlobal.getActiveSelectionList().getSelectionStrings()
    for name in names:
        try:
            item=om.MSelectionList();item.add(name);path,component=item.getComponent(0)
        except RuntimeError:raise ValueError('Выберите группу полигонов, рёбер или вершин.') from None
        if component.isNull() or component.apiType() not in kinds:raise ValueError('Выберите группу полигонов, рёбер или вершин.')
        current=kinds[component.apiType()]
        if kind is not None and current!=kind:raise ValueError('Выберите один тип компонентов: полигоны, рёбра или вершины.')
        kind=current
        if path.node().hasFn(om.MFn.kTransform):path.extendToShape()
        if not path.node().hasFn(om.MFn.kMesh):raise ValueError('Для повторения нужны компоненты полигонального меша.')
        fn=om.MFnMesh(path);indices=om.MFnSingleIndexedComponent(component)
        ids=range({'vertex':fn.numVertices,'edge':fn.numEdges,'face':fn.numPolygons}[kind]) if indices.isComplete else indices.getElements()
        result.setdefault(path.fullPathName(),set()).update(ids)
    if not result or not any(result.values()):raise ValueError('Выберите группу полигонов, рёбер или вершин.')
    return kind,result


def periodic(*,across=False,skip=1,targets=None):
    try:
        kind,selection=targets if targets is not None else periodic_targets()
        operation={'edge':repeat.edges,'face':repeat.faces,'vertex':repeat.vertices}[kind]
        results={mesh:operation(core.Mesh(mesh),ids,across=across,skip=skip) for mesh,ids in selection.items()}
        shutdown()
        _apply(results,"Selection repeat groups",kind=kind)
        return True
    except (ValueError,RuntimeError) as error:
        cmds.warning("Выделение: "+str(error));return False


def angle_threshold():
    return _ANGLE_MODE.angle if _ANGLE_MODE is not None else None


def angle_expansion_kind():
    return _ANGLE_MODE.kind if _ANGLE_MODE is not None else None


def set_angle_threshold(value):
    if _ANGLE_MODE is not None:
        _ANGLE_MODE.set_angle(value)


def _stop_angle():
    global _ANGLE_MODE
    mode,_ANGLE_MODE=_ANGLE_MODE,None
    if mode is not None:mode.close()


def angle_component_kind():
    state = path_mode.snapshot()
    kinds = {kind for _, kind in state.components}
    if any('.f[' in name for name in state.names):
        kinds.add('face')
    if kinds == {'face'}:
        return 'face'
    mode = angle_selection_mask_kind()
    if mode is not None:
        return mode
    if 'face' in kinds:
        return 'face'
    return state.last[1] if state.last else 'edge'


def angle_selection_mask_kind():
    """Read Maya's current pick mode, even while old components are selected."""
    scopes = []
    if cmds.selectMode(query=True, component=True):
        scopes.append({})
    if cmds.ls(hilite=True, head=1):
        scopes.append({'ocm': True})
    for scope in scopes:
        enabled = [kind for kind, mask in COMPONENT_MASKS.items()
                   if cmds.selectType(query=True, **scope, **{mask: True})]
        if len(enabled) == 1:
            return enabled[0]
    return None


def activate_angle(kind, finished, changed=None):
    global _ANGLE_MODE
    if kind is None and _ANGLE_MODE is not None:
        _stop_angle()
        return False
    kind=kind or angle_component_kind()
    shutdown()
    try:
        if cmds.currentCtx()!='selectSuperContext':
            cmds.setToolTo('selectSuperContext')
        _ANGLE_MODE=AngleMode(kind, finished, changed)
        _ANGLE_MODE.start()
        return True
    except (ValueError,RuntimeError) as error:
        _stop_angle()
        cmds.warning('Выбор по углу: '+str(error))
        return False


class AngleMode(QtCore.QObject):
    def __init__(self, kind, finished, changed):
        super().__init__()
        self.kind=kind
        self.finished=finished
        self.changed=changed
        self.angle=ANGLE_DEFAULT
        self.wheel_delta=0
        self.seeds={}
        self.results={}
        self.applying=False
        self.callbacks=[]
        self.pick_modifiers=0
        self.pick_timer=QtCore.QTimer(self)
        self.pick_timer.setSingleShot(True)
        self.pick_timer.timeout.connect(self.update_pick)
        self.finish_timer=QtCore.QTimer(self)
        self.finish_timer.setSingleShot(True)
        self.finish_timer.timeout.connect(self.finish)

    def start(self):
        from model_pack_hard_edges import selected_meshes
        state=path_mode.snapshot()
        self.seeds={mesh:ids for (mesh,kind),ids in state.components.items() if kind==self.kind}
        try:
            meshes=selected_meshes()
        except ValueError:
            meshes=[]
        self.apply(configure=True,meshes=meshes)
        self.callbacks.append(om.MEventMessage.addEventCallback('SelectionChanged',self.queue_pick))
        for event in ('ToolChanged','Undo','Redo'):
            self.callbacks.append(om.MEventMessage.addEventCallback(event,self.queue_finish))
        app=QtWidgets.QApplication.instance()
        if isinstance(app,QtWidgets.QApplication):
            app.installEventFilter(self)
        self.show_angle()

    def show_angle(self):
        if self.changed is not None:
            self.changed(self.angle)
        if not cmds.about(batch=True):
            hint=f'Угол ≤ {self.angle}° · Shift + колесо'
            if not self.seeds:
                hint+=' · Выберите компонент'
            cmds.inViewMessage(amg=hint,pos='midCenterTop',fade=True)

    def apply(self,*,configure=False,meshes=()):
        results={mesh:core.expand_by_angle(_mesh_fn(mesh),self.kind,ids,self.angle)
                 for mesh,ids in self.seeds.items() if ids}
        current={mesh:ids for (mesh,kind),ids in path_mode.snapshot().components.items() if kind==self.kind}
        if configure or results!=current:
            self.applying=True
            try:
                selection={mesh:results.get(mesh,set()) for mesh in meshes} if configure else results
                _apply(selection,'Select by Angle',kind=self.kind,configure=configure)
            finally:
                self.applying=False
        self.results=results

    def queue_pick(self,*_):
        if not self.applying and not self.finish_timer.isActive():
            self.pick_modifiers=cmds.getModifiers() or 0
            self.pick_timer.start(0)

    def update_pick(self):
        try:
            state=path_mode.snapshot()
            if state.last is not None and state.last[1] != self.kind:
                return
            picked={mesh:ids for (mesh,kind),ids in state.components.items() if kind==self.kind}
            if self.pick_modifiers&5:
                # Native additive selection also contains the last expanded patch.
                self.seeds={mesh:(self.seeds.get(mesh,set())&ids)|(ids-self.results.get(mesh,set()))
                            for mesh,ids in picked.items()}
            else:
                self.seeds=picked
            self.apply()
        except (RuntimeError,ValueError) as error:
            cmds.warning('Выбор по углу: '+str(error))
            self.queue_finish()

    def queue_finish(self,*_):
        if not self.applying:
            self.pick_timer.stop()
            self.finish_timer.start(0)

    def finish(self):
        _stop_angle()
        self.finished()

    def close(self):
        self.pick_timer.stop()
        self.finish_timer.stop()
        app=QtWidgets.QApplication.instance()
        if isinstance(app,QtWidgets.QApplication):
            app.removeEventFilter(self)
        for callback in self.callbacks:
            om.MMessage.removeCallback(callback)
        self.callbacks.clear()
        self.deleteLater()

    def eventFilter(self,target,event):
        if (event.type()!=QtCore.QEvent.Wheel or event.modifiers()!=QtCore.Qt.ShiftModifier
                or not event.angleDelta().y() or self.finish_timer.isActive()
                or path_mode.viewport_at_event(target,event)[1] is None):
            return False
        if self.pick_timer.isActive():
            self.pick_timer.stop()
            self.update_pick()
        self.wheel_delta+=event.angleDelta().y()
        steps=math.trunc(self.wheel_delta/120)
        self.wheel_delta-=steps*120
        self.set_angle(self.angle + steps * ANGLE_STEP)
        event.accept()
        return True

    def set_angle(self, value):
        angle = max(0, min(180, value))
        if angle!=self.angle and not self.finish_timer.isActive():
            self.angle=angle
            try:
                self.apply()
                self.show_angle()
            except (RuntimeError,ValueError) as error:
                cmds.warning('Выбор по углу: '+str(error))
                self.queue_finish()


def active():return cmds.currentCtx()==CONTEXT


def activate_region():
    global _BOUNDARIES,_IDENTITIES
    _stop_angle()
    path_mode.shutdown()
    _reset_growth()
    if active():shutdown();return False
    cmds.setToolTo("selectSuperContext")
    try:
        _BOUNDARIES=targets()
        _IDENTITIES={mesh:core.Mesh(mesh).identity for mesh in _BOUNDARIES}
        original=om.MGlobal.getActiveSelectionList()
        with without_undo():
            cmds.selectMode(component=True);cmds.selectType(allComponents=False);cmds.selectType(polymeshFace=True)
            parents=[]
            for mesh in _BOUNDARIES:
                path=_mesh_fn(mesh).dagPath();path.pop();parents.append(path.fullPathName())
            cmds.hilite(parents,replace=True)
            om.MGlobal.setActiveSelectionList(original)
        callbacks=dict(pressCommand=_press,dragCommand=_drag,releaseCommand=_release,finalize=_finalize,
                       space="screen",undoMode="none",cursor="crossHair")
        if cmds.draggerContext(CONTEXT,exists=True):cmds.draggerContext(CONTEXT,edit=True,**callbacks)
        else:cmds.draggerContext(CONTEXT,**callbacks)
        cmds.setToolTo(CONTEXT)
        _start_hover()
        cmds.inViewMessage(amg="ЛКМ — заполнить область · Shift — добавить · Ctrl — вычесть",pos="midCenterTop",fade=True)
        return True
    except (ValueError,RuntimeError) as error:
        _finalize();cmds.warning("Выделение: "+str(error));return False


def _pick(point,view=None):
    view=view or omui.M3dView.active3dView();origin,direction=om.MPoint(),om.MVector()
    view.viewToWorld(int(point[0]),int(point[1]),origin,direction)
    hits=[]
    for mesh in _BOUNDARIES:
        if not cmds.objExists(mesh):continue
        fn=_mesh_fn(mesh)
        if not fn.dagPath().isVisible():continue
        hit=fn.closestIntersection(om.MFloatPoint(origin),om.MFloatVector(direction),
                                   om.MSpace.kWorld,1e10,False,accelParams=fn.autoUniformGridParams())
        if hit is not None:hits.append((hit[1],mesh,hit[2]))
    if not hits:raise ValueError("Кликните по поверхности выбранного меша.")
    _,mesh,face=min(hits)
    return mesh,face


def _fill_patch(data,barrier,seed,selected,subtract):
    if not subtract:
        return core.region(data,barrier,seed)
    available=selected & (barrier if seed in barrier else selected-barrier)
    if seed not in available:return set()
    return next(patch for patch in core.components(available,data.neighbors) if seed in patch)


def _hole_meshes():
    from model_pack_hard_edges import selected_meshes
    try:
        return selected_meshes()
    except ValueError:
        return []


def _hole_edges(mesh):
    iterator = om.MItMeshEdge(_mesh_fn(mesh).dagPath())
    while not iterator.isDone():
        if iterator.onBoundary():
            yield iterator
        iterator.next()


def select_holes():
    kind = 'edge'
    modes = {'vertex': 'polymeshVertex', 'edge': 'polymeshEdge', 'face': 'polymeshFace'}
    enabled = [name for name, flag in modes.items() if cmds.selectType(query=True, **{flag: True})]
    if cmds.selectMode(query=True, component=True) and len(enabled) == 1:
        kind = enabled[0]
    else:
        last = path_mode.snapshot().last
        if last is not None:
            kind = last[1]
    results = {}
    for mesh in _hole_meshes():
        ids = set()
        for edge in _hole_edges(mesh):
            if kind == 'vertex':
                ids.update((edge.vertexId(0), edge.vertexId(1)))
            elif kind == 'face':
                ids.update(edge.getConnectedFaces())
            else:
                ids.add(edge.index())
        if ids:
            results[mesh] = ids
    if not results:
        cmds.warning('Отверстия: на выбранных мешах нет открытых контуров.')
        return False
    _apply(results, 'Select Holes', kind=kind)
    return True


class HoleOverlay:
    def __init__(self):
        from model_pack_draft.preview import WireOverlay
        self.preview = WireOverlay()
        self.preview.color = (241/255, 62/255, 72/255)
        self.jobs = []
        if not cmds.about(batch=True):
            self.jobs = [cmds.scriptJob(event=(event, self.update))
                         for event in ('SelectionChanged', 'Undo', 'Redo')]
        self.update()

    def update(self):
        points, lines = [], []
        for mesh in _hole_meshes():
            fn = _mesh_fn(mesh)
            if not fn.dagPath().isVisible():
                continue
            positions = fn.getPoints(om.MSpace.kWorld)
            for edge in _hole_edges(mesh):
                index = len(points)
                points.extend((om.MPoint(positions[edge.vertexId(0)]),
                               om.MPoint(positions[edge.vertexId(1)])))
                lines.append((index, index + 1))
        if lines:
            self.preview.points, self.preview.edges = points, lines
            self.preview.bind(None)
        else:
            self.preview.close()

    def close(self):
        for job in self.jobs:
            if cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job)
        self.preview.close()


def _visible_fill_faces(camera, mesh, faces, points, occluders):
    eye = camera.eyePoint(om.MSpace.kWorld)
    forward = camera.viewDirection(om.MSpace.kWorld).normal()
    near = camera.nearClippingPlane
    own = mesh.autoUniformGridParams()
    blockers = [(fn,fn.autoUniformGridParams()) for fn in occluders]
    for face, vertices in faces:
        center = om.MPoint(sum((om.MVector(points[v]) for v in vertices),om.MVector())/len(vertices))
        offset = center-eye
        depth = offset*forward
        if not near<depth<camera.farClippingPlane:continue
        origin = center-forward*(depth-near) if camera.isOrtho else eye+offset*(near/depth)
        toward = center-origin
        ray = om.MFloatVector(toward.normal())
        start = om.MFloatPoint(origin)
        hit = mesh.closestIntersection(start,ray,om.MSpace.kWorld,1e10,False,accelParams=own)
        if hit is None or hit[2]!=face:continue
        limit = hit[1]*(1-1e-5)
        if not any(fn.closestIntersection(start,ray,om.MSpace.kWorld,limit,False,
                                          accelParams=params) is not None for fn,params in blockers):
            yield vertices


class RegionHover:
    def __init__(self):
        from model_pack_draft.preview import WireOverlay
        self.data={mesh:core.Mesh(mesh) for mesh in _BOUNDARIES}
        self.preview=WireOverlay()
        self.key=None
        self.timer=QtCore.QTimer()
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.update)
        self.timer.start()

    def clear(self):
        if self.key is not None:
            self.preview.close()
            self.key=None

    def update(self):
        if not active() or QtWidgets.QApplication.mouseButtons():
            self.clear();return
        point=QtGui.QCursor.pos()
        hit=QtWidgets.QApplication.widgetAt(point)
        if hit is None:self.clear();return
        for panel in cmds.getPanel(type='modelPanel') or []:
            try:
                view=omui.M3dView.getM3dViewFromModelPanel(panel)
                widget=wrapInstance(int(view.widget()),QtWidgets.QWidget)
                if not isValid(widget):continue
                local=widget.mapFromGlobal(point)
                if not widget.rect().contains(local) or not (
                        widget is hit or widget.isAncestorOf(hit) or hit.isAncestorOf(widget)):
                    continue
                x=local.x()*view.portWidth()/widget.width()
                y=view.portHeight()-1-local.y()*view.portHeight()/widget.height()
                mesh,seed=_pick((x,y),view)
                subtract=bool(cmds.getModifiers()&4)
                selected=path_mode.snapshot().components.get((mesh,'face'),set()) if subtract else set()
                key=(panel,mesh,seed,subtract,frozenset(selected),
                     tuple(view.modelViewMatrix()),tuple(view.projectionMatrix()))
                if key==self.key:return
                data=self.data[mesh]
                patch=_fill_patch(data,_BOUNDARIES[mesh],seed,selected,subtract)
                if not patch:self.clear();return
                self.preview.points=data.fn.getPoints(om.MSpace.kWorld)
                occluders = []
                isolated = None
                if cmds.isolateSelect(panel,query=True,state=True):
                    group = cmds.isolateSelect(panel,query=True,viewObjects=True)
                    isolated = set()
                    for member in cmds.sets(group,query=True) or []:
                        node = member.split('.',1)[0]
                        isolated.update(cmds.ls(node,long=True) or [])
                        isolated.update(cmds.ls(node,dag=True,type='mesh',long=True) or [])
                for name in cmds.ls(dag=True,allPaths=True,type='mesh',long=True,noIntermediate=True,visible=True) or []:
                    if name!=mesh and (isolated is None or name in isolated):
                        fn = _mesh_fn(name)
                        if fn.dagPath().isVisible():occluders.append(fn)
                self.preview.faces=list(_visible_fill_faces(
                    om.MFnCamera(view.getCamera()),data.fn,
                    ((face,data.faces[face]) for face in sorted(patch)),self.preview.points,occluders))
                self.preview.edges=sorted({tuple(sorted((a,b))) for face in self.preview.faces
                                          for a,b in zip(face,face[1:]+face[:1])})
                self.preview.color=(1.,.38,.25) if subtract else (1.,.72,.18)
                self.preview.bind(view)
                self.key=key
                return
            except (ValueError,RuntimeError,TypeError):
                continue
        self.clear()

    def close(self):
        self.timer.stop()
        self.timer.deleteLater()
        self.preview.close()


def _start_hover():
    global _HOVER
    if not cmds.about(batch=True) and isinstance(QtWidgets.QApplication.instance(),QtWidgets.QApplication):
        _HOVER=RegionHover()


def _press():
    global _ANCHOR,_BUTTON,_MODIFIERS,_MOVED
    _ANCHOR=cmds.draggerContext(CONTEXT,query=True,anchorPoint=True)
    _BUTTON=cmds.draggerContext(CONTEXT,query=True,button=True)
    _MODIFIERS=cmds.getModifiers();_MOVED=False


def _drag():
    global _MOVED
    if _ANCHOR is not None:
        point=cmds.draggerContext(CONTEXT,query=True,dragPoint=True)
        if sum((a-b)**2 for a,b in zip(_ANCHOR[:2],point[:2]))>36:_MOVED=True


def _release():
    global _ANCHOR,_MODIFIERS
    anchor,_ANCHOR=_ANCHOR,None
    modifiers,_MODIFIERS=_MODIFIERS,None
    if anchor is None:return
    # A plain click may have no dragPoint update. Track actual drag events
    # and the pressed button rather than querying their release-time values.
    if _MOVED or _BUTTON!=1:return
    try:
        mesh,seed=_pick(anchor);data=core.Mesh(mesh)
        if data.identity!=_IDENTITIES[mesh]:
            raise ValueError("Сетка изменилась. Снова включите выделение области.")
        modifiers=cmds.getModifiers() if modifiers is None else modifiers
        subtract,keep=bool(modifiers&4),bool(modifiers&1)
        current={name:faces for (name,kind),faces in path_mode.snapshot().components.items() if kind=='face'}
        patch=_fill_patch(data,_BOUNDARIES[mesh],seed,current.get(mesh,set()),subtract)
        selection=[mesh+f'.f[{face}]' for face in sorted(patch)]
        if subtract:
            if selection:cmds.select(selection,deselect=True)
        elif keep:
            boundaries=[name+f'.f[{face}]' for name,faces in _BOUNDARIES.items() for face in sorted(faces)]
            cmds.select(boundaries+selection,add=True)
        else:
            cmds.select(selection,replace=True)
        if _HOVER is not None:_HOVER.clear()
    except (ValueError,RuntimeError) as error:cmds.warning("Выделение: "+str(error))


def _finalize():
    global _BOUNDARIES,_IDENTITIES,_ANCHOR,_BUTTON,_MODIFIERS,_MOVED,_HOVER
    if _HOVER is not None:_HOVER.close();_HOVER=None
    _BOUNDARIES={};_IDENTITIES={};_ANCHOR=None
    _BUTTON=1;_MODIFIERS=None;_MOVED=False


def shutdown(*,clear_growth=True):
    _stop_angle()
    path_mode.shutdown()
    if active():cmds.setToolTo("selectSuperContext")
    _finalize()
    if clear_growth:_reset_growth()

