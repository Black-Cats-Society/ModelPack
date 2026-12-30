"""Static mesh library for Model Pack, Maya 2027."""
from pathlib import Path
import math
import re
import tempfile
from contextlib import contextmanager
from functools import wraps
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from maya import cmds as mc
from maya.api import OpenMaya as om
import model_pack_theme

FORMATS = ('.ma',)
IMAGES = ('.png', '.jpg', '.jpeg', '.webp')
OPT = 'mpAssetHubPath'
Qt = C.Qt


def checked(value):
    name = value.strip()
    if (not name or name.endswith('.') or len(name)>100 or
            re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or name.startswith('.') or
            re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)', name.split('.')[0])):
        raise ValueError('Invalid file or folder name')
    return name


def folders(path):
    if not path.is_dir():
        return []
    return sorted((p for p in path.iterdir() if p.is_dir() and not p.name.startswith(('.', '__'))),
                  key=lambda p:p.name.casefold())


def scan(path):
    groups = {}
    for p in path.iterdir():
        ext = p.suffix.lower()
        if ext in FORMATS + IMAGES and p.is_file():
            groups.setdefault(p.stem.rstrip(".").casefold(), {})[ext] = p
    for key in sorted(groups):
        files = groups[key]
        if '.ma' in files and any(e in files and G.QImageReader(str(files[e])).canRead() for e in IMAGES):
            yield files['.ma'].stem.rstrip('.'), files


def paths(group=None):
    selected = [group] if group else mc.ls(sl=True, long=True, objectsOnly=True) or []
    meshes = sorted(set(mc.ls(selected, dag=True, type='mesh', long=True, noIntermediate=True) or [])) if selected else []
    if not meshes:
        raise ValueError('Select a mesh or group in Maya')
    for mesh in meshes:
        s = om.MSelectionList()
        s.add(mesh)
        yield s.getDagPath(0)


ALIGN_KEY = 'mpAssetAlignment'


def support_frame():
    selection = om.MGlobal.getActiveSelectionList()
    normal,center = om.MVector(),om.MVector()
    count = 0
    for i in range(selection.length()):
        dag,comp = selection.getComponent(i)
        if comp.isNull() or comp.apiType()!=om.MFn.kMeshPolygonComponent:
            raise ValueError('Select one or more support faces in Maya')
        mesh = om.MFnMesh(dag)
        faces = om.MItMeshPolygon(dag,comp)
        while not faces.isDone():
            normal += mesh.getPolygonNormal(faces.index(),om.MSpace.kWorld)
            center += om.MVector(faces.center(om.MSpace.kWorld))
            count += 1
            faces.next()
    if not count or normal.length()<1e-6*count:
        raise ValueError('No average direction. Select faces pointing to the same side.')
    return normal.normal().rotateTo(om.MVector(0,-1,0)),center/count


class MeshSnapshot(list):
    pass


def snapshot(mode, scale=1.0, group=None):
    meshes = list(paths(group))
    q,anchor = support_frame() if mode==3 else (om.MQuaternion(),None)
    data = MeshSnapshot()
    data.rotation = q
    box = om.MBoundingBox()
    for dag in meshes:
        fn = om.MFnMesh(dag)
        pts = fn.getPoints(om.MSpace.kWorld)
        if not fn.numPolygons:
            raise ValueError('Empty mesh ' + dag.fullPathName())
        for i,p in enumerate(pts):
            v = om.MVector(p).rotateBy(q) * scale
            pts[i] = om.MPoint(v)
            box.expand(pts[i])
        data.append((dag,pts))
    offset = om.MVector(box.center)
    if mode==0:
        offset = om.MVector()
    elif mode==3:
        offset = anchor.rotateBy(q)*scale
    elif mode==2:
        offset.y = box.min.y
    data.pivot = (0,0,0)
    if mode==0:
        selected = [group] if group else mc.ls(sl=True,long=True,objectsOnly=True) or []
        if len(selected)==1:
            source = selected[0]
            if mc.nodeType(source)=='mesh':
                source = source.rsplit('|',1)[0]
            data.pivot = tuple(x*scale for x in mc.xform(source,q=True,ws=True,rp=True))
        else:
            data.pivot = tuple(box.center[i]*units() for i in range(3))
    data.offset = offset
    for dag,pts in data:
        for i,p in enumerate(pts):
            pts[i] = p-offset
    return data, box


def camera_basis(camera=None):
    import numpy as np
    if camera is None:
        if mc.about(batch=True):
            camera = 'persp'
        else:
            from maya.api import OpenMayaUI as ui
            camera = ui.M3dView.active3dView().getCamera().fullPathName()
    sel = om.MSelectionList()
    sel.add(camera)
    q = om.MTransformationMatrix(sel.getDagPath(0).inclusiveMatrix()).rotation(asQuaternion=True)
    return np.array([tuple(om.MVector(*axis).rotateBy(q))
                     for axis in ((1,0,0),(0,-1,0),(0,0,1))]).T


def apply_alignment(mode,group=None):
    data,_ = snapshot(mode,group=group)
    if not mode:
        return
    roots = set()
    for dag,_ in data:
        path = dag.fullPathName().rsplit('|',1)[0]
        if dag.isInstanced():
            raise ValueError('Make the instance unique first')
        roots.add(group or path)
    transforms = []
    for path in roots:
        if any(path.startswith(other+'|') for other in roots if other!=path):
            continue
        if any(mc.getAttr(path+'.'+attr+axis, settable=True) is False
               for attr in ('translate','rotate') for axis in 'XYZ'):
            raise ValueError('Locked channels '+path)
        matrix = om.MMatrix(mc.xform(path,q=True,ws=True,matrix=True))*data.rotation.asMatrix()
        for i,value in enumerate(data.offset):
            matrix[12+i] -= om.MDistance(value).asUnits(om.MDistance.uiUnit())
        transforms.append((path,list(matrix)))
    with action('Asset Library alignment'):
        for path,matrix in transforms:
            mc.xform(path,zeroTransformPivots=True)
            mc.xform(path,ws=True,matrix=matrix)
            mc.xform(path,ws=True,pivots=(0,0,0),preserve=True)


def preview_geometry(dag):
    fn = om.MFnMesh(dag)
    if mc.getAttr(dag.fullPathName()+'.displaySmoothMesh'):
        smooth = fn.findPlug('outSmoothMesh',False).asMObject()
        if not smooth.isNull():
            fn = om.MFnMesh(smooth)
    matrix = dag.inclusiveMatrix()
    points = [pt*matrix for pt in fn.getPoints(om.MSpace.kObject)]
    normals = [om.MVector(n).transformAsNormal(matrix).normal() for n in fn.getNormals(om.MSpace.kObject)]
    return fn,points,normals


