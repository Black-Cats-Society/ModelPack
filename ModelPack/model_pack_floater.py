"""Curve-driven recessed floaters and the standard Model Pack settings panel."""
import json
import importlib
import math
from pathlib import Path
import weakref
from maya import cmds
from maya.api import OpenMaya as om,OpenMayaUI as omui
from PySide6 import QtCore,QtGui,QtWidgets
from shiboken6 import isValid
from model_pack_offset import transient,display_scale
from model_pack_paths import plugin_path
from model_pack_floater_geometry import DEFAULT_PROFILE,decode_profile,profile_value,sample,frame,build,OffsetError
from model_pack_floater_surface import Surface as Projector,world_mesh,build as build_surface
from model_pack_theme import owns_widget, show_cursor_panel, _confirm_modifiers, foreign_popup_open

TYPE='modelPackFloater'
PLUGIN=plugin_path(Path(__file__).with_name('model_pack_floater_node.py'))
SURFACE_TYPE='modelPackFloaterSurface'
SURFACE_PLUGIN=plugin_path(Path(__file__).with_name('model_pack_floater_surface_node.py'))
FIELDS=('openingWidth','height','skirtLength','surfaceOffset')
_HOST=None
_REFRESHED=False


def refresh_plugin():
    global _REFRESHED
    for plugin,kind,module_name,class_name in ((PLUGIN,TYPE,'model_pack_floater_node','FloaterNode'),
                                              (SURFACE_PLUGIN,SURFACE_TYPE,'model_pack_floater_surface_node','SurfaceNode')):
        if not cmds.pluginInfo(plugin,q=True,loaded=True):continue
        from model_pack_mesh_safety import ensure_cache_type,ensure_direction_type
        ensure_cache_type(kind);ensure_direction_type(kind)
        schema=om.MNodeClass(kind)
        if kind==SURFACE_TYPE and not schema.hasAttribute('junctionSupports'):
            flag=om.MFnNumericAttribute()
            attr=flag.create('junctionSupports','jsup',om.MFnNumericData.kBoolean,False)
            flag.hidden=True
            schema.addExtensionAttribute(attr)
        if not schema.hasAttribute('surfaceOffset'):
            schema.addExtensionAttribute(om.MFnUnitAttribute().create('surfaceOffset','soff',om.MFnUnitAttribute.kDistance,0.))
        if not schema.hasAttribute('profileCurve'):
            schema.addExtensionAttribute(om.MFnTypedAttribute().create('profileCurve','pfc',om.MFnData.kString,om.MFnStringData().create('')))
        module=importlib.import_module(module_name);importlib.reload(module)
        with transient():
            probe=cmds.createNode(kind,skipSelect=True)
            try:
                cls=type(om.MFnDependencyNode(om.MSelectionList().add(probe).getDependNode(0)).userNode())
                cls.compute=getattr(module,class_name).compute
                cls.setDependentsDirty=getattr(module,class_name).setDependentsDirty
                for node in cmds.ls(type=kind) or []:
                    if node!=probe:
                        # Prime a newly added persistent cache from an existing
                        # session's last-good plan without touching its inputs.
                        fn=om.MFnDependencyNode(om.MSelectionList().add(node).getDependNode(0))
                        plan=getattr(fn.userNode(),'last_plan',None)
                        if plan is not None:
                            from model_pack_mesh_safety import NAME,owned_copy
                            from model_pack_floater_geometry import mesh as plan_mesh
                            fn.findPlug(NAME,False).setMObject(owned_copy(plan_mesh(plan)))
                        if kind==SURFACE_TYPE:
                            plug=cmds.connectionInfo(node+'.surfaceMesh',sourceFromDestination=True)
                            if plug and not cmds.referenceQuery(node,isNodeReferenced=True):
                                _bind_surface(node,plug)
                            parents=cmds.listConnections(node+'.openingWidth',s=True,d=False) or []
                            if parents and cmds.nodeType(parents[0])==TYPE and not cmds.connectionInfo(node+'.flipDirection',isDestination=True):
                                cmds.connectAttr(parents[0]+'.flipDirection',node+'.flipDirection')
                            if parents and cmds.nodeType(parents[0])==TYPE and not cmds.connectionInfo(node+'.surfaceOffset',isDestination=True):
                                cmds.connectAttr(parents[0]+'.surfaceOffset',node+'.surfaceOffset')
                            if parents and cmds.nodeType(parents[0])==TYPE and not cmds.connectionInfo(node+'.profileCurve',isDestination=True):
                                cmds.connectAttr(parents[0]+'.profileCurve',node+'.profileCurve')
                        cmds.dgdirty(node)
            finally:cmds.delete(probe)
    _REFRESHED=True


def ensure_plugin(surface=False):
    global _REFRESHED
    for plugin in (PLUGIN,SURFACE_PLUGIN) if surface else (PLUGIN,):
        if not cmds.pluginInfo(plugin,q=True,loaded=True):cmds.loadPlugin(plugin,quiet=True);_REFRESHED=False
    if not _REFRESHED:refresh_plugin()


def values(node):return tuple(cmds.getAttr(node+'.'+name)/display_scale() for name in FIELDS)


def set_values(node,parameters):
    for name,value in zip(FIELDS,parameters):cmds.setAttr(node+'.'+name,value*display_scale())


class Source:
    def __init__(self,path,node=None):
        self.handle=om.MObjectHandle(path.node());self.instance=path.instanceNumber();self.existing=node
        self.hint=None;self.surface=None;self.flip=False
    def path(self):
        if not self.handle.isValid() or not self.handle.isAlive():raise ValueError('Floater: исходная кривая удалена.')
        paths=om.MDagPath.getAllPathsTo(self.handle.object())
        return next((p for p in paths if p.instanceNumber()==self.instance),paths[0])
    def points(self,width):
        if hasattr(self,"network"):return self.network,False
        path=self.path()
        attr=path.fullPathName()+'.floaterWalk'
        if cmds.objExists(attr):
            from model_pack_floater_surface import network_samples
            return network_samples(om.MFnNurbsCurve(path),path.inclusiveMatrix(),cmds.getAttr(attr))
        return sample(om.MFnNurbsCurve(path),path.inclusiveMatrix(),width)
    def normal(self,width):
        if self.hint is not None:return self.hint
        path=self.path();matrix=path.inclusiveMatrix();points,_=self.points(width)
        hint=om.MVector(0,1,0).transformAsNormal(matrix)
        origin,_,_,normal,_=frame(points,hint,strict=False)
        try:
            camera=omui.M3dView.active3dView().getCamera()
            if normal*(om.MPoint()*camera.inclusiveMatrix()-origin)<0:normal=-normal
        except (RuntimeError,ValueError):pass
        self.hint=tuple(normal.transformAsNormal(matrix.inverse()).normal())
        return self.hint


