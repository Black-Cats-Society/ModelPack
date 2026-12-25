import sys,unittest
from unittest import mock
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
from PySide6 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
from maya.api import OpenMaya as om
from model_pack_draft import core,patterns,cleanup,tool
class CleanupChecks(unittest.TestCase):
 def setUp(self):cmds.file(new=True,force=True);cmds.undoInfo(state=True)
 def profile(self):return core.Footprint(core.Frame.make((0,2,0),(0,1,0)),'box',1,1,4)
 def test_owned_curves_only_and_undo(self):
  uuid=patterns.save(self.profile());name=patterns.path(uuid)
  external=cmds.curve(d=1,p=[(0,0,0),(1,0,0)])
  self.assertEqual(cleanup.clear_curves(),1);self.assertFalse(cmds.objExists(name));self.assertTrue(cmds.objExists(external))
  cmds.undo();self.assertTrue(patterns.path(uuid));cmds.redo();self.assertFalse(patterns.path(uuid))
 def test_legacy_sketch(self):
  node=cmds.curve(name='fdSketch1',d=1,p=[(0,0,0),(1,0,0)])
  target=cmds.polyCube()[0];patterns.retarget(cmds.ls(node,uuid=True)[0],cmds.listRelatives(target,shapes=True)[0])
  self.assertEqual(cleanup.clear_curves(),1);self.assertTrue(cmds.objExists(target))
 def test_user_child_survives(self):
  uuid=patterns.save(self.profile());name=patterns.path(uuid)
  child=cmds.polyCube()[0];child=cmds.parent(child,name)[0]
  cleanup.clear_curves();self.assertTrue(cmds.objExists(child));self.assertFalse(cmds.listRelatives(name,shapes=True,type='nurbsCurve'))
 def test_bake_add_geometry_and_undo(self):
  p=self.profile();p.shape="cylinder";p.segments=8
  node=core.commit(p,2)
  unrelated=cmds.polyCube()[0]
  cmds.select(clear=True)
  def pts(n):return list(cmds.xform(n+'.vtx[*]',q=True,ws=True,t=True))
  before=pts(node);history=cmds.listHistory(node)
  self.assertTrue(any(cmds.nodeType(n)=='polyCylinder' for n in history))
  self.assertEqual(cleanup.clean_history(),1);self.assertEqual(pts(node),before)
  self.assertFalse(any(cmds.nodeType(n)=='polyCylinder' for n in cmds.listHistory(node)))
  self.assertTrue(any(cmds.nodeType(n)=='polyCube' for n in cmds.listHistory(unrelated)))
  cmds.undo();self.assertTrue(any(cmds.nodeType(n)=='polyCylinder' for n in cmds.listHistory(node)))
 def test_native_history_on_selected_components_and_nurbs(self):
  mesh, creator = cmds.polyCube()
  bevel = cmds.polyBevel3(mesh+'.e[0]', offset=.1, constructionHistory=True)[0]
  curve, circle = cmds.circle(constructionHistory=True)
  surface, plane = cmds.nurbsPlane(constructionHistory=True)
  _, other = cmds.polySphere()
  before = cmds.xform(mesh+'.vtx[*]', query=True, worldSpace=True, translation=True)
  selection = [mesh+'.vtx[0]', curve, surface]
  cmds.select(selection, replace=True)
  self.assertEqual(cleanup.clean_history(), 3)
  self.assertFalse(any(cmds.objExists(node) for node in (creator, bevel, circle, plane)))
  self.assertTrue(cmds.objExists(other))
  self.assertEqual(cmds.xform(mesh+'.vtx[*]', query=True, worldSpace=True, translation=True), before)
  cmds.undo()
  self.assertTrue(all(cmds.objExists(node) for node in (creator, bevel, circle, plane)))
  cmds.redo()
  self.assertFalse(any(cmds.objExists(node) for node in (creator, bevel, circle, plane)))
 def test_sculpt_temp_color_sets_on_history_free_mesh(self):
  mesh=cmds.polyCube(constructionHistory=False)[0]
  for name in ('SculptFreezeColorTemp','SculptMaskColorTemp','keep'):cmds.polyColorSet(mesh,create=True,colorSet=name)
  cmds.delete(mesh,constructionHistory=True);cmds.select(mesh)
  self.assertEqual(cleanup.clean_history(),1)
  self.assertEqual(cmds.polyColorSet(mesh,q=True,allColorSets=True),['keep'])
  self.assertEqual(len(cmds.listHistory(mesh)),1)
  cmds.undo();self.assertEqual(len(cmds.polyColorSet(mesh,q=True,allColorSets=True)),3)
 def test_boolean_keeps_result(self):
  original=cmds.polyCube(width=10,height=4,depth=10)[0]
  shape=cmds.listRelatives(original,shapes=True,fullPath=True)[0]
  node=core.commit(self.profile(),-1,shape,True)
  before=cmds.xform(node+'.vtx[*]',q=True,ws=True,t=True)
  cleanup.clean_history()
  self.assertEqual(cmds.xform(node+'.vtx[*]',q=True,ws=True,t=True),before)
  self.assertFalse(cmds.objExists(original))
  self.assertFalse(cmds.ls(cmds.listHistory(node),type='polyCBoolOp'))
  self.assertFalse(cmds.ls('fdSource*',type='transform'))
 def test_drawn_cut_leaves_no_empty_operands(self):
  target=cmds.polyCube(width=10,height=4,depth=10)[0]
  shape=cmds.listRelatives(target,shapes=True,fullPath=True)[0]
  before=set(cmds.ls(type='transform'));kept=before-{target}
  with mock.patch.object(tool.SurfaceTool,'activate'):engine=tool.start()
  tool._active=None
  for footprint in ('box','cylinder'):
   profile=self.profile();profile.shape=footprint;profile.segments=8
   node=core.commit(profile,-1,shape,engine.keep_history).rsplit('|',1)[-1]
   self.assertEqual(set(cmds.ls(type='transform')),kept|{node})
   self.assertGreater(cmds.polyEvaluate(node,face=True),6)
   cmds.undo();self.assertEqual(set(cmds.ls(type='transform')),before)
   self.assertTrue(cmds.getAttr(shape+'.visibility'))
   cmds.redo();self.assertEqual(set(cmds.ls(type='transform')),kept|{node})
   cmds.undo()
 def test_cut_deletes_source_but_keeps_its_children(self):
  target=cmds.polyCube(width=10,height=4,depth=10)[0];bolt=cmds.polySphere(name='bolt')[0]
  cmds.move(8,1,0,bolt);cmds.parent(bolt,target)
  node=core.commit(self.profile(),-1,target+'|'+cmds.listRelatives(target,shapes=True)[0])
  self.assertFalse(cmds.listRelatives(target,shapes=True));self.assertEqual(cmds.listRelatives(target,children=True),[bolt])
  second=core.commit(self.profile(),-2,cmds.listRelatives(node,shapes=True,fullPath=True)[0])
  self.assertFalse(cmds.objExists(node));self.assertTrue(cmds.objExists(second))
  cmds.undo();cmds.undo();self.assertTrue(cmds.objExists(target+'|'+bolt));self.assertEqual(cmds.polyEvaluate(target,face=True),6)
 def test_cut_deletes_a_drafted_cylinder_and_undo_keeps_it_editable(self):
  base=self.profile();base.shape='cylinder';base.segments=8
  source=core.commit(base,3);nodes=set(cmds.ls())
  cut=core.Footprint(core.Frame.make((0,5,0),(0,1,0)),'box',.2,.2,4)
  result=core.commit(cut,-1,cmds.listRelatives(source,shapes=True,noIntermediate=True,fullPath=True)[0])
  self.assertFalse(cmds.objExists(source));self.assertGreater(cmds.polyEvaluate(result,face=True),10)
  cmds.undo();self.assertEqual(nodes-set(cmds.ls()),set())
  cmds.setAttr(source+'.height',6);self.assertAlmostEqual(cmds.getAttr(source+'.boundingBoxSizeY'),6,places=4)
 def test_locked_target_is_hidden_because_maya_cannot_delete_it(self):
  target=cmds.polyCube(width=10,height=4,depth=10)[0];shape=cmds.listRelatives(target,shapes=True,fullPath=True)[0]
  cmds.lockNode(target,lock=True);self.assertTrue(core.commit(self.profile(),-1,shape))
  self.assertFalse(cmds.getAttr(shape+'.visibility'));cmds.undo();self.assertTrue(cmds.getAttr(shape+'.visibility'))
 def test_curve_cleanup_bakes_dependent_floater_before_deleting_source(self):
  import model_pack_floater as floater
  uuid=patterns.save(self.profile());name=patterns.path(uuid)
  support=cmds.polyPlane(w=10,h=10,ch=False)[0]
  cmds.move(0,2,0,support)
  cmds.select(name,support);session=floater.Session();result=session.commit()[0]
  cmds.polyBevel3(result+'.e[0]',offset=.005,segments=1,constructionHistory=True)
  before=cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True)
  self.assertEqual(cleanup.clear_curves(),1)
  self.assertFalse(patterns.path(uuid));self.assertTrue(cmds.objExists(result))
  self.assertEqual(cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True),before)
  self.assertFalse(any(cmds.nodeType(n).startswith('modelPack') for n in cmds.listHistory(result)))
  cmds.undo();self.assertTrue(patterns.path(uuid))
  self.assertEqual(cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True),before)
  cmds.redo();self.assertFalse(patterns.path(uuid))
  self.assertEqual(cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True),before)

 def test_clean_history_bakes_live_floater_and_removes_discarded_history(self):
  import model_pack_floater as floater
  uuid=patterns.save(self.profile());curve=patterns.path(uuid)
  support=cmds.polyPlane(w=10,h=10,ch=False)[0]
  cmds.move(0,2,0,support)
  cmds.select(curve,support);result=floater.Session().commit()[0]
  live=cmds.ls(type='modelPackFloater')[0]
  orphan=cmds.createNode('modelPackFloater')
  stale=cmds.createNode('polyTweak')
  deleted_faces=cmds.createNode('deleteComponent')
  cmds.connectAttr(orphan+'.outputMesh',stale+'.inputPolymesh')
  cmds.connectAttr(stale+'.output',deleted_faces+'.inputGeometry')
  history=(live,floater.surface_helper(live),orphan,stale,deleted_faces)
  before=cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True)
  self.assertEqual(cleanup.clean_history(),1)
  self.assertFalse(any(cmds.objExists(node) for node in history))
  self.assertTrue(cmds.objExists(curve))
  self.assertEqual(cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True),before)
  cmds.undo()
  self.assertTrue(all(cmds.objExists(node) for node in history))
  cmds.redo()
  self.assertFalse(any(cmds.objExists(node) for node in history))
  self.assertEqual(cmds.xform(result+'.vtx[*]',q=True,ws=True,t=True),before)

 def test_orphaned_stacked_bevels_without_their_source_mesh(self):
  from model_pack_bevel import session as bevel
  for junction in (False,True):
   with self.subTest(junction=junction):
    cmds.file(new=True,force=True)
    mesh,cube=cmds.polyCube(width=10,height=10,depth=10)
    for edge,width in ((0,.5),(1,.05)):
     item=bevel.BevelSession(mesh,[edge],segments=2,junction_fill=junction)
     item.update(width=width);item.commit()
    shape=cmds.listRelatives(mesh,shapes=True,noIntermediate=True,fullPath=True)[0]
    cmds.disconnectAttr(cmds.listConnections(shape+'.inMesh',plugs=True)[0],shape+'.inMesh')
    cmds.delete(cube)
    self.assertTrue(cmds.ls(type='modelPackGestureBevel'))
    cleanup.clean_history()
    self.assertFalse(cmds.ls(type='modelPackGestureBevel'))
    cmds.undo();self.assertTrue(cmds.ls(type='modelPackGestureBevel'));cmds.redo()

 def test_bevel_nodes_survive_edges_missing_from_the_source(self):
  from model_pack_bevel import session as bevel
  bevel.ensure_plugin();bevel.ensure_junction_plugin()
  cube=cmds.polyCube()[1]
  for source in (cmds.createNode('polyTweak'),cube):
   for kind,output in (('modelPackGestureBevel','outputMesh'),('modelPackBevelJunctions','output')):
    node=cmds.createNode(kind);cmds.setAttr(node+'.selectedEdges','[0, 1000000]',type='string')
    for attr in ('sourceMesh','flatMesh','roundMesh'):cmds.connectAttr(source+'.output',node+'.'+attr)
    shape=cmds.createNode('mesh');cmds.connectAttr(node+'.'+output,shape+'.inMesh')
    self.assertEqual(cmds.polyEvaluate(shape,face=True),0)

if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CleanupChecks))
 cmds.file(new=True,force=True);sys.exit(not r.wasSuccessful())
