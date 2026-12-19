"""Arc-length distribution, parallel-transport frames and welded mesh sections."""
import math
from maya import cmds
from maya.api import OpenMaya as om
from PySide6 import QtWidgets as W

import model_pack_duplicator as arrays
from model_pack_bevel.session import without_undo
from model_pack_draft.core import path_for, internal_distance

WORLD = om.MSpace.kWorld
AXES = (om.MVector.kXaxisVector, om.MVector.kYaxisVector, om.MVector.kZaxisVector)
RIM_TOLERANCE = 2e-4


def longitudinal_axis(path):
    mesh = om.MFnMesh(path)
    box = mesh.boundingBox
    sizes = (box.width, box.height, box.depth)
    longest = max(range(3), key=sizes.__getitem__)
    if not mesh.numVertices or mesh.numEdges > 100000:
        return longest
    edges = om.MItMeshEdge(path)
    rim = set()
    while not edges.isDone():
        if edges.onBoundary():
            rim.update((edges.vertexId(0), edges.vertexId(1)))
        edges.next()
    if len(rim) >= 6:
        points = mesh.getPoints()
        for axis, length in enumerate(sizes):
            if length <= 1e-8:
                continue
            eps = length*RIM_TOLERANCE
            lo, hi = box.min[axis], box.max[axis]
            start = sum(points[i][axis] <= lo+eps for i in rim)
            end = sum(points[i][axis] >= hi-eps for i in rim)
            if start == end and start+end == len(rim):
                return axis
    return longest


def inputs():
    shapes = {}
    for item in cmds.ls(sl=True, objectsOnly=True, long=True) or []:
        children = cmds.listRelatives(item, shapes=True, noIntermediate=True, fullPath=True)
        for shape in children or [item]:
            kind = cmds.nodeType(shape)
            if kind == 'bezierCurve':
                kind = 'nurbsCurve'
            if kind in ('mesh', 'nurbsCurve'):
                shapes.setdefault(kind, set()).add(shape)
    if any(len(shapes.get(k, ())) != 1 for k in ('mesh','nurbsCurve')):
        raise ValueError('Выделите меш и одну кривую NURBS или Безье.')
    return tuple(path_for(next(iter(shapes[k]))) for k in ('mesh','nurbsCurve'))


class Track:
    def __init__(self, path, forward):
        # Bake the DAG matrix into a private curve so length is in world units.
        source = om.MFnNurbsCurve(path)
        self.data = om.MFnNurbsCurveData().create()
        self.fn = om.MFnNurbsCurve()
        self.fn.copy(path.node(),self.data)
        self.fn.setCVPositions(source.cvPositions(WORLD))
        self.fn.updateCurve()
        self.length = self.fn.length()
        if self.length < 1e-7:
            raise ValueError('Кривая имеет нулевую длину.')
        self.closed = self.fn.form != om.MFnNurbsCurve.kOpen
        self.samples = max(64, self.fn.numSpans*8)
        self.frames = []
        previous = forward
        rotation = om.MQuaternion()
        for i in range(self.samples+1):
            direction = self.fn.tangent(self.param(i/self.samples)).normal()
            rotation = rotation * previous.rotateTo(direction)
            self.frames.append((direction,rotation))
            previous = direction
        self.twist = 0.
        if self.closed:
            tangent, first = self.frames[0]
            reference = min(AXES, key=lambda a:abs(a*forward))
            a = reference.rotateBy(rotation)
            b = reference.rotateBy(first)
            self.twist = math.atan2(tangent*(a^b), a*b)
        self.cache = {}

    def param(self, fraction):
        start, end = self.fn.knotDomain
        if fraction <= 0:
            return start
        if fraction >= 1:
            return end
        return self.fn.findParamFromLength(fraction*self.length)

    def at(self, fraction):
        key = round(fraction,10)
        if key not in self.cache:
            t = fraction%1 if self.closed else min(1.,max(0.,fraction))
            u = self.param(t)
            point = self.fn.getPointAtParam(u)
            direction = self.fn.tangent(u).normal()
            previous, base = self.frames[int(t*self.samples)]
            rotation = base * previous.rotateTo(direction)
            if self.closed:
                rotation = rotation * om.MQuaternion(self.twist*t,direction)
            else:
                point += direction*((fraction-t)*self.length)
            self.cache[key] = point, rotation
        return self.cache[key]


