"""Face-region controls and topology for rectangular ReSegments selections."""
from collections import Counter, defaultdict, deque
from math import cos, floor, gcd, nextafter, sin, tau
import numpy as np
from maya.api import OpenMaya as om
from recurve_bulk import ints, native, splice


def polygon_edges(vertices):
    return zip(vertices, vertices[1:] + vertices[:1])


def edge_key(a, b):
    return (a, b) if a < b else (b, a)


def append_faces(original, counts, replacements, patch):
    counts, ids = splice(original, counts, replacements)
    patch_counts = np.fromiter(map(len, patch), dtype=np.int32, count=len(patch))
    patch_ids = np.fromiter((index for face in patch for index in face), dtype=np.int32)
    return np.concatenate((counts, patch_counts)), np.concatenate((ids, patch_ids))


def resample_grid_axis(points, samples, axis, closed):
    rows = np.moveaxis(points,axis,0)
    if closed:
        controls = np.concatenate((rows[-2:-1],rows,rows[1:2]))
    else:
        controls = np.concatenate((2*rows[:1]-rows[1:2],rows,2*rows[-1:]-rows[-2:-1]))
    index = np.minimum(np.floor(samples).astype(int),len(rows)-2)
    t = (np.asarray(samples)-index)[:,None,None]
    a,b,c,d = (controls[index+offset] for offset in range(4))
    result = b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d)))
    return np.moveaxis(result,0,axis)


def resample_grid_ring(points, count, axis):
    from recurve_strip import circle, periodic_samples

    rows = np.moveaxis(points, axis, 0)
    result = np.empty((count + 1, rows.shape[1], 3))
    for index in range(rows.shape[1]):
        ring = [tuple(point) for point in rows[:-1, index]]
        fit = circle(ring)
        if fit is None:
            result[:, index] = periodic_samples(ring, count)
        else:
            center, radius, _, u, v, _ = fit
            result[:, index] = [
                tuple(center + (u * cos(tau * i / count) + v * sin(tau * i / count)) * radius)
                for i in range(count + 1)
            ]
            result[0, index] = result[-1, index] = ring[0]
    return np.moveaxis(result, 0, axis)


class GridSource:
    """Bulk arrays from the immutable mesh snapshot used by each preview."""

    def __init__(self, source):
        self.source = source
        self.fn = om.MFnMesh(source)
        self.counts, self.indices = map(ints, self.fn.getVertices())
        self.offsets = np.concatenate(([0], np.cumsum(self.counts, dtype=np.int64)))
        self.vertex_count = self.fn.numVertices
        self.vertex_uses = np.bincount(self.indices, minlength=self.vertex_count)
        following = np.roll(self.indices, -1)
        following[self.offsets[1:]-1] = self.indices[self.offsets[:-1]]
        keys = np.minimum(self.indices, following).astype(np.int64)*self.vertex_count
        keys += np.maximum(self.indices, following)
        keys, uses = np.unique(keys, return_counts=True)
        self.edge_counts = dict(zip(keys.tolist(), uses.tolist()))
        self.hard_edges = {edge_key(*self.fn.getEdgeVertices(edge)) for edge in range(self.fn.numEdges)
                           if not self.fn.isEdgeSmooth(edge)}
        self.uv_sets = {}
        for name in self.fn.getUVSetNames():
            us, vs = self.fn.getUVs(name)
            counts, ids = map(ints, self.fn.getAssignedUVs(name))
            self.uv_sets[name] = (list(us), list(vs), counts, ids)

    def polygon(self, face):
        return self.indices[self.offsets[face]:self.offsets[face+1]].tolist()

    def edge_uses(self, key):
        a,b = key
        return self.edge_counts.get(a*self.vertex_count+b,0) if b<self.vertex_count else 0


class GridSelectionError(ValueError):
    """The current face selection does not yet describe a rectangular grid."""


