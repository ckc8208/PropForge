"""UV audit on real Blender meshes (fast)."""
import unittest

import bpy

import common


class UVAuditTests(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()
        common.fresh_scene()
        self.obj = common.add_cube()

    def audit(self):
        return self.pr._audit_uv(self.obj, bpy.context.scene, 2048, 25.0)

    def test_default_cube_has_uv0_and_valid_data(self):
        r = self.audit()
        self.assertFalse(r["missing"])
        self.assertEqual(r["face_count"], 6)
        cats = r["categories"]
        self.assertEqual(cats["Invalid UV coordinates"], set())
        self.assertEqual(cats["Invalid geometry coordinates"], set())
        self.assertEqual(cats["Degenerate geometry faces / triangles"], set())
        self.assertEqual(cats["Collapsed UV faces / triangles"], set())

    def test_default_cube_has_no_overlap_or_out_of_bounds(self):
        cats = self.audit()["categories"]
        self.assertEqual(cats["Overlapping UV faces"], set())
        self.assertEqual(cats["Faces in islands outside 0-1"], set())

    def test_missing_uv_is_reported(self):
        mesh = self.obj.data
        while mesh.uv_layers:
            mesh.uv_layers.remove(mesh.uv_layers[0])
        r = self.audit()
        self.assertTrue(r["missing"])
        self.assertEqual(r["categories"]["Missing UV0"], set(range(6)))

    def test_stacked_uvs_flag_overlap(self):
        layer = self.obj.data.uv_layers[0]
        for item in layer.uv:
            item.vector = (0.25, 0.25)  # collapse everything to a point first
        quad = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for poly in self.obj.data.polygons:
            for corner, li in enumerate(poly.loop_indices):
                layer.uv[li].vector = quad[corner]
        r = self.audit()
        self.assertEqual(r["categories"]["Overlapping UV faces"], set(range(6)))

    def test_uvs_outside_range_flagged(self):
        layer = self.obj.data.uv_layers[0]
        for item in layer.uv:
            u, v = item.vector
            item.vector = (u + 3.0, v)
        r = self.audit()
        self.assertEqual(r["categories"]["Faces in islands outside 0-1"], set(range(6)))

    def test_collapsed_uvs_flagged(self):
        for item in self.obj.data.uv_layers[0].uv:
            item.vector = (0.5, 0.5)
        r = self.audit()
        self.assertEqual(r["categories"]["Collapsed UV faces / triangles"], set(range(6)))

    def test_uv_check_operator_selects_faces_and_writes_report(self):
        for item in self.obj.data.uv_layers[0].uv:
            item.vector = (0.5, 0.5)
        self.pr.register()
        try:
            folder = common.save_blend("uv_check")
            bpy.context.view_layer.objects.active = self.obj
            self.obj.select_set(True)
            self.assertEqual(bpy.ops.prop_review.uv_check(), {"FINISHED"})
            self.assertTrue((folder / "review" / "TestCube" / "uv_report.txt").is_file())
        finally:
            self.pr.unregister()
