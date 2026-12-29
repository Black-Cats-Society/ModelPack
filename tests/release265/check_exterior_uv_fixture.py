import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
import maya.standalone
maya.standalone.initialize()
from maya import cmds
import maya.api.OpenMaya as om
from recurve_faces import SegmentGrid
cmds.file(os.environ['EXTERIOR_UV_FIXTURE'],o=True,executeScriptNodes=False)
sel=om.MSelectionList();sel.add(cmds.ls(type='mesh',long=True)[0])
src=om.MFnMeshData().create();om.MFnMesh().copy(sel.getDagPath(0).node(),src)
fn=om.MFnMesh(src)

from collections import defaultdict
def graph(fn):
 d=defaultdict(list)
 for f in range(fn.numPolygons):
  vs=list(fn.getPolygonVertices(f))
  for j,v in enumerate(vs):
   d[tuple(sorted((v,vs[j-1])))].append((f,j))
 return d
d=graph(fn)
def band(f,j):
 out=[]
 while f not in out:
  out.append(f)
  vs=list(fn.getPolygonVertices(f))
  if len(vs)!=4:break
  j=(j+2)%4
  opt=[a for a in d[tuple(sorted((vs[j],vs[j-1])))] if a[0]!=f]
  if not opt:break
  f,j=opt[0]
 return out
def stats(fn):
 seams=0;bad=[]
 for edge,uses in graph(fn).items():
  if len(uses)==2 and any(len({fn.getPolygonUVid(f,list(fn.getPolygonVertices(f)).index(v)) for f,j in uses})>1 for v in edge):seams+=1
 for f in range(fn.numPolygons):
  p=[fn.getUV(fn.getPolygonUVid(f,i)) for i in range(len(fn.getPolygonVertices(f)))]
  a=sum(x*p[i-1][1]-y*p[i-1][0] for i,(x,y) in enumerate(p))
  if a>=0:bad.append(f)
 return seams,len(bad)
g=SegmentGrid(fn,range(84,100))
assert g.counts==(16,1)
assert stats(fn)==(70,0)
for tri in (True,False):
 for n in range(10,33):
  data,_=g.rebuild(src,(n,1),tri)
  assert stats(om.MFnMesh(data))==(54+n,0),(n,tri)
print('PASS 46 separate exterior UV shell cases')
maya.standalone.uninitialize()
