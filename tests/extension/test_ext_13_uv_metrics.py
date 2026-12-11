"""Regression coverage for explicit UV area and density sample reporting."""
import unittest

import bpy
import common_ext as C


class UVMetricsTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.audit = C.submodule('uv_audit')
        self.obj = C.make_mesh_object('Plane', [(0, 0, 0), (2, 0, 0),
                                               (2, 2, 0), (0, 2, 0)],
                                      [(0, 1, 2, 3)])

    def test_square_uv_and_world_area(self):
        layer = self.obj.data.uv_layers.new(name='UVMap')
        for loop, uv in zip(self.obj.data.polygons[0].loop_indices,
                            [(0, 0), (1, 0), (1, 1), (0, 1)]):
            layer.uv[loop].vector = uv
        result = self.audit._audit_uv(self.obj, bpy.context.scene, 1024, 25)
        self.assertAlmostEqual(result['uv_area_sum'], 1.0)
        self.assertAlmostEqual(result['density_world_area'], 4.0)
        self.assertAlmostEqual(result['density']['median'], 512.0)
        _, report = self.audit._format_uv_report(self.obj, result, 1024, 25, include_metrics=True)
        self.assertIn('Summed UV triangle area: 1 ', report)
        self.assertIn('not unique coverage', report)
        self.assertIn('Advisories: overlaps', report)

    def test_missing_uv_is_not_reported_as_zero_coverage(self):
        result = self.audit._audit_uv(self.obj, bpy.context.scene, 1024, 25)
        _, report = self.audit._format_uv_report(self.obj, result, 1024, 25, include_metrics=True)
        self.assertIn('UV area: N/A (UV0 missing)', report)
        self.assertIsNone(result['density'])

    def test_collapsed_uv_has_no_density_samples(self):
        layer = self.obj.data.uv_layers.new(name='UVMap')
        for loop in self.obj.data.polygons[0].loop_indices:
            layer.uv[loop].vector = (0.5, 0.5)
        result = self.audit._audit_uv(self.obj, bpy.context.scene, 1024, 25)
        self.assertEqual(result['uv_area_sum'], 0)
        self.assertEqual(result['density_world_area'], 0)
        self.assertEqual(result['categories']['Collapsed UV faces / triangles'], {0})

