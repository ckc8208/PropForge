"""Invalid exports must fail before making their output directory."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import bpy
import common_ext as C


class ExportPreflightTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.temp = tempfile.TemporaryDirectory(dir=str(C.OUTPUT))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        bpy.ops.wm.save_as_mainfile(filepath=str(self.root / 'scene.blend'))
        self.obj = C.add_cube()
        self.export = C.submodule('export')

    def test_singular_transform_creates_no_export_directory(self):
        self.obj.scale = (0, 1, 1)
        bpy.context.view_layer.update()
        for preset in ('UNREAL', 'UNITY', 'GODOT'):
            with self.subTest(preset=preset):
                with self.assertRaisesRegex(RuntimeError, 'zero/near-zero scale'):
                    self.export._export_asset(bpy.context, self.obj, preset)
                self.assertFalse((self.root / 'export').exists())

    def test_missing_exporter_options_create_no_output_directory(self):
        class IncompleteExporter:
            def get_rna_type(self):
                return SimpleNamespace(properties={})

        with patch.object(self.export, '_exporter_operator', return_value=IncompleteExporter()):
            for preset in ('UNREAL', 'UNITY', 'GODOT'):
                with self.subTest(preset=preset):
                    with self.assertRaisesRegex(RuntimeError, 'lacks required settings'):
                        self.export._export_asset(bpy.context, self.obj, preset)
                    self.assertFalse((self.root / 'export').exists())