class Support:
    def __init__(self,path):self.handle=om.MObjectHandle(path.node());self.instance=path.instanceNumber()
    def path(self):
        if not self.handle.isValid() or not self.handle.isAlive():raise ValueError('Floater: опорная поверхность удалена.')
        paths=om.MDagPath.getAllPathsTo(self.handle.object())
        return next((p for p in paths if p.instanceNumber()==self.instance),paths[0])
    def plug(self):return self.path().fullPathName()+'.worldMesh[%d]'%self.instance
    def projector(self):
        path=self.path()
        fn=om.MFnDependencyNode(path.node())
        if fn.findPlug('displaySmoothMesh',False).asInt():
            return Projector(fn.findPlug('outSmoothMesh',False).asMObject(),path.inclusiveMatrix())
        return Projector(world_mesh(path))


def surface_helper(node):
    return next(iter(cmds.listConnections(node+'.openingWidth',s=False,d=True,type=SURFACE_TYPE) or []),None) if SURFACE_TYPE in cmds.allNodeTypes() and cmds.objExists(node) else None


def _support_from_plug(plug):
    paths=om.MDagPath.getAllPathsTo(om.MSelectionList().add(plug.split('.')[0]).getDependNode(0))
    return Support(next((p for p in paths if plug.endswith('[%d]'%p.instanceNumber())),paths[0]))


def _validation(source,points,closed,parameters):
    lift=parameters[3] if len(parameters)>3 else 0.
    parameters=parameters[:3]
    if source.surface:return build_surface(points,closed,*parameters,source.surface.projector(),reverse=source.flip,lift=lift)
    return build(points,closed,*parameters,om.MVector(source.normal(parameters[0])).transformAsNormal(source.path().inclusiveMatrix()),reverse=source.flip,lift=lift)


def _bind_surface(helper,plug,mode=None):
    # Pin the support representation. outSmoothMesh remains available in
    # cage display, so key 1/3 need not drive the construction history.
    shape=plug.split('.')[0]
    dest=helper+'.surfaceMesh'
    same=cmds.isConnected(plug,dest)
    setting=helper+'.previewMode'
    preview=helper+'.previewSurface'
    if not cmds.objExists(setting):
        cmds.addAttr(helper,ln='previewMode',at='short',hidden=True)
    if not cmds.objExists(preview):
        cmds.addAttr(helper,ln='previewSurface',dt='mesh',hidden=True,storable=False)
    driver=cmds.connectionInfo(setting,sourceFromDestination=True)
    if mode is None:
        mode=cmds.getAttr(setting) if same else cmds.getAttr(shape+'.displaySmoothMesh')
    if driver:
        cmds.disconnectAttr(driver,setting)
        cmds.addAttr(setting,edit=True,storable=True)
    if not same:cmds.connectAttr(plug,dest,force=True)
    if cmds.getAttr(setting)!=mode:cmds.setAttr(setting,mode)
    src=shape+'.outSmoothMesh'
    if mode:
        if not cmds.isConnected(src,preview):cmds.connectAttr(src,preview,force=True)
    else:
        previous=cmds.connectionInfo(preview,sourceFromDestination=True)
        if previous:cmds.disconnectAttr(previous,preview)


def attach_surface(node,target,support,source=None):
    ensure_plugin(surface=True);path=om.MSelectionList().add(target).getDagPath(0)
    if path.node().hasFn(om.MFn.kTransform):path.extendToShape()
    helper=cmds.createNode(SURFACE_TYPE,name='floaterSurface#',skipSelect=True)
    try:
        cmds.connectAttr(node+'.flipDirection',helper+'.flipDirection')
        for name in ('inputCurve','curveMatrix'):
            plug=(cmds.listConnections(node+'.'+name,s=True,d=False,plugs=True) or [None])[0]
            if not plug:raise ValueError('Floater: исходная кривая удалена.')
            cmds.connectAttr(plug,helper+'.'+name)
        for name in FIELDS+('profileCurve',):cmds.connectAttr(node+'.'+name,helper+'.'+name)
        _bind_surface(helper,support.plug())
        curve=cmds.connectionInfo(node+'.inputCurve',sourceFromDestination=True).split('.')[0]
        if hasattr(source,'network'):
            cmds.addAttr(helper,ln='splineCount',at='long',hidden=True,defaultValue=len(source.branches)+1)
            for i,branch in enumerate(source.branches):
                branch_path=branch.path()
                attr='branchCurve%d'%i
                cmds.addAttr(helper,ln=attr,dt='nurbsCurve',hidden=True,storable=False)
                cmds.connectAttr(branch_path.fullPathName()+'.worldSpace[%d]'%branch_path.instanceNumber(),helper+'.'+attr)
        if cmds.objExists(curve+'.floaterWalk'):
            cmds.addAttr(helper,ln='floaterWalk',dt='string',hidden=True)
            cmds.setAttr(helper+'.floaterWalk',cmds.getAttr(curve+'.floaterWalk'),type='string')
        if not cmds.getAttr(helper+'.valid'):raise ValueError(cmds.getAttr(helper+'.status'))
        cmds.connectAttr(helper+'.outputMesh',path.fullPathName()+'.inMesh',force=True)
        return helper
    except Exception:
        cmds.delete(helper);raise


