"""Scene-owned Control Curve bindings, independent of preview/UI lifetimes."""
import json
from pathlib import Path
import numpy as np
from maya import cmds
from maya.api import OpenMaya as om
from recurve_controls import curve_data,parameters,dag_path

NODE_TYPE='modelPackControlCurve'
PLUGIN=Path(__file__).with_name('model_pack_curve_nodes.py')


def topology(fn):
    return [list(values) for values in fn.getVertices()]


def definition(session):
    base=om.MFnMesh(session.control_base);points=base.getPoints()
    result=dict(version=1,topology=topology(base),rows=session.control_ids,
                parameters=[parameters([tuple(points[v])[:3] for v in row]) for row in session.control_ids],
                align=session.align_to_curve,baselines=[],region=None,offsets=None)
    for guide in session.controls.guides:
        fn=guide['fn']
        result['baselines'].append(dict(cvs=[tuple(p)[:3] for p in fn.cvPositions()],
            knots=list(fn.knots()),degree=fn.degree,closed=guide['periodic']))
    if session.face_region is not None:
        region=session.face_region
        result['region']={name:(getattr(region,name).tolist() if isinstance(getattr(region,name),np.ndarray)
                                else list(getattr(region,name))) for name in
            ('vertices','boundary','interior','diagonal','ii','ij','iw','bi','bj','bw')}
    return result


def prepare(text):
    state=json.loads(text)
    if state['version']!=1:raise ValueError('Unsupported saved Control Curve binding.')
    state['curves']=[curve_data(b['cvs'],b['knots'],b['degree'],b['closed']) for b in state['baselines']]
    if state['offsets'] is not None:state['offsets']=np.asarray(state['offsets'],dtype=float)
    if state['region'] is not None:
        from recurve_faces import FaceRegion
        region=FaceRegion.__new__(FaceRegion)
        for name,value in state['region'].items():
            setattr(region,name,np.asarray(value,dtype=np.int32 if name in ('interior','ii','ij','bi','bj') else float)
                    if name not in ('vertices','boundary') else value)
        region.previous=np.zeros((len(region.interior),3));state['region']=region
    return state


def evaluate(source,state,curves,matrices,envelope=1.):
    """The preview's delta binding with stored samples and harmonic face weights."""
    fn=om.MFnMesh(source)
    # Changed upstream topology must not address unrelated/new vertex IDs.
    if topology(fn)!=state['topology']:return source
    points=fn.getPoints();delta=np.zeros((len(points),3));counts=np.zeros(len(points))
    offsets=state['offsets']
    if offsets is not None:
        for v,p in enumerate(offsets):points[v]+=om.MVector(*p)
    face_mode=state['region'] is not None
    for index,(row,ts,(_,baseline)) in enumerate(zip(state['rows'],state['parameters'],state['curves'])):
        current=curves[index]
        if current is None:continue
        curve=om.MFnNurbsCurve(current);lo,hi=curve.knotDomain;start,end=baseline.knotDomain
        ids=row[:-1] if row[0]==row[-1] else row
        for vertex,t in zip(ids,ts):
            point=curve.getPointAtParam(lo+t*(hi-lo))*matrices[index]
            original=(points[vertex] if state['align'] and not face_mode else baseline.getPointAtParam(start+t*(end-start)))
            value=point-original
            if face_mode:
                delta[vertex]+=tuple(value);counts[vertex]+=1
            else:delta[vertex]=tuple(value)
    if face_mode:
        border=state['region'].boundary
        delta[border]/=np.maximum(counts[border,None],1.)
        delta=state['region'].spread(delta)
    delta*=envelope
    moved=np.flatnonzero(np.any(np.abs(delta)>1e-8,axis=1))
    if not len(moved) and (offsets is None or not np.any(offsets)):return source
    for vertex in moved:points[int(vertex)]+=om.MVector(*delta[vertex])
    from recurve import copy_mesh_data
    output=copy_mesh_data(source)
    out=om.MFnMesh(output);out.setPoints(points)
    # Preserve authored locks elsewhere, matching the temporary preview.
    iterator=om.MItMeshVertex(output);unlock=[]
    for vertex in moved:
        iterator.setIndex(int(vertex))
        for face in iterator.getConnectedFaces():
            corner=list(out.getPolygonVertices(face)).index(vertex)
            if out.isNormalLocked(out.getFaceNormalIds(face)[corner]):
                unlock.append(int(vertex));break
    if unlock:out.unlockVertexNormals(unlock)
    return output


