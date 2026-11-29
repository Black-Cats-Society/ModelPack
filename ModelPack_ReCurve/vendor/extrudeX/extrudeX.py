##--------------------------------------------------------------------------
##
## ScriptName : extrudeX
## Contents   : extrude / offset border edges without corner overshoot
##              (needs the extrudeX plug-in, one per Maya version, Windows)
## Author     : Joe Wu
## URL        : https://www.youtube.com/@Im3dJoe
## Contact    : n2197472@hotmail.com  |   Discord: discord.gg/ZSF82z78pS
## Since      : 2026/10/15
## Version    : 1.01
##               - please do not modify, rename or redistribute this file
##                 or the plug-in
##               - bug report: Maya version + short description + the mesh
##                 (.obj / .ma) if you can, to the email or Discord above
## Maya       : 2023, 2024, 2025, 2026, 2027
##
## Install    :
##               1. copy extrudeX.py to your scripts folder, e.g.
##                    C:/Users/<you>/Documents/maya/2023/scripts/
##               2. copy the plug-ins folder next to it, keep the sub folders:
##                    C:/Users/<you>/Documents/maya/2023/plug-ins/extrudeX.mll
##               3. restart Maya
##
## Use        :
##               select border edges (rim of a hole, open edge of a mesh), then
##                 import extrudeX; extrudeX.run()           ----> OFFSET  (new faces grow in the surface)
##                 import extrudeX; extrudeX.run_extrude()   ----> EXTRUDE (new faces 90 deg to the faces)
##               then drag in the viewport
##
## hotKey      :
##               drag            ----> distance
##               + Shift         ----> the other mode (offset <-> extrude)
##               + Ctrl          ----> spread (vertices of a closed corner spread apart)
##               Q / other tool  ----> finish
##               the whole operation is one undo step; the spread ratio is
##               remembered, the distance starts fresh each run
##--------------------------------------------------------------------------
import maya.cmds as mc
import maya.api.OpenMaya as oma
import os
import sys

__version__ = '1.01'


PLUGIN = 'extrudeX'
CMD = 'extrudeX'
EPS = 1e-9
OPT_RATIO = 'extrudeX_spreadRatio'
DIST_REL_DEFAULT = -0.1
SPREAD_RATIO_DEFAULT = 0.3
RATIO_PER_PX = 0.003

CTX = 'extrudeXCtx'
HUD = 'extrudeXHUD'
HUD_HINT = 'extrudeXHUDHint'


def _selected_border_edges():
    if not mc.ls(sl=True):
        return {}
    mc.ConvertSelectionToEdges()
    mc.polySelectConstraint(m=2, t=0x8000, w=1)
    mc.polySelectConstraint(disable=True)
    out = {}
    slist = oma.MGlobal.getActiveSelectionList()
    for i in range(slist.length()):
        try:
            dag, comp = slist.getComponent(i)
        except Exception:
            continue
        if comp.isNull() or comp.apiType() != oma.MFn.kMeshEdgeComponent:
            continue
        ids = oma.MFnSingleIndexedComponent(comp).getElements()
        out.setdefault(dag.fullPathName(), (dag, []))[1].extend(ids)
    return out


def _shape_pnts(shape):
    sl = oma.MSelectionList()
    sl.add(shape)
    return oma.MFnDependencyNode(sl.getDependNode(0)).findPlug('pnts', False)


def _tweaks_get(sess):
    out = {}
    for s in sess.shapes:
        plug = _shape_pnts(s['shape'])
        lst = []
        for nvid in range(s['n_old'], s['nverts']):
            el = plug.elementByLogicalIndex(nvid)
            lst.append((nvid, (el.child(0).asFloat(), el.child(1).asFloat(), el.child(2).asFloat())))
        out[s['shape']] = lst
    return out


def _tweaks_set(data):
    for shape, lst in data.items():
        plug = _shape_pnts(shape)
        for nvid, c in lst:
            el = plug.elementByLogicalIndex(nvid)
            for i in range(3):
                el.child(i).setFloat(c[i])


