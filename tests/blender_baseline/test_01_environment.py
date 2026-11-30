"""Environment + integrity checks (fast)."""
import unittest

import bpy

import common


class EnvironmentTests(unittest.TestCase):
    def test_blender_version_matches_target(self):
        if common.env_flag("PROPFORGE_ALLOW_OTHER_VERSION"):
            self.skipTest("PROPFORGE_ALLOW_OTHER_VERSION set")
        self.assertEqual(bpy.app.version[:2], common.TARGET_VERSION,
                         f"Target is Blender {common.TARGET_VERSION}, running {bpy.app.version_string}")

    def test_prototype_file_is_unchanged(self):
        expected = (common.REPO / "tests" / "baseline_original.sha256").read_text().split()[0]
        self.assertEqual(common.sha256(common.PROTOTYPE), expected.upper(),
                         "blender_prop_review_updated.py must stay byte-identical to the original")

    def test_cycles_available(self):
        scene = bpy.data.scenes[0] if bpy.data.scenes else bpy.data.scenes.new("s")
        scene.render.engine = "CYCLES"
        self.assertEqual(scene.render.engine, "CYCLES")

    def test_agx_available(self):
        scene = bpy.data.scenes[0] if bpy.data.scenes else bpy.data.scenes.new("s")
        scene.view_settings.view_transform = "AgX"
        self.assertEqual(scene.view_settings.view_transform, "AgX")

    def test_fbx_exporter_present(self):
        try:
            bpy.ops.export_scene.fbx.get_rna_type()
        except Exception:
            import addon_utils
            addon_utils.enable("io_scene_fbx", default_set=False, persistent=False)
            bpy.ops.export_scene.fbx.get_rna_type()
