"""A quad groove following a mesh, including the normal field of its skirts."""
import math
from maya.api import OpenMaya as om
from model_pack_floater_geometry import OffsetError,simplify,skirt_support,finish_tips,DEFAULT_PROFILE,profile_distances,relief


class Surface:
    """Read an evaluated worldMesh; never modify the support geometry."""
    def __init__(self,data,matrix=None):
        self.data=data;self.fn=om.MFnMesh(data)
        if matrix is None:matrix=om.MFnMeshData(data).matrix
        if not matrix.isEquivalent(om.MMatrix(),1e-12):
            # worldMesh carries its transform in mesh-data metadata. Bake a
            # private copy for correct world-distance queries under scale.
            points=[om.MPoint(p)*matrix for p in self.fn.getPoints()]
            normals=[om.MVector(n).transformAsNormal(matrix).normal() for n in self.fn.getNormals()]
            counts,normal_ids=self.fn.getNormalIds();_,vertex_ids=self.fn.getVertices()
            face_ids=[i for i,count in enumerate(counts) for _ in range(count)]
            self.data=om.MFnMeshData().create();om.MFnMesh().copy(data,self.data);self.fn=om.MFnMesh(self.data)
            self.fn.setPoints(points);self.fn.getNormals()
            self.fn.setFaceVertexNormals([normals[i] for i in normal_ids],face_ids,vertex_ids)
            om.MFnMeshData(self.data).matrix=om.MMatrix();self.fn.updateSurface()
        self.tree=om.MMeshIntersector();self.tree.create(self.data);self.normal_cache={}
        self.accel=self.fn.autoUniformGridParams()
        if not self.fn.numPolygons:raise ValueError('Floater: опорный меш пуст.')
    def normal(self,face,triangle,a,b):
        key=face,triangle
        if key not in self.normal_cache:
            vertices=self.fn.getPolygonTriangleVertices(*key)
            self.normal_cache[key]=[self.fn.getFaceVertexNormal(face,v) for v in vertices]
        normals=self.normal_cache[key]
        return (normals[0]*a+normals[1]*b+normals[2]*(1-a-b)).normal()
    def detail(self,point):
        if not hasattr(self,'projections'):self.projections={}
        key=tuple(point)
        if key not in self.projections:
            if len(self.projections)>=8192:self.projections.clear()
            self.projections[key]=self._project(point)
        base,normal,face=self.projections[key]
        return om.MPoint(base),om.MVector(normal),face
    def _project(self,point):
        hit=self.tree.getClosestPoint(point);base=om.MPoint(hit.point)
        face=hit.face
        normal=self.normal(hit.face,hit.triangle,*hit.barycentricCoords)
        # Closest points jump between neighboring facets when a curve moves
        # just beneath a curved mesh. Project along its smooth normal field
        # instead, on both sides, and retain the local sheet of the surface.
        radius=max((point-base).length()*3,1.)
        for _ in range(3):
            result=self.fn.closestIntersection(om.MFloatPoint(point),om.MFloatVector(normal),om.MSpace.kObject,radius,True,accelParams=self.accel)
            if result is None:break
            candidate=om.MPoint(result[0])
            if (candidate-base).length()>radius:break
            base=candidate;face=result[2];normal=self.normal(result[2],result[3],result[4],result[5])
        if normal.length()<.5:raise ValueError('Floater: у поверхности некорректные нормали.')
        return base,normal,face
    def closest(self,point):return self.detail(point)[:2]
    def load_faces(self,faces):
        for face in faces:
            if face in self.loaded_faces:continue
            self.loaded_faces.add(face)
            self.face_iterator.setIndex(face)
            points,vertices=self.face_iterator.getTriangles()
            count=len(vertices)//3
            for triangle in range(count):
                index=triangle*3
                ids=vertices[index:index+3]
                p,q,r=[om.MPoint(points[index+i]) for i in range(3)]
                u=q-p;v=r-p;uu=u*u;uv=u*v;vv=v*v;den=uu*vv-uv*uv
                if den<=max(uu*vv*1e-14,1e-30):continue
                key=face,triangle
                self.triangle_cache[key]=(ids,p,u,v,uu,uv,vv,den,(u^v).normal())
                for a,b in ((0,1),(1,2),(2,0)):
                    self.edge_triangles.setdefault(tuple(sorted((ids[a],ids[b]))),[]).append(key)

    def incident(self,edge):
        if edge[0] not in self.loaded_vertices:
            self.vertex_iterator.setIndex(edge[0])
            self.load_faces(self.vertex_iterator.getConnectedFaces())
            self.loaded_vertices.add(edge[0])
        return self.edge_triangles[edge]
    @staticmethod
    def barycentric(point,triangle):
        _,p,u,v,uu,uv,vv,den,_=triangle;w=point-p;wu=w*u;wv=w*v
        b=(wu*vv-wv*uv)/den;c=(wv*uu-wu*uv)/den
        return 1-b-c,b,c
    def walk(self,point,direction,length):
        """Unfold mesh triangles so offsets follow its shape and arc distance.

        Smooth shading normals are used only for the final height/shading,
        never to choose a different surface sheet or shear the quad rows.
        Internal triangulation of a flat polygon does not add profile loops.
        """
        if not hasattr(self,'triangle_cache'):
            self.triangle_cache={}
            self.edge_triangles={}
            self.loaded_faces=set()
            self.loaded_vertices=set()
            self.vertex_iterator=om.MItMeshVertex(self.data)
            self.face_iterator=om.MItMeshPolygon(self.data)
        hit=self.tree.getClosestPoint(point)
        self.load_faces([hit.face])
        triangles=self.triangle_cache
        key=hit.face,hit.triangle;base=om.MPoint(hit.point)
        # MPointOnMesh.point is single precision. Reconstruct the hit from
        # its triangle weights before testing incidence on narrow triangles.
        if key in triangles:
            _,origin,u,v,*_=triangles[key]
            a,b=hit.barycentricCoords
            base=origin+u*b+v*(1-a-b)
        epsilon=max(length*1e-8,1e-8);candidates={key};pending=[key]
        # A curve vertex can lie exactly on a mesh edge/vertex. Choose the
        # incident triangle into which this side of the skirt actually goes.
        while pending:
            current=pending.pop();triangle=triangles.get(current)
            if triangle is None:continue
            ids=triangle[0];weights=self.barycentric(base,triangle)
            for i,w in enumerate(weights):
                if abs(w)>1e-5:continue
                edge=tuple(sorted(ids[j] for j in range(3) if j!=i))
                for neighbor in self.incident(edge):
                    if neighbor not in candidates:candidates.add(neighbor);pending.append(neighbor)
        options=[]
        for candidate in sorted(candidates):
            triangle=triangles.get(candidate)
            if triangle is None:continue
            normal=triangle[-1];tangent=direction-normal*(direction*normal)
            if tangent.length()<1e-8:continue
            tangent.normalize();weights=self.barycentric(base,triangle);ahead=self.barycentric(base+tangent,triangle)
            derivatives=[b-a for a,b in zip(weights,ahead)]
            if not any(w<=1e-5 and d<-1e-7 for w,d in zip(weights,derivatives)):
                options.append((tangent*direction.normal(),candidate,tangent));continue
            # At a convex crease the smooth tangent can point above both
            # incident faces. Follow the shared edge instead of jumping sheets.
            for i,w in enumerate(weights):
                if abs(w)>1e-5:continue
                ids=triangle[0];edge_points=[self.fn.getPoint(ids[j]) for j in range(3) if j!=i]
                edge_tangent=(edge_points[1]-edge_points[0]).normal()
                if edge_tangent*direction<0:edge_tangent=-edge_tangent
                ahead=self.barycentric(base+edge_tangent,triangle);derivatives=[b-a for a,b in zip(weights,ahead)]
                if not any(w<=1e-5 and d<-1e-7 for w,d in zip(weights,derivatives)):
                    options.append((edge_tangent*direction.normal(),candidate,edge_tangent))
        if not options:raise OffsetError('Floater: юбка выходит за границу опорной поверхности.')
        _,key,tangent=max(options,key=lambda value:(value[0],value[1]))
        result=[(0.,base,self.closest(base)[1])];travel=0.;zero_crossings=set()
        for _ in range(8192):
            triangle=triangles[key];ids=triangle[0];weights=self.barycentric(base,triangle)
            ahead=self.barycentric(base+tangent,triangle);derivatives=[b-a for a,b in zip(weights,ahead)]
            exits=[(max(0.,-w/d),i) for i,(w,d) in enumerate(zip(weights,derivatives)) if d<-1e-10]
            if not exits:raise OffsetError('Floater: не удалось продолжить юбку по поверхности.')
            step,opposite=min(exits);remaining=length-travel
            if step>=remaining-epsilon:
                base=base+tangent*remaining;result.append((length,base,self.closest(base)[1]));return result
            base=base+tangent*step;travel+=step
            edge=tuple(sorted(ids[j] for j in range(3) if j!=opposite))
            neighbors=[k for k in self.incident(edge) if k!=key]
            if len(neighbors)!=1:raise OffsetError('Floater: юбка выходит за границу опорной поверхности.')
            neighbor=neighbors[0];next_triangle=triangles[neighbor]
            tangent=tangent.rotateBy(triangle[-1].rotateTo(next_triangle[-1])).normal()
            if triangle[-1]*next_triangle[-1]<1-1e-8:
                if result[-1][0]>travel-epsilon:result[-1]=(travel,base,self.closest(base)[1])
                else:result.append((travel,base,self.closest(base)[1]))
            if step<=epsilon:
                if (key,neighbor) in zero_crossings:raise OffsetError('Floater: юбка проходит через вырожденный угол поверхности.')
                zero_crossings.add((key,neighbor))
            else:zero_crossings.clear()
            key=neighbor
        raise OffsetError('Floater: юбка пересекает слишком много граней поверхности.')
    def face_plane(self,face):
        if not hasattr(self,'plane_cache'):self.plane_cache={};self.edge_cache={}
        if face not in self.plane_cache:
            self.plane_cache[face]=(self.fn.getPoint(self.fn.getPolygonVertices(face)[0]),self.fn.getPolygonNormal(face).normal())
        return self.plane_cache[face]
    def face_edges(self,face):
        self.face_plane(face)
        if face not in self.edge_cache:
            iterator=om.MItMeshPolygon(self.data);iterator.setIndex(face);self.edge_cache[face]=set(iterator.getEdges())
        return self.edge_cache[face]
    def breaks(self,a,b,pa=None,pb=None):
        """Only real support-face bends; smooth normals never add divisions."""
        pa=pa or self.detail(a);pb=pb or self.detail(b)
        length=(b-a).length();epsilon=max(length*1e-7,max(abs(p[k]) for p in (pa[0],pb[0]) for k in range(3))*2e-7,1e-7);result=[]
        def on_plane(point,face):
            origin,normal=self.face_plane(face);return abs((point-origin)*normal)<=epsilon
        def visit(low,high,left,right,depth=0):
            middle=(low+high)*.5;source=a+(b-a)*middle;center=self.detail(source)
            if on_plane(left[0],center[2]) and on_plane(right[0],center[2]):return
            shared=self.face_edges(left[2])&self.face_edges(right[2])
            if shared and center[2] in (left[2],right[2]):
                # Locate the change of physical face, rather than retaining
                # the dyadic probing points inside either polygon.
                first,last=low,high
                for _ in range(28):
                    t=(first+last)*.5;sample=self.detail(a+(b-a)*t)
                    if on_plane(sample[0],left[2]):first=t
                    else:last=t
                    if (last-first)*length<=epsilon:break
                t=(first+last)*.5;sample=self.detail(a+(b-a)*t);candidates=[]
                for edge in shared:
                    i,j=self.fn.getEdgeVertices(edge);p,q=self.fn.getPoint(i),self.fn.getPoint(j);vector=q-p;squared=vector*vector
                    point=p+vector*max(0.,min(1.,((sample[0]-p)*vector)/squared)) if squared else p
                    candidates.append(((point-sample[0]).length(),point))
                distance,point=min(candidates,key=lambda item:item[0])
                if distance<=max(length*.01,epsilon*10) and low+1e-6<t<high-1e-6:
                    normal=self.closest(point)[1];result.append((t,point,normal,a+(b-a)*t))
                return
            if depth>=18 or (high-low)*length<=epsilon*4:return
            visit(low,middle,left,center,depth+1);visit(middle,high,center,right,depth+1)
        visit(0.,1.,pa,pb);result.sort(key=lambda item:item[0]);compact=[]
        for item in result:
            if not compact or (item[1]-compact[-1][1]).length()>epsilon*4:compact.append(item)
        return compact


