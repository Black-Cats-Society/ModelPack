"""Face-region contours and smooth interior displacement, without retopology."""
from collections import defaultdict, deque
from fractions import Fraction
from heapq import heapify, heappop, heappush
from math import floor
import numpy as np
from maya.api import OpenMaya as om


def polygon_edges(vertices):
    return zip(vertices, vertices[1:] + vertices[:1])


def edge_key(a, b):
    return (a, b) if a < b else (b, a)


class SegmentGrid:
    """An open rectangular lattice of quads and paired selected triangles."""

    def __init__(self, fn, faces):
        self.faces = sorted(set(faces))
        selected = {face: list(fn.getPolygonVertices(face)) for face in self.faces}
        self.points = fn.getPoints()
        uses = defaultdict(list)
        cells = []
        triangles = {}
        for face, vertices in selected.items():
            if len(vertices) == 4:
                cells.append((vertices, (face,)))
            elif len(vertices) == 3:
                triangles[face] = vertices
                for a, b in polygon_edges(vertices):
                    uses[edge_key(a, b)].append((face, a, b))
            else:
                raise ValueError('ReSegments: выберите прямоугольную сетку квадов или пар треугольников.')

        candidates = defaultdict(dict)
        for pair in uses.values():
            if len(pair) != 2:
                continue
            (left, a, b), (right, c, d) = pair
            if (a, b) != (d, c):
                continue
            first = next(v for v in triangles[left] if v not in (a, b))
            second = next(v for v in triangles[right] if v not in (a, b))
            if first == second:
                continue
            quad = [a, second, b, first]
            p, q, r, s = (om.MVector(self.points[v]) for v in quad)
            size = (r-p).length()+(s-q).length()
            if size <= 1e-12:
                continue
            # Diagonals of the intended quad usually meet near their midpoints.
            score = (p+r-q-s).length()/size
            candidates[left][right] = candidates[right][left] = (score, quad)

        remaining = set(triangles)
        pending = [(len(candidates[face]),face) for face in remaining]
        heapify(pending)
        while remaining:
            degree,left = heappop(pending)
            if left not in remaining:
                continue
            partners = candidates[left].keys() & remaining
            if degree != len(partners):
                continue
            if not partners:
                raise ValueError('ReSegments: выделите обе половины каждого триангулированного квада.')
            right = min(partners, key=lambda face: (candidates[left][face][0], face))
            cells.append((candidates[left][right][1], (left, right)))
            remaining.difference_update((left, right))
            for adjacent in (candidates[left].keys() | candidates[right].keys()) & remaining:
                heappush(pending,(len(candidates[adjacent].keys() & remaining),adjacent))

        if not cells:
            raise ValueError('ReSegments: выделите полигоны.')
        cells.sort(key=lambda cell: min(cell[1]))
        uses.clear()
        for cell, (vertices, _) in enumerate(cells):
            for index, (a, b) in enumerate(polygon_edges(vertices)):
                uses[edge_key(a, b)].append((cell, index, a, b))
        if any(len(pairs) > 2 for pairs in uses.values()):
            raise ValueError('ReSegments: сетка должна быть многообразной.')

        positions = {0: [(0, 0), (1, 0), (1, 1), (0, 1)]}
        queue = deque([0])
        while queue:
            cell = queue.popleft()
            vertices, _ = cells[cell]
            coords = positions[cell]
            for i, (a, b) in enumerate(polygon_edges(vertices)):
                for other, j, c, d in uses[edge_key(a, b)]:
                    if cell == other:
                        continue
                    if (a, b) != (d, c):
                        raise ValueError('ReSegments: исправьте ориентацию полигонов сетки.')
                    x, y = coords[i]
                    u, v = coords[(i+1)%4]
                    oriented = [(u,v), (x,y), (x+v-y,y+x-u), (u+v-y,v+x-u)]
                    aligned = [oriented[(k-j)%4] for k in range(4)]
                    if other not in positions:
                        positions[other] = aligned
                        queue.append(other)
                    elif positions[other] != aligned:
                        raise ValueError('ReSegments: выделите открытую прямоугольную сетку.')

        xmin = min(x for coords in positions.values() for x, _ in coords)
        ymin = min(y for coords in positions.values() for _, y in coords)
        lattice = {}
        vertex_coords = {}
        self.cells = {}
        for cell, coords in positions.items():
            vertices, owners = cells[cell]
            coords = [(x-xmin,y-ymin) for x,y in coords]
            lower = (min(x for x,_ in coords), min(y for _,y in coords))
            if lower in self.cells:
                raise ValueError('ReSegments: ячейки выделенной сетки перекрываются.')
            self.cells[lower] = owners
            for vertex, uv in zip(vertices,coords):
                if lattice.setdefault(uv,vertex) != vertex or vertex_coords.setdefault(vertex,uv) != uv:
                    raise ValueError('ReSegments: выделите сетку без разрывов и полюсов.')
        self.counts = (max(u for u,_ in lattice),max(v for _,v in lattice))
        nu,nv = self.counts
        if len(positions) != len(cells) or len(self.cells) != nu*nv:
            raise ValueError('ReSegments: выделите один прямоугольник без пропусков.')
        self.lattice = lattice
        self.vertex_coords = vertex_coords

    def owners(self, u, v):
        nu,nv = self.counts
        return self.cells[min(floor(u),nu-1),min(floor(v),nv-1)]

    def sample(self, fn, u, v, owners):
        """Find source face corners and interpolation weights in lattice space."""
        nearest = None
        for face in owners:
            coords = [self.vertex_coords[vertex] for vertex in fn.getPolygonVertices(face)]
            for b in range(1,len(coords)-1):
                (x,y),(s,t),(p,q) = (coords[i] for i in (0,b,b+1))
                determinant = (s-x)*(q-y)-(t-y)*(p-x)
                wb = ((u-x)*(q-y)-(v-y)*(p-x))/determinant
                wc = ((s-x)*(v-y)-(t-y)*(u-x))/determinant
                weights = (1-wb-wc,wb,wc)
                score = min(weights)
                if nearest is None or score > nearest[0]:
                    clipped = [max(0.,float(w)) for w in weights]
                    total = sum(clipped)
                    nearest = (score,face,tuple((i,w/total) for i,w in zip((0,b,b+1),clipped) if w>1e-12))
                if score >= -1e-12:
                    return nearest[1:]
        return nearest[1:]

    def rebuild(self, source, counts, triangulate):
        from recurve import transfer_face_groups, triangulate_corners
        from recurve_normals import NormalTransfer
        from recurve_colors import ColorTransfer
        from recurve_uv import assign_uv_sets

        fn = om.MFnMesh(source)
        nu,nv = self.counts
        cu,cv = counts
        us = [Fraction(i*nu,cu) for i in range(cu+1)]
        vs = [Fraction(i*nv,cv) for i in range(cv+1)]
        points = list(self.points)
        vertices = dict(self.lattice)
        splits = {}
        smooth = {edge_key(*fn.getEdgeVertices(edge)):fn.isEdgeSmooth(edge) for edge in range(fn.numEdges)}
        polygons = [list(fn.getPolygonVertices(face)) for face in range(fn.numPolygons)]
        selected = set(self.faces)

        def vertex(u,v):
            uv = (u,v)
            if uv not in vertices:
                face, weights = self.sample(fn,u,v,self.owners(u,v))
                polygon = polygons[face]
                position = sum((om.MVector(self.points[polygon[i]])*w for i,w in weights),om.MVector())
                vertices[uv] = len(points)
                points.append(om.MPoint(position))
            return vertices[uv]

        # Reuse the original perimeter vertices and split neighbouring faces
        # at new samples so the two sides always share the same edge chain.
        for fixed,limit,samples,transpose in ((0,nu,us,False),(nv,nu,us,False),
                                              (0,nv,vs,True),(nu,nv,vs,True)):
            def coord(value):
                return (fixed,value) if transpose else (value,fixed)
            for new in samples:
                if new.denominator == 1:
                    continue
                i = floor(new)
                a,b = (self.lattice[coord(j)] for j in (i,i+1))
                key = edge_key(a,b)
                index = vertex(*coord(new))
                splits.setdefault(key,[]).append((new-i if a<b else 1-(new-i),index))
            for i in range(limit):
                a,b = (self.lattice[coord(j)] for j in (i,i+1))
                key = edge_key(a,b)
                ordered = sorted(splits.get(key,()))
                chain = [key[0],*(index for _,index in ordered),key[1]]
                smooth.update({edge_key(x,y):smooth.get(key,True) for x,y in zip(chain,chain[1:])})

        pieces = []
        def append(owner, corners, split, in_patch=False):
            if split and len(corners)>3:
                indices = [(v,i,i,0.) for i,(v,_,_) in enumerate(corners)]
                for part in triangulate_corners(indices,points):
                    pieces.append((owner,[corners[i] for _,i,_,_ in part],in_patch))
            else:
                pieces.append((owner,corners,in_patch))

        for face, polygon in enumerate(polygons):
            if face in selected:
                continue
            corners = []
            for i,(a,b) in enumerate(polygon_edges(polygon)):
                corners.append((a,face,((i,1.),)))
                samples = splits.get(edge_key(a,b),())
                ordered = sorted(samples) if a<b else sorted(samples,reverse=True)
                for t,index in ordered:
                    weight = float(t if a<b else 1-t)
                    corners.append((index,face,((i,1-weight),((i+1)%len(polygon),weight))))
            append(face,corners,triangulate and len(corners)!=len(polygon))

        for v0,v1 in zip(vs,vs[1:]):
            for u0,u1 in zip(us,us[1:]):
                u,v = (u0+u1)/2,(v0+v1)/2
                owners = self.owners(u,v)
                owner,_ = self.sample(fn,u,v,owners)
                perimeter = [(u0,v0)]
                if v0==0:
                    perimeter.extend((i,v0) for i in range(floor(u0)+1,-floor(-u1)))
                perimeter.append((u1,v0))
                if u1==nu:
                    perimeter.extend((u1,i) for i in range(floor(v0)+1,-floor(-v1)))
                perimeter.append((u1,v1))
                if v1==nv:
                    perimeter.extend((i,v1) for i in range(-floor(-u1)-1,floor(u0),-1))
                perimeter.append((u0,v1))
                if u0==0:
                    perimeter.extend((u0,i) for i in range(-floor(-v1)-1,floor(v0),-1))
                corners = []
                for x,y in perimeter:
                    # Prefer the UV side belonging to this cell at exact seams.
                    probe = self.owners(x+(u-x)*Fraction(1,1000000),y+(v-y)*Fraction(1,1000000))
                    face,weights = self.sample(fn,x,y,probe)
                    corners.append((vertex(x,y),face,weights))
                append(owner,corners,triangulate or len(owners)==2,in_patch=True)

        used = {vertex for _,corners,_ in pieces for vertex,_,_ in corners}
        removed = self.vertex_coords.keys()-used
        kept = [i for i in range(len(points)) if i not in removed]
        mapping = {vertex:i for i,vertex in enumerate(kept)}
        points = [points[i] for i in kept]
        faces = [[mapping[vertex] for vertex,_,_ in corners] for _,corners,_ in pieces]
        data = om.MFnMeshData().create()
        out = om.MFnMesh()
        # The coordinate chart follows the winding of the selected source faces.
        out.create(points,[len(face) for face in faces],[v for face in faces for v in face],parent=data)
        if out.numVertices != len(points) or any(list(out.getPolygonVertices(i))!=face for i,face in enumerate(faces)):
            raise ValueError('ReSegments: Maya не смогла сохранить связность сетки.')
        edges = list(range(out.numEdges))
        out.setEdgeSmoothings(edges,[smooth.get(edge_key(*(kept[i] for i in out.getEdgeVertices(edge))),True)
                                     for edge in edges])
        out.cleanupEdgeSmoothing()
        normals = NormalTransfer(fn,points)
        colors = ColorTransfer(fn)
        uvsets = {name:([list(values) for values in fn.getUVs(name)],[],[],{})
                  for name in fn.getUVSetNames()}
        for index,(_,corners,_) in enumerate(pieces):
            for vertex,face,weights in corners:
                if len(weights)==1:
                    corner=weights[0][0]
                    normals.add(index,mapping[vertex],face,corner,corner,0.)
                for name,record in colors.sets.items():
                    ids = [(record['source'][colors.offsets[face]+corner],weight) for corner,weight in weights]
                    value = -1 if any(i<0 for i,_ in ids) else weighted_id(ids,record['cache'],record['colors'])
                    record['ids'].append(value)
            for name,(values,lengths,indices,cache) in uvsets.items():
                output = []
                try:
                    for _,face,weights in corners:
                        ids = [(fn.getPolygonUVid(face,corner,name),weight) for corner,weight in weights]
                        if any(i<0 for i,_ in ids):
                            raise RuntimeError('Missing UV')
                        output.append(weighted_id(ids,cache,values,columns=True))
                except RuntimeError:
                    output = []
                lengths.append(len(output))
                indices.extend(output)
        normals.apply(out)
        data = assign_uv_sets(data,{name:(*values,lengths,indices) for name,(values,lengths,indices,_) in uvsets.items()},
                              fn.currentUVSetName())
        data = transfer_face_groups(source,colors.apply(data),(owner for owner,_,_ in pieces))
        return data, [index for index,(_,_,in_patch) in enumerate(pieces) if in_patch]


def weighted_id(ids, cache, values, *, columns=False):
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
