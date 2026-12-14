"""Symmetric component strokes in an arbitrary rigid world-space frame."""
import math
from maya import cmds
from maya.api import OpenMaya as om
from model_pack_retop_edit import commit, update_points
from model_pack_mirror_plane import basis, origin, reflection


def only_selected(path):
    """Match the bound DAG instance, including component selections."""
    selection = om.MGlobal.getActiveSelectionList()
    if not selection.length() or not path.isValid():
        return False
    transform = om.MDagPath(path)
    transform.pop()
    for i in range(selection.length()):
        try:
            item = selection.getDagPath(i)
            if item != path and item != transform:
                return False
        except (RuntimeError, TypeError):
            return False
    return True


def selected_mesh():
    selection = om.MGlobal.getActiveSelectionList()
    for i in reversed(range(selection.length())):
        try:
            path = selection.getDagPath(i)
            if path.hasFn(om.MFn.kTransform):
                path.extendToShape()
            if path.hasFn(om.MFn.kMesh):
                return path
        except (RuntimeError, TypeError):
            continue


def centered(path, local):
    matrix = path.inclusiveMatrix()
    box = om.MFnDagNode(path).boundingBox
    pose = (om.MTransformationMatrix(matrix).rotation(asQuaternion=True).asMatrix()
            if local else om.MMatrix())
    center = box.center * matrix
    values = list(pose)
    values[12:15] = [center.x, center.y, center.z]
    return om.MMatrix(values)


def component_ids(path):
    selected = (om.MGlobal.getRichSelection().getSelection() if cmds.softSelect(q=True, softSelectEnabled=True)
                else om.MGlobal.getActiveSelectionList())
    ids = set()
    for i in range(selected.length()):
        try:
            target, component = selected.getComponent(i)
        except (RuntimeError, TypeError):
            continue
        if target != path or component.isNull():
            continue
        if component.apiType() not in (om.MFn.kMeshVertComponent, om.MFn.kMeshEdgeComponent,
                                       om.MFn.kMeshPolygonComponent):
            continue
        mesh = om.MFnMesh(path)
        indices = om.MFnSingleIndexedComponent(component).getElements()
        if component.apiType() == om.MFn.kMeshVertComponent:
            ids.update(indices)
        else:
            vertices = (mesh.getEdgeVertices if component.apiType() == om.MFn.kMeshEdgeComponent
                        else mesh.getPolygonVertices)
            for index in indices:
                ids.update(vertices(index))
    return ids


def matches(points, ids, pose, axis, tolerance, seam):
    # Search only cells around reflected source positions. Never match a
    # vertex to a neighbour on the same side of the plane.
    import itertools
    normal = basis(pose)[axis]
    center = origin(pose)
    transform = reflection(pose, axis)
    radius = max(1e-7, tolerance)
    def cell(p):
        return (math.floor(p.x/radius), math.floor(p.y/radius), math.floor(p.z/radius))
    cells = {}
    for i, p in enumerate(points):
        if i not in ids:
            cells.setdefault(cell(p), []).append(i)
    candidates, locked = [], set()
    for i in ids:
        p = points[i]
        side = (om.MVector(p)-center)*normal
        if abs(side) <= seam:
            locked.add(i)
            continue
        q = p*transform
        x,y,z = cell(q)
        for dx,dy,dz in itertools.product((-1,0,1), repeat=3):
            for j in cells.get((x+dx,y+dy,z+dz), ()):
                distance = q.distanceTo(points[j])
                if distance <= radius and (om.MVector(points[j])-center)*normal*side < 0:
                    candidates.append((distance,i,j))
    used, pairs = set(), {}
    for _,i,j in sorted(candidates):
        if i not in used and j not in pairs:
            pairs[j] = i
            used.add(i)
    return pairs, locked


class Stroke:
    def __init__(self, path, ids, pose, axis, tolerance, lock):
        self.path = om.MDagPath(path)
        self.mesh = om.MFnMesh(self.path)
        self.points = self.mesh.getPoints(om.MSpace.kWorld)
        self.normal = basis(pose)[axis]
        self.matrix = reflection(pose, axis)
        seam = cmds.symmetricModelling(q=True, seamTolerance=True) if lock else -1
        self.ids = ids
        self.search = (pose, axis, tolerance, seam)
        self.pairs = None
        self.seam_before = {}
        self.last = {}
        cmds.undoInfo(openChunk=True, chunkName='Symmetry Edit')

    def sample(self, final=False):
        if not self.path.isValid() or self.mesh.numVertices != len(self.points):
            return
        current = self.mesh.getPoints(om.MSpace.kWorld)
        if self.pairs is None:
            if all(current[i].isEquivalent(self.points[i],1e-10) for i in self.ids):
                return
            self.pairs, self.locked = matches(self.points,self.ids,*self.search)
        changed = {}
        for j,i in self.pairs.items():
            delta = current[i]-self.points[i]
            if delta.length()>1e-10 or j in self.last:
                changed[j] = self.points[j]+delta*self.matrix
        for i in self.locked:
            offset = (current[i]-self.points[i])*self.normal
            if abs(offset)>1e-9:
                self.seam_before[i] = om.MPoint(current[i])
            if abs(offset)>1e-10 or i in self.last:
                changed[i] = current[i]-self.normal*offset
        if not changed:
            return
        if final:
            before = {j:om.MPoint(self.points[j] if j in self.pairs else current[j]) for j in changed}
            before.update(self.seam_before)
            # Undo of the native transform restores the selected seam itself.
            update_points(self.path, before)
            if any(not p.isEquivalent(before[j],1e-9) for j,p in changed.items()):
                commit(self.path, before, changed)
        elif any(not p.isEquivalent(current[j],1e-9) for j,p in changed.items()):
            update_points(self.path, changed)
        self.last = changed

    def finish(self):
        try:
            self.sample(final=True)
        finally:
            cmds.undoInfo(closeChunk=True)
