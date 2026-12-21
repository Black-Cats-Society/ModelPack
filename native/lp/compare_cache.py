"""Isolated mayapy benchmark. Pass the previous ModelPack directory and optional .ma."""
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

if "--thread" in sys.argv:
    from PySide6 import QtCore, QtWidgets
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
import numpy as np

root = Path(os.environ.get("LP_ROOT", Path(__file__).resolve().parents[2] / "ModelPack"))
sys.path.insert(0, str(root))
import model_pack_lp_core as new
import lp_native
if "--thread" in sys.argv:
    import model_pack_lp_maker as new_ui


def modules():
    return {k: v for k, v in sys.modules.items()
            if k.startswith("model_pack_lp_") or k == "lp_native"}


current = modules()
for key in current:
    del sys.modules[key]
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import model_pack_lp_core as old
import lp_native as previous
if "--thread" in sys.argv:
    import model_pack_lp_maker as old_ui
sys.path.pop(0)
original = modules()
assert new is not old
for lib in (previous, lp_native):
    assert Path(lib.LIB._name).name == "lp_geometry_v3.dll"


def snapshot(node):
    path = new.dag_path(node)
    fn = om.MFnMesh(path)
    mats, indices = fn.getConnectedShaders(path.instanceNumber())
    data = [fn.getPoints(), *fn.getVertices(), fn.getNormals(), *fn.getNormalIds(),
            [fn.isEdgeSmooth(i) for i in range(fn.numEdges)], path.inclusiveMatrix(),
            [om.MFnDependencyNode(m).name() for m in mats], indices, fn.getUVSetNames()]
    for uv in fn.getUVSetNames():
        data.extend((*fn.getUVs(uv), *fn.getAssignedUVs(uv)))
    return [np.array(x, copy=True) for x in data]


def equal(a, b, label):
    assert len(a) == len(b), label
    for i, (x, y) in enumerate(zip(a, b)):
        assert np.array_equal(x, y), (label, i, x.shape, y.shape)


def build(backend, node, level=5, loop=True):
    sys.modules.update(current if backend is new else original)
    start = perf_counter()
    result = backend.make_lp(node, strictness=level, loop_first=loop)
    elapsed = (perf_counter() - start) * 1000
    try:
        return elapsed, snapshot(result["mesh"]), result["topology"]["triangles"]
    finally:
        cmds.delete(result["name"])


def compare_shading(node, label):
    """Time both versions with the same cache state and separate shading costs."""
    source = snapshot(node)
    samples = {}
    def instrument(func):
        def timed(*args, **kwargs):
            start = perf_counter()
            result = func(*args, **kwargs)
            shading.append((perf_counter()-start)*1000)
            return result
        return timed
    funcs = {backend: backend.restore_shading for backend in (old, new)}
    for backend, func in funcs.items():
        backend.restore_shading = instrument(func)
    try:
        for i in range(5 if label == "scene" else 3):
            results = {}
            for backend in ((old, new) if i%2 == 0 else (new, old)):
                sys.modules.update(current if backend is new else original)
                backend.clear_source_cache()
                for mode, level in (("cold",5), ("warm",5), ("changed",(4,6,7,3,8)[i])):
                    shading = []
                    ms, mesh, tris = build(backend, node, level)
                    samples.setdefault((mode,backend), []).append((ms,sum(shading)))
                    results[mode,backend] = mesh
            for mode in ("cold","warm","changed"):
                equal(results[mode,old], results[mode,new], (label,mode,i))
            equal(results["cold",new], results["warm",new], label)
        equal(source, snapshot(node), label + " source")
        for mode in ("cold","warm","changed"):
            a, b = [np.median(samples[mode,backend],axis=0) for backend in (old,new)]
            print("EXACT",label,mode,*(round(x,2) for x in
                  (a[0],b[0],a[0]/b[0],a[1],b[1])),flush=True)
    finally:
        for backend, func in funcs.items():
            backend.restore_shading = func


def compare_preview(node, label):
    source = snapshot(node)
    before = set(cmds.ls(type="mesh", long=True))
    for backend in (old,new):
        backend.clear_source_cache()
    samples = {"changed": [], "repeat": []}
    for level in (5,4,6,7,5,4,6):
        baseline, expected, tris = build(old, node, level)
        sys.modules.update(current)
        start = perf_counter()
        result = new.make_preview(node, strictness=level)
        geometry = (perf_counter()-start)*1000
        try:
            equal(expected[:3], snapshot(result["mesh"])[:3], (label,level,"geometry"))
            start = perf_counter()
            new.shade_preview(node,result)
            shade = (perf_counter()-start)*1000
            equal(expected, snapshot(result["mesh"]), (label,level,"shaded"))
        finally:
            cmds.delete(result["name"])
        mode = "changed" if len(samples["changed"]) < 4 else "repeat"
        samples[mode].append((baseline,geometry,shade,geometry+shade))
    for mode, rows in samples.items():
        if mode == "changed":
            rows = rows[1:]  # exclude initial cold start
        print("PREVIEW",label,mode,*np.round(np.median(rows,axis=0),2),flush=True)
    ms, final, _ = build(new,node,level)
    equal(expected,final,(label,level,"apply"))
    equal(source,snapshot(node),(label,"source"))
    assert before == set(cmds.ls(type="mesh",long=True))
    print("APPLY",label,round(ms,2),"exact",flush=True)