def _from_node(node):
    sources=cmds.listConnections(node+'.inputCurve',s=True,d=False,plugs=True) or []
    if not sources:raise ValueError('Floater: у выбранного меша нет исходной кривой.')
    shape=sources[0].split('.')[0];paths=om.MDagPath.getAllPathsTo(om.MSelectionList().add(shape).getDependNode(0))
    matrix=cmds.listConnections(node+'.curveMatrix',s=True,d=False,plugs=True) or []
    path=next((p for p in paths if matrix and matrix[0].endswith('[%d]'%p.instanceNumber())),paths[0])
    source=Source(path,node);source.flip=bool(cmds.getAttr(node+'.flipDirection')) if cmds.objExists(node+'.flipDirection') else False;source.hint=tuple(cmds.getAttr(node+'.normalHint')[0])
    helper=surface_helper(node)
    if helper:
        plugs=cmds.listConnections(helper+'.surfaceMesh',s=True,d=False,plugs=True) or []
        if not plugs:raise ValueError('Floater: опорная поверхность удалена.')
        source.surface=_support_from_plug(plugs[0])
    return source


def _edge_components(fn,edges):
    """Keep regular chains native. Trace branched components with a return walk."""
    from collections import defaultdict
    links=defaultdict(list)
    for edge in sorted(edges):
        a,b=fn.getEdgeVertices(edge)
        links[a].append((b,edge));links[b].append((a,edge))
    unseen=set(links)
    while unseen:
        root=min(unseen)
        stack=[(root,iter(links[root]))];walk=[root];used=set()
        while stack:
            vertex,options=stack[-1]
            unseen.discard(vertex)
            for other,edge in options:
                if edge in used:continue
                used.add(edge);walk.append(other)
                stack.append((other,iter(links[other])))
                break
            else:
                stack.pop()
                if stack:walk.append(stack[-1][0])
        degree=max(len(links[v]) for v in walk)
        if degree>4:raise ValueError('Floater: максимум четыре ветви в одном стыке.')
        yield sorted(used),walk if degree>2 else None


def convert_selected_edges():
    """Native, undoable edge-to-curve conversion before the Floater preview."""
    from model_pack_edge_flow import chains
    original=cmds.ls(sl=True,long=True) or [];groups={};unsupported=False
    # A Maya selection-list entry can contain several component kinds while
    # getComponent() returns only the first. Resolve the canonical strings
    # individually so an edge/face mixture cannot silently lose its faces.
    for name in original:
        try:path,component=om.MSelectionList().add(name).getComponent(0)
        except (RuntimeError,TypeError):continue
        if component.isNull():continue
        if path.node().hasFn(om.MFn.kTransform):path.extendToShape()
        if not component.hasFn(om.MFn.kMeshEdgeComponent):
            if path.node().hasFn(om.MFn.kMesh):unsupported=True
            continue
        fn=om.MFnMesh(path);indexed=om.MFnSingleIndexedComponent(component)
        key=(om.MObjectHandle(path.node()).hashCode(),path.instanceNumber())
        if key not in groups:groups[key]=[om.MDagPath(path),set()]
        groups[key][1].update(range(fn.numEdges) if indexed.isComplete else indexed.getElements())
    if not groups:return []
    if unsupported:raise ValueError('Floater: выберите рёбра без полигонов и вершин.')
    plans=[];owners=set()
    # Validate every chain before creating anything, including the last mesh
    # of a multi-object selection.
    for path,edges in groups.values():
        fn=om.MFnMesh(path)
        edge_for_pair={frozenset(fn.getEdgeVertices(e)):e for e in edges}
        for component,walk in _edge_components(fn,edges):
            if walk:
                plans.append((path,component,walk))
                continue
            for vertices,closed in chains(fn,tuple(component)):
                pairs=list(zip(vertices,vertices[1:]))
                if closed:pairs.append((vertices[-1],vertices[0]))
                plans.append((path,[edge_for_pair[frozenset(pair)] for pair in pairs],None))
        owners.add(path.fullPathName());parent=om.MDagPath(path);parent.pop();owners.add(parent.fullPathName())
    if not plans:return []
    if not cmds.undoInfo(q=True,state=True):raise ValueError('Floater: включите Undo для преобразования рёбер.')
    retained=[name for name in original if '.e[' not in name and name.split('.')[0] not in owners]
    created=[];cmds.undoInfo(openChunk=True,chunkName='Floater Edges to Curves')
    try:
        for path,edges,walk in plans:
            if walk:
                fn=om.MFnMesh(path);scale=display_scale()
                points=[tuple(x*scale for x in tuple(fn.getPoint(i,om.MSpace.kWorld))[:3]) for i in walk]
                result=[cmds.curve(degree=1,point=points,name='floaterJunction#')]
            else:
                cmds.select([path.fullPathName()+'.e[%d]'%e for e in edges],replace=True)
                result=cmds.polyToCurve(degree=1,form=2,
                    constructionHistory=False,conformToSmoothMeshPreview=bool(cmds.getAttr(path.fullPathName()+'.displaySmoothMesh')),name='floaterEdgeCurve#') or []
            curves=[name for name in result if cmds.nodeType(name)=='transform' and
                    cmds.listRelatives(name,shapes=True,noIntermediate=True,type='nurbsCurve')]
            created.extend(curves)
            if len(curves)!=1:raise ValueError('Floater: не удалось преобразовать цепочку рёбер в кривую.')
            curve=curves[0]
            if walk:
                shape=cmds.listRelatives(curve,shapes=True,fullPath=True)[0]
                cmds.addAttr(shape,ln='floaterWalk',dt='string',hidden=True)
                cmds.setAttr(shape+'.floaterWalk',' '.join(map(str,walk)),type='string')
            cmds.addAttr(curve,longName='draftTarget',attributeType='message',hidden=True)
            cmds.connectAttr(path.fullPathName()+'.message',curve+'.draftTarget')
            cmds.addAttr(curve,longName='draftTargetInstance',attributeType='long',defaultValue=path.instanceNumber(),hidden=True)
        cmds.select(retained+created,replace=True)
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if created:cmds.undo()
        raise
    cmds.undoInfo(closeChunk=True)
    return created