def section_faces(mesh, offsets, length, cuts, open_rims=None):
    """Split simple two-ring primitives longitudinally so even one section bends."""
    counts, ids = mesh.getVertices()
    faces = []
    index = 0
    for size in counts:
        faces.append(list(ids[index:index+size]))
        index += size
    eps = length*1e-5
    lower = {i for i,(x,_) in enumerate(offsets) if x < eps}
    upper = {i for i,(x,_) in enumerate(offsets) if x > length-eps}
    low_caps, high_caps, sides = [], [], []
    for face in faces:
        if open_rims:
            # A flat shoulder beside an open end is part of the profile.
            sides.append(face)
        elif lower.issuperset(face):
            low_caps.append(face)
        elif upper.issuperset(face):
            high_caps.append(face)
        else:
            sides.append(face)
    if cuts>1 and len(lower)+len(upper)==len(offsets):
        edges = {}
        strips = []
        for face in sides:
            if len(face)!=4:
                return sides,low_caps,high_caps
            k = next((j for j in range(4) if face[j] in lower and face[(j+1)%4] in lower),None)
            if k is None:
                return sides,low_caps,high_caps
            a,b,c,d = face[k:]+face[:k]
            if c not in upper or d not in upper:
                return sides,low_caps,high_caps
            for lo,hi in ((a,d),(b,c)):
                if (lo,hi) not in edges:
                    row = [lo]
                    for j in range(1,cuts):
                        t = j/cuts
                        row.append(len(offsets))
                        offsets.append((t*length,offsets[lo][1]*(1-t)+offsets[hi][1]*t))
                    edges[lo,hi] = row+[hi]
            left,right = edges[a,d],edges[b,c]
            strips.extend([left[j],right[j],right[j+1],left[j+1]] for j in range(cuts))
        sides = strips
    return sides,low_caps,high_caps


def seam_pairs(sides, offsets, length, open_rims=None):
    # Match only exposed end loops. Cap centres must never become loose vertices.
    used = open_rims or {i for face in sides for i in face}
    lower = {i for i in used if offsets[i][0]<length*1e-5}
    upper = {i for i in used if offsets[i][0]>length*(1-1e-5)}
    error = 'Для сшивания нужны одинаковые торцы. Проверьте продольную ось и форму сечения.'
    if len(lower)!=len(upper) or len(lower)<3:
        raise ValueError(error)
    pairs = {}
    for hi in sorted(upper):
        lo = min(lower,key=lambda i:(offsets[i][1]-offsets[hi][1]).length())
        if (offsets[lo][1]-offsets[hi][1]).length()>length*RIM_TOLERANCE:
            raise ValueError(error)
        lower.remove(lo)
        pairs[hi] = lo
    def rim(group):
        return {(a,b) for f in sides for a,b in zip(f,f[1:]+f[:1]) if a in group and b in group}
    bottom = rim(set(pairs.values()))
    if not bottom or bottom != {(pairs[b],pairs[a]) for a,b in rim(upper)}:
        raise ValueError(error)
    return pairs


