"""Maya command registration for the Model Pack Boolean tool."""
from maya.api import OpenMaya as om
import model_pack_boolean


def maya_useNewAPI():
    pass


def initializePlugin(obj):
    plugin = om.MFnPlugin(obj, "Model Pack", "1.0", "Any")
    plugin.registerCommand(model_pack_boolean.COMMAND, lambda: model_pack_boolean.BooleanCommand())


def uninitializePlugin(obj):
    om.MFnPlugin(obj).deregisterCommand(model_pack_boolean.COMMAND)