def compare_thread(node, label):
    """Measure UI responsiveness from dispatch to first geometry, excluding debounce."""
    from threading import get_ident
    main = get_ident()
    jobs = []
    real = new.run_preview_work
    def checked(*args):
        assert get_ident() != main
        jobs.append(get_ident())
        return real(*args)
    new.run_preview_work = checked
    expected = []
    source = snapshot(node)
    timings = []
    try:
        for ui, backend, mods in ((old_ui,old,original),(new_ui,new,current)):
            sys.modules.update(mods)
            backend.clear_source_cache()
            cmds.select(node,r=True)
            panel = ui.Panel(None)
            panel.show()
            panel.preview.setChecked(True)
            panel.triangulate.setChecked(False)
            panel.loop_first.setChecked(True)
            panel.activate_preview()
            times = []
            try:
                for i,level in enumerate((5,4,6,7,5,4,6)):
                    if ui is old_ui:
                        cmds.select(node,r=True)
                    panel.strictness.setValue(level)
                    beats = [perf_counter()]
                    timer = QtCore.QTimer()
                    timer.setInterval(5)
                    timer.timeout.connect(lambda: beats.append(perf_counter()))
                    timer.start()
                    if ui is old_ui:
                        panel.refresh_preview()
                    else:
                        panel.request_preview()
                        while panel._work is not None or panel._preview_timer.isActive():
                            app.processEvents()
                            QtCore.QThread.msleep(1)
                            assert perf_counter()-beats[0] < 30, panel.status.text()
                    beats.append(perf_counter())
                    timer.stop()
                    assert panel._preview_node, (ui.__file__,level,panel.status.text(),cmds.ls(sl=True)[:3])
                    times.append(((beats[-1]-beats[0])*1000, max(np.diff(beats))*1000))
                    if ui is old_ui:
                        panel._finish_preview_shading()
                    else:
                        panel._shade_timer.start(0)
                        while panel._pending_shading:
                            app.processEvents()
                            QtCore.QThread.msleep(1)
                            assert perf_counter()-beats[0] < 30
                    mesh = snapshot(panel._node_path(panel._preview_node))
                    if ui is old_ui:
                        expected.append(mesh)
                    else:
                        equal(expected[i],mesh,(label,level))
                timings.append(times)
            finally:
                panel.shutdown_preview()
                panel.close()
            equal(source,snapshot(node),label+" High")
        for mode,sl in (("changed",slice(1,4)),("repeat",slice(4,None))):
            print("THREAD",label,mode,*np.round([x for t in timings for x in
                  np.median(t[sl],axis=0)],2),len(jobs),"exact",flush=True)
        assert jobs
        equal(expected[-1],build(new,node,6)[1],label+" final")
    finally:
        new.run_preview_work = real
        sys.modules.update(current)


def bench(node, label):
    if "--thread" in sys.argv:
        return compare_thread(node,label)
    if "--preview" in sys.argv:
        return compare_preview(node,label)
    if hasattr(old, "clear_source_cache"):
        return compare_shading(node, label)
    source = snapshot(node)
    times = [[], [], []]
    for i in range(3):
        new.clear_source_cache()
        runs = {}
        for k in ((0, 1, 2) if i%2 == 0 else (1, 2, 0)):
            ms, runs[k], tris = build(new if k else old, node)
            times[k].append(ms)
        equal(runs[0], runs[1], label + " cold")
        equal(runs[0], runs[2], label + " warm")
    base, cold, warm = map(median, times)
    changed = [[], []]
    for level in (4, 6, 7):
        for k in ((1, 0) if level == 6 else (0, 1)):
            ms, runs[k], _ = build(new if k else old, node, level)
            changed[k].append(ms)
        equal(runs[0], runs[1], (label, level))
    equal(source, snapshot(node), label + " source")
    stats = new.source_cache_info()
    assert stats["hits"] >= 4, stats
    print("EXACT", label, tris, *(round(x, 2) for x in
          (base, cold, warm, base/warm, *map(median, changed))), stats, flush=True)


