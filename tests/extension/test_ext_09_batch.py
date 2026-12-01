"""v0.2.0: batch processing (pure runner + operator)."""
import os
import unittest

import bpy

import common_ext as C

make_object = C.make_mesh_object


def flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.b = C.submodule("batch")

    def test_steps_run_in_canonical_order_for_each_object(self):
        calls = []

        def runner(name, step):
            calls.append((name, step))
            return True, "fine"

        results = self.b.run_batch(["A", "B"], {"export", "topology", "uv"}, runner)
        self.assertEqual(calls, [("A", "topology"), ("A", "uv"), ("A", "export"),
                                 ("B", "topology"), ("B", "uv"), ("B", "export")])
        self.assertTrue(all(r["ok"] for r in results))

    def test_failure_and_exception_do_not_stop_the_batch(self):
        def runner(name, step):
            if name == "Bad" and step == "topology":
                raise RuntimeError("no faces")
            return (name != "Soft" or step != "uv"), "detail"

        results = self.b.run_batch(["Bad", "Soft", "Good"], {"topology", "uv"}, runner)
        by_name = {r["name"]: r for r in results}
        self.assertFalse(by_name["Bad"]["ok"])
        self.assertEqual(by_name["Bad"]["steps"][0]["detail"], "RuntimeError: no faces")
        self.assertEqual(len(by_name["Bad"]["steps"]), 2)  # later step still ran
        self.assertFalse(by_name["Soft"]["ok"])
        self.assertTrue(by_name["Good"]["ok"])

    def test_progress_reaches_one(self):
        seen = []
        self.b.run_batch(["A", "B", "C"], {"topology", "uv"}, lambda n, s: (True, ""), seen.append)
        self.assertEqual(len(seen), 6)
        self.assertAlmostEqual(seen[-1], 1.0)
        self.assertEqual(seen, sorted(seen))

    def test_empty_inputs(self):
        self.assertEqual(self.b.run_batch([], {"uv"}, lambda n, s: (True, "")), [])
        results = self.b.run_batch(["A"], set(), lambda n, s: (True, ""))
        self.assertEqual(results[0]["steps"], [])

    def test_summary_text(self):
        def runner(name, step):
            return name == "Good", "3 problem faces" if name != "Good" else "ok"

        steps = {"topology", "uv"}
        results = self.b.run_batch(["Bad", "Good"], steps, runner)
        text = self.b.format_batch_summary(results, steps)
        self.assertTrue(text.startswith("PROPFORGE -- BATCH SUMMARY"))
        self.assertIn("Steps: Topology, UV", text)
        self.assertIn("Objects: 2 | Passed: 1 | Failed: 1", text)
        self.assertIn("FAIL Bad", text)
        self.assertIn("PASS Good", text)
        self.assertIn("[FAIL] Topology: 3 problem faces", text)
        self.assertIn("[ok  ] UV: ok", text)


