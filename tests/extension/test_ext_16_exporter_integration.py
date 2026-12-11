"""Real bundled FBX exporter state in this isolated factory-startup process."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import addon_utils
import bpy
import common_ext as C


class ExporterStateIntegrationTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.export = C.submodule('export')
        self.was_default, self.was_loaded = addon_utils.check('io_scene_fbx')
        if self.was_loaded:
            addon_utils.disable('io_scene_fbx', default_set=False)
        self.addCleanup(self.restore_exporter)
        self.assertFalse(addon_utils.check('io_scene_fbx')[1])
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(self.temp.name) / 'fixture.blend'))
        self.obj = C.add_cube('ExporterState')

    def restore_exporter(self):
        loaded = addon_utils.check('io_scene_fbx')[1]
        if self.was_loaded and not loaded:
            addon_utils.enable('io_scene_fbx', default_set=False, persistent=False)
        elif loaded and not self.was_loaded:
            addon_utils.disable('io_scene_fbx', default_set=False)

    def test_real_export_restores_previously_unloaded_exporter(self):
        output = self.export._export_asset(bpy.context, self.obj, 'UNREAL')
        self.assertTrue(output.is_file())
        self.assertGreater(output.stat().st_size, 0)
        self.assertEqual(addon_utils.check('io_scene_fbx'), (self.was_default, False))

    def test_snapshot_failure_restores_previously_unloaded_exporter(self):
        with patch.object(self.export, '_snapshot', side_effect=RuntimeError('injected failure')):
            with self.assertRaisesRegex(RuntimeError, 'injected failure'):
                self.export._export_asset(bpy.context, self.obj, 'UNREAL')
        self.assertEqual(addon_utils.check('io_scene_fbx'), (self.was_default, False))
