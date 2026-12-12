"""UV coverage estimates count the tile union, not summed triangle area."""
import unittest

import bpy
import common_ext as C


def rect(x0, y0, x1, y1):
    return [((x0, y0), (x1, y0), (x1, y1)),
            ((x0, y0), (x1, y1), (x0, y1))]


def reverse_winding(triangle):
    return (triangle[0], triangle[2], triangle[1])


def brute_coverage(triangles, resolution):
    def cross(a, b, p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    hits = 0
    for y in range(resolution):
        for x in range(resolution):
            p = ((x + .5) / resolution, (y + .5) / resolution)
            for tri in triangles:
                values = [cross(tri[i], tri[(i + 1) % 3], p) for i in range(3)]
                if all(v >= 0 for v in values) or all(v <= 0 for v in values):
                    hits += 1
                    break
    return hits / (resolution * resolution)


class UVCoverageTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.geometry = C.submodule('uv_geometry')

    def test_complete_half_overlap_and_clipped_rectangles(self):
        coverage = self.geometry._tile_coverage
        square = rect(0, 0, 1, 1)
        self.assertEqual(coverage(square), 1.0)
        half = rect(0, 0, .5, 1)
        self.assertEqual(coverage(half), .5)
        self.assertEqual(coverage(half * 3), .5)
        self.assertEqual(coverage(rect(-1, 0, .5, 1)), .5)
        self.assertEqual(coverage(rect(1.1, 0, 1.5, 1)), 0.0)

    def test_matches_independent_sample_centers(self):
        triangles = [((-.25, .12), (.83, .2), (.37, 1.3)),
                     ((.16, .27), (.76, .39), (.8, .86)),
                     ((.3, .35), (.24, .72), (.6, .89))]
        self.assertEqual(self.geometry._tile_coverage(triangles, resolution=32),
                         brute_coverage(triangles, 32))

    def test_mirrored_winding_shared_diagonal_counts_samples_once(self):
        coverage = self.geometry._tile_coverage
        square = rect(0, 0, 1, 1)
        mixed = [reverse_winding(square[0]), square[1]]
        for triangles in (mixed, list(reversed(mixed))):
            self.assertEqual(coverage(triangles, resolution=17), 1.0)
            self.assertEqual(coverage(triangles, resolution=256), 1.0)

    def test_mirrored_winding_clipped_matches_reference(self):
        coverage = self.geometry._tile_coverage
        clipped = rect(-.25, .1, .75, 1.1)
        mixed = [clipped[0], reverse_winding(clipped[1])]
        reference = brute_coverage(mixed, 17)
        self.assertGreater(reference, 0.0)
        self.assertLess(reference, 1.0)
        for triangles in (mixed, list(reversed(mixed))):
            self.assertEqual(coverage(triangles, resolution=17), reference)

    def test_degenerate_nonfinite_and_subpixel_geometry(self):
        triangles = [((0, 0), (0, 0), (0, 0)),
                     ((float('nan'), 0), (1, 0), (0, 1))]
        self.assertEqual(self.geometry._tile_coverage(triangles), 0.0)
        self.assertEqual(self.geometry._tile_coverage(rect(0, 0, .0001, .0001)), 0.0)
        self.assertIsNone(self.geometry._tile_coverage(
            [((-1e308, 0), (1e308, 0), (0, 1))]))

    def test_report_missing_and_collapsed_are_distinct(self):
        audit = C.submodule('uv_audit')
        obj = C.make_mesh_object('Plane', [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)])
        missing = audit._audit_uv(obj, bpy.context.scene, 1024, 25)
        self.assertIsNone(missing['tile_coverage'])
        _, legacy = audit._format_uv_report(obj, missing, 1024, 25)
        self.assertNotIn('tile coverage', legacy)
        layer = obj.data.uv_layers.new(name='UVMap')
        for loop in obj.data.polygons[0].loop_indices:
            layer.uv[loop].vector = (.5, .5)
        collapsed = audit._audit_uv(obj, bpy.context.scene, 1024, 25)
        self.assertEqual(collapsed['tile_coverage'], 0.0)
        _, report = audit._format_uv_report(obj, collapsed, 1024, 25, include_metrics=True)
        self.assertIn('Estimated 0-1 tile coverage: 0.00%', report)
        self.assertIn('Sampling may miss or overestimate', report)
