import os,sys
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
import maya.standalone
maya.standalone.initialize()
from maya import cmds
import maya.api.OpenMaya as om
import recurve,recurve_faces
obj=cmds.polyPlane(sx=4,sy=2,ch=False)[0]
cmds.polyUVSet(obj,copy=True,uvSet='map1',newUVSet='second')
sel=om.MSelectionList();sel.add(obj);dag=sel.getDagPath(0);dag.extendToShape()
fn=om.MFnMesh(dag)
edges=[i for i in range(fn.numEdges) if set(fn.getEdgeVertices(i)) in ({2,7},{7,12})]
cmds.polyMapCut([obj+'.e[%d]'%i for i in edges],ch=False)
src=om.MFnMeshData().create();om.MFnMesh().copy(dag.node(),src)
fn=om.MFnMesh(src)
def check(data):
 f=om.MFnMesh(data)
 for name in f.getUVSetNames():
  counts,ids=f.getAssignedUVs(name)
  assert list(counts)==list(f.getVertices()[0])
  n,shells=f.getUvShellsIds(name)
  real=len(set(shells[i] for i in ids))
  print(name,real,f.numPolygons)
  assert real==(2 if name=='map1' else 1)
check(src)
g=recurve_faces.SegmentGrid(fn,range(8))
print(g.counts)
for n in (3,5,7):
 out,_=g.rebuild(src,(n,2) if g.counts==(4,2) else (2,n))
 check(out)
for n in (2,3,7):
 out,_=recurve.rebuild(src,[5,6,7,8,9],n,strip=False)
 check(out)
maya.standalone.uninitialize()