"""Selection-driven, undoable Boolean tool for the Model Pack viewport."""
from collections import defaultdict
from pathlib import Path

from maya import cmds
from maya.api import OpenMaya as om
import numpy as np

import model_pack_boolean_geometry as geometry


COMMAND = "modelPackBoolean"


def run(operation):
    try:
        if not hasattr(cmds, COMMAND):
            cmds.loadPlugin(str(Path(__file__).with_name("model_pack_boolean_plugin.py")), quiet=True)
        name = getattr(cmds, COMMAND)(operation)
    except (ValueError, RuntimeError) as error:
        cmds.warning("Model Pack Boolean: " + str(error))
        return None
    from model_pack_repeat import remember
    remember(f"Boolean {operation.title()}", run, operation)
    if not cmds.about(batch=True):
        cmds.inViewMessage(amg=f"<hl>Boolean {operation.title()}</hl> · Ctrl+Z",
                           pos="midCenterTop", fade=True)
    return name[0] if isinstance(name, list) else name


def selected_shapes(selection):
    shapes = []
    for item in selection:
        try:
            path, component = item
        except (TypeError, ValueError) as error:
            raise ValueError("Выделите полигональные объекты в Object Mode.") from error
        if not component.isNull():
            raise ValueError("Выделите объекты целиком.")
        if path.node().hasFn(om.MFn.kMesh):
            path = om.MDagPath(path)
            if om.MFnDagNode(path).isIntermediateObject:
                raise ValueError("Выделите видимую полигональную форму.")
            parent = om.MDagPath(path)
            parent.pop()
        elif path.node().hasFn(om.MFn.kTransform):
            parent = path
            candidates = []
            for index in range(path.childCount()):
                child = path.child(index)
                if child.hasFn(om.MFn.kMesh) and not om.MFnDagNode(child).isIntermediateObject:
                    candidates.append(child)
            if len(candidates) != 1:
                raise ValueError("Каждый объект должен содержать один полигональный меш.")
            path = om.MDagPath(parent)
            path.push(candidates[0])
        else:
            raise ValueError("Выделите полигональные объекты.")
        key = path.fullPathName()
        if any(item.fullPathName() == key for item, _ in shapes):
            continue
        visibility = om.MFnDependencyNode(path.node()).findPlug("visibility", False)
        if path.isInstanced() or visibility.isLocked or visibility.isDestination:
            raise ValueError(f"У объекта {parent.partialPathName()} нельзя переключить видимость.")
        shapes.append((path, visibility))
    if len(shapes) < 2:
        raise ValueError("Выделите базу первой, затем один или несколько резаков.")
    return shapes


def split_sources(selected):
    """Names to delete, and visibility plugs of sources Maya refuses to delete."""
    doomed, hidden = [], []
    # Children first: a base that only holds a selected cutter goes away as well.
    for path, visibility in sorted(selected, key=lambda item: item[0].length(), reverse=True):
        shape = path.fullPathName()
        parent = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
        if any(cmds.referenceQuery(node, isNodeReferenced=True) or cmds.lockNode(node, q=True, lock=True)[0]
               for node in (shape, parent)):
            hidden.append(visibility)
            continue
        children = cmds.listRelatives(parent, children=True, fullPath=True)
        history = [node for node in children if cmds.getAttr(node + ".intermediateObject")]
        kept = [node for node in children if node not in (shape, *history, *doomed)]
        if not kept:
            doomed.append(parent)
        elif cmds.ls(kept, shapes=True):
            doomed.append(shape)
        else:
            doomed += [shape, *history]
    return doomed, hidden


