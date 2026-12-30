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
        raise ValueError('Недопустимое имя файла или папки')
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


def paths():
    selected = mc.ls(sl=True, long=True, objectsOnly=True) or []
    meshes = sorted(set(mc.ls(selected, dag=True, type='mesh', long=True, noIntermediate=True) or [])) if selected else []
    if not meshes:
        raise ValueError('Выделите меш или группу в Maya')
    for mesh in meshes:
        s = om.MSelectionList()
        s.add(mesh)
        yield s.getDagPath(0)


def rotation(mode):
    if mode != 3:
        return om.MQuaternion()
    it = om.MGlobal.getActiveSelectionList()
    if it.length()!=1:
        raise ValueError('Выделите одну опорную грань')
    dag, comp = it.getComponent(0)
    if comp.apiType()!=om.MFn.kMeshPolygonComponent or om.MFnSingleIndexedComponent(comp).elementCount!=1:
        raise ValueError('Выделите одну опорную грань')
    face = om.MItMeshPolygon(dag,comp)
    return face.getNormal(om.MSpace.kWorld).rotateTo(om.MVector(0,-1,0))


class MeshSnapshot(list):
    pass


def snapshot(mode, scale=1.0):
    meshes = list(paths())
    q = rotation(mode)
    data = MeshSnapshot()
    data.rotation = q
    box = om.MBoundingBox()
    for dag in meshes:
        fn = om.MFnMesh(dag)
        pts = fn.getPoints(om.MSpace.kWorld)
        if not fn.numPolygons:
            raise ValueError('Пустой меш ' + dag.fullPathName())
        for i,p in enumerate(pts):
            v = om.MVector(p).rotateBy(q) * scale
            pts[i] = om.MPoint(v)
            box.expand(pts[i])
        data.append((dag,pts))
    offset = om.MVector(box.center)
    if mode==0:
        offset = om.MVector()
    elif mode in (2,3):
        offset.y = box.min.y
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


def apply_alignment(mode):
    data,_ = snapshot(mode)
    if not mode:
        return
    roots = set()
    for dag,_ in data:
        path = dag.fullPathName().rsplit('|',1)[0]
        if dag.isInstanced():
            raise ValueError('Сначала сделайте инстанс независимым')
        roots.add(path)
    transforms = []
    for path in roots:
        if any(path.startswith(other+'|') for other in roots if other!=path):
            continue
        if any(mc.getAttr(path+'.'+attr+axis, settable=True) is False
               for attr in ('translate','rotate') for axis in 'XYZ'):
            raise ValueError('Заблокированы каналы '+path)
        matrix = om.MMatrix(mc.xform(path,q=True,ws=True,matrix=True))*data.rotation.asMatrix()
        for i,value in enumerate(data.offset):
            matrix[12+i] -= om.MDistance(value).asUnits(om.MDistance.uiUnit())
        transforms.append((path,list(matrix)))
    with action('Asset Library alignment'):
        for path,matrix in transforms:
            mc.xform(path,ws=True,matrix=matrix)


def render(data, size=640):
    import numpy as np
    basis = camera_basis()
    triangles = []
    corner_normals = []
    rotation = getattr(data,'rotation',om.MQuaternion())
    for dag,pts in data:
        fn = om.MFnMesh(dag)
        indices = np.asarray(fn.getTriangles()[1]).reshape(-1,3)
        xyz = np.array([(v.x,v.y,v.z) for v in pts]) @ basis
        triangles.append(xyz[indices])
        offsets = np.asarray(fn.getTriangleOffsets()[1]).reshape(-1,3)
        ids = np.asarray(fn.getNormalIds()[1])[offsets]
        normals = np.array([tuple(om.MVector(n).rotateBy(rotation)) for n in fn.getNormals(WORLD)])
        corner_normals.append((normals @ basis)[ids])
    shading = np.concatenate(corner_normals)
    tri = np.concatenate(triangles)
    lo,hi = tri.min(axis=(0,1)),tri.max(axis=(0,1))
    tri = (tri-(lo+hi)/2)*(size*.87/max(1e-8,*(hi-lo)[:2]))
    tri[:,:,:2] += size/2
    key = np.array([-.38,-.69,.61])
    # Rasterize projected bounding boxes in bounded batches. Depth is tested
    # per sample, so intersecting parts and long triangles occlude correctly.
    depth = np.full(size*size,-np.inf)
    pixels = np.empty((size*size,3),dtype=np.uint8)
    pixels[:] = [38,41,46]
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
        levels = np.clip(90+134*diffuse+30*rim,0,239).astype(int)
        pixels[idx[front]] = levels[:,None]+[0,7,15]
        first = stop
    return G.QImage(pixels.data,size,size,size*3,G.QImage.Format_RGB888).copy()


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
        raise ValueError('Имя уже занято. Укажите новую версию.')
    with tempfile.TemporaryDirectory(dir=folder,prefix='.mp-') as tmp:
        base = Path(tmp)
        if not image.save(str(base/(name+'.png'))):
            raise IOError('Не удалось записать PNG')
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


