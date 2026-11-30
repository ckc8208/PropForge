"""Registration baseline: import, register, re-register, unregister (fast)."""
import unittest

import bpy

import common


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()

    def tearDown(self):
        self.pr.unregister()

    def test_register_creates_ui_and_props(self):
        self.pr.register()
        self.assertTrue(hasattr(bpy.types, "PROP_REVIEW_PT_panel"))
        for name in self.pr._PROPS:
            self.assertTrue(hasattr(bpy.types.Scene, name), name)
        for op in ("render", "uv_check", "export"):
            self.assertTrue(hasattr(bpy.ops.prop_review, op), op)

    def test_register_is_idempotent(self):
        self.pr.register()
        self.pr.register()  # must not raise or duplicate

    def test_unregister_removes_everything(self):
        self.pr.register()
        self.pr.unregister()
        self.assertFalse(hasattr(bpy.types, "PROP_REVIEW_PT_panel"))
        for name in self.pr._PROPS:
            self.assertFalse(hasattr(bpy.types.Scene, name), name)

    def test_scene_property_defaults(self):
        self.pr.register()
        scene = bpy.context.scene
        self.assertEqual(scene.prop_review_texture_px, 2048)
        self.assertAlmostEqual(scene.prop_review_density_tolerance, 25.0)
