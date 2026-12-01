"""v0.2.0: sidebar structure. Panels cannot be drawn headlessly, so this checks
registration, hierarchy and that everything the UI references actually exists."""
import re
import unittest

import bpy

import common_ext as C

SECTIONS = ("PROPFORGE_PT_render", "PROPFORGE_PT_topology", "PROPFORGE_PT_uv",
            "PROPFORGE_PT_export", "PROPFORGE_PT_batch")


class SidebarTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def test_all_panels_registered_under_one_category(self):
        for name in ("PROPFORGE_PT_panel",) + SECTIONS:
            panel = getattr(bpy.types, name)
            self.assertEqual(panel.bl_category, "PropForge", name)
            self.assertEqual((panel.bl_space_type, panel.bl_region_type), ("VIEW_3D", "UI"), name)

    def test_sections_are_children_of_the_main_panel(self):
        for name in SECTIONS:
            self.assertEqual(getattr(bpy.types, name).bl_parent_id, "PROPFORGE_PT_panel", name)

    def test_section_ids_match_class_names_and_are_unique(self):
        ui = C.submodule("ui")
        ids = [cls.bl_idname for cls in ui.CLASSES]
        self.assertEqual(len(ids), len(set(ids)))
        for cls in ui.CLASSES:
            self.assertEqual(cls.bl_idname, cls.__name__)

    def test_batch_section_starts_collapsed(self):
        self.assertIn("DEFAULT_CLOSED", bpy.types.PROPFORGE_PT_batch.bl_options)

    def test_ui_references_only_existing_properties_and_operators(self):
        source = (C.PACKAGE_DIR / "ui.py").read_text(encoding="utf-8")
        props = set(re.findall(r"'(propforge_[a-z_]+)'", source))
        props |= {"propforge_batch_" + k for k in ("topology", "uv", "render", "export")}  # built in a loop
        self.assertGreater(len(props), 8)
        for prop in props:
            self.assertTrue(hasattr(bpy.types.Scene, prop), prop)
        for op in set(re.findall(r"operator\('propforge\.([a-z_]+)'", source)):
            self.assertTrue(hasattr(bpy.ops.propforge, op), op)
        self.assertGreaterEqual(len(re.findall(r"operator\('propforge\.", source)), 5)

    def test_unregister_removes_every_panel(self):
        self.pkg.unregister()
        for name in ("PROPFORGE_PT_panel",) + SECTIONS:
            self.assertFalse(hasattr(bpy.types, name), name)

    def test_reregister_after_unregister(self):
        self.pkg.unregister()
        self.pkg.register()
        for name in ("PROPFORGE_PT_panel",) + SECTIONS:
            self.assertTrue(hasattr(bpy.types, name), name)


if __name__ == "__main__":
    unittest.main()
