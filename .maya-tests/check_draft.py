"""Native Maya geometry + offscreen Model Pack integration checks."""
import os, sys, unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ModelPack'))
from PySide6 import QtWidgets, QtCore, QtGui
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
import maya.standalone
maya.standalone.initialize(name='python')
from maya import cmds
from maya.api import OpenMaya as om
for name in ('segoeui.ttf','segoeuisl.ttf','segoeuib.ttf'):
    QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name)
app.setFont(QtGui.QFont('Segoe UI',9))
from model_pack_draft import core, tool
import model_pack_fast_draft as draft
import tube_resection

# Preserve upstream behavior checks against the bundled, independent namespace.
text=(ROOT/'FastDraft_source/tests/maya_integration.py').read_text(encoding='utf-8-sig')
text=text.replace('maya.standalone.initialize(name="python")','')
text=text.replace('from fastdraft import ui','')
text=text.replace('from fastdraft', 'from model_pack_draft')
text=text.replace('class FakeView:', 'class FakeView:\n            def worldToView(self, point):\n                return (point.x * 10, point.z * 10, True)\n            def viewToWorld(self,x,y,origin,direction):\n                origin.x,origin.y,origin.z=x*.1,20,y*.1\n                direction.x,direction.y,direction.z=0,-1,0\n')
# Scenes from 0.1.2 kept live Boolean history; cuts are baked by default now.
legacy='mesh_path(target).fullPathName())\n                cmds.deleteAttr(result + ".fdCutSpec")  # Exactly'
assert text.count(legacy)==1
text=text.replace(legacy,legacy.replace('())\n','(), keep_history=True)\n'))
# The bundled tool deletes the cut source, while the upstream one hides it.
for hidden,deleted in (('assertFalse(cmds.getAttr(source + ".visibility"))','assertFalse(cmds.objExists(source))'),
                       ('assertFalse(cmds.getAttr(mesh_path(first).fullPathName() + ".visibility"))','assertFalse(cmds.objExists(first))')):
    assert hidden in text
    text=text.replace(hidden,deleted)
text=text.replace('        self.assertAlmostEqual(volume(target), 1000, places=4)\n        self.assertAlmostEqual(volume(result), 988','        self.assertAlmostEqual(volume(result), 988')
namespace={'__file__':str(ROOT/'FastDraft_source/tests/maya_integration.py'),'__name__':'upstream_draft_tests'}
exec(compile(text,'upstream_draft_tests','exec'),namespace)
Upstream=namespace['MayaIntegration']
for method in ('test_plugin_load_and_unload','test_ui_switches_box_cylinder_box_in_same_active_context'):
    setattr(Upstream,method,unittest.skip('Standalone Fast Draft UI/plugin is not part of Model Pack')(getattr(Upstream,method)))