def world_mesh(path):
    return om.MFnDependencyNode(path.node()).findPlug('worldMesh',False).elementByLogicalIndex(path.instanceNumber()).asMObject()


def _compact_trace(trace,tolerance,stops=()):
    """Collapse only bends whose positional error is below the mesh tolerance."""
    # Groove/lip/support points are fixed before simplification, so growing
    # the distant outer boundary cannot move an existing support loop.
    original=trace;trace=list(trace)
    for stop in stops:
        if any(abs(d-stop)<1e-12 for d,p,n in trace):continue
        for (a,p,n),(b,q,m) in zip(original,original[1:]):
            if a<stop<b:
                t=(stop-a)/(b-a);trace.append((stop,p+(q-p)*t,(n*(1-t)+m*t).normal()));break
    trace.sort(key=lambda item:item[0])
    keep={0,len(trace)-1}|{i for i,(d,p,n) in enumerate(trace) if any(abs(d-stop)<1e-12 for stop in stops)}
    ordered=sorted(keep);pending=list(zip(ordered,ordered[1:]))
    while pending:
        a,b=pending.pop()
        if b<=a+1:continue
        da,p,_=trace[a];db,q,_=trace[b]
        error,index=max(((trace[i][1]-(p+(q-p)*((trace[i][0]-da)/(db-da)))).length(),i) for i in range(a+1,b))
        if error>tolerance:keep.add(index);pending.extend(((a,index),(index,b)))
    return [trace[i] for i in sorted(keep)]


