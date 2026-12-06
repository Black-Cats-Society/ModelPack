"""Repeat Last callbacks for Model Pack operations without frozen UI state.

Targets are read from the current selection when Maya replays the command, while
the applied settings are frozen in the Repeat Last entry.
"""
from maya import cmds
from maya.api import OpenMaya as om


def _parent(obj):
    values = cmds.listRelatives(obj, parent=True, fullPath=True) or []
    return values[0] if values else None


def _objects():
    return cmds.ls(selection=True, long=True) or []


def combine():
    selection = _objects()
    if len(selection) < 2:
        raise ValueError('Combine: выделите минимум два объекта.')
    first_name = selection[0].split('|')[-1]
    parent = _parent(selection[0])
    cmds.undoInfo(openChunk=True, chunkName='ModelPack_Combine')
    try:
        combined = cmds.polyUnite(selection, ch=True)[0]
        if parent:
            # Baking can prune the original parent if the inputs were its only children.
            combined = cmds.parent(combined, parent)[0]
        cmds.delete(combined, ch=True)
        combined = cmds.rename(combined, first_name + '_Combined')
        cmds.select(combined, replace=True)
        return combined
    finally:
        cmds.undoInfo(closeChunk=True)


def separate():
    selection = _objects()
    if not selection:
        raise ValueError('Separate: выделите объект.')
    cmds.undoInfo(openChunk=True, chunkName='ModelPack_Separate')
    try:
        final_selection = []
        for obj in selection:
            base_name = obj.split('|')[-1]
            parent = _parent(obj)
            result = cmds.polySeparate(obj, ch=True)
            parts = cmds.ls(result, long=True, type='transform') or []
            if not parts:
                continue
            cmds.delete(parts, ch=True)
            for index, part in enumerate(parts, 1):
                if _parent(part) != parent:
                    part = cmds.parent(part, parent)[0] if parent else cmds.parent(part, world=True)[0]
                name = cmds.rename(part, f'{base_name}_Part{index}')
                final_selection.append(f"{parent or ''}|{name.rsplit('|', 1)[-1]}")
            # Maya reuses the inputs as wrappers. Keep any additional DAG children.
            if cmds.objExists(obj) and not cmds.listRelatives(obj, children=True):
                cmds.delete(obj)
        if final_selection:
            cmds.select(final_selection, replace=True)
        return final_selection
    finally:
        cmds.undoInfo(closeChunk=True)


def _selected_faces():
    faces = cmds.filterExpand(selectionMask=34) or []
    if not faces:
        raise ValueError('Выделите грани.')
    return faces


def extract_faces():
    faces = _selected_faces()
    obj = faces[0].split('.')[0]
    parent = _parent(obj)
    indices = [face.split('[')[1].split(']')[0] for face in faces]
    cmds.undoInfo(openChunk=True, chunkName='ModelPack_ExtractFaces')
    try:
        duplicate = cmds.duplicate(obj, name=obj + '_Extracted')[0]
        cmds.select([duplicate + '.f[' + index + ']' for index in indices], replace=True)
        cmds.InvertSelection()
        cmds.delete()
        cmds.delete(duplicate, ch=True)
        current_parent = _parent(duplicate)
        if parent and current_parent != parent:
            duplicate = cmds.parent(duplicate, parent)[0]
        cmds.select(duplicate, replace=True)
        return duplicate
    finally:
        cmds.undoInfo(closeChunk=True)


def detach_faces():
    faces = _selected_faces()
    obj = faces[0].split('.')[0]
    parent = _parent(obj)
    short_name = obj.split('|')[-1]
    indices = [face.split('[')[1].split(']')[0] for face in faces]
    cmds.undoInfo(openChunk=True, chunkName='ModelPack_DetachFaces')
    try:
        duplicate = cmds.duplicate(obj, name=short_name + '_Detached')[0]
        cmds.select([duplicate + '.f[' + index + ']' for index in indices], replace=True)
        cmds.InvertSelection()
        remove = cmds.filterExpand(selectionMask=34) or []
        if remove:
            cmds.delete(remove)
        cmds.delete(duplicate, ch=True)
        cmds.delete([obj + '.f[' + index + ']' for index in indices])
        cmds.delete(obj, ch=True)
        current_parent = _parent(duplicate)
        if parent and current_parent != parent:
            duplicate = cmds.parent(duplicate, parent)[0]
        cmds.select(duplicate, replace=True)
        return duplicate
    finally:
        cmds.undoInfo(closeChunk=True)


