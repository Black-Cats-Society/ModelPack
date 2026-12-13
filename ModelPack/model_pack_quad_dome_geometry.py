"""Quad domes over planar or gently bent footprints."""
import math
import numpy as np


class Patch:
    def __init__(self, boundary, normal):
        p=np.asarray(boundary,dtype=float);n=np.asarray(normal,dtype=float)
        if len(p)<4 or len(p)%2:raise ValueError('Quad Dome: нужен чётный контур минимум из четырёх вершин.')
        n/=np.linalg.norm(n);self.normal=n;self.origin=p.mean(axis=0)
        offsets=p-self.origin;self.scale=float(np.linalg.norm(offsets,axis=1).max())
        if self.scale<1e-8:raise ValueError('Quad Dome: поверхность имеет нулевой размер.')
        planar=np.max(np.abs(offsets@n))<=max(1e-7,self.scale*1e-4)
        if not planar:
            best_fit=np.linalg.svd(offsets,full_matrices=False)[2][-1]
            n=best_fit if best_fit@n>=0 else -best_fit
            self.normal=n
        u=offsets[np.linalg.norm(offsets,axis=1).argmax()].copy();u-=n*(u@n);u/=np.linalg.norm(u)
        v=np.cross(n,u);self.u=u;self.v=v
        xy=np.column_stack((offsets@u,offsets@v))
        area=np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))*.5
        self.reverse=area<0
        self.order=list(reversed(range(len(p)))) if self.reverse else list(range(len(p)))
        self.boundary=p[self.order];xy=xy[self.order]
        edges=np.roll(xy,-1,axis=0)-xy
        if np.min(np.linalg.norm(edges,axis=1))<self.scale*1e-8:raise ValueError('Quad Dome: в контуре есть совпадающие вершины.')
        if abs(area)<=self.scale**2*1e-10:raise ValueError('Quad Dome: контур имеет нулевую площадь.')
        self.radius=math.sqrt(abs(area)/math.pi)
        self.radial_crown=not planar or any(np.min(cross2(edge,xy-start))<-self.scale**2*1e-8
                                           for start,edge in zip(xy,edges))
        self.round_rim=False
        if self.radial_crown:
            center=visible_center(xy/self.scale)*self.scale
            self.origin+=u*center[0]+v*center[1]
            self.xy=xy-center
            return
        # Polygon area centroid, independent of uneven perimeter sampling.
        q=np.roll(xy,-1,axis=0);cross=xy[:,0]*q[:,1]-xy[:,1]*q[:,0]
        center=np.sum((xy+q)*cross[:,None],axis=0)/(3*cross.sum())
        # Ignore inserted straight-edge samples when fitting the original
        # circular/elliptical support. Odd-side resampling must not bias it.
        previous=np.roll(edges,1,axis=0)
        turning=np.abs(previous[:,0]*edges[:,1]-previous[:,1]*edges[:,0])>self.scale**2*1e-9
        samples=xy[turning]/self.scale;fitted_metric=None
        circle=np.linalg.lstsq(np.column_stack((2*samples,np.ones(len(samples)))),np.sum(samples*samples,axis=1),rcond=None)[0]
        radii=np.linalg.norm(samples-circle[:2],axis=1)
        circular_center=circle[:2]*self.scale
        # An obtuse triangle fits a circle too, but its circumcenter is
        # outside the cap and circular resampling can fold the split rim.
        if radii.max()-radii.min()<1e-5 and np.all(cross2(edges,circular_center-xy)>self.scale**2*1e-8):
            center=circular_center;fitted_metric=np.eye(2)/(radii.mean()*self.scale)**2
        elif len(samples)>=5:
            x,y=samples[:,0],samples[:,1]
            fit=np.linalg.lstsq(np.column_stack((x*x,2*x*y,y*y,x,y)),np.ones(len(x)),rcond=None)[0]
            matrix=np.array([[fit[0],fit[1]],[fit[1],fit[2]]])
            if np.linalg.eigvalsh(matrix).min()>1e-8:
                c=-.5*np.linalg.solve(matrix,fit[3:]);metric=matrix/(1+c@matrix@c)
                error=np.max(np.abs(np.sum(((samples-c)@metric)*(samples-c),axis=1)-1))
                if error<1e-4 and np.all(cross2(edges,c*self.scale-xy)>self.scale**2*1e-8):
                    center=c*self.scale;fitted_metric=metric/self.scale**2
        self.round_rim=fitted_metric is not None
        self.origin+=u*center[0]+v*center[1];xy-=center
        self.xy=xy
        # A positive quadratic fit gives ellipse normals after arbitrary scale
        # and shear. Fall back to a circular metric for undersampled contours.
        z=xy/self.scale
        coefficients=np.linalg.lstsq(np.column_stack((z[:,0]**2,2*z[:,0]*z[:,1],z[:,1]**2)),
                                     np.ones(len(z)),rcond=None)[0]
        metric=np.array([[coefficients[0],coefficients[1]],[coefficients[1],coefficients[2]]])/self.scale**2
        self.metric=fitted_metric if fitted_metric is not None else metric if np.linalg.eigvalsh(metric).min()>1e-10/self.scale**2 else np.eye(2)/self.radius**2

    def crown(self):
        count=len(self.xy);a=max(1,count//4);b=count//2-a
        if count==6:
            # Three ordinary quads meet at one valence-three vertex; no
            # triangulated pole and no flattened two-cell rectangular crown.
            return [tuple(p) for p in self.xy]+[(0.,0.)],[[6,i,(i+1)%6,(i+2)%6] for i in (0,2,4)]
        boundary=([(i,0) for i in range(a)]+[(a,j) for j in range(b)]+
                  [(i,b) for i in range(a,0,-1)]+[(0,j) for j in range(b,0,-1)])
        points={p:self.xy[i].copy() for i,p in enumerate(boundary)}
        interior=[(i,j) for j in range(1,b) for i in range(1,a)]
        if interior:
            lookup={p:i for i,p in enumerate(interior)}
            matrix=np.eye(len(interior))*4;rhs=np.zeros((len(interior),2))
            for p,row in lookup.items():
                for other in ((p[0]-1,p[1]),(p[0]+1,p[1]),(p[0],p[1]-1),(p[0],p[1]+1)):
                    if other in lookup:matrix[row,lookup[other]]-=1
                    else:rhs[row]+=points[other]
            for p,value in zip(interior,np.linalg.solve(matrix,rhs)):points[p]=value
        keys=boundary+interior;indices={p:i for i,p in enumerate(keys)}
        faces=[[indices[i,j],indices[i+1,j],indices[i+1,j+1],indices[i,j+1]] for j in range(b) for i in range(a)]
        return [tuple(points[p]) for p in keys],faces

    def radial(self, point):
        """Ellipsoid coordinates, without polygon-ray ripples at the crown."""
        p=np.asarray(point);length=float(np.linalg.norm(p))
        if length<self.scale*1e-12:return 0.,p
        return min(1.,math.sqrt(float(p@self.metric@p))),p

    def build(self, height, rings):
        if not math.isfinite(height) or abs(height)<=self.scale*1e-6:raise ValueError('Quad Dome: модуль высоты слишком мал.')
        if not isinstance(rings,int) or not 1<=rings<=32:raise ValueError('Quad Dome: Rings должен быть от 1 до 32.')
        count=len(self.xy);points=[tuple(p) for p in self.boundary];faces=[]
        top_angle=math.pi/12 if count==4 else math.pi/4
        rim_vectors = (self.boundary-self.origin if self.radial_crown else
                       self.xy[:,0,None]*self.u+self.xy[:,1,None]*self.v)
        for ring in range(1,rings+1):
            angle=math.pi/2+(top_angle-math.pi/2)*ring/rings
            points.extend(map(tuple,self.origin+rim_vectors*math.sin(angle)+self.normal*height*math.cos(angle)))
            base=(ring-1)*count;upper=ring*count
            faces.extend([base+i,base+(i+1)%count,upper+(i+1)%count,upper+i] for i in range(count))
        if self.radial_crown:
            if count==4:
                faces.append(list(range(rings*count,(rings+1)*count)))
            else:
                # Each quad covers two adjacent sectors that see the apex.
                apex=len(points);points.append(tuple(self.origin+self.normal*height))
                faces.extend([apex,rings*count+i,rings*count+(i+1)%count,rings*count+(i+2)%count]
                             for i in range(0,count,2))
            normals=vertex_normals(points,faces)
            if self.reverse:faces=[list(reversed(face)) for face in faces]
            return points,faces,normals
        crown,cells=self.crown();lookup=list(range(rings*count,(rings+1)*count))
        for xy in crown[count:]:
            rho,p=self.radial(xy);angle=top_angle*rho
            radial=math.sin(angle)/rho if rho>1e-12 else top_angle
            lookup.append(len(points))
            points.append(tuple(self.origin+self.u*p[0]*radial+self.v*p[1]*radial+self.normal*height*math.cos(angle)))
        faces.extend([lookup[i] for i in cell] for cell in cells)
        normals=[]
        for index,point in enumerate(points):
            delta=np.asarray(point)-self.origin;xy=np.array([delta@self.u,delta@self.v])
            gradient=self.metric@xy
            normal=self.u*gradient[0]+self.v*gradient[1]+self.normal*(0. if index<count else delta@self.normal)/height**2
            # Reflection into the surface keeps the original face winding.
            # The recess points toward its empty interior, not into the solid.
            if height<0:normal=-normal
            normal/=np.linalg.norm(normal);normals.append(tuple(normal))
        if self.reverse:faces=[list(reversed(f)) for f in faces]
        return points,faces,normals


def cross2(a, b):
    return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]


