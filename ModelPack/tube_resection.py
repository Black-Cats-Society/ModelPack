# -*- coding: utf-8 -*-
"""
tube_resection.py  —  Maya 2027  (Model Pack toolbox)

A single toolbox that groups the Model Pack tools:

  * Model Pack   : Combine, Separate, Extract/Detach Faces, Mirror, Mirror Dup,
                   interactive Clone Slide and Slide Bevel.
  * Angle Select : select edges whose polygon angle >= a threshold.
  * Resect Tube  : change the cross-section side count of a swept tube / hose
                   with clean grid topology, preserving shape and UV layout.

Resect Tube spec:
  * Section  : angular even -> clean regular N-gon (radius sampled from the
               original contour by angle, so ovality / varying radius survive).
  * UV       : preserve current layout, read per face-corner (several shells
               along the length are kept); seam stays in place.
  * Caps     : auto -> open end stays open, capped end rebuilt as an N-gon;
               a closed-loop tube is supported (no caps).

Usage:
    import tube_resection
    tube_resection.launch_toolbox()

Tool settings open below the main buttons.
For Resect Tube, select a tube mesh (or a length-wise seam edge loop).
The seam is found from UV cuts, then topology, when no edges are selected.
Shift + right drag in the viewport edits the side count. A new mesh
"<name>_resect" is created; the original is hidden. The optional Delete
original flag bakes the result and removes the source when the tool finishes.
"""

import os
import math
import importlib
import sys

import maya.api.OpenMaya as om
import maya.cmds as cmds
import maya.mel as mel
from json import dumps as quote_mel_string
from slide_for_maya import ui as slide_ui
from slide_for_maya.core import _mesh_fn
from model_pack_bevel import ui as gesture_bevel_ui
from model_pack_bevel import unbevel as unbevel_ui
from model_pack_bevel import bevel_detection
from model_pack_selection import ui as selection_ui
from model_pack_linear_shift import ui as linear_shift_ui
import model_pack_hard_edges as hard_edges
import model_pack_nonplanar_hp
import model_pack_retop
import model_pack_lp_maker
import model_pack_surface_fit_ui
import model_pack_recurve
import model_pack_curve_mesh
import model_pack_fast_draft
import model_pack_pencil_curve
from model_pack_theme import create_tool_palette, show_cursor_panel
import model_pack_curve_editor
import model_pack_floater_pattern
import model_pack_duplicator
import model_pack_assets
import model_pack_intersection_curve as weld_tool
import model_pack_offset
import model_pack_quad_dome
import model_pack_conform_lattice
import model_pack_floater
import model_pack_crease
import model_pack_auto_merge
from model_pack_tool_panels import ToolPanels,EDITABLE

try:
    from PySide6 import QtWidgets, QtCore, QtGui
    UniversalActionGroup = QtGui.QActionGroup
except ImportError:
    from PySide2 import QtWidgets, QtCore, QtGui
    UniversalActionGroup = QtWidgets.QActionGroup

WORKSPACE_WINDOW_NAME = "ModelPackToolboxUI"
WINDOW_MODE_OPTION = "ModelPack_WindowMode"
WINDOW_DOCKED = "docked"
WINDOW_FLOATING = "floating"


def get_maya_main_window():
    for widget in QtWidgets.QApplication.topLevelWidgets():
        if QtCore.QObject.objectName(widget) == 'MayaWindow':
            return widget
    return None


# --------------------------------------------------------------------------- #
#  small vector helpers (plain tuples, no numpy dependency)
# --------------------------------------------------------------------------- #
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _norm(a):
    return math.sqrt(_dot(a, a))


def _normalize(a):
    n = _norm(a)
    if n < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / n, a[1] / n, a[2] / n)


def _dist(a, b):
    return _norm(_sub(a, b))


def _centroid(pts):
    n = len(pts)
    sx = sy = sz = 0.0
    for p in pts:
        sx += p[0]; sy += p[1]; sz += p[2]
    return (sx / n, sy / n, sz / n)


def _newell(pts):
    """Robust polygon normal (works for non-planar rings on bends)."""
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        c = pts[i]
        d = pts[(i + 1) % n]
        nx += (c[1] - d[1]) * (c[2] + d[2])
        ny += (c[2] - d[2]) * (c[0] + d[0])
        nz += (c[0] - d[0]) * (c[1] + d[1])
    return (nx, ny, nz)


def _perp(n):
    """Some vector perpendicular to n."""
    a = (1.0, 0.0, 0.0)
    if abs(_dot(n, a)) > 0.9:
        a = (0.0, 1.0, 0.0)
    return _normalize(_cross(n, a))


def _avg(vals):
    return sum(vals) / len(vals) if vals else 0.0


