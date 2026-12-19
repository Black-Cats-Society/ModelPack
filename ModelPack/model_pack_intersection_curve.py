"""Create editable Maya curves along polygon surface intersections."""

from collections import defaultdict
from itertools import product
import math
import uuid

from maya import cmds
from maya.api import OpenMaya as om

from model_pack_draft.core import path_for, ui_distance, internal_distance


def _selected_surfaces():
    objects = set()
    for item in cmds.ls(selection=True, long=True) or []:
        node = item.split('.', 1)[0]
        if cmds.nodeType(node) == 'mesh':
            node = node.rsplit('|', 1)[0]
        objects.add(node)

    if len(objects) != 2:
        raise ValueError('Выделите два полигональных объекта.')
    surfaces = [cmds.listRelatives(node, shapes=True, noIntermediate=True,
                                 type='mesh', fullPath=True) or []
                for node in sorted(objects)]
    if not all(surfaces):
        raise ValueError('Выделите два полигональных объекта.')
    return surfaces


def _bounds(items):
    return (tuple(min(item.low[axis] for item in items) for axis in range(3)),
            tuple(max(item.high[axis] for item in items) for axis in range(3)))


class _Triangle:
    def __init__(self, a, b, c):
        self.points = a, b, c
        self.normal = ((b - a) ^ (c - a)).normal()
        self.low = tuple(min(a[axis], b[axis], c[axis]) for axis in range(3))
        self.high = tuple(max(a[axis], b[axis], c[axis]) for axis in range(3))


def _triangles(shapes, use_preview=False):
    triangles = []
    for shape in shapes:
        path = path_for(shape)
        mesh = om.MFnMesh(path)
        if not mesh.numPolygons:
            continue
        if use_preview and mesh.findPlug('displaySmoothMesh', False).asInt():
            # Maya evaluates the preview in object space, including creases.
            data = mesh.findPlug('outSmoothMesh', False).asMObject()
            mesh = om.MFnMesh(data)
            matrix = path.inclusiveMatrix()
            points = [om.MVector(point * matrix) for point in mesh.getPoints()]
        else:
            points = [om.MVector(point) for point in mesh.getPoints(om.MSpace.kWorld)]
        _, indices = mesh.getTriangles()
        for index in range(0, len(indices), 3):
            triangle = _Triangle(*(points[vertex] for vertex in indices[index:index + 3]))
            if triangle.normal.length() > 0.0:
                triangles.append(triangle)
    return triangles


class _BoundsTree:
    def __init__(self, triangles):
        self.low, self.high = _bounds(triangles)
        self.triangles = triangles
        self.children = ()
        self.size = len(triangles)
        if self.size > 8:
            axis = max(range(3), key=lambda dim: self.high[dim] - self.low[dim])
            triangles.sort(key=lambda tri: tri.low[axis] + tri.high[axis])
            middle = self.size // 2
            self.triangles = ()
            self.children = (_BoundsTree(triangles[:middle]), _BoundsTree(triangles[middle:]))


def _overlap(first, second, tolerance):
    return all(first.low[axis] <= second.high[axis] + tolerance and
               second.low[axis] <= first.high[axis] + tolerance for axis in range(3))


def _candidate_pairs(first, second, tolerance):
    stack = [(first, second)]
    while stack:
        a, b = stack.pop()
        if not _overlap(a, b, tolerance):
            continue
        if a.children and (not b.children or a.size >= b.size):
            stack.extend((child, b) for child in a.children)
        elif b.children:
            stack.extend((a, child) for child in b.children)
        else:
            yield from ((t1, t2) for t1 in a.triangles for t2 in b.triangles
                        if _overlap(t1, t2, tolerance))


def _plane_slice(triangle, plane, tolerance):
    distances = [(point - plane.points[0]) * plane.normal for point in triangle.points]
    distances = [0.0 if abs(distance) <= tolerance else distance for distance in distances]
    if min(distances) > 0.0 or max(distances) < 0.0:
        return []
    cut = [point for point, distance in zip(triangle.points, distances) if distance == 0.0]
    for index, a in enumerate(triangle.points):
        following = (index + 1) % 3
        da, db = distances[index], distances[following]
        if da * db < 0.0:
            b = triangle.points[following]
            cut.append(a + (b - a) * (da / (da - db)))
    return cut


def _intersection(first, second, tolerance):
    axis = first.normal ^ second.normal
    if axis.length() < 1e-10:
        # A shared plane may overlap in an area and does not determine one line.
        return None
    axis.normalize()
    a = _plane_slice(first, second, tolerance)
    b = _plane_slice(second, first, tolerance)
    if len(a) < 2 or len(b) < 2:
        return None
    origin = a[0]
    first_limits = [(point - origin) * axis for point in a]
    second_limits = [(point - origin) * axis for point in b]
    start = max(min(first_limits), min(second_limits))
    end = min(max(first_limits), max(second_limits))
    if end - start <= tolerance:
        return None
    return origin + axis * start, origin + axis * end


def _segment_graph(segments, tolerance, normals=None):
    points = []
    cells = defaultdict(list)
    graph = defaultdict(set)
    adjacent_cells = tuple(product((-1, 0, 1), repeat=3))
    squared_tolerance = tolerance ** 2

    def weld(point):
        x, y, z = (math.floor(value / tolerance) for value in point)
        for dx, dy, dz in adjacent_cells:
            for index in cells.get((x + dx, y + dy, z + dz), ()):
                delta = points[index] - point
                if delta * delta <= squared_tolerance:
                    return index
        index = len(points)
        points.append(point)
        cells[x, y, z].append(index)
        return index

    for start, end, *frame in segments:
        a, b = weld(start), weld(end)
        if a != b:
            if normals is not None:
                normals[a, b] = normals[b, a] = frame
            graph[a].add(b)
            graph[b].add(a)
    return points, graph


def _chains(graph):
    visited = set()

    def walk(start, following):
        path = [start]
        previous = start
        while (previous, following) not in visited:
            visited.add((previous, following))
            visited.add((following, previous))
            path.append(following)
            neighbors = graph[following]
            if following == start or len(neighbors) != 2:
                break
            previous, following = following, next(iter(neighbors - {previous}))
        return path

    for start in sorted(graph, key=lambda index: (len(graph[index]) == 2, index)):
        for following in sorted(graph[start]):
            if (start, following) not in visited:
                yield walk(start, following)


def _simplify(points, closed, tolerance):
    """Drop interior points from straight spans created by triangulation."""
    keep = []
    for index, point in enumerate(points):
        if not closed and index in (0, len(points) - 1):
            keep.append(point)
            continue
        before, after = points[index - 1], points[(index + 1) % len(points)]
        chord = after - before
        along = point - before
        if (along * (after - point) <= 0.0 or
                (chord ^ along).length() > tolerance * chord.length()):
            keep.append(point)
    minimum = 3 if closed else 2
    return keep if len(keep) >= minimum else points


