"""Maya's undoable point update for a completed Retop brush stroke."""

from pathlib import Path

from maya import cmds
from maya.api import OpenMaya as om


COMMAND = "modelPackRetopBrush"
_pending_edit = None


def maya_useNewAPI():
    pass


def update_points(target, positions):
    """Update sparse strokes without rewriting a large unrelated mesh."""
    if not positions:
        return
    mesh = om.MFnMesh(target)
    if len(positions) >= max(48, mesh.numVertices // 128):
        points = mesh.getPoints(om.MSpace.kWorld)
        for index, point in positions.items():
            points[index] = point
        mesh.setPoints(points, om.MSpace.kWorld)
    else:
        for index, point in positions.items():
            mesh.setPoint(index, point, om.MSpace.kWorld)
    mesh.updateSurface()


def commit(target, before, after):
    global _pending_edit
    plugin = str(Path(__file__).resolve())
    if not cmds.pluginInfo(plugin, query=True, loaded=True):
        cmds.loadPlugin(plugin, quiet=True)
    _pending_edit = (target, before, after)
    try:
        cmds.undoInfo(openChunk=True, chunkName="Retop Brush")
        try:
            getattr(cmds, COMMAND)()
        finally:
            cmds.undoInfo(closeChunk=True)
    finally:
        _pending_edit = None


class RetopBrushCommand(om.MPxCommand):
    def doIt(self, args):
        # Maya can load this file under a separate plug-in module name.
        import model_pack_retop_edit
        edit = model_pack_retop_edit._pending_edit
        if edit is None:
            raise RuntimeError("Retop brush command requires an active stroke.")
        self.target, self.before, self.after = edit
        self.redoIt()

    def isUndoable(self):
        return True

    def redoIt(self):
        if self.target.isValid():
            update_points(self.target, self.after)

    def undoIt(self):
        if self.target.isValid():
            update_points(self.target, self.before)


def initializePlugin(plugin):
    om.MFnPlugin(plugin, "Black Cats Society", "1.0", "Any").registerCommand(COMMAND, RetopBrushCommand)


def uninitializePlugin(plugin):
    om.MFnPlugin(plugin).deregisterCommand(COMMAND)