def bent_parts(mesh, track, forward, count, stitched):
    points = mesh.getPoints(WORLD)
    center = om.MBoundingBox()
    for pt in points:
        center.expand(pt)
    relative = [pt-center.center for pt in points]
    low = min(v*forward for v in relative)
    length = max(v*forward for v in relative)-low
    if length < 1e-7:
        raise ValueError('У меша нет длины по выбранной оси.')
    offsets = [(v*forward-low,v-forward*(v*forward)) for v in relative]
    if stitched:
        eps = length*RIM_TOLERANCE
        offsets = [(0. if x<eps else length if x>length-eps else x, offset)
                   for x,offset in offsets]
    cuts = max(1,math.ceil((32 if track.closed else 16)/count))
    rims = set()
    if stitched:
        edges = om.MItMeshEdge(mesh.object())
        while not edges.isDone():
            if edges.onBoundary():
                rims.update((edges.vertexId(0),edges.vertexId(1)))
            edges.next()
        if any(offsets[i][0] not in (0.,length) for i in rims):
            raise ValueError('Открытые края должны совпадать с торцами по выбранной оси.')
    sides, bottom, top = section_faces(mesh,offsets,length,cuts,rims)
    pairs = seam_pairs(sides,offsets,length,rims) if stitched else {}
    vertices,counts,indices,lookup = [],[],[],{}
    for section in range(count):
        faces = sides[:]
        if not stitched or (section==0 and not track.closed):
            faces += bottom
        if not stitched or (section==count-1 and not track.closed):
            faces += top
        for face in faces:
            counts.append(len(face))
            for i in face:
                key = section,i
                if i in pairs and (track.closed or section+1<count):
                    key = (section+1)%count,pairs[i]
                if key not in lookup:
                    x,offset = offsets[i]
                    if stitched:
                        fraction = (section+x/length)/count
                    else:
                        t = section/(count if track.closed else count-1) if count>1 else .5
                        fraction = t+(x-length*.5)/track.length
                    point,rotation = track.at(fraction)
                    lookup[key] = len(vertices)
                    vertices.append(point+offset.rotateBy(rotation))
                indices.append(lookup[key])
        if not stitched:
            yield vertices,counts,indices
            vertices,counts,indices,lookup = [],[],[],{}
    if stitched:
        yield vertices,counts,indices

