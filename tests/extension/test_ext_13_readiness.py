"""Evaluated mesh readiness and budget regression tests."""
import unittest

import bpy
import common_ext as C


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        C.load_package()
        C.fresh_scene()

    def test_quad_triangle_budget_and_disabled_budget(self):
        obj = C.add_cube()
        topology = C.submodule('topology')
        before = [tuple(v.co) for v in obj.data.vertices]
        limited = topology._check_topology(bpy.context, obj, triangle_budget=11)
        self.assertEqual(limited['result']['triangle_count'], 12)
        self.assertTrue(limited['passed'])
        self.assertIn('Triangle budget exceeded', limited['report'])
        self.assertIn('12 / 11', limited['report'])
        self.assertNotIn('Triangle budget exceeded',
                         topology._check_topology(bpy.context, obj, triangle_budget=12)['report'])
        self.assertNotIn('Triangle budget exceeded',
                         topology._check_topology(bpy.context, obj)['report'])
        self.assertEqual(before, [tuple(v.co) for v in obj.data.vertices])

    def test_transform_and_dimensions_are_reported_without_modifying_source(self):
        obj = C.add_cube(size=2)
        obj.scale = (-2, 1, 1)
        bpy.context.view_layer.update()
        outcome = C.submodule('topology')._check_topology(bpy.context, obj)
        self.assertTrue(outcome['passed'])
        self.assertIn('World scale is not unit', outcome['report'])
        self.assertIn('Mirrored world transform', outcome['report'])
        self.assertIn('Evaluated world-axis bounds (m): 4 x 2 x 2', outcome['report'])
        self.assertEqual(tuple(obj.scale), (-2, 1, 1))

    def test_evaluated_modifier_drives_actual_triangle_count(self):
        obj = C.add_cube()
        modifier = obj.modifiers.new('Triangulate', 'TRIANGULATE')
        outcome = C.submodule('topology')._check_topology(bpy.context, obj, triangle_budget=11)
        self.assertEqual(outcome['result']['triangle_count'], 12)
        self.assertEqual(len(obj.data.polygons), 6)
        self.assertEqual(obj.modifiers[0], modifier)
        self.assertIn('Triangle budget exceeded', outcome['report'])

    def test_operator_uses_configured_budget(self):
        pkg = C.load_package()
        pkg.register()
        try:
            C.add_cube()
            bpy.context.scene.propforge_topology_triangle_budget = 11
            self.assertEqual(bpy.ops.propforge.topology_check(), {'FINISHED'})
            self.assertIn('Triangle budget exceeded', bpy.context.scene.propforge_last_topology)
            report = bpy.data.texts['Topology Review - TestCube'].as_string()
            self.assertIn('Triangulated faces: 12', report)
        finally:
            pkg.unregister()