class SavedBinding:
    def __init__(self,session):
        if not cmds.pluginInfo(PLUGIN.stem,q=True,loaded=True):cmds.loadPlugin(str(PLUGIN),quiet=True)
        controls=session.controls;paths=controls.paths()
        if paths is None:raise ValueError('Control curves are missing. Undo their deletion before saving.')
        self.base=session.control_base
        state=definition(session);self.modifier=om.MDGModifier();self.connected=False
        self.node=self.modifier.createNode(NODE_TYPE);self.modifier.renameNode(self.node,'modelPackControlCurve#')
        node=om.MFnDependencyNode(self.node)
        destination=om.MFnDependencyNode(dag_path(session.path).node()).findPlug('inMesh',False)
        # Keep older saved curves and ordinary modeling history live when the
        # vertex topology is unchanged. Bake only the preview's local offsets.
        source=None
        from recurve_colors import same_colors
        for candidate in session.source.upstream:
            if candidate==session.source.output:continue
            data=candidate.asMObject()
            if not data.isNull() and topology(om.MFnMesh(data))==state['topology']:
                if not same_colors(om.MFnMesh(self.base),om.MFnMesh(data)):continue
                source=candidate
                a=om.MFnMesh(self.base).getPoints();b=om.MFnMesh(data).getPoints()
                state['offsets']=[tuple(x-y) for x,y in zip(a,b)];break
        if source is None:source=session.source.output
        self.modifier.newPlugValueString(node.findPlug('binding',False),json.dumps(state,separators=(',',':')))
        self.modifier.connect(source,node.findPlug('inputMesh',False))
        for old in destination.connectedTo(True,False):self.modifier.disconnect(old,destination)
        self.modifier.connect(node.findPlug('outputMesh',False),destination)
        mesh_transform=om.MFnDependencyNode(dag_path(session.path).transform())
        self.modifier.connect(mesh_transform.findPlug('worldInverseMatrix',False).elementByLogicalIndex(0),
                              node.findPlug('meshInverseMatrix',False))
        for index,path in enumerate(paths):
            shape=om.MFnDependencyNode(path.node())
            self.modifier.connect(shape.findPlug('local',False),node.findPlug('controlCurve',False).elementByLogicalIndex(index))
            self.modifier.connect(shape.findPlug('worldMatrix',False).elementByLogicalIndex(0),
                                  node.findPlug('curveMatrix',False).elementByLogicalIndex(index))

    def redo(self):
        if not self.connected:
            try:self.modifier.doIt()
            except Exception:
                self.modifier.undoIt();raise
            self.connected=True

    def undo(self):
        if self.connected:self.modifier.undoIt();self.connected=False

    def validate(self,path,expected):
        from recurve import mesh_plug
        output=mesh_plug(path,'outMesh').asMObject()
        if output.isNull():raise RuntimeError('Could not evaluate the saved control curves.')
        actual=om.MFnMesh(output);before=om.MFnMesh(expected)
        if topology(actual)!=topology(before):raise RuntimeError('Saved curves changed the mesh topology.')
        a=actual.getPoints();b=before.getPoints()
        span=max((p-b[0]).length() for p in b)
        if max((p-q).length() for p,q in zip(a,b))>max(1e-5,span*1e-6):
            raise RuntimeError('Saved curves did not match the current preview. The live editor was kept open.')