def selected_sources(edge_curves=()):
    selected=om.MGlobal.getActiveSelectionList();result=[];seen=set();supports=[]
    for i in range(selected.length()):
        try:path=selected.getDagPath(i)
        except (RuntimeError,TypeError):continue
        names=[path.fullPathName()]
        if path.node().hasFn(om.MFn.kTransform):
            names=cmds.listRelatives(path.fullPathName(),allDescendents=True,fullPath=True,noIntermediate=True) or []
        for name in names:
            kind=cmds.nodeType(name);node=None
            if kind=='mesh':
                node=next((n for n in cmds.listHistory(name) or [] if cmds.nodeType(n)==TYPE),None)
                if node is None:
                    supports.append(Support(om.MSelectionList().add(name).getDagPath(0)));continue
                source=_from_node(node)
            elif kind=='nurbsCurve':
                node=next(iter(cmds.listConnections(name+'.local',s=False,d=True,type=TYPE) or []),None) if TYPE in cmds.allNodeTypes() else None
                if not node and SURFACE_TYPE in cmds.allNodeTypes():
                    for helper in cmds.listConnections(name+'.worldSpace',s=False,d=True,type=SURFACE_TYPE) or []:
                        if cmds.objExists(helper+'.splineCount'):
                            node=next(iter(cmds.listConnections(helper+'.openingWidth',s=True,d=False,type=TYPE) or []),None)
                            if node:break
                source=_from_node(node) if node else Source(om.MSelectionList().add(name).getDagPath(0))
            else:continue
            key=(source.handle.hashCode(),source.instance,node)
            if key not in seen:seen.add(key);result.append(source)
    if not result:raise ValueError('Floater: выделите кривую, цепочку рёбер или созданный Floater.')
    supports=list({(p.handle.hashCode(),p.instance):p for p in supports}.values())
    if len(supports)>1:raise ValueError('Floater: выберите кривую и один опорный меш.')
    for source in result:
        if supports:source.surface=supports[0]
        elif not source.existing:
            parent=cmds.listRelatives(source.path().fullPathName(),parent=True,fullPath=True)[0]
            if parent in edge_curves:source.surface=edge_support(source)
            if not source.surface:
                raise ValueError('Floater: выберите сплайн вместе с опорным мешем.')
    groups={}
    for source in result:
        if not source.existing and not cmds.objExists(source.path().fullPathName()+'.floaterWalk'):
            groups.setdefault(source.surface.plug(),[]).append(source)
    from model_pack_floater_surface import spline_networks
    for group in groups.values():
        samples=[src.points(.1) for src in group]
        if len(samples)==1 and len(samples[0][0])<4:continue
        for indices,net in spline_networks(samples,group[0].surface.projector()):
            main=group[indices[0]]
            main.network=net
            main.branches=[group[i] for i in indices[1:]]
            for branch in main.branches:result.remove(branch)
    return result


def edge_support(source):
    path=source.path();parent=om.MDagPath(path);parent.pop()
    for name in (path.fullPathName(),parent.fullPathName()):
        for attr in ('draftTarget',):
            if cmds.objExists(name+'.'+attr):
                plugs=cmds.listConnections(name+'.'+attr,s=True,d=False,shapes=True) or []
                if plugs:
                    target=om.MSelectionList().add(plugs[0]).getDagPath(0)
                    if target.node().hasFn(om.MFn.kMesh):
                        paths=om.MDagPath.getAllPathsTo(target.node())
                        instance=cmds.getAttr(name+'.draftTargetInstance') if cmds.objExists(name+'.draftTargetInstance') else target.instanceNumber()
                        return Support(next((p for p in paths if p.instanceNumber()==instance),target))
    return None


def create(source,parameters,preview=False):
    ensure_plugin();path=source.path();points,closed=source.points(parameters[0]);matrix=path.inclusiveMatrix()
    hint=(0,1,0) if source.surface else source.normal(parameters[0]);normal=om.MVector(hint).transformAsNormal(matrix)
    _validation(source,points,closed,parameters)
    result=node=helper=None
    try:
        base=path.fullPathName().split('|')[-2]
        result=cmds.createNode('transform',name='floaterPreview#' if preview else base+'_floater#',skipSelect=True)
        shape=cmds.createNode('mesh',parent=result,skipSelect=True)
        node=cmds.createNode(TYPE,name='floaterProfile#',skipSelect=True)
        cmds.connectAttr(path.fullPathName()+'.local',node+'.inputCurve')
        cmds.connectAttr(path.fullPathName()+'.worldMatrix[%d]'%path.instanceNumber(),node+'.curveMatrix')
        cmds.setAttr(node+'.normalHint',*hint,type='float3');cmds.setAttr(node+'.flipDirection',source.flip);set_values(node,parameters)
        cmds.connectAttr(node+'.outputMesh',shape+'.inMesh')
        cmds.addAttr(node,longName='floaterTarget',attributeType='message');cmds.connectAttr(result+'.message',node+'.floaterTarget')
        if source.surface:helper=attach_surface(node,result,source.surface,source)
        cmds.sets(result,e=True,forceElement='initialShadingGroup')
        center=frame(points,normal,strict=False)[0]
        cmds.xform(result,objectSpace=True,pivots=tuple(center[i]*display_scale() for i in range(3)))
        check=helper or node
        if not cmds.getAttr(check+'.valid'):raise ValueError(cmds.getAttr(check+'.status'))
        return result,node
    except Exception:
        for name in (result,node,helper):
            if name and cmds.objExists(name):cmds.delete(name)
        raise