def targets():
    active = om.MGlobal.getActiveSelectionList()
    result = []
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
                normal = it.getNormal(WORLD)
            elif kind==om.MFn.kMeshVertComponent:
                center = fn.getPoint(index,WORLD)
                normal = fn.getVertexNormal(index,True,WORLD)
            elif kind==om.MFn.kMeshEdgeComponent:
                it = om.MItMeshEdge(path)
                it.setIndex(index)
                center = it.center(WORLD)
                normal = sum((fn.getPolygonNormal(face,WORLD) for face in it.getConnectedFaces()),om.MVector())
            else:
                raise ValueError('Выберите грани, вершины или рёбра')
            if normal.length()<1e-8:
                raise ValueError('У компонента нет однозначной нормали')
            result.append((om.MVector(center),normal.normal()))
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
        return [c for c in children if mc.attributeQuery(PART_TAG,node=c,exists=True)]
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
            raise ValueError('Не удалось подготовить новую модель')
        mc.parent(*parts,root,relative=True)
        mark_asset(root,name)
        mc.delete(temp)
    mc.delete(old)
    mc.select(roots,replace=True)


def place_nodes(nodes,points,scale):
    transforms = mc.ls(nodes,type='transform',long=True) or []
    roots = [t for t in transforms if t.count('|')==1 and
             mc.listRelatives(t,ad=True,type='mesh',fullPath=True)]
    if not roots:
        raise ValueError('Нет импортированных мешей')
    bounds = mc.exactWorldBoundingBox(roots)
    pivot = mc.xform(roots[0],q=True,ws=True,rp=True)
    if len(roots)>1 or any(pivot[i]<bounds[i]-1e-5 or pivot[i]>bounds[i+3]+1e-5 for i in range(3)):
        pivot = [(bounds[0]+bounds[3])/2,bounds[1],(bounds[2]+bounds[5])/2]
    base = mc.group(roots,absolute=True,world=True,name='MP_Placement#')
    mc.xform(base,ws=True,pivots=(0,0,0))
    children = mc.listRelatives(base,children=True,fullPath=True,type='transform')
    mc.move(*[-v for v in pivot],*children,relative=True,worldSpace=True)
    for child in children:
        if not mc.attributeQuery(PART_TAG,node=child,exists=True):
            mc.addAttr(child,longName=PART_TAG,attributeType='bool',hidden=True,defaultValue=True)
    placed = []
    for i,(center,normal) in enumerate(points or [(om.MVector(),UP)]):
        node = base if not i else mc.duplicate(base,rr=True,name='MP_Placement#')[0]
        rot = UP.rotateTo(normal).asEulerRotation()
        mc.xform(node,translation=list(center*units()),rotation=[math.degrees(v) for v in rot],
                 scale=(scale,)*3)
        placed.append('|' + node.lstrip('|'))
    mc.select(placed,replace=True)
    return placed


