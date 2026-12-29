"""Write UV sets to mesh data without calling node-only APIs on that data."""
import maya.api.OpenMaya as om


def assign_uv_sets(data,sets,current=None):
    """sets maps names to (U values, V values, per-face counts, corner IDs)."""
    if not sets:return data
    out=om.MFnMesh(data)
    if tuple(sets)==tuple(out.getUVSetNames()):
        for name,(us,vs,counts,ids) in sets.items():
            if len(us):
                out.setUVs(us,vs,name)
                out.assignUVs(counts,ids,name)
        return data
    # Maya's createUVSet/renameUVSet require a mesh node. Use an isolated,
    # hidden staging mesh; copy its completed geometry back to detached data.
    # The user's mesh, its UV-set attributes and its history are not edited.
    selection=om.MGlobal.getActiveSelectionList()
    modifier=om.MDagModifier()
    transform=modifier.createNode('transform')
    modifier.renameNode(transform,'_recurveUVBuild#')
    modifier.newPlugValueBool(om.MFnDependencyNode(transform).findPlug('visibility',False),False)
    modifier.doIt()
    try:
        staged=om.MFnMesh();staged.copy(data,transform)
        names=list(sets)
        existing=list(staged.getUVSetNames())
        # The source may contain map1 after a custom first set (UVMap, map1).
        # Rename the empty initial slot to the first source name even when
        # map1 is needed again later, then create the remaining slots in order.
        if len(existing)==1 and existing[0]!=names[0]:
            staged.renameUVSet(existing[0],names[0])
        for name,(us,vs,counts,ids) in sets.items():
            if name not in staged.getUVSetNames():staged.createUVSet(name)
            if len(us):
                staged.setUVs(us,vs,name)
                staged.assignUVs(counts,ids,name)
        if current in sets:staged.setCurrentUVSetName(current)
        result=om.MFnMeshData().create()
        om.MFnMesh().copy(staged.object(),result)
    finally:
        modifier.undoIt()
        om.MGlobal.setActiveSelectionList(selection)
    actual=tuple(om.MFnMesh(result).getUVSetNames())
    if actual!=tuple(sets):
        raise RuntimeError('Recurve could not preserve the UV set names: expected %r, got %r.'%(tuple(sets),actual))
    return result


def collapsed_uvs(fn, name, mapping, faces):
    """Join only UV endpoints of edges that actually collapsed on this shell."""
    parent={}
    def root(i):
        while i in parent:
            i=parent[i]
        return i
    for face in faces:
        vertices=list(fn.getPolygonVertices(face))
        for i,v in enumerate(vertices):
            j=(i+1)%len(vertices)
            if mapping[v]!=mapping[vertices[j]]:continue
            try:
                a,b=(fn.getPolygonUVid(face,k,name) for k in (i,j))
            except RuntimeError:
                continue
            if min(a,b)<0:continue
            a,b=root(a),root(b)
            if a!=b:parent[max(a,b)]=min(a,b)
    return {i:root(i) for i in parent}


def seam_samples(grid, mesh, axis, old, count, name):
    """Place every internal UV cut on a sample, including partially mapped sets."""
    if old==count:return list(range(count+1))
    cuts=[0]
    def coord(x,y):
        return (y,x) if axis else (x,y)
    def split(x):
        for y in range(grid.counts[1-axis]):
            left,right=(grid.cells[coord(i,y)] for i in (x-1,x))
            for j in (y,y+1):
                v=grid.lattice[grid.wrap(*coord(x,j))]
                counts=mesh.uv_sets[name][2]
                def corner(f):
                    if not counts[f]:return -1
                    return mesh.fn.getPolygonUVid(f,grid.polygons[f].index(v),name)
                if corner(left)!=corner(right):return True
        return False
    cuts.extend(i for i in range(1,old) if split(i))
    cuts.append(old)
    if len(cuts)-1>count:
        raise ValueError('ReSegments: increase the segment count to preserve UV seams.')
    result=[0]
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        last=min(count-(len(cuts)-2-i),max(len(result),round(b*count/old)))
        size=last-len(result)+1
        result.extend(a+(b-a)*j/size for j in range(1,size+1))
    return result