class SplineArray(arrays.LinearArray):
    title = 'Клонер по сплайну'

    def controls(self, layout):
        self.pick.setText('Взять меш и кривую')
        self.count.setKeyboardTracking(True)
        self.count.setRange(1,500)
        self.count.setValue(8)
        self.axis = W.QComboBox()
        self.axis.addItems(['X','Y','Z'])
        form = W.QFormLayout()
        form.addRow('Копии',self.count)
        form.addRow('Продольная ось',self.axis)
        layout.addLayout(form)
        self.align = W.QCheckBox('Поворот по касательной')
        self.bend = W.QCheckBox('Изгибать по кривой')
        self.stitch = W.QCheckBox('Сшить в одну трубку')
        self.auto = W.QCheckBox('Автозаполнение по длине')
        for field in (self.align,self.bend,self.stitch,self.auto):
            layout.addWidget(field)
        self.auto.setChecked(True)
        self.stitch.toggled.connect(self.sync)
        self.bend.toggled.connect(self.sync)
        self.auto.toggled.connect(self.sync)
        self.sync()
        self.mesh = self.curve = None
        self.preview_mode = None

    def sync(self):
        tube = self.stitch.isChecked()
        if tube:
            self.bend.setChecked(True)
        if self.bend.isChecked():
            self.align.setChecked(True)
        self.bend.setEnabled(not tube)
        self.align.setEnabled(not self.bend.isChecked())
        self.auto.setEnabled(tube)
        self.count.setEnabled(not (tube and self.auto.isChecked()))

    def update_total(self):
        self.total.setText('Секций   %d' % self.count.value() if self.stitch.isChecked()
                           else 'Копий   %d' % self.count.value())

    def begin(self):
        try:
            mesh,curve = self.inputs()
            source = om.MDagPath(mesh)
            source.pop()
            if cmds.listRelatives(source.fullPathName(),children=True,type='transform'):
                raise ValueError('Выберите отдельный меш без дочерних объектов.')
            if self.saved is not None:
                self.detach()
            self.source,self.mesh,self.curve = source,mesh,curve
            self.axis.setCurrentIndex(longitudinal_axis(mesh))
            self.signature = None
            self.timer.start()
            self.update()
        except Exception as exc:
            self.status.setText(str(exc))

    inputs = staticmethod(inputs)

    def path_data(self):
        return tuple(tuple(pt) for pt in om.MFnNurbsCurve(self.curve).cvPositions(WORLD))

    def make_track(self,forward,data):
        return Track(self.curve,forward)

    def rigid(self, track, forward, count):
        pivot = om.MFnTransform(self.source).rotatePivot(WORLD)
        source = self.source.inclusiveMatrix()
        for i in range(count):
            fraction = i/(count if track.closed else count-1) if count>1 else .5
            point,rotation = track.at(fraction)
            if not self.align.isChecked():
                rotation = om.MQuaternion(getattr(track,"axial_rotation",0.),forward)
            matrix = source*rotation.asMatrix()
            delta = point-om.MPoint(om.MVector(pivot).rotateBy(rotation))
            matrix = om.MMatrix(list(matrix)[:12]+[matrix[12]+delta.x,matrix[13]+delta.y,
                                                    matrix[14]+delta.z,1.])
            if i==len(self.copies):
                self.copies.append(arrays.duplicate(self.source,'splinePreview#'))
            path = self.copies[i]
            arrays.place_local(path,matrix*path.exclusiveMatrixInverse())

    def bent(self, mesh, track, forward, count):
        groups = mesh.getConnectedShaders(self.mesh.instanceNumber())[0]
        material = om.MFnDependencyNode(groups[0]).name() if groups else 'initialShadingGroup'
        parts = bent_parts(mesh,track,forward,count,self.stitch.isChecked())
        for i,(points,counts,indices) in enumerate(parts):
            new = i==len(self.copies)
            if new:
                node = cmds.createNode('transform',name='splinePreview#',skipSelect=True)
                self.copies.append(path_for(node))
            path = self.copies[i]
            parent = path.node() if new else om.MFnMeshData().create()
            fn = om.MFnMesh()
            fn.create(points,counts,indices,parent=parent)
            fn.setEdgeSmoothings(list(range(fn.numEdges)),[True]*fn.numEdges)
            fn.cleanupEdgeSmoothing()
            fn.updateSurface()
            if new:
                cmds.sets(node,edit=True,forceElement=material)
            else:
                shape = om.MFnMesh(om.MFnDagNode(path.node()).child(0))
                shape.copyInPlace(parent)
                shape.updateSurface()

    def update(self):
        if self.mesh is None:
            return
        try:
            if not arrays.live(self.mesh) or not arrays.live(self.curve):
                self.timer.stop()
                raise ValueError('Выберите меш и кривую повторно.')
            mesh = om.MFnMesh(self.mesh)
            data = self.path_data()
            world = self.mesh.inclusiveMatrix()
            axis = self.axis.currentIndex()
            options = (self.align.isChecked(),self.bend.isChecked(),self.stitch.isChecked(),
                       self.auto.isChecked())
            automatic = options[2] and options[3]
            signature = (tuple(world),axis,options,None if automatic else self.count.value(),
                         data,mesh.numVertices)
            self.sync_history()
            if signature==self.signature:
                return
            if not self.resume_preview(signature):
                return
            self.signature = signature
            self.apply.setEnabled(False)
            forward = (AXES[axis]*world).normal()
            track = self.make_track(forward,data)
            if automatic:
                proj = [om.MVector(pt)*forward for pt in mesh.getPoints(WORLD)]
                length = max(proj)-min(proj)
                if length<1e-7:
                    raise ValueError('Проверьте продольную ось меша.')
                self.count.setValue(max(3 if track.closed else 1,round(track.length/length)))
            count = self.count.value()
            self.update_total()
            with without_undo():
                selection = om.MGlobal.getActiveSelectionList()
                try:
                    mode = (self.mesh.fullPathName(),self.bend.isChecked())
                    if mode != self.preview_mode or any(not arrays.live(p) for p in self.copies):
                        self.trim(0)
                    self.preview_mode = mode
                    self.trim(1 if self.stitch.isChecked() else count)
                    existing = len(self.copies)
                    if self.bend.isChecked():
                        self.bent(mesh,track,forward,count)
                    else:
                        self.rigid(track,forward,count)
                    for path in self.copies[existing:]:
                        om.MFnDependencyNode(path.node()).setDoNotWrite(True)
                        cmds.setAttr(path.fullPathName()+'.overrideEnabled',True)
                        cmds.setAttr(path.fullPathName()+'.overrideDisplayType',2)
                finally:
                    om.MGlobal.setActiveSelectionList(selection)
            self.status.setText(self.source.partialPathName()+'   •   '+self.curve.partialPathName())
            self.apply.setEnabled(True)
        except Exception as exc:
            self.reveal()
            with without_undo():
                self.trim(0)
            self.apply.setEnabled(False)
            self.status.setText(str(exc))

    def finish(self):
        self.update()
        if not self.apply.isEnabled():
            return
        label = 'Spline Duplicator'
        name = 'splineTube#' if self.stitch.isChecked() else 'splineCopy#'
        nodes = []
        cmds.undoInfo(openChunk=True,chunkName=label)
        try:
            for preview in self.copies:
                path = arrays.duplicate(preview,name)
                nodes.append(path.fullPathName())
                om.MFnDependencyNode(path.node()).setDoNotWrite(False)
                cmds.setAttr(nodes[-1]+'.overrideDisplayType',0)
                cmds.setAttr(nodes[-1]+'.overrideEnabled',False)
                if self.bend.isChecked():
                    cmds.xform(nodes[-1],centerPivots=True)
            self.replace_result()
            cmds.select(nodes,replace=True)
        except Exception as exc:
            cmds.undoInfo(closeChunk=True)
            if nodes and cmds.undoInfo(q=True,undoName=True)==label:
                cmds.undo()
            self.status.setText(str(exc))
            return
        cmds.undoInfo(closeChunk=True)
        self.committed(nodes)