class ScaleLabel(W.QLabel):
    def __init__(self,owner):
        super().__init__('Масштаб')
        self.owner = owner
        self.setCursor(Qt.SizeHorCursor)
        self.setToolTip('Тяните ЛКМ для изменения масштаба')
        self.start = None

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
    def __init__(self,owner,roots,editing=False):
        super().__init__(owner)
        self.owner = owner
        self.roots = roots
        self.original = [mc.xform(r,q=True,matrix=True,os=True) for r in roots] if editing else None
        self.canvas = self.drag = None
        self.last_surface = None
        self.handles = []
        self.plane = G.QPolygonF()
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.tick)
        if not mc.about(batch=True):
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
        self.deleteLater()

    def asset_frame(self):
        m = mc.xform(self.roots[0],q=True,matrix=True,ws=True)
        u,n,v = [om.MVector(m[i:i+3]).normal() for i in (0,4,8)]
        c = om.MVector(m[12:15])/units()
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
        if self.owner.session is not None and not self.active():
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
        elif kind.startswith('offset'):
            a,b = next(shape for key,shape in self.handles if key==kind)
            axis = (b-a)/54
            c += n*((delta.x()*axis.x()+delta.y()*axis.y())*radius/68*(1 if kind=='offset+' else -1))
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
        axes = [a.rotateBy(q)*k for a in (u,n,v)]
        mc.xform(self.roots[0],ws=True,matrix=[value for a in axes for value in (*a,0)]+[* (c*units()),1])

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
        for name,shape in self.handles:
            if name=='scale':
                match = shape.contains(pt)
            else:
                match = any(distance((pt.x(),pt.y()),(a.x(),a.y()),(b.x(),b.y()))<9 for a,b in zip(shape,shape[1:]))
            if match:
                kind = name
                break
        frame = self.asset_frame()
        initial = self.plane_point(pt,*frame[:2]) if self.plane.containsPoint(pt,Qt.OddEvenFill) or kind=='rotate' else None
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
        self.menu_btn.setToolTip('Поиск, папки и настройки')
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
        self.search.setPlaceholderText('Поиск по библиотеке')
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
        line.addWidget(self.scale_label,1)
        self.factor = W.QDoubleSpinBox()
        self.factor.setRange(.0001,10000)
        self.factor.setDecimals(4)
        self.factor.setKeyboardTracking(False)
        self.factor.setSingleStep(.05)
        self.factor.setValue(mc.optionVar(q=SCALE_KEY) if mc.optionVar(exists=SCALE_KEY) else 1)
        self.factor.valueChanged.connect(self.live_scale)
        self.factor.setToolTip('Масштаб при импорте')
        self.factor.setFixedWidth(134)
        line.addWidget(self.factor)
        button(left,'Редактировать выделенное',self.edit_selected)
        button(left,'+   Добавить в библиотеку',self.begin)
        panel = page()
        self.preview = W.QLabel('Выделите меш в Maya')
        self.preview.setFixedHeight(172)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet('background:#292929;border-radius:8px')
        panel.addWidget(self.preview)
        self.target = W.QLabel()
        panel.addWidget(self.target)
        form = W.QFormLayout()
        panel.addLayout(form)
        self.name = W.QLineEdit()
        form.addRow('Имя',self.name)
        self.align = W.QComboBox()
        self.align.addItems(['Как в сцене','Центр в ноль','Основание на Y = 0','Гранью вниз'])
        self.align.setCurrentIndex(2)
        align_row = W.QHBoxLayout()
        self.align.setMinimumContentsLength(8)
        self.align.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.align.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        align_row.addWidget(self.align,1)
        apply_btn = button(align_row,'Применить',self.align_selection)
        apply_btn.setToolTip('Выровнять выделение в сцене · Ctrl+Z для отмены')
        form.addRow('Выравнивание',align_row)
        self.neutral = W.QCheckBox('Заменить материалы на Lambert')
        panel.addWidget(self.neutral)
        panel.addStretch()
        button(panel,'Обновить превью выделения',self.prepare)
        actions = row(panel)
        button(actions,'Назад',self.back)
        button(actions,'Сохранить в библиотеку',self.export)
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
            raise ValueError('Выделите один меш из библиотеки в сцене')
        mc.select(roots,replace=True)
        self.sync_scale(roots[0])
        self.session = Placement(self,roots,editing=True)
        self.status.setText('Правка   ·   Enter — готово   ·   Esc — отменить')

    def live_scale(self,k):
        mc.optionVar(fv=(SCALE_KEY,k))
        if self.session and self.session.active():
            for node in self.session.roots:
                mc.setAttr(node+'.scale',k,k,k,type='double3')

    def finish(self):
        session,self.session = self.session,None
        if session:
            session.stop()
            self.status.setText('Двойной клик — добавить или заменить')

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
        menu.addAction('Поиск',search)
        menu.addAction('Обновить',self.refresh)
        menu.addSeparator()
        menu.addAction('Новый раздел',lambda:self.add(0))
        menu.addAction('Новая категория',lambda:self.add(1))
        menu.addAction('Выбрать папку Hub…',self.choose)
        menu.exec(G.QCursor.pos())

    def context(self,pos):
        item = self.grid.itemAt(pos)
        if not item:
            return
        self.grid.setCurrentItem(item)
        menu = W.QMenu(self)
        for i in range(self.format.count()):
            action = menu.addAction('Импортировать '+self.format.itemText(i))
            action.triggered.connect(lambda checked=False,index=i:self.import_as(index))
        menu.exec(G.QCursor.pos())

    def import_as(self,index):
        self.format.setCurrentIndex(index)
        self.load()

    def begin(self):
        self.finish()
        if not self.folder():
            self.status.setText('Сначала создайте категорию через ⋯')
            return
        self.dismiss()
        self.align.setCurrentIndex(2)
        self.name.clear()
        self.preview.setText('Выделите меш в Maya')
        self.pages.setCurrentIndex(1)
        self.menu_btn.hide()
        self.heading.setText('Добавить в библиотеку')
        if mc.ls(sl=True):
            self.prepare()
        else:
            self.status.setText('Выделите меш и обновите превью')

    def back(self):
        self.pages.setCurrentIndex(0)
        self.menu_btn.show()
        self.heading.setText('Asset Library')
        self.status.setText('Двойной клик — добавить или заменить')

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
                index = bar.addTab(path.name.replace('&','&&'))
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
        path = W.QFileDialog.getExistingDirectory(self,'Папка Hub',str(self.root))
        if path:
            self.root = Path(path)
            mc.optionVar(sv=(OPT,path))
            self.refresh()

    def add(self,i):
        parent = self.root if not i else self.folder(0)
        if not parent:
            self.status.setText('Сначала создайте раздел')
            return
        name,ok = W.QInputDialog.getText(self,'Новая папка','Имя')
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
        self.target.setText('Папка  ›  '+(str(folder.relative_to(self.root)) if folder else 'выберите категорию'))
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
        self.status.setText(f'{self.grid.count()} из {len(self.records)}   ·   Двойной клик — импорт')

    def display(self,pix):
        self.preview.setPixmap(pix.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    def inspect(self,*args):
        self.format.clear()
        item = self.grid.currentItem()
        if item:
            mesh,img,files = item.data(Qt.UserRole)
            self.format.addItems([e[1:].upper() for e in mesh])
            self.status.setText(item.text()+'   ·   '+(' / '.join(e[1:].upper() for e in mesh) or 'Нет модели'))

    @guard
    def align_selection(self):
        apply_alignment(self.align.currentIndex())
        self.align.setCurrentIndex(0)
        self.prepare()

    @guard
    def load(self):
        self.dismiss()
        self.finish()
        points = targets()
        replace = [] if points else selected_assets()
        if any(mc.referenceQuery(r,isNodeReferenced=True) or mc.lockNode(r,q=True,lock=True)[0] for r in replace):
            raise ValueError('Нельзя заменить заблокированный меш или ссылку')
        with action('Asset Library replace' if replace else 'Asset Library import'):
            self.insert(points,replace)

    def insert(self,points,replace=()):
        item = self.grid.currentItem()
        if not item or not self.format.count():
            return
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
            raise ValueError('Файл не добавил полигональную геометрию')
        placed = place_nodes(nodes,points,self.factor.value())
        if replace:
            mark_asset(placed[0],file.stem)
            replace_assets(replace,placed[0],file.stem)
            self.sync_scale(replace[0])
            self.session = Placement(self,replace,editing=True)
            self.status.setText('Замена · Ctrl+Z — вернуть прежний меш')
            return
        for root in placed:
            mark_asset(root,file.stem)
        self.session = Placement(self,placed)
        self.status.setText(f'{len(placed)} шт.   ·   Enter — готово   ·   Esc — отменить')

    @guard
    def prepare(self):
        data,box = snapshot(self.align.currentIndex())
        image = render(data)
        self.display(G.QPixmap.fromImage(image))
        if not self.name.text():
            self.name.setText(data[0][0].fullPathName().split('|')[-2].split(':')[-1])
        self.status.setText(f'{len(data)} меш.   ·   {box.width:.3g} × {box.height:.3g} × {box.depth:.3g} см')
        return data,image

    @guard
    def export(self):
        folder = self.folder()
        if not folder:
            raise ValueError('Сначала создайте категорию')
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
        self.status.setText('Сохранено в '+str(folder/name)+'.ma')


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
