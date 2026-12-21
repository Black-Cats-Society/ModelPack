"""Run only in a fresh UI test process with an empty scene."""
from maya import cmds, mel, utils
from model_pack_lp_maker import Panel


def members(view, saved=None):
    group = cmds.isolateSelect(view, query=True, viewObjects=True) or saved
    if not group:
        raise AssertionError((view,cmds.isolateSelect(view,q=True,state=True),
                              cmds.undoInfo(q=True,undoName=True),cmds.ls(type='mesh')))
    return set(cmds.ls(cmds.sets(group, query=True) or [], objectsOnly=True, long=True) or [])


def run():
    assert not cmds.ls(type="mesh") and not cmds.file(q=True, sceneName=True)
    panels = cmds.getPanel(type="modelPanel")
    a,b = panels[-1],panels[0]
    high = cmds.polySphere(sx=24,sy=16,ch=False)[0]
    other = cmds.polyCube(ch=False)[0]
    high,other = cmds.ls([high,other],long=True)
    for view, obj in ((a,high),(b,other)):
        cmds.select(obj,r=True)
        mel.eval('enableIsolateSelect("%s", 1)' % view)
        cmds.isolateSelect(view,loadSelected=True)
    original = members(a)
    unrelated = members(b)
    other_group = cmds.isolateSelect(b,q=True,viewObjects=True)
    assert high in original and other in unrelated
    cmds.select(high,r=True)
    panel = Panel(None)
    panel.show()
    panel.preview.setChecked(True)
    panel.activate_preview()
    try:
        for level in (4,8):
            panel.strictness.setValue(level)
            panel.refresh_preview()
            assert panel._preview_node, panel.status.text()
            temp = panel._node_path(panel._preview_node)
            assert temp in members(a), (temp,members(a))
            assert unrelated == members(b)
            mel.eval('enableIsolateSelect("%s", 0)' % a)
            mel.eval('enableIsolateSelect("%s", 1)' % a)
            cmds.isolateSelect(a,loadSelected=True)
            panel._sync_isolation()
            assert temp in members(a), members(a)
            panel.clear_preview()
            assert members(a)==original, members(a)
        group = cmds.isolateSelect(a,q=True,viewObjects=True)
        for duplicate in (True,False):
            group = cmds.isolateSelect(a,q=True,viewObjects=True) or group
            cmds.select(high,r=True)
            panel.duplicate.setChecked(duplicate)
            panel.refresh_preview()
            assert panel._node_path(panel._preview_node) in members(a,group)
            low = cmds.ls(panel.make_lp()["name"],long=True)[0]
            assert cmds.undoInfo(q=True,undoName=True) == 'LP Maker', cmds.undoInfo(q=True,undoName=True)
            assert low in members(a,group), (low,members(a,group))
            assert members(b,other_group)==unrelated
            cmds.undo()
            assert cmds.undoInfo(q=True,redoName=True) == 'LP Maker', cmds.undoInfo(q=True,redoName=True)
            assert members(a,group)==original, members(a,group)
            cmds.redo()
            utils.processIdleEvents()
            assert cmds.isolateSelect(a,q=True,state=True)
            assert low in members(a,group)
            assert members(b,other_group)==unrelated
            cmds.undo()
    finally:
        panel.shutdown_preview()
        panel.close()