def _surface_graph(first, second, normals=None):
    a, b = _BoundsTree(first), _BoundsTree(second)
    extent = min(max(root.high[axis] - root.low[axis] for axis in range(3))
                 for root in (a, b))
    coordinate_scale = max(abs(value) for root in (a, b) for value in (*root.low, *root.high))
    tolerance = max(extent * 1e-8, math.ulp(coordinate_scale) * 16, 1e-10)
    def segments():
        for triangle, other in _candidate_pairs(a, b, tolerance):
            segment = _intersection(triangle, other, tolerance)
            if segment:
                yield (*segment, triangle.normal, other.normal)
    points, graph = _segment_graph(segments(), tolerance * 4, normals)
    return points, graph, tolerance


def _curve_paths(first, second):
    points, graph, tolerance = _surface_graph(first, second)
    for chain in _chains(graph):
        closed = chain[0] == chain[-1]
        indices = chain[:-1] if closed else chain
        path = _simplify([points[index] for index in indices], closed, tolerance * 4)
        yield path, closed


def create_intersection_curves():
    """Create and select the intersection curves of two selected polygon objects."""
    first, second = [_triangles(shapes, use_preview=True) for shapes in _selected_surfaces()]
    if not first or not second:
        raise ValueError('На обоих объектах должны быть полигоны ненулевой площади.')
    paths = list(_curve_paths(first, second))
    if not paths:
        raise ValueError('Линия пересечения не найдена. Касание в одной точке или совпадение плоскостей не образует кривую.')
    if not cmds.undoInfo(query=True, state=True):
        raise ValueError('Включите Undo в Maya для создания кривой пересечения.')

    token = 'Intersection Curve ' + uuid.uuid4().hex[:8]
    cmds.undoInfo(openChunk=True, chunkName=token)
    curves = []
    try:
        for points, closed in paths:
            values = [tuple(ui_distance(value) for value in point) for point in points]
            if closed:
                values.append(values[0])
                curve = cmds.curve(name='intersectionCurve#', degree=1, point=values,
                                   periodic=True, knot=list(range(len(values))))
            else:
                curve = cmds.curve(name='intersectionCurve#', degree=1, point=values)
            curves.append(curve)
        cmds.selectMode(object=True)
        cmds.select(curves, replace=True)
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if cmds.undoInfo(query=True, undoName=True) == token:
            cmds.undo()
        raise
    else:
        cmds.undoInfo(closeChunk=True)
    from model_pack_repeat import remember
    remember('Intersect Curve', create_intersection_curves)
    return curves


def _side(frame, side):
    normal, other = frame[side], frame[1 - side]
    return (other - normal * (normal * other)).normal()


def _corner_guides(samples, closed, side, width):
    """Fan adjacent rows toward the shared edge before they reach a fold."""
    guides = {}
    count = len(samples)
    for k, (pivot, before, after) in enumerate(samples):
        n, m = before[side], after[side]
        if n*m > .707107:
            continue
        axis = (n ^ m).normal()
        for step, frame in ((-1, before), (1, after)):
            outward = _side(frame, side)
            along = axis*outward
            if abs(along) < .05:
                continue
            guide = axis / along
            radius = 2.5*width*(guide-outward).length()
            for offset in range(1, count):
                i = k + step*offset
                if not closed and not 0 <= i < count:
                    break
                i %= count
                point, left, right = samples[i]
                distance = (point-pivot).length()
                if distance >= radius or min(left[side]*frame[side], right[side]*frame[side]) < .99999:
                    break
                weight = 1-distance/radius
                if i not in guides or guides[i][0] < weight:
                    guides[i] = weight, guide
    return guides


def _rail(point, previous, following, side, width, meshes, gap, span, guide=None):
    a, b = _side(previous, side), _side(following, side)
    n, m = previous[side], following[side]
    crease = n ^ m
    # A shallow facet boundary can run almost along the weld. Following it
    # sideways would push this row past its neighbours on a rounded surface.
    if crease.length() > 1e-6 and (n*m < .9 or
            abs(crease.normal() * (a+b)) > 2*width/math.hypot(width, .4*span)):
        # On a folded support the common rail vertex must stay on the crease.
        crease.normalize()
        if crease * (a+b) < 0:
            crease = -crease
        projection = crease * (a+b) * .5
        if projection < .05 or n*m < -.98:
            raise ValueError('Слишком острый угол поверхности.')
        direction = crease / projection
    else:
        if a*b < -.95:
            raise ValueError('Слишком острый разворот контура.')
        direction = (a+b) / (1+a*b)
        if guide:
            weight, axis = guide
            direction = direction*(1-weight) + axis*weight
    target = om.MPoint(point + direction * width)
    hits = (mesh.getClosestPointAndNormal(target, om.MSpace.kWorld) for mesh in meshes)
    hit, normal, _ = min(hits, key=lambda item: target.distanceTo(item[0]))
    if hit.distanceTo(target) > width*1e-5 and abs(normal*n) < .25:
        # At a box boundary Maya can return either incident face.
        normal = (n+m) / (1+n*m)
    # Both rows of the lip have the same signed clearance from the support.
    if hit.distanceTo(target) < width * 1e-5:
        normal = (n+m) / (1+n*m)
    elif normal * (n+m) < 0:
        normal = -normal
    travel = om.MVector(hit) - point
    missed = target-hit
    reach = width
    if (missed.length() > width*1e-5 and direction*missed > 0
            and abs(missed.normal()*n) < .01):
        reach = (travel*missed) / (direction*missed)
    return travel + normal * gap, reach


def _merge_short_spans(rows, closed, length):
    """Collapse numerical slivers at a bevel crossing, retaining both outer frames."""
    minimum = 3 if closed else 2
    threshold = length * 1e-5 / len(rows)
    if closed:
        # Start after a long edge so a cluster cannot straddle the seam.
        start = max(range(len(rows)), key=lambda i: (rows[i][0]-rows[i-1][0]).length())
        rows = rows[start:] + rows[:start]
    merged = []
    i = 0
    while i < len(rows):
        point, before, after = rows[i]
        end = i+1
        while end < len(rows) and (rows[end][0]-point).length() <= threshold:
            end += 1
        if end > i+1:
            last, _, after = rows[end-1]
            point = (point+last)*.5
        merged.append((point, before, after))
        i = end
    return merged if minimum <= len(merged) < len(rows) else rows


