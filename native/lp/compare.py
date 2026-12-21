"""Run in isolated mayapy. Compares alternating full builds and exact Maya output."""
import os
from pathlib import Path
import statistics
import sys
import time

import maya.standalone
maya.standalone.initialize()
from maya import cmds
from maya.api import OpenMaya as om
import numpy as np

sys.path.insert(0, os.environ.get("LP_ROOT", str(Path(__file__).resolve().parents[2] / "ModelPack")))
import model_pack_lp_core as core
import model_pack_lp_loops as loops
import lp_native

assert lp_native.LIB is not None, "native backend unavailable"
stage3 = '--baseline' in sys.argv
if stage3:
    # Keep both versions loaded and swap module references for lazy imports.
    index = sys.argv.index('--baseline')
    root = Path(sys.argv[index+1]).resolve()
    del sys.argv[index:index+2]
    def lp_modules():
        return {key: value for key, value in sys.modules.items()
                if key.startswith('model_pack_lp_') or key == 'lp_native'}
    current = lp_modules()
    for key in current:
        del sys.modules[key]
    sys.path.insert(0, str(root))
    import model_pack_lp_core as baseline
    import lp_native as previous
    sys.path.pop(0)
    assert previous.COLLAPSE and lp_native.COLLAPSE
    assert Path(previous.LIB._name).name == 'lp_geometry_v2.dll'
    assert Path(lp_native.LIB._name).name == 'lp_geometry_v3.dll'
    versions = (lp_modules(), current)
    sys.modules.update(current)
stage2 = '--collapse' in sys.argv
if stage2:
    sys.argv.remove('--collapse')
    assert lp_native.COLLAPSE is not None, "native collapse unavailable"
    original_reduce = core.lp_points.reduce
    native_collapse = lp_native.COLLAPSE
    hits = []
    def checked_collapse(*args):
        rc = native_collapse(*args)
        assert rc == 1, rc
        hits.append(rc)
        return rc

    def timed_reduce(*args, **kwargs):
        start = time.perf_counter()
        result = original_reduce(*args, **kwargs)
        elapsed.append(time.perf_counter()-start)
        return result
    core.lp_points.reduce = timed_reduce


def snapshot(mesh):
    fn = om.MFnMesh(core.dag_path(mesh))
    return (np.asarray(fn.getPoints()), *map(np.asarray, fn.getVertices()),
            np.asarray(fn.getNormals()), *map(np.asarray, fn.getNormalIds()),
            *map(np.asarray, fn.getUVs()), *map(np.asarray, fn.getAssignedUVs()),
            np.array([fn.isEdgeSmooth(i) for i in range(fn.numEdges)]))


def compare(label, mesh, level=5, repeats=3, loop=True):
    original = snapshot(mesh)
    expected = None
    samples = [[], []]
    collapse_samples = [[], []]
    global elapsed
    for i in range(repeats):
        for native in ((0, 1) if i % 2 == 0 else (1, 0)):
            elapsed = []
            if stage3:
                sys.modules.update(versions[native])
            elif stage2:
                hits.clear()
                lp_native.COLLAPSE = checked_collapse if native else None
            else:
                loops._native = lp_native if native else None
            backend = baseline if stage3 and not native else core
            start = time.perf_counter()
            result = backend.make_lp(mesh, strictness=level, loop_first=loop)
            samples[native].append(time.perf_counter()-start)
            if stage2:
                collapse_samples[native].append(sum(elapsed))
                if native and elapsed:
                    assert len(hits)==len(elapsed), (label, 'fallback', len(hits),len(elapsed))
            geometry = snapshot(result['mesh'])
            if expected is None:
                expected = geometry
            for j, (a, b) in enumerate(zip(expected, geometry)):
                assert np.array_equal(a,b), (label, level, j, a.shape, b.shape)
            cmds.delete(result['name'])
    assert all(np.array_equal(a,b) for a,b in zip(original,snapshot(mesh)))
    py, rs = map(statistics.median, samples)
    print(label, level, result['hp_tris'], result['topology']['triangles'],
          round(py*1000,1),round(rs*1000,1),round(py/rs,2),'exact',flush=True)
    if stage2:
        old,new = map(statistics.median,collapse_samples)
        print('  collapse ms:',round(old*1000,2),round(new*1000,2),
              round(old/new,2) if new else 'not used',flush=True)