_CPP = [None]


def _maya_version():
    try:
        return str(mc.about(apiVersion=True))[:4]
    except Exception:
        return str(mc.about(v=True))[:4]


def _plugin_file():
    ver = _maya_version()
    ext = '.mll' if os.name == 'nt' else ('.bundle' if sys.platform == 'darwin' else '.so')
    try:
        uad = mc.internalVar(uad=True)
        f = os.path.join(uad, ver, 'plug-ins', PLUGIN + ext)
        if os.path.isfile(f):
            return f
    except Exception:
        pass
    dirs = []
    if '__file__' in globals():
        here = os.path.dirname(os.path.abspath(__file__))
        dirs = [here, os.path.join(here, 'plug-ins'), os.path.join(os.path.dirname(here), 'plug-ins')]
    dirs += [p for p in os.environ.get('MAYA_PLUG_IN_PATH', '').split(os.pathsep) if p]
    for d in dirs:
        for f in (os.path.join(d, ver, PLUGIN + ext), os.path.join(d, PLUGIN + ver + ext)):
            if os.path.isfile(f):
                return f
    return None


def _use_cpp():
    if _CPP[0] is None:
        ok = False
        try:
            if not mc.pluginInfo(PLUGIN, q=True, l=True):
                f = _plugin_file()
                ext = '.mll' if os.name == 'nt' else ('.bundle' if sys.platform == 'darwin' else '.so')
                try:
                    mc.loadPlugin(f or PLUGIN + ext, qt=True)
                except Exception:
                    if not f:
                        raise
                    mc.loadPlugin(PLUGIN + ext, qt=True)
            ok = hasattr(mc, CMD)
        except Exception:
            ok = False
        if ok:
            ver = mc.pluginInfo(PLUGIN, q=True, v=True) or '0'
            if ver != __version__:
                mc.warning('extrudeX: the loaded plug-in (%s, version %s) does not match this script (%s) - '
                           'replace it with the %s extrudeX.mll for Maya %s, unload the old one '
                           '(or restart Maya) and run again.'
                           % (mc.pluginInfo(PLUGIN, q=True, p=True), ver, __version__, __version__, _maya_version()))
                ok = False
        _CPP[0] = ok
    if not _CPP[0]:
        if not hasattr(mc, CMD):
            mc.warning('extrudeX: plug-in not found for Maya %s - copy that version\'s %s.mll to '
                       '<Documents/maya>/%s/plug-ins/ and restart Maya.'
                       % (_maya_version(), PLUGIN, _maya_version()))
    return _CPP[0]


def _cmd(**kw):
    return getattr(mc, CMD)(**kw)


_SESSION = None
_CHUNK = [False]


class _Session(object):
    def __init__(self):
        self.shapes = []
        self.d = 0.0
        self.ratio = SPREAD_RATIO_DEFAULT
        self.live_d = None
        self.live_r = None
        self.step = 0.002
        self.avg = 1.0
        self.mode = 'offset'
        self.start_mode = 'offset'
        self.restore = None
        self.narrow = 0.0

    def valid(self):
        for s in self.shapes:
            if not mc.objExists(s['shape']) or mc.polyEvaluate(s['shape'], v=True) != s['nverts']:
                return False
        return True

    def apply(self, d, live=False, spread=None):
        spread = self.ratio * abs(d) if spread is None else spread
        self.narrow = abs(_cmd(d=d, sp=spread, l=live))


def _switch_mode(mode):
    sess = _SESSION
    if sess is None or sess.mode == mode:
        return
    if sess.restore is None:
        sess.restore = _tweaks_get(sess)
    _cmd(m=mode)
    sess.mode = mode
    _hud_label()


