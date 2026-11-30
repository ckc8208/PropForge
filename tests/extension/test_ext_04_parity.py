"""Behaviour parity: the modular package must match the original prototype (fast)."""
import random
import unittest

import bpy

import common_ext as C


class PureLogicParity(unittest.TestCase):
    def setUp(self):
        self.proto = C.load_prototype()
        self.geo = C.submodule("uv_geometry")
        self.utils = C.submodule("utils")
        self.render = C.submodule("render")
        self.const = C.submodule("constants")

    def test_constants_match(self):
        for name in ("RENDER_SIZE", "RENDER_SAMPLES", "REVIEW_LIGHT_POWER_SCALE",
                     "WHITE_CLIP_LIMIT_PERCENT", "UV_EPS", "UV_AREA_EPS",
                     "OVERLAP_REL_EPS", "VIEW_DIRECTIONS"):
            self.assertEqual(getattr(self.const, name), getattr(self.proto, name), name)

    def test_safe_name_matches(self):
        for name in ("Crate", "a/b:c", "CON", "nul.txt", "  .x. ", "", "x" * 150, "Ünï", "COM3"):
            self.assertEqual(self.utils._safe_name(name), self.proto._safe_name(name), repr(name))

    def test_triangle_and_intersection_math_matches(self):
        rng = random.Random(1234)
        def tri():
            return tuple((rng.random(), rng.random()) for _ in range(3))
        for _ in range(300):
            a, b = tri(), tri()
            self.assertEqual(self.geo._intersection_area(a, b), self.proto._intersection_area(a, b))
            self.assertEqual(self.geo._triangle_area(a), self.proto._triangle_area(a))
            self.assertEqual(self.geo._bounds(a), self.proto._bounds(a))

    def test_overlap_detection_matches(self):
        rng = random.Random(99)
        def items(n):
            out = []
            for face in range(n):
                p = tuple((rng.random(), rng.random()) for _ in range(3))
                area = self.proto._triangle_area(p)
                if area > 1e-14:
                    out.append(dict(face=face, uv=p, area=area, box=self.proto._bounds(p)))
            return out
        tris = items(60)
        self.assertEqual(self.geo._overlapping_faces(tris), self.proto._overlapping_faces(tris))
        self.assertTrue(self.geo._overlapping_faces(tris))  # sanity: test is not vacuous

    def test_density_stats_match(self):
        rng = random.Random(7)
        samples = [(i, rng.uniform(1e-4, 1e-2), rng.uniform(0.01, 4.0)) for i in range(40)]
        self.assertEqual(self.geo._density_stats(samples, 2048, 25.0),
                         self.proto._density_stats(samples, 2048, 25.0))
        self.assertEqual(self.geo._density_stats([], 2048, 25.0), (None, set()))

    def test_uv_islands_match(self):
        edges = [(0, 10, (0, 0), (1, 0)), (1, 10, (0, 0), (1, 0)),
                 (1, 11, (1, 0), (1, 1)), (2, 11, (5, 5), (6, 6)), (3, 12, (0, 0), (0, 1))]
        self.assertEqual(self.geo._uv_islands(edges, 4), self.proto._uv_islands(edges, 4))

    def test_clipping_helpers_match(self):
        pixels = [1.0, 1.0, 1.0, 1.0, 0.2, 0.2, 0.2, 1.0, 1.0, 1.0, 1.0, 1.0]
        coverage = bytearray([1, 1, 0])
        a = self.render._white_clipping_stats("v.png", pixels, coverage)
        b = self.proto._white_clipping_stats("v.png", pixels, coverage)
        self.assertEqual(a, b)
        self.assertEqual(self.render._clipping_line(a), self.proto._clipping_line(b))
        self.assertEqual(self.render._clipping_summary([a]), self.proto._clipping_summary([b]))

    def test_review_info_differs_only_in_branding_header(self):
        info = dict(dimensions_cm=(1.0, 2.0, 3.0), triangles=12, materials=1, material_slots=1)
        clip = [dict(filename="01_front.png", object_pixels=10, white_pixels=0,
                     percent=0.0, passed=True)]
        new = self.render._format_review_info("Obj", info, clip).splitlines()
        old = self.proto._format_review_info("Obj", info, clip).splitlines()
        self.assertEqual(new[0], "PROPFORGE REVIEW")
        self.assertEqual(old[0], "PROP REVIEW")
        self.assertEqual(new[1:], old[1:])


class UVAuditParity(unittest.TestCase):
    def setUp(self):
        self.proto = C.load_prototype()
        self.audit = C.submodule("uv_audit")
        C.fresh_scene()
        self.obj = C.add_cube()

    def compare(self):
        scene = bpy.context.scene
        a = self.audit._audit_uv(self.obj, scene, 2048, 25.0)
        b = self.proto._audit_uv(self.obj, scene, 2048, 25.0)
        self.assertEqual(a["categories"], b["categories"])
        self.assertEqual(a["selected"], b["selected"])
        self.assertEqual(a["density"], b["density"])
        self.assertEqual(a["islands"], b["islands"])
        return a

    def test_default_cube(self):
        self.compare()

    def test_missing_uv(self):
        while self.obj.data.uv_layers:
            self.obj.data.uv_layers.remove(self.obj.data.uv_layers[0])
        self.assertTrue(self.compare()["missing"])

    def test_outside_and_collapsed(self):
        layer = self.obj.data.uv_layers[0]
        polys = self.obj.data.polygons
        for li in polys[0].loop_indices:
            u, v = layer.uv[li].vector
            layer.uv[li].vector = (u + 3.0, v)
        for li in polys[1].loop_indices:
            layer.uv[li].vector = (0.5, 0.5)
        result = self.compare()
        self.assertTrue(result["selected"])

    def test_stacked_overlap(self):
        layer = self.obj.data.uv_layers[0]
        quad = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for poly in self.obj.data.polygons:
            for corner, li in enumerate(poly.loop_indices):
                layer.uv[li].vector = quad[corner]
        self.assertEqual(self.compare()["categories"]["Overlapping UV faces"], set(range(6)))

    def test_report_text_parity_apart_from_header(self):
        scene = bpy.context.scene
        result = self.audit._audit_uv(self.obj, scene, 2048, 25.0)
        new_summary, new_report = self.audit._format_uv_report(self.obj, result, 2048, 25.0)
        old_summary, old_report = self.proto._format_uv_report(self.obj, result, 2048, 25.0)
        self.assertEqual(new_summary, old_summary)
        new_lines, old_lines = new_report.splitlines(), old_report.splitlines()
        self.assertEqual(new_lines[0], "PROPFORGE -- UV CHANNEL 0")
        self.assertEqual(old_lines[0], "PROP REVIEW -- UV CHANNEL 0")
        self.assertEqual(new_lines[1:], old_lines[1:])


class ExportMathParity(unittest.TestCase):
    def test_transform_mesh_matches(self):
        from mathutils import Matrix
        proto, export = C.load_prototype(), C.submodule("export")
        matrix = Matrix.Scale(2.0, 4) @ Matrix.Rotation(0.7, 4, 'Z') @ Matrix.Translation((1, 2, 3))
        coords = []
        for module in (export, proto):
            mesh = bpy.data.meshes.new("m_" + module.__name__.split(".")[-1])
            mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
            module._transform_mesh(mesh, matrix)
            coords.append([tuple(round(c, 6) for c in v.co) for v in mesh.vertices])
        self.assertEqual(coords[0], coords[1])


if __name__ == "__main__":
    unittest.main()