def _simple(points,closed,epsilon):
    """Reject actual 3D crossings without rejecting a loop around a cylinder."""
    from collections import defaultdict
    count=len(points) if closed else len(points)-1
    span=max(max(p[k] for p in points)-min(p[k] for p in points) for k in range(3))
    cell=max(span/math.sqrt(len(points)),epsilon*10);buckets=defaultdict(list)
    def distance(a,b,c,d):
        u=b-a;v=d-c;w=a-c;aa=u*u;bb=u*v;cc=v*v;dd=u*w;ee=v*w;den=aa*cc-bb*bb
        s=max(0.,min(1.,(bb*ee-cc*dd)/den)) if den>aa*cc*1e-12 else 0.
        t=(bb*s+ee)/cc if cc else 0.
        if t<0:t=0.;s=max(0.,min(1.,-dd/aa)) if aa else 0.
        elif t>1:t=1.;s=max(0.,min(1.,(bb-dd)/aa)) if aa else 0.
        return (w+u*s-v*t).length()
    for i in range(count):
        a,b=points[i],points[(i+1)%len(points)];keys=[];candidates=set()
        ranges=[range(math.floor((min(a[k],b[k])-epsilon)/cell),math.floor((max(a[k],b[k])+epsilon)/cell)+1) for k in range(3)]
        for x in ranges[0]:
            for y in ranges[1]:
                for z in ranges[2]:
                    key=x,y,z;keys.append(key);candidates.update(buckets[key])
        for j in candidates:
            if i-j==1 or closed and i==count-1 and j==0:continue
            if distance(a,b,points[j],points[(j+1)%len(points)])<=epsilon:return False
        for key in keys:buckets[key].append(i)
    return True


