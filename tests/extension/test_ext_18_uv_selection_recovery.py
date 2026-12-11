"""UV face-selection failures must not leave user state altered."""
import unittest
from unittest.mock import patch

import bmesh
import bpy
import common_ext as C


def selection_state(obj):
    if obj.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(obj.data)
        return tuple(tuple((item.select, item.hide) for item in collection)
                     for collection in (bm.verts, bm.edges, bm.faces))
    return tuple(tuple((item.select, item.hide) for item in collection)
                 for collection in (obj.data.vertices, obj.data.edges, obj.data.polygons))


class UVSelectionRecoveryTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.pkg = C.load_package()
        self.pkg.register()
        self.ops = C.submodule('operators')

    def tearDown(self):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        self.pkg.unregister()

    def exercise_failure(self, edit, after_message=False):
        src = C.add_cube('Source')
        other = C.add_cube('Other')
        src.select_set(True)
        other.select_set(True)
        bpy.context.view_layer.objects.active = src
        src.data.uv_layers.new(name='Secondary')
        src.data.uv_layers.active_index = 1
        settings = bpy.context.scene.tool_settings
        scene = bpy.context.scene
        scene.propforge_last_uv = 'previous UV result'
        scene.propforge_last_uv_object = 'previous object'
        scene.propforge_last_action = 'previous action'
        settings.mesh_select_mode = (False, False, True)
        settings.use_uv_select_sync = False
        bpy.ops.object.mode_set(mode='EDIT')
        bm = bmesh.from_edit_mesh(src.data)
        bm.faces.ensure_lookup_table()
        for face in bm.faces:
            face.select_set(False)
        bm.faces[0].select_set(True)
        bm.faces[1].hide_set(True)
        bm.faces.active = bm.faces[0]
        bm.select_history.clear()
        bm.select_history.add(bm.faces[0])
        bmesh.update_edit_mesh(src.data)
        other_bm = bmesh.from_edit_mesh(other.data)
        other_bm.faces.ensure_lookup_table()
        other_bm.faces[2].select_set(True)
        other_bm.faces.active = other_bm.faces[2]
        other_bm.select_history.clear()
        other_bm.select_history.add(other_bm.faces[2])
        bmesh.update_edit_mesh(other.data)
        if not edit:
            bpy.ops.object.mode_set(mode='OBJECT')
        before = selection_state(src)
        other_before = selection_state(other)
        old_select_mode = tuple(settings.mesh_select_mode)
        old_uv_sync = settings.use_uv_select_sync
        original_select = self.ops._select_problem_faces

        def fail_after_mutation(*args):
            original_select(*args)
            raise RuntimeError('injected selection failure')

        method = '_message' if after_message else '_select_problem_faces'
        effect = RuntimeError('injected selection failure') if after_message else fail_after_mutation
        with patch.object(self.ops, method, side_effect=effect):
            with self.assertRaisesRegex(RuntimeError, 'injected selection failure'):
                bpy.ops.propforge.uv_check()
        self.assertEqual(bpy.context.mode, 'EDIT_MESH' if edit else 'OBJECT')
        self.assertIs(bpy.context.view_layer.objects.active, src)
        self.assertEqual({o.name for o in bpy.context.selected_objects}, {'Source', 'Other'})
        self.assertEqual(src.data.uv_layers.active_index, 1)
        self.assertEqual(tuple(settings.mesh_select_mode), old_select_mode)
        self.assertEqual(settings.use_uv_select_sync, old_uv_sync)
        self.assertEqual((scene.propforge_last_uv, scene.propforge_last_uv_object,
                          scene.propforge_last_action),
                         ('previous UV result', 'previous object', 'previous action'))
        self.assertEqual(selection_state(src), before)
        self.assertEqual(selection_state(other), other_before)
        if edit:
            self.assertEqual({o.name for o in bpy.context.objects_in_mode}, {'Source', 'Other'})
            restored = bmesh.from_edit_mesh(src.data)
            self.assertEqual(restored.faces.active.index, 0)
            self.assertEqual([(type(item).__name__, item.index) for item in restored.select_history],
                             [('BMFace', 0)])
            other_restored = bmesh.from_edit_mesh(other.data)
            self.assertEqual(other_restored.faces.active.index, 2)
            self.assertEqual([(type(item).__name__, item.index) for item in other_restored.select_history],
                             [('BMFace', 2)])

    def test_restores_object_mode_selection(self):
        self.exercise_failure(False)

    def test_restores_multi_object_edit_mode_selection(self):
        self.exercise_failure(True)

    def test_restores_state_if_message_fails_after_selection(self):
        self.exercise_failure(True, after_message=True)
