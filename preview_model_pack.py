import os,sys,ast
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,os.path.abspath('ModelPack_0.1.0-beta'))
from PySide6 import QtWidgets,QtCore,QtGui
import model_pack_theme
app=QtWidgets.QApplication([])
[QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f) for f in ('segoeui.ttf','segoeuisl.ttf')]
w=model_pack_theme.Dialog()
model_pack_theme.apply(w)
layout=QtWidgets.QGridLayout(w);layout.setContentsMargins(12,12,12,12);layout.setSpacing(6)
layout.addWidget(model_pack_theme.TitleBar(w),0,0,1,2)
source=ast.parse(open('ModelPack_0.1.0-beta/tube_resection.py',encoding='utf8').read())
node=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='ModelPackButton')
exec(compile(ast.Module(body=[node],type_ignores=[]),'button','exec'))
labels=['Combine','Separate','Extract Faces','Detach Faces','Mirror Cut','Mirror Dup','Reset Tube','Hard Edges','Clone Slide','Slide Bevel','Bevel','UnBevel','Select','Plane Deform']
icons=['combine.png','Separate.png','extract_faces.png','detach_faces.png','mirror.png','mirror_duplicate.png','reset_tube.png','hard_edge.png','slide_inactive.png','slide_bevel_off.png','Bevel.png','UnBevel.png','selection.svg','Plane_Deformation.png']
for i,(label,icon) in enumerate(zip(labels,icons)):
 b=ModelPackButton(label);b.setMinimumSize(100,40);b.setIcon(QtGui.QIcon('ModelPack_0.1.0-beta/icons/'+icon));b.setIconSize(QtCore.QSize(24,24));layout.addWidget(b,i//2+1,i%2)
w.show();app.processEvents();w.grab().save(os.path.abspath('ModelPack_preview.png'));print('Qt preview rendered')
