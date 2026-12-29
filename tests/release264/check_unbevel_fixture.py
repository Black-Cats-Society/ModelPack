import os,sys
from pathlib import Path
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
import maya.standalone
maya.standalone.initialize()
from maya import cmds
from model_pack_bevel import unbevel_faces as u
cmds.file(os.environ['UNBEVEL_FIXTURE'],o=True,executeScriptNodes=False)
mesh=cmds.ls(type='mesh',long=True)[0]
ids=list(range(11))+[28,29,30,31,32,33,100]
from model_pack_bevel import unbevel
cmds.undoInfo(state=True)
cmds.select([mesh+'.f[%d]'%i for i in ids])
print(len(u.prepare(mesh,ids)[1]))
assert unbevel._remove_face_batches()
print(cmds.polyEvaluate(mesh,f=True),cmds.polyInfo(mesh,nonManifoldEdges=True,nonManifoldVertices=True))
assert cmds.polyEvaluate(mesh,f=True)==98
assert not cmds.polyInfo(mesh,nonManifoldEdges=True,nonManifoldVertices=True,laminaFaces=True)
cmds.undo()
print(cmds.polyEvaluate(mesh,f=True))
assert cmds.polyEvaluate(mesh,f=True)==116
cmds.redo()
assert cmds.polyEvaluate(mesh,f=True)==98
maya.standalone.uninitialize()