def _interp1d(x, xs, ys):
    """Piecewise linear over ascending xs."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            dx = xs[i] - xs[i - 1]
            t = (x - xs[i - 1]) / dx if dx > 1e-12 else 0.0
            return ys[i - 1] + t * (ys[i] - ys[i - 1])
    return ys[-1]


def _interp_angle(th, aa2, rr2):
    lo = aa2[0]
    while th < lo:
        th += 2.0 * math.pi
    while th >= lo + 2.0 * math.pi:
        th -= 2.0 * math.pi
    return _interp1d(th, aa2, rr2)


# --------------------------------------------------------------------------- #
#  mesh data container + topology walk
# --------------------------------------------------------------------------- #
class _MeshData(object):
    def __init__(self, dag,matrix=None):
        self.dag = dag
        self.fn = om.MFnMesh(dag)

        pts = self.fn.getPoints(om.MSpace.kWorld if isinstance(dag,om.MDagPath) else om.MSpace.kObject)
        if matrix is not None:pts=[p*matrix for p in pts]
        self.P = [(pts[i].x, pts[i].y, pts[i].z) for i in range(len(pts))]

        counts, connects = self.fn.getVertices()
        self.faceVerts = []
        idx = 0
        for c in counts:
            self.faceVerts.append([connects[idx + t] for t in range(c)])
            idx += c

        # edge -> set(faceId)
        self.edgeFaces = {}
        for fid, fv in enumerate(self.faceVerts):
            k = len(fv)
            for t in range(k):
                a = fv[t]
                b = fv[(t + 1) % k]
                key = (a, b) if a < b else (b, a)
                self.edgeFaces.setdefault(key, set()).add(fid)

        # vertex -> set(neighbours)
        self.vertNbrs = {}
        for (a, b) in self.edgeFaces:
            self.vertNbrs.setdefault(a, set()).add(b)
            self.vertNbrs.setdefault(b, set()).add(a)

        # per-face-corner UV: faceCornerUV[faceId][vertexId] = (u, v).
        # Reading UVs per corner (not per vertex) preserves every UV cut,
        # including several shells split along the tube length.
        self.faceCornerUV = [dict() for _ in self.faceVerts]
        try:
            uArr, vArr = self.fn.getUVs()
            uvCounts, uvIds = self.fn.getAssignedUVs()
            ptr = 0
            for fid, fv in enumerate(self.faceVerts):
                k = uvCounts[fid] if fid < len(uvCounts) else 0
                for t in range(k):
                    self.faceCornerUV[fid][fv[t]] = (uArr[uvIds[ptr + t]],
                                                     vArr[uvIds[ptr + t]])
                ptr += k
        except Exception:
            pass

    def edge_faces(self, a, b):
        key = (a, b) if a < b else (b, a)
        return self.edgeFaces.get(key, set())

    def is_open_ring(self, ring_ids):
        a, b = ring_ids[0], ring_ids[1]
        return len(self.edge_faces(a, b)) <= 1


def _order_seam(md, seam_edge_ids):
    """
    Ordered rail of seam vertices (one per ring).
    Returns (rail, closed). `closed` is True for a closed-loop tube (the seam
    is a closed edge loop with no endpoints); rail then holds M unique verts
    without repeating the start.
    """
    itEdge = om.MItMeshEdge(md.dag)
    pairs = []
    for eid in seam_edge_ids:
        itEdge.setIndex(eid)
        pairs.append((itEdge.vertexId(0), itEdge.vertexId(1)))

    adj = {}
    for a, b in pairs:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)

    endpoints = [v for v, nb in adj.items() if len(nb) == 1]
    if len(endpoints) == 2:
        closed = False
        start = min(endpoints)
    elif len(endpoints) == 0:
        closed = True
        start = min(adj.keys())
    else:
        raise RuntimeError(
            u"Шов должен быть цельным продольным лупом рёбер "
            u"(найдено свободных концов: {}).".format(len(endpoints)))

    rail = [start]
    prev, cur = None, start
    guard = 0
    while True:
        nxts = [x for x in adj[cur] if x != prev]
        if not nxts:
            break
        nxt = nxts[0]
        if nxt == start:          # closed loop wrapped back
            break
        rail.append(nxt)
        prev, cur = cur, nxt
        guard += 1
        if guard > len(pairs) + 4:
            break

    expect = len(pairs) if closed else len(pairs) + 1
    if len(rail) != expect:
        raise RuntimeError(u"Не удалось упорядочить шов (ветвление?).")
    return rail, closed


def _march_band(md, v0, v1, ref):
    """
    Walk one ring-band (strip between two adjacent rings), starting from the
    seam rail edge (v0, v1) using `ref` (ring_j col_1) to pick winding.
    Returns (bottom_columns, top_columns, band_faces); band_faces[i] is the
    quad between column i and column i+1 (wrap), N faces total.
    """
    faces = md.edge_faces(v0, v1)
    F = None
    for f in faces:
        if ref in md.faceVerts[f]:
            F = f
            break
    if F is None:
        raise RuntimeError(u"Не найдена стартовая грань для обхода кольца.")

    bot, top = [v0], [v1]
    band_faces = []
    curE = (v0, v1)
    curF = F
    guard = 0
    while True:
        band_faces.append(curF)
        fv = md.faceVerts[curF]
        if len(fv) != 4:
            raise RuntimeError(u"Тело трубы должно быть из квадов (найден "
                               u"{}-угольник).".format(len(fv)))
        k = 4
        i0 = fv.index(curE[0])
        n0a, n0b = fv[(i0 - 1) % k], fv[(i0 + 1) % k]
        b1 = n0a if n0a != curE[1] else n0b
        i1 = fv.index(curE[1])
        n1a, n1b = fv[(i1 - 1) % k], fv[(i1 + 1) % k]
        t1 = n1a if n1a != curE[0] else n1b

        if b1 == v0:
            break
        bot.append(b1)
        top.append(t1)

        nf = [f for f in md.edge_faces(b1, t1) if f != curF]
        if not nf:
            raise RuntimeError(u"Обрыв ряда при обходе (не grid-топология).")
        curF = nf[0]
        curE = (b1, t1)
        guard += 1
        if guard > 100000:
            raise RuntimeError(u"Переполнение обхода кольца.")
    return bot, top, band_faces


def _extract_rings(md, rail, closed):
    """
    Return (rings, bands, N).
      rings : list of M rings, each a list of N vertex ids (consistent columns).
      bands : list of tuples (bot_ids, top_ids, band_faces); M-1 for an open
              tube, M for a closed-loop tube (last band wraps ring M-1 -> 0).
    """
    M = len(rail)
    if M < 2:
        raise RuntimeError(u"Слишком мало колец.")

    # Derive the winding reference from an actual quad face on the first seam
    # edge, so the march's start face is guaranteed to exist even when the seam
    # endpoint vertex carries extra edges (bevels / cap transitions).
    quad_faces = [f for f in md.edge_faces(rail[0], rail[1])
                  if len(md.faceVerts[f]) == 4]
    if not quad_faces:
        raise RuntimeError(u"Первое ребро шва не граничит с квад-гранью тела "
                           u"(торец/бевел на конце шва?). Начни шов с ровного "
                           u"участка трубы.")
    fv0 = md.faceVerts[quad_faces[0]]
    k0 = len(fv0)
    i0 = fv0.index(rail[0])
    cand = (fv0[(i0 - 1) % k0], fv0[(i0 + 1) % k0])
    ref = cand[0] if cand[0] != rail[1] else cand[1]

    nbands = M if closed else M - 1
    bands = []
    for j in range(nbands):
        v0 = rail[j]
        v1 = rail[(j + 1) % M]
        bot, top, band_faces = _march_band(md, v0, v1, ref)
        bands.append((bot, top, band_faces))
        ref = top[1]  # ring col_1 for next band

    if closed:
        rings = [bands[j][0] for j in range(nbands)]
    else:
        rings = [bands[0][0]] + [b[1] for b in bands]

    N = len(rings[0])
    for r in rings:
        if len(r) != N:
            raise RuntimeError(u"Кольца имеют разное число вершин "
                               u"(не однородная grid-топология).")
    return rings, bands, N


# --------------------------------------------------------------------------- #
#  per-ring resample (geometry) + UV source arrays
# --------------------------------------------------------------------------- #
def _resample_ring_geo(md, ring_ids, Mt):
    Pn = [md.P[v] for v in ring_ids]
    C = _centroid(Pn)
    n = _normalize(_newell(Pn))
    if _norm(n) < 1e-9:
        n = (0.0, 1.0, 0.0)

    d0 = _sub(Pn[0], C)
    d0p = _sub(d0, _scale(n, _dot(d0, n)))
    if _norm(d0p) < 1e-9:
        d0p = _perp(n)
    u = _normalize(d0p)
    v = _cross(n, u)

    ang, rad = [], []
    for p in Pn:
        d = _sub(p, C)
        du, dv = _dot(d, u), _dot(d, v)
        ang.append(math.atan2(dv, du))
        rad.append(math.hypot(du, dv))

    pairs = sorted(zip(ang, rad))
    aa = [p[0] for p in pairs]
    rr = [p[1] for p in pairs]
    aa2 = aa + [aa[0] + 2.0 * math.pi]
    rr2 = rr + [rr[0]]

    newP = []
    for i in range(Mt):
        th = 2.0 * math.pi * i / Mt
        R = _interp_angle(th, aa2, rr2)
        pos = _add(C, _add(_scale(u, R * math.cos(th)),
                           _scale(v, R * math.sin(th))))
        newP.append(pos)
    return newP, C


def _edge_uv(md, ring_ids, band_faces):
    """
    Source UV samples along one side of a band, read per face-corner so that
    every shell cut and the around-seam are preserved exactly.
    Returns (xs, us, vs) as open polylines of length N+1 (seam doubled).
      xs : arc-length fraction around the ring (from source geometry), 0..1.
    """
    N = len(ring_ids)
    Pn = [md.P[v] for v in ring_ids]
    seg = [_dist(Pn[i], Pn[(i + 1) % N]) for i in range(N)]
    total = sum(seg) or 1.0
    xs = [0.0] * N
    acc = 0.0
    for i in range(1, N):
        acc += seg[i - 1]
        xs[i] = acc / total
    xs.append(1.0)

    us, vs = [], []
    for i in range(N):
        uv = md.faceCornerUV[band_faces[i]].get(ring_ids[i], (0.0, 0.0))
        us.append(uv[0])
        vs.append(uv[1])
    # seam high = the wrap corner (column 0) of the last band face
    uvh = md.faceCornerUV[band_faces[N - 1]].get(ring_ids[0], (us[0], vs[0]))
    us.append(uvh[0])
    vs.append(uvh[1])
    return xs, us, vs


def _cap_boundary_uv(md, ring_ids, band_faces_of_ring):
    """
    UV of the original cap boundary, one per ring column, read from the
    cap-side faces (the face on each ring edge that is not the body band face).
    Works for a single n-gon cap or a fan to a center vertex. None if uncapped.
    """
    N = len(ring_ids)
    capUV = [None] * N
    for k in range(N):
        a = ring_ids[k]
        b = ring_ids[(k + 1) % N]
        others = [f for f in md.edge_faces(a, b) if f != band_faces_of_ring[k]]
        if not others:
            return None
        uv = md.faceCornerUV[others[0]].get(a)
        if uv is None:
            return None
        capUV[k] = uv
    return capUV


def _arcfracs(newP):
    Mt = len(newP)
    seg = [_dist(newP[i], newP[(i + 1) % Mt]) for i in range(Mt)]
    tot = sum(seg) or 1.0
    f = [0.0] * Mt
    acc = 0.0
    for i in range(1, Mt):
        acc += seg[i - 1]
        f[i] = acc / tot
    return f


# --------------------------------------------------------------------------- #
#  build the new mesh
# --------------------------------------------------------------------------- #
def _resection_data(dag, seam_edge_ids, target_sides, progress_cb=None,matrix=None,length_segments=0,reduction_angle=None,extra_loops=0,triangulate_caps=False):
    if target_sides < 3:
        raise RuntimeError(u"Target sides должно быть >= 3.")

    md = _MeshData(dag,matrix)
    rail, closed = _order_seam(md, seam_edge_ids)
    rings, bands, N = _extract_rings(md, rail, closed)
    M = len(rings)
    nbands = len(bands)      # M-1 for open tube, M for a closed loop
    Mt = target_sides

    if progress_cb:
        progress_cb(5)

    # resample every ring geometry
    rings_new = []
    centroids = []
    for j in range(M):
        newP, C = _resample_ring_geo(md, rings[j], Mt)
        rings_new.append(newP)
        centroids.append(C)
        if progress_cb:
            progress_cb(5 + int(60.0 * (j + 1) / M))

    # source UV along both sides of every band (per-corner -> shell-safe)
    bot_edges = []
    top_edges = []
    for j in range(nbands):
        bot_ids, top_ids, band_faces = bands[j]
        bot_edges.append(_edge_uv(md, bot_ids, band_faces))
        top_edges.append(_edge_uv(md, top_ids, band_faces))

    original_rings,original_bands=rings,bands
    stations=None
    if reduction_angle is not None:
        from model_pack_tube import angle_samples,add_samples
        source_profiles=[[md.P[v] for v in ring] for ring in rings]
        stations=angle_samples(source_profiles,reduction_angle,closed)
        if extra_loops:stations=add_samples(source_profiles,stations,extra_loops,closed)
    elif extra_loops:
        from model_pack_tube import add_samples
        stations=add_samples(rings_new,[float(i) for i in range(M)],extra_loops,closed)
    elif length_segments and length_segments!=nbands:
        from model_pack_tube import longitudinal_samples
        length_segments=max(3 if closed else 1,min(1024,int(length_segments)))
        stations=longitudinal_samples(rings_new,length_segments,closed)
    if stations is not None and stations!=[float(i) for i in range(M)]:
        length_segments=len(stations) if closed else len(stations)-1
        old_rings=rings_new;old_count=M;old_bands=nbands
        def station(s):
            j=min(old_bands-1,max(0,int(s)))
            return j,max(0.,min(1.,s-j))
        def point_at(s,i):
            j,t=station(s)
            a,b=old_rings[j][i],old_rings[(j+1)%old_count][i]
            return tuple((1-t)*a[k]+t*b[k] for k in range(3))
        def uv_at(s,end=False):
            j,t=station(s)
            if end and t<1e-10 and j>0:j-=1;t=1.
            bx,bu,bv=bot_edges[j];tx,tu,tv=top_edges[j]
            fractions=[i/Mt for i in range(Mt+1)]
            return (fractions,
                    [(1-t)*_interp1d(f,bx,bu)+t*_interp1d(f,tx,tu) for f in fractions],
                    [(1-t)*_interp1d(f,bx,bv)+t*_interp1d(f,tx,tv) for f in fractions])
        new_bot=[uv_at(stations[j]) for j in range(length_segments)]
        new_top=[uv_at(stations[j+1] if j+1<len(stations) else float(old_bands),True) for j in range(length_segments)]
        M=length_segments if closed else length_segments+1;nbands=length_segments
        rings_new=[[point_at(stations[j],i) for i in range(Mt)] for j in range(M)]
        centroids=[_centroid(ring) for ring in rings_new]
        bot_edges,top_edges=new_bot,new_top

    fnew = [_arcfracs(rings_new[j]) for j in range(M)]

    # --- winding sign (outward normals) --------------------------------- #
    a0, a1 = rings_new[0][0], rings_new[0][1]
    b0, b1 = rings_new[1][0], rings_new[1][1]
    fcenter = _centroid([a0, a1, b1, b0])
    axis = _centroid([centroids[0], centroids[1]])
    ncand = _cross(_sub(a1, a0), _sub(b0, a0))
    reference=_newell([md.P[v] for v in md.faceVerts[original_bands[0][2][0]]])
    flip = _dot(ncand, reference) < 0.0

    def vid(j, i):
        return j * Mt + i

    # --- vertex positions ----------------------------------------------- #
    verts = om.MFloatPointArray()
    for j in range(M):
        for i in range(Mt):
            p = rings_new[j][i]
            verts.append(om.MFloatPoint(p[0], p[1], p[2]))

    # --- faces + per-corner UVs ----------------------------------------- #
    polyCounts = []
    polyConnects = []
    uvIds = []
    uPool = []
    vPool = []

    def push_uv(u, v):
        uPool.append(u)
        vPool.append(v)
        return len(uPool) - 1

    for j in range(nbands):
        jt = (j + 1) % M      # top ring index (wraps for a closed loop)
        bxs, bus, bvs = bot_edges[j]
        txs, tus, tvs = top_edges[j]
        fb = fnew[j]
        ft = fnew[jt]
        for i in range(Mt):
            i1 = (i + 1) % Mt
            fbi = fb[i]
            fbi1 = 1.0 if i == Mt - 1 else fb[i + 1]
            fti = ft[i]
            fti1 = 1.0 if i == Mt - 1 else ft[i + 1]
            bl = (_interp1d(fbi, bxs, bus), _interp1d(fbi, bxs, bvs))
            br = (_interp1d(fbi1, bxs, bus), _interp1d(fbi1, bxs, bvs))
            tr = (_interp1d(fti1, txs, tus), _interp1d(fti1, txs, tvs))
            tl = (_interp1d(fti, txs, tus), _interp1d(fti, txs, tvs))
            if not flip:
                g = [vid(j, i), vid(j, i1), vid(jt, i1), vid(jt, i)]
                cuv = [bl, br, tr, tl]
            else:
                g = [vid(j, i), vid(jt, i), vid(jt, i1), vid(j, i1)]
                cuv = [bl, tl, tr, br]
            polyCounts.append(4)
            polyConnects.extend(g)
            for (uu, vv) in cuv:
                uvIds.append(push_uv(uu, vv))
        if progress_cb:
            progress_cb(65 + int(20.0 * (j + 1) / nbands))

    # --- caps (auto) ---------------------------------------------------- #
    cap_face_ids = []   # indices of cap polygons (appended last)

    def add_cap(j, neighbor_j, band_faces_of_ring):
        ringP = rings_new[j]
        C = centroids[j]
        Cn = centroids[neighbor_j]
        nn = _normalize(_newell(ringP))
        outdir = _normalize(_sub(C, Cn))
        order = list(range(Mt))
        source_ring=original_rings[0 if j==0 else -1]
        cap_faces=md.edge_faces(source_ring[0],source_ring[1])-set(band_faces_of_ring)
        cap_normal=_newell([md.P[v] for v in md.faceVerts[min(cap_faces)]]) if cap_faces else outdir
        if _dot(nn, cap_normal) < 0.0:
            order = order[::-1]

        # UV ids per new cap vertex (index i), reordered into gc order after.
        cap_uv_ids = [0] * Mt
        capUV = _cap_boundary_uv(md, source_ring, band_faces_of_ring)
        if capUV is not None:
            # preserve original cap UV: sample its boundary by arc fraction
            oldP = [md.P[v] for v in source_ring]
            Nn = len(oldP)
            seg = [_dist(oldP[t], oldP[(t + 1) % Nn]) for t in range(Nn)]
            tot = sum(seg) or 1.0
            xs = [0.0] * Nn
            acc = 0.0
            for t in range(1, Nn):
                acc += seg[t - 1]
                xs[t] = acc / tot
            xs.append(1.0)
            us = [uv[0] for uv in capUV] + [capUV[0][0]]
            vs = [uv[1] for uv in capUV] + [capUV[0][1]]
            f = fnew[j]
            for i in range(Mt):
                cap_uv_ids[i] = push_uv(_interp1d(f[i], xs, us),
                                        _interp1d(f[i], xs, vs))
        else:
            # planar fallback (uncapped source / unreadable cap UV)
            d0 = _sub(ringP[0], C)
            d0p = _sub(d0, _scale(nn, _dot(d0, nn)))
            if _norm(d0p) < 1e-9:
                d0p = _perp(nn)
            uax = _normalize(d0p)
            vax = _cross(nn, uax)
            maxr = max(_dist(p, C) for p in ringP) or 1.0
            for i in range(Mt):
                d = _sub(ringP[i], C)
                du, dv = _dot(d, uax), _dot(d, vax)
                cap_uv_ids[i] = push_uv(0.5 + 0.5 * du / maxr,
                                        0.5 + 0.5 * dv / maxr)

        gc = [vid(j, i) for i in order]
        cap_uv = [cap_uv_ids[i] for i in order]
        corners = [(vertex,i,i,0.) for i,vertex in enumerate(gc)]
        if triangulate_caps:
            from recurve import triangulate_corners
            pieces = triangulate_corners(corners,verts)
        else:
            pieces = [corners]
        for piece in pieces:
            polyCounts.append(len(piece))
            polyConnects.extend(vertex for vertex,_,_,_ in piece)
            uvIds.extend(cap_uv[i] for _,i,_,_ in piece)
            cap_face_ids.append(len(polyCounts)-1)

    if not closed:
        if not md.is_open_ring(original_rings[0]):
            add_cap(0, 1, original_bands[0][2])
        if not md.is_open_ring(original_rings[-1]):
            add_cap(M - 1, M - 2, original_bands[-1][2])

    if progress_cb:
        progress_cb(90)

    # --- create -------------------------------------------------------- #
    output = om.MFnMeshData().create()
    meshFn = om.MFnMesh()
    meshFn.create(verts, polyCounts, polyConnects,parent=output)
    meshFn.setUVs(uPool, vPool)
    meshFn.assignUVs(polyCounts, uvIds)
    meshFn.updateSurface()
    return output,M,N,Mt,cap_face_ids,centroids


def resection(dag_str, seam_edge_ids, target_sides, progress_cb=None):
    sel=om.MSelectionList();sel.add(dag_str);dag=sel.getDagPath(0)
    if dag.node().hasFn(om.MFn.kTransform):dag.extendToShape()
    output,M,N,Mt,cap_face_ids,centroids=_resection_data(dag,seam_edge_ids,target_sides,progress_cb)
    meshFn=om.MFnMesh();meshFn.copy(output)

    newShape = meshFn.name()
    newT = cmds.listRelatives(newShape, parent=True, fullPath=True)[0]

    origShape = dag.fullPathName()
    origT = cmds.listRelatives(origShape, parent=True, fullPath=True)
    base = (origT[0] if origT else origShape).split('|')[-1]
    newT = cmds.rename(newT, base + "_resect")

    # shader from original
    try:
        sgs = cmds.listConnections(origShape, type='shadingEngine') or []
        sg = sgs[0] if sgs else 'initialShadingGroup'
        cmds.sets(newT, e=True, forceElement=sg)
    except Exception:
        pass

    # weld coincident UVs (per-corner UVs -> shared points) while keeping the
    # real cuts (seam + shell borders have non-coincident UVs, so they stay).
    try:
        cmds.polyMergeUV(newT, distance=1e-4, ch=False)
    except Exception:
        pass

    cmds.polySoftEdge(newT, angle=180, ch=False)  # body: all edges soft

    # Caps stay single n-gons; only their boundary edges become hard.
    if cap_face_ids:
        try:
            shp = cmds.listRelatives(newT, shapes=True, fullPath=True,
                                     type="mesh")[0]
            cap_faces = ["%s.f[%d]" % (shp, cf) for cf in cap_face_ids]
            rim = cmds.polyListComponentConversion(cap_faces, ff=True, te=True)
            rim = cmds.filterExpand(rim, sm=32) or []
            if rim:
                cmds.polySoftEdge(rim, angle=0, ch=False)   # harden cap rim
        except Exception:
            pass

    # conform normals + orient outward (robust; independent of build winding,
    # covers body and the n-gon caps)
    try:
        cmds.polyNormal(newT, normalMode=3, ch=False)       # conform consistent
        shp = cmds.listRelatives(newT, shapes=True, fullPath=True,
                                 type="mesh")[0]
        d2 = om.MSelectionList()
        d2.add(shp)
        mfn2 = om.MFnMesh(d2.getDagPath(0))
        nrm = mfn2.getPolygonNormal(0, om.MSpace.kWorld)     # a body face
        p2 = mfn2.getPoints(om.MSpace.kWorld)
        vids0 = mfn2.getPolygonVertices(0)
        cx = sum(p2[v].x for v in vids0) / len(vids0)
        cy = sum(p2[v].y for v in vids0) / len(vids0)
        cz = sum(p2[v].z for v in vids0) / len(vids0)
        ax = (centroids[0][0] + centroids[1][0]) * 0.5
        ay = (centroids[0][1] + centroids[1][1]) * 0.5
        az = (centroids[0][2] + centroids[1][2]) * 0.5
        outward = nrm.x * (cx - ax) + nrm.y * (cy - ay) + nrm.z * (cz - az)
        if outward < 0.0:
            cmds.polyNormal(newT, normalMode=0, ch=False)    # reverse all
    except Exception:
        pass

    cmds.select(newT, r=True)

    if progress_cb:
        progress_cb(100)
    return newT, M, N, Mt


# --------------------------------------------------------------------------- #
#  TOOLBOX BUTTONS AND CONTEXT-MENU OPTION WIDGETS
# --------------------------------------------------------------------------- #
class ModelPackButton(QtWidgets.QPushButton):
    """Draw compact pictograms and captions consistently across Maya styles."""

    _PADDING = 6
    _ICON_COLUMN = 24
    _GAP = 4
    _CUT = 7

    def __init__(self, *args):
        super().__init__(*args)
        self._draw = None   # hover redraw progress of the pictogram, 1.0 while hovered
        self._glint = None  # light sweep across a tool that has just started
        self._motions = {}
        self.toggled.connect(self._started)

    def _frame(self, attr, value, steps):
        # About 24 frames a second: each frame repaints the translucent toolbox window.
        value = round(value * steps) / steps
        if getattr(self, attr) != value:
            setattr(self, attr, value)
            self.update()

    def _tween(self, attr, duration, rest, curve=QtCore.QEasingCurve.OutCubic):
        old = self._motions.pop(attr, None)
        if old is not None:
            old.stop()
        motion = QtCore.QVariantAnimation(self)
        motion.setStartValue(0.0)
        motion.setEndValue(1.0)
        motion.setDuration(duration)
        motion.setEasingCurve(curve)
        steps = max(4, round(duration / 42))
        motion.valueChanged.connect(lambda value, a=attr: self._frame(a, value, steps))
        motion.finished.connect(lambda a=attr: (setattr(self, a, rest), self.update()))
        self._motions[attr] = motion
        motion.start()

    def _paint_tool_motion(self, painter, rect, color):
        motion = getattr(self, '_tool_motion', None)
        if not motion or motion.state() != QtCore.QAbstractAnimation.Running:
            return False
        from model_pack_tool_icons import paint_tool_motion
        paint_tool_motion(painter, rect, color, self.property('toolIcon'), motion)
        return True

    def _started(self, checked):
        if checked and self.objectName() == 'modelPackTool':
            self._tween('_glint', 420, None)

    def event(self, event):
        motion = getattr(self, '_tool_motion', None)
        kind = event.type()
        if motion is not None:
            if kind in (QtCore.QEvent.Leave, QtCore.QEvent.Hide,
                        QtCore.QEvent.EnabledChange, QtCore.QEvent.WindowDeactivate) or (kind == QtCore.QEvent.MouseButtonPress and event.button() == QtCore.Qt.LeftButton):
                motion.stop()
                self.update()
            elif kind == QtCore.QEvent.DynamicPropertyChange and bytes(event.propertyName()) == b'toolIcon':
                motion.setCurrentTime(0)
        if self.objectName() == 'modelPackTool' and self.isEnabled():
            from model_pack_tool_icons import TOOL_MOTION
            if self.property('toolIcon') in TOOL_MOTION:
                if kind == QtCore.QEvent.Enter or (kind == QtCore.QEvent.MouseButtonRelease and self.underMouse()):
                    if motion is None:
                        motion = self._tool_motion = QtCore.QVariantAnimation(self)
                        motion.setStartValue(0.)
                        motion.setEndValue(1.)
                        motion.setLoopCount(-1)
                        motion.setDuration(1600)
                        motion.valueChanged.connect(lambda _: self.update())
                    motion.start()
            elif event.type() == QtCore.QEvent.Enter:
                self._tween('_draw', 1100, 1.0, QtCore.QEasingCurve.InOutSine)
            elif event.type() == QtCore.QEvent.Leave:
                motion = self._motions.pop('_draw', None)
                if motion is not None:
                    motion.stop()
                self._draw = None
                self.update()
        return super().event(event)

    def _paint_tool(self):
        from model_pack_theme import chamfer_path
        from model_pack_tool_icons import tool_pixmap, mix
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        parent = self.parentWidget()
        hue = QtGui.QColor((parent.property('sectionColor') if parent is not None else None) or '#779786')
        enabled, checked = self.isEnabled(), self.isChecked()
        hover = enabled and self.underMouse()
        frame = QtCore.QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        if self.isDown():
            frame.translate(0, 1)
        path = chamfer_path(frame, self._CUT, self._CUT)
        fill = QtGui.QLinearGradient(frame.topLeft(), frame.bottomLeft())
        top, bottom = QtGui.QColor('#34363b'), QtGui.QColor('#2d2f33')
        if checked:
            top, bottom = mix(top, hue, .2), mix(QtGui.QColor('#2a2c30'), hue, .12)
        fill.setColorAt(0, top)
        fill.setColorAt(1, bottom)
        painter.fillPath(path, fill)
        painter.save()
        painter.setClipPath(path)
        # Half of a wide pen survives the clip: a lit band on each chamfer face.
        edge = hue if checked else QtGui.QColor('#8a8e95' if hover else '#4d5056' if enabled else '#3e4046')
        painter.setPen(QtGui.QPen(edge, 3.4))
        cut, (l, t, r, b) = self._CUT, frame.getCoords()
        painter.drawLine(QtCore.QPointF(l, t + cut), QtCore.QPointF(l + cut, t))
        painter.drawLine(QtCore.QPointF(r - cut, b), QtCore.QPointF(r, b - cut))
        if self._glint is not None:
            x = l - 40 + (frame.width() + 80) * self._glint
            sweep = QtGui.QLinearGradient(QtCore.QPointF(x - 22, t), QtCore.QPointF(x + 22, b))
            sweep.setColorAt(0, QtGui.QColor(255, 255, 255, 0))
            sweep.setColorAt(.5, QtGui.QColor(255, 255, 255, 56))
            sweep.setColorAt(1, QtGui.QColor(255, 255, 255, 0))
            painter.fillPath(path, sweep)
        painter.restore()
        contents = frame.toRect().adjusted(self._PADDING, 0, -self._PADDING, 0)
        size = self.iconSize()
        icon_rect = QtCore.QRect(contents.left(), contents.center().y() - size.height() // 2 + 1, size.width(), size.height())
        name, ratio = self.property('toolIcon'), self.devicePixelRatioF()
        if not enabled:
            layers = (tool_pixmap(name, '#6b6e73', size, ratio),)
        elif self._paint_tool_motion(painter, icon_rect, hue.name()):
            layers = ()
        elif self._draw is not None:
            # Hover: a dashed cage, then the section colour traces the pictogram again.
            layers = (tool_pixmap(name, '#8d9197', size, ratio, ghost=True),
                      tool_pixmap(name, hue.name(), size, ratio, progress=self._draw))
        else:
            layers = (tool_pixmap(name, hue.name() if checked else '#c3c6cb', size, ratio),)
        for layer in layers:
            painter.drawPixmap(icon_rect, layer)
        painter.setPen(QtGui.QColor('#ffffff' if hover or checked else '#d9dbde' if enabled else '#7d7d7d'))
        painter.setFont(self.font())
        painter.drawText(contents.adjusted(self._ICON_COLUMN + self._GAP, 0, 0, 0),
                         QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, self.text())
        painter.end()

    def setIcon(self, value):
        if self.property('toolIcon'):
            from model_pack_tool_icons import icon
            value = icon(self.property('toolIcon'))
            if value.cacheKey() == self.icon().cacheKey():
                return  # periodic syncs re-set the same icon; skip the repaint
        super().setIcon(value)

    def sizeHint(self):
        size = super().sizeHint()
        width = (self.fontMetrics().horizontalAdvance(self.text()) + self._ICON_COLUMN
                 + self._GAP + 2 * self._PADDING)
        size.setWidth(max(size.width(), width))
        return size

    def paintEvent(self, event):
        if self.property('iconGrid'):
            from model_pack_icon_view import paint_icon
            return paint_icon(self)
        if self.objectName() == 'modelPackTool' and self.property('toolIcon'):
            return self._paint_tool()
        option = QtWidgets.QStyleOptionButton()
        self.initStyleOption(option)
        caption, icon = option.text, QtGui.QIcon(option.icon)
        option.text = ""
        option.icon = QtGui.QIcon()
        if self.isChecked():option.palette.setColor(QtGui.QPalette.ButtonText, QtGui.QColor('#e5e9e7'))
        painter = QtWidgets.QStylePainter(self)
        painter.drawControl(QtWidgets.QStyle.CE_PushButton, option)
        contents = self.rect().adjusted(self._PADDING, 0, -self._PADDING, 0)
        if option.state & QtWidgets.QStyle.State_Sunken:
            contents.translate(self.style().pixelMetric(QtWidgets.QStyle.PM_ButtonShiftHorizontal, option, self),
                               self.style().pixelMetric(QtWidgets.QStyle.PM_ButtonShiftVertical, option, self))
        icon_rect = QtCore.QRect(contents.left(), contents.center().y() - self.iconSize().height() // 2,
                                 self.iconSize().width(), self.iconSize().height())
        mode = QtGui.QIcon.Normal if self.isEnabled() else QtGui.QIcon.Disabled
        state = QtGui.QIcon.On if self.isChecked() else QtGui.QIcon.Off
        icon.paint(painter, icon_rect, QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, mode, state)
        text_rect = contents.adjusted(self._ICON_COLUMN + self._GAP, 0, 0, 0)
        self.style().drawItemText(painter, text_rect, QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
                                  option.palette, self.isEnabled(), caption, QtGui.QPalette.ButtonText)


class MirrorMenuWidget(QtWidgets.QWidget):
    def __init__(self, parent_tool=None, parent=None, is_duplicate=False):
        super(MirrorMenuWidget, self).__init__(parent)
        self.parent_tool = parent_tool
        self.is_duplicate = is_duplicate
        self.build_ui()

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        axis_layout = QtWidgets.QHBoxLayout()
        axis_layout.setSpacing(2)
        self.bg_axis = QtWidgets.QButtonGroup(self)
        for i, ax in enumerate(["X", "Y", "Z"]):
            btn = QtWidgets.QPushButton(ax)
            btn.setCheckable(True)
            btn.setMinimumHeight(24)
            self.bg_axis.addButton(btn, i)
            axis_layout.addWidget(btn)
        layout.addLayout(axis_layout)

        space_layout = QtWidgets.QHBoxLayout()
        space_layout.setSpacing(2)
        self.bg_space = QtWidgets.QButtonGroup(self)
        for i, sp in enumerate(["World", "Local"]):
            btn = QtWidgets.QPushButton(sp)
            btn.setCheckable(True)
            btn.setMinimumHeight(24)
            self.bg_space.addButton(btn, i)
            space_layout.addWidget(btn)
        layout.addLayout(space_layout)

        if not self.is_duplicate:
            row=QtWidgets.QHBoxLayout();row.addWidget(QtWidgets.QLabel('Сварка',self))
            self.threshold=QtWidgets.QDoubleSpinBox(self);self.threshold.setRange(0,1000000)
            self.threshold.setDecimals(6);self.threshold.setKeyboardTracking(False)
            self.threshold.setValue(float(cmds.optionVar(q='ModelPack_MirrorThreshold')))
            self.threshold.valueChanged.connect(self.on_threshold_changed)
            row.addWidget(self.threshold);layout.addLayout(row)

        c_axis = cmds.optionVar(q="ModelPack_MirrorAxis")
        self._axis = c_axis
        self._direction = (cmds.optionVar(q="ModelPack_MirrorDirection")
                           if cmds.optionVar(exists="ModelPack_MirrorDirection") else 0)
        if self.bg_axis.button(c_axis):
            self.bg_axis.button(c_axis).setChecked(True)
        self._sync_axis_labels()
        c_space = cmds.optionVar(q="ModelPack_MirrorSpace")
        if self.bg_space.button(c_space):
            self.bg_space.button(c_space).setChecked(True)

        self.bg_axis.idClicked.connect(self.on_axis_changed)
        self.bg_space.idClicked.connect(self.on_space_changed)

    def on_axis_changed(self, idx):
        if not self.is_duplicate:
            self._direction = 1 - self._direction if idx == self._axis else 0
            cmds.optionVar(intValue=("ModelPack_MirrorDirection", self._direction))
        self._axis = idx
        cmds.optionVar(intValue=("ModelPack_MirrorAxis", idx))
        self._sync_axis_labels()
        self._notify()

    def _sync_axis_labels(self):
        for idx, axis in enumerate(("X", "Y", "Z")):
            negative = not self.is_duplicate and idx == self._axis and self._direction == 1
            button = self.bg_axis.button(idx)
            button.setText(("-" if negative else "") + axis)
            if not self.is_duplicate:
                destination = ("-" if negative else "+") + axis
                source = ("+" if negative else "-") + axis
                button.setToolTip(f"Отражение в {destination}: сторона {source} копируется на {destination}. "
                                  "Повторное нажатие меняет сторону.")
            else:button.setToolTip('Выбрать плоскость отражения с нормалью по '+axis+'.')

    def on_space_changed(self, idx):
        cmds.optionVar(intValue=("ModelPack_MirrorSpace", idx))
        self._notify()

    def on_threshold_changed(self,value):
        cmds.optionVar(floatValue=('ModelPack_MirrorThreshold',value));self._notify()

    def _notify(self):
        if self.parent_tool is not None:
            self.parent_tool._modifier_settings_changed('mirror_dup' if self.is_duplicate else 'mirror_cut')

    def on_thresh_clicked(self):
        if self.parent_tool:
            self.parent_tool.set_threshold_dialog()


class SymmetryEditWidget(MirrorMenuWidget):
    """Use Maya's rich selection and native manipulators, without a mesh modifier."""
    def __init__(self, parent):
        super().__init__(parent=parent, is_duplicate=True)
        self.previous = None
        self.guide = None
        self.target_label = QtWidgets.QLabel(self)
        self.target_label.setTextFormat(QtCore.Qt.PlainText)
        self.target_label.setMaximumWidth(195)
        self.layout().insertWidget(0, self.target_label)
        self.handles = QtWidgets.QPushButton('Edit Pivot', self)
        self.handles.setCheckable(True)
        self.handles.setChecked(True)
        self.handles.setToolTip('Стрелки и центр перемещают плоскость, кольца вращают. Выключите для доступа к манипулятору Maya.')
        reset = QtWidgets.QPushButton('Center Pivot', self)
        reset.setToolTip('Вернуть плоскость в центр выбранного меша и сбросить вращение.')
        reset.clicked.connect(lambda: self.guide.recenter())
        self.handles.toggled.connect(lambda *_: self.guide.refresh() if self.guide else None)
        tools = QtWidgets.QHBoxLayout()
        tools.addWidget(self.handles)
        tools.addWidget(reset)
        self.layout().addLayout(tools)
        self.bg_space.button(1).setText('Object')
        self.bg_space.button(1).setToolTip('Симметрия в локальных координатах объекта.')
        self.bg_space.button(0).setToolTip('Ориентировать оси по миру в центре меша.')
        for group, key, fallback in ((self.bg_axis, 'Axis', self._axis), (self.bg_space, 'Space', 1)):
            name = 'ModelPack_Symmetry' + key
            value = cmds.optionVar(q=name) if cmds.optionVar(exists=name) else fallback
            (group.button(value) or group.button(fallback)).setChecked(True)
        row = QtWidgets.QHBoxLayout()
        self.lock = QtWidgets.QCheckBox('Preserve Seam', self)
        self.lock.setChecked(bool(cmds.symmetricModelling(q=True, preserveSeam=True)))
        self.lock.setToolTip('Удерживать вершины шва на плоскости симметрии.')
        self.layout().addWidget(self.lock)
        self.tolerance = QtWidgets.QDoubleSpinBox(self)
        self.tolerance.setDecimals(6)
        self.tolerance.setRange(0.0, 1000000.0)
        self.tolerance.setSingleStep(0.001)
        self.tolerance.setKeyboardTracking(False)
        self.tolerance.setValue(cmds.symmetricModelling(q=True, tolerance=True))
        self.tolerance.setToolTip('Допуск поиска зеркальной пары. Уменьшите при захвате соседних вершин.')
        row.addWidget(QtWidgets.QLabel('Tolerance', self))
        row.addWidget(self.tolerance)
        self.layout().addLayout(row)
        self.lock.toggled.connect(self.update_symmetry)
        self.tolerance.valueChanged.connect(self.update_symmetry)

    def activate(self):
        self.previous = {key: cmds.symmetricModelling(q=True, **{key: True})
                         for key in ('symmetry', 'axis', 'about', 'preserveSeam', 'tolerance')}
        from model_pack_mirror_viewport import SymmetryGuide
        self.guide = SymmetryGuide(self, self.parentWidget().parentWidget(), self.target_path)
        self.guide.start()

    def on_axis_changed(self, idx):
        cmds.optionVar(intValue=('ModelPack_SymmetryAxis', idx))
        self.update_symmetry()

    def on_space_changed(self, idx):
        cmds.optionVar(intValue=('ModelPack_SymmetrySpace', idx))
        self.guide.recenter()

    def update_symmetry(self, *_):
        if self.previous is not None:
            if self.guide and self.guide.paused:
                return
            self._set(dict(symmetry=not (self.guide and (self.guide.in_retop or self.guide.needs_custom())), axis='xyz'[self.bg_axis.checkedId()],
                           about=('world', 'object')[self.bg_space.checkedId()],
                           preserveSeam=self.lock.isChecked(), tolerance=self.tolerance.value()))
            if self.guide is not None:
                self.guide.refresh()

    def restore(self):
        if self.guide is not None:
            self.guide.close()
            self.guide = None
        if self.previous is not None:
            self._set(self.previous)
            self.previous = None

    def _set(self, settings):
        from model_pack_bevel.session import without_undo
        # Rebuild the mirrored half from only the primary components, so switching
        # axes never accumulates copies of a previous symmetric selection.
        active = om.MGlobal.getActiveSelectionList()
        try:
            components = active.length() and all(
                active.getComponent(i)[1].apiType() in (om.MFn.kMeshVertComponent,
                    om.MFn.kMeshEdgeComponent, om.MFn.kMeshPolygonComponent)
                for i in range(active.length()))
        except (TypeError, RuntimeError):
            components = False
        primary = None
        if components:
            if active.getSelectionStrings() == getattr(self, '_paired', None):
                primary = self._primary
            else:
                rich = om.MGlobal.getRichSelection()
                primary = rich.getSelection() if rich.getSymmetry().length() else active
        self._paired = None
        with without_undo():
            cmds.symmetricModelling(**settings)
            if primary is not None and primary.length():
                cmds.select(list(primary.getSelectionStrings()), replace=True,
                            symmetry=bool(settings['symmetry']))
                self._primary = primary
                self._paired = om.MGlobal.getActiveSelectionList().getSelectionStrings()