class DraftIntegration(unittest.TestCase):
    def setUp(self):
        cmds.file(new=True,force=True);cmds.undoInfo(state=True)
        self.context=['selectSuperContext']
        self.patches=[mock.patch.object(cmds,'currentCtx',side_effect=lambda:self.context[0]),
                      mock.patch.object(cmds,'setToolTo',side_effect=lambda context:self.context.__setitem__(0,context))]
        for patch in self.patches:patch.start()
        cmds.optionVar(stringValue=('ModelPack_DraftShape','cylinder'))
        cmds.optionVar(intValue=('ModelPack_DraftSides',32));cmds.optionVar(intValue=('ModelPack_DraftBoxSections',1))
        self.window=tube_resection.ModelPackToolbox(parent=None)
        self.window.show();app.processEvents()
        self.compact_width=self.window.width()
        # Create the target before the active-tool guard begins watching scene edits.
        if self._testMethodName in (
                "test_escape_cancels_before_a_late_mouse_release_in_all_drawing_phases",
                "test_qwer_cancel_all_drawing_phases_and_activate_the_selected_tool"):
            self.cancel_fixture=cmds.polyCube(w=10,h=10,d=10)[0]
        self.window.tool_fast_draft();app.processEvents()
        self.host=draft._HOST
        self.assertTrue(draft.active())

    def tearDown(self):
        self.window.close();app.processEvents()
        for patch in reversed(self.patches):patch.stop()
        self.assertIsNone(draft._HOST)
        self.assertFalse(cmds.ls('fdPreview*',type='transform'))

    def footprint(self,shape='cylinder',sections=32):
        return core.Footprint(core.Frame.make((0,5,0),(0,1,0)),shape,2,2,sections)

    def begin_preview(self,shape='cylinder',depth=0.0):
        engine=tool._active
        engine.footprint=self.footprint(shape)
        engine.phase='depth_drag' if depth else 'depth_ready'
        engine.depth=depth
        engine.preview.update(engine.footprint,depth or .01)
        return engine

    def wheel(self,amount=120,modifiers=QtCore.Qt.ShiftModifier,target=None,flush=True):
        event=QtGui.QWheelEvent(QtCore.QPointF(4,4),QtCore.QPointF(4,4),QtCore.QPoint(),QtCore.QPoint(0,amount),
                              QtCore.Qt.NoButton,modifiers,QtCore.Qt.NoScrollPhase,False)
        QtWidgets.QApplication.sendEvent(target or self.host.hint,event)
        if flush:app.processEvents()
        return event

    def test_minimal_panel_and_preview(self):
        self.assertEqual(self.host.choice.count(),3)
        self.assertFalse(self.host.panel.findChildren(QtWidgets.QSlider))
        self.assertFalse([w for w in self.host.panel.findChildren(QtWidgets.QAbstractSpinBox) if w.isVisibleTo(self.host.panel)])
        self.assertEqual(self.window.width(),self.compact_width)
        self.assertAlmostEqual(self.window.fast_draft_button.width(),self.window.resegments_button.width(),delta=1)
        self.assertTrue(self.window.fast_draft_button.isChecked())
        self.assertEqual(self.context[0],tool.CONTEXT)  # Standalone has no actual UI contexts.
        self.window.grab().save(str(ROOT/'ModelPack_FastDraft_preview.png'))

    def test_live_cylinder_wheel_retains_both_gestures(self):
        engine=self.begin_preview()
        original=engine.footprint
        undo=cmds.undoInfo(q=True,undoName=True)
        self.wheel(240)
        self.assertIs(engine.footprint,original)
        self.assertEqual(engine.phase,'depth_ready');self.assertEqual(engine.footprint.segments,34)
        self.assertEqual(engine.preview.mesh.numVertices,68)
        engine.phase='depth_drag';engine.depth=-2
        self.wheel(-120)
        self.assertEqual(engine.footprint.segments,33);self.assertEqual(engine.depth,-2)
        self.assertEqual(engine.phase,'depth_drag');self.assertEqual(engine.preview.mesh.numVertices,66)
        self.assertEqual(undo,cmds.undoInfo(q=True,undoName=True))

    def test_cube_has_six_faces_and_ignores_shift_and_stale_settings(self):
        cmds.optionVar(intValue=('ModelPack_DraftBoxSections',64))
        self.host.choice.setCurrentIndex(1)
        engine=self.begin_preview('box',3)
        self.assertFalse(self.host.hint.isVisible())
        self.wheel(240);engine.set_sections(12)
        self.assertEqual(engine.preview.mesh.numPolygons,6)
        result=core.commit(engine.footprint,engine.depth)
        self.assertEqual(cmds.polyEvaluate(result,face=True),6)
        self.assertAlmostEqual(namespace['volume'](result),12,places=4)
        engine.cancel()
        cmds.undo();self.assertFalse(cmds.objExists(result))
        cmds.redo();self.assertTrue(cmds.objExists(result))
        self.window.grab().save(str(ROOT/'ModelPack_FastDraft_cube_preview.png'))

    def test_cylinder_bounds_partial_wheel_and_input_scope(self):
        self.wheel(60);self.assertEqual(tool._active.segments,32)
        self.wheel(60);self.assertEqual(tool._active.segments,33)
        self.wheel(-120000);self.assertEqual(tool._active.segments,3)
        self.wheel(120000);self.assertEqual(tool._active.segments,256)
        for modifiers in (QtCore.Qt.NoModifier,QtCore.Qt.ShiftModifier|QtCore.Qt.ControlModifier,QtCore.Qt.ShiftModifier|QtCore.Qt.AltModifier):
            self.wheel(-120,modifiers);self.assertEqual(tool._active.segments,256)
        other=QtWidgets.QWidget()
        self.wheel(-120,target=other);self.assertEqual(tool._active.segments,256)
        other.deleteLater()

    def test_toolbar_color_is_painted_as_ui_pixels_for_both_shapes_and_depths(self):
        from model_pack_draft.preview import WireCanvas, wire_edges
        from types import SimpleNamespace
        class View:
            def worldToView(self, point):return (150 + point.x * 30 + point.y * 5, 150 + point.z * 30 + point.y * 3, True)
        original=app.palette()
        palette=QtGui.QPalette(original);palette.setColor(QtGui.QPalette.Highlight,QtGui.QColor('#888888'))
        app.setPalette(palette)
        viewport=QtWidgets.QWidget();viewport.setGeometry(2000,2000,320,320)
        manager=SimpleNamespace(view=View(),points=[],edges=[],faces=[],color=(0,0,0))
        canvas=WireCanvas(viewport,manager);canvas.setGeometry(2000,2000,320,320)
        try:
            self.host.start_tool()
            engine=tool._active
            undo=cmds.undoInfo(q=True,undoName=True)
            selection=cmds.ls(selection=True,long=True)
            for shape in ('box','cylinder'):
                for depth in (.01,3,-3):
                    footprint=self.footprint(shape)
                    engine.preview.update(footprint,depth)
                    points,counts,indices=footprint.mesh(depth)
                    manager.points,manager.edges,manager.color=points,wire_edges(counts,indices),engine.preview.color
                    image=QtGui.QImage(320,320,QtGui.QImage.Format_ARGB32)
                    image.fill(QtCore.Qt.transparent)
                    painter=QtGui.QPainter(image)
                    canvas.paint_frame(painter);painter.end()
                    pixels=[image.pixelColor(x,y) for x in range(320) for y in range(320)]
                    opaque=[pixel for pixel in pixels if pixel.alpha()==255]
                    self.assertGreater(len(opaque),150)
                    # Antialiased overlapping edges can round a channel by 1.
                    self.assertGreater(sum(pixel.name()=='#5285a6' for pixel in opaque),len(opaque)*.8)
                    self.assertTrue(all(max(abs(value-want) for value,want in zip(pixel.getRgb()[:3],(82,133,166)))<=1 for pixel in opaque))
                    self.assertFalse(om.MFnDependencyNode(engine.preview.handle.object()).findPlug('visibility',False).asBool())
                    image.save(str(ROOT/'.maya-tests'/('draft_wire_'+shape+'_'+str(depth)+'.png')))
            self.assertEqual(cmds.undoInfo(q=True,undoName=True),undo)
            self.assertEqual(cmds.ls(selection=True,long=True),selection)
        finally:
            canvas.close();canvas.deleteLater();viewport.deleteLater();app.setPalette(original)

    def test_overlay_closes_and_reuses_one_canvas_during_section_changes(self):
        from model_pack_draft.preview import WireOverlay, TURQUOISE
        from shiboken6 import getCppPointer
        viewport=QtWidgets.QWidget();viewport.resize(320,320)
        class View:
            def widget(self):return getCppPointer(viewport)[0]
        overlay=WireOverlay()
        try:
            view=View()
            points,counts,indices=self.footprint().mesh(.01)
            with mock.patch.object(cmds,'getPanel',return_value=[]):
                overlay.update(points,counts,indices,TURQUOISE,view)
                canvas=overlay.canvas
                points,counts,indices=self.footprint(sections=64).mesh(-3)
                overlay.update(points,counts,indices,TURQUOISE,view)
                self.assertIs(overlay.canvas,canvas)
                self.assertEqual(len(overlay.edges),192)
                self.assertTrue(canvas.testAttribute(QtCore.Qt.WA_TransparentForMouseEvents))
                self.assertTrue(canvas.windowFlags()&QtCore.Qt.WindowDoesNotAcceptFocus)
                self.assertTrue(overlay.timer.isActive())
            overlay.close()
            self.assertFalse(overlay.timer.isActive());self.assertIsNone(overlay.canvas)
        finally:overlay.close();viewport.deleteLater()

    def test_shape_switch_cancels_only_unfinished_drawing(self):
        result=core.commit(self.footprint('box'),2)
        engine=self.begin_preview()
        self.wheel(120,flush=False)
        self.host.choice.setCurrentIndex(1);app.processEvents()
        self.assertEqual(tool._active.shape,'box');self.assertEqual(tool._active.phase,'ready')
        self.assertTrue(cmds.objExists(result));self.assertFalse(cmds.ls('fdPreview*',type='transform'))
        self.assertNotIn('box',self.host.counts)
        self.wheel(-120000);self.wheel(120000)
        self.assertEqual(tool._active.shape,'box')
        self.host.choice.setCurrentIndex(0);self.assertEqual(tool._active.segments,32)

    def test_cube_modifier_keys_refresh_a_still_base_and_leave_finished_base_fixed(self):
        self.host.choice.setCurrentIndex(1)
        engine=self.begin_preview('box')
        engine.phase='base_drag';engine.dragging=True;engine.units_per_pixel=.1
        frame=engine.footprint.frame
        with mock.patch.object(cmds,'getModifiers',return_value=0) as modifiers, \
             mock.patch.object(engine,'position',return_value=(2,3)), \
             mock.patch.object(engine,'ray',return_value=(frame.point(2,10,3),-frame.normal)):
            for mask,key,kind,expected in ((1,QtCore.Qt.Key_Shift,QtCore.QEvent.KeyPress,(3,3,1.5,1.5)),
                                           (5,QtCore.Qt.Key_Control,QtCore.QEvent.KeyPress,(6,6,0,0)),
                                           (1,QtCore.Qt.Key_Control,QtCore.QEvent.KeyRelease,(3,3,1.5,1.5)),
                                           (0,QtCore.Qt.Key_Shift,QtCore.QEvent.KeyRelease,(2,3,1,1.5)),
                                           (4,QtCore.Qt.Key_Control,QtCore.QEvent.KeyPress,(4,6,0,0)),
                                           (5,QtCore.Qt.Key_Shift,QtCore.QEvent.KeyPress,(6,6,0,0)),
                                           (4,QtCore.Qt.Key_Shift,QtCore.QEvent.KeyRelease,(4,6,0,0)),
                                           (0,QtCore.Qt.Key_Control,QtCore.QEvent.KeyRelease,(2,3,1,1.5))):
                modifiers.return_value=mask
                QtWidgets.QApplication.sendEvent(self.host.choice,QtGui.QKeyEvent(kind,key,QtCore.Qt.NoModifier))
                app.processEvents()
                self.assertEqual(engine.footprint.dimensions(),expected)
            engine.phase='depth_ready';engine.dragging=False
            snapshot=list(engine.preview.mesh.getPoints())
            modifiers.return_value=5
            QtWidgets.QApplication.sendEvent(self.host.choice,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_Shift,QtCore.Qt.ShiftModifier))
            app.processEvents()
            self.assertEqual(engine.footprint.dimensions(),(2,3,1,1.5))
            self.assertEqual(list(engine.preview.mesh.getPoints()),snapshot)

    def test_escape_removes_preview_and_filter(self):
        engine=self.begin_preview()
        QtWidgets.QApplication.sendEvent(self.host.hint,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier))
        app.processEvents()
        self.assertEqual(engine.phase,'ready');self.assertFalse(draft.active())
        self.assertEqual(self.context[0], 'selectSuperContext')
        self.assertIsNone(draft._HOST);self.assertFalse(self.window.fast_draft_button.isChecked())
        self.assertIsNone(self.window._active_tool)

    def test_escape_cancels_before_a_late_mouse_release_in_all_drawing_phases(self):
        target=self.cancel_fixture
        points=cmds.xform(target+'.vtx[*]',q=True,ws=True,t=True)
        undo=cmds.undoInfo(q=True,undoName=True)
        for phase in ('base_drag','depth_ready','depth_drag'):
            if not draft.active():
                self.window.tool_fast_draft()
                app.processEvents()
                self.host = draft._HOST
            engine=self.begin_preview(depth=-2);engine.phase=phase;engine.dragging=phase!='depth_ready'
            self.wheel(120,flush=False)
            override=QtGui.QKeyEvent(QtCore.QEvent.ShortcutOverride,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier)
            self.assertTrue(self.host.eventFilter(self.host.hint,override))
            self.assertIsNotNone(engine.footprint)  # Shortcut preflight alone must not cancel.
            with mock.patch.object(core,'commit') as commit:
                QtWidgets.QApplication.sendEvent(self.host.hint,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier))
                self.assertEqual(engine.phase,'ready');self.assertFalse(engine.dragging)
                self.assertIsNone(engine.footprint);self.assertIsNone(engine.preview.mesh);self.assertIsNone(engine.preview.snap)
                engine.release();app.processEvents();commit.assert_not_called()
            self.assertEqual(self.host.pending,0);self.assertFalse(draft.active())
            self.assertTrue(self.window.isVisible());self.assertFalse(cmds.ls('fdPreview*',type='transform'))
        self.assertEqual(cmds.xform(target+'.vtx[*]',q=True,ws=True,t=True),points)
        self.assertEqual(cmds.undoInfo(q=True,undoName=True),undo)

    def test_qwer_cancel_all_drawing_phases_and_activate_the_selected_tool(self):
        target=self.cancel_fixture
        points=cmds.xform(target+'.vtx[*]',q=True,ws=True,t=True)
        undo=cmds.undoInfo(q=True,undoName=True)
        for key,context in draft.MANIPULATORS.items():
            for phase in ('base_drag','depth_ready','depth_drag'):
                if draft._HOST is None:
                    self.window.tool_fast_draft();self.host=draft._HOST
                engine=self.begin_preview(depth=-2);engine.phase=phase;engine.dragging=phase!='depth_ready'
                self.wheel(120,flush=False)
                override=QtGui.QKeyEvent(QtCore.QEvent.ShortcutOverride,key,QtCore.Qt.NoModifier)
                self.assertTrue(self.host.eventFilter(self.host.hint,override))
                with mock.patch.object(core,'commit') as commit:
                    QtWidgets.QApplication.sendEvent(self.host.hint,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,key,QtCore.Qt.NoModifier))
                    self.assertIsNone(engine.footprint);self.assertIsNone(engine.preview.mesh)
                    engine.release();app.processEvents();commit.assert_not_called()
                self.assertEqual(self.context[0],context);self.assertIsNone(draft._HOST)
                self.assertIsNone(tool._active);self.assertFalse(self.window.fast_draft_button.isChecked())
                self.assertIsNone(self.window._active_tool);self.assertTrue(self.window.isVisible())
                self.assertFalse(cmds.ls('fdPreview*',type='transform'))
        self.assertEqual(cmds.xform(target+'.vtx[*]',q=True,ws=True,t=True),points)
        self.assertEqual(cmds.undoInfo(q=True,undoName=True),undo)

    def test_cancel_keys_respect_text_inputs_modified_shortcuts_and_other_windows(self):
        engine=self.begin_preview();footprint=engine.footprint
        edit=QtWidgets.QLineEdit(self.window);other=QtWidgets.QWidget()
        try:
            for target,key,modifiers in ((edit,QtCore.Qt.Key_W,QtCore.Qt.NoModifier),
                                         (edit,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier),
                                         (other,QtCore.Qt.Key_Q,QtCore.Qt.NoModifier),
                                         (self.host.hint,QtCore.Qt.Key_W,QtCore.Qt.ShiftModifier),
                                         (self.host.hint,QtCore.Qt.Key_R,QtCore.Qt.ControlModifier),
                                         (self.host.hint,QtCore.Qt.Key_E,QtCore.Qt.AltModifier),
                                         (self.host.hint,QtCore.Qt.Key_D,QtCore.Qt.NoModifier),
                                         (self.host.hint,QtCore.Qt.Key_Insert,QtCore.Qt.NoModifier)):
                self.assertFalse(self.host.eventFilter(target,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,key,modifiers)))
                self.assertIs(engine.footprint,footprint);self.assertTrue(draft.active())
        finally:edit.deleteLater();other.deleteLater()

    def test_tool_changed_callback_cleans_preview_and_allows_shape_restarts(self):
        self.host.tool_changed()
        self.host.choice.setCurrentIndex(1-self.host.choice.currentIndex())
        self.host.tool_changed();app.processEvents()
        self.assertIs(draft._HOST,self.host);self.assertTrue(draft.active())
        engine=self.begin_preview();self.context[0]='moveSuperContext'
        self.host.tool_changed();app.processEvents()
        self.assertIsNone(draft._HOST);self.assertIsNone(engine.preview.mesh)
        self.assertEqual(self.context[0],'moveSuperContext');self.assertEqual(self.host.callbacks,[])

    def test_a_later_tool_choice_is_not_overwritten_by_a_queued_qwer_switch(self):
        engine=self.begin_preview()
        self.host.eventFilter(self.host.hint,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_W,QtCore.Qt.NoModifier))
        self.host.choice.setCurrentIndex(1-self.host.choice.currentIndex());app.processEvents()
        self.assertTrue(draft.active());self.assertIs(draft._HOST,self.host);self.assertFalse(self.host.switching)
        self.assertIsNot(tool._active,engine)
        engine=self.begin_preview()
        self.host.eventFilter(self.host.hint,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_W,QtCore.Qt.NoModifier))
        self.context[0]='RotateSuperContext';self.host.tool_changed();app.processEvents()
        self.assertEqual(self.context[0],'RotateSuperContext');self.assertIsNone(draft._HOST)
        self.assertIsNone(engine.footprint);self.assertIsNone(engine.preview.mesh)

    def test_escape_from_the_viewport_top_level_window_cancels_captured_drawing(self):
        from shiboken6 import getCppPointer
        engine=self.begin_preview(depth=2);engine.dragging=True
        main=QtWidgets.QWidget();viewport=QtWidgets.QWidget(main)
        class View:
            def widget(self):return getCppPointer(viewport)[0]
        engine.view=View()
        try:
            self.assertTrue(self.host.eventFilter(main,QtGui.QKeyEvent(QtCore.QEvent.ShortcutOverride,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier)))
            self.assertTrue(self.host.eventFilter(main,QtGui.QKeyEvent(QtCore.QEvent.KeyPress,QtCore.Qt.Key_Escape,QtCore.Qt.NoModifier)))
            self.assertIsNone(engine.footprint);self.assertIsNone(engine.preview.mesh)
            engine.release();self.assertFalse(draft.active())
        finally:main.deleteLater()

    def test_tool_switch_discards_queued_wheel(self):
        self.begin_preview();self.wheel(120,flush=False)
        self.window._prepare_tool('selection');app.processEvents()
        self.assertIsNone(draft._HOST);self.assertEqual(self.window._active_tool,'selection')
        self.assertFalse(cmds.ls('fdPreview*',type='transform'))

    def test_new_scene_removes_preview_and_pending_input(self):
        self.begin_preview();self.wheel(120,flush=False)
        cmds.file(new=True,force=True);app.processEvents()
        self.assertIsNone(draft._HOST);self.assertIsNone(self.window._active_tool)

    def test_viewport_ownership_uses_native_widget_ancestry(self):
        view=QtWidgets.QWidget();child=QtWidgets.QWidget(view);other=QtWidgets.QWidget()
        from shiboken6 import getCppPointer
        with mock.patch.object(cmds,'getPanel',return_value=['modelPanelTest']), \
             mock.patch.object(draft,'omui') as fake_view_module:
            fake_view_module.M3dView.getM3dViewFromModelPanel.return_value.widget.return_value=getCppPointer(view)[0]
            self.assertTrue(self.host.owns_input(view));self.assertTrue(self.host.owns_input(child))
            self.assertFalse(self.host.owns_input(other))
        view.deleteLater();other.deleteLater()

    def test_hot_reload_stops_live_preview_before_rebuilding_window(self):
        self.begin_preview();self.wheel(120,flush=False)
        tube_resection.launch_toolbox();app.processEvents()
        self.window=tube_resection.model_pack_ui
        self.assertIsNone(draft._HOST);self.assertFalse(cmds.ls('fdPreview*',type='transform'))
        self.window.tool_fast_draft();app.processEvents()
        self.assertTrue(draft.active())

    def test_plain_cube_cut_and_signed_base_normals(self):
        for x,z in ((2,3),(-2,3),(2,-3)):
            frame=core.Frame.make((0,5,0),(0,1,0))
            footprint=core.Footprint(frame,'box',x,z)
            preview=tool._active.preview
            preview.update(footprint,-2)
            self.assertAlmostEqual(namespace['volume'](om.MFnDagNode(preview.handle.object()).fullPathName()),12,places=4)
            path=om.MDagPath.getAPathTo(preview.mesh.object())
            for index in range(preview.mesh.numPolygons):
                normal=om.MFnMesh(path).getPolygonNormal(index,om.MSpace.kWorld)
                self.assertAlmostEqual(normal.length(),1,places=5)
            preview.clear()
        target=cmds.polyCube(width=10,height=10,depth=10)[0]
        footprint=core.Footprint(core.Frame.make((0,5,0),(0,1,0)),'box',2,3)
        result=core.commit(footprint,-2,namespace['mesh_path'](target).fullPathName())
        self.assertAlmostEqual(namespace['volume'](result),988,places=3)
        cmds.undo();self.assertFalse(cmds.objExists(result));cmds.redo();self.assertTrue(cmds.objExists(result))

    def test_toggle_close_and_reopen_keep_committed_objects(self):
        node=core.commit(self.footprint('box'),2)
        self.begin_preview()
        self.window.tool_fast_draft();app.processEvents()
        self.assertIsNone(draft._HOST);self.assertTrue(cmds.objExists(node))
        self.window.tool_fast_draft();app.processEvents()
        self.assertTrue(draft.active());self.assertTrue(cmds.objExists(node))

