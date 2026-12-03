"""v0.2.0: mesh topology validation (pure analysis + operator)."""
import unittest

import bpy

import common_ext as C

# Closed tetrahedron, consistently wound (outward normals).
TET_V = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
TET_F = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]


make_object = C.make_mesh_object


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.t = C.submodule("topology_geometry")

    def run_analysis(self, verts, faces, edges=None, **kw):
        return self.t.analyze_topology(verts, faces, edges, **kw)

    def test_closed_tetra_is_clean(self):
        r = self.run_analysis(TET_V, TET_F)
        for key, _, _ in self.t.CHECKS:
            self.assertEqual(len(r[key]), 0, key)
        self.assertEqual((r["triangles"], r["quads"], r["face_count"], r["edge_count"]), (4, 0, 4, 6))
        passed, findings = self.t.evaluate(r)
        self.assertTrue(passed)
        self.assertEqual(findings, [])

    def test_flipped_face_is_inconsistent_winding(self):
        faces = [(0, 1, 2)] + TET_F[1:]  # first face reversed
        r = self.run_analysis(TET_V, faces)
        self.assertIn(0, r["inconsistent_winding_faces"])
        passed, findings = self.t.evaluate(r)
        self.assertFalse(passed)
        self.assertIn(("ERROR", "Faces with inconsistent winding"), [(s, l) for s, l, _ in findings])

    def test_single_triangle_is_open(self):
        r = self.run_analysis(TET_V[:3], [(0, 1, 2)])
        self.assertEqual(len(r["boundary_edges"]), 3)
        passed, findings = self.t.evaluate(r, allow_open=True)
        self.assertTrue(passed)
        self.assertEqual(findings, [])
        passed, findings = self.t.evaluate(r, allow_open=False)
        self.assertTrue(passed)  # open edges are a warning, not a failure
        self.assertEqual([(s, c) for s, _, c in findings], [("WARNING", 3)])

    def test_three_faces_on_one_edge_is_non_manifold(self):
        verts = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]
        r = self.run_analysis(verts, [(0, 1, 2), (1, 0, 3), (0, 1, 4)])
        self.assertEqual(r["non_manifold_edges"], {(0, 1)})
        self.assertEqual(r["non_manifold_faces"], {0, 1, 2})
        self.assertFalse(self.t.evaluate(r)[0])

    def test_degenerate_and_repeated_vertex_faces(self):
        verts = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0)]
        r = self.run_analysis(verts, [(0, 1, 2), (0, 1, 3), (0, 1, 1)])
        self.assertIn(0, r["degenerate_faces"])       # collinear
        self.assertNotIn(1, r["degenerate_faces"])
        self.assertEqual(r["repeated_vertex_faces"], {2})
        self.assertIn(2, r["degenerate_faces"])
        self.assertFalse(self.t.evaluate(r)[0])

    def test_loose_vertex_and_loose_edge(self):
        verts = TET_V + [(5, 5, 5), (6, 6, 6), (7, 7, 7)]
        r = self.run_analysis(verts, TET_F, edges=[(0, 1), (4, 5)])
        # Loose vertices have no incident edges; edge endpoints are counted
        # by the distinct loose-edge finding, not counted twice.
        self.assertEqual(r["loose_vertices"], {6})
        self.assertEqual(r["loose_edges"], {(4, 5)})
        passed, findings = self.t.evaluate(r)
        self.assertTrue(passed)
        self.assertEqual({l for _, l, _ in findings}, {"Loose vertices", "Loose edges"})

    def test_duplicate_vertices_within_merge_distance(self):
        verts = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1e-5, 0, 0), (1, 1, 0), (0, 1, 1e-5)]
        faces = [(0, 1, 2), (3, 4, 5)]
        r = self.run_analysis(verts, faces, merge_distance=1e-4)
        self.assertEqual(r["duplicate_vertices"], {3, 5})  # the later vertex of each pair
        self.assertEqual(self.run_analysis(verts, faces, merge_distance=0.0)["duplicate_vertices"], set())

    def test_duplicates_found_across_grid_cell_boundary(self):
        d = 1e-4
        verts = [(0.99 * d, 0, 0), (1.01 * d, 0, 0), (5, 0, 0), (5, 1, 0), (6, 0, 0), (6, 1, 0)]
        r = self.run_analysis(verts, [(0, 2, 3), (1, 4, 5)], merge_distance=d)
        self.assertEqual(r["duplicate_vertices"], {1})

    def test_ngons_counted_and_optionally_reported(self):
        pent = [(0, 0, 0), (1, 0, 0), (1.5, 1, 0), (0.5, 1.8, 0), (-0.5, 1, 0)]
        r = self.run_analysis(pent, [(0, 1, 2, 3, 4)])
        self.assertEqual(r["ngon_faces"], {0})
        self.assertEqual(self.t.evaluate(r, allow_ngons=True, allow_open=True)[1], [])
        findings = self.t.evaluate(r, allow_ngons=False, allow_open=True)[1]
        self.assertEqual(findings, [("WARNING", "N-gons (5+ sides)", 1)])

    def test_quads_are_counted(self):
        sq = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
        r = self.run_analysis(sq, [(0, 1, 2, 3)])
        self.assertEqual((r["quads"], r["triangles"], len(r["ngon_faces"])), (1, 0, 0))

    def test_report_text(self):
        r = self.run_analysis(TET_V, [(0, 1, 2)] + TET_F[1:])
        passed, findings = self.t.evaluate(r)
        text = self.t.format_topology_report("Prop", r, passed, findings, 1e-4)
        self.assertTrue(text.startswith("PROPFORGE -- TOPOLOGY CHECK"))
        self.assertIn("Object: Prop", text)
        self.assertIn("RESULT: FAIL", text)
        self.assertIn("ERROR: Faces with inconsistent winding", text)
        clean = self.run_analysis(TET_V, TET_F)
        text = self.t.format_topology_report("Prop", clean, *self.t.evaluate(clean), 1e-4)
        self.assertIn("RESULT: PASS", text)
        self.assertIn("No topology issues found.", text)


