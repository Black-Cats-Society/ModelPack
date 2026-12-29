import os,sys
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
from slide_for_maya import core as c
cmds.undoInfo(state=True)
pts=[(-2,0,0),(0,0,0),(2,0,0),(-2,-1,0),(-.8,-1,0),(0,-1,0),(.8,-1,0),(2,-1,0),(-2,1,0),(0,1,0),(2,1,0)]
faces=[[0,3,4,1],[1,4,5],[1,5,6],[1,6,7,2],[0,1,9,8],[1,2,10,9]]
fn=om.MFnMesh()
fn.create([om.MPoint(*p) for p in pts],list(map(len,faces)),sum(faces,[]))
mesh=fn.fullPathName()
fn=c._mesh_fn(mesh)
ids=c._edges_for_pairs(fn,[(0,1),(1,2)])
cmds.select([mesh+'.e[%s]'%i for i in ids])
plans=[c.analyze_selection(i) for i in (0,1)]
side=next(i for i,p in enumerate(plans) if len(p.faces)==4)
print(plans[side])
for mode in ('uniform','relative'):
 c.apply(.2,side=side,clone=True,mode=mode)
 f=c._mesh_fn(mesh)
 print(f.numVertices,cmds.ls(sl=True,fl=True))
 assert f.numVertices==14 and len(cmds.ls(sl=True,fl=True))==2
 assert all(abs(f.getPoint(i).y+.2)<1e-5 for i in range(11,14))
 assert not cmds.polyInfo(mesh,nonManifoldEdges=True)
 cmds.undo()
 assert c._mesh_fn(mesh).numVertices==11
from slide_for_maya.multiple import apply_multiple
apply_multiple(.3,bevel=False,count=2,mode='uniform',side=side)
assert c._mesh_fn(mesh).numVertices==17
cmds.undo()
assert c._mesh_fn(mesh).numVertices==11
live=c.LiveEdit(c.analyze_selection(side),clone=True,mode='uniform',preview=True)
live.update(.05)
live.update(.35)
assert all(abs(c._mesh_fn(mesh).getPoint(i).y+.35)<1e-5 for i in range(11,14))
print('PASS')
maya.standalone.uninitialize()
