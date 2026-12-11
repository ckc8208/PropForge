"""A batch must not overwrite another mesh's portable output path."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bpy
import common_ext as C


class BatchSceneCollisionTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.pkg = C.load_package()
        self.pkg.register()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / 'fixture.blend'))
        self.scene = bpy.context.scene
        self.scene.propforge_batch_uv = False
        self.ops = C.submodule('operators')

    def tearDown(self):
        self.pkg.unregister()

    def objects(self, *names):
        result = [C.add_cube(name) for name in names]
        for obj in result:
            obj.select_set(False)
        result[0].select_set(True)
        bpy.context.view_layer.objects.active = result[0]
        return result

    def test_unselected_collision_rejects_before_overwriting(self):
        src, other = self.objects('Case', 'case')
        output = self.folder / 'review' / 'Case' / 'topology_report.txt'
        output.parent.mkdir(parents=True)
        output.write_text('previous report', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'Output name collision.*Case.*case'):
            bpy.ops.propforge.batch()
        self.assertEqual(output.read_text(encoding='utf-8'), 'previous report')
        self.assertIs(bpy.context.view_layer.objects.active, src)
        self.assertTrue(src.select_get())
        self.assertFalse(other.select_get())

    def test_unselected_collisions_with_each_other_are_allowed(self):
        src, _, _ = self.objects('Unique', 'Case', 'case')
        self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        self.assertTrue((self.folder / 'review' / src.name / 'topology_report.txt').is_file())

    def test_normalized_collision_with_unselected_mesh_is_rejected(self):
        original = 'Invalid:Name'
        normalized = C.submodule('utils')._safe_name(original)
        self.objects(original, normalized)
        with self.assertRaisesRegex(RuntimeError, 'Output name collision'):
            bpy.ops.propforge.batch()
        self.assertFalse((self.folder / 'review').exists())

    def test_legacy_export_does_not_invoke_batch_preflight(self):
        self.objects('Case', 'case')
        output = self.folder / 'export' / 'Case.fbx'
        with patch.object(self.ops, '_check_output_names', side_effect=AssertionError('batch only')), \
             patch.object(self.ops, '_export_unreal', return_value=output) as exporter:
            self.assertEqual(bpy.ops.propforge.export(), {'FINISHED'})
        exporter.assert_called_once()