class Operand:
    def __init__(self, dag):
        self.fn = fn = om.MFnMesh(dag)
        xyz = np.array([(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kWorld)])
        counts, flat = fn.getVertices()
        faces, offset = [], 0
        for count in counts:
            faces.append(tuple(flat[offset:offset + count]))
            offset += count
        triangle_counts, triangle_vertices = fn.getTriangles()
        triangles, offset = [], 0
        for count in triangle_counts:
            triangles.append([tuple(triangle_vertices[i:i+3])
                              for i in range(offset, offset + 3 * count, 3)])
            offset += 3 * count
        self.mesh = geometry.Mesh(dag.partialPathName(), xyz, faces, triangles)
        self.shaders, self.shader_ids = fn.getConnectedShaders(dag.instanceNumber())
        self.hard_edges = {
            geometry.edge_key(*fn.getEdgeVertices(i))
            for i in range(fn.numEdges) if not fn.isEdgeSmooth(i)
        }
        self.uv_sets = set(fn.getUVSetNames())
        self._uv_data = {}
        self._normals = {}
        self.locked = [fn.isNormalLocked(i) for i in range(fn.numNormals)]

    def has_locked_normals(self, face):
        return any(self.locked) and any(self.locked[i] for i in self.fn.getFaceNormalIds(face))

    def face_normals(self, face):
        if face not in self._normals:
            vertices = self.mesh.faces[face]
            values = self.fn.getFaceVertexNormals(face, om.MSpace.kWorld)
            self._normals[face] = {v: (n.x, n.y, n.z) for v, n in zip(vertices, values)}
        return self._normals[face]

    def shader(self, face):
        index = self.shader_ids[face] if face < len(self.shader_ids) else -1
        return om.MFnDependencyNode(self.shaders[index]).name() if index >= 0 else "initialShadingGroup"

    def uv_data(self, uv_set):
        if uv_set not in self._uv_data:
            u, v = self.fn.getUVs(uv_set)
            counts, ids = self.fn.getAssignedUVs(uv_set)
            offset, data = 0, {}
            for face, count in enumerate(counts):
                corners = self.mesh.faces[face]
                if count == len(corners):
                    data[face] = {corner: (u[index], v[index])
                                  for corner, index in zip(corners, ids[offset:offset+count])}
                offset += count
            self._uv_data[uv_set] = data
        return self._uv_data[uv_set]


def weights_at(points, position):
    a, b, c = points
    v, w, q = b - a, c - a, position - a
    vv, vw, ww = v @ v, v @ w, w @ w
    determinant = vv * ww - vw * vw
    if determinant <= 0:
        return None
    s, t = ((ww * (v @ q) - vw * (w @ q)) / determinant,
            (vv * (w @ q) - vw * (v @ q)) / determinant)
    weights = np.array((1 - s - t, s, t))
    error = np.linalg.norm(weights @ points - position)
    error += max(0, -min(weights)) * np.sqrt(max(vv, ww))
    return error, weights


def sample_face(mesh, face, positions, values, *, clamp=False):
    if not values:
        return []
    pieces = [(mesh.points[list(triangle)], np.array([values[i] for i in triangle]))
              for triangle in mesh.triangles[face]]
    output = []
    for p in positions:
        best_error = float("inf")
        best_value = None
        for triangle, tex in pieces:
            candidate = weights_at(triangle, p)
            if candidate is not None and candidate[0] < best_error:
                best_error, weights = candidate
                if clamp:
                    weights = np.maximum(weights, 0)
                    weights /= weights.sum()
                best_value = weights @ tex
        if best_value is None:
            return []
        output.append(best_value)
    return output


def uv_payloads(result, operands):
    payloads = {}
    for uv_set in sorted(set().union(*(operand.uv_sets for operand in operands))):
        counts, indices, uv_ids, u, v = [], [], {}, [], []
        for face, (owner, original) in zip(result.mesh.faces, result.sources):
            operand = operands[owner]
            values = (sample_face(operand.mesh, original, result.mesh.points[list(face)],
                                  operand.uv_data(uv_set).get(original))
                      if uv_set in operand.uv_sets else [])
            counts.append(len(values))
            for vertex, (x, y) in zip(face, values):
                key = (owner, vertex, round(float(x), 7), round(float(y), 7))
                index = uv_ids.get(key)
                if index is None:
                    index = uv_ids[key] = len(u)
                    u.append(float(x))
                    v.append(float(y))
                indices.append(index)
        if indices:
            payloads[uv_set] = (counts, indices, u, v)
    return payloads


