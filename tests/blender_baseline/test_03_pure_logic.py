"""Pure-Python helper logic of the prototype (fast, no scene needed)."""
import unittest

import common


class SafeNameTests(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()

    def test_plain_name_unchanged(self):
        self.assertEqual(self.pr._safe_name("Crate_01"), "Crate_01")

    def test_invalid_chars_replaced_with_hash_suffix(self):
        out = self.pr._safe_name("a:b/c")
        self.assertNotRegex(out, r'[<>:"/\\|?*]')
        self.assertNotEqual(out, "a_b_c")  # hash suffix prevents collisions

    def test_distinct_invalid_names_do_not_collide(self):
        self.assertNotEqual(self.pr._safe_name("a:b"), self.pr._safe_name("a/b"))

    def test_reserved_windows_name(self):
        self.assertTrue(self.pr._safe_name("CON").startswith("Prop_"))


class UVGeometryTests(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()

    def test_triangle_area(self):
        self.assertAlmostEqual(self.pr._triangle_area(((0, 0), (1, 0), (0, 1))), 0.5)

    def test_identical_triangles_overlap_fully(self):
        t = ((0, 0), (1, 0), (0, 1))
        self.assertAlmostEqual(self.pr._intersection_area(t, t), 0.5)

    def test_disjoint_triangles_do_not_overlap(self):
        a = ((0, 0), (1, 0), (0, 1))
        b = ((2, 2), (3, 2), (2, 3))
        self.assertEqual(self.pr._intersection_area(a, b), 0.0)

    def test_edge_contact_is_not_overlap(self):
        a = ((0, 0), (1, 0), (0, 1))
        b = ((1, 0), (1, 1), (0, 1))  # shares the hypotenuse
        self.assertLess(self.pr._intersection_area(a, b), 1e-12)

    def test_overlapping_faces_flags_both(self):
        def tri(face, pts):
            return dict(face=face, uv=pts, area=self.pr._triangle_area(pts),
                        box=self.pr._bounds(pts))
        tris = [tri(0, ((0, 0), (1, 0), (0, 1))),
                tri(1, ((0, 0), (1, 0), (0, 1))),
                tri(2, ((5, 5), (6, 5), (5, 6)))]
        self.assertEqual(self.pr._overlapping_faces(tris), {0, 1})

    def test_uv_islands_split_when_uv_endpoints_differ(self):
        # Two faces sharing mesh edge 0; UV endpoints match -> one island.
        joined = [(0, 0, (0, 0), (1, 0)), (1, 0, (0, 0), (1, 0))]
        self.assertEqual(len(self.pr._uv_islands(joined, 2)), 1)
        split = [(0, 0, (0, 0), (1, 0)), (1, 0, (5, 5), (6, 5))]
        self.assertEqual(len(self.pr._uv_islands(split, 2)), 2)


class DensityTests(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()

    def test_empty(self):
        self.assertEqual(self.pr._density_stats([], 2048, 25.0), (None, set()))

    def test_uniform_density_has_no_outliers(self):
        samples = [(i, 0.01, 1.0) for i in range(4)]
        stats, bad = self.pr._density_stats(samples, 2048, 25.0)
        self.assertEqual(bad, set())
        self.assertAlmostEqual(stats["ratio"], 1.0)

    def test_outlier_flagged(self):
        samples = [(0, 0.01, 1.0), (1, 0.01, 1.0), (2, 0.01, 1.0), (3, 0.09, 1.0)]
        _stats, bad = self.pr._density_stats(samples, 2048, 25.0)
        self.assertEqual(bad, {3})
