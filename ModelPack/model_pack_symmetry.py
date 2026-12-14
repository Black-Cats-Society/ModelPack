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


def _opposite_pair(side, other, error, seam):
    if side * other >= 0:
        return False
    # A vertex in the seam band can still have a real counterpart. Only
    # accept it if both reflected points are closer to each other's original
    # than to their own original. This also protects a slightly noisy seam.
    nearest = min(abs(side), abs(other))
    return nearest > seam or error < 2.0 * nearest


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
        q = p*transform
        x,y,z = cell(q)
        for dx,dy,dz in itertools.product((-1,0,1), repeat=3):
            for j in cells.get((x+dx,y+dy,z+dz), ()):
                distance = q.distanceTo(points[j])
                if distance <= radius and _opposite_pair(
                        side, (om.MVector(points[j])-center)*normal, distance, seam):
                    candidates.append((distance,i,j))
    used, pairs = set(), {}
    for _,i,j in sorted(candidates):
        if i not in used and j not in pairs:
            pairs[j] = i
            used.add(i)
    return pairs, locked - used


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


class RetopPairs:
    """Freeze the LP coordinates and the symmetry frame for one gesture."""
    def __init__(self, guide, points, allowed):
        self.points = points
        self.allowed = allowed
        axis = guide.options.bg_axis.checkedId()
        self.normal = basis(guide.pose)[axis].normal()
        self.center = origin(guide.pose)
        self.matrix = reflection(guide.pose, axis)
        self.radius = max(guide.options.tolerance.value(), 1e-7)
        self.seam = cmds.symmetricModelling(q=True, seamTolerance=True) if guide.options.lock.isChecked() else -1
        self.cells = {}
        self.partners = {}
        for i,p in enumerate(points):
            if allowed is None or i in allowed:
                self.cells.setdefault(self.cell(p), []).append(i)

    def cell(self, p):
        return tuple(math.floor(p[i]/self.radius) for i in range(3))

    def partner(self, index):
        if index in self.partners:
            return self.partners[index]
        import itertools
        p = self.points[index]
        side = (om.MVector(p)-self.center)*self.normal
        q = p*self.matrix
        x,y,z = self.cell(q)
        best = None
        for dx,dy,dz in itertools.product((-1,0,1), repeat=3):
            for j in self.cells.get((x+dx,y+dy,z+dz), ()):
                if j in self.partners:
                    continue
                other = self.points[j]
                distance = q.distanceTo(other)
                if distance > self.radius or (best and distance >= best[0]):
                    continue
                offset = (om.MVector(other)-self.center)*self.normal
                if _opposite_pair(side, offset, distance, self.seam):
                    best = distance,j
        result = best[1] if best else (index if abs(side) <= self.seam else None)
        self.partners[index] = result
        if result is not None:
            self.partners[result] = index
        return result

    def expand(self, positions, project=None):
        # Keep the brush's raw samples separate from the mirrored preview.
        # When a wide stamp covers both sides use the stronger sample only.
        out = {}
        for i,p in positions.items():
            if i in out or (self.allowed is not None and i not in self.allowed):
                continue
            j = self.partner(i)
            delta = p-self.points[i]
            if j == i:
                out[i] = p-self.normal*(delta*self.normal)
                continue
            if j in positions and (positions[j]-self.points[j]).length() > delta.length():
                i,j = j,i
                p = positions[i]
                delta = p-self.points[i]
            out[i] = p
            if j is not None:
                mirrored = self.points[j]+delta*self.matrix
                if project is not None:
                    mirrored = project(j,mirrored)
                if mirrored is not None:
                    out[j] = mirrored
        return out