def normal_payload(result, operands):
    payload = []
    for face, (owner, original) in zip(result.mesh.faces, result.sources):
        operand = operands[owner]
        if not operand.has_locked_normals(original):
            # Maya locks every normal it is given: leave automatic sources automatic.
            payload.append(None)
            continue
        source = operand.mesh.faces[original]
        normals = operand.face_normals(original)
        face_normal = geometry.polygon_normal(result.mesh.points, face)
        fallback = om.MVector(*face_normal).normal()
        # The cavity reverses the cutter's winding, and needs the opposite normals.
        orientation = geometry.polygon_normal(operand.mesh.points, source) @ face_normal
        sign = 1 if orientation >= 0 else -1
        samples = sample_face(operand.mesh, original, result.mesh.points[list(face)], normals, clamp=True)
        payload.append([om.MVector(*(sample * sign)).normal()
                        if np.isfinite(sample).all() and np.linalg.norm(sample) > 1e-10 else fallback
                        for sample in samples] if samples else [fallback] * len(face))
    return payload


def assign_normals(fn, result, payload):
    authored = [(face_id, face, values) for face_id, (face, values)
                in enumerate(zip(result.mesh.faces, payload)) if values is not None]
    if not authored:
        return
    faces = [face_id for face_id, face, _ in authored for _ in face]
    vertices = [vertex for _, face, _ in authored for vertex in face]
    normals = [normal for _, _, values in authored for normal in values]
    # A partial write can change the normal IDs shared by other corners in Maya.
    fn.unlockFaceVertexNormals(faces, vertices)
    fn.setFaceVertexNormals(normals, faces, vertices, om.MSpace.kObject)
    # Evaluate the new normal IDs before Maya freezes them.
    fn.getNormals(om.MSpace.kObject)
    fn.lockFaceVertexNormals(faces, vertices)


def edge_on_segment(points, start, end):
    delta = end - start
    length = np.linalg.norm(delta)
    if not length:
        return False
    relative = points - start
    param = relative @ (delta / length)
    eps = length * 1e-7
    return (np.max(np.linalg.norm(np.cross(relative, delta / length), axis=1)) <= eps
            and np.min(param) >= -eps and np.max(param) <= length + eps)


def set_smoothing(fn, result, operands):
    by_edge = geometry.incidence(result.mesh.faces)
    hardened = []
    for i in range(fn.numEdges):
        key = geometry.edge_key(*fn.getEdgeVertices(i))
        connected = by_edge[key]
        if len(connected) != 2:
            continue
        (owner, fa), (other_owner, fb) = [result.sources[item[2]] for item in connected]
        if owner != other_owner:
            hardened.append(i)
        elif fa != fb:
            operand = operands[owner]
            first = {geometry.edge_key(*pair) for pair in geometry.edges(operand.mesh.faces[fa])}
            second = {geometry.edge_key(*pair) for pair in geometry.edges(operand.mesh.faces[fb])}
            if any(edge_on_segment(result.mesh.points[list(key)], *operand.mesh.points[list(edge)])
                   for edge in first & second & operand.hard_edges):
                hardened.append(i)
    if hardened:
        fn.setEdgeSmoothings(hardened, [False] * len(hardened))
        fn.cleanupEdgeSmoothing()


def mesh_data(result, operands, pivot):
    data = om.MFnMeshData().create()
    offset = np.array([pivot.x, pivot.y, pivot.z])
    coords = [om.MPoint(*point) for point in result.mesh.points - offset]
    counts = [len(face) for face in result.mesh.faces]
    vertices = [i for face in result.mesh.faces for i in face]
    fn = om.MFnMesh()
    fn.create(coords, counts, vertices, parent=data)
    if fn.numVertices != len(coords) or fn.numPolygons != len(counts):
        raise ValueError("Maya изменила топологию результата при записи сетки.")
    set_smoothing(fn, result, operands)
    return data