def render(data, size=640):
    import numpy as np
    basis = camera_basis()
    triangles = []
    corner_normals = []
    view = None
    if not mc.about(batch=True):
        from maya.api import OpenMayaUI as ui
        view = ui.M3dView.active3dView()
        projection = view.modelViewMatrix()*view.projectionMatrix()
    # Frame the source as seen in the viewport. Alignment only affects export.
    for dag,_ in data:
        fn,points,normals = preview_geometry(dag)
        indices = np.asarray(fn.getTriangles()[1]).reshape(-1,3)
        xyz = np.array([(v.x,v.y,v.z) for v in points]) @ basis
        if view is not None:
            clip = np.array([tuple(v*projection) for v in points])
            if np.all(clip[:,3]>1e-8):
                xyz[:,:2] = clip[:,:2]/clip[:,3,None]*[view.portWidth(),-view.portHeight()]
        triangles.append(xyz[indices])
        offsets = np.asarray(fn.getTriangleOffsets()[1]).reshape(-1,3)
        ids = np.asarray(fn.getNormalIds()[1])[offsets]
        corner_normals.append((np.array([tuple(n) for n in normals]) @ basis)[ids])
    shading = np.concatenate(corner_normals)
    tri = np.concatenate(triangles)
    lo,hi = tri.min(axis=(0,1)),tri.max(axis=(0,1))
    tri = (tri-(lo+hi)/2)*(size*.87/max(1e-8,*(hi-lo)[:2]))
    tri[:,:,:2] += size/2
    key = np.array([-.38,-.69,.61])
    # Rasterize projected bounding boxes in bounded batches. Depth is tested
    # per sample, so intersecting parts and long triangles occlude correctly.
    depth = np.full(size*size,-np.inf)
    pixels = np.zeros((size*size,4),dtype=np.uint8)
    half = key + [0.,0.,1.]
    half /= np.linalg.norm(half)
    low = np.floor(tri[:,:,:2].min(axis=1)).astype(int).clip(0,size-1)
    high = np.ceil(tri[:,:,:2].max(axis=1)).astype(int).clip(0,size-1)
    widths,heights = (high-low+1).T
    counts = widths*heights
    ends = counts.cumsum()
    first = 0
    while first<len(tri):
        offset = ends[first-1] if first else 0
        stop = max(first+1,int(ends.searchsorted(offset+220000,side='right')))
        ids = np.repeat(np.arange(first,stop),counts[first:stop])
        local = np.arange(len(ids))-(ends[ids]-counts[ids]-offset)
        x = low[ids,0]+local%widths[ids]
        y = low[ids,1]+local//widths[ids]
        a,b,c = tri[ids].transpose(1,2,0)
        u,v = b-a,c-a
        det = u[0]*v[1]-v[0]*u[1]
        valid = np.abs(det)>1e-10
        det[~valid] = 1
        dx,dy = x+.5-a[0],y+.5-a[1]
        f = (dx*v[1]-dy*v[0])/det
        g = (dy*u[0]-dx*u[1])/det
        keep = valid & (f>=-1e-8) & (g>=-1e-8) & (f+g<=1.00000001)
        idx = (x+y*size)[keep]
        z = (a[2]+f*u[2]+g*v[2])[keep]
        np.maximum.at(depth,idx,z)
        front = z==depth[idx]
        selected = ids[keep][front]
        s,t = f[keep][front,None],g[keep][front,None]
        na,nb,nc = shading[selected].transpose(1,0,2)
        normal = na*(1-s-t)+nb*s+nc*t
        normal /= np.maximum(1e-12,np.linalg.norm(normal,axis=1))[:,None]
        diffuse = np.clip((normal*key).sum(axis=1),0,1)
        rim = (1-np.abs(normal[:,2]))**3
        # Glossy key light and a narrower studio reflection on the right.
        gloss = np.clip((normal*half).sum(axis=1),0,1)
        highlight = 34*gloss**18 + 56*gloss**95
        reflection = np.clip(normal[:,0]*.78-normal[:,1]*.16+normal[:,2]*.605,0,1)
        levels = 98+115*diffuse+38*rim+highlight+45*reflection**48
        pixels[idx[front],:3] = np.clip(levels[:,None]+[0,7,19],0,255).astype(np.uint8)
        pixels[idx[front],3] = 255
        first = stop
    return G.QImage(pixels.data,size,size,size*4,G.QImage.Format_RGBA8888).copy()


@contextmanager
def copies(data, neutral, triangulate):
    old = om.MGlobal.getActiveSelectionList()
    root = None
    mc.undoInfo(openChunk=True,chunkName='Asset Library')
    try:
        root = mc.createNode('transform',name='MP_asset#',skipSelect=True)
        for dag,pts in data:
            name = dag.fullPathName().split('|')[-2].split(':')[-1]
            node = mc.createNode('transform',parent=root,name=name,skipSelect=True)
            sel = om.MSelectionList()
            sel.add('|'+root+'|'+node.split('|')[-1])
            parent = sel.getDagPath(0)
            obj = om.MFnMesh().copy(dag.node(),parent.node())
            fn = om.MFnMesh(obj)
            fn.setPoints(pts)
            shape = om.MFnDagNode(obj).fullPathName()
            for attr in ('smoothLevel','displaySmoothMesh'):
                mc.setAttr(shape+'.'+attr,mc.getAttr(dag.fullPathName()+'.'+attr))
            mc.sets(shape,e=True,forceElement='initialShadingGroup')
            if not neutral:
                shaders,ids = om.MFnMesh(dag).getConnectedShaders(dag.instanceNumber())
                for i,shader in enumerate(shaders):
                    sg = om.MFnDependencyNode(shader).name()
                    faces = [f'{shape}.f[{j}]' for j,k in enumerate(ids) if k==i]
                    if faces:
                        mc.sets(shape if len(faces)==len(ids) else faces,e=True,forceElement=sg)
            if triangulate:
                mc.polyTriangulate(shape,ch=False)
        mc.addAttr(root,longName='mpAuthoredPivot',attributeType='bool',defaultValue=True,hidden=True)
        for node in [root]+(mc.listRelatives(root,ad=True,type='transform',f=True) or []):
            mc.xform(node,ws=True,pivots=data.pivot,preserve=True)
        mc.select(root,r=True,hierarchy=True)
        yield
    finally:
        try:
            if root and mc.objExists(root):
                mc.delete(root)
        finally:
            om.MGlobal.setActiveSelectionList(old)
            mc.undoInfo(closeChunk=True)


def save_asset(folder,name,data,image,neutral):
    name = checked(name)
    if any(p.stem.casefold()==name.casefold() for p in folder.iterdir()):
        raise ValueError('Name taken. Choose a new name.')
    with tempfile.TemporaryDirectory(dir=folder,prefix='.mp-') as tmp:
        base = Path(tmp)
        if not image.save(str(base/(name+'.png'))):
            raise IOError('Could not save PNG')
        with copies(data,neutral,False):
            mc.file((base/(name+'.ma')).as_posix(),es=True,force=True,type='mayaAscii',
                    constructionHistory=False,channels=False,constraints=False,expressions=False)
        moved = []
        try:
            for ext in ('.ma','.png'):
                src = base/(name+ext)
                if not src.stat().st_size:
                    raise IOError(src.name)
                dest = folder/src.name
                if dest.exists():
                    raise FileExistsError(dest)
                src.rename(dest)
                moved.append(dest)
        except Exception:
            for dest in moved:
                dest.unlink()
            raise


def guard(fn):
    @wraps(fn)
    def run(self,*args):
        try:
            return fn(self)
        except Exception as e:
            self.status.setText(str(e))
            self.status.setToolTip(str(e))
            mc.warning(str(e))
    return run


def button(layout,text,fn):
    btn = W.QPushButton(text)
    btn.clicked.connect(lambda:fn())
    layout.addWidget(btn)
    return btn


def row(layout):
    line = W.QHBoxLayout()
    layout.addLayout(line)
    return line


@contextmanager
def import_source(file):
    """Strip obsolete scene-wide dependencies only for recognized static MA assets."""
    if file.suffix.lower() != '.ma':
        yield file
        return
    raw = file.read_bytes()
    blocks = re.split(rb'(?m)(?=^(?:createNode |select |connectAttr |relationship |disconnectAttr ))',raw)
    types = set(re.findall(rb'(?m)^createNode (\S+)',raw))
    omitted = set(b'camera lightLinker poseInterpolatorManager shapeEditorManager aiOptions aiAOVFilter aiAOVDriver renderLayerManager renderLayer nodeGraphEditorInfo script displayLayer displayLayerManager'.split())
    known = set(b'transform mesh shadingEngine materialInfo blinn lambert phong groupId transformGeometry polyTweak polyDelEdge polyMergeVert polySoftEdge polySplit polyExtrudeEdge polyNormalPerVertex polyNormal polyExtrudeFace polyMapDel'.split())
    if b'mesh' not in types or types-known-omitted or re.search(rb'(?m)^file\s',raw):
        yield file
        return
    header = re.sub(rb'(?m)^requires (?!maya\s)[^;]+;[ \t]*\r?\n',b'',blocks[0])
    # Static mesh exports have no keys. Keep the scene's time unit.
    header = re.sub(rb'(?m)^(currentUnit [^;]*?) -t [^ ;]+;',rb'\1;',header)
    kept = [header]
    removed = set()
    for block in blocks[1:]:
        if block.startswith(b'createNode '):
            kind = block.split(None,2)[1]
            if kind in omitted or block.startswith(b'createNode transform -s '):
                match = re.search(rb' -n "([^"]+)"',block)
                if match:
                    removed.add(match[1])
                continue
        elif block.startswith((b'select ',b'relationship ')):
            continue
        else:
            refs = re.findall(rb'":?([^".]+)\.',block)
            if removed.intersection(refs):
                continue
        if b'.ai_translator' in block:
            block = re.sub(rb'(?m)^[ \t]*setAttr [^;\n]*"\.ai_translator"[^;]*;',b'',block)
        kept.append(block)
    with tempfile.TemporaryDirectory(prefix='mp_static_') as folder:
        source = Path(folder)/'asset.ma'
        source.write_bytes(b''.join(kept))
        yield source


