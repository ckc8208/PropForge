"""Batch preflight protects the shared summary path from object output."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bpy
import common_ext as C


class ReservedBatchPathTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.pkg.register()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / 'fixture.blend'))
        self.obj = C.add_cube('batch_summary.txt')
        self.scene = bpy.context.scene
        self.scene.propforge_batch_uv = False

    def tearDown(self):
        self.pkg.unregister()

    def test_new_summary_path_is_rejected_before_work(self):
        self.obj.name = 'BATCH_SUMMARY.TXT'
        with self.assertRaisesRegex(RuntimeError, 'conflicts with the batch summary'):
            bpy.ops.propforge.batch()
        self.assertFalse((self.folder / 'review').exists())
        self.assertIs(bpy.context.view_layer.objects.active, self.obj)
        self.assertTrue(self.obj.select_get())

    def test_existing_summary_is_preserved(self):
        review = self.folder / 'review'
        review.mkdir()
        summary = review / 'batch_summary.txt'
        summary.write_text('prior batch summary', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'conflicts with the batch summary'):
            bpy.ops.propforge.batch()
        self.assertEqual(summary.read_text(encoding='utf-8'), 'prior batch summary')

    def test_export_only_does_not_use_object_review_directory(self):
        self.scene.propforge_batch_topology = False
        self.scene.propforge_batch_export = True
        ops = C.submodule('operators')
        with patch.object(ops, '_batch_step', return_value=(True, 'exported')):
            self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        summary = (self.folder / 'review' / 'batch_summary.txt').read_text(encoding='utf-8')
        self.assertIn('PASS batch_summary.txt', summary)