def visible_center(xy):
    """Intersect the inward half-planes so every rim edge sees the crown."""
    error='Quad Dome: контур должен быть простым и видимым целиком из одной внутренней точки.'
    kernel=np.array([[-2.,-2.],[2.,-2.],[2.,2.],[-2.,2.]])
    edges=np.roll(xy,-1,axis=0)-xy
    for start,edge in zip(xy,edges):
        # Keep the apex strictly clear of every rim edge.
        distances=cross2(edge,kernel-start)/np.linalg.norm(edge)-1e-7
        clipped=[]
        for a,b,da,db in zip(kernel,np.roll(kernel,-1,axis=0),distances,np.roll(distances,-1)):
            if da>=0:clipped.append(a)
            if (da>=0)!=(db>=0):clipped.append(a+(b-a)*(da/(da-db)))
        if len(clipped)<3:raise ValueError(error)
        kernel=np.asarray(clipped)
    center=kernel.mean(axis=0)
    vectors=xy-center;following=np.roll(vectors,-1,axis=0)
    angle=np.arctan2(cross2(vectors,following),np.sum(vectors*following,axis=1))
    if np.any(angle<=0) or not math.isclose(float(angle.sum()),2*math.pi,abs_tol=1e-6):raise ValueError(error)
    return center


def vertex_normals(points, faces):
    positions=np.asarray(points);quads=positions[faces]
    diagonals=quads[:,2]-quads[:,0]
    areas=np.cross(quads[:,1]-quads[:,0],diagonals)+np.cross(diagonals,quads[:,3]-quads[:,0])
    normals=np.zeros_like(positions)
    for corners in np.asarray(faces).T:
        np.add.at(normals,corners,areas)
    return list(map(tuple,normals/np.linalg.norm(normals,axis=1)[:,None]))