class _WeldSurface:
    """World-space triangle bounds shared by intersection and local projections."""
    def __init__(self, mesh):
        import numpy as np
        self.mesh = mesh
        self.points = np.asarray(mesh.getPoints(om.MSpace.kWorld))[:,:3]
        counts, indices = mesh.getTriangles()
        self.ids = np.asarray(indices,dtype=np.int32).reshape(-1,3)
        self.faces = np.repeat(np.arange(len(counts)),np.asarray(counts))
        corners = self.points[self.ids]
        self.low = corners.min(axis=1)
        self.high = corners.max(axis=1)
        self.regions = {}
        # Group spatial neighbours in blocks. Queries touch individual faces
        # only in blocks overlapping the moving object's current bounds.
        centres = (self.low+self.high)*.5
        span = np.maximum(np.ptp(centres,axis=0),1e-15)
        xyz = ((centres-centres.min(axis=0))*(1023./span)).astype(np.uint32)
        code = np.zeros(len(xyz),dtype=np.uint32)
        for bit in range(10):
            for axis in range(3):
                code |= ((xyz[:,axis]>>bit)&1) << (3*bit+axis)
        order = np.argsort(code)
        self.blocks = np.pad(order,(0,(-len(order))%64),mode='edge').reshape(-1,64)
        self.block_low = self.low[self.blocks].min(axis=1)
        self.block_high = self.high[self.blocks].max(axis=1)

    def overlapping(self, low, high):
        import numpy as np
        mask = ((self.block_low<=high) & (self.block_high>=low)).all(axis=1)
        ids = np.unique(self.blocks[mask])
        return ids[((self.low[ids]<=high) & (self.high[ids]>=low)).all(axis=1)]

    def triangles(self, low, high):
        for i in self.overlapping(low,high):
            tri = _Triangle(*(om.MVector(*self.points[v]) for v in self.ids[i]))
            if tri.normal.length():
                yield tri

    def region(self, contour, width):
        length,closed,rows,_ = contour
        key = id(rows)
        old = self.regions.get(key)
        if old and old.rows is rows and old.radius >= width*1.25:
            return old
        # Reuse a strip after a small move only when the new path fits.
        for old_key,patch in list(self.regions.items()):
            if (patch.tree is not None and patch.radius >= width*1.25
                    and all(patch.covered(p,width*1.25) for p,_,_ in rows)):
                del self.regions[old_key]
                patch.rows = rows
                self.regions[key] = patch
                return patch
        # Leave headroom for interactive dragging and for the skirt.
        radius = max(width*2.,length/len(rows)*.5)
        region = _WeldRegion(self,rows,closed,radius)
        self.regions[key] = region
        return region

    def getClosestPointAndNormal(self, point, space):
        return self.mesh.getClosestPointAndNormal(point,space)


class _WeldRegion:
    """A private triangulated strip, with normals read from the original mesh."""
    def __init__(self, surface, rows, closed, radius):
        import numpy as np
        self.surface,self.rows,self.radius = surface,rows,radius
        self.normals = {}
        self.tree = None
        points = np.array([tuple(row[0]) for row in rows])
        low,high = points.min(axis=0)-radius,points.max(axis=0)+radius
        candidates = surface.overlapping(low,high)
        if not len(candidates):
            return
        if closed:
            points = np.vstack((points,points[0]))
        # Short runs overlap at one station. Long loops leave the centre empty.
        lower,upper = surface.low[candidates],surface.high[candidates]
        mask = np.zeros(len(candidates),dtype=bool)
        self.boxes = []
        for i in range(0,len(points)-1,6):
            run = points[i:i+7]
            a,b = run.min(axis=0)-radius,run.max(axis=0)+radius
            mask |= ((lower<=b) & (upper>=a)).all(axis=1)
            self.boxes.append((*a.tolist(),*b.tolist()))
        self.indices = candidates[mask]
        if not len(self.indices):
            return
        vertices,ids = np.unique(surface.ids[self.indices],return_inverse=True)
        self.origin = om.MVector(*((low+high)*.5))
        coords = surface.points[vertices]-tuple(self.origin)
        self.data = om.MFnMeshData().create()
        om.MFnMesh().create([om.MPoint(*p) for p in coords],[3]*len(self.indices),
                            ids.ravel().tolist(),parent=self.data)
        self.tree = om.MMeshIntersector()
        self.tree.create(self.data)
        self.last = 0

    def covered(self, point, distance):
        x,y,z = point.x,point.y,point.z
        for offset in range(len(self.boxes)):
            i = (self.last+offset)%len(self.boxes)
            a,b,c,d,e,f = self.boxes[i]
            if (a+distance<x<d-distance and b+distance<y<e-distance
                    and c+distance<z<f-distance):
                self.last = i
                return True
        return False

    def getClosestPointAndNormal(self, point, space):
        if self.tree is not None:
            hit = self.tree.getClosestPoint(point-self.origin)
            closest = om.MPoint(hit.point)+self.origin
            # A miter can reach beyond the strip. Only trust a local hit
            # if no omitted triangle could be nearer.
            if self.covered(point,point.distanceTo(closest)):
                index = self.indices[hit.face]
                face = int(self.surface.faces[index])
                if index not in self.normals:
                    self.normals[index] = [self.surface.mesh.getFaceVertexNormal(face,int(v),space)
                                           for v in self.surface.ids[index]]
                n,m,k = self.normals[index]
                a,b = hit.barycentricCoords
                return closest,(n*a+m*b+k*(1-a-b)).normal(),face
        return self.surface.getClosestPointAndNormal(point,space)


def _contact_triangles(surfaces, meshes):
    if not any(isinstance(m,_WeldSurface) for group in meshes for m in group):
        return [_triangles(group) for group in surfaces]
    import numpy as np
    # Intersect against the other object's world bounds before building
    # Python triangle objects or a bounds tree.
    bounds = []
    for group in meshes:
        boxes = []
        for item in group:
            fn = item.mesh if isinstance(item,_WeldSurface) else item
            box = fn.boundingBox
            box.transformUsing(fn.getPath().inclusiveMatrix())
            boxes.append((tuple(box.min)[:3],tuple(box.max)[:3]))
        bounds.append((np.min([a for a,b in boxes],axis=0),np.max([b for a,b in boxes],axis=0)))
    result = []
    for side,group in enumerate(meshes):
        low,high = bounds[1-side]
        pad = max(1e-9,float(max(high-low))*1e-6)
        triangles = []
        for name,item in zip(surfaces[side],group):
            if isinstance(item,_WeldSurface):
                triangles.extend(item.triangles(low-pad,high+pad))
            else:
                triangles.extend(_triangles([name]))
        result.append(triangles)
    return result


def _local_graph(surfaces, meshes, frames):
    """Cull a moving cutter against a dense surface before exact segment tests."""
    if any(len(group)!=1 for group in meshes):
        return None
    dense = [i for i,group in enumerate(meshes) if isinstance(group[0],_WeldSurface)]
    if len(dense)!=1:
        return None
    import numpy as np
    side = dense[0]
    surface = meshes[side][0]
    cutters = _triangles(surfaces[1-side])
    if not cutters or len(cutters)>512:
        return None
    low,high = _bounds(cutters)
    extent = max(b-a for a,b in zip(low,high))
    pad = max(extent*1e-6,1e-9)
    ids = surface.overlapping(np.subtract(low,pad),np.add(high,pad))
    if not len(ids):
        raise ValueError('Не найдена линия пересечения двух мешей.')
    lo,hi = surface.low[ids],surface.high[ids]
    a,b = lo.min(axis=0),hi.max(axis=0)
    scale = max(abs(x) for x in (*low,*high,*a,*b))
    tol = max(min(extent,max(b-a))*1e-8,math.ulp(float(scale))*16,1e-10)
    # First reject disjoint boxes, then triangles entirely on one side
    # of the cutter plane. Keep exact Maya-vector math at the intersection.
    def segments():
        for cutter in cutters:
            valid = ((hi >= np.subtract(cutter.low,tol)) &
                     (lo <= np.add(cutter.high,tol))).all(axis=1)
            candidates = ids[valid]
            if not len(candidates):
                continue
            points = surface.points[surface.ids[candidates]]
            distances = (points-tuple(cutter.points[0])) @ np.asarray(tuple(cutter.normal))
            crossing = (distances.min(axis=1)<=tol*2) & (distances.max(axis=1)>=-tol*2)
            selected = points[crossing]
            if not len(selected):
                continue
            # Also reject cutter faces wholly outside the support plane.
            normals = np.cross(selected[:,1]-selected[:,0],selected[:,2]-selected[:,0])
            eps = np.linalg.norm(normals,axis=1)*tol*2
            other = np.array([tuple(p) for p in cutter.points])
            distances = np.einsum('ijk,ik->ij',other-selected[:,0,None,:],normals)
            possible = (distances.min(axis=1)<=eps) & (distances.max(axis=1)>=-eps)
            for verts in selected[possible]:
                face = _Triangle(*(om.MVector(*p) for p in verts))
                first,second = (cutter,face) if side else (face,cutter)
                segment = _intersection(first,second,tol)
                if segment:
                    yield (*segment,first.normal,second.normal)
    points,graph = _segment_graph(segments(),tol*4,frames)
    return points,graph,tol