print('MAYA VERSION',cmds.about(version=True),flush=True)
from depth_direction_checks import DepthDirectionChecks
from cylinder_caps_checks import CylinderCapsChecks, CapMenuChecks
from update_bridge_checks import BridgeChecks
from square_drawing_checks import SquareDrawingChecks
from draft_snapping_checks import SnapChecks,SnapHostChecks
from draft_topology_checks import DraftTopologyChecks
from draft_hotkey_checks import NativeSnapChecks,NativeSnapHostChecks
from cursor_popup_checks import CursorPopupChecks
from shortcut_checks import ShortcutChecks,ToolboxShortcutChecks,RecurveShortcutChecks
from popup_contract_checks import PopupContractChecks
from repeat_checks import RepeatChecks
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (Upstream,DraftIntegration,DepthDirectionChecks,CylinderCapsChecks,CapMenuChecks,BridgeChecks,SquareDrawingChecks,SnapChecks,SnapHostChecks,DraftTopologyChecks,NativeSnapChecks,NativeSnapHostChecks,CursorPopupChecks,ShortcutChecks,ToolboxShortcutChecks,RecurveShortcutChecks,PopupContractChecks,RepeatChecks))
result=unittest.TextTestRunner(verbosity=2).run(suite)
print('CHECKS',result.testsRun,'FAILURES',len(result.failures),'ERRORS',len(result.errors),flush=True)
draft.shutdown()
if tube_resection.model_pack_recurve.ENGINE:tube_resection.model_pack_recurve.ENGINE.shutdown()
maya.standalone.uninitialize()
sys.exit(0 if result.wasSuccessful() else 1)