class Session:
    def __init__(self,sources=None):
        if sources is None:
            created=convert_selected_edges()
            sources=selected_sources(cmds.ls(created,long=True) if created else ())
        self.sources=sources
        self.selection=om.MGlobal.getActiveSelectionList();self.records=[];self.closed=False
        first=self.sources[0]
        if first.existing:self.parameters=values(first.existing)
        else:
            points,closed=first.points(.1);scale=max(max(p[k] for p in points)-min(p[k] for p in points) for k in range(3))
            width=max(scale*.02,1e-5);self.parameters=(width,width*.3,width*.75,width*.03)
            if not first.surface:first.normal(width)
            # Start narrow enough for a tight bend; explicit user values are
            # subsequently validated without silently changing their sizes.
            for attempt in range(12):
                points,closed=first.points(self.parameters[0])
                try:_validation(first,points,closed,self.parameters);break
                except OffsetError:
                    if attempt==11:raise
                    self.parameters=tuple(v*.5 for v in self.parameters)
        try:
            with transient():
                ensure_plugin()
                for source in self.sources:
                    if source.existing:
                        node=source.existing;targets=cmds.listConnections(node+'.floaterTarget',s=True,d=False) or []
                        if not targets:raise ValueError('Floater: не найден выходной меш.')
                        helper=surface_helper(node)
                        old_plug=(cmds.listConnections(helper+'.surfaceMesh',s=True,d=False,plugs=True) or [None])[0] if helper else None
                        record=dict(source=source,node=node,target=targets[0],before=values(node),profile_before=cmds.getAttr(node+'.profileCurve') or '',new=False,
                                    surface_action=None,surface_before=old_plug,helper=helper,before_flip=bool(cmds.getAttr(node+'.flipDirection')))
                        self.records.append(record)
                        if old_plug:
                            _bind_surface(helper,old_plug)
                            record['before_mode']=cmds.getAttr(helper+'.previewMode')
                        if helper and (cmds.objExists(helper+'.floaterWalk') or cmds.objExists(helper+'.splineCount')):
                            record['supports_before']=cmds.getAttr(helper+'.junctionSupports')
                            if record['supports_before']:cmds.setAttr(helper+'.junctionSupports',False)
                        if source.surface:
                            if helper:
                                if not cmds.isConnected(source.surface.plug(),helper+'.surfaceMesh'):
                                    record['surface_action']='retarget';_bind_surface(helper,source.surface.plug())
                            else:
                                record['surface_action']='add';record['helper']=attach_surface(node,targets[0],source.surface)
                    else:
                        target,node=create(source,self.parameters,preview=True)
                        self.records.append(dict(source=source,node=node,target=target,before=None,new=True))
                om.MGlobal.setActiveSelectionList(self.selection)
        except Exception:self.cancel();raise
    def valid(self):
        errors=[]
        for record in self.records:
            try:record['source'].path()
            except ValueError as error:errors.append(str(error));continue
            try:
                if record['source'].surface:record['source'].surface.path()
            except ValueError as error:errors.append(str(error));continue
            node=surface_helper(record['node']) or record['node']
            if not cmds.objExists(node):errors.append('Floater: результат удалён.');continue
            if not cmds.getAttr(node+'.valid'):errors.append(cmds.getAttr(node+'.status') or 'Floater: некорректный контур.')
        return not errors,errors[0] if errors else ''
    def update(self,width,height,skirt,lift=None):
        if lift is None:lift=self.parameters[3]
        if self.closed:raise ValueError('Floater уже завершён.')
        if width<=0 or min(height,skirt,lift)<0 or any(not math.isfinite(v) for v in (width,height,skirt,lift)):raise ValueError('Floater: неверные размеры.')
        with transient():
            for record in self.records:set_values(record['node'],(width,height,skirt,lift))
        self.parameters=width,height,skirt,lift
        return self.valid()
    def set_profile(self,knots,steps=1):
        text=json.dumps(dict(knots=knots,steps=steps))
        with transient():
            for record in self.records:
                cmds.setAttr(record['node']+'.profileCurve',text,type='string')
        return self.valid()
    def set_direction(self,flip):
        if self.closed:raise ValueError('Floater уже завершён.')
        with transient():
            for record in self.records:
                record['source'].flip=bool(flip)
                cmds.setAttr(record['node']+'.flipDirection',bool(flip))
        return self.valid()
    def set_surface(self):
        if self.closed:raise ValueError('Floater уже завершён.')
        meshes=cmds.ls(selection=True,dag=True,objectsOnly=True,long=True,noIntermediate=True,type='mesh') or []
        if len(meshes)!=1:raise ValueError('Floater: выделите один опорный меш.')
        mesh=meshes[0]
        history=set(cmds.listHistory(mesh) or [])
        support=Support(om.MSelectionList().add(mesh).getDagPath(0))
        for r in self.records:
            if r['node'] in history or surface_helper(r['node']) in history:
                raise ValueError('Floater: результат не может служить собственной опорой.')
        changes=[]
        with transient():
            try:
                for r in self.records:
                    helper=surface_helper(r['node'])
                    if helper:
                        dest=helper+'.surfaceMesh'
                        old=cmds.connectionInfo(dest,sourceFromDestination=True)
                        if cmds.isConnected(support.plug(),dest):continue
                        changes.append((r,helper,old,cmds.getAttr(helper+'.previewMode')))
                        _bind_surface(helper,support.plug())
                        if not cmds.getAttr(helper+'.valid'):raise ValueError(cmds.getAttr(helper+'.status'))
                    else:
                        helper=attach_surface(r['node'],r['target'],support)
                        changes.append((r,helper,None,None))
            except Exception:
                for r,helper,old,mode in reversed(changes):
                    if old is None:
                        shape=cmds.listRelatives(r['target'],shapes=True,fullPath=True)[0]
                        cmds.connectAttr(r['node']+'.outputMesh',shape+'.inMesh',force=True)
                        cmds.delete(helper)
                    elif old:_bind_surface(helper,old,mode)
                    elif cmds.isConnected(support.plug(),helper+'.surfaceMesh'):
                        cmds.disconnectAttr(support.plug(),helper+'.surfaceMesh')
                raise
            for r,helper,old,mode in changes:
                r['helper']=helper
                if not r.get('surface_action'):r['surface_action']='add' if old is None else 'retarget'
            for source in self.sources:source.surface=support
        return support.path().partialPathName()
    def cleanup(self):
        with transient():
            for record in self.records:
                if record['new']:
                    for name in (record['target'],surface_helper(record['node']) if cmds.objExists(record['node']) else None,record['node']):
                        if name and cmds.objExists(name):cmds.delete(name)
                elif cmds.objExists(record['node']):
                    if record.get('surface_action')=='add':
                        if cmds.objExists(record['target']):
                            shape=cmds.listRelatives(record['target'],shapes=True,fullPath=True)[0]
                            cmds.connectAttr(record['node']+'.outputMesh',shape+'.inMesh',force=True)
                        if record['helper'] and cmds.objExists(record['helper']):cmds.delete(record['helper'])
                    elif record.get('surface_action')=='retarget' and cmds.objExists(record['helper']) and record['surface_before'] and cmds.objExists(record['surface_before']):
                        _bind_surface(record['helper'],record['surface_before'],record.get('before_mode'))
                    cmds.setAttr(record['node']+'.profileCurve',record['profile_before'],type='string')
                    set_values(record['node'],record['before'])
                    cmds.setAttr(record['node']+'.flipDirection',record['before_flip'])
                    if record.get('supports_before'):cmds.setAttr(record['helper']+'.junctionSupports',True)
    def cancel(self):
        if self.closed:return
        self.cleanup();self.closed=True
        try:
            with transient():om.MGlobal.setActiveSelectionList(self.selection)
        except RuntimeError:pass
    def commit(self):
        if self.closed:return []
        valid,error=self.valid()
        if not valid:raise ValueError(error)
        if not cmds.undoInfo(q=True,state=True):raise ValueError('Floater: включите Undo для применения.')
        profiles=[cmds.getAttr(r['node']+'.profileCurve') or '' for r in self.records]
        pending=[values(record['node']) for record in self.records]
        for source in self.sources:source.path()
        if all(r.get('supports_before',True) for r in self.records) and profiles==[r.get('profile_before') for r in self.records] and all(not r['new'] and not r.get('surface_action') and r['source'].flip==r['before_flip'] and all(abs(a-b)<1e-12 for a,b in zip(parameters,r['before'])) for r,parameters in zip(self.records,pending)):
            with transient():
                for r in self.records:
                    if r.get('supports_before'):cmds.setAttr(r['helper']+'.junctionSupports',True)
            self.closed=True;return [r['target'] for r in self.records]
        self.cleanup();changed=False;results=[];cmds.undoInfo(openChunk=True,chunkName='Floater')
        try:
            for record,parameters,profile in zip(self.records,pending,profiles):
                if record['new']:
                    target,node=create(record['source'],parameters);changed=True
                else:
                    target=record['target'];changed=True;set_values(record['node'],parameters)
                    cmds.setAttr(record['node']+'.flipDirection',record['source'].flip)
                    if record.get('surface_action')=='add':attach_surface(record['node'],target,record['source'].surface)
                    elif record.get('surface_action')=='retarget':_bind_surface(record['helper'],record['source'].surface.plug())
                active=node if record['new'] else record['node']
                cmds.setAttr(active+'.profileCurve',profile,type='string')
                helper=surface_helper(active)
                if helper and (cmds.objExists(helper+'.floaterWalk') or cmds.objExists(helper+'.splineCount')):
                    cmds.setAttr(helper+'.junctionSupports',True)
                if not cmds.getAttr((helper or active)+'.valid'):raise ValueError(cmds.getAttr((helper or active)+'.status'))
                results.append(target)
            cmds.select(results,replace=True)
        except Exception:
            cmds.undoInfo(closeChunk=True)
            if changed:cmds.undo()
            self.closed=True;raise
        cmds.undoInfo(closeChunk=True);self.closed=True
        from model_pack_repeat import remember
        remember('Floater', repeat_floater, pending[0], self.sources[0].flip, profiles[0])
        return results