def _contours(surfaces, meshes=None):
    meshes = meshes or _meshes(surfaces)
    frames = {}
    local = _local_graph(surfaces,meshes,frames)
    if local is None:
        triangles = _contact_triangles(surfaces,meshes)
        if not all(triangles):
            raise ValueError('Пустая поверхность.')
        local = _surface_graph(*triangles, normals=frames)
    points, graph, tol = local
    contours = []
    for chain in _chains(graph):
        closed = chain[0] == chain[-1]
        ids = chain[:-1] if closed else chain
        spans = [frames[i, j] for i, j in zip(chain, chain[1:])]
        rows = []
        for k, index in enumerate(ids):
            before = spans[k - 1] if k or closed else spans[0]
            after = spans[min(k, len(spans) - 1)]
            p = points[index]
            if closed or 0 < k < len(ids)-1:
                incoming = p - points[ids[k-1]]
                outgoing = points[ids[(k+1) % len(ids)]] - p
                turn = incoming.angle(outgoing)
                # Maya triangulates slightly non-planar quads. Only discard a
                # near-straight join when both support normals also agree.
                if turn < math.radians(.005) and all(
                        (a-b).length() < math.radians(.005) for a,b in zip(before,after)):
                    continue
                # A nearly tangent crossing of a tessellation edge is not a miter.
                for side in (0, 1):
                    axis = before[side] ^ after[side]
                    if (axis.length() > 1e-6 and before[side]*after[side] > .9
                            and turn < math.radians(.5)
                            and abs(axis.normal()*incoming.normal()) > .995):
                        break
                else:
                    rows.append((p, before, after))
                continue
            rows.append((p, before, after))
        if len(rows) >= (3 if closed else 2):
            length = sum((points[i]-points[j]).length() for i,j in zip(chain,chain[1:]))
            rows = _merge_short_spans(rows, closed, length)
            contours.append((length, closed, rows, tol))
    if not contours:
        raise ValueError('Не найдена линия пересечения двух мешей.')
    return sorted(contours, key=lambda item: -item[0])