class ResectMenuWidget(QtWidgets.QWidget):
    def __init__(self, parent=None,on_change=None):
        super(ResectMenuWidget, self).__init__(parent)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(4)
        flags = QtWidgets.QHBoxLayout()
        outer.addLayout(flags)
        self.reduce_loops = QtWidgets.QCheckBox('By Angle', self)
        self.reduce_loops.setToolTip('Сокращать число рядов по углу между соседними полосами граней.')
        self.delete_original = QtWidgets.QCheckBox('Delete Source', self)
        self.delete_original.setToolTip('Удалить исходный меш при завершении Reset Tube.')
        self.cap_type = QtWidgets.QComboBox(self)
        self.cap_type.addItems(['N-gon', 'Triangles'])
        self.cap_type.setToolTip('Формат закрытых торцов. N-gon создаёт одну грань, Triangles разбивает её на треугольники.')
        flags.addWidget(self.reduce_loops)
        flags.addWidget(self.delete_original)
        flags.addWidget(self.cap_type, 1)

        fields = QtWidgets.QGridLayout()
        outer.addLayout(fields)
        self.spin = QtWidgets.QSpinBox(self)
        self.spin.setRange(3, 256)
        self.spin.setKeyboardTracking(False)
        self.spin.setValue(int(cmds.optionVar(q='ModelPack_ResectSides')))
        self.spin.setToolTip('Число сторон поперечного сечения. Shift + ПКМ и перетаскивание в окне Maya меняют значение.')
        self.spin.valueChanged.connect(
            lambda value: cmds.optionVar(intValue=('ModelPack_ResectSides', value)))

        self.rows = QtWidgets.QSpinBox(self)
        self.rows.setRange(0, 1024)
        self.rows.setSpecialValueText('Original')
        self.rows.setKeyboardTracking(False)
        self.rows.setToolTip('Число рядов полигонов вдоль трубы. По умолчанию берётся с исходного меша.')

        self.angle_spin = QtWidgets.QDoubleSpinBox(self)
        self.angle_spin.setRange(0., 180.)
        self.angle_spin.setDecimals(2)
        self.angle_spin.setSingleStep(.5)
        self.angle_spin.setSuffix('°')
        self.angle_spin.setKeyboardTracking(False)
        self.angle_spin.setToolTip('Порог удаления рядов. При 0° удаляются лишние ряды на прямых участках. Ctrl + Shift + ПКМ и перетаскивание меняют угол.')

        self.extra_spin = QtWidgets.QSpinBox(self)
        self.extra_spin.setRange(0, 1024)
        self.extra_spin.setKeyboardTracking(False)
        self.extra_spin.setToolTip('Число дополнительных рядов после сокращения по углу.')

        for row, column, label, widget in (
            (0, 0, 'Sides', self.spin), (0, 2, 'Rows', self.rows),
            (1, 0, 'Angle', self.angle_spin), (1, 2, 'Extra Loops', self.extra_spin),
        ):
            caption = QtWidgets.QLabel(label, self)
            caption.setBuddy(widget)
            fields.addWidget(caption, row, column)
            fields.addWidget(widget, row, column + 1)
        fields.setColumnStretch(1, 1)
        fields.setColumnStretch(3, 1)

        self.reduce_loops.toggled.connect(self.rows.setDisabled)
        self.reduce_loops.toggled.connect(self.angle_spin.setEnabled)
        self.angle_spin.setEnabled(self.reduce_loops.isChecked())
        if on_change is not None:
            for signal in (self.spin.valueChanged, self.rows.valueChanged,
                           self.angle_spin.valueChanged, self.extra_spin.valueChanged,
                           self.reduce_loops.toggled, self.delete_original.toggled,
                           self.cap_type.currentIndexChanged):
                signal.connect(on_change)


# --------------------------------------------------------------------------- #
#  MAIN TOOLBOX UI
# --------------------------------------------------------------------------- #
from model_pack_theme import Dialog as ModelPackDialog, set_docked