SCALE_KEY = 'mpAssetUniformScale'
WORLD = om.MSpace.kWorld
UP = om.MVector(0,1,0)


class Targets(list):
    def __init__(self):
        super().__init__()
        self.parents = []


def targets():
    active = om.MGlobal.getActiveSelectionList()
    result = Targets()
    for i in range(active.length()):
        try:
            path,comp = active.getComponent(i)
        except (TypeError,RuntimeError):
            continue
        if comp.isNull() or not path.node().hasFn(om.MFn.kMesh):
            continue
        kind = comp.apiType()
        fn = om.MFnMesh(path)
        for index in om.MFnSingleIndexedComponent(comp).getElements():
            if kind==om.MFn.kMeshPolygonComponent:
                it = om.MItMeshPolygon(path)
                it.setIndex(index)
                center = it.center(WORLD)
                normal = fn.getPolygonNormal(index,WORLD)
            elif kind==om.MFn.kMeshVertComponent:
                center = fn.getPoint(index,WORLD)
                normal = fn.getVertexNormal(index,True,WORLD)
            elif kind==om.MFn.kMeshEdgeComponent:
                it = om.MItMeshEdge(path)
                it.setIndex(index)
                center = it.center(WORLD)
                normal = sum((fn.getPolygonNormal(face,WORLD) for face in it.getConnectedFaces()),om.MVector())
            else:
                raise ValueError('Select faces, vertices or edges')
            if normal.length()<1e-8:
                raise ValueError('Component has no unique normal')
            result.append((om.MVector(center),normal.normal()))
            result.parents.append(path.fullPathName().rsplit('|',2)[0])
    return result


def units():
    return om.MDistance(1,om.MDistance.kCentimeters).asUnits(om.MDistance.uiUnit())


@contextmanager
def action(label):
    mc.undoInfo(openChunk=True,chunkName=label)
    try:
        yield
    finally:
        mc.undoInfo(closeChunk=True)


ASSET_TAG = 'mpLibraryAsset'
PART_TAG = 'mpLibraryPart'


def asset_parts(root):
    children = mc.listRelatives(root,children=True,fullPath=True,type='transform') or []
    if mc.attributeQuery(ASSET_TAG,node=root,exists=True):
        shapes = mc.listRelatives(root,shapes=True,noIntermediate=True,fullPath=True,type='mesh') or []
        return [c for c in shapes+children if mc.attributeQuery(PART_TAG,node=c,exists=True)]
    # Placements saved before the library started tagging transforms.
    if re.fullmatch(r'MP_Placement[0-9]+',root.split('|')[-1]):
        return [c for c in children if re.match(r'MP_Asset[0-9]*:',c.split('|')[-1])]
    return []


def selected_assets():
    roots = []
    for path in mc.ls(sl=True,long=True) or []:
        if not path.startswith('|') or '.' in path:
            return []
        while path:
            if mc.nodeType(path)=='transform' and asset_parts(path):
                if path not in roots:
                    roots.append(path)
                break
            path = path.rsplit('|',1)[0]
        if not path:
            return []
    return roots


def mark_asset(root,name):
    if not mc.attributeQuery(ASSET_TAG,node=root,exists=True):
        mc.addAttr(root,longName=ASSET_TAG,dataType='string',hidden=True)
    mc.setAttr(root+'.'+ASSET_TAG,name,type='string')


def replace_assets(roots,base,name):
    # Keep the original root, pivot, parent, connections and unrelated siblings.
    old = [part for root in roots for part in asset_parts(root)]
    for i,root in enumerate(roots):
        temp = base if i==len(roots)-1 else mc.duplicate(base,rr=True,name='MP_Placement#')[0]
        parts = asset_parts(temp)
        if not parts:
            raise ValueError('Could not prepare replacement')
        anchor = om.MVector(mc.xform(root,q=True,ws=True,rp=True))
        origin = om.MVector(mc.xform(root,q=True,ws=True,matrix=True)[12:15])
        if (anchor-origin).length()>1e-9:
            inverse = om.MMatrix(mc.xform(root,q=True,ws=True,matrix=True)).inverse()
            offset = (anchor-origin)*inverse
            for part in parts:
                if mc.nodeType(part)=='transform':
                    mc.move(*list(offset),part,relative=True,localSpace=True)
                else:
                    mc.move(*list(offset),part+'.vtx[*]',relative=True,objectSpace=True)
        for part in parts:
            mc.parent(part,root,shape=mc.nodeType(part)=='mesh',relative=True)
        mark_asset(root,name)
        mc.delete(temp)
    mc.delete(old)
    mc.select(roots,replace=True)


def place_nodes(nodes,points,scale,name="Asset",parent=""):
    transforms = mc.ls(nodes,type='transform',long=True) or []
    roots = [t for t in transforms if t.count('|')==1 and
             mc.listRelatives(t,ad=True,type='mesh',fullPath=True)]
    if not roots:
        raise ValueError('No imported meshes')
    bounds = mc.exactWorldBoundingBox(roots)
    pivot = mc.xform(roots[0],q=True,ws=True,rp=True)
    authored = mc.attributeQuery('mpAuthoredPivot',node=roots[0],exists=True)
    outside = any(pivot[i]<bounds[i]-1e-5 or pivot[i]>bounds[i+3]+1e-5 for i in range(3))
    if len(roots)>1 or (outside and not authored):
        pivot = [(bounds[0]+bounds[3])/2,bounds[1],(bounds[2]+bounds[5])/2]
    base = mc.group(roots,absolute=True,world=True,name='MP_Placement#')
    mc.xform(base,ws=True,pivots=(0,0,0))
    children = mc.listRelatives(base,children=True,fullPath=True,type='transform')
    mc.move(*[-v for v in pivot],*children,relative=True,worldSpace=True)
    # Bake imported transforms, keeping separate parts editable under one root.
    mc.delete(children,constructionHistory=True)
    mc.makeIdentity(children,apply=True,t=True,r=True,s=True,preserveNormals=True)
    shapes = mc.listRelatives(base,ad=True,fullPath=True,type='mesh',noIntermediate=True) or []
    for shape in shapes:
        owner = base
        if len(shapes)>1:
            part_name = shape.rsplit('|',2)[-2].split(':')[-1]
            created = mc.createNode('transform',name=part_name,parent=base,skipSelect=True)
            owner = '|'+base.lstrip('|')+'|'+created.split('|')[-1]
        attached = mc.parent(shape,owner,shape=True,relative=True)[0]
        part = owner if len(shapes)>1 else attached
        if not mc.attributeQuery(PART_TAG,node=part,exists=True):
            mc.addAttr(part,longName=PART_TAG,attributeType='bool',hidden=True,defaultValue=True)
    mc.delete(children)
    label = re.sub('[^a-zA-Z0-9_]', '_', name)
    if not label or label[0].isdigit():
        label = 'Asset_'+label
    base = mc.rename(base,label+'#')
    placed = []
    destinations = points or [(om.MVector(),UP)]
    bases = [base]+[mc.duplicate(base,rr=True,name=label+'#')[0] for _ in destinations[1:]]
    for i,(center,normal) in enumerate(destinations):
        node = '|'+bases[i].lstrip('|')
        rot = UP.rotateTo(normal).asEulerRotation()
        mc.xform(node,translation=list(center*units()),rotation=[math.degrees(v) for v in rot],
                 scale=(scale,)*3)
        dest = points.parents[i] if isinstance(points,Targets) and points else parent
        if dest:
            new = mc.parent(node,dest,absolute=True)[0]
            node = dest+'|'+new.split('|')[-1]
        placed.append(node)
    mc.select(placed,replace=True)
    return placed


