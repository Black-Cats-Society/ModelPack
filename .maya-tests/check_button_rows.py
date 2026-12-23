from PySide6 import QtWidgets, QtCore
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize()
from tube_resection import ModelPackToolbox
panel = ModelPackToolbox(parent=None)
scroll = QtWidgets.QScrollArea()
scroll.setWidgetResizable(True)
panel.setParent(scroll, QtCore.Qt.Widget)
panel.layout().setAlignment(QtCore.Qt.AlignTop)
scroll.setWidget(panel)
scroll.show()
panel.show()
for h in (845, 540, 1200):
    scroll.resize(334, h)
    for _ in range(4):
        app.processEvents()
    print('geometry', h, panel.height(), scroll.verticalScrollBar().maximum())
    for name, (_, body) in panel.tool_groups.items():
        grid = body.layout()
        rects = [grid.itemAt(i).widget().geometry() for i in range(grid.count())]
        print(name,body.height(),grid.minimumSize().height(),rects[0].height(),rects[2].top()-rects[0].bottom()-1)
        assert all(body.rect().contains(r) for r in rects), name
        assert all(not a.intersects(b) for i,a in enumerate(rects) for b in rects[i+1:]), name
panel.close()
print('GRID OK')