def check_planning():
    sys.modules.update(current)
    new.clear_source_cache()
    nodes = [cmds.polySphere(sx=24, sy=16, ch=False)[0]
             for _ in range(new._SOURCE_CACHE_LIMIT + 1)]
    for node in nodes:
        path = new.dag_path(node)
        check = new._ShapeCheck(path, 5)
    assert new.source_cache_info()["sources"] == new._SOURCE_CACHE_LIMIT
    before = set(cmds.ls(long=True))
    high = check.geometry
    materials = new._materials(om.MFnMesh(path), path.instanceNumber())
    plan = new._plan_feature_low(high.points, high.faces, materials,
                                 *check.locks(path, materials), check, lambda *_: None, True, 5)
    assert plan is not None and len(plan.polygons) and set(cmds.ls(long=True)) == before
    first = new.make_lp(node)
    second = new.make_lp(node)
    assert first["name"] != second["name"]
    equal(snapshot(first["mesh"]), snapshot(second["mesh"]), "independent copies")
    cmds.delete(first["name"])
    assert cmds.objExists(second["mesh"])
    cmds.delete(second["name"], *nodes)
    new.clear_source_cache()
    assert not new.source_cache_info()["sources"]
    print("CHECK planning, eviction and independent Low meshes", flush=True)


def mutations():
    node = cmds.polySphere(sx=24, sy=16, ch=False, name="cache_input")[0]
    def check(label, loop=True):
        ref = build(old, node, loop=loop)[1]
        equal(ref, build(new, node, loop=loop)[1], label)
        print("CHECK", label, flush=True)
    new.clear_source_cache()
    check("original")
    check("reuse")
    assert new.source_cache_info()["plan_hits"] > 0
    check("loop off", False)
    misses = new.source_cache_info()["misses"]
    cmds.undoInfo(stateWithoutFlush=True)
    cmds.move(.04, .02, 0, node+".vtx[40]", relative=True)
    cmds.undoInfo(stateWithoutFlush=False)
    check("vertex")
    assert new.source_cache_info()["misses"] > misses
    for action in (cmds.undo, cmds.redo):
        cmds.undoInfo(stateWithoutFlush=True)
        action()
        cmds.undoInfo(stateWithoutFlush=False)
        check(action.__name__)
    cmds.move(2, 3, 5, node)
    cmds.scale(1.2, 1, .9, node)
    check("transform")
    cmds.polySoftEdge(node+".e[15:22]", a=0, ch=False)
    check("hard edges")
    cmds.polyNormalPerVertex(node+".vtx[*]", freezeNormal=True)
    check("locked normals")
    cmds.polyNormalPerVertex(node+".vtx[4]", xyz=(0.3,0.5,0.8))
    check("edited normals")
    cmds.polyNormalPerVertex(node+".vtx[*]", unFreezeNormal=True)
    cmds.polyEditUV(node+".map[4:8]", uValue=.25, relative=True)
    check("UV")
    group = cmds.sets(renderable=True, noSurfaceShader=True, empty=True)
    cmds.sets(node+".f[0:15]", e=True, forceElement=group)
    check("material")
    cmds.delete(node)
    node = cmds.polySphere(sx=20, sy=14, ch=False, name=node)[0]
    check("replacement")
    cmds.polyTriangulate(node+".f[12:22]", ch=False)
    check("topology")
    def cancel(*args):
        if args[1] > 0:
            raise InterruptedError
    sys.modules.update(current)
    before = set(cmds.ls(type="mesh", long=True))
    try:
        new.make_lp(node, progress=cancel)
    except InterruptedError:
        pass
    else:
        raise AssertionError("Cancellation ignored")
    assert before == set(cmds.ls(type="mesh", long=True))
    check("after cancellation")


try:
    cmds.undoInfo(state=False)
    check_planning()
    mutations()
    if "--checks" not in sys.argv:
        bench(cmds.polyCube(sx=8, sy=8, sz=8, ch=False)[0], "cube")
        bench(cmds.polySphere(sx=24, sy=16, ch=False)[0], "sphere")
        bench(cmds.polySphere(sx=48, sy=32, ch=False)[0], "dense")
        bench(cmds.polyTorus(sx=32, sy=12, ch=False)[0], "torus")
        bench(cmds.polyCylinder(sx=24, sy=6, ch=False)[0], "cylinder")
        if len(sys.argv)>2 and not sys.argv[2].startswith("--"):
            cmds.file(Path(sys.argv[2]).resolve().as_posix(), open=True, force=True,
                      prompt=False, executeScriptNodes=False, loadReferenceDepth="none",
                      ignoreVersion=True)
            bench(max(cmds.ls(type="mesh", ni=True, long=True),
                      key=lambda x: cmds.polyEvaluate(x, v=True)), "scene")
finally:
    sys.modules.update(current)
    if hasattr(new, "clear_source_cache"):
        new.clear_source_cache()
    maya.standalone.uninitialize()
