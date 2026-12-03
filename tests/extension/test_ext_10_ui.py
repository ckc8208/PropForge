"""Sidebar registration and actual draw paths against Blender RNA references."""
from types import SimpleNamespace
import unittest

import bpy

import common_ext as C

SECTIONS = ("PROPFORGE_PT_render", "PROPFORGE_PT_topology", "PROPFORGE_PT_uv",
            "PROPFORGE_PT_export", "PROPFORGE_PT_batch")


class SidebarTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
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

    def test_operator_polls_tolerate_context_without_a_view_layer(self):
        for cls in C.submodule('operators').CLASSES:
            for context in (SimpleNamespace(), SimpleNamespace(mode='OBJECT')):
                self.assertFalse(cls.poll(context), cls.bl_idname)

    def test_ui_references_only_existing_properties_and_operators(self):
        # Execute draw() so dynamically assembled property names are checked
        # too. A regex cannot distinguish a prefix from a complete property.
        props, operators, labels = set(), set(), []
        icons = bpy.types.UILayout.bl_rna.functions['label'].parameters['icon'].enum_items
        case = self

        class Layout:
            scale_y = 1.0

            def column(self, **kwargs):
                return self

            def row(self, **kwargs):
                return self

            def box(self):
                return self

            def prop(self, data, name, **kwargs):
                case.assertIn(name, data.bl_rna.properties)
                getattr(data, name)
                props.add(name)

            def operator(self, name, **kwargs):
                namespace, key = name.split('.')
                getattr(getattr(bpy.ops, namespace), key).get_rna_type()
                case.assertIn(kwargs.get('icon', 'NONE'), icons)
                operators.add(name)

            def label(self, text, icon='NONE'):
                case.assertIn(icon, icons)
                labels.append(text)

        scene = bpy.context.scene
        scene.propforge_last_action = 'Full report: Text Editor > PropForge Batch'
        scene.propforge_last_topology = 'Cube\nTopology: PASS\nNo issues found.'
        scene.propforge_last_uv = 'Overlapping faces: 0'
        scene.propforge_last_uv_object = 'Cube'
        scene.propforge_last_batch = '1/1 objects passed.'
        for width in (180, 360):
            context = SimpleNamespace(scene=scene, active_object=None,
                                      selected_objects=[], region=SimpleNamespace(width=width))
            for cls in C.submodule('ui').CLASSES:
                cls.draw(SimpleNamespace(layout=Layout()), context)
        self.assertGreater(len(props), 8)
        self.assertTrue({'propforge_batch_' + k for k in ('topology', 'uv', 'render', 'export')} <= props)
        self.assertEqual(operators, {'propforge.render', 'propforge.uv_check',
                                    'propforge.topology_check', 'propforge.export_preset',
                                    'propforge.batch'})
        self.assertIn('Topology: PASS', labels)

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
