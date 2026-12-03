"""Independent release-review regressions for topology and operator state."""
import unittest
from unittest.mock import patch

import bpy

import common_ext as C


class TopologyRegressionTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.geometry = C.submodule("topology_geometry")
        self.topology = C.submodule("topology")

    def test_large_world_translation_does_not_change_topology(self):
        obj = C.add_cube()
        near = self.topology._check_topology(bpy.context, obj)
        obj.location = (1.0e9, -1.0e9, 1.0e9)
        bpy.context.view_layer.update()
        far = self.topology._check_topology(bpy.context, obj)
        self.assertTrue(near["passed"])
        self.assertEqual(far["result"], near["result"])
        self.assertTrue(far["passed"])

    def test_zero_length_loose_edge_is_an_error(self):
        result = self.geometry.analyze_topology(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0), (5, 5, 5), (5, 5, 5)],
            [(0, 1, 2)], edges=[(3, 4)])
        self.assertEqual(result["zero_length_edges"], {(3, 4)})
        self.assertFalse(self.geometry.evaluate(result)[0])

    def test_loose_edge_endpoints_are_not_isolated_vertices(self):
        result = self.geometry.analyze_topology(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0), (5, 0, 0), (6, 0, 0), (9, 0, 0)],
            [(0, 1, 2)], edges=[(3, 4)])
        self.assertEqual(result["loose_edges"], {(3, 4)})
        self.assertEqual(result["loose_vertices"], {5})

    def test_topology_report_names_the_measurement_unit(self):
        obj = C.add_cube()
        report = self.topology._check_topology(bpy.context, obj)["report"]
        self.assertRegex(report, r"Merge distance:.*(metres|meters|\(m\))")
        self.assertNotIn("mesh units", report)

    def test_opposite_winding_duplicate_face_fails(self):
        result = self.geometry.analyze_topology(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0)],
            [(0, 1, 2), (2, 1, 0)])
        self.assertFalse(self.geometry.evaluate(result)[0])
        self.assertTrue(result["duplicate_faces"])
        self.assertEqual(result["inconsistent_winding_faces"], set())

    def test_rotated_duplicate_face_fails(self):
        result = self.geometry.analyze_topology(
            [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)],
            [(0, 1, 2, 3), (2, 3, 0, 1)])
        self.assertFalse(self.geometry.evaluate(result)[0])
        self.assertTrue(result["duplicate_faces"])

    def test_exact_duplicate_stacks_keep_all_later_vertex_indices(self):
        coords = [(0.0, 0.0, 0.0)] * 2000
        result = self.geometry.analyze_topology(coords, [])
        self.assertEqual(result['duplicate_vertices'], set(range(1, len(coords))))
        disabled = self.geometry.analyze_topology(coords, [], merge_distance=0.0)
        self.assertEqual(disabled['duplicate_vertices'], set())

    def test_dense_separated_clusters_in_one_grid_cell_remain_distinct(self):
        distance = 1.0e-4
        half = 2500
        coords = [(0.0, 0.0, 0.0)] * half + [(distance * 0.9,) * 3] * half
        result = self.geometry.analyze_topology(coords, [], merge_distance=distance)
        self.assertEqual(result['duplicate_vertices'], set(range(len(coords))) - {0, half})

    def test_near_duplicate_chain_retains_distinct_previously_flagged_points(self):
        distance = 1.0e-4
        # Each new position is close to its predecessor but later positions are
        # outside the original point's radius. The repeated middle point must
        # not make the algorithm discard that distinct position from its grid.
        coords = [(x * distance, 0.0, 0.0) for x in (0.0, 0.75, 0.75, 1.5, 2.25)]
        result = self.geometry.analyze_topology(coords, [], merge_distance=distance)
        self.assertEqual(result['duplicate_vertices'], {1, 2, 3, 4})

    def test_grid_boundary_distance_checks_survive_exact_repeat_deduplication(self):
        distance = 1.0e-4
        coords = [(x * distance, 0.0, 0.0) for x in (0.99, 1.01, 2.02, 2.02)]
        result = self.geometry.analyze_topology(coords, [], merge_distance=distance)
        self.assertEqual(result['duplicate_vertices'], {1, 3})


class OperatorStateRegressionTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.pkg = C.load_package()
        self.pkg.register()
        self.ops = C.submodule("operators")
        self.scene = bpy.context.scene

    def tearDown(self):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        self.pkg.unregister()

    def two_cubes(self):
        first = C.add_cube("ReviewA")
        second = C.add_cube("ReviewB")
        first.select_set(True)
        second.select_set(True)
        bpy.context.view_layer.objects.active = first
        return first, second

    def test_batch_restores_multi_object_edit_mode(self):
        first, second = self.two_cubes()
        bpy.ops.object.mode_set(mode='EDIT')
        self.assertEqual({obj.name for obj in bpy.context.objects_in_mode}, {first.name, second.name})
        self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        self.assertEqual(bpy.context.mode, 'EDIT_MESH')
        self.assertEqual({obj.name for obj in bpy.context.objects_in_mode}, {first.name, second.name})
        self.assertIs(bpy.context.view_layer.objects.active, first)

    def test_batch_restores_no_active_object(self):
        first, second = self.two_cubes()
        bpy.context.view_layer.objects.active = None
        self.assertTrue(bpy.ops.propforge.batch.poll())
        self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        self.assertIsNone(bpy.context.view_layer.objects.active)
        self.assertEqual({obj.name for obj in bpy.context.selected_objects}, {first.name, second.name})

    def test_batch_restores_edit_state_when_a_step_raises(self):
        first, second = self.two_cubes()
        self.scene.propforge_batch_uv = False
        bpy.ops.object.mode_set(mode='EDIT')
        with patch.object(self.ops, '_batch_step', side_effect=RuntimeError('injected step failure')):
            self.assertEqual(bpy.ops.propforge.batch(), {'FINISHED'})
        report = bpy.data.texts['PropForge Batch'].as_string()
        self.assertIn('Objects: 2 | Passed: 0 | Failed: 2', report)
        self.assertIn('injected step failure', report)
        self.assertEqual(bpy.context.mode, 'EDIT_MESH')
        self.assertEqual({obj.name for obj in bpy.context.objects_in_mode}, {first.name, second.name})
        self.assertIs(bpy.context.view_layer.objects.active, first)

    def test_failed_uv_audit_restores_existing_edit_mode(self):
        obj = C.add_cube()
        bpy.ops.object.mode_set(mode='EDIT')
        with patch.object(self.ops, '_audit_uv', side_effect=RuntimeError('injected UV failure')):
            with self.assertRaisesRegex(RuntimeError, 'injected UV failure'):
                bpy.ops.propforge.uv_check()
        self.assertEqual(bpy.context.mode, 'EDIT_MESH')
        self.assertIs(bpy.context.view_layer.objects.active, obj)

    def check_batch_name_collision(self, first_name, second_name, fixture_name):
        first, second = self.two_cubes()
        first.name, second.name = first_name, second_name
        folder = C.save_blend(fixture_name)
        self.scene.propforge_batch_uv = False
        # Existing reports must survive ambiguous output paths unchanged.
        output = folder / 'review' / C.submodule('utils')._safe_name(first.name)
        output.mkdir(parents=True, exist_ok=True)
        existing = output / 'topology_report.txt'
        existing.write_text('prior review must survive', encoding='utf-8')
        before = {path.relative_to(folder) for path in folder.rglob('*') if path.is_file()}
        with self.assertRaisesRegex(RuntimeError, 'Output name collision'):
            bpy.ops.propforge.batch()
        self.assertEqual(existing.read_text(encoding='utf-8'), 'prior review must survive')
        self.assertEqual({path.relative_to(folder) for path in folder.rglob('*') if path.is_file()}, before)
        self.assertIs(bpy.context.view_layer.objects.active, first)
        self.assertEqual({obj.name for obj in bpy.context.selected_objects}, {first.name, second.name})

    def test_batch_rejects_case_only_output_collision_before_writing(self):
        self.check_batch_name_collision('ReviewCase', 'reviewcase', 'review_case_collision')

    def test_batch_rejects_sanitized_output_collision_before_writing(self):
        first_name = 'Review:Case'
        second_name = C.submodule('utils')._safe_name(first_name)
        self.check_batch_name_collision(first_name, second_name, 'review_safe_collision')


if __name__ == '__main__':
    unittest.main()
