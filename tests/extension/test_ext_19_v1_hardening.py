"""Shared edit data and malformed UVs must remain safe across checks."""
import math
import unittest
from unittest.mock import patch

import bmesh
import bpy
import common_ext as C


class V1HardeningTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.pkg = C.load_package()
        self.pkg.register()

    def tearDown(self):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        self.pkg.unregister()

    def test_invalid_uv_face_does_not_pollute_valid_coverage_or_mesh(self):
        obj = C.make_mesh_object('UVAsset', [(0, 0, 0), (1, 0, 0),
                                            (0, 1, 0), (1, 1, 0)],
                                 [(0, 1, 2), (1, 3, 2)])
        layer = obj.data.uv_layers.new(name='UVMap')
        for loop, uv in zip(obj.data.polygons[0].loop_indices, ((0, 0), (1, 0), (0, 1))):
            layer.uv[loop].vector = uv
        for loop, uv in zip(obj.data.polygons[1].loop_indices,
                            ((float('nan'), 0), (1, 1), (0, 1))):
            layer.uv[loop].vector = uv
        before = [tuple(v.co) for v in obj.data.vertices]
        audit = C.submodule('uv_audit')._audit_uv(obj, bpy.context.scene, 1024, 25)
        self.assertEqual(audit['categories']['Invalid UV coordinates'], {1})
        self.assertEqual(audit['selected'], {1})
        self.assertAlmostEqual(audit['uv_area_sum'], .5)
        self.assertAlmostEqual(audit['density']['median'], 1024)
        expected = C.submodule('uv_geometry')._tile_coverage([((0, 0), (1, 0), (0, 1))])
        self.assertEqual(audit['tile_coverage'], expected)
        self.assertEqual([tuple(v.co) for v in obj.data.vertices], before)
        self.assertTrue(math.isnan(layer.uv[obj.data.polygons[1].loop_indices[0]].vector[0]))

    def test_failed_uv_selection_restores_shared_mesh_edit_history(self):
        src = C.add_cube('SharedA')
        other = src.copy()
        other.name = 'SharedB'
        bpy.context.scene.collection.objects.link(other)
        src.select_set(True)
        other.select_set(True)
        bpy.context.view_layer.objects.active = src
        bpy.ops.object.mode_set(mode='EDIT')
        objects_in_mode = {o.name for o in bpy.context.objects_in_mode}
        selected = {o.name for o in bpy.context.selected_objects}
        self.assertEqual(selected, {'SharedA', 'SharedB'})
        bm = bmesh.from_edit_mesh(src.data)
        bm.faces.ensure_lookup_table()
        for face in bm.faces:
            face.select_set(False)
        bm.faces[3].select_set(True)
        bm.faces[4].hide_set(True)
        bm.faces.active = bm.faces[3]
        bm.select_history.clear()
        bm.select_history.add(bm.faces[3])
        bmesh.update_edit_mesh(src.data)
        before = [(face.select, face.hide) for face in bm.faces]
        ops = C.submodule('operators')
        original = ops._select_problem_faces

        def fail_after_selection(*args):
            original(*args)
            raise RuntimeError('injected shared mesh failure')

        with patch.object(ops, '_select_problem_faces', side_effect=fail_after_selection):
            with self.assertRaisesRegex(RuntimeError, 'injected shared mesh failure'):
                bpy.ops.propforge.uv_check()
        self.assertIs(src.data, other.data)
        self.assertEqual(bpy.context.mode, 'EDIT_MESH')
        self.assertEqual({o.name for o in bpy.context.objects_in_mode}, objects_in_mode)
        self.assertEqual({o.name for o in bpy.context.selected_objects}, selected)
        self.assertIs(bpy.context.view_layer.objects.active, src)
        restored = bmesh.from_edit_mesh(src.data)
        self.assertEqual([(face.select, face.hide) for face in restored.faces], before)
        self.assertEqual(restored.faces.active.index, 3)
        self.assertEqual([(type(item).__name__, item.index) for item in restored.select_history],
                         [('BMFace', 3)])