class ScaleLabel(W.QLabel):
    def __init__(self,owner):
        super().__init__('Scale')
        self.owner = owner
        self.setCursor(Qt.SizeHorCursor)
        self.setToolTip('Drag left or right to scale')
        self.start = None

    def enterEvent(self,e):
        super().enterEvent(e)
        if not getattr(self,'override',False):
            W.QApplication.setOverrideCursor(Qt.SizeHorCursor)
            self.override = True

    def release_cursor(self):
        if getattr(self,'override',False):
            W.QApplication.restoreOverrideCursor()
            self.override = False

    def leaveEvent(self,e):
        self.release_cursor()
        super().leaveEvent(e)

    def hideEvent(self,e):
        self.release_cursor()
        super().hideEvent(e)

    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:
            self.start = (e.globalPosition().x(),self.owner.factor.value())
            mc.undoInfo(openChunk=True,chunkName='Asset scale')

    def mouseMoveEvent(self,e):
        if self.start:
            x,k = self.start
            self.owner.factor.setValue(k*math.exp((e.globalPosition().x()-x)*.01))

    def mouseReleaseEvent(self,e):
        if self.start:
            self.start = None
            mc.undoInfo(closeChunk=True)


class Tile(W.QStyledItemDelegate):
    """Fixed geometry keeps long labels from shrinking the icon rectangle."""
    def sizeHint(self,option,index):
        return C.QSize(91,94)

    def paint(self,painter,option,index):
        painter.save()
        try:
            rect = option.rect.adjusted(2,2,-2,-2)
            painter.setRenderHint(G.QPainter.Antialiasing)
            painter.setRenderHint(G.QPainter.SmoothPixmapTransform)
            painter.setClipRect(rect,Qt.IntersectClip)
            selected = option.state & W.QStyle.State_Selected
            if selected or option.state & W.QStyle.State_MouseOver:
                painter.setPen(Qt.NoPen)
                painter.setBrush(G.QColor('#456258' if selected else '#505050'))
                painter.drawRoundedRect(rect,6,6)
            icon = index.data(Qt.DecorationRole)
            if icon:
                target = C.QRect(rect.center().x()-33,rect.top()+2,66,66)
                icon.paint(painter,target,Qt.AlignCenter,G.QIcon.Normal,G.QIcon.Off)
            text = option.fontMetrics.elidedText(index.data(),Qt.ElideMiddle,rect.width()-4)
            painter.setPen(G.QColor('#f0f0f0'))
            painter.drawText(rect.adjusted(0,68,0,0),Qt.AlignCenter|Qt.TextSingleLine,text)
        finally:
            painter.restore()


