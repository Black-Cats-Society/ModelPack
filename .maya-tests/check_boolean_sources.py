"""Boolean deletes its sources; Undo brings them back with history, sets and selection."""
import sys,tempfile,unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ModelPack'))
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
import model_pack_boolean as tool

def transforms():
 cameras={cmds.listRelatives(c,parent=True)[0] for c in cmds.ls(type='camera')}
 return set(cmds.ls(type='transform'))-cameras


class Sources(unittest.TestCase):
 def setUp(self):
  cmds.file(new=True,force=True);cmds.undoInfo(state=True)
  self.body=cmds.polyCube(name='body')[0];self.cutter=cmds.polyCube(name='cutter')[0]
  cmds.move(.4,.3,.3,self.cutter)

 def run_tool(self,operation='difference',*names):
  cmds.select(names or (self.body,self.cutter),replace=True)
  result=tool.run(operation);self.assertTrue(result)
  self.assertGreater(cmds.polyEvaluate(result,face=True),6)
  return result.rsplit('|',1)[-1]

 def test_sources_are_deleted_and_undo_restores_everything(self):
  sg=cmds.sets(renderable=True,noSurfaceShader=True,empty=True,name='cutterSG')
  cmds.sets(self.cutter,edit=True,forceElement=sg)
  for operation in ('difference','union'):
   before=transforms();nodes=set(cmds.ls())
   result=self.run_tool(operation)
   self.assertEqual(transforms(),{result});self.assertFalse(cmds.ls(type='polyCube'))
   self.assertIn(sg,cmds.listConnections(cmds.listRelatives(result,shapes=True)[0],type='shadingEngine'))
   for _ in range(3):
    cmds.undo()
    self.assertEqual(transforms(),before);self.assertEqual(nodes-set(cmds.ls()),set())
    self.assertEqual(cmds.ls(selection=True),[self.body,self.cutter])
    self.assertEqual(cmds.sets(sg,q=True),['cutterShape'])
    self.assertTrue(cmds.getAttr('bodyShape.visibility') and cmds.getAttr('cutterShape.visibility'))
    cmds.redo();self.assertEqual(transforms(),{result});self.assertEqual(cmds.ls(selection=True),[result])
   cmds.undo()

 def test_restored_sources_keep_live_history_and_selection_order(self):
  # The base sorts after the cutter in the scene, so only the order tells them apart.
  self.run_tool('union',self.cutter,self.body);cmds.undo()
  self.assertTrue(tool.run('difference').rsplit('|',1)[-1].startswith('cutter_difference'))
  cmds.undo();cube=cmds.ls(cmds.listHistory('bodyShape'),type='polyCube')[0]
  cmds.setAttr(cube+'.width',3)
  self.assertAlmostEqual(cmds.exactWorldBoundingBox(self.body)[3],1.5)

 def test_later_edits_undo_through_the_boolean(self):
  result=self.run_tool();cmds.polyBevel3(result+'.e[0]',offset=.02,constructionHistory=True)
  cmds.undo();cmds.undo();self.assertEqual(transforms(),{self.body,self.cutter})
  cmds.redo();cmds.redo();self.assertEqual(transforms(),{result})

 def test_cutter_parented_under_the_base_goes_with_it(self):
  cmds.parent(self.cutter,self.body)
  result=self.run_tool();self.assertEqual(transforms(),{result})
  cmds.undo();self.assertEqual(cmds.listRelatives(self.body,children=True,type='transform'),[self.cutter])

 def test_unselected_children_and_groups_survive(self):
  group=cmds.group(self.cutter,name='tools');bolt=cmds.polySphere(name='bolt')[0]
  cmds.move(3,2,1,bolt);cmds.parent(bolt,self.cutter)
  cmds.polyBevel3(self.cutter+'.e[0]',offset=.02,constructionHistory=True);cmds.delete(self.cutter,constructionHistory=True)
  position=cmds.xform(bolt,q=True,worldSpace=True,translation=True)
  result=self.run_tool()
  self.assertEqual(transforms(),{result,group,self.cutter,bolt})
  self.assertFalse(cmds.listRelatives(self.cutter,shapes=True))
  for now,then in zip(cmds.xform(bolt,q=True,worldSpace=True,translation=True),position):self.assertAlmostEqual(now,then)
  cmds.undo();self.assertEqual(cmds.polyEvaluate('cutterShape',face=True)>5,True)

 def test_locked_source_is_hidden_because_maya_cannot_delete_it(self):
  cmds.lockNode(self.cutter,lock=True)
  result=self.run_tool()
  self.assertEqual(transforms(),{result,self.cutter});self.assertFalse(cmds.getAttr('cutterShape.visibility'))
  cmds.undo();self.assertEqual(transforms(),{self.body,self.cutter});self.assertTrue(cmds.getAttr('cutterShape.visibility'))

 def test_referenced_source_is_hidden(self):
  with tempfile.TemporaryDirectory() as folder:
   scene=folder.replace('\\','/')+'/part.ma'
   cmds.file(rename=scene);cmds.file(save=True,type='mayaAscii')
   cmds.file(new=True,force=True);cmds.file(scene,reference=True,namespace='part')
   cutter=cmds.polyCube(name='local')[0];cmds.move(-.4,.3,.3,cutter)
   result=self.run_tool('difference','part:body',cutter)
   self.assertEqual(transforms(),{result,'part:body','part:cutter'})
   self.assertFalse(cmds.getAttr('part:bodyShape.visibility'))
   cmds.undo();self.assertTrue(cmds.getAttr('part:bodyShape.visibility') and cmds.objExists(cutter))
   cmds.file(new=True,force=True)

 def test_rejected_or_failed_operation_keeps_sources(self):
  before=transforms()
  cmds.move(0,0,0,self.cutter);cmds.scale(3,3,3,self.cutter);cmds.select(self.body,self.cutter)
  self.assertIsNone(tool.run('difference'));self.assertEqual(transforms(),before)
  cmds.scale(1,1,1,self.cutter);cmds.move(.4,.3,.3,self.cutter)
  with mock.patch.object(tool.BooleanCommand,'setResult',side_effect=RuntimeError('late failure')):
   self.assertIsNone(tool.run('difference'))
  self.assertEqual(transforms(),before);self.assertEqual(cmds.ls(selection=True),[self.body,self.cutter])
  self.assertTrue(cmds.getAttr('bodyShape.visibility'))


if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Sources))
 cmds.file(new=True,force=True);sys.exit(not r.wasSuccessful())
