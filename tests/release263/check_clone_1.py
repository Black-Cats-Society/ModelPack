import os,sys
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
from slide_for_maya import core as c
cmds.undoInfo(state=True)
import math
pts=[om.MPoint(r*math.cos(i*math.pi*2/n),r*math.sin(i*math.pi*2/n),0) for r,n in [(2,8),(1,16)] for i in range(n)]
faces=[]
for i in range(8):
 j=(i+1)%8
 faces.extend([[i,j,8+2*i+1],[i,9+2*i,8+2*i],[j,8+2*j,9+2*i]])
fn=om.MFnMesh()
fn.create(pts,[3]*len(faces),sum(faces,[]))
mesh=fn.fullPathName()
ids=c._edges_for_pairs(c._mesh_fn(mesh),[(i,(i+1)%8) for i in range(8)])
cmds.select([mesh+'.e[%s]'%i for i in ids])
c.apply(.1,clone=True,mode='uniform')
print(c._mesh_fn(mesh).numVertices,len(cmds.ls(sl=True,fl=True)))
assert len(cmds.ls(sl=True,fl=True))==8 and c._mesh_fn(mesh).numVertices==32
assert not cmds.polyInfo(mesh,nonManifoldEdges=True)
cmds.undo()
assert c._mesh_fn(mesh).numVertices==24
maya.standalone.uninitialize()
