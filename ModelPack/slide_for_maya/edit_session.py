"""Keep one completed cut editable until selection or context changes."""
import json
from maya import cmds
from maya.api import OpenMaya as om
from .core import _mesh_fn

PENDING={}
NODE='modelPackSlideResult'
COMMAND='modelPackSetSlideResult'


def snapshot(mesh):
    fn=_mesh_fn(mesh)
    source=om.MFnDependencyNode(fn.object()).findPlug('outMesh',False).asMObject()
    data=om.MFnMeshData().create();om.MFnMesh().copy(source,data)
    om.MFnMeshData(data).copyObjectGroups(source)
    return data


def preview(state):
    """Create a disposable mesh from the source before this operation."""
    matrix = _mesh_fn(state['mesh']).dagPath().inclusiveMatrix()
    temp = cmds.createNode('transform', name='modelPackSlidePreview#')
    try:
        parent = om.MSelectionList().add(temp).getDependNode(0)
        om.MFnMesh().copy(state['base_mesh'], parent)
        cmds.xform(temp, worldSpace=True, matrix=list(matrix))
        assign_materials(temp, *state['base_materials'])
    except Exception:
        cmds.delete(temp)
        raise
    return temp


def materials(mesh):
    fn=_mesh_fn(mesh);shaders,ids=fn.getConnectedShaders(fn.dagPath().instanceNumber())
    return [om.MFnDependencyNode(shader).name() for shader in shaders],list(ids)


def assign_materials(mesh,shaders,ids):
    if not shaders:return
    fn=_mesh_fn(mesh);count=fn.numPolygons
    ids=list(ids)
    if not count or not ids:return
    if len(ids)<count:ids.extend([ids[-1]]*(count-len(ids)))
    elif len(ids)>count:ids=ids[:count]
    ids=[index if 0<=index<len(shaders) else 0 for index in ids]
    for index,shader in enumerate(shaders):
        faces=[face for face,assigned in enumerate(ids) if assigned==index]
        if not faces:continue
        if len(faces)==count:cmds.sets(mesh,e=True,forceElement=shader)
        else:cmds.sets([f'{mesh}.f[{face}]' for face in faces],e=True,forceElement=shader)


def _history_connection(mesh):
    """Insert before shading groupParts, avoiding a redundant identity node."""
    fn=_mesh_fn(mesh);shape=fn.dagPath().fullPathName()
    destination=shape+'.inMesh'
    source=cmds.connectionInfo(destination,sourceFromDestination=True)
    while source:
        node=source.split('.')[0]
        if cmds.nodeType(node)!='groupParts' or not cmds.attributeQuery(
                'inputGeometry',node=node,exists=True):break
        incoming=cmds.connectionInfo(node+'.inputGeometry',sourceFromDestination=True)
        if not incoming:break
        destination=node+'.inputGeometry';source=incoming
    tweaks=fn.findPlug('pnts',False)
    if source and not tweaks.numElements():return source,destination
    identity=cmds.polyMoveVertex(mesh,translate=(0,0,0),ch=True)[0]
    source=identity+'.output'
    downstream=cmds.listConnections(source,s=False,d=True,plugs=True) or []
    if not downstream:raise RuntimeError('Slide: не удалось вставить результат в историю.')
    return source,downstream[0]


def publish(state,data,shading,edges):
    from model_pack_modifiers import ensure_plugin,PLUGIN
    ensure_plugin(PLUGIN)
    mesh=state['mesh'];node=state.get('result_node')
    if node and (not cmds.objExists(node) or cmds.nodeType(node)!=NODE):node=None
    cmds.undoInfo(openChunk=True,chunkName='Slide Bevel' if state.get('bevel') else 'Clone Slide')
    try:
        if not node:
            source,destination=_history_connection(mesh)
            node=cmds.createNode(NODE)
            cmds.addAttr(node,ln='slideState',dt='string')
            cmds.connectAttr(source,node+'.inputMesh')
            cmds.connectAttr(node+'.outputMesh',destination,force=True)
        token=str(id(data));PENDING[token]=data
        try:getattr(cmds,COMMAND)(node,token)
        finally:PENDING.pop(token,None)
        _mesh_fn(mesh).getPoints()
        assign_materials(mesh,*shading)
        cmds.select([f'{mesh}.e[{edge}]' for edge in edges],r=True)
        info={key:state.get(key) for key in ('actual','mode','count','bias_percent','side','guide_index','direction')}
        info['row_spacing'] = state.get('row_spacing')
        info['result_selection']=selection_key()
        cmds.setAttr(node+'.slideState',json.dumps(info),type='string')
    finally:cmds.undoInfo(closeChunk=True)
    state['result_node']=node
    state['result_selection']=selection_key()


def selection_key():
    return tuple(sorted(om.MGlobal.getActiveSelectionList().getSelectionStrings()))


def clone_state(session):
    state={key:value for key,value in session.items() if key not in ('live','temp','guides','anchor','last_drag_point')}
    state.update(live=None,temp=None,multi_amount=None,side=None,guide_index=None)
    state['editing']=True
    state['base_amount']=session['actual']
    state['base_side']=session['side']
    if (session.get('bevel') and session['count'] > 1
            and session.get('row_spacing') is None):
        state['row_spacing'] = session['actual'] * session['bias_percent'] / 100.
    return state