class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def test_registered_and_polls(self):
        self.assertFalse(bpy.ops.propforge.topology_check.poll())
        C.add_cube()
        self.assertTrue(bpy.ops.propforge.topology_check.poll())

    def test_default_cube_passes_and_writes_report(self):
        C.add_cube()
        folder = C.save_blend("topology_cube")
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        scene = bpy.context.scene
        self.assertTrue(scene.propforge_last_topology.startswith("TestCube\nTopology: PASS"))
        self.assertIn("topology_report.txt", scene.propforge_last_action)
        report = (folder / "review" / "TestCube" / "topology_report.txt").read_text(encoding="utf-8")
        self.assertIn("RESULT: PASS", report)
        self.assertIn("Quads: 6", report)
        self.assertIn("Topology Review - TestCube", bpy.data.texts)
        self.assertEqual([s.name for s in bpy.data.scenes if "__PropReview" in s.name], [])

    def test_unsaved_blend_uses_text_block_only(self):
        C.add_cube()
        self.assertEqual(bpy.data.filepath, "")
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertIn("Text Editor", bpy.context.scene.propforge_last_action)

    def test_broken_mesh_fails(self):
        verts = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]
        make_object("Fan", verts, [(0, 1, 2), (1, 0, 3), (0, 1, 4)])
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        last = bpy.context.scene.propforge_last_topology
        self.assertIn("Topology: FAIL", last)
        self.assertIn("Non-manifold edges", last)

    def test_options_control_reported_warnings(self):
        sq = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
        make_object("Plane", sq, [(0, 1, 2, 3)])
        scene = bpy.context.scene
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertIn("No issues found.", scene.propforge_last_topology)  # open edges allowed by default
        scene.propforge_topology_allow_open = False
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertIn("Open boundary edges: 4", scene.propforge_last_topology)

    def test_merge_distance_is_measured_in_metres_after_scale(self):
        # Vertex pairs are 0.05 m apart (0.5 units at object scale 0.1).
        verts = [(0, 0, 0), (10, 0, 0), (0, 10, 0), (0.5, 0, 0), (10, 10, 0), (0, 10.5, 0)]
        obj = make_object("Scaled", verts, [(0, 1, 2), (3, 4, 5)])
        obj.scale = (0.1, 0.1, 0.1)
        bpy.context.view_layer.update()
        scene = bpy.context.scene
        scene.propforge_topology_merge_distance = 0.01
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertNotIn("Duplicate", scene.propforge_last_topology)
        scene.propforge_topology_merge_distance = 0.1
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertIn("Duplicate vertices", scene.propforge_last_topology)

    def test_original_object_unchanged(self):
        obj = C.add_cube()
        before = (len(obj.data.vertices), tuple(obj.location), obj.mode)
        self.assertEqual(bpy.ops.propforge.topology_check(), {"FINISHED"})
        self.assertEqual((len(obj.data.vertices), tuple(obj.location), obj.mode), before)


if __name__ == "__main__":
    unittest.main()
