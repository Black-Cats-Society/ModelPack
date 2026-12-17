"""Curve ribbons with a rounded recessed profile and two flat skirts."""
from collections import defaultdict
import math
import numpy as np
from maya.api import OpenMaya as om


class OffsetError(ValueError):
    """A smaller width/skirt can make this otherwise valid path usable."""


def skirt_support(width,skirt):
    """Keep the lip support close as the outer skirt grows."""
    return min(skirt*.5,width*.125)

def sampling_tolerance(points,width):
    """Maximum distance at which a tessellation point is visually redundant."""
    span=max(max(p[k] for p in points)-min(p[k] for p in points) for k in range(3))
    return max(span*1e-7,min(span*.0005,width*.05),1e-7)


def simplify(points,closed,tolerance):
    """Drop redundant tessellation points without moving the path.

    Dense edge-derived curves can pack several vertices into a fraction of the
    opening width; offsetting those rows folds the inner lip at even shallow
    corners. Douglas-Peucker keeps every bend that is visible at this width.
    """
    count=len(points)
    if count<(4 if closed else 3) or tolerance<=0:return list(points)
    values=np.array([[p[0],p[1],p[2]] for p in points],float)
    def reduce(array):
        keep=[0,len(array)-1];stack=[(0,len(array)-1)]
        while stack:
            first,last=stack.pop()
            if last-first<2:continue
            origin,edge=array[first],array[last]-array[first];squared=float(edge@edge)
            if squared<=1e-30:continue
            middle=array[first+1:last]
            factors=np.clip(((middle-origin)@edge)/squared,0.,1.)
            distances=np.linalg.norm(middle-(origin+factors[:,None]*edge),axis=1)
            offset=int(np.argmax(distances))
            if distances[offset]>tolerance:
                index=first+1+offset;keep.append(index);stack.extend(((first,index),(index,last)))
        return sorted(keep)
    if not closed:
        indices=reduce(values)
    else:
        stride=max(1,count//40);best=(0,0);widest=-1.
        for start in range(0,count,stride):
            ends=np.arange(start+1,count,stride)
            if not len(ends):continue
            distances=np.linalg.norm(values[ends]-values[start],axis=1)
            pick=int(np.argmax(distances))
            if distances[pick]>widest:widest=float(distances[pick]);best=(start,int(ends[pick]))
        a,b=best
        first=reduce(values[a:b+1])
        second=reduce(np.vstack((values[b:],values[:a+1])))
        indices=[a+position for position in first[:-1]]
        indices+=[b+position if b+position<count else b+position-count for position in second[:-1]]
    if len(indices)<(3 if closed else 2):return list(points)
    return [points[i] for i in indices]


def _simple(points,closed,epsilon):
    count=len(points) if closed else len(points)-1
    scale=max(max(p[k] for p in points)-min(p[k] for p in points) for k in (0,1))
    cell=max(scale/math.sqrt(len(points)),epsilon*10);buckets=defaultdict(list)
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def touches(a,b,p):
        return abs(cross(a,b,p))<=epsilon*math.dist(a,b) and all(min(a[k],b[k])-epsilon<=p[k]<=max(a[k],b[k])+epsilon for k in (0,1))
    for i in range(count):
        a,b=points[i],points[(i+1)%len(points)];keys=[];candidates=set()
        for x in range(math.floor((min(a[0],b[0])-epsilon)/cell),math.floor((max(a[0],b[0])+epsilon)/cell)+1):
            for y in range(math.floor((min(a[1],b[1])-epsilon)/cell),math.floor((max(a[1],b[1])+epsilon)/cell)+1):
                key=x,y;keys.append(key);candidates.update(buckets[key])
        for j in candidates:
            if i-j==1 or (closed and i==count-1 and j==0):continue
            c,d=points[j],points[(j+1)%len(points)]
            if (cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0) or any((touches(a,b,p) for p in (c,d))) or any((touches(c,d,p) for p in (a,b))):
                return False
        for key in keys:buckets[key].append(i)
    return True


def frame(points,hint,strict=True):
    values=np.array([tuple(p)[:3] for p in points]);origin=values.mean(axis=0)
    _,singular,axes=np.linalg.svd(values-origin,full_matrices=False)
    scale=max(np.linalg.norm(values-origin,axis=1).max(),1e-10)
    if scale<1e-8:raise ValueError('Floater: у кривой нулевой размер.')
    if len(singular)<2 or singular[1]<scale*1e-7:
        tangent=max((b-a for a,b in zip(points,points[1:])),key=lambda p:p.length()).normal()
        normal=om.MVector(hint)-tangent*(om.MVector(hint)*tangent)
        if normal.length()<1e-8:
            seed=min((om.MVector(1,0,0),om.MVector(0,1,0),om.MVector(0,0,1)),key=lambda p:abs(p*tangent))
            normal=seed-tangent*(seed*tangent)
    else:normal=om.MVector(*axes[-1])
    normal.normalize()
    if normal*om.MVector(hint)<0:normal=-normal
    origin=om.MPoint(*origin)
    if strict and any(abs((p-origin)*normal)>max(scale*1e-5,1e-7) for p in points):
        raise ValueError('Floater: кривая должна лежать в одной плоскости.')
    u=max((p-origin for p in points),key=lambda p:p.length());u-=normal*(u*normal);u.normalize()
    v=normal^u
    return origin,u,v,normal,scale


def sample(curve,matrix,width):
    cvs=[om.MPoint(p)*matrix for p in curve.cvPositions()]
    if len(cvs)<2 or any(not math.isfinite(p[k]) for p in cvs for k in range(3)):
        raise ValueError('Floater: кривая не содержит корректных точек.')
    span=max(max(p[k] for p in cvs)-min(p[k] for p in cvs) for k in range(3))
    tolerance=max(span*1e-7,min(span*.0005,width*.05),1e-7)
    if curve.degree==1:points=cvs
    else:
        start,end=curve.knotDomain;knots=sorted(set([start,end]+[k for k in curve.knots() if start<k<end]));points=[]
        def point(t):return curve.getPointAtParam(t)*matrix
        def part(a,b,p,q,level=0):
            ts=[a+(b-a)*f for f in (.25,.5,.75)];middle=[point(t) for t in ts];edge=q-p;length=edge*edge
            error=max((r-(p+edge*max(0.,min(1.,((r-p)*edge)/length)))).length() if length>1e-20 else (r-p).length() for r in middle)
            if error<=tolerance:points.append(p)
            else:
                if level>=12 or len(points)>2048:raise ValueError('Floater: слишком сложная кривая. Упростите её или увеличьте Opening Width.')
                part(a,ts[1],p,middle[1],level+1);part(ts[1],b,middle[1],q,level+1)
        for a,b in zip(knots,knots[1:]):part(a,b,point(a),point(b))
        points.append(point(end))
    epsilon=max(span*1e-8,1e-8);closed=curve.form!=om.MFnNurbsCurve.kOpen or (points[-1]-points[0]).length()<=epsilon
    compact=[]
    for p in points:
        if not compact or (p-compact[-1]).length()>epsilon:compact.append(p)
    if closed and len(compact)>1 and (compact[0]-compact[-1]).length()<=epsilon:compact.pop()
    compact=simplify(compact,closed,tolerance)
    if len(compact)<(3 if closed else 2):raise ValueError('Floater: у контура недостаточно разных точек.')
    return compact,closed


DEFAULT_PROFILE = ((0.,1.),(.34,1.),(1.,0.))


class Profile(list):
    def __init__(self, knots, steps=1):
        super().__init__(knots)
        self.steps=max(1,min(6,int(steps)))


def decode_profile(text):
    import json
    value=json.loads(text) if text else None
    if isinstance(value,dict):
        return Profile(value['knots'],value.get('steps',1))
    return Profile(value or DEFAULT_PROFILE)


def profile_value(x, knots):
    """Cubic Hermite interpolation with monotone slopes and a flat crown."""
    def slope(i):
        if not i:return 0.
        a,b=knots[i-1],knots[i]
        u=(b[1]-a[1])/max(b[0]-a[0],1e-8)
        if i==len(knots)-1:return u
        c=knots[i+1]
        v=(c[1]-b[1])/max(c[0]-b[0],1e-8)
        return 2*u*v/(u+v) if u*v>0 else 0.
    for i,((a,u),(b,v)) in enumerate(zip(knots,knots[1:])):
        if x<=b:
            t=max(0.,(x-a)/max(b-a,1e-8))
            return u+(v-u)*t*t*(3-2*t)+(b-a)*t*(1-t)*((1-t)*slope(i)-t*slope(i+1))
    return 0.


def profile_distances(width,knots):
    count=getattr(knots,'steps',1)
    return [width*.5*(b if i==count else a+(b-a)*i/count)
            for (a,_),(b,_) in zip(knots,knots[1:]) for i in range(1,count+1)]


def relief(d,width,height,reverse,lift,knots):
    x=abs(d)*2/width
    if not reverse:lift+=height
    if x>=1:return lift,0.
    amplitude=height if reverse else -height
    derivative=(profile_value(min(1.,x+.0001),knots)-profile_value(max(0.,x-.0001),knots))/.0002
    # Locked normals need the actual adjacent slopes on a sparse cage.
    # Hermite tangents alone can shade a whole trapezoid as a flat plane.
    if getattr(knots,'steps',1)==1:
        for i in range(1,len(knots)-1):
            if abs(x-knots[i][0])<1e-8:
                a,u=knots[i-1]
                b,v=knots[i+1]
                derivative=(v-u)/max(b-a,1e-8)
                break
    return lift+amplitude*profile_value(x,knots),amplitude*derivative*(2/width if d>0 else -2/width) if d else 0.


def read_profile(node,data):
    attr=om.MFnDependencyNode(node).attribute('profileCurve')
    return decode_profile(data.inputValue(attr).asString())


def finish_tips(plan,tips,width,height,skirt,reverse,surface=None,lift=0.,knots=DEFAULT_PROFILE):
    """Chamfer the relief into a rectangular skirt, sharing the end row."""
    vertices,faces,normals,uvs,uv_ids=plan
    if not tips:return plan
    # Reserve separate UV islands for the tips.
    uvs[:]=[(u,v*.8) for u,v in uvs]
    half=width*.5
    steps=profile_distances(width,knots)
    if skirt>1e-8:steps.extend([half+skirt_support(width,skirt),half+skirt])
    for index,(row,origin,n,lateral,offsets) in enumerate(tips):
        side=lateral.normal()
        outward=(n^side).normal()
        start=len(uvs)
        for k,d in enumerate([0.]+steps):
            for j in range(len(row)):
                uvs.append(((index+j/(len(row)-1))/len(tips),.81+.19*d/steps[-1]))
            if not k:continue
            nxt=[]
            for x in offsets:
                bevel=max(0.,min(1.,(abs(x)/half-.34)/.66))
                advance=d*(1.-.4*bevel) if d<=half else d
                base=origin+side*x+outward*advance
                normal=n
                if surface:
                    projected,local=surface.closest(base)
                    # At an open border avoid collapsing the extension onto one edge.
                    if local*n>.5 and abs((projected-base)*outward)<d*.5:
                        base,normal=projected,local
                r=max(abs(x),d)
                h,slope=relief(r,width,height,reverse,lift,knots)
                radial=(side*x+outward*d).normal() if abs(x)==d else (
                    outward if d>abs(x) else side*math.copysign(1.,x))
                radial=(radial-normal*(normal*radial)).normal()
                nxt.append(len(vertices))
                vertices.append(base+normal*h)
                normals.append((normal-radial*slope).normal())
            for j in range(len(row)-1):
                face=[row[j],row[j+1],nxt[j+1],nxt[j]]
                a,b,c,e=[vertices[v] for v in face]
                if min(((b-a)^(c-a))*n,((c-a)^(e-a))*n)<=0:
                    raise OffsetError('Floater: уменьшите ширину или юбку на конце линии.')
                faces.append(face)
                u=start+(k-1)*len(row)+j
                uv_ids.extend([u,u+1,u+1+len(row),u+len(row)])
            row=nxt
    return plan


def build(points,closed,width,height,skirt,hint=(0,1,0),reverse=False,lift=0.,knots=DEFAULT_PROFILE):
    if any(not math.isfinite(v) for v in (width,height,skirt)) or width<=0 or height<0 or skirt<0:
        raise ValueError('Floater: Opening Width должен быть больше нуля; Height и Skirt — неотрицательные.')
    origin,u,v,normal,scale=frame(points,hint,strict=False);epsilon=max(scale*1e-9,1e-9)
    xy=[((p-origin)*u,(p-origin)*v) for p in points]
    depth=[(p-origin)*normal for p in points]
    spatial=any(abs(value)>max(scale*1e-5,1e-7) for value in depth)
    if closed and sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(xy,xy[1:]+xy[:1]))<0:
        xy.reverse();depth.reverse()
    if not _simple(xy,closed,epsilon):
        raise ValueError('Floater: проекция кривой на её основную плоскость пересекает сама себя.' if spatial else 'Floater: кривая пересекает сама себя.')
    count=len(xy);edges=[]
    for i in range(count if closed else count-1):
        a,b=xy[i],xy[(i+1)%count];length=math.dist(a,b)
        if length<=epsilon:raise ValueError('Floater: в кривой совпадают соседние точки.')
        edges.append(((b[0]-a[0])/length,(b[1]-a[1])/length))
    offsets=[]
    for i in range(count):
        if not closed and i==0:t=edges[0];offsets.append((-t[1],t[0]));continue
        if not closed and i==count-1:t=edges[-1];offsets.append((-t[1],t[0]));continue
        a,b=edges[i-1],edges[i%len(edges)];den=1+a[0]*b[0]+a[1]*b[1]
        if den<1e-5:raise ValueError('Floater: слишком резкий разворот кривой.')
        offsets.append(((-a[1]-b[1])/den,(a[0]+b[0])/den))
    half=width*.5
    radii=profile_distances(width,knots)
    profile=[(d,*relief(d,width,height,reverse,lift,knots)) for d in [-r for r in reversed(radii)]+[0.]+radii]
    if skirt>epsilon:
        support=skirt_support(width,skirt)
        base_height=lift if reverse else lift+height
        profile=[(-half-skirt,base_height,0.),(-half-support,base_height,0.)]+profile+[(half+support,base_height,0.),(half+skirt,base_height,0.)]
    loops=[]
    for distance,_,_ in profile:
        ring=[(p[0]+distance*m[0],p[1]+distance*m[1]) for p,m in zip(xy,offsets)]
        for i,t in enumerate(edges):
            a,b=ring[i],ring[(i+1)%count]
            if (b[0]-a[0])*t[0]+(b[1]-a[1])*t[1]<=epsilon:
                raise OffsetError('Floater: Opening Width или Skirt слишком велики для этого контура.')
        if not _simple(ring,closed,epsilon):raise OffsetError('Floater: юбка пересекается. Уменьшите Opening Width или Skirt.')
        loops.append(ring)
    vertices=[];normals=[];columns=len(profile)
    for i,m in enumerate(offsets):
        lateral=u*m[0]+v*m[1];length=lateral.length();direction=lateral/length
        for j,(_,h,slope) in enumerate(profile):
            # Preserve the actual curve depth, including freehand strokes
            # drawn on a gently curved surface, rather than flattening it.
            x,y=loops[j][i];vertices.append(origin+u*x+v*y+normal*(h+depth[i]))
            normals.append((normal-direction*(slope/length)).normal())
    if spatial:
        for i,m in enumerate(offsets):
            lateral=u*m[0]+v*m[1]
            for j,(_,_,slope) in enumerate(profile):
                index=i*columns+j;point=vertices[index];tangent=om.MVector()
                if closed or i>0:tangent+=(point-vertices[((i-1)%count)*columns+j]).normal()
                if closed or i<count-1:tangent+=(vertices[((i+1)%count)*columns+j]-point).normal()
                normals[index]=(tangent^(lateral+normal*slope)).normal()
    # A planar UV island has no artificial cut across the closed groove.
    projected=[loops[j][i] for i in range(count) for j in range(columns)]
    minimum=[min(p[k] for p in projected) for k in (0,1)]
    span=[max(p[k] for p in projected)-minimum[k] for k in (0,1)]
    uvs=[tuple((p[k]-minimum[k])/max(span[k],epsilon) for k in (0,1)) for p in projected];faces=[];uv_ids=[]
    for i in range(len(edges)):
        nxt=(i+1)%count
        for j in range(columns-1):
            faces.append([i*columns+j,nxt*columns+j,nxt*columns+j+1,i*columns+j+1])
            uv_ids.extend(faces[-1])
    tips=[]
    if not closed:
        for i,sign in ((0,1),(count-1,-1)):
            m=offsets[i]
            row=list(range(i*columns,(i+1)*columns))[::sign]
            tips.append((row,points[i],normal,(u*m[0]+v*m[1])*sign,[d for d,_,_ in profile]))
    return finish_tips((vertices,faces,normals,uvs,uv_ids),tips,width,height,skirt,reverse,lift=lift,knots=knots)


def mesh(plan):
    vertices,faces,normals,uvs,uv_ids=plan;data=om.MFnMeshData().create();fn=om.MFnMesh()
    fn.create(vertices,[4]*len(faces),[v for f in faces for v in f],parent=data)
    fn.setUVs([p[0] for p in uvs],[p[1] for p in uvs]);fn.assignUVs([4]*len(faces),uv_ids)
    fn=om.MFnMesh(data)
    fn.setEdgeSmoothings(list(range(fn.numEdges)),[True]*fn.numEdges);fn.cleanupEdgeSmoothing()
    fn=om.MFnMesh(data)
    # Flush Maya's pending smoothing normals before authoring the profile.
    fn.getNormals()
    # This setter already authors locked normals. An extra lock call on a
    # fresh mesh can replace them with geometric face normals in Maya.
    fn.setVertexNormals(normals,list(range(len(vertices))))
    fn.updateSurface()
    return data