def _start(drag=True, rel=None, mode='offset'):
    global _SESSION
    if _SESSION is not None:
        _finish()
    if not _use_cpp():
        return
    data = _selected_border_edges()
    if not data:
        mc.warning('extrudeX: select border edges first.')
        return
    sess = _Session()
    sess.ratio = last_ratio()
    mc.undoInfo(ock=True, cn='extrudeX')
    _CHUNK[0] = True
    ok = False
    try:
        if _cmd(ex=True):
            _cmd(cl=True)
        new_sel = []
        avg = 1.0
        for _key, (dag, eids) in data.items():
            shape = dag.fullPathName()
            used = _cmd(b='%s %s' % (shape, ' '.join(str(e) for e in eids))) or []
            if not used:
                continue
            n_old = mc.polyEvaluate(shape, v=True)
            mc.polyExtrudeEdge(['%s.e[%d]' % (shape, e) for e in used], kft=True, ltz=0.0, off=0.0)
            new_sel.extend(mc.ls(sl=True) or [])
            avg = _cmd(bi='%s %d' % (shape, n_old))
            sess.shapes.append(dict(shape=shape, n_old=n_old, nverts=mc.polyEvaluate(shape, v=True)))
        if not sess.shapes:
            mc.warning('extrudeX: no usable border edge chains in the selection.')
            return
        sess.avg = avg if avg > EPS else 1.0
        sess.step = sess.avg / 150.0
        distance = (DIST_REL_DEFAULT if rel is None else rel) * sess.avg
        _cmd(m=mode)
        sess.mode = mode
        sess.start_mode = mode
        sess.apply(distance)
        sess.d = distance
        if new_sel:
            mc.select(new_sel, r=True)
        ok = True
    finally:
        if not ok:
            _cmd(cl=True)
            _close_chunk()
    _SESSION = sess
    _hud_refresh()
    if drag:
        _drag_tool()


def _live(distance, ratio):
    if _SESSION is None:
        return
    if not _SESSION.valid():
        mc.warning('extrudeX: mesh changed - session ended.')
        _end()
        return
    state = mc.undoInfo(q=True, swf=True)
    mc.undoInfo(swf=False)
    try:
        _SESSION.apply(distance, live=True, spread=ratio * abs(distance))
    finally:
        mc.undoInfo(swf=state)
    _SESSION.live_d = distance
    _SESSION.live_r = ratio
    _hud_refresh()


def _commit(distance, ratio):
    if _SESSION is None:
        return
    if not _SESSION.valid():
        mc.warning('extrudeX: mesh changed - session ended.')
        _end()
        return
    state = mc.undoInfo(q=True, swf=True)
    mc.undoInfo(swf=False)
    try:
        if _SESSION.restore is not None:
            _tweaks_set(_SESSION.restore)
            _SESSION.restore = None
        else:
            _SESSION.apply(_SESSION.d, live=True)
    finally:
        mc.undoInfo(swf=state)
    _SESSION.apply(distance, spread=ratio * abs(distance))
    _SESSION.d = _SESSION.live_d = distance
    _SESSION.ratio = _SESSION.live_r = ratio
    mc.optionVar(fv=(OPT_RATIO, ratio))
    _hud_refresh()


def _finish():
    _end()


def _close_chunk():
    if _CHUNK[0]:
        _CHUNK[0] = False
        try:
            mc.undoInfo(cck=True)
        except Exception:
            pass


def _end():
    global _SESSION
    _SESSION = None
    try:
        if _CPP[0] and _cmd(ex=True):
            _cmd(cl=True)
    except Exception:
        pass
    _close_chunk()
    _hud_remove()
    if mc.currentCtx() == CTX:
        _DRAG['quiet'] = True
        try:
            mc.setToolTo('selectSuperContext')
        finally:
            _DRAG['quiet'] = False


def last_ratio():
    if mc.optionVar(ex=OPT_RATIO):
        return max(0.0, mc.optionVar(q=OPT_RATIO))
    return SPREAD_RATIO_DEFAULT


def run(*_):
    _start(drag=True, rel=DIST_REL_DEFAULT, mode='offset')


def run_extrude(*_):
    _start(drag=True, rel=DIST_REL_DEFAULT, mode='extrude')