class SegmentGrid:
    """A rectangular quad lattice, optionally wrapped along one axis."""

    def __init__(self, fn, faces):
        self.faces = sorted(set(faces))
        selected = {face: list(fn.getPolygonVertices(face)) for face in self.faces}
        if not selected:
            raise GridSelectionError('ReSegments: выделите полигоны.')
        if any(len(vertices)!=4 for vertices in selected.values()):
            raise GridSelectionError('ReSegments: выделите прямоугольную область из четырёхугольников.')
        uses = defaultdict(list)
        for face,vertices in selected.items():
            for index, (a, b) in enumerate(polygon_edges(vertices)):
                uses[edge_key(a, b)].append((face, index, a, b))
        if any(len(pairs) > 2 for pairs in uses.values()):
            raise GridSelectionError('ReSegments: сетка должна быть многообразной.')

        first = self.faces[0]
        positions = {first: [(0, 0), (1, 0), (1, 1), (0, 1)]}
        queue = deque([first])
        periods = [0,0]
        while queue:
            face = queue.popleft()
            vertices = selected[face]
            coords = positions[face]
            for i, (a, b) in enumerate(polygon_edges(vertices)):
                for other, j, c, d in uses[edge_key(a, b)]:
                    if face == other:
                        continue
                    if (a, b) != (d, c):
                        raise GridSelectionError('ReSegments: исправьте ориентацию полигонов сетки.')
                    x, y = coords[i]
                    u, v = coords[(i+1)%4]
                    oriented = [(u,v), (x,y), (x+v-y,y+x-u), (u+v-y,v+x-u)]
                    aligned = [oriented[(k-j)%4] for k in range(4)]
                    if other not in positions:
                        positions[other] = aligned
                        queue.append(other)
                    elif positions[other] != aligned:
                        offsets = [(a-c,b-d) for (a,b),(c,d) in zip(aligned,positions[other])]
                        du,dv = offsets[0]
                        if any(offset!=(du,dv) for offset in offsets) or (du and dv):
                            raise GridSelectionError('ReSegments: направление сетки меняется на стыке.')
                        periods = [gcd(periods[0],du),gcd(periods[1],dv)]
        if all(periods) or any(0<period<3 for period in periods):
            raise GridSelectionError('ReSegments: выделите прямоугольную сетку или один замкнутый пояс квадов.')
        self.periods = tuple(periods)

        xmin = min(x for coords in positions.values() for x, _ in coords)
        ymin = min(y for coords in positions.values() for _, y in coords)
        if any(periods):
            first_vertex = min(v for ring in selected.values() for v in ring)
            first_face = next(face for face, ring in selected.items() if first_vertex in ring)
            x, y = positions[first_face][selected[first_face].index(first_vertex)]
            # Start periodic resampling on the existing UV cut. Both
            # exterior rows then keep the two sides of the cut distinct.
            axis=0 if periods[0] else 1
            cuts=Counter()
            for edge,adjacent in uses.items():
                if len(adjacent)!=2:continue
                (a,i,_,_),(b,j,_,_)=adjacent
                start=positions[a][i][axis]
                if start!=positions[a][(i+1)%4][axis]:continue
                for name in fn.getUVSetNames():
                    try:
                        if any(fn.getPolygonUVid(a,selected[a].index(v),name)!=
                               fn.getPolygonUVid(b,selected[b].index(v),name) for v in edge):
                            cuts[start%periods[axis]]+=1
                    except RuntimeError:
                        continue
            if cuts:
                origin=cuts.most_common(1)[0][0]
                if axis==0:x=origin
                else:y=origin
            if periods[0]:
                xmin = x
            if periods[1]:
                ymin = y
        lattice = {}
        vertex_coords = {}
        self.cells = {}
        self.sample_axes = {}
        for face, coords in positions.items():
            vertices = selected[face]
            coords = [(x-xmin,y-ymin) for x,y in coords]
            lower = (min(x for x,_ in coords), min(y for _,y in coords))
            cell = self.wrap(*lower)
            coords = [(x+cell[0]-lower[0],y+cell[1]-lower[1]) for x,y in coords]
            lower = cell
            if lower in self.cells:
                raise GridSelectionError('ReSegments: ячейки выделенной сетки перекрываются.')
            self.cells[lower] = face
            (x,y),(s,t),_,(p,q) = coords
            self.sample_axes[face] = (x,y,s-x,t-y,p-x,q-y)
            for vertex, uv in zip(vertices,coords):
                uv = self.wrap(*uv)
                if lattice.setdefault(uv,vertex) != vertex or vertex_coords.setdefault(vertex,uv) != uv:
                    raise GridSelectionError('ReSegments: выделите сетку без разрывов и полюсов.')
        self.counts = (periods[0] or max(u for u,_ in lattice),periods[1] or max(v for _,v in lattice))
        nu,nv = self.counts
        if len(positions) != len(selected) or len(self.cells) != nu*nv:
            raise GridSelectionError('ReSegments: выделите один прямоугольник без пропусков.')
        self.lattice = lattice
        self.vertex_coords = vertex_coords
        self.polygons = selected
        self.points = fn.getPoints()
        self.mesh_data = None

    def wrap(self, u, v):
        pu,pv = self.periods
        return (u%pu if pu else u, v%pv if pv else v)

    def owner(self, u, v):
        nu,nv = self.counts
        u,v = self.wrap(floor(u),floor(v))
        return self.cells[min(u,nu-1),min(v,nv-1)]

    def sample(self, u, v, face):
        """Interpolate on the source quad's surface in its local coordinates."""
        x,y,ux,uy,vx,vy = self.sample_axes[face]
        pu,pv = self.periods
        if pu and abs(u-x)>1:u += pu if u<x else -pu
        if pv and abs(v-y)>1:v += pv if v<y else -pv
        dx,dy = u-x,v-y
        s,t = dx*ux+dy*uy,dx*vx+dy*vy
        if t<=s:
            weights = ((0,1-s),(1,s-t),(2,t))
        else:
            weights = ((0,1-t),(2,s),(3,t-s))
        return tuple((corner,weight) for corner,weight in weights if weight>1e-12)

    def rebuild(self, source, counts, triangulate=False, *, face_remap=None, selected_owners=None):
        from recurve import transfer_face_groups, triangulate_corners

        if self.mesh_data is None or self.mesh_data.source!=source:
            self.mesh_data = GridSource(source)
        mesh = self.mesh_data
        nu,nv = self.counts
        cu,cv = counts
        if any(period and count<3 for period,count in zip(self.periods,counts)):
            raise ValueError('ReSegments: замкнутому направлению нужно минимум три сегмента.')
        us = [i*nu/cu for i in range(cu+1)]
        vs = [i*nv/cv for i in range(cv+1)]
        points = om.MPointArray(self.points)
        grid_points = np.array([[tuple(self.points[self.lattice[self.wrap(u,v)]])[:3]
                                 for v in range(nv+1)] for u in range(nu+1)])
        ring_changed = False
        for axis, old, count, samples in ((0, nu, cu, us), (1, nv, cv, vs)):
            if count != old and not self.periods[axis]:
                grid_points = resample_grid_axis(grid_points, samples, axis, False)
        for axis, old, count in ((0, nu, cu), (1, nv, cv)):
            if count != old and self.periods[axis]:
                grid_points = resample_grid_ring(grid_points, count, axis)
                ring_changed = True
        u_index = {value:index for index,value in enumerate(us)}
        v_index = {value:index for index,value in enumerate(vs)}
        vertices = dict(self.lattice)
        boundary = {}
        boundary_coords = {}
        splits = {}
        protected = {}
        hard_edges = set()
        polygons = dict(self.polygons)
        selected = set(self.faces)
        seam_uses = {}
        samples_cache = {}

        def sample(u,v,face):
            key = u,v,face
            if key not in samples_cache:
                samples_cache[key] = self.sample(u,v,face)
            return samples_cache[key]

        def vertex(u,v):
            uv = self.wrap(u,v)
            if uv not in vertices:
                vertices[uv] = len(points)
                points.append(om.MPoint(*grid_points[u_index[u], v_index[v]].tolist()))
            elif ring_changed:
                points[vertices[uv]] = om.MPoint(*grid_points[u_index[u], v_index[v]].tolist())
            return vertices[uv]

        # Collapse or split each side into the new sample chain. Remapping the
        # old vertices also updates the surrounding fan, including faces that
        # meet the selection only at a vertex.
        for fixed,limit,samples,transpose in ((0,nu,us,False),(nv,nu,us,False),
                                              (0,nv,vs,True),(nu,nv,vs,True)):
            if self.periods[0 if transpose else 1]:
                continue
            def coord(value):
                return (fixed,value) if transpose else (value,fixed)
            old = [self.lattice[self.wrap(*coord(i))] for i in range(limit+1)]
            new = [vertex(*coord(value)) for value in samples]
            count = len(samples)-1
            buckets = [(2*i*count+limit)//(2*limit) for i in range(limit+1)]
            boundary.update((old_id,new[bucket]) for old_id,bucket in zip(old,buckets))
            boundary_coords.update((old_id,coord(samples[bucket])) for old_id,bucket in zip(old,buckets)
                                   if old_id!=new[bucket])
            for i,(a,b) in enumerate(zip(old,old[1:])):
                lo,hi = buckets[i:i+2]
                source_edge = edge_key(a,b)
                uses = mesh.edge_uses(source_edge)
                if uses>2:
                    raise ValueError('ReSegments: на границе выделения есть немногообразное ребро.')
                splits[a,b] = [(new[j],samples[j]-i) for j in range(lo+1,hi)]
                splits[b,a] = [(index,1-weight) for index,weight in reversed(splits[a,b])]
                if hi-lo>1:
                    protected[a,b] = protected[b,a] = frozenset(new[lo:hi+1])
                hard = source_edge in mesh.hard_edges
                for x,y in zip(new[lo:hi],new[lo+1:hi+1]):
                    key = edge_key(x,y)
                    seam_uses[key] = uses
                    if hard:hard_edges.add(key)
        for a,b in mesh.hard_edges:
            if (a,b) in splits:
                continue
            x,y = boundary.get(a,a),boundary.get(b,b)
            if x!=y:
                hard_edges.add(edge_key(x,y))

        affected = set()
        incident = om.MItMeshVertex(source)
        edited_vertices = boundary_coords.keys() | {a for (a,_),samples in splits.items() if samples}
        for index in edited_vertices:
            incident.setIndex(index)
            affected.update(incident.getConnectedFaces())
        replacements = {face:[] for face in selected}
        for face in sorted(affected-selected):
            polygon = mesh.polygon(face)
            polygons[face] = polygon
            corners = []
            for i,(a,b) in enumerate(polygon_edges(polygon)):
                corners.append((boundary.get(a,a),face,((i,1.),)))
                for index,weight in splits.get((a,b),()):
                    corners.append((index,face,((i,1-weight),((i+1)%len(polygon),weight))))
            rebuilt = [corner for i,corner in enumerate(corners) if corner[0]!=corners[i-1][0]]
            if len(rebuilt)<3:
                # A triangle with two seam vertices collapsed onto one sample
                # becomes an edge shared by the remaining exterior faces.
                replacements[face] = []
                continue
            indices = [corner[0] for corner in rebuilt]
            if len(set(indices))!=len(indices):
                raise ValueError('ReSegments: это число сегментов стянуло бы соседний полигон в одной вершине.')
            if indices!=polygon:
                if triangulate and len(rebuilt)>3 and any(splits.get(edge) for edge in polygon_edges(polygon)):
                    spans = [protected[edge] for edge in polygon_edges(polygon) if edge in protected]
                    source_corners = [(v,i,i,0.) for i,(v,_,_) in enumerate(rebuilt)]
                    replacements[face] = [[rebuilt[i] for _,i,_,_ in part]
                                          for part in triangulate_corners(source_corners,points,spans)]
                else:
                    replacements[face] = [rebuilt]

        from recurve_uv import seam_samples
        uv_axes={name:(seam_samples(self,mesh,0,nu,cu,name),
                       seam_samples(self,mesh,1,nv,cv,name)) for name in mesh.uv_sets}
        uv_patches={name:[] for name in mesh.uv_sets}
        patch = []
        patch_owners = []
        for v0,v1 in zip(vs,vs[1:]):
            for u0,u1 in zip(us,us[1:]):
                u,v = (u0+u1)/2,(v0+v1)/2
                owner = self.owner(u,v)
                corners = []
                for x,y in ((u0,v0),(u1,v0),(u1,v1),(u0,v1)):
                    # Prefer the UV side belonging to this cell at exact seams.
                    probe = self.owner(nextafter(x,u),nextafter(y,v))
                    corners.append((vertex(x,y),probe,sample(x,y,probe)))
                ia,ib=u_index[u0],v_index[v0]
                for name,(uv_u,uv_v) in uv_axes.items():
                    uv_part=[]
                    for a,b in ((ia,ib),(ia+1,ib),(ia+1,ib+1),(ia,ib+1)):
                        x,y=uv_u[a],uv_v[b]
                        probe=self.owner(nextafter(x,(uv_u[ia]+uv_u[ia+1])/2),
                                         nextafter(y,(uv_v[ib]+uv_v[ib+1])/2))
                        uv_part.append((corners[len(uv_part)][0],probe,sample(x,y,probe)))
                    uv_patches[name].append(uv_part)
                patch.append(corners)
                patch_owners.append(owner)

        old_faces = [polygons[face] for face in replacements]
        neighbors = {face:[[v for v,_,_ in corners] for corners in pieces]
                     for face,pieces in replacements.items()}
        patch_faces = [[v for v,_,_ in corners] for corners in patch]
        new_faces = [face for parts in neighbors.values() for face in parts]+patch_faces
        edge_delta = Counter(edge_key(a,b) for face in new_faces for a,b in polygon_edges(face))
        edge_delta.subtract(edge_key(a,b) for face in old_faces for a,b in polygon_edges(face))
        if (any(mesh.edge_uses(edge)+edge_delta[edge]!=uses for edge,uses in seam_uses.items())
                or any(delta>0 and mesh.edge_uses(edge)+delta>2 for edge,delta in edge_delta.items())):
            raise ValueError('ReSegments: с этим числом сегментов нельзя состыковать соседние полигоны.')
        used = {vertex for face in new_faces for vertex in face}
        old_uses = Counter(vertex for face in old_faces for vertex in face)
        removed = sorted(v for v in self.vertex_coords.keys()-used if old_uses[v]==mesh.vertex_uses[v])
        keep = np.ones(len(points),dtype=bool)
        keep[removed] = False
        kept = np.flatnonzero(keep)
        mapping = np.zeros(len(points),dtype=np.int32)
        mapping[kept] = np.arange(len(kept),dtype=np.int32)
        if len(removed)>1024:
            points = om.MPointArray([points[index] for index in kept.tolist()])
        else:
            for index in reversed(removed):
                points.remove(index)
        out_counts, connections = append_faces(mesh.indices,mesh.counts,neighbors,patch_faces)
        connections = mapping[connections]
        data = om.MFnMeshData().create()
        out = om.MFnMesh()
        out.create(points,native(out_counts),native(connections),parent=data)
        actual_counts,actual_indices = out.getVertices()
        if (out.numVertices!=len(points) or not np.array_equal(ints(actual_counts),out_counts)
                or not np.array_equal(ints(actual_indices),connections)):
            raise ValueError('ReSegments: Maya не смогла сохранить связность сетки.')
        if hard_edges:
            hard = {edge_key(int(mapping[a]),int(mapping[b])) for a,b in hard_edges if keep[a] and keep[b]}
            candidates = range(out.numEdges)
            if len(hard)*8<out.numEdges:
                # Sparse seams and open borders do not require a full edge scan.
                incident = om.MItMeshVertex(data)
                candidates = set()
                for index in {a for a,_ in hard}:
                    incident.setIndex(index)
                    candidates.update(incident.getConnectedEdges())
            edges = [edge for edge in candidates if edge_key(*out.getEdgeVertices(edge)) in hard]
            if edges:
                out.setEdgeSmoothings(edges,[False]*len(edges))
                out.cleanupEdgeSmoothing()
        face_counts = np.ones(len(mesh.counts),dtype=np.int32)
        for face,pieces in replacements.items():
            face_counts[face] = len(pieces)
        first_patch = len(out_counts)-len(patch)
        data = self.transfer_attributes(mesh,data,out,points,mapping.tolist(),face_counts,
                                        polygons,replacements,patch,boundary_coords,uv_patches,uv_axes,u_index,v_index)
        if face_remap is not None:
            start = 0
            for face, count in enumerate(face_counts):
                end = start + int(count)
                face_remap[face] = list(range(start, end))
                start = end
        owners = np.repeat(np.arange(len(face_counts),dtype=np.int32),face_counts).tolist()+patch_owners
        data = transfer_face_groups(source,data,owners)
        return data, [first_patch + i for i, owner in enumerate(patch_owners)
                      if selected_owners is None or owner in selected_owners]

    def transfer_attributes(self, mesh, data, out, points, mapping, face_counts,
                            polygons, replacements, patch, boundary_coords, uv_patches, uv_axes, u_index, v_index):
        from recurve_normals import NormalTransfer
        from recurve_colors import ColorTransfer
        from recurve_uv import assign_uv_sets

        fn = mesh.fn
        normals = NormalTransfer(fn,points)
        if normals.enabled:
            target = 0
            for face,count in enumerate(face_counts):
                if face not in replacements:
                    for index,vertex in enumerate(mesh.polygon(face)):
                        normals.add(target,mapping[vertex],face,index,index,0.)
                else:
                    for offset,part in enumerate(replacements[face]):
                        for vertex,donor,weights in part:
                            if len(weights)==1:
                                index = weights[0][0]
                                normals.add(target+offset,mapping[vertex],donor,index,index,0.)
                target += int(count)
            for offset,part in enumerate(patch):
                for vertex,face,weights in part:
                    if len(weights)==1:
                        index = weights[0][0]
                        normals.add(target+offset,mapping[vertex],face,index,index,0.)
            normals.apply(out)

        selected_corners = defaultdict(list)
        uv_samples = {}
        if mesh.uv_sets and boundary_coords:
            for face in self.faces:
                for corner,vertex in enumerate(polygons[face]):
                    if vertex in boundary_coords:
                        selected_corners[vertex].append((face,corner))
        uvsets = {}
        for name,(us,vs,uv_counts,uv_ids) in mesh.uv_sets.items():
            uv_patch=uv_patches[name]
            uv_u,uv_v=uv_axes[name]
            for vertex,(u,v) in boundary_coords.items():
                u,v=uv_u[u_index[u]],uv_v[v_index[v]]
                face = self.owner(u,v)
                uv_samples[vertex] = face,self.sample(u,v,face)

            values = [us.copy(),vs.copy()]
            cache = {}
            moved_uvs = {}
            sampled_uvs = {}

            # Follow the outside shell independently along a split ring.
            outside={}
            if any(self.periods) and boundary_coords:
                axis=0 if self.periods[0] else 1
                period=self.periods[axis]
                for f in replacements:
                    if f in self.polygons or not uv_counts[f]:continue
                    poly=polygons[f]
                    for j,v in enumerate(poly):
                        other=poly[j-1]
                        if v not in self.vertex_coords or other not in self.vertex_coords:continue
                        a,b=self.vertex_coords[v],self.vertex_coords[other]
                        if a[1-axis]!=b[1-axis]:continue
                        step=(b[axis]-a[axis])%period
                        if step not in (1,period-1):continue
                        direction=1 if step==1 else -1
                        left=fn.getPolygonUVid(f,j,name)
                        right=fn.getPolygonUVid(f,(j-1)%len(poly),name)
                        outside[v,left,direction]=(other,right)
                        outside[other,right,-direction]=(v,left)

            def exterior_sample(v,idx):
                if not outside:return [(idx,1.)]
                delta=boundary_coords[v][axis]-self.vertex_coords[v][axis]
                delta=(delta+period/2)%period-period/2
                direction=1 if delta>0 else -1
                distance=abs(delta)
                while distance>1e-10:
                    target=outside.get((v,idx,direction))
                    if target is None:break
                    if distance<1-1e-10:
                        return [(idx,1-distance),(target[1],distance)]
                    v,idx=target
                    distance-=1
                return [(idx,1.)]

            def sample_uvs(corners):
                output = []
                try:
                    for _,face,weights in corners:
                        sample_key = face,weights
                        if sample_key in sampled_uvs:
                            output.append(sampled_uvs[sample_key])
                            continue
                        ids = [(fn.getPolygonUVid(face,corner,name),weight) for corner,weight in weights]
                        if any(i<0 for i,_ in ids):
                            raise RuntimeError('Missing UV')
                        if face not in self.polygons and len(weights)==1:
                            old_vertex = polygons[face][weights[0][0]]
                            if old_vertex in uv_samples:
                                old_uv = ids[0][0]
                                key = old_vertex,old_uv
                                if key not in moved_uvs:
                                    # A welded UV follows the same seam sample; a
                                    # UV split on the exterior keeps its own ID.
                                    moved_uvs[key] = exterior_sample(old_vertex,old_uv)
                                    for donor,corner in selected_corners[old_vertex]:
                                        try:
                                            if fn.getPolygonUVid(donor,corner,name)==old_uv:
                                                src,sample = uv_samples[old_vertex]
                                                moved_uvs[key] = [(fn.getPolygonUVid(src,i,name),w) for i,w in sample]
                                                break
                                        except RuntimeError:
                                            continue
                                ids = moved_uvs[key]
                                if any(i<0 for i,_ in ids):
                                    raise RuntimeError('Missing UV')
                        index = weighted_id(ids,cache,values,columns=True)
                        sampled_uvs[sample_key] = index
                        output.append(index)
                except RuntimeError:
                    return []
                return output
            changed_uvs = {face:[sample_uvs(part) for part in pieces] for face,pieces in replacements.items()}
            counts,ids = append_faces(uv_ids,uv_counts,changed_uvs,[sample_uvs(part) for part in uv_patch])
            uvsets[name] = (*values,native(counts),native(ids))
        data = assign_uv_sets(data,uvsets,fn.currentUVSetName())

        colors = ColorTransfer(fn)
        for record in colors.sets.values():
            def sample_colors(corners):
                result = []
                for _,face,weights in corners:
                    ids = [(record['source'][colors.offsets[face]+corner],weight) for corner,weight in weights]
                    result.append(-1 if any(i<0 for i,_ in ids) else weighted_id(ids,record['cache'],record['colors']))
                return result
            changed_colors = {face:[sample_colors(part) for part in pieces] for face,pieces in replacements.items()}
            _,ids = append_faces(np.array(record['source'],dtype=np.int32),mesh.counts,
                                 changed_colors,[sample_colors(part) for part in patch])
            record['ids'] = ids.tolist()
        return colors.apply(data)


class SegmentRegions:
    """Apply one pair of controls to independent quad regions on the mesh."""

    def __init__(self, fn, faces):
        faces = sorted(set(faces))
        if not faces:
            raise GridSelectionError('ReSegments: выделите полигоны.')
        pending = set(faces)
        by_edge = defaultdict(list)
        for face in faces:
            for a, b in polygon_edges(fn.getPolygonVertices(face)):
                by_edge[edge_key(a, b)].append(face)
        neighbors = defaultdict(set)
        for linked in by_edge.values():
            for face in linked:
                neighbors[face].update(linked)
        grids = []
        used = set()
        for seed in faces:
            if seed not in pending:
                continue
            pending.remove(seed)
            region = [seed]
            for face in region:
                following = neighbors[face] & pending
                pending.difference_update(following)
                region.extend(sorted(following))
            grid = SegmentGrid(fn, region)
            vertices = grid.vertex_coords.keys()
            if used.intersection(vertices):
                raise GridSelectionError('ReSegments: отдельные области не должны касаться вершинами.')
            used.update(vertices)
            grids.append(grid)
        grids.sort(key=lambda grid: not any(grid.periods))
        self.grids = grids
        self.faces = faces
        self.periods = grids[0].periods
        self.counts = grids[0].counts
        self.bridge_grid = None
        if len(grids) == 2 and all(any(grid.periods) for grid in grids):
            first, second = (set(grid.faces) for grid in grids)
            borders = {}
            for grid in grids:
                for face in grid.faces:
                    for a, b in polygon_edges(fn.getPolygonVertices(face)):
                        borders[edge_key(a, b)] = 1 if face in first else 2
            bridge = []
            vertex_faces = om.MItMeshVertex(fn.object())
            candidates = set()
            for v in grids[0].vertex_coords:
                vertex_faces.setIndex(v)
                candidates.update(vertex_faces.getConnectedFaces())
            for face in candidates - first - second:
                ring = list(fn.getPolygonVertices(face))
                if len(ring) != 4:
                    continue
                labels = [borders.get(edge_key(a, b), 0) for a, b in polygon_edges(ring)]
                if any({labels[i], labels[i + 2]} == {1, 2} for i in (0, 1)):
                    bridge.append(face)
            if bridge:
                try:
                    combined = SegmentGrid(fn, faces + bridge)
                except GridSelectionError:
                    pass
                else:
                    if any(combined.periods):
                        self.bridge_grid = combined

    def rebuild(self, source, counts, triangulate=False):
        if len(self.grids) == 1:
            return self.grids[0].rebuild(source, counts, triangulate)
        if self.bridge_grid is not None:
            axis = 0 if self.periods[0] else 1
            if counts[1-axis] == self.counts[1-axis] and counts[axis] != self.counts[axis]:
                bridge_axis = 0 if self.bridge_grid.periods[0] else 1
                target = list(self.bridge_grid.counts)
                target[bridge_axis] = counts[axis]
                return self.bridge_grid.rebuild(source, tuple(target), triangulate,
                                                selected_owners=set(self.faces))
        data = source
        pending = [list(grid.faces) for grid in self.grids]
        selected = []
        for index, original in enumerate(self.grids):
            swap = any(original.periods) and bool(original.periods[0]) != bool(self.periods[0])
            requested = counts[::-1] if swap else counts
            defaults = self.counts[::-1] if swap else self.counts
            target = tuple(old if value == default else value
                           for old, value, default in zip(original.counts, requested, defaults))
            if target == original.counts:
                selected.extend(pending[index])
                continue
            grid = original if data == source else SegmentGrid(om.MFnMesh(data), pending[index])
            mapping = {}
            data, patch = grid.rebuild(data, target, triangulate, face_remap=mapping)
            selected = [new for face in selected for new in mapping[face]] + patch
            for later in range(index + 1, len(pending)):
                pending[later] = [new for face in pending[later] for new in mapping[face]]
        return data, sorted(selected)


def weighted_id(ids, cache, values, *, columns=False):
    if len(ids)==1:
        return ids[0][0]
    weights = defaultdict(float)
    for index,weight in ids:
        weights[index] += weight
    if len(weights)==1:
        return next(iter(weights))
    key = tuple(sorted((index,round(weight,12)) for index,weight in weights.items()))
    if key not in cache:
        if columns:
            cache[key] = len(values[0])
            for column in values:
                column.append(sum(column[index]*weight for index,weight in weights.items()))
        else:
            cache[key] = len(values)
            channels = zip(*(values[index] for index in weights))
            values.append(tuple(sum(channel*weight for channel,weight in zip(row,weights.values()))
                                for row in channels))
    return cache[key]


class FaceRegion:
    def __init__(self, fn, faces):
        self.faces = sorted(set(faces))
        if not self.faces:raise ValueError('Select polygon faces first.')
        polygons = {f: list(fn.getPolygonVertices(f)) for f in self.faces}
        edges = defaultdict(list)
        outgoing = {}
        for face, vertices in polygons.items():
            for a, b in zip(vertices, vertices[1:] + vertices[:1]):
                edges[tuple(sorted((a, b)))].append((face, a, b))
                outgoing[face, a] = b
        if any(len(uses) > 2 for uses in edges.values()):
            raise ValueError('Selected faces contain a non-manifold edge.')
        unused = {uses[0] for uses in edges.values() if len(uses) == 1}
        if not unused:
            raise ValueError('Selected faces have no contour. Select part of the surface.')

        def following(edge):
            face, _, vertex = edge
            visited = set()
            while face not in visited:
                visited.add(face)
                other = outgoing[face, vertex]
                uses = edges[tuple(sorted((vertex, other)))]
                if len(uses) == 1:return face, vertex, other
                opposite = next(use for use in uses if use[0] != face)
                if opposite[1:] != (other, vertex):
                    raise ValueError('Selected faces have inconsistent winding.')
                face = opposite[0]
            raise ValueError('Cannot trace the selected face contour.')

        self.rows = []
        while unused:
            first = edge = min(unused)
            row = []
            while True:
                if edge not in unused:raise ValueError('Cannot trace the selected face contour.')
                unused.remove(edge)
                row.append(edge[1])
                edge = following(edge)
                if edge == first:break
            if len(row) < 3:raise ValueError('Face contours need at least three vertices.')
            self.rows.append(row + row[:1])

        self.vertices = sorted({v for polygon in polygons.values() for v in polygon})
        # Authored normal locks are immutable during this binding. Inspect once
        # so an ordinary CV drag needn't query every selected face corner again.
        selected = set(self.vertices)
        iterator = om.MItMeshVertex(fn.object())
        touching = set()
        for vertex in self.vertices:
            iterator.setIndex(vertex);touching.update(iterator.getConnectedFaces())
        self.locked_vertices = set()
        locks = {}
        for face in touching:
            for vertex, normal in zip(fn.getPolygonVertices(face),fn.getFaceNormalIds(face)):
                if vertex not in selected:continue
                if normal not in locks:locks[normal] = fn.isNormalLocked(normal)
                if locks[normal]:self.locked_vertices.add(vertex)
        self.boundary = sorted({v for row in self.rows for v in row})
        border = set(self.boundary)
        adjacency = defaultdict(set)
        for a, b in edges:
            adjacency[a].add(b);adjacency[b].add(a)
        # Every separate selected island needs a contour to drive its vertices.
        unseen = set(self.vertices)
        while unseen:
            seed = min(unseen);unseen.remove(seed)
            pending = [seed];anchored = seed in border
            while pending:
                for other in adjacency[pending.pop()]:
                    if other in unseen:
                        unseen.remove(other);pending.append(other);anchored |= other in border
            if not anchored:raise ValueError('A selected closed island has no contour. Select part of its surface.')
        self.interior = np.array(sorted(set(self.vertices) - border), dtype=np.int32)
        lookup = {int(v): i for i, v in enumerate(self.interior)}
        diagonal = np.zeros(len(lookup))
        ii, ij, iw, bi, bj, bw = [], [], [], [], [], []
        points = fn.getPoints()
        for vertex, index in lookup.items():
            for other in sorted(adjacency[vertex]):
                weight = 1.0 / max((points[vertex] - points[other]).length(), 1e-10)
                diagonal[index] += weight
                if other in lookup:
                    ii.append(index);ij.append(lookup[other]);iw.append(weight)
                else:
                    bi.append(index);bj.append(other);bw.append(weight)
        self.diagonal = diagonal
        self.ii, self.ij = np.array(ii,dtype=np.int32), np.array(ij,dtype=np.int32)
        self.iw = np.array(iw)
        self.bi, self.bj = np.array(bi,dtype=np.int32), np.array(bj,dtype=np.int32)
        self.bw = np.array(bw)
        self.previous = np.zeros((len(lookup),3))

    def spread(self, delta):
        """Harmonic displacement inside the region; all outside vertices stay put."""
        size = len(self.interior)
        if not size:return delta

        def accumulate(rows, values):
            return np.column_stack([np.bincount(rows,weights=values[:,axis],minlength=size) for axis in range(3)])

        def multiply(values):
            return self.diagonal[:,None]*values - accumulate(self.ii,self.iw[:,None]*values[self.ij])

        rhs = accumulate(self.bi,self.bw[:,None]*delta[self.bj])
        result = self.previous.copy()
        residual = rhs - multiply(result)
        z = residual / self.diagonal[:,None]
        direction = z.copy();rz = np.sum(residual*z,axis=0)
        tolerance = np.maximum(np.sum(rhs*rhs,axis=0)*1e-18,1e-24)
        for _ in range(min(2048,max(32,size*2))):
            active = np.sum(residual*residual,axis=0) > tolerance
            if not np.any(active):break
            product = multiply(direction)
            denominator = np.sum(direction*product,axis=0)
            alpha = np.divide(rz,denominator,out=np.zeros(3),where=active & (denominator>0))
            result += direction*alpha
            residual -= product*alpha
            z = residual / self.diagonal[:,None]
            next_rz = np.sum(residual*z,axis=0)
            beta = np.divide(next_rz,rz,out=np.zeros(3),where=active & (rz>0))
            direction = z + direction*beta
            rz = next_rz
        self.previous = result
        delta[self.interior] = result
        return delta
