"""Coverage estimates stay accurate for large UV stacks and full tiles."""
import unittest
from unittest.mock import patch

import common_ext as C
from test_ext_15_uv_coverage import brute_coverage, rect


class CoverageScalingTests(unittest.TestCase):
    def setUp(self):
        self.g = C.submodule('uv_geometry')

    def test_twenty_thousand_stacked_triangles_rasterize_once(self):
        triangle = ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
        expected = brute_coverage([triangle], 32)
        original = self.g.math.ceil
        with patch.object(self.g.math, 'ceil', wraps=original) as ceiling:
            result = self.g._tile_coverage((triangle for _ in range(20000)), resolution=32)
        self.assertEqual(result, expected)
        # Count deterministic row-bound calculations, not execution time.
        self.assertLess(ceiling.call_count, 100)

    def test_outside_x_skips_raster_rows_and_preserves_boundary_results(self):
        outside = ((2, -.5), (3, -.5), (2, 1.5))
        edge = ((-.5, 0), (0, 0), (0, 1))
        inside = ((0, 0), (.5, 0), (0, 1))
        triangles = [outside] * 100 + [edge, inside, inside]
        self.assertEqual(self.g._tile_coverage(triangles, 32),
                         brute_coverage([edge, inside], 32))

    def test_full_tile_still_detects_later_numeric_overflow(self):
        triangles = rect(0, 0, 1, 1)
        overflow = ((-1e308, 0), (1e308, 0), (0, 1))
        self.assertIsNone(self.g._tile_coverage(iter(triangles + [overflow])))
        self.assertEqual(self.g._tile_coverage(iter(triangles + triangles)), 1.0)