_DRAG = {'x': 0.0, 'd0': 0.0, 'r0': 0.0, 'spread': False, 'quiet': False}


def _hud_text():
    if _SESSION is None:
        return ''
    d = _SESSION.d if _SESSION.live_d is None else _SESSION.live_d
    r = _SESSION.ratio if _SESSION.live_r is None else _SESSION.live_r
    txt = '%.4f' % d
    txt += ('   spread %.4f (x%.2f)' % (r * abs(d), r)) if r > 0.0 else '   spread off'
    if _SESSION.narrow < abs(d) - 1e-6:
        txt += '   (narrow parts %.4f)' % _SESSION.narrow
    return txt


def _hud_title():
    m = _SESSION.mode if _SESSION is not None else 'offset'
    return 'Offset distance' if m == 'offset' else 'Extrude distance'


def _hud_hint():
    m = _SESSION.start_mode if _SESSION is not None else 'offset'
    other = 'extrude' if m == 'offset' else 'offset'
    return 'drag = %s   Shift drag = %s   Ctrl drag = spread ratio   Q = finish' % (m, other)


def _hud_show():
    _hud_remove()
    try:
        mc.headsUpDisplay(HUD, s=2, b=mc.headsUpDisplay(nfb=2), l=_hud_title(),
                          lfs='large', dfs='large', ba='center', c=_hud_text)
        mc.headsUpDisplay(HUD_HINT, s=2, b=mc.headsUpDisplay(nfb=2),
                          l=_hud_hint(), ba='center')
    except Exception:
        pass


def _hud_label():
    if mc.headsUpDisplay(HUD, ex=True):
        mc.headsUpDisplay(HUD, e=True, l=_hud_title())


def _hud_refresh():
    if mc.headsUpDisplay(HUD, ex=True):
        mc.headsUpDisplay(HUD, r=True)


def _hud_remove():
    for h in (HUD, HUD_HINT):
        if mc.headsUpDisplay(h, ex=True):
            mc.headsUpDisplay(h, rem=True)


def _ctx_press():
    if _SESSION is None:
        return
    _DRAG['x'] = mc.draggerContext(CTX, q=True, ap=True)[0]
    _DRAG['d0'] = _SESSION.d
    _DRAG['r0'] = _SESSION.ratio
    mods = mc.draggerContext(CTX, q=True, mo=True) or ''
    _DRAG['spread'] = 'ctrl' in mods
    if not _DRAG['spread']:
        m = _SESSION.start_mode
        if 'shift' in mods:
            m = 'extrude' if m == 'offset' else 'offset'
        _switch_mode(m)


def _ctx_value():
    dx = mc.draggerContext(CTX, q=True, dp=True)[0] - _DRAG['x']
    if _DRAG['spread']:
        return _DRAG['d0'], max(0.0, _DRAG['r0'] + dx * RATIO_PER_PX)
    return _DRAG['d0'] - dx * _SESSION.step, _DRAG['r0']


def _ctx_drag():
    if _SESSION is None:
        return
    _live(*_ctx_value())
    mc.refresh(cv=True)


def _ctx_release():
    if _SESSION is None:
        return
    _commit(*_ctx_value())


def _ctx_init():
    if _SESSION is not None:
        _hud_show()


def _ctx_final():

    _hud_remove()
    if _DRAG['quiet'] or _SESSION is None:
        return
    mc.evalDeferred(_finish)


def _drag_tool():
    _DRAG['quiet'] = True
    try:
        if mc.currentCtx() == CTX:
            mc.setToolTo('selectSuperContext')
        if mc.draggerContext(CTX, ex=True):
            mc.deleteUI(CTX)
        mc.draggerContext(CTX, pc=_ctx_press, dc=_ctx_drag, rc=_ctx_release,
                          inz=_ctx_init, fnz=_ctx_final,
                          cur='crossHair', sp='screen', um='sequential')
        mc.setToolTo(CTX)
    finally:
        _DRAG['quiet'] = False
    _hud_show()


if __name__ == '__main__':
    run()