def _clear_curved_support(vertices, base, stride, samples, closed, side, meshes, gap, compact=False):
    """Keep the chords between projected samples outside convex support faces."""
    count = len(samples)
    columns = (range(stride//2+1) if side == 0 else
               range(stride-1, (stride-1)//2-1, -1))
    directions = [(before[side]+after[side]).normal() for _,before,after in samples]
    shifts = [[0.] * stride for _ in samples]
    for k in range(count if closed else count-1):
        nxt = (k+1) % count
        u, v = base+k*stride, base+nxt*stride
        for j in columns:
            step = 1 if side == 0 else -1
            probes = [(0,0,0,.5), (0,0,1,.5), (0,step,0,.5),
                      (0,step,1,.5), (step,0,1,.5)]
            if min(j, stride-1-j) <= 1:
                probes.extend((0,0,1,t) for t in (.25,.75))
                if compact:
                    # On convex crossings signed clearance is smallest where
                    # the chord changes from entering to leaving the support.
                    origin = vertices[u+j]
                    delta = vertices[v+j]-origin
                    def clearance(t):
                        point = origin+delta*t
                        hits = (m.getClosestPointAndNormal(point,om.MSpace.kWorld) for m in meshes)
                        hit,normal,_ = min(hits,key=lambda h: point.distanceTo(h[0]))
                        return (point-hit)*normal
                    lo,hi = 0.,1.
                    for _ in range(13):
                        left,right = (2*lo+hi)/3,(lo+2*hi)/3
                        if clearance(left)<clearance(right):
                            hi = right
                        else:
                            lo = left
                    probes.append((0,0,1,(lo+hi)*.5))
            for start, dj, dk, fraction in probes:
                a, b = vertices[u+j+start], vertices[(v if dk else u)+j+dj]
                mid = a+(b-a)*fraction
                hits = (m.getClosestPointAndNormal(mid, om.MSpace.kWorld) for m in meshes)
                hit, normal, _ = min(hits, key=lambda h: mid.distanceTo(h[0]))
                if normal*samples[k][2][side] < 0:
                    normal = -normal
                deficit = gap - (mid-hit)*normal
                if deficit <= gap*.01:
                    continue
                for row, col in ((k,j+start), (nxt if dk else k,j+dj)):
                    dot = directions[row]*normal
                    if dot > .25:
                        shifts[row][col] = max(shifts[row][col], (deficit+gap*.25)/dot)
    for k, offsets in enumerate(shifts):
        lip = (0,1) if side == 0 else (stride-2,stride-1)
        offsets[lip[0]] = offsets[lip[1]] = max(offsets[j] for j in lip)
        for j, distance in enumerate(offsets):
            if distance:
                vertices[base+k*stride+j] += directions[k]*distance


class _WidthError(ValueError):
    """A smaller offset or lip can resolve this geometry failure."""


_WELD_PREF = 'modelPackWeldSettingsV1'


def _defaults():
    import json
    try:
        a,b,count,profile,skirt = json.loads(cmds.optionVar(q=_WELD_PREF))
        if isinstance(profile,list):
            profile = tuple((float(x),float(y)) for x,y in profile)
            if len(profile)<2 or profile[0]!=(0,1) or profile[-1]!=(1,0):
                raise ValueError
        elif profile not in (0,1,2):
            raise ValueError
        if not (a>0 and b>0 and 1<=count<=64 and 1<=skirt<=80):
            raise ValueError
    except (TypeError,ValueError,RuntimeError):
        a,b,count,profile,skirt = .1,.1,6,0,20
    return [max(_MIN_WIDTH,ui_distance(a)),max(_MIN_WIDTH,ui_distance(b)),count,profile,True,skirt]


def _profile_y(x, knots):
    # Shape-preserving Hermite segments, including straight profiles.
    def slope(i):
        a,b = knots[i:i+2]
        return (b[1]-a[1])/max(1e-8,b[0]-a[0])
    def tangent(i):
        if i==0 or i==len(knots)-1:
            return slope(max(0,i-1))
        l,r = slope(i-1),slope(i)
        return 2*l*r/(l+r) if l*r>0 else 0.
    for i,((a,u),(b,v)) in enumerate(zip(knots,knots[1:])):
        if x<=b:
            t = (x-a)/max(b-a,1e-8)
            return u+(v-u)*t*t*(3-2*t)+(b-a)*t*(1-t)*((1-t)*tangent(i)-t*tangent(i+1))
    return 0.


def _section(t, profile):
    if isinstance(profile,tuple):
        return _profile_y(t,profile),t
    lift = profile*t*(1-t)
    return (1-t)**2+lift,t*t+lift


def _geometry(supports, contours, widths, steps, profile, skirt=20, reduced=(), original=None, moving=False):
    vertices, indices = [], []
    stride = steps + 3
    section = [_section(j/steps,profile) for j in range(steps+1)]
    hard = set()
    gap = min(widths) * .002
    for loop, (_, closed, samples, tol) in enumerate(contours):
        contour = (original or contours)[loop]
        meshes = [[m.region(contour,widths[side]) if isinstance(m,_WeldSurface) else m
                   for m in group] for side,group in enumerate(supports)]
        compact = loop in reduced
        rows = []
        curved = {0,1} if compact else set()
        guides = [_corner_guides(samples, closed, s, widths[s]) for s in range(2)]
        base = len(vertices)
        for index, (p, before, after) in enumerate(samples):
            span = min((p-samples[j % len(samples)][0]).length()
                       for j in (index-1,index+1) if closed or 0 <= j < len(samples))
            if any(a*b < .707107 for a,b in zip(before,after)):
                hard.add(len(vertices) // stride)
            outer, inner = [], []
            for side, width in enumerate(widths):
                guide = guides[side].get(index)
                edge, reach = _rail(p, before, after, side, width, meshes[side], gap, span, guide)
                # Keep room for the entire skirt when the rail hits a boundary.
                if reach < width*.999 and abs(edge*after[side]-gap) < gap*.05:
                    width = max(tol, reach*.995)
                    edge, _ = _rail(p, before, after, side, width, meshes[side], gap, span, guide)
                outer.append(edge)
                inner.append(_rail(p, before, after, side, width*(1.-skirt*.01),
                                   meshes[side], gap, span*(1.-skirt*.01), guide)[0])
            a, b = inner
            for side in (0,1):
                if any(abs(rail[side]*frame[side]-gap) > gap*.05
                       for rail in (inner,outer) for frame in (before,after)):
                    curved.add(side)
            if min(a.length(), b.length()) <= tol:
                raise _WidthError('Нет места для шва. Проверьте края и нормали.')
            rows.append((p, after))
            vertices.append(om.MPoint(p + outer[0]))
            for y,x in section:
                vertices.append(om.MPoint(p + a*y + b*x))
            vertices.append(om.MPoint(p + outer[1]))
        for side in (() if moving else sorted(curved)):
            _clear_curved_support(vertices, base, stride, samples, closed, side, meshes[side], gap, compact)
        for k in range(len(rows) if closed else len(rows)-1):
            nxt = (k+1) % len(rows)
            u, v = base + k*stride, base + nxt*stride
            n1, n2 = rows[k][1]
            tangent = rows[nxt][0] - rows[k][0]
            reverse = tangent * (n1 ^ n2) < 0
            for j in range(stride-1):
                quad = [u+j, v+j, v+j+1, u+j+1]
                if reverse:
                    quad.reverse()
                for x, y, z in (() if moving else (quad[:3], quad[2:] + quad[:1])):
                    normal = (vertices[y]-vertices[x]) ^ (vertices[z]-vertices[x])
                    if normal * (n1+n2) <= 0:
                        raise _WidthError('Не удалось подобрать ширину. Проверьте контур и нормали.')
                indices.extend(quad)
    return vertices, indices, hard, stride


def _compact_weld(contours, width):
    """Skip isolated shallow crossings next to a stronger corner on the other mesh."""
    result = []
    for length, closed, rows, tol in contours:
        count = len(rows)
        if not closed or count < 6:
            result.append((length,closed,rows,tol))
            continue
        turns = [tuple((a-b).length() for a,b in zip(left,right))
                 for _,left,right in rows]
        removed = set()
        for i,(p,_,_) in enumerate(rows):
            prev,nxt = (i-1)%count,(i+1)%count
            if prev in removed or nxt in removed:
                continue
            side = int(turns[i][1] > turns[i][0])
            change = turns[i][side]
            if change > .21 or turns[i][1-side] > .001:
                continue
            a,b = rows[prev][0],rows[nxt][0]
            left,right = p-a,b-p
            near = prev if left.length()<right.length() else nxt
            # Keep genuine bevels, corners, and regular subdivisions.
            if (min(left.length(),right.length()) > .28*max(left.length(),right.length())
                    or turns[near][1-side] < max(.02,1.3*change)
                    or max(turns[prev]+turns[nxt]) > .6
                    or left*right <= 0):
                continue
            chord = b-a
            error = (left^chord).length()/chord.length()
            if error <= max(tol*4,min(width*.10,chord.length()*.025)):
                removed.add(i)
        result.append((length,closed,[row for i,row in enumerate(rows) if i not in removed]
                       if removed else rows,tol))
    return result


_MIN_WIDTH = .0000001


def _fit_weld(meshes, contours, values, previous=None):
    """Return the first valid mesh. Never refine a successful candidate."""
    def candidates():
        a, b, steps, profile, enabled, skirt = values
        yield a, b, skirt
        if previous:
            yield min(a, previous[0]), min(b, previous[1]), min(skirt, previous[5])
        for lip in dict.fromkeys((skirt, min(skirt, 20), 1)):
            left, right = a, b
            yield left, right, lip
            # Skip obviously oversized retries on miniature closed contours.
            if all(c[1] for c in contours):
                limit = ui_distance(min(c[0] for c in contours))*.25
                while max(left,right)>max(limit*2,_MIN_WIDTH):
                    left,right = max(_MIN_WIDTH,left*.5),max(_MIN_WIDTH,right*.5)
            while max(left, right) > _MIN_WIDTH:
                left = max(_MIN_WIDTH, round(left*.5, 7))
                right = max(_MIN_WIDTH, round(right*.5, 7))
                yield left, right, lip

    tried = set()
    for candidate in candidates():
        if candidate in tried:
            continue
        tried.add(candidate)
        a, b, skirt = candidate
        widths = [internal_distance(a), internal_distance(b)]
        compact = _compact_weld(contours,min(widths))
        reduced = {i for i,(new,old) in enumerate(zip(compact,contours)) if len(new[2])!=len(old[2])}
        if reduced:
            try:
                geometry = _geometry(meshes, compact, widths, values[2], values[3], skirt, reduced=reduced, original=contours)
            except ValueError:
                reduced.clear()
        if not reduced:
            try:
                geometry = _geometry(meshes, contours, widths, values[2], values[3], skirt)
            except _WidthError:
                continue
        fitted = list(values)
        fitted[0], fitted[1], fitted[5] = candidate
        return geometry, fitted
    raise _WidthError('Не удалось подобрать ширину. Проверьте контур и нормали.')


def _prepare_surface(shape):
    mesh = om.MFnMesh(path_for(shape))
    return _WeldSurface(mesh) if mesh.numPolygons>=1500 and mesh.numVertices else mesh


def _meshes(surfaces):
    return [[_prepare_surface(shape) for shape in group] for group in surfaces]


def _fill(parent, geometry):
    vertices, indices, hard, stride = geometry
    mesh = om.MFnMesh()
    mesh.create(vertices, [4]*(len(indices)//4), indices, parent=parent)
    smooth = [True]*mesh.numEdges
    if hard:
        for edge in range(mesh.numEdges):
            a,b = mesh.getEdgeVertices(edge)
            if a//stride == b//stride and a//stride in hard:
                smooth[edge] = False
    mesh.setEdgeSmoothings(list(range(mesh.numEdges)), smooth)
    mesh.cleanupEdgeSmoothing()
    mesh.updateSurface()


def _commit(parts, select=True):
    if not cmds.undoInfo(query=True, state=True):
        raise ValueError('Включите Undo в Maya.')
    token = 'Weld Floater ' + uuid.uuid4().hex[:8]
    cmds.undoInfo(openChunk=True, chunkName=token)
    nodes = []
    try:
        for geometry in parts:
            node = cmds.createNode('transform', name='weldFloater#', skipSelect=True)
            _fill(path_for(node).node(), geometry)
            cmds.sets(node, edit=True, forceElement='initialShadingGroup')
            cmds.xform(node, centerPivots=True)
            nodes.append(node)
        if select:
            cmds.select(nodes, replace=True)
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if cmds.undoInfo(query=True, undoName=True) == token:
            cmds.undo()
        raise
    cmds.undoInfo(closeChunk=True)
    return nodes


def create_weld(width_a, width_b, steps=6, profile=0):
    if min(width_a, width_b) <= 0 or not 1 <= steps <= 64 or profile not in (0, 1, 2):
        raise ValueError('Проверьте ширину, число сегментов и профиль.')
    surfaces = _selected_surfaces()
    meshes = _meshes(surfaces)
    part, _ = _fit_weld(meshes, _contours(surfaces,meshes),
                        [width_a, width_b, steps, profile, True, 20])
    return _commit([part])[0]


_HOST = None


def shutdown():
    global _HOST
    host, _HOST = _HOST, None
    if host:
        host.stop()


def show_weld(window):
    global _HOST
    if _HOST:
        shutdown()
        return
    window._prepare_tool('weld')
    if cmds.window('modelPackWeldOptions', exists=True):
        cmds.deleteUI('modelPackWeldOptions')
    try:
        _HOST = WeldPanel(window)
        _HOST.start()
    except Exception as exc:
        shutdown()
        cmds.warning('Weld Floater: ' + str(exc))


class WeldPanel:
    def __init__(self, window):
        from PySide6 import QtCore, QtWidgets as W
        self.window = window
        self.callbacks = []
        self.surface_callbacks = []
        self.parts = {}
        self.preview = {}
        self.outputs = None
        self.paths = []
        self.pose = None
        self.lost = ''
        self.hidden = set()
        self.settings = {}
        self.panel = W.QGroupBox('Weld Floater', window)
        self.panel.setProperty('keepAboveTimeline', True)
        self.motion = QtCore.QTimer(self.panel)
        self.motion.setInterval(33)
        self.motion.timeout.connect(self.follow)
        self.timer = QtCore.QTimer(self.panel)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)
        self.settle = QtCore.QTimer(self.panel)
        self.settle.setSingleShot(True)
        self.settle.setInterval(110)
        self.settle.timeout.connect(self.finish_motion)
        layout = W.QVBoxLayout(self.panel)
        self.sources = W.QLabel()
        self.sources.setWordWrap(True)
        layout.addWidget(self.sources)
        pick = W.QPushButton('Взять два выделенных меша')
        pick.clicked.connect(self.capture)
        layout.addWidget(pick)
        row = W.QHBoxLayout()
        layout.addLayout(row)
        self.choice = W.QComboBox()
        self.choice.currentIndexChanged.connect(self.load)
        row.addWidget(self.choice, 1)
        self.enabled = W.QCheckBox('Включить')
        self.enabled.toggled.connect(lambda value: self.edit(4, value))
        row.addWidget(self.enabled)
        self.fields = []
        grid = W.QGridLayout()
        layout.addLayout(grid)
        for i, label in enumerate(('Ширина A', 'Ширина B', 'Сегменты')):
            field = W.QSpinBox() if i == 2 else W.QDoubleSpinBox()
            if i == 2:
                field.setRange(1, 64)
            else:
                field.setDecimals(7)
                field.setRange(_MIN_WIDTH, 1e6)
                field.setSingleStep(max(.00001, ui_distance(.01)))
                field.setKeyboardTracking(False)
            field.valueChanged.connect(lambda value, k=i: self.edit(k, value))
            self.fields.append(field)
            grid.addWidget(W.QLabel(label), i, 0)
            grid.addWidget(field, i, 1)
        mode = W.QComboBox()
        mode.addItems(['Вогнутый', 'Прямой', 'Выпуклый'])
        mode.addItem('Свой')
        mode.currentIndexChanged.connect(self.change_profile)
        self.fields.append(mode)
        grid.addWidget(W.QLabel('Профиль'), 3, 0)
        from model_pack_surface_fit_ui import Ramp
        from model_pack_tool_icons import icon
        row = W.QHBoxLayout()
        row.addWidget(mode,1)
        pencil = W.QToolButton()
        pencil.setIcon(icon('Pencil Curve'))
        pencil.setToolTip('Редактировать профиль')
        pencil.setFixedSize(26,26)
        row.addWidget(pencil)
        grid.addLayout(row,3,1)
        self.popup = W.QMenu(self.panel)
        action = W.QWidgetAction(self.popup)
        self.ramp = Ramp()
        self.ramp.setFixedSize(240,170)
        self.ramp.interpolator = _profile_y
        self.ramp.setToolTip('ЛКМ — добавить или переместить точку. ПКМ — удалить. Концы закреплены.')
        self.ramp.changed.connect(self.change_curve)
        action.setDefaultWidget(self.ramp)
        self.popup.addAction(action)
        def show_curve():
            pos = self.panel.mapToGlobal(QtCore.QPoint(0,self.panel.height()))
            size = self.popup.sizeHint()
            self.popup.popup(pos-QtCore.QPoint(size.width()+8,size.height()))
        pencil.clicked.connect(show_curve)
        self.skirt = W.QSpinBox()
        self.skirt.setRange(1, 80)
        self.skirt.setSuffix(' %')
        self.skirt.setKeyboardTracking(False)
        self.skirt.valueChanged.connect(lambda value: self.edit(5, value))
        grid.addWidget(W.QLabel('Юбка'), 4, 0)
        grid.addWidget(self.skirt, 4, 1)
        self.status = W.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        actions = W.QHBoxLayout()
        layout.addLayout(actions)
        self.cancel = cancel = W.QPushButton('Отмена')
        cancel.clicked.connect(shutdown)
        actions.addWidget(cancel)
        self.create = W.QPushButton('Создать')
        self.create.clicked.connect(self.commit)
        actions.addWidget(self.create)
        self.panel._model_pack_apply = self.create
        self.panel._model_pack_cancel = shutdown
        self.values = [_defaults()]
        self.load(0)
        self.values = []

    def start(self, session=None):
        import model_pack_theme
        if session is None:
            self.capture()
        else:
            self.surfaces, self.values, self.outputs = session
            self.watch()
            self.show_sources()
            self.follow()
        if hasattr(model_pack_theme, 'show_cursor_panel'):
            model_pack_theme.show_cursor_panel(self.window, self.panel, 'Weld Floater')
        else:
            layout = self.window.layout()
            layout.addWidget(self.panel, layout.rowCount(), 0, 1, 2)
            self.panel.show()
        for event in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen,
                      om.MSceneMessage.kBeforeSave):
            self.callbacks.append(om.MSceneMessage.addCallback(event, lambda *_: shutdown()))
        self.motion.start()

    def mesh_dirty(self, node, plug, *_):
        # Defer all geometry reads until Maya finishes evaluating the input.
        if om.MFnAttribute(plug.attribute()).name in ('inMesh','outMesh','worldMesh'):
            self.dirty_inputs.add(om.MObjectHandle(node).hashCode())

    def watch(self):
        self.dirty_inputs = set()
        self.mesh_pose = None
        for callback in self.surface_callbacks:
            om.MMessage.removeCallback(callback)
        self.surface_callbacks.clear()
        self.paths = [[path_for(name) for name in group] for group in self.surfaces]
        for group in self.paths:
            for path in group:
                self.surface_callbacks.append(om.MNodeMessage.addNodeDirtyPlugCallback(
                    path.node(),self.mesh_dirty))
        self.pose = None
        self.lost = ''
        self.settings = {}
        self.hidden.clear()

    def show_sources(self):
        names = [g[0].split('|')[-2] for g in self.surfaces]
        self.sources.setText('A   %s    •    B   %s' % tuple(names))
        self.create.setText('Готово' if self.outputs is not None else 'Создать')
        self.cancel.setVisible(self.outputs is None)

    def hide_missing(self, i):
        self.remove(i)
        handle = (self.outputs or {}).get(i)
        if handle and handle.isValid() and i not in self.hidden:
            shape = om.MFnDagNode(handle.object()).child(0)
            plug = om.MFnDependencyNode(shape).findPlug('visibility', False)
            if plug.asBool() and not plug.isLocked and not plug.isDestination:
                plug.setBool(False)
                self.hidden.add(i)

    def finish_motion(self):
        # A late timer must not finalize an obsolete cursor position.
        self.settle.stop()
        if not self.follow():
            self.refresh(True)

    def follow(self, force=False, contours=None):
        if not self.paths:
            return False
        try:
            if any(not path.isValid() for group in self.paths for path in group):
                self.motion.stop()
                self.clear()
                self.status.setText('Выберите меши заново.')
                self.create.setEnabled(False)
                return False
            # World matrices include parent transforms. Read once per UI tick,
            # never rebuild meshes inside a Maya dependency graph callback.
            pose = tuple(tuple(path.inclusiveMatrix()) for group in self.paths for path in group)
            if not force and pose == self.pose and not self.dirty_inputs:
                return False
            moving = not force and self.mesh_pose is not None and pose != self.mesh_pose
            self.settle.stop()
            self.pose = pose
            self.surfaces = [[path.fullPathName() for path in group] for group in self.paths]
            if contours is None:
                dirty,self.dirty_inputs = self.dirty_inputs,set()
                if self.mesh_pose is None:
                    self.meshes = _meshes(self.surfaces)
                else:
                    index = 0
                    for side,group in enumerate(self.paths):
                        for j,path in enumerate(group):
                            if (pose[index]!=self.mesh_pose[index] or
                                    om.MObjectHandle(path.node()).hashCode() in dirty):
                                self.meshes[side][j] = _prepare_surface(path.fullPathName())
                            index += 1
                self.mesh_pose = pose
                contours = _contours(self.surfaces,self.meshes)
            else:
                self.mesh_pose = pose
            dense = False
            for group in self.meshes:
                for mesh in group:
                    if isinstance(mesh,_WeldSurface):
                        # Retain at most one previous strip per seam for reuse.
                        dense = True
                        mesh.regions = dict(list(mesh.regions.items())[-len(contours):])
        except Exception as exc:
            self.lost = str(exc)
            self.timer.stop()
            for i in list(self.parts):
                self.hide_missing(i)
            self.status.setText(self.lost)
            self.create.setEnabled(False)
            return False
        self.lost = ''
        self.contours = contours
        self.settings.update(enumerate(self.values))
        for i in range(len(contours),len(self.values)):
            self.hide_missing(i)
        self.values = [self.settings.get(i, self.values[0][:]) for i in range(len(contours))]
        index = min(max(0,self.choice.currentIndex()),len(contours))
        self.choice.blockSignals(True)
        if self.choice.count() != len(contours)+1:
            self.choice.clear()
            self.choice.addItem('Все швы (%d)' % len(contours))
            for _ in contours:
                self.choice.addItem('')
        unit = cmds.currentUnit(q=True, linear=True)
        for i, (length, _, _, _) in enumerate(contours):
            self.choice.setItemText(i+1,'Шов %d   •   %.4g %s' % (i+1,ui_distance(length),unit))
        self.choice.setCurrentIndex(index)
        self.choice.blockSignals(False)
        if force or self.hidden or not self.parts:
            self.load(index)
        if dense and moving:
            result = self.refresh(True,moving=True)
            self.settle.start()
            return result
        return self.refresh(True)

    def capture(self):
        try:
            surfaces = _selected_surfaces()
            meshes = _meshes(surfaces)
            contours = _contours(surfaces,meshes)
        except Exception as exc:
            self.status.setText(str(exc))
            if not self.values:
                self.create.setEnabled(False)
            return
        if self.outputs is not None:
            self.follow(True)
            if self.timer.isActive():
                self.refresh()
        self.timer.stop()
        self.clear()
        self.outputs = None
        self.parts.clear()
        self.create.setText('Создать')
        self.cancel.show()
        self.choice.clear()
        self.values = []
        self.sources.setText('Выделите два пересекающихся меша.')
        self.create.setEnabled(False)
        try:
            self.surfaces = surfaces
            self.meshes = meshes
            self.contours = contours
            self.watch()
            self.show_sources()
            self.values = [_defaults() for _ in self.contours]
            self.follow(True, contours)
        except Exception as exc:
            self.status.setText(str(exc))

    def load(self, index):
        if index < 0 or not self.values:
            return
        values = self.values[max(0, index-1)]
        for k, field in enumerate(self.fields + [self.enabled, self.skirt]):
            field.blockSignals(True)
            if k == 4:
                field.setChecked(values[k] if index else all(v[k] for v in self.values))
            elif k == 3:
                self.show_profile(values[k])
            else:
                field.setValue(values[k])
            field.blockSignals(False)
        self.info()

    def info(self):
        count = sum(v[4] for v in self.values)
        mixed = self.choice.currentIndex() == 0 and any(v != self.values[0] for v in self.values)
        prefix = 'Редактирование • ' if self.outputs is not None else ''
        self.status.setText(prefix + 'Включено %d из %d' % (count, len(self.values)) +
                            ('  •  Показаны значения первого шва' if mixed else ''))

    def show_profile(self,profile):
        mode = self.fields[3]
        blocked = mode.blockSignals(True)
        custom = isinstance(profile,tuple)
        mode.setCurrentIndex(3 if custom else profile)
        mode.blockSignals(blocked)
        self.ramp.knots = ([list(p) for p in profile] if custom else
                           [list(reversed(_section(i/4,profile))) for i in range(5)])
        self.ramp.update()

    def change_curve(self):
        knots = self.ramp.knots
        knots[0],knots[-1] = [0.,1.],[1.,0.]
        self.change_profile(3)

    def change_profile(self,index):
        profile = tuple(map(tuple,self.ramp.knots)) if index==3 else index
        self.show_profile(profile)
        self.edit(3,profile)

    def edit(self, key, value):
        if key!=4:
            import json
            from model_pack_bevel.session import without_undo
            prefs = _defaults()
            prefs[key] = value
            a,b,count,profile,_,skirt = prefs
            with without_undo():
                cmds.optionVar(sv=(_WELD_PREF,json.dumps([internal_distance(a),internal_distance(b),count,profile,skirt])))
        index = self.choice.currentIndex()
        for i, values in enumerate(self.values):
            if index in (0, i+1):
                values[key] = value
        if not self.timer.isActive():
            self.timer.start(25)

    def remove(self, i):
        self.parts.pop(i, None)
        handle = self.preview.pop(i, None)
        if handle and handle.isValid() and handle.isAlive():
            cmds.delete(om.MFnDagNode(handle.object()).fullPathName())

    def clear(self):
        from model_pack_bevel.session import without_undo
        with without_undo():
            for i in list(self.preview):
                self.remove(i)

    def display(self, i, part):
        if self.outputs is not None:
            handle = self.outputs.get(i)
            if handle is None:
                node = _commit([part], select=False)[0]
                self.outputs[i] = om.MObjectHandle(path_for(node).node())
                return
            if not handle.isValid():
                raise ValueError('Объект шва удалён.')
            shape = om.MFnDagNode(handle.object()).child(0)
            plug = om.MFnDependencyNode(shape).findPlug('inMesh', False)
            if plug.isDestination:
                raise ValueError('У шва появилась внешняя история.')
            data = om.MFnMeshData().create()
            inverse = om.MDagPath.getAPathTo(handle.object()).inclusiveMatrixInverse()
            if not inverse.isEquivalent(om.MMatrix()):
                part = ([v*inverse for v in part[0]], *part[1:])
            _fill(data, part)
            mesh = om.MFnMesh(shape)
            mesh.copyInPlace(data)
            mesh.updateSurface()
            if i in self.hidden:
                om.MFnDependencyNode(shape).findPlug('visibility',False).setBool(True)
                self.hidden.remove(i)
            return
        handle = self.preview.get(i)
        if not handle or not handle.isValid():
            node = cmds.createNode('transform', name='weldPreview#', skipSelect=True)
            parent = path_for(node).node()
            self.preview[i] = om.MObjectHandle(parent)
            _fill(parent, part)
            cmds.sets(node, edit=True, forceElement='initialShadingGroup')
            cmds.setAttr(node + '.overrideEnabled', 1)
            cmds.setAttr(node + '.overrideDisplayType', 2)
            for obj in (parent, om.MFnDagNode(parent).child(0)):
                om.MFnDependencyNode(obj).setDoNotWrite(True)
            return
        shape = om.MFnDagNode(handle.object()).child(0)
        data = om.MFnMeshData().create()
        _fill(data, part)
        mesh = om.MFnMesh(shape)
        mesh.copyInPlace(data)
        mesh.updateSurface()

    def refresh(self, force=False, moving=False):
        from contextlib import nullcontext
        from model_pack_bevel.session import without_undo
        self.timer.stop()
        if not moving and self.settle.isActive():
            self.settle.stop()
            force = True
        self.create.setEnabled(False)
        if self.lost:
            self.status.setText(self.lost)
            return False
        if not self.values:
            return False
        errors = []
        adjusted = []
        with without_undo() if self.outputs is None else nullcontext():
            for i, values in enumerate(self.values):
                if not values[4]:
                    if self.outputs is not None and i in self.outputs:
                        handle = self.outputs.pop(i)
                        if handle.isValid():
                            cmds.delete(om.MFnDagNode(handle.object()).fullPathName())
                    self.remove(i)
                    continue
                if not force and i in self.parts and self.parts[i][0] == tuple(values):
                    continue
                try:
                    previous = self.parts[i][0] if i in self.parts else None
                    if moving:
                        # Keep requested widths throughout a drag. The settled
                        # pass checks folds and clearance before commit/save.
                        widths = [internal_distance(v) for v in values[:2]]
                        original = [self.contours[i]]
                        compact = _compact_weld(original,min(widths))
                        part = _geometry(self.meshes,compact,widths,values[2],values[3],
                                         values[5],original=original,moving=True)
                        fitted = values
                    else:
                        part, fitted = _fit_weld(self.meshes,[self.contours[i]],values,previous)
                    self.display(i, part)
                    if fitted != values:
                        values[:] = fitted
                        adjusted.append(str(i+1))
                    self.parts[i] = (tuple(values), part)
                except Exception as exc:
                    self.hide_missing(i)
                    errors.append('Шов %d — %s' % (i+1, exc))
        if adjusted:
            self.load(self.choice.currentIndex())
            self.status.setText('Автоподбор для швов ' + ', '.join(adjusted))
        else:
            self.info()
        if errors:
            self.status.setText(errors[0])
            return False
        self.create.setEnabled(bool(self.parts))
        return bool(self.parts)

    def commit(self):
        try:
            if not self.follow(True):
                return
            if self.outputs is not None:
                shutdown()
                return
            keys = sorted(self.parts)
            saved = self.parts.copy()
            self.clear()
            nodes = _commit([saved[i][1] for i in keys])
            self.outputs = {i: om.MObjectHandle(path_for(node).node())
                            for i,node in zip(keys,nodes)}
            self.parts = saved
            self.create.setText('Готово')
            self.cancel.hide()
            self.info()
        except Exception as exc:
            self.status.setText(str(exc))

    def stop(self):
        self.motion.stop()
        if self.settle.isActive() and self.outputs is not None:
            self.follow(True)
        self.settle.stop()
        self.timer.stop()
        for callback in self.callbacks+self.surface_callbacks:
            om.MMessage.removeCallback(callback)
        self.clear()
        self.panel.hide()
        popup = getattr(self.panel, '_model_pack_cursor_popup', None)
        if popup is not None:
            popup.release_panel()
        self.window.layout().removeWidget(self.panel)
        self.panel.deleteLater()
        if self.window._active_tool == 'weld':
            self.window._active_tool = None



