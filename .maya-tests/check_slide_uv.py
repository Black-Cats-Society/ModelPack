"""mayapy check_slide_uv.py scene.ma package_dir mergeNode slide.out ..."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def evaluate(scene, package, merge, plugs):
    import maya.standalone
    maya.standalone.initialize()
    from maya import cmds
    from maya.api import OpenMaya as om

    cmds.evaluationManager(mode="off")
    for plugin in ("model_pack_modifier_nodes", "model_pack_bevel/model_pack_gesture_bevel"):
        cmds.loadPlugin((Path(package).resolve() / (plugin + ".py")).as_posix())
    cmds.file(Path(scene).as_posix(), open=True, force=True, executeScriptNodes=False,
              loadReferenceDepth="none", ignoreVersion=True)
    assert cmds.getAttr(merge + ".nodeState") == 0
    meshes = cmds.ls(type="mesh", ni=True, long=True)
    signature = [len(meshes), sum(cmds.polyEvaluate(m, face=True) for m in meshes)]
    for plug in plugs + [merge + ".output"]:
        selection = om.MSelectionList().add(plug)
        data = selection.getPlug(0).asMObject()
        mesh = om.MFnMesh(data)
        assert mesh.numPolygons
        signature.append([mesh.numVertices, *map(list, mesh.getVertices())])
        for name in mesh.getUVSetNames():
            counts, ids = mesh.getAssignedUVs(name)
            assert len(counts) == mesh.numPolygons and sum(counts) == len(ids)
            assert all(not n or n == mesh.polygonVertexCount(i) for i, n in enumerate(counts))
            assert all(0 <= i < mesh.numUVs(name) for i in ids)
            signature.append([name, list(counts), list(ids), *map(list, mesh.getUVs(name))])
    if Path(scene).name == "input.ma":
        cmds.file(rename=Path(scene).with_name("saved.ma").as_posix())
        cmds.file(save=True, type="mayaAscii", force=True)
    Path(scene).with_suffix(".sha").write_text(hashlib.sha256(repr(signature).encode()).hexdigest())


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        evaluate(*sys.argv[2:5], sys.argv[5:])
    else:
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            shutil.copyfile(sys.argv[1], folder / "input.ma")
            for name in ("input", "saved"):
                env = dict(os.environ, MAYA_APP_DIR=str(folder / name), MAYA_SKIP_USERSETUP_PY="1")
                subprocess.run([sys.executable, "-B", __file__, "--child",
                                str(folder / (name + ".ma")), *sys.argv[2:]], env=env, check=True)
            assert (folder / "input.sha").read_bytes() == (folder / "saved.sha").read_bytes()
            print("Slide topology and UV round trip OK")