def compare_decisions():
    rng = np.random.default_rng(42)
    n = 11
    points = np.array([(x,y,0.) for x in range(n) for y in range(n)])
    triangles = [(a,b,c) for i in range(n*(n-1)) if i%n != n-1
                 for a,b,c in ((i,i+n,i+1),(i+1,i+n,i+n+1))]
    locked = {(i+1,i+n) for i in range(0,n-1,2)}
    for i in range(24):
        v = points.copy()
        if i%4 == 1:
            v[:,2] = np.sin(v[:,0]*.3)*.1
        elif i%4 == 2:
            v += rng.normal(0,.08,v.shape)
        elif i%4 == 3:
            v[:,2] = np.maximum(0,v[:,0]-5)*np.tan(np.radians(1))
        v *= (.001,1,100)[i%3]
        faces = triangles.copy()
        rng.shuffle(faces)
        labels = [int(x) for x in rng.integers(0,2,len(faces))] if i%2 else [0]*len(faces)
        def decisions(module):
            return (module.lp_features.plan(v,faces,locked=locked),
                    module.pair_triangles(v,faces,labels,locked,30))
        sys.modules.update(versions[0])
        expected = decisions(baseline)
        sys.modules.update(versions[1])
        actual = decisions(core)
        for j in range(2):
            assert expected[j] == actual[j], ('decision',i,j)
    print('24 feature and quad decisions exact',flush=True)
    quads = [(i,i+n,i+n+1,i+1) for i in range(n*(n-1)) if i%n != n-1]
    for i in range(24):
        scale = (.001,1,100)[i%3]
        v = points.copy()
        if i%4 == 1:
            v[:,2] = .05*np.sin(v[:,0]) + .01*np.cos(v[:,1])
        elif i%4 == 2:
            v += rng.normal(0,.01,v.shape)
        elif i%4 == 3:
            v[5::n,2] = .02
        args = (v*scale,quads,scale*.02,
                {(n,n+1)} if i%2 else set(), {n*4+5} if i%3 else set())
        sys.modules.update(versions[0])
        expected = versions[0]['model_pack_lp_loops'].loop_first(*args)
        sys.modules.update(versions[1])
        assert loops.loop_first(*args) == expected, ('rows',i)
    print('24 row decisions exact',flush=True)


def distance_test():
    rng = np.random.default_rng(16)
    n = 26
    v = np.array([(x,y,np.sin(x)*np.cos(y)) for x in range(n) for y in range(n)])
    faces = [(i,i+1,i+n+1,i+n) for i in range(n*(n-1)) if i%n!=n-1]
    loops._native = None
    py = loops.HighSurface(v,faces)
    loops._native = lp_native
    rs = loops.HighSurface(v,faces)
    assert rs._native
    queries = rng.uniform([0,0,-1], [25,25,1], (5000,3))
    np.testing.assert_array_equal(py.distance(queries,.4),rs.distance(queries,.4))
    for _ in range(100):
        p = v[rng.integers(len(v),size=30)] + rng.normal(size=(30,3))*.16
        cap = rng.uniform(.001,.6)
        np.testing.assert_array_equal(py.distance(p,cap),rs.distance(p,cap))
        assert py.near(p,cap)==rs.near(p,cap)
    assert lp_native.build(v,v,v) is None
    print('BVH exact, degenerate fallback OK',flush=True)


try:
    distance_test()
    if stage3:
        compare_decisions()
    cmds.undoInfo(state=False)
    cube = cmds.polyCube(sx=8,sy=8,sz=8,ch=False)[0]
    sphere = cmds.polySphere(sx=24,sy=16,ch=False)[0]
    dense = cmds.polySphere(sx=48,sy=32,ch=False)[0]
    compare('cube',cube)
    compare('sphere',sphere)
    compare('dense',dense)
    if stage3:
        compare('torus',cmds.polyTorus(sx=32,sy=12,ch=False)[0])
        compare('capped',cmds.polyCone(sx=19,sy=5,ch=False)[0])
        compare('sphere_no_loops',sphere,5,3,False)
    compare('sphere',sphere,1,1,False)
    compare('sphere',sphere,10,1)
    compare('plane',cmds.polyPlane(sx=12,sy=12,ch=False)[0],repeats=3 if stage3 else 1)
    compare('cylinder',cmds.polyCylinder(sx=24,sy=6,ch=False)[0],repeats=3 if stage3 else 1)
    if len(sys.argv)>1:
        cmds.file(Path(sys.argv[1]).resolve().as_posix(),open=True,force=True,prompt=False,
                  executeScriptNodes=False,loadReferenceDepth='none',ignoreVersion=True)
        high = max(cmds.ls(type='mesh',ni=True,long=True),key=lambda obj:cmds.polyEvaluate(obj,v=True))
        compare('scene',high,repeats=5 if stage3 else 3)
finally:
    maya.standalone.uninitialize()