def circulize():
    from model_pack_linear_shift.planar import circulize as apply_circulize
    return apply_circulize()


def harden_edges():
    from model_pack_hard_edges import harden_selected
    return harden_selected()


def select_hard_edges(angle):
    from model_pack_hard_edges import Selection, selected_face_regions, selected_meshes
    return Selection(selected_meshes(), selected_face_regions()).apply(float(angle), configure=True)


def remove_bevels():
    from model_pack_bevel.unbevel import remove_selected
    return remove_selected()


def planar(mode="auto"):
    """Repeat Make Planar for modes that do not depend on a captured reference."""
    from model_pack_linear_shift.planar import make_planar as _make_planar, preserve_contour
    if mode == "contour":
        return preserve_contour()
    if mode == "auto":
        return _make_planar(None)
    raise ValueError("Make Planar: режим с опорой нужно выбрать заново.")


def mirror_cut(axis, space, direction, threshold):
    from model_pack_modifiers import apply_mirrors, freeze_mirror_frame, mirror_cut as create, targets
    nodes = []
    for mesh in targets():
        pivot = tuple(cmds.xform(mesh, query=True, objectSpace=True, rotatePivot=True)) if space else (0.0, 0.0, 0.0)
        nodes.append(create(mesh, int(axis), int(space), int(direction), float(threshold), pivot))
    freeze_mirror_frame(nodes)
    return apply_mirrors(nodes)


def mirror_duplicate(axis, space):
    from model_pack_modifiers import apply_mirrors, mirror_duplicate as create, targets
    nodes = [create(mesh, int(axis), int(space)) for mesh in targets()]
    return apply_mirrors(nodes)


def _ensure_reset_attributes(node):
    if not cmds.objExists(node + '.lengthSegments'):
        cmds.addAttr(node, longName='lengthSegments', attributeType='long', min=0, max=1024, defaultValue=0)
    for name, kind, default, maximum in (
            ('reductionAngle', 'double', 0.0, 180.0),
            ('extraLoops', 'long', 0, 1024),
            ('reduceByAngle', 'bool', True, 1)):
        if not cmds.objExists(node + '.' + name):
            cmds.addAttr(node, longName=name, attributeType=kind, min=0, max=maximum,
                         defaultValue=default, keyable=True)


def reset_tube(sides, reduction_angle, extra_loops, reduce_by_angle, delete_original):
    from model_pack_modifiers import _mesh_fn, reset_delete_original, reset_tube as create, targets
    from model_pack_tube import automatic_seam
    original = om.MGlobal.getActiveSelectionList()
    nodes = []
    try:
        for mesh in targets():
            fn = _mesh_fn(mesh)
            seam = []
            for index in range(original.length()):
                path, component = original.getComponent(index)
                if component.isNull() or component.apiType() != om.MFn.kMeshEdgeComponent:
                    continue
                if path.node().hasFn(om.MFn.kTransform):
                    path.extendToShape()
                if path.fullPathName() == fn.fullPathName():
                    seam.extend(om.MFnSingleIndexedComponent(component).getElements())
            if not seam:
                seam, _method = automatic_seam(mesh)
            node = create(mesh, seam, int(sides))
            _ensure_reset_attributes(node)
            for name, value in (('reductionAngle', float(reduction_angle)),
                                ('extraLoops', int(extra_loops)),
                                ('reduceByAngle', bool(reduce_by_angle))):
                if cmds.getAttr(node + '.' + name) != value:
                    cmds.setAttr(node + '.' + name, value)
            reset_delete_original(node, bool(delete_original))
            nodes.append(node)
        if delete_original:
            from model_pack_modifiers import finish_reset_tubes
            finish_reset_tubes(nodes)
        return nodes
    finally:
        om.MGlobal.setActiveSelectionList(original)
