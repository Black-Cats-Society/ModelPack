# Run with mayapy in an isolated MAYA_APP_DIR.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds as c
from maya.api import OpenMaya as om
from model_pack_linear_shift.overlay import Projection
from model_pack_mirror_viewport import project_geometry
import math

class Camera:
    def __init__(self, focal, ortho):
        self.focal = focal
        self.ortho = ortho

    def modelViewMatrix(self):
        return om.MMatrix()

    def projectionMatrix(self):
        x, y = self.focal/640, self.focal/360
        if self.ortho:
            return om.MMatrix([x,0,0,0, 0,y,0,0, 0,0,-.0001,0, 0,0,0,1])
        return om.MMatrix([x,0,0,0, 0,y,0,0, 0,0,-1,-1, 0,0,-.0002,0])

def radii(ortho=False, size=1.0):
    values = []
    for i in range(101):
        zoom = 10**(2-i*.04)
        view = Projection(Camera(800/zoom if ortho else 800, ortho),1280,720)
        d = 2 if ortho else zoom
        pose = om.MMatrix([1,0,0,0, 0,1,0,0, 0,0,1,0, -.32*zoom,.085*zoom,-d,1])
        data = project_geometry('symmetry',pose,view,size,guide_axis=0)
        px,py,_ = view.point(data['center'])
        ring = next(c for c in data['controls'] if c['kind']=='rotate' and c['axis']==2)
        values.append(max(math.hypot(x-px,y-py) for segment in ring['segments'] for x,y in segment))
    return min(values),max(values)
for ortho in (False,True):
    for size in (.5,1.,2.):
        low,high = radii(ortho,size)
        print(ortho,size,low,high)
        assert abs(low-66*size)<.001 and abs(high-66*size)<.001