def repeat_floater(parameters, flip, profile=''):
    from model_pack_draft.core import transaction
    # Conversion of selected edge chains and creation of their floaters are
    # one Repeat Last action, including rollback when the sizes do not fit.
    with transaction('Repeat Floater'):
        session = Session()
        try:
            session.set_direction(flip)
            session.update(*parameters)
            if profile:
                curve=decode_profile(profile)
                session.set_profile(curve,curve.steps)
            return session.commit()
        finally:
            if not session.closed:
                session.cancel()


def active():return _HOST is not None and not _HOST.stopped


def shutdown(apply=False):
    global _HOST
    host,_HOST=_HOST,None
    if host is not None and isValid(host):host.stop(apply)


def toggle(window):
    global _HOST
    if active() and _HOST.window() is window:shutdown(apply=True);return
    shutdown();window._prepare_tool('floater');_HOST=Host(window)
    try:_HOST.start()
    except Exception as error:shutdown();cmds.warning(str(error))


def set_button(window,checked):
    window.floater_button.setChecked(checked)
    window.floater_button.setIcon(QtGui.QIcon(str(Path(__file__).resolve().parent/'icons'/('floater_active.svg' if checked else 'floater.svg'))))


def sync(window):
    checked=active() and _HOST.window() is window
    if window.floater_button.isChecked()!=checked:set_button(window,checked)


