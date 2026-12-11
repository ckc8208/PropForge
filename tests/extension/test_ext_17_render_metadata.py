"""Review reports identify the frame used to evaluate the source mesh."""
import os
import tempfile
import unittest
from pathlib import Path

import bpy
import common_ext as C


class RenderMetadataTests(unittest.TestCase):
    def test_frame_metadata_is_optional_and_preserves_prototype_parity(self):
        render, prototype = C.submodule('render'), C.load_prototype()
        asset = dict(dimensions_cm=(1.0, 2.0, 3.0), triangles=12, materials=1, material_slots=1)
        clipping = [dict(filename='01_front.png', object_pixels=10, white_pixels=0,
                         percent=0.0, passed=True)]
        legacy = render._format_review_info('Cube', asset, clipping).splitlines()
        original = prototype._format_review_info('Cube', asset, clipping).splitlines()
        self.assertEqual(legacy[1:], original[1:])
        self.assertNotIn('SOURCE SNAPSHOT', legacy)
        extended = render._format_review_info('Cube', asset, clipping, source_frame=(-3, 0.25))
        self.assertIn('SOURCE SNAPSHOT\nSource frame: -3 | Subframe: 0.25', extended)

    @unittest.skipIf(any(os.environ.get(name, '').strip().lower() in {'1', 'true', 'yes', 'on'}
                         for name in ('PROPFORGE_SKIP_RENDER', 'PROPFORGE_SKIP_SLOW')),
                     'render tests skipped')
    def test_render_records_frame_and_restores_original_scene_and_selection(self):
        C.fresh_scene()
        obj = C.add_cube('FrameProbe')
        scene, layer = bpy.context.scene, bpy.context.view_layer
        scene.frame_set(7, subframe=0.25)
        with tempfile.TemporaryDirectory() as folder:
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(folder) / 'fixture.blend'))
            settings = C.submodule('settings').RenderSettings('CPU', 64, 1)
            output, _ = C.submodule('render')._review_renders(bpy.context, obj, settings)
            report = (output / 'info.txt').read_text(encoding='utf-8')
        self.assertIn('Source frame: 7 | Subframe: 0.25', report)
        self.assertIs(bpy.context.scene, scene)
        self.assertEqual(bpy.context.view_layer, layer)
        self.assertEqual((scene.frame_current, scene.frame_subframe), (7, 0.25))
        self.assertIs(bpy.context.active_object, obj)
        self.assertTrue(obj.select_get())