class BooleanCommand(om.MPxCommand):
    def isUndoable(self):
        return True

    def doIt(self, args):
        if len(args) != 1 or args.asString(0) not in ("union", "difference"):
            raise ValueError("Use modelPackBoolean union or difference.")
        operation = args.asString(0)
        self.selection = om.MGlobal.getActiveSelectionList()
        ordered = om.MGlobal.getActiveSelectionList(True)
        iterator = om.MItSelectionList(ordered)
        selection = []
        while not iterator.isDone():
            try:
                selection.append(iterator.getComponent())
            except RuntimeError as error:
                raise ValueError("Выделите полигональные объекты.") from error
            iterator.next()
        selected = selected_shapes(selection)
        operands = [Operand(path) for path, _ in selected]
        result = geometry.boolean(operation, [operand.mesh for operand in operands], cap_open_base=True)
        if not result.mesh.faces:
            raise ValueError("Пустой результат. Выделение и объекты сохранены.")
        parent = om.MDagPath(selected[0][0])
        parent.pop()
        pivot = om.MFnTransform(parent).rotatePivot(om.MSpace.kWorld)
        data = mesh_data(result, operands, pivot)
        uv_sets = uv_payloads(result, operands)
        normals = normal_payload(result, operands)
        self.groups = defaultdict(list)
        for face, (owner, original) in enumerate(result.sources):
            self.groups[operands[owner].shader(original)].append(face)
        self.num_faces = len(result.mesh.faces)

        dag = om.MDagModifier()
        self.transform = dag.createNode("transform")
        short_name = parent.partialPathName().rsplit("|", 1)[-1].rsplit(":", 1)[-1]
        dag.renameNode(self.transform, f"{short_name}_{operation}#")
        doomed, hidden = split_sources(selected)
        self.sources = om.MDGModifier()
        for visibility in hidden:
            self.sources.newPlugValueBool(visibility, False)
        if doomed:
            self.sources.commandToExecute("delete " + " ".join(f'"{name}"' for name in doomed))
        self.remove = None
        dag.doIt()
        try:
            om.MFnTransform(self.transform).setTranslation(om.MVector(pivot), om.MSpace.kTransform)
            shape = om.MFnMesh().copy(data, self.transform)
            path = om.MDagPath.getAPathTo(shape)
            fn = om.MFnMesh(path)
            for uv_set, (counts, indices, u, v) in uv_sets.items():
                if uv_set not in fn.getUVSetNames():
                    fn.createUVSet(uv_set)
                fn.setUVs(u, v, uvSet=uv_set)
                fn.assignUVs(counts, indices, uvSet=uv_set)
            assign_normals(fn, result, normals)
            self.assign_shaders(path)
        except Exception:
            self.delete_output()
            raise
        self.show_output()

    def assign_shaders(self, path):
        for shader, faces in self.groups.items():
            shading_group = om.MSelectionList().add(shader).getDependNode(0)
            fn = om.MFnSet(shading_group)
            if len(faces) == self.num_faces:
                fn.addMember((path, om.MObject.kNullObj))
            else:
                components = om.MFnSingleIndexedComponent()
                component = components.create(om.MFn.kMeshPolygonComponent)
                components.addElements(faces)
                fn.addMember((path, component))

    def show_output(self):
        try:
            self.sources.doIt()
            output = om.MDagPath.getAPathTo(self.transform)
            om.MGlobal.setActiveSelectionList(om.MSelectionList().add(output))
            self.setResult(output.fullPathName())
        except Exception:
            try:
                self.sources.undoIt()
            finally:
                self.delete_output()
                om.MGlobal.setActiveSelectionList(self.selection)
            raise

    def delete_output(self):
        if self.remove is None:
            self.remove = om.MDagModifier()
            self.remove.deleteNode(self.transform)
        self.remove.doIt()

    def redoIt(self):
        self.remove.undoIt()
        self.show_output()

    def undoIt(self):
        self.sources.undoIt()
        self.delete_output()
        om.MGlobal.setActiveSelectionList(self.selection)