class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.pkg.register()
        self.scene = bpy.context.scene

    def tearDown(self):
        self.pkg.unregister()

    def add_cubes(self, *names):
        objs = []
        for i, name in enumerate(names):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(i * 3, 0, 0))
            obj = bpy.context.active_object
            obj.name = name
            objs.append(obj)
        for obj in objs:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        return objs

    def test_property_defaults(self):
        s = self.scene
        self.assertEqual((s.propforge_batch_topology, s.propforge_batch_uv,
                          s.propforge_batch_render, s.propforge_batch_export),
                         (True, True, False, False))

    def test_poll_needs_selected_mesh(self):
        self.assertFalse(bpy.ops.propforge.batch.poll())
        self.add_cubes("A")
        self.assertTrue(bpy.ops.propforge.batch.poll())

    def test_no_steps_is_an_error(self):
        self.add_cubes("A")
        self.scene.propforge_batch_topology = self.scene.propforge_batch_uv = False
        with self.assertRaisesRegex(RuntimeError, "Tick at least one"):
            bpy.ops.propforge.batch()

    def test_render_or_export_step_requires_saved_blend(self):
        self.add_cubes("A")
        self.scene.propforge_batch_export = True
        with self.assertRaisesRegex(RuntimeError, "Save your .blend file first"):
            bpy.ops.propforge.batch()

    def test_batch_processes_every_selected_mesh_and_writes_summary(self):
        self.add_cubes("CubeA", "CubeB", "CubeC")
        folder = C.save_blend("batch_basic")
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        for name in ("CubeA", "CubeB", "CubeC"):
            out = folder / "review" / name
            self.assertTrue((out / "topology_report.txt").is_file(), name)
            self.assertTrue((out / "uv_report.txt").is_file(), name)
        summary = (folder / "review" / "batch_summary.txt").read_text(encoding="utf-8")
        self.assertTrue(summary.startswith("PROPFORGE -- BATCH SUMMARY"))
        self.assertIn("Objects: 3", summary)
        for name in ("CubeA", "CubeB", "CubeC"):
            self.assertIn(name, summary)
        self.assertRegex(self.scene.propforge_last_batch, r"^\d/3 objects passed\.")
        self.assertIn("batch_summary.txt", self.scene.propforge_last_action)
        self.assertIn("PropForge Batch", bpy.data.texts)

    def test_unsaved_file_uses_text_block(self):
        self.add_cubes("A", "B")
        self.assertEqual(bpy.data.filepath, "")
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        self.assertIn("Text Editor", self.scene.propforge_last_action)
        self.assertIn("Objects: 2", bpy.data.texts["PropForge Batch"].as_string())

    def test_one_failing_object_does_not_stop_the_others(self):
        self.add_cubes("Good1", "Good2")
        empty = bpy.data.objects.new("EmptyMesh", bpy.data.meshes.new("EmptyMesh"))
        bpy.context.scene.collection.objects.link(empty)
        empty.select_set(True)
        folder = C.save_blend("batch_failure")
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        summary = (folder / "review" / "batch_summary.txt").read_text(encoding="utf-8")
        self.assertIn("FAIL EmptyMesh", summary)
        self.assertIn("Objects: 3", summary)
        self.assertTrue((folder / "review" / "Good2" / "topology_report.txt").is_file())
        self.assertRegex(self.scene.propforge_last_batch, r"^[0-2]/3 objects passed\.")

    def test_broken_topology_is_reported_as_failure(self):
        verts = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]
        make_object("Fan", verts, [(0, 1, 2), (1, 0, 3), (0, 1, 4)])
        self.scene.propforge_batch_uv = False
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        text = bpy.data.texts["PropForge Batch"].as_string()
        self.assertIn("FAIL Fan", text)
        self.assertIn("Non-manifold edges", text)
        self.assertTrue(self.scene.propforge_last_batch.startswith("0/1 objects passed."))

    def test_selection_and_active_object_are_restored(self):
        a, b, c = self.add_cubes("CubeA", "CubeB", "CubeC")
        c.select_set(False)
        bpy.context.view_layer.objects.active = b
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        self.assertEqual({o.name for o in bpy.context.selected_objects}, {"CubeA", "CubeB"})
        self.assertIs(bpy.context.view_layer.objects.active, b)

    def test_only_selected_meshes_are_processed(self):
        a, b = self.add_cubes("InSet", "Skipped")
        b.select_set(False)
        bpy.ops.object.empty_add()
        a.select_set(True)  # empty_add deselects others; a selected non-mesh must be ignored
        bpy.context.view_layer.objects.active = a
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        text = bpy.data.texts["PropForge Batch"].as_string()
        self.assertIn("Objects: 1", text)
        self.assertIn("InSet", text)
        self.assertNotIn("Skipped", text)

    def test_originals_unchanged(self):
        objs = self.add_cubes("A", "B")
        before = [(len(o.data.vertices), tuple(o.location), o.data.name) for o in objs]
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        self.assertEqual([(len(o.data.vertices), tuple(o.location), o.data.name) for o in objs], before)
        self.assertEqual([s.name for s in bpy.data.scenes if "__PropReview" in s.name], [])

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_export_step_uses_the_chosen_preset(self):
        self.add_cubes("CubeA", "CubeB")
        folder = C.save_blend("batch_export")
        self.scene.propforge_batch_topology = self.scene.propforge_batch_uv = False
        self.scene.propforge_batch_export = True
        self.scene.propforge_export_preset = "UNITY"
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        for name in ("CubeA", "CubeB"):
            self.assertTrue((folder / "export" / "Unity" / (name + ".fbx")).is_file(), name)
        self.assertTrue(self.scene.propforge_last_batch.startswith("2/2 objects passed."))

    @unittest.skipIf(flag("PROPFORGE_SKIP_RENDER") or flag("PROPFORGE_SKIP_SLOW"), "render tests skipped")
    def test_render_step_applies_render_settings(self):
        self.add_cubes("CubeA", "CubeB")
        folder = C.save_blend("batch_render")
        self.scene.propforge_batch_topology = self.scene.propforge_batch_uv = False
        self.scene.propforge_batch_render = True
        self.scene.propforge_resolution, self.scene.propforge_samples = 96, 4
        self.assertEqual(bpy.ops.propforge.batch(), {"FINISHED"})
        for name in ("CubeA", "CubeB"):
            self.assertEqual(C.png_size(folder / "review" / name / "01_front.png"), (96, 96), name)


if __name__ == "__main__":
    unittest.main()