class Host(QtCore.QObject):
    def __init__(self,window):
        super().__init__(window);self.window_ref=weakref.ref(window);self.session=None;self.panel=None;self.stopped=False;self.callbacks=[]
        self.compact_size=QtCore.QSize(window.size());self.drag=None
        self.history=None;self.undo_group=None
    def window(self):
        value=self.window_ref();return value if value is not None and isValid(value) else None
    def start(self):
        from model_pack_theme import UndoGroup
        self.undo_group=UndoGroup('Floater')
        self.session=Session();window=self.window();self.panel=QtWidgets.QWidget(window);self.panel.setObjectName('modelPackFloaterSettings')
        layout=QtWidgets.QVBoxLayout(self.panel);layout.setContentsMargins(0,5,0,0);layout.setSpacing(5);self.fields={}
        field_width=max(106,self.panel.fontMetrics().horizontalAdvance('0000,000000')+30)
        for label,name,value in zip(('Opening Width','Height','Skirt','Surface Offset'),FIELDS,self.session.parameters):
            row=QtWidgets.QHBoxLayout();row.addWidget(QtWidgets.QLabel(label,self.panel))
            if label=='Height':
                self.flip=QtWidgets.QToolButton(self.panel)
                self.flip.setText('F');self.flip.setCheckable(True)
                self.flip.setFixedSize(26,26)
                self.flip.setToolTip('Flip Direction')
                self.flip.setStyleSheet('QToolButton{min-height:24px;min-width:24px;max-height:24px;max-width:24px;padding:0;margin:0;border:1px solid #676767;border-radius:5px;font-weight:bold;} QToolButton:checked{background:#d3e4dd;color:#222;} QToolButton:hover{border-color:#d3e4dd;}')
                row.addWidget(self.flip,0,QtCore.Qt.AlignVCenter)
            field=QtWidgets.QDoubleSpinBox(self.panel);field.setFixedWidth(field_width);field.setObjectName('floater'+name);field.setDecimals(6 if name=='surfaceOffset' else 3)
            field.setRange(.001 if name=='openingWidth' else 0.,1000000.);field.setKeyboardTracking(False)
            field.setSingleStep(max(value*display_scale()*.05,.001));field.setValue(value*display_scale());row.addWidget(field);layout.addLayout(row)
            if name=='surfaceOffset':
                field.setSingleStep(.0001)
                field.setToolTip('Минимальный зазор над опорой. Floater автоматически компенсирует прогиб между вершинами и поднимает профиль вместе с юбкой.')
            field.valueChanged.connect(self.change);self.fields[name]=field
        from model_pack_surface_fit_ui import Ramp
        row=QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel('Profile   ·   Center → Edge',self.panel))
        reset=QtWidgets.QPushButton('Reset',self.panel)
        reset.setAutoDefault(False);row.addWidget(reset)
        self.profile=Ramp(self.panel)
        self.profile.interpolator=profile_value
        saved=cmds.getAttr(self.session.records[0]['node']+'.profileCurve')
        curve=decode_profile(saved)
        self.profile.knots=[list(p) for p in curve]
        self.steps=QtWidgets.QSpinBox(self.panel)
        self.steps.setFixedWidth(field_width)
        self.steps.setRange(1,6)
        steps_row=QtWidgets.QHBoxLayout()
        steps_row.addWidget(QtWidgets.QLabel('Relief Steps',self.panel))
        self.steps.setToolTip('Число сегментов между точками профиля и на торцах. Ширина и деления юбки сохраняются.')
        self.steps.setValue(curve.steps)
        self.steps.valueChanged.connect(self.change_profile)
        steps_row.addWidget(self.steps)
        layout.addLayout(steps_row)
        layout.addLayout(row)
        self.profile.changed.connect(self.change_profile)
        self.profile.setToolTip('Слева — центр, справа — юбка. ЛКМ добавляет и перемещает точки, ПКМ удаляет.')
        reset.clicked.connect(self.reset_profile)
        layout.addWidget(self.profile)
        self.flip.setToolTip('Включено — выпуклый профиль. Выключено — канавка.')
        self.flip.setChecked(self.session.sources[0].flip)
        self.flip.toggled.connect(self.change_direction)
        self.hint=QtWidgets.QLabel('Shift + LMB — Width\nShift + Ctrl + LMB — Height\nShift + Alt + LMB — Skirt\nEnter — Apply · Esc — Cancel',self.panel)
        self.hint.setWordWrap(True);self.hint.setAlignment(QtCore.Qt.AlignCenter);self.hint.setStyleSheet('color:#a4adb7;font-size:10px;');layout.addWidget(self.hint)
        self.surface_label=QtWidgets.QLabel(self.panel);self.surface_label.setWordWrap(True)
        supports=[s.surface.path().partialPathName() for s in self.session.sources if s.surface]
        self.surface_label.setText('Surface: '+', '.join(dict.fromkeys(supports)) if supports else 'Free Curve · Select curve + mesh to fit a surface')
        layout.addWidget(self.surface_label)
        pick=QtWidgets.QPushButton('Set Surface',self.panel)
        pick.setToolTip('Выделите опорный меш в сцене и нажмите Set Surface для всех редактируемых Floater.')
        pick.setAutoDefault(False);pick.clicked.connect(self.pick_surface);layout.addWidget(pick)
        self.status=QtWidgets.QLabel(self.panel);self.status.setWordWrap(True);self.status.setStyleSheet('color:#ef9a63;');layout.addWidget(self.status)
        row=QtWidgets.QHBoxLayout();self.apply_button=QtWidgets.QPushButton('Apply',self.panel);self.cancel_button=QtWidgets.QPushButton('Cancel',self.panel)
        for button in (self.apply_button,self.cancel_button):button.setMinimumHeight(30);button.setAutoDefault(False);row.addWidget(button)
        self.apply_button.setProperty('primary',True);self.apply_button.clicked.connect(lambda:shutdown(apply=True));self.cancel_button.clicked.connect(lambda:shutdown())
        layout.addLayout(row);show_cursor_panel(window,self.panel,'Floater');set_button(window,True)
        self.timer=QtCore.QTimer(self);self.timer.setInterval(180);self.timer.timeout.connect(self.poll);self.timer.start()
        self.callbacks=[om.MSceneMessage.addCallback(kind,lambda *_:shutdown()) for kind in (om.MSceneMessage.kBeforeNew,om.MSceneMessage.kBeforeOpen)]
        QtWidgets.QApplication.instance().installEventFilter(self);self.poll();window.layout().activate();window.resize(window.width(),window.sizeHint().height())
        if any(abs(self.fields[name].value()-value*display_scale())>1e-9 for name,value in zip(FIELDS,self.session.parameters)):self.change()
        from model_pack_theme import PreviewHistory
        def restore():
            self.session.set_direction(self.flip.isChecked());self.change()
        self.history=PreviewHistory(self,tuple(self.fields[name] for name in FIELDS)+(self.flip,),restore)
    def reset_profile(self,*_):
        self.profile.knots=[list(p) for p in DEFAULT_PROFILE]
        self.change_profile()
    def change_profile(self,*_):
        if self.stopped:return
        self.profile.knots[0]=[0.,1.]
        self.profile.knots[-1]=[1.,0.]
        self.profile.update()
        self.session.set_profile(self.profile.knots,self.steps.value())
        self.poll()
    def pick_surface(self,*_):
        if self.stopped:return
        try:
            name=self.session.set_surface()
            self.surface_label.setText('Surface: '+name)
            self.poll();cmds.refresh(currentView=True)
        except (ValueError,RuntimeError) as error:cmds.warning(str(error))
    def change(self,*_):
        if self.stopped:return
        try:self.session.update(*(self.fields[name].value()/display_scale() for name in FIELDS));self.poll()
        except (ValueError,RuntimeError) as error:self.status.setText(str(error));self.apply_button.setEnabled(False)
    def change_direction(self,value):
        if self.stopped:return
        try:self.session.set_direction(value);self.poll()
        except (ValueError,RuntimeError) as error:self.status.setText(str(error));self.apply_button.setEnabled(False)
    def poll(self):
        if self.stopped:return
        valid,error=self.session.valid();self.apply_button.setEnabled(valid);self.status.setText(error);self.status.setVisible(bool(error))
    def begin_drag(self,point,name):
        if self.history:self.history.begin()
        scale=max(field.value() for field in self.fields.values())
        self.drag=dict(anchor=point,name=name,start=self.fields[name].value(),scale=max(scale,.001),axis=None)
    def move_drag(self,point):
        drag=self.drag;delta=(point.x()-drag['anchor'].x(),drag['anchor'].y()-point.y())
        if drag['axis'] is None:
            if max(map(abs,delta))<3:return
            drag['axis']=0 if abs(delta[0])>=abs(delta[1]) else 1
        self.fields[drag['name']].setValue(drag['start']+delta[drag['axis']]*drag['scale']/200.)
    def finish_drag(self,cancel=False):
        drag,self.drag=self.drag,None
        if drag is None:return
        if cancel:self.fields[drag['name']].setValue(drag['start'])
        if self.history:self.history.end()
    def eventFilter(self,target,event):
        if self.stopped:return False
        kind=event.type()
        if self.drag is not None:
            if kind==QtCore.QEvent.MouseMove:
                if event.buttons()&QtCore.Qt.LeftButton:self.move_drag(event.globalPosition().toPoint())
                else:self.finish_drag()
                return True
            if kind==QtCore.QEvent.MouseButtonRelease and event.button()==QtCore.Qt.LeftButton:
                self.move_drag(event.globalPosition().toPoint())
                self.finish_drag()
                return True
            if kind==QtCore.QEvent.MouseButtonPress and event.button()!=QtCore.Qt.LeftButton:self.finish_drag()
            if kind==QtCore.QEvent.KeyPress and event.key()==QtCore.Qt.Key_Escape and not foreign_popup_open():shutdown();return True
            if kind==QtCore.QEvent.KeyRelease and event.key() in (QtCore.Qt.Key_Shift,QtCore.Qt.Key_Control,QtCore.Qt.Key_Alt):self.finish_drag();return True
            if kind in (QtCore.QEvent.ApplicationDeactivate,QtCore.QEvent.WindowDeactivate):self.finish_drag()
        if isinstance(target,(QtWidgets.QLineEdit,QtWidgets.QAbstractSpinBox,QtWidgets.QTextEdit,QtWidgets.QPlainTextEdit)):return False
        if kind in (QtCore.QEvent.MouseButtonPress,QtCore.QEvent.MouseButtonDblClick) and event.button()==QtCore.Qt.LeftButton:
            name={QtCore.Qt.ShiftModifier:'openingWidth',
                  QtCore.Qt.ShiftModifier|QtCore.Qt.ControlModifier:'height',
                  QtCore.Qt.ShiftModifier|QtCore.Qt.AltModifier:'skirtLength'}.get(event.modifiers())
            if name:
                from model_pack_tube_viewport import viewport_widget
                point=event.globalPosition().toPoint()
                if viewport_widget(target,point) is not None:self.begin_drag(point,name);return True
        if kind not in (QtCore.QEvent.KeyPress,QtCore.QEvent.ShortcutOverride) or foreign_popup_open():return False
        key=event.key()
        if key in (QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter):
            if not _confirm_modifiers(event):return False
        elif event.modifiers()!=QtCore.Qt.NoModifier:return False
        # Keys reach the QWindow first; isAncestorOf(non-widget) can abort Maya inside shiboken.
        if not isinstance(target,QtWidgets.QWidget):return False
        window=self.window();belongs=window is not None and (target is window or window.isAncestorOf(target) or owns_widget(target, window))
        if not belongs:
            from model_pack_tube_viewport import viewport_widget
            belongs=viewport_widget(target,QtGui.QCursor.pos()) is not None
        if not belongs:return False
        if key not in (QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter,QtCore.Qt.Key_Escape):return False
        if event.type()==QtCore.QEvent.KeyPress and not event.isAutoRepeat():
            if key==QtCore.Qt.Key_Escape:shutdown()
            elif self.apply_button.isEnabled():shutdown(apply=True)
        event.accept();return True
    def stop(self,apply=False):
        if self.stopped:return
        self.finish_drag()
        if self.history:self.history.close()
        self.stopped=True
        if hasattr(self,'timer'):self.timer.stop()
        app=QtWidgets.QApplication.instance()
        if app:app.removeEventFilter(self)
        for callback in self.callbacks:om.MMessage.removeCallback(callback)
        self.callbacks=[]
        try:
            if self.session:
                if apply:
                    try:self.session.commit()
                    except Exception as error:self.session.cancel();cmds.warning(str(error))
                else:self.session.cancel()
        finally:
            if self.undo_group:self.undo_group.close();self.undo_group=None
            window=self.window()
            if self.panel is not None and isValid(self.panel):
                self.panel.hide()
                if window is not None:window.layout().removeWidget(self.panel)
                self.panel.deleteLater()
            if window is not None:
                if window._active_tool=='floater':window._active_tool=None
                set_button(window,False);window.layout().activate();window.resize(self.compact_size)
            self.deleteLater()
