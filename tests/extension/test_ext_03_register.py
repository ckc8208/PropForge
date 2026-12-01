"""Extension registration, branding and coexistence with the prototype (fast)."""
import unittest

import bpy

import common_ext as C


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()

    def tearDown(self):
        self.pkg.unregister()

    def test_register_creates_ui_ops_and_props(self):
        self.pkg.register()
        self.assertTrue(hasattr(bpy.types, "PROPFORGE_PT_panel"))
        for op in ("render", "uv_check", "export"):
            self.assertTrue(hasattr(bpy.ops.propforge, op), op)
        for name in C.submodule("properties").PROPS:
            self.assertTrue(hasattr(bpy.types.Scene, name), name)

    def test_sidebar_branding(self):
        self.pkg.register()
        panel = bpy.types.PROPFORGE_PT_panel
        self.assertEqual(panel.bl_label, "PropForge")
        self.assertEqual(panel.bl_category, "PropForge")
        self.assertEqual((panel.bl_space_type, panel.bl_region_type), ("VIEW_3D", "UI"))

    def test_operator_idnames_and_labels_preserved(self):
        ops = C.submodule("operators")
        got = {c.bl_idname: c.bl_label for c in ops.CLASSES}
        # The three v0.1.0 operators keep id and label; v0.2.0 adds three more.
        v01 = {"propforge.render": "Review Renders",
               "propforge.uv_check": "UV Check",
               "propforge.export": "Export to Unreal"}
        self.assertEqual({k: got.get(k) for k in v01}, v01)
        self.assertEqual(set(got) - set(v01), {"propforge.topology_check",
                                               "propforge.export_preset", "propforge.batch"})

    def test_register_is_idempotent(self):
        self.pkg.register()
        self.pkg.register()  # must not raise or duplicate
        self.assertTrue(hasattr(bpy.types, "PROPFORGE_PT_panel"))

    def test_unregister_removes_everything(self):
        self.pkg.register()
        self.pkg.unregister()
        self.assertFalse(hasattr(bpy.types, "PROPFORGE_PT_panel"))
        for name in C.submodule("properties").PROPS:
            self.assertFalse(hasattr(bpy.types.Scene, name), name)

    def test_unregister_without_register_is_safe(self):
        self.pkg.unregister()

    def test_scene_property_defaults_and_limits(self):
        self.pkg.register()
        scene = bpy.context.scene
        self.assertEqual(scene.propforge_texture_px, 2048)
        self.assertAlmostEqual(scene.propforge_density_tolerance, 25.0)
        self.assertEqual(scene.propforge_last_uv, "")
        self.assertEqual(scene.propforge_last_action, "")
        scene.propforge_texture_px = 1
        self.assertEqual(scene.propforge_texture_px, 16)  # min clamp preserved
        scene.propforge_density_tolerance = 500.0
        self.assertAlmostEqual(scene.propforge_density_tolerance, 99.0)

    def test_coexists_with_original_prototype(self):
        proto = C.load_prototype()
        self.pkg.register()
        proto.register()
        try:
            self.assertTrue(hasattr(bpy.types, "PROPFORGE_PT_panel"))
            self.assertTrue(hasattr(bpy.types, "PROP_REVIEW_PT_panel"))
            self.assertTrue(hasattr(bpy.ops.propforge, "export"))
            self.assertTrue(hasattr(bpy.ops.prop_review, "export"))
        finally:
            proto.unregister()
        self.assertTrue(hasattr(bpy.types, "PROPFORGE_PT_panel"))  # prototype teardown leaves us intact

    def test_operators_poll_false_without_mesh(self):
        self.pkg.register()
        C.fresh_scene()
        self.pkg.register()
        self.assertFalse(bpy.ops.propforge.render.poll())
        self.assertFalse(bpy.ops.propforge.uv_check.poll())
        self.assertFalse(bpy.ops.propforge.export.poll())
        C.add_cube()
        self.assertTrue(bpy.ops.propforge.uv_check.poll())


if __name__ == "__main__":
    unittest.main()