def _surface_grid(rows,laterals,traces,bends,anchors,limits,surface,width,height,epsilon,reverse,lift,knots):
    half=width*.5;outer=anchors[-1]
    profiles=[]
    for negative,positive in limits:
        sides=[]
        for limit in (negative,positive):
            if outer>half:
                # Leave space for distinct lip, support and outer loops.
                lip_scale=min(1.,limit/(half+(outer-half)*.02))
                skirt_scale=(limit-half*lip_scale)/(outer-half)
            else:
                lip_scale=skirt_scale=limit/outer
            sides.append((lip_scale,skirt_scale))
        profiles.append(sides)

    def nominal(distance,profile):
        lip_scale,skirt_scale=profile[int(distance>=0)]
        magnitude=abs(distance)/lip_scale
        if magnitude>half:
            magnitude=half+(abs(distance)-half*lip_scale)/skirt_scale
        return math.copysign(magnitude,distance)

    # Match the physical bends across rows without retaining triangulation
    # diagonals. Distances here use the uncompressed profile for UVs and height.
    row_distances=[[anchors[0]] for _ in rows]
    bend_distances=[[nominal(d,profile) for d in row_bends]
                    for row_bends,profile in zip(bends,profiles)]
    for a,b in zip(anchors,anchors[1:]):
        sections=[[a]+[d for d in bends if a+epsilon<d<b-epsilon]+[b] for bends in bend_distances]
        divisions=max(len(section)-1 for section in sections)
        if divisions>32:raise OffsetError('Floater: юбка слишком велика для кривизны поверхности.')
        for distances,section in zip(row_distances,sections):
            while len(section)<divisions+1:
                i=max(range(len(section)-1),key=lambda j:section[j+1]-section[j])
                section.insert(i+1,(section[i]+section[i+1])*.5)
            distances.extend(section[1:])

    vertices=[];normals=[]
    for row,lateral,trace,distances,profile in zip(rows,laterals,traces,row_distances,profiles):
        segment=0
        for distance in distances:
            lip_scale,skirt_scale=profile[int(distance>=0)]
            magnitude=abs(distance)
            travel=min(magnitude,half)*lip_scale+max(0.,magnitude-half)*skirt_scale
            travel=math.copysign(travel,distance)
            while segment<len(trace)-2 and travel>trace[segment+1][0]+epsilon:segment+=1
            a,p,_=trace[segment];b,q,_=trace[segment+1]
            t=max(0.,min(1.,(travel-a)/(b-a))) if b>a else 0.
            base=p+(q-p)*t
            n=surface.closest(base)[1]
            if n*row[1]<.1:raise OffsetError('Floater: ширина или юбка переходит на другую сторону меша.')
            h,slope=relief(distance,width,height,reverse,lift,knots)
            side=(lateral-n*(lateral*n)).normal()
            if magnitude>=half:base,n=surface.closest(base)
            vertices.append(base+n*h)
            normals.append((n-side*(slope/(lateral.length()*lip_scale))).normal())
    return vertices,normals,row_distances


class _Network(list):
    """Unique guide points and their undirected edge graph."""