class ModelPackToolbox(ToolPanels,ModelPackDialog):

    def __init__(self, parent=get_maya_main_window()):
        super(ModelPackToolbox, self).__init__(parent)
        self.setWindowTitle("Model Pack")
        self.setObjectName(WORKSPACE_WINDOW_NAME)
        self.setWindowFlags(self.windowFlags() ^ QtCore.Qt.WindowContextHelpButtonHint)
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        import model_pack_theme
        model_pack_theme.apply(self)
        self._floating_flags = self.windowFlags()
        self._floating_geometry = None
        self._dock_scroll = None
        self._requested_window_mode = None
        self._window_mode_timer = QtCore.QTimer(self)
        self._window_mode_timer.setSingleShot(True)
        self._window_mode_timer.timeout.connect(self._apply_window_mode)
        self._release_check_timer = QtCore.QTimer(self)
        self._release_check_timer.setSingleShot(True)
        self._release_check_timer.timeout.connect(lambda: self._check_for_update(manual=False))
        self.init_option_vars()
        self._active_tool = None
        self._exit_callback = None
        self._changing_tool = False
        self._last_context = cmds.currentCtx()
        self._hard_edge_session = None
        self._angle_follow_kind = None
        self._hard_edge_chunk = False
        self._symmetry_panel = None
        self._edit_panel=None;self._edit_kind=None;self._modifier_nodes=[]
        self.build_ui()
        self._auto_merge=model_pack_auto_merge.Service(self)
        self._bevel_group_states = []
        self._bevel_group_callbacks = [om.MEventMessage.addEventCallback(event, self._restore_bevel_groups)
                                       for event in ("Undo", "Redo")]
        self._bevel_group_callbacks += [om.MEventMessage.addEventCallback(event,self._restore_modifier_controls)
                                        for event in ('Undo','Redo')]
        self._nonplanar_hp_callbacks = [
            om.MEventMessage.addEventCallback(event, self._rescan_nonplanar_hp)
            for event in ('Undo', 'Redo')
        ]
        self.slide_timer = QtCore.QTimer(self)
        self.slide_timer.timeout.connect(self._sync_slide_button)
        self.slide_timer.start(250)
        model_pack_recurve.attach(self)
        from model_pack_draft import cap_menu
        cap_menu.attach(self)
        self._exit_callback = om.MSceneMessage.addCallback(
            om.MSceneMessage.kMayaExiting, self._close_for_maya_exit)

        self._multicut_guard = model_pack_offset.MultiCutGuard(self)
        self._scene_reset_timer = QtCore.QTimer(self)
        self._scene_reset_timer.setSingleShot(True)
        self._scene_reset_timer.timeout.connect(self._reset_after_scene_edit)
        self._scene_guard_callbacks = [
            om.MDGMessage.addConnectionCallback(self._scene_connection_changed)
        ]
        for node_type in ('mesh', 'nurbsCurve'):
            self._scene_guard_callbacks.extend((
                om.MDGMessage.addNodeAddedCallback(self._scene_structure_changed, node_type),
                om.MDGMessage.addNodeRemovedCallback(self._scene_structure_changed, node_type),
            ))
        for event in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen,
                      om.MSceneMessage.kBeforeImport, om.MSceneMessage.kBeforeLoadReference,
                      om.MSceneMessage.kBeforeUnloadReference,
                      om.MSceneMessage.kBeforeRemoveReference):
            self._scene_guard_callbacks.append(
                om.MSceneMessage.addCallback(event, self._reset_before_scene_change))

    def _scene_connection_changed(self, source, destination, made, *_):
        if self._active_tool is None or self._changing_tool:
            return
        # Topology commands can replace input history without creating a shape.
        if destination.node().hasFn(om.MFn.kMesh) and destination.partialName(useLongNames=True) == 'inMesh':
            self._queue_scene_reset(sys._getframe().f_back)

    def _scene_structure_changed(self, *_):
        self._queue_scene_reset(sys._getframe().f_back)

    def _queue_scene_reset(self, frame):
        if self._active_tool is None or self._changing_tool or getattr(self, '_model_pack_closed', False):
            return
        retop = getattr(self, '_retop_panel', None)
        if retop is not None and retop.viewport.editing:
            return
        if retop is not None and getattr(self, '_retop_mirror', False):
            target = retop.session.target
            if target is not None and target.isValid():
                return
        if (getattr(self, '_control_curve_editor', None) is not None or retop is not None) and (
                om.MGlobal.isUndoing() or om.MGlobal.isRedoing()):
            return
        # A tool can create and delete its own preview shapes synchronously.
        # Only mutations originating outside Model Pack end its current session.
        while frame is not None:
            module = frame.f_globals.get('__name__', '')
            if (module == __name__ or module == 'recurve' or
                    module.startswith(('model_pack_', 'slide_for_maya.', 'recurve_'))):
                return
            frame = frame.f_back
        # DG callbacks run in the middle of Maya's command. Defer scene writes
        # until the command and its selection notifications have completed.
        self._scene_reset_timer.start(0)

    def _reset_after_scene_edit(self):
        self._scene_reset_timer.stop()
        if self._active_tool is None or getattr(self, '_model_pack_closed', False):
            return
        selected_names = om.MGlobal.getActiveSelectionList().getSelectionStrings()
        try:
            self._prepare_tool(None, interrupted=True)
        finally:
            # Re-resolve names: the previous selection may contain a preview
            # shape that cleanup just deleted.
            selection = om.MSelectionList()
            for name in selected_names:
                try:
                    selection.add(name)
                except RuntimeError:
                    continue
            if selection.length() or not selected_names:
                om.MGlobal.setActiveSelectionList(selection)
        self._sync_slide_button()

    def _reset_before_scene_change(self, *_):
        self._multicut_guard.pending = self._multicut_guard.armed = None
        self._scene_reset_timer.stop()
        if self._active_tool is not None and not getattr(self, '_model_pack_closed', False):
            self._prepare_tool(None, interrupted=True)

    def init_option_vars(self):
        if not cmds.optionVar(exists="ModelPack_SelectionSkip"):
            cmds.optionVar(intValue=("ModelPack_SelectionSkip",1))
        if not cmds.optionVar(exists="ModelPack_MirrorAxis"):
            cmds.optionVar(intValue=("ModelPack_MirrorAxis", 0))
        if not cmds.optionVar(exists="ModelPack_MirrorSpace"):
            cmds.optionVar(intValue=("ModelPack_MirrorSpace", 0))
        if not cmds.optionVar(exists="ModelPack_MirrorDirection"):
            cmds.optionVar(intValue=("ModelPack_MirrorDirection", 0))
        if not cmds.optionVar(exists="ModelPack_MirrorThreshold"):
            cmds.optionVar(floatValue=("ModelPack_MirrorThreshold", 0.001))
        if not cmds.optionVar(exists="ModelPack_ResectSides"):
            cmds.optionVar(intValue=("ModelPack_ResectSides", 6))
        if not cmds.optionVar(exists="ModelPack_HardEdgeAngle"):
            cmds.optionVar(floatValue=("ModelPack_HardEdgeAngle", 30.0))
        if not cmds.optionVar(exists="ModelPack_SlideUniformDefaultV2"):
            cmds.optionVar(intValue=("ModelPack_CloneOffsetMode", 1))
            cmds.optionVar(intValue=("ModelPack_BevelOffsetMode", 1))
            cmds.optionVar(intValue=("ModelPack_SlideUniformDefaultV2", 1))
        for key in ("ModelPack_CloneEdgeCount", "ModelPack_BevelEdgeCount"):
            if not cmds.optionVar(exists=key):
                cmds.optionVar(intValue=(key, 1))
        for key, default in (("ModelPack_CloneSecondaryPercent", 50),
                             ("ModelPack_BevelOuterSpacingPercent", 20)):
            if not cmds.optionVar(exists=key):
                cmds.optionVar(intValue=(key, default))
        for key, value in (("ModelPack_FindBevelSensitivity", 1),
                           ("ModelPack_FindBevelCorners", 1),
                           ("ModelPack_FindBevelReadyOnly", 0)):
            if not cmds.optionVar(exists=key):
                cmds.optionVar(intValue=(key, value))

    def _open_settings(self, button):
        menu = QtWidgets.QMenu(self)
        menu.setObjectName('modelPackSettingsMenu')
        window_mode = menu.addMenu('Window Mode')
        choices = UniversalActionGroup(window_mode)
        choices.setExclusive(True)
        actions = {}
        current = WINDOW_DOCKED if self._dock_scroll is not None else WINDOW_FLOATING
        for mode, label in ((WINDOW_DOCKED, 'Docked'), (WINDOW_FLOATING, 'Floating')):
            action = window_mode.addAction(label)
            action.setCheckable(True)
            choices.addAction(action)
            action.setChecked(mode == current)
            actions[action] = mode
        floating_tool_settings = menu.addAction('Floating Tool Settings')
        floating_tool_settings.setCheckable(True)
        floating_tool_settings.setChecked(self._floating_tool_settings())
        floating_tool_settings.setToolTip('Отключите, чтобы при следующем открытии настройки появились внизу плагина.')
        update = menu.addAction('Check for Update')
        try:
            action = menu.exec(button.mapToGlobal(QtCore.QPoint(0, button.height())))
            if action == floating_tool_settings:
                cmds.optionVar(intValue=('ModelPack_FloatingToolSettings', int(action.isChecked())))
            elif action == update:
                self._check_for_update(manual=True)
            elif action in actions and actions[action] != current:
                self._requested_window_mode = actions[action]
                # Reparent only after Qt has dismissed the popup.
                self._window_mode_timer.start(0)
        finally:
            menu.deleteLater()

    def _floating_tool_settings(self):
        option = 'ModelPack_FloatingToolSettings'
        return not cmds.optionVar(exists=option) or bool(cmds.optionVar(query=option))

    def _embed_tool_settings(self, panel):
        from model_pack_theme import register_parameter_drag
        register_parameter_drag(panel)
        layout = getattr(self, '_embedded_tool_settings', None)
        if layout is None:
            container = QtWidgets.QWidget(self)
            layout = self._embedded_tool_settings = QtWidgets.QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            grid = self.layout()
            grid.addWidget(container, grid.rowCount(), 0, 1, grid.columnCount())
        layout.addWidget(panel)
        panel.show()
        self.layout().activate()
        if self._dock_scroll is None:
            self.resize(self.width(), self.sizeHint().height())

    def _toggle_window_mode(self):
        self._requested_window_mode = (WINDOW_FLOATING if self._dock_scroll is not None
                                       else WINDOW_DOCKED)
        # Reparent after the button event completes, never during an active edit.
        self._window_mode_timer.start(0)

    def _window_mode_busy(self):
        app = QtWidgets.QApplication
        drag = getattr(app.instance(), '_model_pack_parameter_drag', None)
        return (self._active_tool is not None or self._changing_tool or self._scene_reset_timer.isActive()
                or slide_ui._SESSION is not None or gesture_bevel_ui._SESSION is not None
                or getattr(drag, 'drag', None) is not None
                or app.mouseButtons() != QtCore.Qt.NoButton
                or app.activeModalWidget() is not None or app.activePopupWidget() is not None
                or cmds.play(query=True, state=True))

    def _can_repeat_last(self):
        drag = getattr(QtWidgets.QApplication.instance(), '_model_pack_parameter_drag', None)
        curve_preview = getattr(model_pack_curve_editor._HOST, 'session', None)
        return (not self._changing_tool and not self._scene_reset_timer.isActive()
                and self._active_tool in (None, 'selection', 'unbevel', 'bevel',
                                          'hard_edges', 'make_planar', 'curve_editor')
                and gesture_bevel_ui._SESSION is None and slide_ui._SESSION is None
                and curve_preview is None and not self._hard_edge_chunk
                and getattr(drag, 'drag', None) is None
                and QtWidgets.QApplication.mouseButtons() == QtCore.Qt.NoButton
                and not cmds.play(query=True, state=True))

    def _apply_window_mode(self):
        mode = self._requested_window_mode
        self._requested_window_mode = None
        if mode is None or getattr(self, '_model_pack_closed', False):
            return
        if self._window_mode_busy():
            cmds.warning('Model Pack: Finish the active edit before changing Window Mode.')
            return
        try:
            if mode == WINDOW_DOCKED:
                show_docked_toolbox(self)
            else:
                show_floating_toolbox(self)
            cmds.optionVar(stringValue=(WINDOW_MODE_OPTION, mode))
        except RuntimeError as error:
            cmds.warning(f'Model Pack: Could not change Window Mode: {error}')

    def _check_for_update(self, manual):
        if getattr(self, '_model_pack_closed', False):
            return
        import model_pack_release_check
        model_pack_release_check.check(self, manual=manual)

    def build_ui(self):
        layout = QtWidgets.QGridLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(6)
        from model_pack_theme import TitleBar
        self._title_bar = TitleBar(self, lambda: self._check_for_update(manual=True), self._toggle_window_mode)
        layout.addWidget(self._title_bar, 0, 0, 1, 2)

        self.icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

        buttons_data = [
            ("Combine", "combine.png", self.tool_combine, None),
            ("Separate", "Separate.png", self.tool_separate, None),
            ("Boolean", None, self.show_boolean_menu, None),
            ("Extract Faces", "extract_faces.png", self.tool_extract_faces, None),
            ("Detach Faces", "detach_faces.png", self.tool_detach_faces, None),
            ("Mirror Cut", "mirror.png", self.tool_mirror, None),
            ("Mirror Dup", "mirror_duplicate.png", self.tool_mirror_duplicate, None),
            ("Symmetry Edit", None, self.tool_symmetry_edit, None),
            ("Reset Tube", "reset_tube.png", self.tool_resect_tube, None),
            ("Clone Slide", "slide_inactive.png", self.tool_slide, None),
            ("Slide Bevel", "slide_bevel_off.png", self.tool_slide_bevel,
             None),
            ("Bevel", "Bevel.png", self.tool_gesture_bevel, self.show_gesture_bevel_menu),
            ("UnBevel", "UnBevel.png", self.tool_unbevel, None),
            ("Select", "selection.svg", self.tool_selection, self.show_selection_menu),
            ("Plane Deform", "Plane_Deformation.png", self.tool_linear_shift, None),
            ("ReSegments", "resegments.svg", self.tool_resegments, None),
            ("Control Curve", "control_curve.svg", self.tool_control_curve, None),
            ("Fast Draft", "fast_draft.svg", self.tool_fast_draft, self.show_fast_draft_menu),
            ("Edge Flow", "edge_flow.svg", self.tool_edge_flow, None),
            ("Auto Merge", "auto_merge.svg", self.tool_auto_merge, self.show_auto_merge_menu),
            ("Pencil Curve", "pencil_curve.svg", self.tool_pencil_curve, None),
            ("Offset", "offset.svg", self.tool_offset, None),
            ("Quad Dome", "quad_dome.svg", self.tool_quad_dome, None),
            ("Lattice", None, lambda: model_pack_conform_lattice.toggle(self), None),
            ("Floater", "floater.svg", self.tool_floater, None),
            ("Floater Fit", "surface_fit.svg", self.tool_surface_fit, None),
            ("Asset Library", None, lambda: model_pack_assets.show(self), None),
            ("Duplicator", None, lambda: model_pack_duplicator.toggle(self), None),
            ("Weld Floater", None, self.tool_weld_floater, None),
            ("Curve Mesh", "", lambda: model_pack_curve_mesh.toggle(self), None),
            ("Crease", "crease.svg", self.tool_crease, None),
            ("Curve Editor", "control_curve.svg", self.tool_curve_editor, None),
            ("Floater Pattern", "floater.svg", self.tool_floater_pattern, None),
            ("Make Planar", "linear_shift.svg", self.tool_make_planar, None),
            ("Circulize", None, self.tool_circulize, None),
            ("Clean History", None, self.tool_clean_history, None),
            ("Check Normals", None, self.tool_check_normals, None),
            ("ReNamer", None, self.tool_renamer, None),
            ("Intersect Curve", "intersect_curve.svg", self.tool_intersect_curve, None),
            ("Nonplanar", None, lambda: model_pack_nonplanar_hp.toggle(self), None),
            ("Retop", None, lambda: model_pack_retop.toggle(self), None),
            ("LP Maker", None, lambda: model_pack_lp_maker.toggle(self), None),
        ]
        positions = [(i // 2, i % 2) for i in range(len(buttons_data))]

        for i, data in enumerate(buttons_data):
            label, icon_file, cmd, context_cmd = data
            btn = ModelPackButton(label)
            btn.setMinimumSize(100, 34)
            if icon_file:
                full_icon_path = os.path.join(self.icon_path, icon_file)
                if os.path.exists(full_icon_path):
                    btn.setIcon(QtGui.QIcon(full_icon_path))
                    btn.setIconSize(QtCore.QSize(30, 30) if label in ("Clone Slide", "Slide Bevel")
                                    else QtCore.QSize(24, 24))
            btn.clicked.connect(lambda checked=False, command=cmd, name=label, button=btn:
                                self._invoke_tool_button(button, name, command))
            if label == "Boolean":
                self.boolean_button = btn
                btn.setToolTip("Выбрать Union или Difference. Для Difference выделите сначала базу, затем резаки.")
            if label in ('Mirror Cut','Mirror Dup','Symmetry Edit','Reset Tube'):btn.setCheckable(True)
            if label == 'Fast Draft':
                self.fast_draft_button = btn;btn.setCheckable(True)
                btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Нарисовать цилиндр или куб на поверхности. Shift + колесо: стороны цилиндра. '
                               'Первое движение — основание; второе от поверхности — добавить, внутрь — вырезать. Q — выйти.')
            if label == 'Pencil Curve':
                self.pencil_curve_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Рисовать кривую от руки с автоматическим уменьшением числа точек. ЛКМ — штрих; Esc — отменить; Q / W / E / R — выйти.')
            if label == 'Curve Mesh':
                self.curve_mesh_button = btn; btn.setCheckable(True)
            if label == 'Curve Editor':
                self.curve_editor_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Редактор кривых. Выделите CV и нажмите Bevel. ЛКМ — ширина; Shift + колесо — число точек; Enter / Esc — применить / отменить.')
            if label == 'Floater Pattern':
                self.floater_pattern_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Grid / Staggered флоатеры по поверхности. Выберите Source, Surface и при необходимости Boundary / Exclusions. Кривые обновляют Live Preview.')
            if label == 'Offset':
                self.offset_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Offset выбранного полигона с сохранением исходного радиуса скруглений; на открытых краях — выдавливание постоянной ширины. ЛКМ — отступ; Enter — применить; Esc — отменить.')
            if label == 'Lattice':
                self.conform_lattice_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Решётка, подогнанная под форму объекта или выделенных компонентов. Точки двигаются Move-тулом (W); Influence — чувствительность. Enter — применить, Esc — отменить.')
            if label == 'Quad Dome':
                self.quad_dome_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Квадовая скруглённая крышка выбранной плоской поверхности. Height — высота; Rings — плотность. Нечётный контур дополняется одной вершиной.')
            if label == 'Floater':
                self.floater_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setToolTip('Флоатер-канавка из кривой или выбранных цепочек рёбер. Рёбра сначала преобразуются в редактируемые кривые. Opening Width — ширина; Height — высота; Skirt — юбка.')
            if label == 'Floater Fit':
                self.surface_fit_button=btn;btn.setCheckable(True)
                btn.setToolTip('Разместить меш на поверхности. Плоскость — привязка; дуги — поворот; голубые стрелки — зазор; центр — масштаб.')
            if label == 'Crease':
                self.crease_button=btn
                btn.setToolTip('Назначить Crease выбранным рёбрам или хард-рёбрам объекта и применить Smooth. Криз удерживает грань, остальные поверхности сглаживаются. ПКМ — вес, уровни и отдельные действия. Ctrl+Z — отменить операцию.')
            if label == 'ReSegments':
                self.resegments_button = btn;btn.setCheckable(True)
                btn.setIcon(model_pack_recurve.icon('resegments'))
                btn.setToolTip('Перестроить выбранные цепочки рёбер. Shift+R — открыть; Shift+Wheel — сегменты; Alt — N-gons или Triangles.')
            if label == 'Control Curve':
                self.control_curve_button = btn;btn.setCheckable(True)
                btn.setIcon(model_pack_recurve.icon('control_curve'))
                btn.setToolTip('Изменять форму цепочек рёбер управляющими кривыми. Ctrl+Shift+Wheel — число CV; Space/Enter — применить; Esc — отменить.')
            if label == 'Edge Flow':
                self.edge_flow_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setIcon(model_pack_recurve.icon('edge_flow'))
                btn.setToolTip('Relax — релакс рёбер; Space — равномерный шаг; Parallel — по направлению опоры; Equal Length — общая длина рёбер.')
            if label == 'Auto Merge':
                self.auto_merge_button=btn;btn.setCheckable(True);btn.setFocusPolicy(QtCore.Qt.NoFocus)
                btn.setIcon(model_pack_recurve.icon('auto_merge'))
                btn.setToolTip('Автоматически объединять близкие вершины всего активного меша при выборе и после изменений. '
                               'Работает, пока окно открыто. ПКМ — расстояние; Ctrl+Z — отменить слияние.')
            if label == "Clone Slide":
                self.slide_button = btn
                btn.setCheckable(True)
                btn.setChecked(False)
            if label == "Slide Bevel":
                self.bevel_button = btn
                btn.setCheckable(True)
                btn.setChecked(False)
            if label == "Bevel":
                self.gesture_bevel_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Тяни: ширина · Shift: сегменты · Ctrl: форма · Shift+Ctrl: локально. Enter — применить, Esc — отменить.")
            if label == "UnBevel":
                self.unbevel_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Открыть удаление и поиск фасок со списком отдельных участков.")
            if label == "Select":
                self.selection_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Область · Path · Grow/Shrink · выбор с шагом по кольцу. ПКМ — команды.")
            if label == "Plane Deform":
                self.linear_shift_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Наклон плоскости сечения со скольжением по соседним рёбрам. ПКМ — положение рамки: локально / глобально. Enter — выйти, Esc — отменить жест.")
            if label == "Make Planar":
                btn.setCheckable(True)
                btn.setObjectName("modelPackMakePlanar")
                btn.setToolTip("Выровнять выбранные полигоны. Можно закрепить вершины или задать опорную плоскость.")
            if label == "Retop":
                self.retop_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Ретопология с привязкой к опорному мешу.")
            if label == "Check Normals":
                self.check_normals_button = btn
                btn.setCheckable(True)
            if label == "ReNamer":
                self.renamer_button = btn
                btn.setCheckable(True)
            if label == "Nonplanar":
                self.nonplanar_hp_button = btn
                btn.setCheckable(True)
            if label == "LP Maker":
                self.lp_maker_button = btn
                btn.setCheckable(True)
                btn.setToolTip("Автоматический LP: слияние плоских граней и сокращение "
                               "с проверкой отклонения и площади силуэта.")
            if label == "Clean History":
                btn.setObjectName("modelPackCleanHistory")
                btn.setIcon(QtGui.QIcon(":/clearHistory.png"))
                btn.setIconSize(QtCore.QSize(24, 24))
                btn.setToolTip("Запечь историю Model Pack в меши и удалить оставшиеся узлы. Ctrl+Z — отменить.")
            if label == "Duplicator":
                self.duplicator_button = btn
                btn.setToolTip("Выбрать линейный или радиальный клонер.")
            if label == "Weld Floater":
                btn.setToolTip("Создать отдельный шов по пересечению двух выделенных мешей.")
            if label == "Intersect Curve":
                btn.setObjectName("modelPackIntersectCurve")
                btn.setToolTip("Выделите два полигональных объекта, чтобы построить кривые по линии пересечения. Ctrl+Z — отменить.")
            if context_cmd:
                btn.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
                btn.customContextMenuRequested.connect(context_cmd)
            btn.setObjectName('modelPackTool')
            btn.setProperty('toolIcon', label)
            btn.setIcon(QtGui.QIcon())
            btn.setIconSize(QtCore.QSize(20,20))
            layout.addWidget(btn, positions[i][0] + 1, positions[i][1])

        self.unbevel_panel = QtWidgets.QWidget(self)
        self.unbevel_panel.setObjectName("unbevelActions")
        self.unbevel_panel._model_pack_cancel = self.tool_unbevel
        self.unbevel_panel.setSizePolicy(QtWidgets.QSizePolicy.Preferred,QtWidgets.QSizePolicy.Maximum)
        unbevel_layout = QtWidgets.QVBoxLayout(self.unbevel_panel)
        unbevel_layout.setAlignment(QtCore.Qt.AlignTop)
        unbevel_layout.setContentsMargins(0, 5, 0, 0)
        unbevel_layout.setSpacing(5)
        actions = QtWidgets.QHBoxLayout()
        unbevel_layout.addLayout(actions)
        actions.setSpacing(5)
        self.remove_bevel_button = QtWidgets.QPushButton('Remove Bevels', self.unbevel_panel)
        self.remove_bevel_button.setMinimumHeight(32)
        self.remove_bevel_button.setToolTip("Сразу убрать выделенные фаски. Ctrl+Z — вернуть результат.")
        self.remove_bevel_button.clicked.connect(self.tool_remove_bevels)
        self.unbevel_panel._model_pack_apply = self.remove_bevel_button
        self.find_bevel_button = QtWidgets.QPushButton('Find Bevels', self.unbevel_panel)
        self.find_bevel_button.setMinimumHeight(32)
        self.find_bevel_button.setToolTip("Выделен полигон — найти только его фаску. Выбран объект — найти все фаски. ПКМ — настройки поиска.")
        self.find_bevel_button.clicked.connect(lambda checked=False: self.tool_find_bevels())
        self.find_bevel_button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.find_bevel_button.customContextMenuRequested.connect(self.show_unbevel_menu)
        actions.addWidget(self.remove_bevel_button)
        actions.addWidget(self.find_bevel_button)
        self.bevel_groups_label = QtWidgets.QLabel(self.unbevel_panel)
        self.bevel_groups_list = QtWidgets.QListWidget(self.unbevel_panel)
        self.bevel_groups_list.setObjectName("foundBevelGroups")
        self.bevel_groups_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.bevel_groups_list.setMinimumHeight(100)
        self.bevel_groups_list.setMaximumHeight(180)
        self.bevel_groups_list.setToolTip("Клик — выбрать фаску. Ctrl / Shift — выбрать несколько фасок.")
        self.bevel_groups_list.itemSelectionChanged.connect(self._select_bevel_groups)
        unbevel_layout.addWidget(self.bevel_groups_label)
        unbevel_layout.addWidget(self.bevel_groups_list)
        self._bevel_groups = ()
        self._bevel_group_topology = {}
        self.bevel_groups_label.hide()
        self.bevel_groups_list.hide()
        self.unbevel_panel.hide()
        self.selection_panel = QtWidgets.QWidget(self)
        self.selection_panel.setObjectName("selectionActions")
        self.selection_panel.installEventFilter(self)
        self.selection_panel._model_pack_cancel = self.tool_selection
        selection_layout = QtWidgets.QGridLayout(self.selection_panel)
        selection_layout.setContentsMargins(0, 5, 0, 0)
        selection_layout.setSpacing(5)
        from model_pack_tool_icons import icon as selection_icon, style_palette_button
        commands = (
            ('Region', 'Region', self.tool_selection_region),
            ('Path', 'Path', self.tool_selection_path),
            ('Angle Select', 'By Angle', self.tool_angle_select),
            ('Hole', 'Retop Отверстия', self.tool_selection_holes),
            ('Grow', 'Grow', lambda: self.tool_selection_grow()),
            ('Shrink', 'Shrink', lambda: self.tool_selection_grow(shrink=True)),
            ('Along Loop', 'Along Loop', lambda: self.tool_selection_periodic(across=False)),
            ('Across Loop', 'Across Ring', lambda: self.tool_selection_periodic(across=True)),
        )
        self.selection_actions = {}
        for index, (label, glyph, command) in enumerate(commands):
            button = QtWidgets.QPushButton(self.selection_panel)
            button.setAccessibleName('Region Select' if label == 'Region' else label)
            button.setIcon(selection_icon(glyph))
            style_palette_button(button)
            button.setToolTip(button.accessibleName())
            button.setCheckable(label not in ('Grow', 'Shrink'))
            button.setFocusPolicy(QtCore.Qt.NoFocus)
            button.setAutoDefault(False)
            button.clicked.connect(command)
            self.selection_actions[label] = button
            selection_layout.addWidget(button, 1 + index // 2, 1 + index % 2)
        holes = self.selection_actions['Hole']
        holes.setToolTip('Hole · ЛКМ подсвечивает отверстия. ПКМ выделяет их в текущем режиме.')
        holes.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        holes.customContextMenuRequested.connect(lambda _: self.tool_selection_holes(select=True))
        angle = self.selection_actions['Angle Select']
        angle.setToolTip('Angle Select · Выбор по углу в текущем режиме. ПКМ — выбрать режим или Harden Edge.')
        angle.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        angle.customContextMenuRequested.connect(self._show_angle_menu)
        self.selection_actions['Region'].setToolTip('Region Select · ЛКМ заполняет область, Shift добавляет её с контуром, Ctrl вычитает связанную область.')
        self.selection_actions['Path'].setToolTip('Path · Выберите начальный компонент и наведите курсор. ЛКМ выделяет путь, Shift переключает, Ctrl + Shift добавляет.')
        for label in ('Grow', 'Shrink'):
            self.selection_actions[label].setToolTip(f'{label} · Ctrl — широкое направление, Shift — узкое.')
        for label in ('Along Loop', 'Across Loop'):
            self.selection_actions[label].setToolTip(f'{label} · Повторяет выбранную группу компонентов с заданным пропуском.')
        self._selection_repeat = None
        self.selection_value = QtWidgets.QDoubleSpinBox(self.selection_panel)
        self.selection_value.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self.selection_value.setAlignment(QtCore.Qt.AlignCenter)
        self.selection_value.setKeyboardTracking(False)
        self.selection_value.setStyleSheet(
            'QDoubleSpinBox { padding: 0 20px; min-width: 0; border-radius: 10px; }'
            'QToolButton { border: none; background: transparent; padding: 0; min-width: 0; border-radius: 8px; }'
            'QToolButton:hover { background: rgba(255,255,255,35); }'
            'QToolButton:pressed { background: rgba(255,255,255,60); }')
        self.selection_value.setMinimumWidth(84)
        steps = QtWidgets.QHBoxLayout(self.selection_value)
        steps.setContentsMargins(1, 0, 1, 0)
        steps.setSpacing(0)
        for direction, label, action in (
                (QtCore.Qt.LeftArrow, 'Уменьшить', self.selection_value.stepDown),
                (QtCore.Qt.RightArrow, 'Увеличить', self.selection_value.stepUp)):
            if direction == QtCore.Qt.RightArrow:
                steps.addStretch()
            arrow = QtWidgets.QToolButton(self.selection_value)
            arrow.setArrowType(direction)
            arrow.setAccessibleName(label)
            arrow.setFocusPolicy(QtCore.Qt.NoFocus)
            arrow.setFixedSize(19, 20)
            arrow.setAutoRepeat(True)
            arrow.clicked.connect(action)
            steps.addWidget(arrow)
        self.selection_slider = QtWidgets.QSlider(QtCore.Qt.Vertical, self.selection_panel)
        self.selection_slider.setStyleSheet(
            'QSlider::groove:vertical { width: 4px; background: #373737; border-radius: 2px; }'
            'QSlider::handle:vertical { height: 7px; margin: 0 -4px; background: #c4c6c5; border-radius: 2px; }'
        )
        # Keep the grid anchored while switching between tools that use
        # different controls or briefly hide them during cleanup.
        for control in (self.selection_value, self.selection_slider):
            policy = control.sizePolicy()
            policy.setRetainSizeWhenHidden(True)
            control.setSizePolicy(policy)
        self.selection_value.setFixedHeight(max(24, self.selection_value.fontMetrics().height() + 6))
        self.selection_slider.setFixedWidth(13)
        self.selection_value.valueChanged.connect(self._selection_value_changed)
        self.selection_slider.valueChanged.connect(self._selection_slider_changed)
        self.selection_slider.sliderPressed.connect(self._hard_edge_begin_drag)
        self.selection_slider.sliderReleased.connect(self._hard_edge_finish_drag)
        selection_layout.addWidget(self.selection_value, 0, 1, 1, 2)
        selection_layout.addWidget(self.selection_slider, 0, 0, 5, 1)
        self.selection_value.hide()
        self.selection_slider.hide()
        self.selection_panel.hide()
        self._sync_slide_button()
        from model_pack_tool_icons import group_tools
        group_tools(self, buttons_data)

    def _invoke_tool_button(self, button, name, command):
        self._last_tool_button = button
        try:
            return self._run_tool(name, command)
        finally:
            # G repeats this tool only while it is still Maya's newest repeat entry.
            self._repeat_mark = (cmds.repeatLast(cl=1) or [''])[0]

    def _last_tool_action(self):
        button = getattr(self, '_last_tool_button', None)
        if button is not None and button.isEnabled():
            return button.click
        return None

    def _run_tool(self, name, command):
        if self._symmetry_panel is not None and name != 'Symmetry Edit':
            self._symmetry_panel.options.handles.setChecked(False)
        if name in ('Asset Library', 'Duplicator', 'Weld Floater', 'Symmetry Edit', 'Boolean', 'Floater Fit', 'Curve Mesh', 'Nonplanar', 'Check Normals', 'ReNamer', 'LP Maker', 'Select', 'Retop'):return command()
        if name in ('ReSegments', 'Control Curve', 'Fast Draft', 'Auto Merge', 'Pencil Curve', 'Offset', 'Quad Dome', 'Floater', 'Curve Editor', 'Floater Pattern', 'Crease', 'Lattice'):
            return command()
        kind = {"Clone Slide":"clone","Slide Bevel":"slide_bevel","Bevel":"bevel",
                "UnBevel":"unbevel","Plane Deform":"linear_shift",
                "Mirror Cut":"mirror_cut","Mirror Dup":"mirror_dup",
                "Reset Tube":"reset_tube","Edge Flow":"edge_flow","Make Planar":"make_planar"}.get(name)
        if kind in ('mirror_cut','mirror_dup','reset_tube'):return command()
        self._prepare_tool(kind)
        command()

    def _stop_gesture_bevel(self, interrupted):
        try:
            if interrupted:
                gesture_bevel_ui.cancel(restore_selection=False)
        finally:
            gesture_bevel_ui.shutdown()

    def _prepare_tool(self, kind, interrupted=False, keep_retop=False):
        """Switch the toolbox tool, optionally retaining the Retop workspace."""
        timer = getattr(self, '_scene_reset_timer', None)
        if kind is not None and timer is not None and timer.isActive():
            self._reset_after_scene_edit()
        if (kind is not None and self._active_tool==kind) or self._changing_tool:return
        self._changing_tool = True
        try:
            stops = (
                ('curve_editor', lambda: model_pack_curve_editor.shutdown(apply=not interrupted)),
                ('duplicator', model_pack_duplicator.shutdown),
                ('weld', weld_tool.shutdown),
                ('floater_pattern', model_pack_floater_pattern.shutdown),
                ('fast_draft', lambda: model_pack_fast_draft.shutdown(preserve=not interrupted)),
                ('pencil_curve', model_pack_pencil_curve.shutdown),
                ('offset', lambda: model_pack_offset.shutdown(apply=not interrupted)),
                ('quad_dome', lambda: model_pack_quad_dome.shutdown(apply=not interrupted)),
                (model_pack_conform_lattice.KIND, lambda: model_pack_conform_lattice.shutdown(apply=not interrupted)),
                ('floater', lambda: model_pack_floater.shutdown(apply=not interrupted)),
                ('surface_fit', lambda: model_pack_surface_fit_ui.close(self)),
                ('recurve', lambda: model_pack_recurve.close_panel(self)),
                ('curve_mesh', lambda: model_pack_curve_mesh.close(self)),
                (model_pack_nonplanar_hp.TOOL_KIND, lambda: model_pack_nonplanar_hp.close(self)),
                (model_pack_retop.KIND, lambda: model_pack_retop.close(self)),
                (model_pack_lp_maker.TOOL_KIND, lambda: model_pack_lp_maker.close(self)),
                (self._edit_kind or 'edit_panel', lambda: self._close_edit_panel(interrupted=interrupted)),
                ('hard_edges', self._clear_hard_edges),
                ('bevel', lambda: self._stop_gesture_bevel(interrupted)),
                ('clone', slide_ui.deactivate_drag),
                ('slide_bevel', slide_ui.deactivate_bevel_drag),
                ('unbevel', unbevel_ui.shutdown),
                ('selection', self._clear_selection_repeat),
                ('selection', selection_ui.shutdown),
                ('linear_shift', linear_shift_ui.shutdown),
            )
            for owner, stop in stops:
                if kind == owner or (keep_retop and owner == model_pack_retop.KIND):
                    continue
                try:
                    stop()
                except Exception as error:
                    if not interrupted:
                        raise
                    cmds.warning(f'Model Pack: {owner} cleanup: {error}')
            if kind!="unbevel" and not self.unbevel_panel.isHidden():
                self.unbevel_panel.hide()
            self._active_tool = kind
        finally:self._changing_tool = False

    # ------------------------------------------------------------------ #
    # CONTEXT MENUS
    # ------------------------------------------------------------------ #
    def show_mirror_context_menu(self, pos):
        sender = self.sender()
        menu = QtWidgets.QMenu(self)
        is_dup = "Dup" in sender.text()
        action = QtWidgets.QWidgetAction(menu)
        self.mirror_widget = MirrorMenuWidget(parent_tool=self, parent=menu, is_duplicate=is_dup)
        action.setDefaultWidget(self.mirror_widget)
        menu.addAction(action)
        menu.exec_(sender.mapToGlobal(pos))

    def show_resect_context_menu(self, pos):
        sender = self.sender()
        menu = QtWidgets.QMenu(self)
        action = QtWidgets.QWidgetAction(menu)
        action.setDefaultWidget(ResectMenuWidget(menu))
        menu.addAction(action)
        menu.exec_(sender.mapToGlobal(pos))

    def set_threshold_dialog(self):
        current_val = cmds.optionVar(q="ModelPack_MirrorThreshold")
        val, ok = QtWidgets.QInputDialog.getDouble(
            self, "Weld Threshold", "Enter threshold:",
            current_val, 0.0, 100.0, 4)
        if ok:
            cmds.optionVar(floatValue=("ModelPack_MirrorThreshold", val))

    # ------------------------------------------------------------------ #
    # UTILITIES
    # ------------------------------------------------------------------ #
    def get_parent(self, obj):
        parent = cmds.listRelatives(obj, parent=True, fullPath=True)
        return parent[0] if parent else None

    def get_auto_mirror_direction(self, obj, axis, is_world):
        if is_world:
            bb = cmds.xform(obj, q=True, boundingBox=True, worldSpace=True)
            center = (bb[axis] + bb[axis + 3]) / 2.0
        else:
            selection = om.MSelectionList()
            selection.add(obj)
            path = selection.getDagPath(0)
            if path.node().hasFn(om.MFn.kTransform):
                path.extendToShape()
            # xform's boundingBox query returns transformed bounds even with
            # objectSpace=True. The mesh DAG bounds are in object coordinates.
            bounds = om.MFnMesh(path).boundingBox
            center = (bounds.min[axis] + bounds.max[axis]) / 2.0
        pivot = 0.0 if is_world else cmds.xform(obj, q=True, objectSpace=True, rotatePivot=True)[axis]
        # Maya's negative direction keeps the positive half and mirrors it
        # toward the negative side; compare against the local pivot, not zero.
        return axis * 2 + (1 if center >= pivot else 0)

    # ------------------------------------------------------------------ #
    # TOOLS — Model Pack
    # ------------------------------------------------------------------ #
    def tool_combine(self):
        from model_pack_repeat_tools import combine
        try:
            combined = combine()
        except Exception as e:
            cmds.warning(f"Combine failed: {e}")
            return
        if combined:
            from model_pack_repeat import remember
            remember("Combine", combine)

    def tool_separate(self):
        from model_pack_repeat_tools import separate
        try:
            parts = separate()
        except Exception as e:
            cmds.warning(f"Separate failed: {e}")
            return
        if parts:
            from model_pack_repeat import remember
            remember("Separate", separate)

    def tool_extract_faces(self):
        faces = cmds.filterExpand(sm=34)
        if not faces:
            cmds.warning("Select faces to extract.")
            return
        obj = faces[0].split('.')[0]
        target_parent = self.get_parent(obj)
        cmds.undoInfo(openChunk=True, chunkName="ModelPack_ExtractFaces")
        try:
            dup = cmds.duplicate(obj, name=f"{obj}_Extracted")[0]
            face_indices = [f.split('[')[1].split(']')[0] for f in faces]
            dup_faces_to_keep = [f"{dup}.f[{idx}]" for idx in face_indices]
            cmds.select(dup_faces_to_keep, r=True)
            cmds.InvertSelection()
            cmds.delete()
            cmds.delete(dup, ch=True)
            current_dup_parent = self.get_parent(dup)
            if target_parent and current_dup_parent != target_parent:
                dup = cmds.parent(dup, target_parent)[0]
            cmds.select(dup, r=True)
        except Exception as e:
            cmds.warning(f"Extract Faces failed: {e}")
        finally:
            cmds.undoInfo(closeChunk=True)

    def tool_detach_faces(self):
        faces = cmds.filterExpand(sm=34)
        if not faces:
            cmds.warning("Select faces to detach.")
            return
        obj = faces[0].split('.')[0]
        target_parent = self.get_parent(obj)
        obj_short = obj.split('|')[-1]
        face_indices = [f.split('[')[1].split(']')[0] for f in faces]
        cmds.undoInfo(openChunk=True, chunkName="ModelPack_DetachFaces")
        try:
            dup = cmds.duplicate(obj, name=f"{obj_short}_Detached")[0]
            keep = [f"{dup}.f[{idx}]" for idx in face_indices]
            cmds.select(keep, r=True)
            cmds.InvertSelection()
            to_remove = cmds.filterExpand(sm=34)
            if to_remove:
                cmds.delete(to_remove)
            cmds.delete(dup, ch=True)
            cmds.delete([f"{obj}.f[{idx}]" for idx in face_indices])
            cmds.delete(obj, ch=True)
            cur_parent = self.get_parent(dup)
            if target_parent and cur_parent != target_parent:
                dup = cmds.parent(dup, target_parent)[0]
            cmds.select(dup, r=True)
        except Exception as e:
            cmds.warning(f"Detach Faces failed: {e}")
        finally:
            cmds.undoInfo(closeChunk=True)

    def _stop_symmetry(self):
        panel = self._symmetry_panel
        if panel is None:
            return
        self._symmetry_panel = None
        try:
            panel.options.restore()
        finally:
            panel.hide()
            panel.deleteLater()
            if not getattr(self, '_model_pack_closed', False):
                self._sync_slide_button()

    def tool_symmetry_edit(self):
        from model_pack_theme import show_cursor_panel
        if self._symmetry_panel is not None:
            self._stop_symmetry()
            return False
        if cmds.symmetricModelling(q=True, topoSymmetry=True):
            cmds.warning('Symmetry Edit: сначала отключите Topology Symmetry в Maya.')
            return False
        from model_pack_symmetry import selected_mesh, only_selected
        retop = getattr(self, '_retop_panel', None)
        editing_lp = retop is not None and retop.viewport.mode is not None
        target = retop.session.target if editing_lp else selected_mesh()
        if target is None or not target.isValid() or (not editing_lp and not only_selected(target)):
            cmds.warning('Symmetry Edit: выберите один меш или его компоненты.')
            self._sync_slide_button()
            return False
        # A persistent setting can coexist with the current tool and its panel.
        panel = QtWidgets.QWidget(self)
        panel.setObjectName('modelPackSettingssymmetry_edit')
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setContentsMargins(0, 5, 0, 0)
        panel.options = SymmetryEditWidget(panel)
        panel.options.target_path = target
        layout.addWidget(panel.options)
        self._symmetry_panel = panel
        panel._model_pack_close = self._stop_symmetry
        try:
            panel.options.activate()
            if editing_lp:
                panel.options.handles.setChecked(False)
            show_cursor_panel(self, panel, 'Symmetry Edit')
            self._sync_slide_button()
            return True
        except Exception:
            self._stop_symmetry()
            raise

    def tool_mirror(self):
        return self._activate_modifier('mirror_cut')
    def _mirror_cut(self, obj, direction, is_world, pivot, threshold):
        cmds.polyMirrorFace(obj, cutMesh=True, axis=direction // 2,
                            axisDirection=direction % 2, mirrorAxis=2 if is_world else 1,
                            mergeMode=1, mergeThreshold=threshold, mergeThresholdType=1,
                            worldSpace=is_world, pivot=pivot, ch=True)

    def tool_mirror_duplicate(self):
        return self._activate_modifier('mirror_dup')
    # ------------------------------------------------------------------ #
    # CLONE + SLIDE
    # ------------------------------------------------------------------ #
    def _clone_mode(self):
        return ("relative", "uniform")[int(cmds.optionVar(q="ModelPack_CloneOffsetMode"))]

    def _edge_count(self, bevel=False):
        key = "ModelPack_BevelEdgeCount" if bevel else "ModelPack_CloneEdgeCount"
        return min(16, max(1, int(cmds.optionVar(q=key))))

    def _set_edge_count(self, count, bevel=False):
        key = "ModelPack_BevelEdgeCount" if bevel else "ModelPack_CloneEdgeCount"
        cmds.optionVar(intValue=(key, count))
        slide_ui.set_edge_count(count, bevel=bevel)

    def _edge_bias(self, bevel=False):
        key = ("ModelPack_BevelOuterSpacingPercent" if bevel else
               "ModelPack_CloneSecondaryPercent")
        value = int(cmds.optionVar(q=key))
        return min(100, max(0, value if bevel else ((value + 2) // 5) * 5))

    def _set_edge_bias(self, percent, bevel=False):
        percent = int(percent)
        percent = min(100, max(0, percent if bevel else ((percent + 2) // 5) * 5))
        key = ("ModelPack_BevelOuterSpacingPercent" if bevel else
               "ModelPack_CloneSecondaryPercent")
        cmds.optionVar(intValue=(key, percent))
        slide_ui.set_edge_distribution(percent, bevel=bevel)
        return percent

    def _add_edge_count(self, menu, bevel=False):
        menu.addSeparator()
        action = QtWidgets.QWidgetAction(menu)
        widget = QtWidgets.QWidget(menu)
        layout = QtWidgets.QGridLayout(widget)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.addWidget(QtWidgets.QLabel("Количество рёбер", widget), 0, 0)
        spin = QtWidgets.QSpinBox(widget)
        spin.setRange(1, 16)
        spin.setValue(self._edge_count(bevel))
        layout.addWidget(spin, 0, 1)
        label = QtWidgets.QLabel("Шаг доп. рёбер" if bevel else "Положение доп. рёбер", widget)
        label.setToolTip(
            "Шаг дополнительных рёбер в процентах от ширины при подтверждении. Дальше шаг сохраняется при изменении ширины."
            if bevel else
            "50% — равные интервалы; меньше — к исходному ребру, больше — к ведущему.\n"
            "На 0% и 100% промежуточные рёбра объединяются с краем."
        )
        layout.addWidget(label, 1, 0)
        bias_spin = QtWidgets.QSpinBox(widget)
        bias_spin.setRange(0, 100)
        bias_spin.setSingleStep(1 if bevel else 5)
        bias_spin.setKeyboardTracking(False)
        bias_spin.setSuffix("%")
        bias_spin.setValue(self._edge_bias(bevel))
        bias_spin.setEnabled(spin.value() > 1)
        bias_spin.setToolTip(label.toolTip())
        layout.addWidget(bias_spin, 1, 1)
        spin.valueChanged.connect(lambda value: self._set_edge_count(value, bevel))
        spin.valueChanged.connect(lambda value: bias_spin.setEnabled(value > 1))
        def set_bias(value):
            snapped = self._set_edge_bias(value, bevel)
            if bias_spin.value() != snapped:
                bias_spin.blockSignals(True)
                bias_spin.setValue(snapped)
                bias_spin.blockSignals(False)
        bias_spin.valueChanged.connect(set_bias)
        action.setDefaultWidget(widget)
        menu.addAction(action)

    def tool_slide(self):
        self._prepare_tool("clone")
        if slide_ui.active():
            slide_ui.deactivate_drag()
            self._close_edit_panel();self._active_tool=None
        else:
            slide_ui.set_edge_distribution(self._edge_bias())
            slide_ui.activate_drag(mode=self._clone_mode(), count=self._edge_count())
            self._show_edit_panel('clone')
        self._sync_slide_button()

    def _sync_slide_button(self):
        self._position_selection_palette()
        retop = getattr(self, "_retop_panel", None)
        retop_companion = (self._active_tool == 'selection' or getattr(self, '_retop_mirror', False) or
                           (self._active_tool == 'recurve' and getattr(self, '_recurve_panel', None) is not None))
        if (retop is not None and retop.session.context and cmds.currentCtx() != retop.session.context
                and not retop_companion
                and not (om.MGlobal.isUndoing() or om.MGlobal.isRedoing() or retop.lp_sync.isActive())):
            retop.stop()
        timer = getattr(self, '_scene_reset_timer', None)
        if timer is not None and timer.isActive():
            return
        model_pack_fast_draft.sync(self)
        model_pack_pencil_curve.sync(self)
        model_pack_curve_editor.sync(self)
        model_pack_floater_pattern.sync(self)
        model_pack_offset.sync(self)
        model_pack_quad_dome.sync(self)
        model_pack_conform_lattice.sync(self)
        model_pack_floater.sync(self)
        model_pack_recurve.sync_buttons(self)
        context = cmds.currentCtx()
        if (context!=self._last_context and self._active_tool is None and not self._changing_tool
                and gesture_bevel_ui._TOOLBOX is self and not gesture_bevel_ui._MANUAL_SELECT):
            gesture_bevel_ui._hide_values()
        self._last_context = context
        if not self._changing_tool:
            if slide_ui._SESSION is not None and context!=slide_ui._SESSION['context']:
                slide_ui._on_finalize()
            if self._active_tool=='linear_shift' and context!=linear_shift_ui.CONTEXT and linear_shift_ui._FILTER is not None:
                linear_shift_ui.shutdown()
            allowed = {"bevel":(gesture_bevel_ui.CONTEXT,),"clone":(slide_ui._CONTEXT,),
                       "slide_bevel":(slide_ui._BEVEL_CONTEXT,),
                       "unbevel":("selectSuperContext",unbevel_ui.CONTEXT),
                       "selection":("selectSuperContext",selection_ui.CONTEXT),
                       "hard_edges":("selectSuperContext",),
                       "linear_shift":(linear_shift_ui.CONTEXT,)}
            if gesture_bevel_ui._MANUAL_SELECT:
                allowed['bevel'] += ('selectSuperContext',)
            if selection_ui.path_enabled():allowed['selection']+=('moveSuperContext','RotateSuperContext','scaleSuperContext')
            if self._active_tool not in EDITABLE and self._active_tool in allowed and cmds.currentCtx() not in allowed[self._active_tool]:
                if self._active_tool == 'selection' and retop is not None:
                    self._finish_retop_select()
                else:
                    self._prepare_tool(None)
        self._sync_angle_selection_mode()
        if hasattr(self,"selection_button"):
            self.selection_button.setChecked(not self.selection_panel.isHidden())
            self.selection_actions['Region'].setChecked(selection_ui.active())
            self.selection_actions['Path'].setChecked(selection_ui.path_enabled())
            self.selection_actions['Angle Select'].setChecked(
                self._hard_edge_session is not None or selection_ui.angle_threshold() is not None)
            if (getattr(self, '_selection_value_kind', None) == 'angle_expand'
                    and selection_ui.angle_threshold() is None):
                self._show_selection_value(None)
            for across, label in ((False, 'Along Loop'), (True, 'Across Loop')):
                self.selection_actions[label].setChecked(
                    self._selection_repeat is not None and self._selection_repeat[0] == across)
        if hasattr(self,"linear_shift_button"):
            self.linear_shift_button.setChecked(linear_shift_ui.active() or self._edit_kind=='linear_shift')
        if hasattr(self, "unbevel_button"):
            self.unbevel_button.setChecked(not self.unbevel_panel.isHidden())
        if hasattr(self, "gesture_bevel_button"):
            self.gesture_bevel_button.setChecked(gesture_bevel_ui.active() or gesture_bevel_ui._MANUAL_SELECT)
        try:
            is_active = slide_ui.active()
            bevel_active = slide_ui.active_bevel()
        except Exception:
            is_active = False
            bevel_active = False
        if self._edit_panel is not None and hasattr(self._edit_panel,'resume'):
            active={'clone':is_active,'slide_bevel':bevel_active,'linear_shift':linear_shift_ui.active()}
            self._edit_panel.resume.setEnabled(not active.get(self._edit_kind,False))
        self.slide_button.setChecked(is_active or self._edit_kind=='clone')
        icon = "slide_active.png" if is_active else "slide_inactive.png"
        self.slide_button.setIcon(QtGui.QIcon(os.path.join(self.icon_path, icon)))
        self.bevel_button.setChecked(bevel_active or self._edit_kind=='slide_bevel')
        bevel_icon = "slide_bevel_on.png" if bevel_active else "slide_bevel_off.png"
        self.bevel_button.setIcon(QtGui.QIcon(os.path.join(self.icon_path, bevel_icon)))
        for button in self.findChildren(ModelPackButton):
            if button.text() == 'Symmetry Edit':
                button.setChecked(self._symmetry_panel is not None)
                continue
            kind={'Mirror Cut':'mirror_cut','Mirror Dup':'mirror_dup','Reset Tube':'reset_tube','Edge Flow':'edge_flow',
                  'Make Planar':'make_planar'}.get(button.text())
            if kind is not None:button.setChecked(self._edit_kind==kind)

    def _set_clone_mode(self, mode):
        cmds.optionVar(intValue=("ModelPack_CloneOffsetMode", 0 if mode == "relative" else 1))
        if slide_ui.active():
            slide_ui.activate_drag(mode=mode)

    def show_slide_context_menu(self, pos):
        sender = self.sender()
        menu = QtWidgets.QMenu(self)
        group = UniversalActionGroup(menu)
        for label, mode in (('Relative', "relative"),
                            ('Uniform Width', "uniform")):
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self._clone_mode() == mode)
            group.addAction(action)
            action.triggered.connect(lambda checked=False, m=mode: self._set_clone_mode(m))
        self._add_edge_count(menu)
        menu.exec_(sender.mapToGlobal(pos))

    def _bevel_mode(self):
        return ("relative", "uniform")[int(cmds.optionVar(q="ModelPack_BevelOffsetMode"))]

    def tool_slide_bevel(self):
        self._prepare_tool("slide_bevel")
        if slide_ui.active_bevel():
            slide_ui.deactivate_bevel_drag()
            self._close_edit_panel();self._active_tool=None
        else:
            slide_ui.set_edge_distribution(self._edge_bias(True), bevel=True)
            slide_ui.activate_bevel_drag(mode=self._bevel_mode(), count=self._edge_count(True))
            self._show_edit_panel('slide_bevel')
        self._sync_slide_button()

    def tool_linear_shift(self):
        self._prepare_tool("linear_shift")
        if linear_shift_ui.activate():self._show_edit_panel('linear_shift')
        else:self._close_edit_panel();self._active_tool=None
        self._sync_slide_button()

    def tool_make_planar(self):
        if self._edit_kind == 'make_planar':
            self._close_edit_panel()
        else:
            self._show_edit_panel('make_planar')
        self._sync_slide_button()

    def tool_circulize(self):
        from model_pack_linear_shift.planar import circulize
        try:
            result = circulize()
        except (RuntimeError, ValueError) as error:
            cmds.warning(f'Circulize: {error}')
            return
        from model_pack_repeat import remember
        from model_pack_repeat_tools import circulize as repeat_circulize
        remember("Circulize", repeat_circulize)
        return result

    def _linear_shift_menu(self):
        menu=QtWidgets.QMenu(self);group=UniversalActionGroup(menu)
        menu._frame_group=group
        for label,mode in (('Local',"local"),('Global',"global"),('World',"world")):
            action=menu.addAction(label);action.setCheckable(True)
            action.setChecked(linear_shift_ui.frame_mode()==mode);group.addAction(action)
            action.triggered.connect(lambda checked=False,value=mode:linear_shift_ui.set_frame_mode(value))
        row=QtWidgets.QWidget(menu);layout=QtWidgets.QHBoxLayout(row)
        layout.setContentsMargins(6,4,6,4);layout.setSpacing(4)
        axis_group=QtWidgets.QButtonGroup(row);axis_group.setExclusive(True)
        row._axis_group=axis_group
        selected_axis=linear_shift_ui.plane_axis()
        def choose_axis(axis):
            linear_shift_ui.set_plane_axis(axis);menu.close()
        for axis in ('x','y','z'):
            button=QtWidgets.QPushButton(axis.upper(),row);button.setCheckable(True)
            button.setObjectName('planeSlideAxis'+axis.upper())
            button.setToolTip('Нормаль плоскости: '+axis.upper())
            button.setMinimumSize(36,24)
            button.setStyleSheet('')
            button.setChecked(selected_axis==axis);button.setEnabled(selected_axis is not None)
            axis_group.addButton(button);layout.addWidget(button)
            button.clicked.connect(lambda checked=False,value=axis:choose_axis(value))
        action=QtWidgets.QWidgetAction(menu);action.setDefaultWidget(row);menu.addAction(action)
        return menu

    def show_linear_shift_menu(self,pos):
        sender=self.sender() or self.linear_shift_button
        self._linear_shift_menu().exec_(sender.mapToGlobal(pos))

    def tool_gesture_bevel(self):
        self._prepare_tool("bevel")
        gesture_bevel_ui.activate(self)
        self._sync_slide_button()

    def tool_unbevel(self):
        self._prepare_tool("unbevel")
        showing = self.unbevel_panel.isHidden()
        if showing:
            if cmds.currentCtx()!='selectSuperContext':cmds.setToolTo("selectSuperContext")
            show_cursor_panel(self, self.unbevel_panel, 'UnBevel')
        else:
            unbevel_ui.shutdown()
            self._active_tool = None
            self.unbevel_panel.hide()
        self._sync_slide_button()

    def eventFilter(self, watched, event):
        if (watched is getattr(self, 'selection_panel', None)
                and event.type() == QtCore.QEvent.Wheel
                and getattr(self, '_selection_value_kind', None)):
            steps = event.angleDelta().y()
            if steps:
                self.selection_value.stepBy(1 if steps > 0 else -1)
                return True
        return super().eventFilter(watched, event)

    def _show_selection_value(self, kind, value=0):
        if kind is None and not self.selection_panel.isHidden():
            kind = 'skip'
            value = cmds.optionVar(q='ModelPack_SelectionSkip')
        self._selection_value_kind = kind
        if kind:
            angle = kind in ('angle', 'angle_expand')
            scale = 10 if kind == 'angle' else 1
            maximum = 180 if angle else 1000
            with QtCore.QSignalBlocker(self.selection_value), QtCore.QSignalBlocker(self.selection_slider):
                self.selection_value.setDecimals(1 if kind == 'angle' else 0)
                self.selection_value.setRange(0, maximum)
                self.selection_value.setValue(value)
                self.selection_value.setAccessibleName('Angle' if angle else 'Skip')
                self.selection_slider.setRange(0, maximum * scale)
                self.selection_slider.setSingleStep(scale)
                self.selection_slider.setValue(round(value * scale))
        self.selection_value.setVisible(bool(kind))
        self.selection_slider.setVisible(bool(kind))
        self._position_selection_palette()

    def _selection_slider_changed(self, value):
        self.selection_value.setValue(value / (10 if self._selection_value_kind == 'angle' else 1))

    def _selection_value_changed(self, value):
        if self._sync_angle_selection_mode():
            return
        kind = self._selection_value_kind
        angle = kind == 'angle'
        with QtCore.QSignalBlocker(self.selection_slider):
            self.selection_slider.setValue(round(value * (10 if angle else 1)))
        if angle:
            self._hard_edge_angle_changed(value)
        elif kind == 'angle_expand':
            selection_ui.set_angle_threshold(int(value))
        elif kind == 'skip':
            cmds.optionVar(intValue=('ModelPack_SelectionSkip', int(value)))
            if self._selection_repeat is not None:
                across, seed, previous = self._selection_repeat
                if previous == selection_ui.path_mode.snapshot().components:
                    self._apply_selection_repeat(across, seed, int(value))

    def _set_selection_panel_visible(self, visible):
        panel = self.selection_panel
        if visible and getattr(self, '_dock_scroll', None) is not None:
            popup = getattr(panel, '_model_pack_cursor_popup', None)
            if popup is not None:
                popup.release_panel()
                panel._model_pack_cursor_popup = None
            self._attach_selection_palette()
        elif not visible:
            self._stop_hole_overlay()
            self._clear_hard_edges()
            self._clear_selection_repeat()
            panel.hide()
            self._detach_selection_palette()
        if visible:
            self._show_selection_value('skip', cmds.optionVar(q='ModelPack_SelectionSkip'))
            if self._dock_scroll is None:
                show_cursor_panel(self, panel, 'Select')
                return
        else:
            self._show_selection_value(None)
        panel.setVisible(visible)
        self._position_selection_palette()

    def _attach_selection_palette(self):
        if getattr(self, '_selection_palette', None) is not None:
            return
        # A native Maya viewport can cover Qt children of the main window.
        # An owned tool window stays above its Maya parent without taking focus on show.
        self._selection_palette = create_tool_palette(
            self, self._dock_scroll.window(), self.selection_panel, 'modelPackSelectionPalette')
        self.selection_panel.layout().setContentsMargins(0, 0, 0, 0)

    def _position_selection_palette(self):
        retop = getattr(self, '_retop_panel', None)
        if retop is not None:
            retop.sync_palette()
        host = getattr(self, '_selection_palette', None)
        if host is None:
            return
        anchor = self._dock_scroll
        visible = anchor.isVisible() and self.isVisible() and not self.selection_panel.isHidden()
        if visible:
            host.adjustSize()
            corner = anchor.mapToGlobal(QtCore.QPoint(0, anchor.height()))
            screen = QtGui.QGuiApplication.screenAt(corner) or anchor.screen()
            bounds = screen.availableGeometry()
            x = corner.x() - host.width() - 6
            y = corner.y() - host.height() - 6
            retop_palette = retop.palette if retop is not None else None
            if retop_palette is not None and retop_palette.isVisible():
                y = retop_palette.geometry().top() - host.height() - 6
            host.move(min(max(bounds.left(), x), bounds.right() - host.width() + 1),
                      min(max(bounds.top(), y), bounds.bottom() - host.height() + 1))
            if host.isHidden():
                host.show()
                host.raise_()
        else:
            host.hide()

    def _detach_selection_palette(self):
        host = getattr(self, '_selection_palette', None)
        if host is None:
            return
        self._selection_palette = None
        host.hide()
        self.selection_panel.setParent(self)
        self.selection_panel.layout().setContentsMargins(0, 5, 0, 0)
        host.deleteLater()

    def tool_selection(self):
        showing = self.selection_panel.isHidden()
        if showing:
            self._selection_compact_size = QtCore.QSize(self.size())
        elif self._active_tool == "selection":
            self._finish_retop_select()
        self._set_selection_panel_visible(showing)
        self.layout().activate()
        if not showing and self._selection_compact_size is not None:
            self.resize(self.width(), max(self._selection_compact_size.height(), self.sizeHint().height()))
            self._selection_compact_size = None
        self._sync_slide_button()

    def retop_selection_owns_input(self):
        return (self._active_tool == 'selection'
                and (selection_ui.active() or selection_ui.path_enabled() or selection_ui.angle_threshold() is not None))

    def _finish_retop_select(self, resume=True):
        selection_ui.shutdown(clear_growth=False)
        retop = getattr(self, '_retop_panel', None)
        self._active_tool = model_pack_retop.KIND if retop is not None else None
        if (retop is not None and resume and retop.viewport.mode is not None
                and retop.session.context != cmds.currentCtx()):
            retop.start_session(native=retop.native_context_enabled())

    def _run_retop_select(self, action, *, interactive=False, region=False, periodic=False):
        from model_pack_bevel.session import without_undo

        retop = getattr(self, '_retop_panel', None)
        if not periodic:
            self._clear_selection_repeat()
        self._prepare_tool('selection', keep_retop=True)
        if retop is not None and interactive:
            retop.viewport.restore_cursor()
        if retop is not None and not self.retop_selection_owns_input():
            target = retop.resolve_lp_target()
            if target is not None:
                components = retop.selection_components()
                if region and any('.f[' not in component for component in components):
                    components = []
                with without_undo():
                    cmds.select(components or [target.fullPathName()], replace=True)
        result = action()
        if retop is not None:
            if result and not interactive:
                retop.sync_selection_mask(force=True)
            if not interactive or not result:
                self._finish_retop_select()
        self._sync_slide_button()
        return result

    def tool_selection_region(self):
        return self._run_retop_select(selection_ui.activate_region, interactive=True, region=True)

    def tool_selection_grow(self,shrink=False):
        return self._run_retop_select(lambda: selection_ui.grow(shrink=shrink))

    def tool_selection_path(self):
        if self.selection_panel.isHidden():
            self.tool_selection()
        return self._run_retop_select(lambda: selection_ui.toggle_path(self), interactive=True)

    def _clear_selection_repeat(self):
        if getattr(self, '_selection_repeat', None) is not None:
            self._selection_repeat = None
            self._show_selection_value(None)

    def _apply_selection_repeat(self, across, seed, skip):
        result = selection_ui.periodic(across=across, skip=skip, targets=seed)
        if result:
            self._selection_repeat = (across, seed, selection_ui.path_mode.snapshot().components)
        return result

    def tool_selection_periodic(self, across=False):
        if self.selection_panel.isHidden():
            self.tool_selection()
        def apply_repeat():
            current = selection_ui.path_mode.snapshot().components
            old = self._selection_repeat
            try:
                seed = old[1] if old is not None and old[2] == current else selection_ui.periodic_targets()
            except ValueError as error:
                cmds.warning(str(error))
                return False
            skip = int(cmds.optionVar(q='ModelPack_SelectionSkip'))
            if not self._apply_selection_repeat(across, seed, skip):
                return False
            self._show_selection_value('skip', skip)
            return True
        return self._run_retop_select(apply_repeat, periodic=True)

    def _sync_angle_selection_mode(self):
        previous = self._angle_follow_kind
        if previous is None or self._changing_tool:
            return False
        if (self.selection_panel.isHidden() or
                (self._hard_edge_session is None and selection_ui.angle_expansion_kind() is None)):
            self._angle_follow_kind = None
            return False
        kind = selection_ui.angle_selection_mask_kind()
        if kind is None or kind == previous:
            return False
        # The delegated activation calls _sync_slide_button again.
        self._angle_follow_kind = None
        if kind == 'edge':
            self.tool_hard_edges()
        else:
            self.tool_selection_angle(kind)
        return True

    def tool_angle_select(self):
        kind = selection_ui.angle_component_kind()
        if self.selection_panel.isHidden():
            self.tool_selection()
        if kind in ('face', 'vertex'):
            if selection_ui.angle_expansion_kind() == kind:
                self._finish_angle_selection()
                return False
            return self.tool_selection_angle(kind)
        return self.tool_hard_edges()

    def _sync_angle_select_value(self, value):
        if getattr(self, '_selection_value_kind', None) != 'angle_expand':
            self._show_selection_value('angle_expand', value)
            return
        with QtCore.QSignalBlocker(self.selection_value), QtCore.QSignalBlocker(self.selection_slider):
            self.selection_value.setValue(value)
            self.selection_slider.setValue(value)

    def _finish_angle_selection(self):
        self._angle_follow_kind = None
        if self._active_tool == 'selection':
            self._finish_retop_select()
            self._sync_slide_button()

    def tool_selection_angle(self,kind=None):
        if self.selection_panel.isHidden():
            self.tool_selection()
        result=self._run_retop_select(
            lambda: selection_ui.activate_angle(kind, self._finish_angle_selection, self._sync_angle_select_value),interactive=True)
        if result:
            self._angle_follow_kind = selection_ui.angle_expansion_kind()
        elif not (selection_ui.active() or selection_ui.path_enabled()):
            self._finish_angle_selection()
        return result

    def _angle_menu(self,parent):
        menu=QtWidgets.QMenu('Angle Select',parent)
        for label,kind in (('Faces','face'),('Connected Edges','edge'),('Vertices','vertex')):
            menu.addAction(label).triggered.connect(lambda checked=False,mode=kind:self.tool_selection_angle(mode))
        return menu

    def _show_angle_menu(self,pos):
        button=self.selection_actions['Angle Select']
        menu=QtWidgets.QMenu(button)
        menu.addAction('Edges by Threshold').triggered.connect(self.tool_hard_edges)
        harden = menu.addAction('Harden Edge')
        harden.setEnabled(self._hard_edge_session is not None)
        harden.triggered.connect(self.tool_harden_edges)
        menu.addMenu(self._angle_menu(menu))
        menu.exec(button.mapToGlobal(pos))
        menu.deleteLater()

    def _selection_menu(self):
        menu = QtWidgets.QMenu(self)
        for label,command in (('Region Selection',self.tool_selection_region),
                              ("Path",self.tool_selection_path),
                              ('Directional Grow',lambda:self.tool_selection_grow()),
                              ('Directional Shrink',lambda:self.tool_selection_grow(shrink=True)),
                              ('Along Loop',lambda:self.tool_selection_periodic()),
                              ('Across Loop',lambda:self.tool_selection_periodic(across=True)),
                              ('Angle Select',self.tool_angle_select)):
            item=menu.addAction(label)
            if label=='Path':item.setCheckable(True);item.setChecked(selection_ui.path_enabled())
            item.triggered.connect(lambda checked=False,action=command:action())
        menu.addMenu(self._angle_menu(menu))
        return menu

    def show_selection_menu(self,pos):
        sender = self.sender() or self.selection_button
        self._selection_menu().exec_(sender.mapToGlobal(pos))

    def tool_remove_bevels(self):
        self._prepare_tool("unbevel")
        targets = {_mesh_fn(item.split('.')[0]).fullPathName() for item in cmds.ls(selection=True,long=True) or []
                   if '.f[' in item or '.e[' in item}
        known = set()
        for mesh,identity in self._bevel_group_topology.items():
            try:
                if self._bevel_mesh_identity(mesh)==identity:known.add(mesh)
            except (ValueError,RuntimeError):continue
        previous = self._bevel_groups
        self._remember_bevel_groups()
        face_maps = {}
        result = unbevel_ui.remove_selected(face_maps=face_maps)
        if result:
            try:
                groups = []
                data = {}
                for group in previous:
                    if group.mesh not in known:continue
                    if group.mesh not in targets:
                        groups.append(group);continue
                    if group.mesh not in known or group.mesh not in face_maps:continue
                    mapping = face_maps[group.mesh]
                    faces = {mapping[f] for f in group.faces if f in mapping}
                    if not faces:continue
                    if group.mesh not in data:data[group.mesh] = bevel_detection._Mesh(group.mesh)
                    groups.append(bevel_detection._group(data[group.mesh],faces,group.source))
                for mesh in sorted(targets-known):
                    groups.extend(g for g in bevel_detection.detect(mesh).groups
                                  if g.ready or not cmds.optionVar(q="ModelPack_FindBevelReadyOnly"))
                self._set_bevel_groups(groups, selected=False)
                self._remember_bevel_groups()
            except (ValueError,RuntimeError):self._set_bevel_groups(())
        self._sync_slide_button()
        return result

    def tool_find_bevels(self, seeded=None):
        self._prepare_tool("unbevel")
        ready_only=bool(cmds.optionVar(q="ModelPack_FindBevelReadyOnly"))
        def display(result):
            chosen=tuple(g for g in result if g.ready or not ready_only)
            self._bevel_group_states.clear()
            self._set_bevel_groups(chosen)
            self._remember_bevel_groups()
            self._sync_slide_button()
        result = bevel_detection.select_bevels(
            seeded=seeded,
            sensitivity=("strict", "normal", "extended")[max(0, min(2, int(
                cmds.optionVar(q="ModelPack_FindBevelSensitivity"))))],
            include_corners=bool(cmds.optionVar(q="ModelPack_FindBevelCorners")),
            ready_only=ready_only,_on_result=display)
        return result

    def _set_bevel_groups(self, groups, selected=True,open_panel=True):
        groups=tuple(groups)
        topology={mesh:self._bevel_mesh_identity(mesh) for mesh in {g.mesh for g in groups}}
        if groups==self._bevel_groups:
            self._bevel_group_topology=topology
            self.bevel_groups_list.blockSignals(True)
            try:
                for index in range(self.bevel_groups_list.count()):self.bevel_groups_list.item(index).setSelected(selected)
            finally:self.bevel_groups_list.blockSignals(False)
            if groups and open_panel and self.unbevel_panel.isHidden():self.tool_unbevel()
            return
        self._bevel_groups = tuple(groups)
        self._bevel_group_topology = topology
        self.bevel_groups_list.blockSignals(True)
        try:
            self.bevel_groups_list.clear()
            for index, group in enumerate(groups):
                parent = (cmds.listRelatives(group.mesh, parent=True, fullPath=True) or [group.mesh])[0]
                label = f"Фаска {index+1:02d} · {len(group.faces)} полигонов"
                if len(self._bevel_group_topology)>1:label = parent.rsplit('|',1)[-1]+" · "+label
                if not group.ready:label += " · проверить"
                item = QtWidgets.QListWidgetItem(label)
                item.setData(QtCore.Qt.UserRole, index)
                item.setToolTip(parent+"\n"+(group.reason or "Можно удалить через UnBevel."))
                self.bevel_groups_list.addItem(item)
                item.setSelected(selected)
        finally:self.bevel_groups_list.blockSignals(False)
        self.bevel_groups_label.setText(f"Найденные фаски: {len(groups)}")
        self.bevel_groups_label.setVisible(bool(groups))
        self.bevel_groups_list.setVisible(bool(groups))
        if groups and open_panel and self.unbevel_panel.isHidden():self.tool_unbevel()

    @staticmethod
    def _bevel_mesh_identity(mesh):
        from model_pack_bevel.search_cache import topology_identity
        return topology_identity(mesh)

    def _remember_bevel_groups(self):
        # Include meshes whose last group was removed, so Undo can restore
        # their rows even when the current list is empty.
        meshes = set(self._bevel_group_topology)
        if self._bevel_group_states:meshes.update(self._bevel_group_states[-1][0])
        try:
            identities = {m:self._bevel_mesh_identity(m) for m in meshes if cmds.objExists(m)}
            if any(identities.get(m)!=identity for m,identity in self._bevel_group_topology.items()):return
        except (ValueError,RuntimeError):return
        state = (identities,self._bevel_groups)
        if not self._bevel_group_states or state != self._bevel_group_states[-1]:
            self._bevel_group_states.append(state)
            self._bevel_group_states = self._bevel_group_states[-16:]

    def _restore_bevel_groups(self, *args):
        current={}
        for identities,groups in reversed(self._bevel_group_states):
            try:
                for mesh in identities:
                    if mesh not in current:current[mesh]=self._bevel_mesh_identity(mesh)
                if all(current[m]==identity for m,identity in identities.items()):
                    if groups != self._bevel_groups:self._set_bevel_groups(groups,selected=False,open_panel=False)
                    return
            except (ValueError,RuntimeError):continue

    def _select_bevel_groups(self):
        groups = [self._bevel_groups[item.data(QtCore.Qt.UserRole)] for item in self.bevel_groups_list.selectedItems()]
        try:
            cmds.setToolTo("selectSuperContext")
            # Cached indices must never select unrelated faces after a merge,
            # external edit or deletion of the object.
            for group in groups:
                if self._bevel_mesh_identity(group.mesh) != self._bevel_group_topology[group.mesh]:
                    raise ValueError("Сетка изменилась. Нажмите «Найти фаски» для обновления списка.")
            cmds.undoInfo(openChunk=True,chunkName="Select bevel group")
            try:
                if groups:
                    cmds.selectMode(component=True)
                    cmds.selectType(allComponents=False);cmds.selectType(polymeshFace=True)
                    parents = list({(cmds.listRelatives(g.mesh,parent=True,fullPath=True) or [g.mesh])[0] for g in groups})
                    cmds.hilite(parents,replace=True)
                    cmds.select([g.mesh+f".f[{f}]" for g in groups for f in g.faces],replace=True)
                else:cmds.select(clear=True)
            finally:cmds.undoInfo(closeChunk=True)
        except (ValueError,RuntimeError) as error:
            self._set_bevel_groups(())
            cmds.warning("UnBevel: "+str(error))

    def _unbevel_menu(self):
        menu = QtWidgets.QMenu(self)
        menu.addAction('Find Bevels in Selected Meshes').triggered.connect(
            lambda checked=False: self.tool_find_bevels(seeded=False))
        menu.addAction('Expand from Selected Bevel Faces').triggered.connect(
            lambda checked=False: self.tool_find_bevels(seeded=True))
        menu.addSeparator()
        sensitivity = menu.addMenu('Search Sensitivity')
        group = UniversalActionGroup(sensitivity)
        for index, label in enumerate(('Strict', 'Normal', 'Extended')):
            action = sensitivity.addAction(label)
            action.setCheckable(True)
            action.setChecked(cmds.optionVar(q="ModelPack_FindBevelSensitivity") == index)
            group.addAction(action)
            action.triggered.connect(lambda checked=False, value=index: cmds.optionVar(
                intValue=("ModelPack_FindBevelSensitivity", value)))
        for label, key in (('Include Corners', "ModelPack_FindBevelCorners"),
                           ('UnBevel Ready Only', "ModelPack_FindBevelReadyOnly")):
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(bool(cmds.optionVar(q=key)))
            action.triggered.connect(lambda checked, name=key: cmds.optionVar(intValue=(name, int(checked))))
        return menu

    def show_unbevel_menu(self, pos):
        sender = self.sender() or self.find_bevel_button
        self._unbevel_menu().exec_(sender.mapToGlobal(pos))

    def show_gesture_bevel_menu(self, pos):
        sender = self.sender() or self.gesture_bevel_button
        gesture_bevel_ui.show_menu(self, sender.mapToGlobal(pos))

    def _close_for_maya_exit(self, *_):
        from shiboken6 import delete, isValid

        # Maya can exit before Qt dispatches a deferred widget deletion.
        if isValid(self) and self.close() and isValid(self):
            delete(self)

    def tool_surface_fit(self):
        return model_pack_surface_fit_ui.toggle(self)

    def _rescan_nonplanar_hp(self, *_):
        panel = getattr(self, '_nonplanar_hp_panel', None)
        if panel is not None:
            panel.run(panel.rescan_after_undo)

    def closeEvent(self, event):
        if not hasattr(self, 'selection_panel'):
            super().closeEvent(event)
            return
        if getattr(self, '_model_pack_closed', False):
            event.accept()
            return
        self._model_pack_closed = True
        self._multicut_guard.close()

        for cleanup in (self._stop_symmetry, lambda: model_pack_retop.close(self),
                        lambda: self._set_selection_panel_visible(False)):
            try:
                cleanup()
            except RuntimeError as error:
                cmds.warning(f'Model Pack: {error}')
        customize = getattr(self, '_customize', None)
        self._customize = None
        from shiboken6 import isValid
        if customize is not None and isValid(customize):
            try:
                customize.close()
            except RuntimeError as error:
                cmds.warning(f'Model Pack: {error}')
        self._window_mode_timer.stop()
        self._release_check_timer.stop()
        self._scene_reset_timer.stop()
        for callback in self._scene_guard_callbacks:
            om.MMessage.removeCallback(callback)
        self._scene_guard_callbacks.clear()
        model_pack_surface_fit_ui.close(self)
        model_pack_curve_mesh.close(self)
        model_pack_nonplanar_hp.close(self)
        model_pack_lp_maker.close(self)
        for callback in self._nonplanar_hp_callbacks:
            om.MMessage.removeCallback(callback)
        if self._exit_callback is not None:
            om.MMessage.removeCallback(self._exit_callback)
            self._exit_callback = None
        self._auto_merge.close()
        self.slide_timer.stop()
        from model_pack_draft import cap_menu
        cap_menu.detach(self)
        model_pack_fast_draft.shutdown()
        model_pack_pencil_curve.shutdown()
        model_pack_curve_editor.shutdown()
        model_pack_duplicator.shutdown()
        weld_tool.shutdown()
        model_pack_floater_pattern.shutdown()
        model_pack_offset.shutdown()
        model_pack_quad_dome.shutdown()
        model_pack_conform_lattice.shutdown()
        model_pack_floater.shutdown()
        model_pack_recurve.detach(self)
        self._clear_hard_edges()
        self._close_edit_panel()
        slide_ui.deactivate_drag();slide_ui.deactivate_bevel_drag()
        selection_ui.shutdown()
        linear_shift_ui.shutdown()
        for callback in self._bevel_group_callbacks:om.MMessage.removeCallback(callback)
        self._bevel_group_callbacks = []
        self.unbevel_panel.hide()
        unbevel_ui.shutdown()
        if gesture_bevel_ui._TOOLBOX is self:
            gesture_bevel_ui.shutdown()
        super().closeEvent(event)

    def tool_auto_merge(self):
        self._auto_merge.set_enabled(self.auto_merge_button.isChecked())

    def show_boolean_menu(self):
        from model_pack_tool_icons import icon

        button = self.boolean_button
        menu = QtWidgets.QMenu(button)
        menu.setObjectName("modelPackBooleanMenu")
        for operation in ("union", "difference"):
            label = operation.title()
            action = menu.addAction(icon(f"Boolean {label}"), label)
            action.setData(operation)
        try:
            action = menu.exec(button.mapToGlobal(QtCore.QPoint(0, button.height())))
            if action is not None:
                self.tool_boolean(action.data())
        finally:
            menu.deleteLater()

    def tool_boolean(self, operation):
        import model_pack_boolean
        self._prepare_tool(None)
        return model_pack_boolean.run(operation)

    def _auto_merge_menu(self):
        return model_pack_auto_merge.distance_menu(self,self._auto_merge)

    def show_auto_merge_menu(self,pos):
        sender=self.sender() or self.auto_merge_button
        menu=self._auto_merge_menu()
        try:menu.exec(sender.mapToGlobal(pos))
        finally:menu.deleteLater()

    def _set_bevel_mode(self, mode):
        cmds.optionVar(intValue=("ModelPack_BevelOffsetMode", 0 if mode == "relative" else 1))
        slide_ui.set_bevel_mode(mode)

    def show_bevel_context_menu(self, pos):
        sender = self.sender()
        menu = QtWidgets.QMenu(self)
        group = UniversalActionGroup(menu)
        for label, mode in (('Relative', "relative"),
                            ('Uniform Width', "uniform")):
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self._bevel_mode() == mode)
            group.addAction(action)
            action.triggered.connect(lambda checked=False, m=mode: self._set_bevel_mode(m))
        self._add_edge_count(menu, bevel=True)
        menu.exec_(sender.mapToGlobal(pos))

    # ------------------------------------------------------------------ #
    # HARD EDGES — live angle selection and Maya Harden Edge
    # ------------------------------------------------------------------ #
    def tool_hard_edges(self):
        if self.selection_panel.isHidden():
            self.tool_selection()
        self._clear_selection_repeat()
        self._prepare_tool('hard_edges')
        if self._hard_edge_session is not None:
            self._clear_hard_edges();self._active_tool=None;self._sync_slide_button();return
        try:
            regions = hard_edges.selected_face_regions()
            meshes = hard_edges.selected_meshes()
            if cmds.currentCtx()!='selectSuperContext':cmds.setToolTo('selectSuperContext')
            self._hard_edge_session=hard_edges.Selection(meshes, regions)
            from model_pack_theme import UndoGroup
            self._hard_edge_group=UndoGroup('Angle Select',self._clear_hard_edges)
            cmds.undoInfo(openChunk=True,chunkName='Angle Select')
            angle = float(cmds.optionVar(q='ModelPack_HardEdgeAngle'))
            try:self._hard_edge_session.apply(angle,configure=True)
            finally:cmds.undoInfo(closeChunk=True)
        except (ValueError,RuntimeError) as error:
            self._clear_hard_edges();self._active_tool=None;self._sync_slide_button()
            cmds.warning('Angle Select: '+str(error));return False
        self._show_selection_value('angle', angle)
        self._sync_slide_button()
        self._angle_follow_kind = 'edge'
        return True

    def _hard_edge_begin_drag(self):
        if self._hard_edge_session is not None and not self._hard_edge_chunk:
            cmds.undoInfo(openChunk=True,chunkName='Angle Select angle')
            self._hard_edge_chunk=True

    def _hard_edge_finish_drag(self):
        if self._hard_edge_chunk:
            self._hard_edge_chunk=False;cmds.undoInfo(closeChunk=True)

    def _clear_hard_edges(self):
        self._hard_edge_finish_drag()
        if self._hard_edge_session is not None:
            self._angle_follow_kind = None
            self._hard_edge_session.close();self._hard_edge_session=None
        if getattr(self, '_selection_value_kind', None) == 'angle':
            self._show_selection_value(None)
        group=getattr(self,'_hard_edge_group',None);self._hard_edge_group=None
        if group is not None:group.close()

    def _hard_edge_angle_changed(self,angle):
        cmds.optionVar(floatValue=('ModelPack_HardEdgeAngle',angle))
        if self._hard_edge_session is None:return
        try:
            self._hard_edge_session.apply(angle)
        except (ValueError,RuntimeError) as error:
            self._clear_hard_edges();self._active_tool=None;self._sync_slide_button()
            cmds.warning('Angle Select: '+str(error))

    def tool_harden_edges(self):
        self._hard_edge_finish_drag()
        try:
            hard_edges.harden_selected()
            return True
        except (ValueError,RuntimeError) as error:
            cmds.warning('Harden Edge: '+str(error));return False

    # ------------------------------------------------------------------ #
    # RESECT TUBE  (tube cross-section resampler)
    # ------------------------------------------------------------------ #
    def tool_resect_tube(self):
        return self._activate_modifier('reset_tube')

    def tool_resegments(self):
        model_pack_recurve.request(self, 'segments')

    def tool_control_curve(self):
        model_pack_recurve.request(self, 'controls')

    def tool_fast_draft(self):
        model_pack_fast_draft.toggle(self)

    def tool_check_normals(self):
        from model_pack_check_normals import toggle
        return toggle(self)

    def tool_renamer(self):
        from model_pack_renamer import toggle
        return toggle(self)

    def tool_clean_history(self):
        from model_pack_draft.cleanup import clean_history
        try:
            count = clean_history()
        except (ValueError, RuntimeError) as error:
            cmds.warning('Clean History: ' + str(error))
            return
        om.MGlobal.displayInfo(f'Clean History: мешей обработано — {count}.')

    def tool_pencil_curve(self):
        model_pack_pencil_curve.toggle(self)

    def tool_weld_floater(self):
        weld_tool.show_weld(self)

    def tool_intersect_curve(self):
        from model_pack_intersection_curve import create_intersection_curves
        try:
            return create_intersection_curves()
        except (ValueError, RuntimeError) as error:
            cmds.warning('Intersect Curve: ' + str(error))

    def tool_curve_editor(self):
        model_pack_curve_editor.toggle(self)

    def tool_floater_pattern(self):
        model_pack_floater_pattern.toggle(self)

    def tool_offset(self):
        model_pack_offset.toggle(self)

    def tool_quad_dome(self):
        model_pack_quad_dome.toggle(self)

    def tool_floater(self):
        model_pack_floater.toggle(self)

    def tool_crease(self):
        if self._edit_kind=='crease':
            self._close_edit_panel()
        else:
            self._prepare_tool('crease')
            self._show_edit_panel('crease')

    def _stop_hole_overlay(self):
        overlay = getattr(self, '_hole_overlay', None)
        if overlay is not None:
            overlay.close()
            self._hole_overlay = None
        self.selection_actions['Hole'].setChecked(False)

    def tool_selection_holes(self, checked=False, *, select=False):
        if select:
            return selection_ui.select_holes()
        if checked:
            self._hole_overlay = selection_ui.HoleOverlay()
        else:
            self._stop_hole_overlay()

    def show_fast_draft_menu(self,pos):
        menu=model_pack_fast_draft.pattern_menu(self)
        menu.exec_(self.fast_draft_button.mapToGlobal(pos))


DOCK_NAME = 'ModelPackWorkspaceControl'


def dispose_tool_palette(widget):
    from shiboken6 import isValid
    if isValid(widget):
        widget.hide()
        widget.deleteLater()


def close_toolbox():
    """Close embedded panels before deleting/reloading their Python classes."""
    from shiboken6 import isValid
    for widget in QtWidgets.QApplication.allWidgets():
        if isValid(widget) and QtCore.QObject.objectName(widget) == WORKSPACE_WINDOW_NAME:
            widget.close()
    if cmds.workspaceControl(DOCK_NAME, exists=True):
        cmds.deleteUI(DOCK_NAME)
    # Older builds could orphan these top-level windows if closeEvent raised.
    for widget in QtWidgets.QApplication.topLevelWidgets():
        if isValid(widget) and QtCore.QObject.objectName(widget) in (
                'modelPackRetopPalette', 'modelPackSelectionPalette'):
            dispose_tool_palette(widget)


def close_docked_toolbox():
    from shiboken6 import isValid
    for panel in QtWidgets.QApplication.allWidgets():
        if (isValid(panel) and QtCore.QObject.objectName(panel) == WORKSPACE_WINDOW_NAME
                and getattr(panel, "_dock_scroll", None) is not None):
            panel.close()


def show_docked_toolbox(panel):
    """Move the existing toolbox into Maya's native tab group."""
    import maya.OpenMayaUI as mui
    import shiboken6

    if panel._dock_scroll is not None:
        return
    if panel.isVisible():
        panel._floating_geometry = panel.geometry()
    scroll = None

    options = dict(label='Model Pack', retain=False, initialWidth=330,
                   minimumWidth=max(310, panel.minimumSizeHint().width() + 18))
    target = next((name for name in ('ModelingToolkit', 'AttributeEditor',
                                    'ChannelBoxLayerEditor')
                   if cmds.workspaceControl(name, exists=True)), None)
    if target:
        options['tabToControl'] = (target, -1)
    else:
        options['dockToMainWindow'] = ('right', False)
    cmds.workspaceControl(DOCK_NAME, **options)
    try:
        close_script = 'python("import tube_resection; tube_resection.close_docked_toolbox()");'
        mel.eval(f"workspaceControl -edit -closeCommand {quote_mel_string(close_script)} {DOCK_NAME}")
        pointer = mui.MQtUtil.findControl(DOCK_NAME)
        if not pointer:
            raise RuntimeError('Maya did not create the Model Pack workspace control.')
        container = shiboken6.wrapInstance(int(pointer), QtWidgets.QWidget)
        layout = container.layout()
        if layout is None:
            layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        scroll = QtWidgets.QScrollArea(container)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        layout.addWidget(scroll)
        cmds.workspaceControl(DOCK_NAME, edit=True, restore=True)
    except RuntimeError:
        if cmds.workspaceControl(DOCK_NAME, exists=True):
            cmds.deleteUI(DOCK_NAME)
        raise

    panel.setParent(scroll, QtCore.Qt.Widget)
    panel.setAttribute(QtCore.Qt.WA_TranslucentBackground, False)
    # A dock fills the available height, but the grid stays at its natural size.
    panel.layout().setAlignment(QtCore.Qt.AlignTop)
    panel._title_bar.set_docked(True)
    scroll.setWidget(panel)
    panel._dock_scroll = scroll
    panel.show()
    if not panel.selection_panel.isHidden():
        panel._set_selection_panel_visible(True)
    panel._sync_slide_button()
    set_docked(panel, True)


def show_floating_toolbox(panel):
    """Restore the classic standalone window without closing the toolbox."""
    scroll = panel._dock_scroll
    if scroll is not None:
        selection_visible = not panel.selection_panel.isHidden()
        panel._detach_selection_palette()
        scroll.takeWidget()
        panel._dock_scroll = None
        if selection_visible:
            panel._set_selection_panel_visible(True)
        try:
            if cmds.workspaceControl(DOCK_NAME, exists=True):
                cmds.deleteUI(DOCK_NAME)
        except RuntimeError:
            panel.setParent(scroll, QtCore.Qt.Widget)
            scroll.setWidget(panel)
            panel._dock_scroll = scroll
            panel.show()
            raise
    maya_window = get_maya_main_window()
    panel.setParent(maya_window, panel._floating_flags)
    panel.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
    panel.layout().setAlignment(QtCore.Qt.Alignment())
    panel._title_bar.set_docked(False)
    if panel._floating_geometry is not None:
        panel.resize(panel._floating_geometry.size())
    else:
        panel.adjustSize()
    panel.show()
    retop = getattr(panel, "_retop_panel", None)
    if retop is not None:
        retop.sync_palette()
    screen = maya_window.screen() if maya_window is not None else panel.screen()
    if screen is not None:
        bounds = screen.availableGeometry()
        panel.move(bounds.x() + max(0, (bounds.width() - panel.width()) // 2),
                   bounds.y() + max(0, (bounds.height() - panel.height()) // 2))
    set_docked(panel, False)


def _show_toolbox_window(panel):
    mode = (cmds.optionVar(query=WINDOW_MODE_OPTION)
            if cmds.optionVar(exists=WINDOW_MODE_OPTION) else WINDOW_DOCKED)
    batch = cmds.about(batch=True)
    if mode == WINDOW_FLOATING or batch:
        show_floating_toolbox(panel)
    else:
        show_docked_toolbox(panel)
    if not batch:
        panel._release_check_timer.start(1500)


def launch_toolbox():
    from shiboken6 import isValid

    close_toolbox()
    model_pack_fast_draft.shutdown()
    model_pack_pencil_curve.shutdown()
    model_pack_curve_editor.shutdown()
    model_pack_duplicator.shutdown()
    weld_tool.shutdown()
    model_pack_floater_pattern.shutdown()
    model_pack_offset.shutdown()
    model_pack_quad_dome.shutdown()
    model_pack_conform_lattice.shutdown()
    model_pack_floater.shutdown()
    # Old windows call this helper too. Upgrade teardown before closing them.
    import model_pack_mirror_session
    importlib.reload(model_pack_mirror_session)
    if cmds.workspaceControl(WORKSPACE_WINDOW_NAME, exists=True):
        cmds.deleteUI(WORKSPACE_WINDOW_NAME)
    elif cmds.window(WORKSPACE_WINDOW_NAME, exists=True):
        cmds.deleteUI(WORKSPACE_WINDOW_NAME)
    for widget in QtWidgets.QApplication.topLevelWidgets():
        if isValid(widget) and QtCore.QObject.objectName(widget) == WORKSPACE_WINDOW_NAME:
            widget.close()
            widget.deleteLater()
    import model_pack_mirror_session
    model_pack_mirror_session.finish_all()
    # This is also the documented direct entry point. Reload face recognition
    # here so re-running the toolbox does not retain old UnBevel warnings.
    unbevel_ui.shutdown()
    selection_ui.shutdown()
    linear_shift_ui.shutdown()
    for name in ("model_pack_bevel.junctions","model_pack_bevel_junctions","model_pack_bevel.session","model_pack_bevel.unbevel_regions","model_pack_bevel.unbevel_triangles","model_pack_bevel.unbevel_faces","model_pack_bevel.search_cache","model_pack_bevel.unbevel","model_pack_bevel.bevel_detection","model_pack_bevel.seeded_detection",
                 "model_pack_selection.core","model_pack_selection.path_mode","model_pack_selection.repeat","model_pack_selection.ui","model_pack_hard_edges","model_pack_edge_flow","model_pack_curve_bevel_geometry","model_pack_curve_editor","model_pack_intersection_curve","model_pack_pattern_lattice","model_pack_pattern_waves","model_pack_assets","model_pack_duplicator","model_pack_spline_array","model_pack_floater_pattern_geometry","model_pack_floater_pattern",
                 "model_pack_paths","model_pack_mirror_geometry","model_pack_legacy_mesh","model_pack_mirror_plane","model_pack_mirror_snap","model_pack_mirror_viewport","model_pack_modifiers","model_pack_mirror_session","model_pack_tube","model_pack_tube_viewport","model_pack_tool_panels","model_pack_nonplanar_hp","model_pack_retop_edit","model_pack_retop","model_pack_lp_profile","model_pack_lp_radial","lp_native","model_pack_lp_shading","model_pack_lp_join","model_pack_lp_core","model_pack_lp_maker","model_pack_tool_icons","model_pack_pie","model_pack_customize","model_pack_release_check",
                 "model_pack_linear_shift.core","model_pack_linear_shift.components","model_pack_linear_shift.planar","model_pack_linear_shift.overlay","model_pack_linear_shift.ui","recurve_colors","model_pack_recurve",
                 "model_pack_draft.core","model_pack_draft.curve_profile","model_pack_draft.cuts","model_pack_draft.cylinder_caps","model_pack_draft.cap_menu",
                 "model_pack_draft.boolean_cleanup","model_pack_draft.snapping","model_pack_draft.hotkey_snaps","model_pack_draft.preview","model_pack_draft.patterns","model_pack_draft.tool","model_pack_fast_draft","model_pack_pencil_fit","model_pack_pencil_curve","model_pack_offset_geometry","model_pack_offset","model_pack_quad_dome_geometry","model_pack_quad_dome_mesh","model_pack_quad_dome","model_pack_conform_lattice_geometry","model_pack_conform_lattice","model_pack_floater_geometry","model_pack_mesh_safety","model_pack_floater_node","model_pack_floater_surface","model_pack_floater_surface_node","model_pack_floater","model_pack_surface_fit","model_pack_surface_fit_ui"):
        if name in sys.modules:
            importlib.reload(sys.modules[name])
    global model_pack_ui
    global ToolPanels
    ToolPanels=sys.modules['model_pack_tool_panels'].ToolPanels
    # Existing instances are closed above; refresh the mixin used by new ones.
    for name,method in vars(ToolPanels).items():
        if callable(method):setattr(ModelPackToolbox,name,method)
    import model_pack_modifiers
    model_pack_modifiers.refresh_plugin()
    from model_pack_bevel import session as bevel_session
    bevel_session.refresh_plugin()
    model_pack_floater.refresh_plugin()
    model_pack_surface_fit_ui.refresh_nodes()
    # Recover connections left behind by earlier versions after window close.
    mirrors = (cmds.ls(type='modelPackMirrorCut') or []) if 'modelPackMirrorCut' in cmds.allNodeTypes() else []
    if mirrors:
        cmds.undoInfo(openChunk=True,chunkName='Finish previous Mirror Cut')
        try:model_pack_modifiers.freeze_mirror_frame(mirrors)
        finally:cmds.undoInfo(closeChunk=True)
    model_pack_ui = ModelPackToolbox()
    _show_toolbox_window(model_pack_ui)


if __name__ == "__main__":
    launch_toolbox()
