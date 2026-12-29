import os,sys,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,os.environ.get('TEST_MODEL_ROOT',str(Path(__file__).resolve().parents[2]/'ModelPack')))
from PySide6 import QtCore as Q,QtGui,QtWidgets as W
app=W.QApplication.instance() or W.QApplication([])
import maya.standalone
maya.standalone.initialize()
from maya import cmds
import tube_resection,model_pack_customize as mod
w=tube_resection.ModelPackToolbox();w.show();app.processEvents()
custom=w._customize
button=custom.buttons['Combine']
