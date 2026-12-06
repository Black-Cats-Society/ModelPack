"""Run LP Maker on Example_*.fbx files inside Maya and compare with the authored Low.

Run it ONLY in a separate standalone mayapy, never inside an open Maya session:
it imports every file into a fresh scene and would discard unsaved work there.

    "C:/Program Files/Autodesk/Maya2027/bin/mayapy.exe" check_lp_maker_examples.py ^
        "C:/Users/<you>/Desktop/Models_for_LPMaker"

Each Example file holds High/Low pairs; the mesh with more faces in a pair is the High.
"""
import glob
import os
import time

import numpy as np
from maya import cmds
import maya.api.OpenMaya as om

import model_pack_lp_core as core  # noqa: E402  (path set up by _standalone)


def _meshes():
    shapes = cmds.ls(type="mesh", noIntermediate=True, long=True) or []
    out = []
    for shape in shapes:
        transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
        fn = om.MFnMesh(core.dag_path(shape))
        points = np.array([(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kWorld)])
        out.append((transform, fn.numVertices, fn.numPolygons, points))
    return out


def _pairs(meshes):
    used, pairs = set(), []
    ordered = sorted(range(len(meshes)), key=lambda i: meshes[i][2])
    for i in ordered:
        if i in used:
            continue
        lo_i, hi_i = meshes[i][3].min(0), meshes[i][3].max(0)
        best, score = None, None
        for j in ordered:
            if j == i or j in used:
                continue
            s = (np.linalg.norm(meshes[j][3].min(0) - lo_i)
                 + np.linalg.norm(meshes[j][3].max(0) - hi_i))
            if score is None or s < score:
                best, score = j, s
        if best is None:
            continue
        used |= {i, best}
        a, b = meshes[i], meshes[best]
        pairs.append((a, b) if a[2] > b[2] else (b, a))
    return pairs


def _deviation(high, low):
    """Max and 99th percentile distance (in % of diagonal) between two meshes."""
    result = []
    for a, b in ((high, low), (low, high)):
        intersector = om.MMeshIntersector()
        fn_b = om.MFnMesh(core.dag_path(b))
        intersector.create(fn_b.object(), core.dag_path(b).inclusiveMatrix())
        fn_a = om.MFnMesh(core.dag_path(a))
        points = fn_a.getPoints(om.MSpace.kWorld)
        for p in points:
            q = intersector.getClosestPoint(p).point
            result.append((om.MPoint(q) - p).length())
    return np.array(result)


def run(folder):
    if not cmds.about(batch=True):
        raise RuntimeError("Run this check in mayapy: it replaces the current scene.")
    report = []
    for path in sorted(glob.glob(os.path.join(folder, "Example_*.fbx"))):
        cmds.file(new=True, force=True)
        cmds.file(path, i=True, type="FBX", ignoreVersion=True, mergeNamespacesOnClash=False)
        for high, low in _pairs(_meshes()):
            diagonal = float(np.linalg.norm(np.ptp(high[3], axis=0)))
            start = time.time()
            try:
                result = core.make_lp(high[0])
            except Exception as error:  # report and continue with the next pair
                report.append(f"{os.path.basename(path)} {high[0]}: ERROR {error}")
                continue
            seconds = time.time() - start
            topology = result["topology"]
            made = _deviation(high[0], result["name"]) / diagonal * 100
            ref = _deviation(high[0], low[0]) / diagonal * 100
            report.append(
                f"{os.path.basename(path)} {high[0].split('|')[-1]}: High V{high[1]} | "
                f"authored Low V{low[1]} max {ref.max():.2f}% | "
                f"LP Maker V{topology['vertices']} F{topology['faces']} "
                f"max {made.max():.2f}% p99 {np.percentile(made, 99):.2f}% "
                f"[{result['mode']}] {seconds:.1f}s")
            print(report[-1])
    cmds.file(new=True, force=True)
    print("\n".join(["", "LP Maker examples:"] + report))
    return report


def _standalone():
    import sys
    import maya.standalone
    maya.standalone.initialize(name="python")
    try:
        if cmds.about(batch=True) is False:
            raise SystemExit("Run this check in mayapy, not inside an open Maya session.")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        cmds.loadPlugin("fbxmaya", quiet=True)
        folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
            os.path.expanduser("~"), "Desktop", "Models_for_LPMaker")
        run(folder)
    finally:
        maya.standalone.uninitialize()


if __name__ == "__main__":
    _standalone()
