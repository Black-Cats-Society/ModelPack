"""Compact paired tools without changing their original tool controllers."""
from PySide6 import QtCore, QtGui, QtWidgets
from maya import cmds

PAIRS = (('Combine','Separate'), ('Detach Faces','Extract Faces'),
         ('Mirror Cut','Mirror Dup'), ('Clone Slide','Slide Bevel'))
HIDDEN = ('Symmetry Edit', 'Curve Mesh')

def compact(window, buttons, groups):
    holder = QtWidgets.QWidget(window)
    holder.hide()
    window._compact_originals = holder
    result = dict(buttons)
    omitted = set(HIDDEN)
    for pair in PAIRS:
        omitted.update(pair[1:])
        originals = [buttons[name] for name in pair]
        proxy = type(originals[0])(pair[0])
        proxy.setObjectName('modelPackTool')
        proxy.setMinimumSize(100,34)
        proxy.setFocusPolicy(QtCore.Qt.NoFocus)
        key = 'ModelPack_PairedTool_' + pair[0].replace(' ','')
        selected = cmds.optionVar(q=key) if cmds.optionVar(exists=key) else pair[0]
        proxy._choice = pair.index(selected) if selected in pair else 0
        def sync(proxy=proxy, originals=originals):
            source = originals[proxy._choice]
            proxy.setText(source.text())
            proxy.setProperty('toolIcon', source.property('toolIcon'))
            proxy.setCheckable(source.isCheckable())
            proxy.setChecked(source.isChecked())
            proxy.setEnabled(source.isEnabled())
            proxy.setToolTip(source.toolTip()+'\nПКМ — переключить инструмент. Shift+ПКМ — настройки.')
        def run(_=False, proxy=proxy, originals=originals, sync=sync):
            originals[proxy._choice].click()
            sync()
        proxy.clicked.connect(run)
        def menu(pos, proxy=proxy, pair=pair, originals=originals, key=key, sync=sync):
            source=originals[proxy._choice]
            if QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier:
                if source.contextMenuPolicy()==QtCore.Qt.CustomContextMenu:
                    source.customContextMenuRequested.emit(source.mapFromGlobal(proxy.mapToGlobal(pos)))
                return
            proxy._choice=(proxy._choice+1)%len(pair)
            cmds.optionVar(stringValue=(key,pair[proxy._choice]))
            sync()
            proxy.update()
        proxy.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        proxy.customContextMenuRequested.connect(menu)
        timer=QtCore.QTimer(proxy)
        timer.setInterval(120)
        timer.timeout.connect(sync)
        timer.start()
        sync()
        result[pair[0]]=proxy
        for original in originals:
            window.layout().removeWidget(original)
            original.setParent(holder)
    for name in omitted:
        original=buttons[name]
        window.layout().removeWidget(original)
        original.setParent(holder)
        result.pop(name,None)
    return result,{group:tuple(name for name in names if name not in omitted) for group,names in groups.items()}
