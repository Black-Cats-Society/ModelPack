import maya.standalone,sys,os,tempfile
maya.standalone.initialize()
from maya import cmds as c
from maya.api import OpenMaya as om
sys.path.insert(0,os.path.abspath("ModelPack"))
import model_pack_floater as f
c.undoInfo(state=True)
for kind in ['T','X','TX','line']:
    c.file(new=True,force=True)
    obj=c.polyPlane(w=12,h=12,sx=12,sy=12,ch=False)[0]
    fn=om.MFnMesh(om.MSelectionList().add(obj).getDagPath(0))
    pts=fn.getPoints()
    edges=[]
    for i in range(fn.numEdges):
        a,b=[pts[j] for j in fn.getEdgeVertices(i)]
        if (a.z==b.z==0 and abs(a.x+b.x)<10 or
            kind!='line' and a.x==b.x==0 and -8<a.z+b.z<(0 if kind=='T' else 8) or
            kind=='TX' and a.x==b.x==3 and 0<a.z+b.z<6):
            edges.append(obj+'.e[%d]'%i)
    for p in pts:p.y=.035*(p.x*p.x+p.z*p.z)
    fn.setPoints(pts)
    c.move(2,4,1,obj)
    c.select(edges)
    s=f.Session()
    print(kind,len(edges),s.valid())
    assert s.valid()[0]
    assert s.parameters[3]>0
    assert s.update(.24,.06,.12,0.)[0]
    def preview():
        path=om.MSelectionList().add(s.records[0]['target']).getDagPath(0)
        path.extendToShape()
        return om.MFnMesh(path).getPoints(om.MSpace.kWorld)
    groove=preview()
    assert s.set_direction(True)[0]
    raised=preview()
    changes=[b.y-a.y for a,b in zip(groove,raised)]
    assert min(changes)<-.05 and max(changes)>.05
    custom=[[0,1],[.34,.4],[1,0]]
    assert s.set_profile(custom)[0]
    edited=preview()
    assert max((a-b).length() for a,b in zip(edited,raised))>.02
    assert s.set_profile(custom,2)[0] and len(preview())>len(edited)
    assert s.set_profile(custom)[0]
    raised=edited
    assert s.update(.24,.06,.12,.0005)[0]
    lifted=preview()
    assert len(lifted)==len(raised)
    distances=[(b-a).length() for a,b in zip(raised,lifted)]
    assert all(abs(d-.0005)<2e-6 for d in distances)
    assert s.set_direction(False)[0]
    assert s.set_direction(True)[0]
    result=s.commit()[0]
    c.undo()
    assert not c.objExists(result)
    c.redo()
    assert c.objExists(result)
    def check():
        print(result,c.polyEvaluate(result,f=True),c.polyEvaluate(result,shell=True))
        assert c.polyEvaluate(result,shell=True)==1
        for key in ['nonManifoldEdges','nonManifoldVertices','laminaFaces']:
            assert not c.polyInfo(result,**{key:True})
        if kind!='line':
            tips={'T':3,'X':4,'TX':5}[kind]
            arms={'T':3,'X':4,'TX':7}[kind]
            assert c.polyEvaluate(result,f=True)==8*(len(edges)+2*arms)+32*tips
    check()
    c.file(rename=tempfile.mkdtemp()+'/test.ma')
    c.file(save=True,type='mayaAscii',force=True)
    c.file(c.file(q=True,sn=True),open=True,force=True)
    check()
    c.select(result)
    s=f.Session()
    assert abs(s.parameters[3]-.0005)<1e-8
    assert s.update(.24,.06,.12,0.)[0]
    assert len(raised)==len(preview())
    assert all((a-b).length()<2e-6 for a,b in zip(raised,preview()))
    assert s.update(.21,.045,.1)[0]
    s.cancel()
    check()
    c.select(result)
    f.Session().commit()
    check()
from model_pack_floater_geometry import build,mesh
from model_pack_floater_surface import build as project,Surface,world_mesh
c.file(new=True,force=True)
plane=c.polyPlane(w=2,h=2,ch=False)[0]
path=om.MSelectionList().add(plane).getDagPath(0)
path.extendToShape()
surface=Surface(world_mesh(path))
from model_pack_floater_surface import _Network
for length in (.8,.16):
    cross=_Network([om.MPoint(x*length,0,z*length) for x,z in [(0,0),(1,0),(-1,0),(0,1),(0,-1)]])
    cross.edges=[(0,i) for i in range(1,5)]
    args=(cross,False,.1,.02,.05,surface)
    light=project(*args)
    final=project(*args,supports=True)
    assert len(final[1])-len(light[1])==64
    step=min(.07,(length-.1)/3)
    for k in (1,2):
        for z in (0.,.05,.1):
            assert any(abs(p.x-z-step*k)<1e-6 and abs(p.z-z)<1e-6 for p in final[0])
for support in (None,surface):
    for skirt in (0.,.008):
        for raised in (False,True):
            args=([om.MPoint(-.1,0,0),om.MPoint(.1,0,0)],False,.011,.003,skirt)
            plan=project(*args,support,reverse=raised) if support else build(*args,reverse=raised)
            data=mesh(plan)
            fn=om.MFnMesh(data)
            pts=fn.getPoints()
            center=min(pts,key=lambda p:abs(p.z)+abs(p.x+.1))
            assert abs(center.y-(.003 if raised else 0.))<1e-6
            for p in pts:
                if abs(p.x)>.10549 or abs(p.z)>.00549:assert abs(p.y-(0. if raised else .003))<1e-6
            assert all(fn.getPolygonNormal(i).y>0 for i in range(fn.numPolygons))
            offset=.007112
            lifted=(project(*args,support,reverse=raised,lift=offset) if support
                    else build(*args,reverse=raised,lift=offset))
            assert len(plan[0])==len(lifted[0])
            assert all((b-a-om.MVector(0,offset,0)).length()<1e-7
                       for a,b in zip(plan[0],lifted[0]))
            assert all((a-b).length()<1e-7 for a,b in zip(plan[2],lifted[2]))
print('PASS')
maya.standalone.uninitialize()
