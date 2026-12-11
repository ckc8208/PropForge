"""Cross-workflow failure recovery regressions."""
import unittest
from unittest.mock import patch

import bpy
import common_ext as C


def owned_ids():
    return {name: {item.as_pointer() for item in getattr(bpy.data, name)}
            for name in ('scenes', 'objects', 'meshes', 'materials', 'worlds', 'lights', 'cameras')}


class WorkflowHardeningTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.pkg = C.load_package()
        self.pkg.register()

    def tearDown(self):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        self.pkg.unregister()

    def test_batch_continues_uv_when_topology_report_write_fails(self):
        obj = C.add_cube('BatchSource')
        folder = C.save_blend('batch_report_write_failure')
        before = [tuple(vertex.co) for vertex in obj.data.vertices]
        existing = folder / 'review' / obj.name / 'topology_report.txt'
        existing.parent.mkdir(parents=True, exist_ok=True)
        existing.write_text('previous topology report', encoding='utf-8')
        ops = C.submodule('operators')
        original_write = ops._write_report

        def fail_topology(src, filename, text):
            if filename == 'topology_report.txt':
                raise OSError('injected report write failure')
            return original_write(src, filename, text)

        with patch.object(ops, '_write_report', side_effect=fail_topology):
            self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        summary = bpy.data.texts['PropForge Batch'].as_string()
        self.assertIn('injected report write failure', summary)
        self.assertIn('UV:', summary)
        self.assertTrue((existing.parent / 'uv_report.txt').is_file())
        self.assertEqual(existing.read_text(encoding='utf-8'), 'previous topology report')
        self.assertIs(bpy.context.view_layer.objects.active, obj)
        self.assertTrue(obj.select_get())
        self.assertEqual([tuple(vertex.co) for vertex in obj.data.vertices], before)

    def test_failed_topology_snapshot_restores_multi_edit_and_resources(self):
        first = C.add_cube('First')
        second = C.add_cube('Second')
        first.select_set(True)
        second.select_set(True)
        bpy.context.view_layer.objects.active = first
        before = owned_ids()
        topology = C.submodule('topology')
        original_snapshot = topology._snapshot
        bpy.ops.object.mode_set(mode='EDIT')

        def fail_after_snapshot(*args):
            original_snapshot(*args)
            raise RuntimeError('injected post-snapshot failure')

        with patch.object(topology, '_snapshot', side_effect=fail_after_snapshot):
            with self.assertRaisesRegex(RuntimeError, 'injected post-snapshot failure'):
                topology._check_topology(bpy.context, first)
        self.assertEqual(owned_ids(), before)
        self.assertEqual(bpy.context.mode, 'EDIT_MESH')
        self.assertEqual({o.name for o in bpy.context.objects_in_mode}, {'First', 'Second'})
        self.assertIs(bpy.context.view_layer.objects.active, first)
