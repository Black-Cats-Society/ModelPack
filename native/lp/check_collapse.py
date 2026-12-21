"""Run under mayapy without Maya startup. Compare intermediate collapse ownership too."""
from pathlib import Path
import os
import sys
import numpy as np

sys.path.insert(0, os.environ.get("LP_ROOT", str(Path(__file__).resolve().parents[2] / "ModelPack")))
import model_pack_lp_points as points
import lp_native

native = lp_native.COLLAPSE
assert native is not None
calls = []


def observed(*args):
    status = native(*args)
    calls.append(status)
    return status


def compare(v, faces, level, features=(), keep=()):
    before = v.copy()
    reference_progress = []
    lp_native.COLLAPSE = None
    expected = points.reduce(v, faces, level, features, keep, reference_progress.append)
    actual_progress = []
    lp_native.COLLAPSE = observed
    calls.clear()
    actual = points.reduce(v, faces, level, features, keep, actual_progress.append)
    assert calls == [1], (level, calls)
    for label, x, y in zip(('faces','ownership','features'),expected,actual):
        if x != y:
            diff = next(((a,b) for a,b in zip(x,y) if a!=b),None)
            raise AssertionError((label,level,len(x),len(y),diff))
    assert reference_progress==actual_progress
    assert np.array_equal(v,before)


def grid(n):
    v=np.array([(x,y,0.) for y in range(n) for x in range(n)])
    f=[]
    for y in range(n-1):
        for x in range(n-1):
            a=y*n+x
            b,c,d=a+1,a+n+1,a+n
            f.extend([(a,b,c),(a,c,d)] if (x+y)%2 else [(a,b,d),(b,c,d)])
    return v,f


rng = np.random.default_rng(77)
for n in (5,8,11):
    v,f=grid(n)
    for i in range(5):
        v[:,2] = rng.normal(0, (0.,.002,.08,.2,.6)[i], len(v))
        crease = [(j,j+n) for j in range(n//2,len(v)-n,n)]
        for level in (1,5,10):
            compare(v,f,level,crease if i%2 else (),{n+1,len(v)-n-2})
print('45 grid comparisons OK',flush=True)
v,f=grid(19)
compare(v,f,5)
def cancel(fraction):
    raise RuntimeError('interrupted')
try:
    points.reduce(v, f, progress=cancel)
except RuntimeError as err:
    assert str(err)=='interrupted'
else:
    raise AssertionError('cancel did not propagate')
assert calls[-1]==0
compare(v,f,5)
print('progress, cancellation and reuse OK',flush=True)

# Ordered and shuffled closed meshes. Two bands are locked like material seams.
for around, across in ((12, 8), (19, 11)):
    u, w = np.meshgrid(np.arange(around)*2*np.pi/around, np.arange(across)*2*np.pi/across)
    radius = 3 + np.cos(w)
    v = np.stack((radius*np.cos(u),radius*np.sin(u),np.sin(w)),axis=-1).reshape(-1,3)
    f = []
    for i in range(len(v)):
        j = i+1 if i%around<around-1 else i-around+1
        a,b = (i+around)%len(v), (j+around)%len(v)
        f.extend(((i,j,b),(i,b,a)))
    seam = [(i,(i+1)%around) for i in range(around)]
    for scale,level in ((.01,1),(1.,5),(100.,10)):
        compare(v*scale,f,level,seam,{around,around*2})
        rng.shuffle(f)
print('torus and scale comparisons OK',flush=True)