class Tabs(W.QTabBar):
    def __init__(self,layout):
        super().__init__()
        self.clip = W.QScrollArea()
        self.clip.setFrameShape(W.QFrame.NoFrame)
        self.clip.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget {background:transparent}')
        self.clip.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.clip.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.clip.setWidget(self)
        self.clip.setFixedHeight(34)
        self.clip.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        strip = row(layout)
        strip.setSpacing(0)
        self.arrows = []
        for step,arrow in ((-1,Qt.LeftArrow),(1,Qt.RightArrow)):
            if step==1:
                strip.addWidget(self.clip,1)
            btn = W.QToolButton()
            btn.setArrowType(arrow)
            btn.setAutoRepeat(True)
            btn.setFixedSize(15,27)
            btn.setStyleSheet('QToolButton{padding:0;border:none;background:transparent} QToolButton:hover{background:#535353}')
            btn.clicked.connect(lambda checked=False,d=step:self.step(d))
            strip.addWidget(btn)
            self.arrows.append(btn)
        self.clip.horizontalScrollBar().valueChanged.connect(self.sync_arrows)
        self.setUsesScrollButtons(False)
        self.setExpanding(False)
        self.setDrawBase(False)
        self.setElideMode(Qt.ElideNone)
        self.currentChanged.connect(self.center)

    def mousePressEvent(self,event):
        super().mousePressEvent(event)
        self.center()

    def sync_arrows(self,*args):
        scroll = self.clip.horizontalScrollBar()
        for b,enabled in zip(self.arrows,(scroll.value()>0,scroll.value()<scroll.maximum())):
            b.setEnabled(enabled)

    def step(self,delta):
        scroll = self.clip.horizontalScrollBar()
        scroll.setValue(scroll.value()+delta*86)

    def center(self,*args):
        natural = self.sizeHint().width()
        overflow = natural>310
        for button in self.arrows:
            button.setVisible(overflow)
        width = 280 if overflow else 310
        self.resize(natural+(width//2 if overflow else 0),32)
        bar = self.clip.horizontalScrollBar()
        bar.setValue(max(0,self.tabRect(self.currentIndex()).center().x()-width//2))
        self.sync_arrows()

    def wheelEvent(self,event):
        self.setCurrentIndex(max(0,min(self.count()-1,self.currentIndex()+(-1 if event.angleDelta().y()>0 else 1))))
        event.accept()


class Placement(C.QObject):
    NATIVE_TOOLS = ('moveSuperContext','rotateSuperContext','scaleSuperContext','ShowManips')

    def hide_native_tool(self):
        if len(self.roots)==1:
            tool = mc.currentCtx()
            if tool in self.NATIVE_TOOLS:
                mc.setToolTo('selectSuperContext')
                self.previous_tool = tool

    def restore_native_tool(self):
        previous,self.previous_tool = self.previous_tool,None
        if previous and mc.currentCtx()=='selectSuperContext':
            mc.setToolTo(previous)

    def __init__(self,owner,roots,editing=False):
        super().__init__(owner)
        self.owner = owner
        self.roots = roots
        self.original = [mc.xform(r,q=True,matrix=True,os=True) for r in roots] if editing else None
        self.canvas = self.drag = None
        self.last_surface = None
        self.hover_edge = None
        self.handles = []
        self.plane = G.QPolygonF()
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.previous_tool = None
        if not mc.about(batch=True):
            self.hide_native_tool()
            self.timer.start(40)
            W.QApplication.instance().installEventFilter(self)
            self.tick()

    def active(self):
        return bool(self.roots) and set(mc.ls(sl=True,long=True) or [])==set(self.roots)

    def cancel(self):
        roots = self.roots[:]
        self.owner.finish()
        if self.original is None:
            mc.delete(roots)
        else:
            with action('Restore asset placement'):
                for root,matrix in zip(roots,self.original):
                    mc.xform(root,os=True,matrix=matrix)
            self.owner.sync_scale(roots[0])

    def stop(self):
        self.end()
        self.timer.stop()
        W.QApplication.instance().removeEventFilter(self)
        from shiboken6 import isValid
        if self.canvas and isValid(self.canvas):
            self.canvas.hide()
            self.canvas.deleteLater()
            self.canvas = None
        self.roots = []
        self.restore_native_tool()
        self.deleteLater()

    def asset_frame(self):
        m = mc.xform(self.roots[0],q=True,matrix=True,ws=True)
        u,n,v = [om.MVector(m[i:i+3]).normal() for i in (0,4,8)]
        if not self.drag:
            self.drag_axes = [om.MVector(m[i:i+3]) for i in (0,4,8)]
        c = om.MVector(mc.xform(self.roots[0],q=True,ws=True,rp=True))/units()
        from model_pack_linear_shift.overlay import Projection
        proj = Projection(self.view,self.canvas.width(),self.canvas.height())
        x,y,_ = proj.point(om.MPoint(c))
        density = max(math.hypot(a-x,b-y) for a,b,_ in
                      (proj.point(om.MPoint(c+d)) for d in (u,v,n)))
        return c,n,u,v,68/max(.0001,density)

    def tick(self):
        from maya.api import OpenMayaUI as ui
        from shiboken6 import wrapInstance,isValid
        from model_pack_surface_fit_ui import Canvas
        if self.owner.session is not None and (not self.active() or
                (len(self.roots)==1 and mc.currentCtx() in self.NATIVE_TOOLS)):
            self.owner.finish()
            return
        if len(self.roots)!=1:
            return
        try:
            self.view = ui.M3dView.active3dView()
            parent = wrapInstance(int(self.view.widget()),W.QWidget)
            if not self.canvas or not isValid(self.canvas) or self.canvas.viewport!=parent:
                if self.canvas and isValid(self.canvas):
                    self.canvas.hide()
                    self.canvas.deleteLater()
                self.canvas = Canvas(parent,self)
                self.canvas.setObjectName('mpAssetPlacement')
                self.owner.destroyed.connect(self.canvas.deleteLater)
            self.canvas.setGeometry(C.QRect(parent.mapToGlobal(C.QPoint()),parent.size()))
            self.canvas.setVisible(parent.isVisible())
            self.canvas.sync_occlusion()
            if not self.drag:
                pt = parent.mapFromGlobal(G.QCursor.pos())
                self.hover_edge = self.edge_at(C.QPointF(pt)) if parent.rect().contains(pt) else None
            self.canvas.update()
        except RuntimeError:
            return

    def end(self):
        if self.drag:
            self.drag = None
            self.last_surface = None
            mc.undoInfo(closeChunk=True)

    def ray(self,pt):
        o,d = om.MPoint(),om.MVector()
        self.view.viewToWorld(int(pt.x()*self.view.portWidth()/self.canvas.width()),
                              int((self.canvas.height()-1-pt.y())*self.view.portHeight()/self.canvas.height()),o,d)
        return om.MVector(o),d.normal()

    def plane_point(self,pt,c,n):
        o,d = self.ray(pt)
        return o+d*(((c-o)*n)/(d*n)) if abs(d*n)>1e-5 else None

    def surface(self,pt):
        o,d = self.ray(pt)
        nearest = 1e10
        result = None
        for path in mc.ls(dag=True,type='mesh',long=True,noIntermediate=True,visible=True) or []:
            if path.startswith(self.roots[0]+'|'):
                continue
            sel = om.MSelectionList()
            sel.add(path)
            fn = om.MFnMesh(sel.getDagPath(0))
            hit = fn.closestIntersection(om.MFloatPoint(*o),om.MFloatVector(*d),WORLD,nearest,False,
                                         accelParams=fn.autoUniformGridParams())
            if hit and hit[1]<nearest:
                nearest = hit[1]
                result = om.MVector(hit[0].x,hit[0].y,hit[0].z),fn.getPolygonNormal(hit[2],WORLD).normal()
        return result

    def edge_at(self,pt):
        if len(self.plane)!=4 or (self.handles and self.handles[0][1].contains(pt)):
            return None
        from model_pack_mirror_viewport import distance
        corners = [(p.x(),p.y()) for p in self.plane]
        gap,index = min((distance((pt.x(),pt.y()),corners[i],corners[(i+1)%4]),i)
                        for i in range(4))
        return index if gap<=6 else None

    def height_axis(self,frame):
        # Freeze the on-screen positive normal and its projection at mouse down.
        from model_pack_linear_shift.overlay import Projection
        c,n,_,_,radius = frame
        proj = Projection(self.view,self.canvas.width(),self.canvas.height())
        x,y,_ = proj.point(om.MPoint(c))
        a,b,_ = proj.point(om.MPoint(c+n*radius))
        length = math.hypot(a-x,y-b)
        if length<24:
            return C.QPointF(1,-1)/math.sqrt(2),radius/68,0.
        depth = 0.
        if proj.matrix is not None:
            w = proj.clip_point(c)[3]
            if w>1e-10:
                depth = (proj.clip_point(c+n*radius)[3]/w-1)/radius
        return C.QPointF(a-x,y-b)/length,radius/(length*max(.01,1+radius*depth)),depth

    def update_drag(self,pt):
        kind,start,frame,k,initial = self.drag
        c,n,u,v,radius = frame
        delta = pt-start
        if kind=='scale':
            self.owner.factor.setValue(k*math.exp((delta.x()-delta.y())*.008))
            return
        q = om.MQuaternion()
        if kind=='rotate':
            p = self.plane_point(pt,c,n)
            if initial is not None and p is not None:
                a,b = initial-c,p-c
                angle = math.atan2(n*(a^b),a*b)
            else:
                angle = delta.x()*.01
            q = om.MQuaternion(angle,n)
        elif kind=='edge':
            direction = self.edge_direction
            point = self.plane_point(pt,c,n)
            if initial is not None and point is not None:
                shift = (point-initial)*direction
            else:
                axis,step,depth = self.height_drag
                shift = (delta.x()*axis.x()+delta.y()*axis.y())*step
                shift /= max(.1,1-shift*depth)
            mc.move(*list((c+direction*shift)*units()-om.MVector(
                mc.xform(self.roots[0],q=True,ws=True,rp=True))),self.roots[0],relative=True,worldSpace=True)
            return
        elif kind.startswith('offset'):
            axis,step,depth = self.height_drag
            shift = (delta.x()*axis.x()+delta.y()*axis.y())*step
            # Absolute displacement from press, independent of repaint/event rate.
            c = c + n*(shift/max(.1,1-shift*depth))
        else:
            hit = self.surface(pt)
            if hit:
                c,normal = hit
                q = n.rotateTo(normal)
                self.last_surface = (c,normal)
            else:
                plane,normal = self.last_surface or (c,n)
                p = self.plane_point(pt,plane,normal)
                if p is None:
                    # Edge-on plane: translate in screen space without changing orientation.
                    _,direction = self.ray(start)
                    first = self.plane_point(start,c,direction)
                    current = self.plane_point(pt,c,direction)
                    if first is None or current is None:
                        return
                    p = c+current-first
                q = n.rotateTo(normal)
                c = p-(initial-c) if initial is not None and not self.last_surface else p
        root = self.roots[0]
        if not kind.startswith('offset'):
            axes = [axis.rotateBy(q) for axis in self.drag_axes]
            origin = mc.xform(root,q=True,ws=True,matrix=True)[12:15]
            mc.xform(root,ws=True,matrix=[value for axis in axes for value in (*axis,0)]+[*origin,1])
        current = om.MVector(mc.xform(root,q=True,ws=True,rp=True))
        mc.move(*list(c*units()-current),root,relative=True,worldSpace=True)

    def eventFilter(self,obj,e):
        try:
            return self.handle(obj,e)
        except (RuntimeError,ValueError,TypeError,IndexError) as err:
            self.end()
            self.owner.status.setText(str(err))
            return False

    def handle(self,obj,e):
        t = e.type()
        if t==C.QEvent.ApplicationDeactivate:
            self.end()
        if t==C.QEvent.KeyPress and not e.isAutoRepeat() and e.key() in (Qt.Key_Return,Qt.Key_Enter,Qt.Key_Escape):
            if isinstance(W.QApplication.focusWidget(),(W.QLineEdit,W.QAbstractSpinBox)) or W.QApplication.activeModalWidget():
                return False
            if e.key()==Qt.Key_Escape and self.active():
                self.cancel()
            else:
                self.owner.finish()
            return True
        if not self.canvas or t not in (C.QEvent.MouseButtonPress,C.QEvent.MouseMove,C.QEvent.MouseButtonRelease):
            return False
        pt = C.QPointF(self.canvas.viewport.mapFromGlobal(e.globalPosition().toPoint()))
        if self.drag:
            if t==C.QEvent.MouseMove:
                self.update_drag(pt)
                return True
            if t==C.QEvent.MouseButtonRelease:
                self.end()
                return True
        parent = self.canvas.viewport
        if t!=C.QEvent.MouseButtonPress or e.button()!=Qt.LeftButton or e.modifiers() or not parent.rect().contains(pt.toPoint()):
            return False
        widget = isinstance(obj,W.QWidget) and (obj==parent or parent.isAncestorOf(obj))
        native = isinstance(obj,G.QWindow) and obj in (parent.windowHandle(),parent.window().windowHandle())
        if not (widget or native) or not self.active():
            return False
        from model_pack_mirror_viewport import distance
        kind = 'free'
        for name,shape in sorted(self.handles,key=lambda h:h[0]=='rotate'):
            if name=='scale':
                match = shape.contains(pt)
            else:
                match = any(distance((pt.x(),pt.y()),(a.x(),a.y()),(b.x(),b.y()))<9 for a,b in zip(shape,shape[1:]))
            if match:
                kind = name
                break
        frame = self.asset_frame()
        self.hover_edge = self.edge_at(pt)
        if self.hover_edge is not None:
            kind = 'edge'
            c,n,u,v,radius = frame
            self.edge_direction = v if self.hover_edge%2==0 else u
            self.height_drag = self.height_axis((c,self.edge_direction,u,v,radius))
        if kind.startswith('offset'):
            self.height_drag = self.height_axis(frame)
        initial = self.plane_point(pt,*frame[:2]) if self.plane.containsPoint(pt,Qt.OddEvenFill) or kind in ('rotate','edge') else None
        mc.undoInfo(openChunk=True,chunkName='Asset placement')
        self.drag = kind,pt,frame,self.owner.factor.value(),initial
        if kind=='free' and initial is None:
            self.update_drag(pt)
        return True


class Header(W.QLabel):
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


class Library(W.QFrame):
    def __init__(self,parent):
        super().__init__(parent,Qt.Tool|Qt.FramelessWindowHint|Qt.NoDropShadowWindowHint)
        self.setObjectName('mpAssetLibrary')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle('Asset Library')
        self.setFixedSize(332,576)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet(model_pack_theme.STYLE + """
        QFrame#mpAssetLibrary {background:rgba(43,43,43,190);border:1px solid rgba(211,228,221,185);border-radius:11px}
        QLabel#head {border-bottom:1px solid #525252;padding:4px}
        QPushButton#small {padding:0px;min-height:20px;max-width:23px;border:none;background:transparent}
        QPushButton#small:hover {background:#555}
        QListWidget {background:transparent;border:0}
        QListWidget::item {border-radius:6px;padding:2px}
        QListWidget::item:hover {background:#505050}
        QListWidget::item:selected {background:#456258;color:white}
        QTabBar::tab {background:transparent;padding:5px 7px;border-bottom:2px solid #494949}
        QTabBar::tab:selected {background:#464646;border-bottom:2px solid #97c4ac}
        QTabBar::tab:hover {background:#505050}
        QTabBar::scroller {width:17px}
        QTabBar QToolButton {background:#393939;padding:0;border:0;min-height:18px}
        QScrollBar:vertical {width:7px;background:transparent}
        QScrollBar::handle:vertical {background:#777;border-radius:3px;min-height:24px}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
        """)
        default = Path(mc.internalVar(userScriptDir=True))/'Model_Pack'/'Hub'
        bundled = Path(__file__).resolve().parent/'Hub'
        if bundled.is_dir():
            default = bundled
        self.root = Path(mc.optionVar(q=OPT)) if mc.optionVar(exists=OPT) else default
        self.records = []
        outer = W.QVBoxLayout(self)
        outer.setContentsMargins(10,9,10,9)
        outer.setSpacing(5)
        head = row(outer)
        self.heading = Header('Asset Library')
        self.heading.setObjectName('head')
        head.addWidget(self.heading,1)
        self.menu_btn = button(head,'...',self.options)
        self.menu_btn.setToolTip('Search, folders and settings')
        close = button(head,'×',self.close)
        for b in (close,self.menu_btn):
            b.setObjectName('small')
            b.setFixedWidth(22)
        self.pages = W.QStackedWidget()
        outer.addWidget(self.pages,1)
        def page():
            w = W.QWidget()
            self.pages.addWidget(w)
            layout = W.QVBoxLayout(w)
            layout.setContentsMargins(0,0,0,0)
            layout.setSpacing(6)
            return layout
        left = page()
        self.search = W.QLineEdit()
        self.search.setPlaceholderText('Search library')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.populate)
        left.addWidget(self.search)
        self.search.hide()
        self.tabs = []
        for i in range(2):
            bar = Tabs(left)
            self.tabs.append(bar)
        self.tabs[0].currentChanged.connect(self.categories)
        self.tabs[1].currentChanged.connect(self.populate)
        box = W.QGroupBox()
        layout = W.QVBoxLayout(box)
        layout.setContentsMargins(0,0,0,0)
        self.grid = W.QListWidget()
        self.grid.setViewMode(W.QListView.IconMode)
        self.grid.setMovement(W.QListView.Static)
        self.grid.setResizeMode(W.QListView.Adjust)
        self.grid.setItemDelegate(Tile(self.grid))
        self.grid.setUniformItemSizes(True)
        self.grid.setWordWrap(False)
        self.grid.setTextElideMode(Qt.ElideMiddle)
        self.grid.setVerticalScrollMode(W.QAbstractItemView.ScrollPerPixel)
        self.grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.grid.currentItemChanged.connect(self.inspect)
        self.grid.itemDoubleClicked.connect(self.load)
        self.grid.setMouseTracking(True)
        self.grid.viewport().installEventFilter(self)
        self.grid.setContextMenuPolicy(Qt.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self.context)
        self.zoom(66)
        layout.addWidget(self.grid)
        left.addWidget(box,1)
        self.tip = W.QLabel(self,Qt.ToolTip|Qt.FramelessWindowHint)
        self.tip.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.tip.setStyleSheet('background:#303030;border:1px solid #888;border-radius:9px;padding:7px')
        self.timer = C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.enlarge)
        self.grid.verticalScrollBar().valueChanged.connect(self.dismiss)
        self.hover = None
        self.format = W.QComboBox(self)
        self.format.hide()
        line = row(left)
        self.session = None
        self.scale_label = ScaleLabel(self)
        line.setSpacing(5)
        self.scale_label.setFixedWidth(self.scale_label.sizeHint().width()+4)
        line.addWidget(self.scale_label)
        self.factor = W.QDoubleSpinBox()
        self.factor.setRange(.0001,10000)
        self.factor.setDecimals(4)
        self.factor.setKeyboardTracking(False)
        self.factor.setSingleStep(.05)
        self.factor.setValue(mc.optionVar(q=SCALE_KEY) if mc.optionVar(exists=SCALE_KEY) else 1)
        self.factor.valueChanged.connect(self.live_scale)
        self.factor.setToolTip('Import scale')
        self.factor.setFixedWidth(88)
        line.addWidget(self.factor)
        line.addStretch(1)
        button(line,'Edit Selected',self.edit_selected)
        button(left,'+   Add to Library',self.begin)
        panel = page()
        self.preview = W.QLabel('Select a mesh in Maya')
        self.preview.setFixedHeight(292)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet('background:#292929;border-radius:8px')
        panel.addWidget(self.preview)
        self.target = W.QLabel()
        panel.addWidget(self.target)
        form = W.QFormLayout()
        panel.addLayout(form)
        self.name = W.QLineEdit()
        form.addRow('Name',self.name)
        self.align = W.QComboBox()
        self.align.addItems(['As in Scene','Center at Origin','Base at Y = 0','Face Down'])
        saved = mc.optionVar(q=ALIGN_KEY) if mc.optionVar(exists=ALIGN_KEY) else 2
        self.align.setCurrentIndex(saved if saved in range(self.align.count()) else 2)
        self.align.currentIndexChanged.connect(lambda index:mc.optionVar(iv=(ALIGN_KEY,index)))
        self.source_group = None
        align_row = W.QHBoxLayout()
        self.align.setMinimumContentsLength(8)
        self.align.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.align.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        align_row.addWidget(self.align,1)
        apply_btn = button(align_row,'Apply',self.align_selection)
        apply_btn.setToolTip('Align selection in Maya · Ctrl+Z to undo')
        form.addRow('Alignment',align_row)
        self.neutral = W.QCheckBox('Replace materials with Lambert')
        panel.addWidget(self.neutral)
        panel.addStretch()
        button(panel,'Update Preview',self.prepare)
        actions = row(panel)
        button(actions,'Back',self.back)
        button(actions,'Save to Library',self.export)
        self.status = W.QLabel()
        self.status.setFixedHeight(17)
        self.status.setStyleSheet('color:#c4c6c5;font-size:11px')
        self.status.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        outer.addWidget(self.status)
        self.refresh()

    def sync_scale(self,root):
        with C.QSignalBlocker(self.factor):
            self.factor.setValue(abs(mc.getAttr(root+'.scaleX')))

    @guard
    def edit_selected(self):
        self.dismiss()
        self.finish()
        roots = selected_assets()
        if len(roots)!=1:
            raise ValueError('Select one library mesh in Maya')
        mc.select(roots,replace=True)
        self.sync_scale(roots[0])
        self.session = Placement(self,roots,editing=True)
        self.status.setText('Editing   ·   Enter — done   ·   Esc — cancel')

    def live_scale(self,k):
        mc.optionVar(fv=(SCALE_KEY,k))
        if self.session and self.session.active():
            for node in self.session.roots:
                mc.setAttr(node+'.scale',k,k,k,type='double3')

    def finish(self):
        session,self.session = self.session,None
        if session:
            session.stop()
            self.status.setText('Double-click to add or replace')

    def showEvent(self,event):
        super().showEvent(event)
        for bar in self.tabs:
            bar.center()

    def paintEvent(self,event):
        painter = G.QPainter(self)
        painter.setRenderHint(G.QPainter.Antialiasing)
        painter.setBrush(G.QColor(43,43,43,190))
        painter.setPen(G.QPen(G.QColor(211,228,221,185),1))
        painter.drawRoundedRect(C.QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),11,11)
        painter.end()

    def dismiss(self,*args):
        self.timer.stop()
        self.hover = None
        self.tip.hide()

    def eventFilter(self,obj,event):
        if obj==self.grid.viewport():
            if event.type()==C.QEvent.MouseMove:
                item = self.grid.itemAt(event.position().toPoint())
                if item is not self.hover:
                    self.dismiss()
                    self.hover = item
                    if item:
                        self.timer.start(300)
            elif event.type() in (C.QEvent.Leave,C.QEvent.MouseButtonPress,C.QEvent.Wheel):
                self.dismiss()
        return super().eventFilter(obj,event)

    def enlarge(self):
        if self.hover is None or not self.isVisible():
            return
        img = self.hover.data(Qt.UserRole)[1]
        if not img:
            return
        pix = G.QPixmap(str(img))
        if pix.isNull():
            return
        self.tip.setFixedSize(352,364)
        self.tip.setAlignment(Qt.AlignCenter)

        self.tip.setPixmap(pix.scaled(336,348,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        area = self.screen().availableGeometry()
        x = self.x()-self.tip.width()-6
        if x<area.left():
            x = self.x()+self.width()+6
        y = self.y()+10
        self.tip.move(max(area.left(),min(x,area.right()-self.tip.width())),max(area.top(),min(y,area.bottom()-self.tip.height())))
        self.tip.show()

    def hideEvent(self,event):
        self.finish()
        self.dismiss()
        super().hideEvent(event)

    def options(self):
        menu = W.QMenu(self)
        def search():
            if self.search.isVisible():
                self.search.clear()
                self.search.hide()
            else:
                self.search.show()
                self.search.setFocus()
        menu.addAction('Search',search)
        menu.addAction('Refresh',self.refresh)
        menu.addSeparator()
        menu.addAction('New Section',lambda:self.add(0))
        menu.addAction('New Category',lambda:self.add(1))
        menu.addAction('Choose Hub Folder…',self.choose)
        menu.exec(G.QCursor.pos())

    def context(self,pos):
        item = self.grid.itemAt(pos)
        if not item:
            return
        self.grid.setCurrentItem(item)
        menu = W.QMenu(self)
        for i in range(self.format.count()):
            action = menu.addAction('Import '+self.format.itemText(i))
            action.triggered.connect(lambda checked=False,index=i:self.import_as(index))
        menu.addSeparator()
        menu.addAction('Remove from Library',self.remove_asset)
        menu.exec(G.QCursor.pos())

    @guard
    def remove_asset(self):
        item = self.grid.currentItem()
        if not item:
            return
        self.dismiss()
        files = item.data(Qt.UserRole)[2]
        paths = [Path(f) for ext,f in files.items() if ext in FORMATS+IMAGES]
        folder = paths[0].parent.resolve()
        if not folder.is_relative_to(self.root.resolve()) or any(
                p.is_symlink() or p.parent.resolve()!=folder or not p.is_file() for p in paths):
            raise ValueError('Check the folder and refresh the library')
        if W.QMessageBox.question(self,'Remove from Library',
                f'Remove “{item.text()}” from the library?\nThe mesh and preview will move to .trash in the category folder. Scene objects will stay in place.',
                W.QMessageBox.Yes|W.QMessageBox.No,W.QMessageBox.No)!=W.QMessageBox.Yes:
            return
        trash = folder/'.trash'
        trash.mkdir(exist_ok=True)
        if trash.resolve().parent!=folder:
            raise ValueError('Invalid trash path')
        dest = Path(tempfile.mkdtemp(dir=trash,prefix='asset-'))
        moved = []
        try:
            for src in paths:
                src.rename(dest/src.name)
                moved.append(src)
        except OSError:
            for src in reversed(moved):
                (dest/src.name).rename(src)
            raise
        self.refresh()
        self.status.setText('Moved to .trash')
        self.status.setToolTip(str(dest))

    def import_as(self,index):
        self.format.setCurrentIndex(index)
        self.load()

    def begin(self):
        self.finish()
        if not self.folder():
            self.status.setText('Create a category using ⋯ first')
            return
        self.dismiss()
        self.source_group = None
        self.name.clear()
        self.preview.setText('Select a mesh in Maya')
        self.pages.setCurrentIndex(1)
        self.menu_btn.hide()
        self.heading.setText('Add to Library')
        if mc.ls(sl=True):
            self.prepare()
        else:
            self.status.setText('Select a mesh and update the preview')

    def back(self):
        self.pages.setCurrentIndex(0)
        self.menu_btn.show()
        self.heading.setText('Asset Library')
        self.status.setText('Double-click to add or replace')

    def zoom(self,n):
        self.grid.setIconSize(C.QSize(n,n))
        self.grid.setGridSize(C.QSize(n+25,n+28))

    def folder(self,i=1):
        bar = self.tabs[i]
        return bar.tabData(bar.currentIndex()) if bar.currentIndex()>=0 else None

    def fill(self,i,paths,selected):
        bar = self.tabs[i]
        with C.QSignalBlocker(bar):
            while bar.count():
                bar.removeTab(0)
            for path in paths:
                label = {'Болт':'Bolts','Шурупы':'Screws','Винт':'Machine Screws','Коннект':'Connectors','Флоатер':'Floaters','Сетка':'Grids','Ёмкости':'Tanks','Дворники':'Wipers','Инструмент':'Tools','Крепёж':'Fasteners','Люк':'Hatches','Ремни':'Straps','Свет':'Lights','Шасси':'Chassis','Эл. двери':'Door Parts'}.get(path.name,path.name)
                index = bar.addTab(label.replace('&','&&'))
                bar.setTabData(index,path)
                if path==selected:
                    bar.setCurrentIndex(index)
        bar.center()

    @guard
    def refresh(self):
        roots = folders(self.root)
        self.records = [(cat,name,files) for root in roots for cat in folders(root) for name,files in scan(cat)]
        self.fill(0,roots,self.folder(0))
        self.categories()

    @guard
    def categories(self):
        self.fill(1,folders(self.folder(0)) if self.folder(0) else [],self.folder())
        self.populate()

    @guard
    def choose(self):
        path = W.QFileDialog.getExistingDirectory(self,'Hub Folder',str(self.root))
        if path:
            self.root = Path(path)
            mc.optionVar(sv=(OPT,path))
            self.refresh()

    def add(self,i):
        parent = self.root if not i else self.folder(0)
        if not parent:
            self.status.setText('Create a section first')
            return
        name,ok = W.QInputDialog.getText(self,'New Folder','Name')
        if ok:
            try:
                dest = parent/checked(name)
                dest.mkdir(parents=True)
                self.refresh()
                bar = self.tabs[i]
                bar.setCurrentIndex(next(k for k in range(bar.count()) if bar.tabData(k)==dest))
            except Exception as e:
                self.status.setText(str(e))

    @guard
    def populate(self):
        self.dismiss()
        self.grid.clear()
        text = self.search.text().strip().casefold()
        folder = self.folder()
        self.target.setText('Folder  ›  '+(str(folder.relative_to(self.root)) if folder else 'choose a category'))
        for cat,name,files in self.records:
            if text:
                if text not in (str(cat.relative_to(self.root))+' '+name).casefold():
                    continue
            elif folder!=cat:
                continue
            mesh = [e for e in FORMATS if e in files]
            img = next((files[e] for e in IMAGES if e in files),None)
            icon = G.QIcon(str(img)) if img else self.style().standardIcon(W.QStyle.SP_FileIcon)
            item = W.QListWidgetItem(icon,name)
            item.setData(Qt.UserRole,(mesh,img,files))
            self.grid.addItem(item)
        self.inspect()
        self.status.setText(f'{self.grid.count()} of {len(self.records)}   ·   Double-click to import')

    def display(self,pix):
        self.preview.setPixmap(pix.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    def inspect(self,*args):
        self.format.clear()
        item = self.grid.currentItem()
        if item:
            mesh,img,files = item.data(Qt.UserRole)
            self.format.addItems([e[1:].upper() for e in mesh])
            self.status.setText(item.text()+'   ·   '+(' / '.join(e[1:].upper() for e in mesh) or 'No mesh'))

    def export_group(self):
        selected = mc.ls(sl=True,long=True) or []
        if len(selected)==1 and '.' not in selected[0] and mc.nodeType(selected[0])=='transform':
            obj = selected[0]
            self.source_group = obj if not mc.listRelatives(obj,shapes=True,type='mesh') else None
        elif not (self.source_group and selected and all(
                item.startswith(self.source_group+'|') and '.f[' in item for item in selected)):
            self.source_group = None
        return self.source_group

    @guard
    def align_selection(self):
        if self.align.currentIndex()==3 and not mc.filterExpand(sm=34):
            self.status.setText('Select support faces, then click Apply')
            return
        apply_alignment(self.align.currentIndex(),self.export_group())
        self.prepare()

    @guard
    def load(self):
        self.dismiss()
        self.finish()
        points = targets()
        replace = [] if points else selected_assets()
        if any(mc.referenceQuery(r,isNodeReferenced=True) or mc.lockNode(r,q=True,lock=True)[0] for r in replace):
            raise ValueError('Cannot replace a locked or referenced mesh')
        with action('Asset Library replace' if replace else 'Asset Library import'):
            self.insert(points,replace)

    def insert(self,points,replace=()):
        item = self.grid.currentItem()
        if not item or not self.format.count():
            return
        parent = ''
        selection = mc.ls(sl=True,long=True,objectsOnly=True) or []
        if not points and not replace and len(selection)==1:
            obj = selection[0]
            if mc.nodeType(obj)=='mesh':
                obj = obj.rsplit('|',1)[0]
            if mc.nodeType(obj)=='transform':
                parent = obj.rsplit('|',1)[0]
        ext = '.'+self.format.currentText().lower()
        file = item.data(Qt.UserRole)[2][ext]
        from maya import mel
        # Rebind the UV Toolkit callback to its file-local getComponentCount.
        if not mc.about(batch=True) and not getattr(self,'uv_ready',False):
            if mc.control('uvTkCompSelCounterText',exists=True):
                mel.eval('source "uvTkBuildSelectionOptions.mel";')
                self.uv_ready = True
        namespace = 'MP_Asset'
        i = 1
        while mc.namespace(exists=namespace):
            namespace = f'MP_Asset{i}'
            i += 1
        with import_source(file) as source:
            nodes = mc.file(source.as_posix(),i=True,returnNewNodes=True,ignoreVersion=True,
                            executeScriptNodes=False,mergeNamespacesOnClash=False,namespace=namespace)
        if not mc.ls(nodes,type='mesh'):
            raise ValueError('File contains no polygon meshes')
        placed = place_nodes(nodes,points,self.factor.value(),file.stem,parent)
        if replace:
            mark_asset(placed[0],file.stem)
            replace_assets(replace,placed[0],file.stem)
            self.sync_scale(replace[0])
            self.session = Placement(self,replace,editing=True)
            self.status.setText('Replaced · Ctrl+Z to restore')
            return
        for root in placed:
            mark_asset(root,file.stem)
        self.session = Placement(self,placed)
        self.status.setText(f'{len(placed)} placed   ·   Enter — done   ·   Esc — cancel')

    @guard
    def prepare(self):
        mode = self.align.currentIndex()
        group = self.export_group()
        as_is = mode==3 and not mc.filterExpand(sm=34)
        data,box = snapshot(0 if as_is else mode,group=group)
        image = render(data)
        self.display(G.QPixmap.fromImage(image))
        if not self.name.text():
            self.name.setText((group or data[0][0].fullPathName().rsplit('|',1)[0]).split('|')[-1].split(':')[-1])
        self.status.setText(f'Meshes: {len(data)}   ·   {box.width:.3g} × {box.height:.3g} × {box.depth:.3g} cm')
        if as_is:
            self.status.setText("No faces selected · Saving as in scene")
        return data,image

    @guard
    def export(self):
        folder = self.folder()
        if not folder:
            raise ValueError('Create a category first')
        result = self.prepare()
        if not result:
            return
        name = checked(self.name.text())
        save_asset(folder,name,*result,self.neutral.isChecked())
        self.search.clear()
        self.back()
        self.refresh()
        found = self.grid.findItems(name,Qt.MatchExactly)
        if found:
            self.grid.setCurrentItem(found[0])
        self.status.setText('Saved to '+str(folder/name)+'.ma')


def show(parent):
    for win in W.QApplication.topLevelWidgets():
        if win.objectName()=='mpAssetLibrary':
            win.showNormal()
            win.raise_()
            return win
    win = Library(parent)
    anchor = getattr(parent,'_dock_scroll',None) or parent
    rect = anchor.screen().availableGeometry()
    dock = C.QRect(anchor.mapToGlobal(C.QPoint()),anchor.size())
    for palette in (getattr(parent,'_selection_palette',None),getattr(getattr(parent,'_retop_panel',None),'palette',None)):
        if palette is not None and palette.isVisible():
            dock = dock.united(palette.frameGeometry())
    button = next((b for b in parent.findChildren(W.QPushButton) if b.text()=='Asset Library' and b.isVisible()),parent)
    top = button.mapToGlobal(C.QPoint()).y()
    left = dock.left()-win.width()-12
    if left<rect.left():
        left = dock.right()+12
    win.move(max(rect.left(),min(left,rect.right()-win.width())),
             max(rect.top(),min(top,rect.bottom()-win.height())))
    win.show()
    return win