def edge_order(mesh, edges):
    links = {}
    for edge in sorted(edges):
        a,b = mesh.getEdgeVertices(edge)
        links.setdefault(a,[]).append(b)
        links.setdefault(b,[]).append(a)
    if not links or any(len(v)>2 for v in links.values()):
        raise ValueError('Выберите цепочку рёбер без развилок.')
    ends = [i for i in links if len(links[i])==1]
    order = [min(ends or links)]
    while len(order)<=len(edges):
        options = [v for v in links[order[-1]] if len(order)==1 or v!=order[-2]]
        if not options:
            break
        order.append(options[0])
        if order[-1]==order[0]:
            break
    if len(order)!=len(edges)+1:
        raise ValueError('Выберите одну непрерывную цепочку или кольцо.')
    return order


class EdgeTrack:
    def __init__(self,stations,closed,forward,up,twist=0.,offset=0.):
        self.axial_rotation,self.offset = twist,offset
        self.closed,self.forward = closed,forward
        self.up = (up-forward*(forward*up)).normal()
        self.points = [om.MPoint(*p) for p,n in stations]
        self.normals = [om.MVector(*n) for p,n in stations]
        self.distances = [0.]
        directions = []
        for a,b in zip(self.points,self.points[1:]):
            delta = b-a
            if delta.length()<1e-8:
                raise ValueError('В цепочке есть ребро нулевой длины.')
            self.distances.append(self.distances[-1]+delta.length())
            directions.append(delta.normal())
        self.length = self.distances[-1]
        self.tangents = []
        for i in range(len(self.points)):
            left = directions[i-1] if i or closed else directions[0]
            right = directions[i%len(directions)] if closed else directions[min(i,len(directions)-1)]
            self.tangents.append((left+right).normal())

    def at(self,fraction):
        from bisect import bisect_right
        d = (fraction%1 if self.closed else fraction)*self.length
        i = max(0,min(len(self.points)-2,bisect_right(self.distances,d)-1))
        t = (d-self.distances[i])/(self.distances[i+1]-self.distances[i])
        point = self.points[i]+(self.points[i+1]-self.points[i])*t
        t = max(0.,min(1.,t))
        normal = (self.normals[i]*(1-t)+self.normals[i+1]*t).normal()
        tangent = self.tangents[i]*(1-t)+self.tangents[i+1]*t
        tangent = (tangent-normal*(normal*tangent)).normal()
        if min(tangent.length(),normal.length(),self.up.length())<.5:
            raise ValueError('Проверьте нормали и направление цепочки.')
        rotation = self.forward.rotateTo(tangent)
        up = self.up.rotateBy(rotation)
        roll = math.atan2(tangent*(up^normal),up*normal)
        return point+normal*self.offset,rotation*om.MQuaternion(roll+self.axial_rotation,tangent)