def spline_networks(samples,surface):
    """Split projected spans at shared T/X nodes, including self crossings."""
    from collections import defaultdict
    points=[];segments=[];owners=[]
    for owner,(path,closed) in enumerate(samples):
        start=len(points)
        points.extend(surface.closest(p)[0] for p in path)
        owners.extend([owner]*len(path))
        segments.extend((i,i+1) for i in range(start,len(points)-1))
        if closed:segments.append((len(points)-1,start))
    span=max(max(p[k] for p in points)-min(p[k] for p in points) for k in range(3))
    eps=max(span*1e-6,1e-7)
    parent=list(range(len(points)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    cuts=[[(0.,a),(1.,b)] for a,b in segments]
    def split(i,t,hit):
        a,b=segments[i]
        for f,v in cuts[i]:
            if abs(t-f)*(points[b]-points[a]).length()<=eps:return v
        v=len(points)
        points.append(hit);owners.append(owners[a]);parent.append(v)
        cuts[i].append((t,v))
        return v
    # Sweep along the longest axis. Only test overlapping bounding boxes.
    axis=max(range(3),key=lambda k:max(p[k] for p in points)-min(p[k] for p in points))
    boxes=[]
    for i,(a,b) in enumerate(segments):
        pad=max(eps,.01*(points[b]-points[a]).length())
        lo=[min(points[a][k],points[b][k])-pad for k in range(3)]
        hi=[max(points[a][k],points[b][k])+pad for k in range(3)]
        boxes.append((lo[axis],i,lo,hi))
    active=[];joined=set()
    for low,i,lo,hi in sorted(boxes):
        a,b=segments[i];p=points[a];u=points[b]-p
        active=[item for item in active if item[2][axis]>=low]
        for j,l,h in active:
            c,d=segments[j]
            if a in (c,d) or b in (c,d) or any(lo[k]>h[k] or hi[k]<l[k] for k in range(3)):continue
            q=points[c];v=points[d]-q
            n=u^v;den=n*n
            if den<=1e-6*(u*u)*(v*v):continue
            s=(((q-p)^v)*n)/den;t=(((q-p)^u)*n)/den
            if not (-1e-6<=s<=1.000001 and -1e-6<=t<=1.000001):continue
            x=p+u*s;y=q+v*t
            if (x-y).length()>max(eps,.01*min(u.length(),v.length())):continue
            px,nx=surface.closest(x);py,ny=surface.closest(y)
            if nx*ny<.8 or (px-py).length()>max(eps,.001*min(u.length(),v.length())):continue
            hit=px+(py-px)*.5
            left=root(split(i,s,hit));right=root(split(j,t,hit))
            parent[right]=left
            joined.update((owners[a],owners[c]))
        active.append((i,lo,hi))
    links=defaultdict(set);sources=defaultdict(set)
    for cut in cuts:
        ids=[root(v) for _,v in sorted(cut)]
        for v in ids:sources[v].add(owners[cut[0][1]])
        for a,b in zip(ids,ids[1:]):
            if a!=b:links[a].add(b);links[b].add(a)
    # Leave room for the miter and support rows when a sampled curve point
    # happens to land just beside a crossing. Keep corners and other joins.
    for hub in list(links):
        if hub not in links or len(links[hub])<3:continue
        for mid in list(links[hub]):
            while len(links[mid])==2:
                nxt=next(iter(links[mid]-{hub}))
                if nxt in links[hub]:break
                u=points[mid]-points[hub];v=points[nxt]-points[mid]
                if u.length()>=span*.04 or u.normal()*v.normal()<.98:break
                if len(links[nxt])!=2:break
                links[hub].remove(mid);links[nxt].remove(mid)
                links[hub].add(nxt);links[nxt].add(hub)
                del links[mid]
                mid=nxt
    seen=set()
    for first in range(len(points)):
        if first in seen or owners[first] not in joined or first not in links:continue
        todo=[first];group=set();ids={}
        while todo:
            i=todo.pop()
            if i in seen:continue
            seen.add(i);group.update(sources[i]);ids[i]=len(ids)
            todo.extend(sorted(links[i]-seen))
        if max(len(links[i]) for i in ids)>4:raise ValueError('Floater: максимум четыре ветви в одном стыке.')
        network=_Network(points[i] for i in ids)
        network.edges={(ids[i],ids[j]) for i in ids for j in links[i] if ids[i]<ids[j]}
        yield sorted(group),network


def network_samples(curve,matrix,walk):
    ids=[int(i) for i in walk.split()]
    cvs=curve.cvPositions()
    if len(cvs)!=len(ids) or curve.degree!=1:
        raise ValueError('Floater: изменилась структура направляющей. Выберите рёбра заново.')
    points=_Network()
    indices={}
    points.edges=set()
    for i,(key,cv) in enumerate(zip(ids,cvs)):
        if key not in indices:
            indices[key]=len(points)
            points.append(om.MPoint(cv)*matrix)
        if i:
            points.edges.add(tuple(sorted((indices[ids[i-1]],indices[key]))))
    return points,False


def _network_profile(points,width,height,skirt,surface,reverse,lift,knots,supports):
    # One radial strip per angular sector, shared by its two incident edges.
    centers=[surface.closest(p) for p in points]
    neighbors=[[] for p in points]
    for a,b in points.edges:
        neighbors[a].append(b)
        neighbors[b].append(a)
    distances=profile_distances(width,knots)
    if skirt>1e-8:
        distances.extend([width*.5+skirt_support(width,skirt),width*.5+skirt])
    vertices=[];normals=[];faces=[];uvs=[];uv_ids=[]
    rows={}
    tips=[]
    bases=[]
    for i,(p,n) in enumerate(centers):
        def tangent(j):
            d=centers[j][0]-p
            t=(d-n*(d*n)).normal()
            if t.length()<.5:raise ValueError('Floater: совпадают точки проекции.')
            return t
        def add(offset,r):
            base,normal=surface.closest(p+offset*r)
            if supports:bases.append(base)
            if normal*n<.1:raise OffsetError('Floater: стык выходит за поверхность.')
            h,slope=relief(r,width,height,reverse,lift,knots)
            vertices.append(base+normal*h)
            normals.append((normal-offset.normal()*slope).normal())
            return len(vertices)-1
        center=add(om.MVector(),0.)
        ref=tangent(neighbors[i][0])
        def angle(j):
            t=tangent(j)
            return math.atan2((ref^t)*n,ref*t)%math.tau
        order=sorted(neighbors[i],key=angle)
        strips=[]
        for k,j in enumerate(order):
            t=tangent(j)
            offset=n^t
            if len(order)>1:
                gap=(angle(order[(k+1)%len(order)])-angle(j))%math.tau
                if min(gap,math.tau-gap)<.15:
                    raise ValueError('Floater: слишком острый угол между ветвями.')
                offset+=t*(1/math.tan(gap*.5))
            strips.append([add(offset,r) for r in distances])
        for k,j in enumerate(order):
            right=strips[k-1] if len(order)>1 else [add(tangent(j)^n,r) for r in distances]
            rows[i,j]=right[::-1]+[center]+strips[k]
            if len(order)==1:tips.append((rows[i,j],p,n,n^tangent(j),[-r for r in reversed(distances)]+[0.]+distances))
    # Give each span its own UV island. Geometry is welded at every junction.
    grid=math.ceil(math.sqrt(len(points.edges)))
    for index,(a,b) in enumerate(sorted(points.edges)):
        left,right=rows[a,b],rows[b,a][::-1]
        size=len(left)
        span=[(0.,left)]
        at_a=supports and len(neighbors[a])>=3
        at_b=supports and len(neighbors[b])>=3
        if at_a or at_b:
            # Travel equal distances along each rail to preserve the V at the join.
            rails=[bases[v]-bases[u] for u,v in zip(left,right)]
            lengths=[rail.length() for rail in rails]
            step=min(.7*distances[-1],min(lengths)/(1+2*(at_a+at_b)))
            if step<=1e-10:raise OffsetError('Floater: слишком короткая ветвь у стыка.')
            radii=distances[::-1]+[0.]+distances
            for end in (0,1):
                if not (at_b if end else at_a):continue
                for k in ((2,1) if end else (1,2)):
                    row=[]
                    for j,(u,v) in enumerate(zip(left,right)):
                        t=k*step/lengths[j]
                        if end:t=1.-t
                        base,n=surface.closest(bases[u]+rails[j]*t)
                        h,slope=relief(radii[j],width,height,reverse,lift,knots)
                        lateral=(n^rails[j]).normal()
                        if j<size//2:lateral=-lateral
                        row.append(len(vertices))
                        vertices.append(base+n*h)
                        normals.append((n-lateral*slope).normal())
                    y=k*step/lengths[size//2]
                    span.append((1.-y if end else y,row))
        span.append((1.,right))
        for i,(fraction,row) in enumerate(span):
            y=.02+.96*fraction
            start=len(uvs)-size
            for j in range(size):
                uvs.append(((index%grid+.02+.96*j/(size-1))/grid,(index//grid+y)/grid))
            if not i:continue
            prev=span[i-1][1]
            for j in range(size-1):
                face=[prev[j],row[j],row[j+1],prev[j+1]]
                p,q,r,s=[vertices[v] for v in face]
                normal=centers[a][1]+centers[b][1]
                if min(((q-p)^(r-p))*normal,((r-p)^(s-p))*normal)<=0:
                    raise OffsetError('Floater: уменьшите ширину или юбку у стыка.')
                u=start+j
                faces.append(face)
                uv_ids.extend([u,u+size,u+size+1,u+1])
    return finish_tips((vertices,faces,normals,uvs,uv_ids),tips,width,height,skirt,reverse,surface,lift,knots)


def _clearance(plan,surface,width,lift):
    """Compensate chord sag along the support normals, never shading normals."""
    vertices,faces=plan[:2]
    closest=surface.tree.getClosestPoint
    directions=[]
    worst=0.
    for p in vertices:
        hit=closest(p)
        n=surface.normal(hit.face,hit.triangle,*hit.barycentricCoords)
        directions.append(n)
        worst=max(worst,(om.MPoint(hit.point)-p)*om.MVector(hit.normal))
    # Check shared edges once and both potential triangulations of each quad.
    edges=set()
    for a,b,c,d in faces:
        p=vertices[a]
        center=p+((vertices[b]-p)+(vertices[c]-p)+(vertices[d]-p))*.25
        hit=closest(center)
        worst=max(worst,(om.MPoint(hit.point)-center)*om.MVector(hit.normal))
        for i,j in ((a,b),(b,c),(c,d),(d,a),(a,c),(b,d)):
            edges.add((i,j) if i<j else (j,i))
    for i,j in edges:
        p=vertices[i];delta=vertices[j]-p
        mid=p+delta*.5
        hit=closest(mid)
        sag=(om.MPoint(hit.point)-mid)*om.MVector(hit.normal)
        worst=max(worst,sag)
        if sag>width*.001 or directions[i]*directions[j]<.999:
            for t in (.25,.75):
                x=p+delta*t
                hit=closest(x)
                worst=max(worst,(om.MPoint(hit.point)-x)*om.MVector(hit.normal))
    # Reserve a small margin between probes and for floating point error.
    extra=worst*1.08+width*.001 if worst>width*1e-5 else 0.
    # On a faceted support the lift direction can differ from the face normal.
    # Keep manual offset adjustments additive on planar regions.
    if extra or lift:
        alignment=min((directions[i]*directions[j] for i,j in edges),default=1.)
        if alignment<.99:
            extra+=(extra+lift)*min(.25,1.-alignment)
    for i,n in enumerate(directions):
        vertices[i]=vertices[i]+n*(extra+lift)
    return plan


def build(points,closed,width,height,skirt,surface,_fallback=False,reverse=False,lift=0.,knots=DEFAULT_PROFILE,supports=False):
    plan=_build(points,closed,width,height,skirt,surface,_fallback,reverse,0.,knots,supports)
    return _clearance(plan,surface,width,lift)


def _build(points,closed,width,height,skirt,surface,_fallback,reverse,lift,knots,supports=False):
    if not all(math.isfinite(v) for v in (width,height,skirt)) or width<=0 or min(height,skirt)<0:
        raise ValueError('Floater: неверные размеры.')
    if isinstance(points,_Network):
        return _network_profile(points,width,height,skirt,surface,reverse,lift,knots,supports)
    # A closed outline taken from a cap is a profile, rather than an interior
    # surface trace. Continue its cap/skirt outward instead of unfolding the
    # outer half down the wall at an ambiguous hard corner. Keep the original
    # per-point heights for slightly twisted imported caps.
    if closed:
        tolerance=max(max(abs(p[k]) for p in points for k in range(3))*2e-7,1e-7)
        # A matching cap must contain the first station as a vertex.
        hit=surface.tree.getClosestPoint(points[0])
        faces={hit.face}
        iterator=om.MItMeshVertex(surface.data)
        for vertex in surface.fn.getPolygonVertices(hit.face):
            if surface.fn.getPoint(vertex).distanceTo(points[0])<=tolerance:
                iterator.setIndex(vertex)
                faces.update(iterator.getConnectedFaces())
        from model_pack_floater_geometry import build as cap_profile,sampling_tolerance
        path_tolerance=sampling_tolerance(points,width)
        for face in sorted(faces):
            ring=[surface.fn.getPoint(i) for i in surface.fn.getPolygonVertices(face)]
            candidates=[ring]
            simplified=simplify(ring,True,path_tolerance)
            if len(simplified)!=len(ring):candidates.append(simplified)
            for candidate in candidates:
                if len(candidate)!=len(points):continue
                matched=[min(range(len(candidate)),key=lambda i:(candidate[i]-p).length()) for p in points]
                if len(set(matched))!=len(candidate):continue
                if any((candidate[i]-p).length()>tolerance for i,p in zip(matched,points)):continue
                steps={(b-a)%len(candidate) for a,b in zip(matched,matched[1:]+matched[:1])}
                if steps not in ({1},{len(candidate)-1}):continue
                return cap_profile(points,closed,width,height,skirt,surface.fn.getPolygonNormal(face),reverse=reverse,lift=lift,knots=knots)
    span=max(max(p[k] for p in points)-min(p[k] for p in points) for k in range(3));epsilon=max(span*1e-8,1e-8)
    rows=[];projected=[surface.detail(p) for p in points]
    # Source stations define the outline. Insert support stations only when
    # omitting them would visibly change the projected segment.
    path_tolerance=max(width*.1,span*1e-7,1e-7)
    profile_tolerance=max(width*.025,span*1e-7,1e-7)
    def refine(a,b,pa,pb,depth=0):
        middle=a+(b-a)*.5;pm=surface.detail(middle);vector=pb[0]-pa[0];squared=vector*vector
        nearest=pa[0]+vector*max(0.,min(1.,((pm[0]-pa[0])*vector)/squared)) if squared else pa[0]
        if (pm[0]-nearest).length()<=path_tolerance or depth>=12:
            return [(*pa[:2],a)]
        return refine(a,middle,pa,pm,depth+1)+refine(middle,b,pm,pb,depth+1)
    for i in range(len(points) if closed else len(points)-1):
        nxt=(i+1)%len(points)
        a,b=points[i],points[nxt]
        pa,pb=projected[i],projected[nxt]
        if _fallback:segment=refine(a,b,pa,pb)
        else:
            segment=[(*pa[:2],a)]
            segment.extend((p,n,source) for _,p,n,source in surface.breaks(a,b,pa,pb))
        centers=[row[0] for row in segment]+[pb[0]]
        kept={id(p) for p in simplify(centers,False,path_tolerance)}
        rows.extend(row for row in segment if id(row[0]) in kept)
        if len(rows)>4096:raise ValueError('Floater: кривая пересекает слишком много граней поверхности.')
    if not closed:rows.append((*projected[-1][:2],points[-1]))
    compact=[]
    for row in rows:
        if not compact or (row[0]-compact[-1][0]).length()>epsilon*10:compact.append(row)
    rows=compact;count=len(rows)
    if count<(3 if closed else 2):raise ValueError('Floater: проекция кривой на меш имеет нулевой размер.')
    if not _simple([row[0] for row in rows],closed,epsilon):raise ValueError('Floater: проекция кривой на меш пересекает сама себя.')
    laterals=[]
    for i,(_,normal,source) in enumerate(rows):
        directions=[]
        if closed or i>0:directions.append(source-rows[(i-1)%count][2])
        if closed or i<count-1:directions.append(rows[(i+1)%count][2]-source)
        directions=[(d-normal*(d*normal)).normal() for d in directions]
        if any(d.length()<.5 for d in directions):raise ValueError('Floater: кривая идёт поперёк нормали поверхности.')
        tangent=sum(directions,om.MVector());den=1. if len(directions)==1 else math.sqrt(max(0.,(1+directions[0]*directions[1])*.5))
        if den<.01 or tangent.length()<1e-6:raise ValueError('Floater: слишком резкий разворот кривой на поверхности.')
        lateral=(normal^tangent.normal())/den
        laterals.append(lateral)
    half=width*.5
    radii=profile_distances(width,knots)
    anchors=[-r for r in reversed(radii)]+[0.]+radii
    if skirt>epsilon:
        support=skirt_support(width,skirt)
        anchors=[-half-skirt,-half-support]+anchors+[half+support,half+skirt]
    traces=[];bends=[]
    for (point,_,_),lateral in zip(rows,laterals):
        length=lateral.length();sides=[];row_bends=[]
        for sign in (-1.,1.):
            trace=surface.walk(point,lateral*sign,anchors[-1]*length)
            stops=[abs(a)*length for a in anchors if a*sign>0]
            geometric_stops={d for d,_,_ in trace}
            trace=_compact_trace(trace,profile_tolerance,stops)
            row_bends.extend(sign*d/length for d,_,_ in trace[1:-1] if d in geometric_stops)
            sides.append([(sign*d/length,p,n) for d,p,n in trace])
        traces.append(list(reversed(sides[0]))+sides[1][1:])
        bends.append(sorted(row_bends))
    # Keep the groove anchors where possible. First shorten the skirt on
    # the affected side, then compress the groove only if the lip also folds.
    outer=anchors[-1]
    limits=[[outer,outer] for _ in rows]
    for _ in range(13):
        vertices,normals,row_distances=_surface_grid(
            rows,laterals,traces,bends,anchors,limits,surface,width,height,epsilon,reverse,lift,knots)
        columns=len(row_distances[0])
        center=row_distances[0].index(0.)
        repairs={}
        for i in range(count if closed else count-1):
            nxt=(i+1)%count
            for j in range(columns-1):
                ids=[i*columns+j,nxt*columns+j,nxt*columns+j+1,i*columns+j+1]
                p,q,r,s=[vertices[k] for k in ids]
                a=(q-p)^(r-p);b=(r-p)^(s-p)
                n=sum((normals[k] for k in ids),om.MVector())
                if a*b>0 and min(a*n,b*n)>0:continue
                side=int(j>=center)
                in_groove=min(abs(row_distances[0][j]),abs(row_distances[0][j+1]))<half
                for row in (i,nxt):
                    key=row,side
                    repairs[key]=repairs.get(key,False) or in_groove
            for side,j in enumerate((0,columns-1)):
                if (vertices[nxt*columns+j]-vertices[i*columns+j])*(rows[nxt][0]-rows[i][0])<=epsilon*epsilon:
                    for row in (i,nxt):
                        repairs.setdefault((row,side),False)
        if not repairs:break
        for (row,side),in_groove in repairs.items():
            limit=limits[row][side]
            if not in_groove and limit>half+epsilon*10:
                limits[row][side]=max(half,limit*.85)
            else:
                limits[row][side]=min(half,limit)*.85
    else:
        if not _fallback:return _build(points,closed,width,height,skirt,surface,True,reverse=reverse,lift=lift,knots=knots)
        raise OffsetError('Floater: ширина или юбка складывает квады на этом изгибе.')
    for j in (0,columns-1):
        ring=[vertices[i*columns+j] for i in range(count)]
        if not _simple(ring,closed,epsilon):
            if not _fallback:return _build(points,closed,width,height,skirt,surface,True,reverse=reverse,lift=lift,knots=knots)
            raise OffsetError('Floater: юбка пересекает сама себя.')
    lengths=[0.]
    for i in range(count-1):lengths.append(lengths[-1]+(rows[i+1][0]-rows[i][0]).length())
    total=lengths[-1]+((rows[0][0]-rows[-1][0]).length() if closed else 0.)
    uvs=[((d-anchors[0])/(anchors[-1]-anchors[0]),length/max(total,epsilon)) for length,distances in zip(lengths,row_distances) for d in distances]
    if closed:uvs.extend(((d-anchors[0])/(anchors[-1]-anchors[0]),1.) for d in row_distances[0])
    faces=[];uv_ids=[]
    for i in range(count if closed else count-1):
        nxt=(i+1)%count
        for j in range(columns-1):
            face=[i*columns+j,nxt*columns+j,nxt*columns+j+1,i*columns+j+1]
            uv=[i*columns+j,(i+1)*columns+j,(i+1)*columns+j+1,i*columns+j+1]
            faces.append(face)
            uv_ids.extend(uv)
    tips=[]
    if not closed:
        for i,sign in ((0,1),(count-1,-1)):
            row=list(range(i*columns,(i+1)*columns))[::sign]
            tips.append((row,rows[i][0],rows[i][1],laterals[i]*sign,[sign*d for d in row_distances[i][::sign]]))
    return finish_tips((vertices,faces,normals,uvs,uv_ids),tips,width,height,skirt,reverse,surface,lift,knots)