class EdgeArray(SplineArray):
    title = 'Клонер по рёбрам'

    def controls(self,layout):
        super().controls(layout)
        self.pick.setText('Взять объект или рёбра')
        self.align.setText('По касательной и нормали')
        self.align.setChecked(True)
        self.bend.setText('Изгибать вдоль рёбер')
        self.pending_mesh = self.pending_path = None
        self.reverse = W.QCheckBox('Обратное направление')
        layout.addWidget(self.reverse)
        self.up = W.QComboBox()
        self.up.addItems(['Авто','X','Y','Z','−X','−Y','−Z'])
        row = W.QFormLayout()
        row.addRow('Ось по нормали',self.up)
        self.twist = W.QDoubleSpinBox()
        self.twist.setRange(-360.,360.)
        self.twist.setSuffix('°')
        self.twist.setSingleStep(5.)
        self.twist.setToolTip('Поворот вокруг продольной оси каждой копии')
        row.addRow('Поворот',self.twist)
        self.offset = W.QDoubleSpinBox()
        self.offset.setDecimals(5)
        self.offset.setRange(-1e6,1e6)
        self.offset.setSingleStep(.01)
        self.offset.setSuffix(' '+cmds.currentUnit(q=True,linear=True))
        self.offset.setToolTip('Смещение вдоль нормали поверхности. Отрицательные значения смещают внутрь.')
        row.addRow('Отступ',self.offset)
        layout.addLayout(row)

    def inputs(self):
        selection = om.MGlobal.getActiveSelectionList()
        objects,targets = set(),{}
        for i in range(selection.length()):
            path,component = selection.getComponent(i)
            name = path.fullPathName()
            if component.isNull():
                shapes = cmds.listRelatives(name,shapes=True,noIntermediate=True,fullPath=True) or [name]
                objects.update(s for s in shapes if cmds.nodeType(s)=='mesh')
            elif component.hasFn(om.MFn.kMeshEdgeComponent):
                targets.setdefault(name,set()).update(om.MFnSingleIndexedComponent(component).getElements())
            else:
                raise ValueError('Выберите рёбра в режиме Edge.')
        if len(objects)>1 or len(targets)>1 or not (objects or targets):
            raise ValueError('Выберите один объект и цепочку рёбер вместе или по очереди.')
        if objects:
            self.pending_mesh = path_for(objects.pop())
        if targets:
            name,edges = targets.popitem()
            path = path_for(name)
            order = edge_order(om.MFnMesh(path),edges)
            self.pending_path = path,order
        if not arrays.live(self.pending_mesh):
            raise ValueError('Рёбра приняты. Теперь выберите объект и нажмите кнопку.')
        if not self.pending_path or not arrays.live(self.pending_path[0]):
            raise ValueError('Объект принят. Теперь выделите рёбра и нажмите кнопку.')
        path,self.order = self.pending_path
        return self.pending_mesh,path

    def path_data(self):
        mesh = om.MFnMesh(self.curve)
        order = self.order[::-1] if self.reverse.isChecked() else self.order
        stations = tuple((tuple(mesh.getPoint(i,WORLD)),tuple(mesh.getVertexNormal(i,True,WORLD)))
                         for i in order)
        return stations,self.up.currentIndex(),math.radians(self.twist.value()),internal_distance(self.offset.value())

    def make_track(self,forward,data):
        stations,index,twist,offset = data
        axis = self.axis.currentIndex()
        up = (index-1)%3 if index else (2 if axis==1 else 1)
        if axis==up and self.align.isChecked():
            raise ValueError('Выберите разные продольную ось и ось по нормали.')
        if axis==up:
            up = (axis+1)%3
        vector = AXES[up]*self.mesh.inclusiveMatrix()
        return EdgeTrack(stations,self.order[0]==self.order[-1],forward,-vector if index>3 else vector,twist,offset)
