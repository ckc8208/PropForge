"""v0.2.0: configurable GPU/CPU device, render resolution and samples."""
import os
import unittest

import bpy

import common_ext as C


def flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


class PureSettingsTests(unittest.TestCase):
    def setUp(self):
        self.s = C.submodule("settings")

    def test_defaults_match_v010_behaviour(self):
        d = self.s.RenderSettings()
        self.assertEqual((d.device, d.resolution, d.samples), ("CPU", 1024, 64))
        const = C.submodule("constants")
        self.assertEqual((d.resolution, d.samples), (const.RENDER_SIZE, const.RENDER_SAMPLES))

    def test_validate_accepts_range_edges(self):
        v = self.s.validate_render_settings("GPU", self.s.MIN_RESOLUTION, self.s.MAX_SAMPLES)
        self.assertEqual((v.device, v.resolution, v.samples), ("GPU", 64, 4096))

    def test_validate_rejects_bad_values(self):
        bad = [("TPU", 1024, 64), ("CPU", 63, 64), ("CPU", 8193, 64), ("CPU", 1024, 0),
               ("CPU", 1024, 4097), ("CPU", 512.5, 64), ("CPU", 1024, True), ("CPU", "1024", 64)]
        for args in bad:
            with self.assertRaises(ValueError, msg=str(args)):
                self.s.validate_render_settings(*args)

    def test_pick_gpu_backend_priority(self):
        pick = self.s.pick_gpu_backend
        self.assertEqual(pick({"CUDA", "OPTIX"}), "OPTIX")
        self.assertEqual(pick({"HIP", "CUDA"}), "CUDA")
        self.assertEqual(pick({"METAL"}), "METAL")
        self.assertEqual(pick({"CUDA", "OPTIX"}, preferred="CUDA"), "CUDA")  # user's choice wins
        self.assertEqual(pick({"CUDA"}, preferred="HIP"), "CUDA")           # unavailable preference
        self.assertIsNone(pick(set()))
        self.assertIsNone(pick({"NONE", "CPU"}))

    def test_resolve_device(self):
        r = self.s.resolve_device
        self.assertEqual(r("CPU", {"CUDA"}), ("CPU", None, ""))
        self.assertEqual(r("GPU", {"CUDA"}), ("GPU", "CUDA", ""))
        device, backend, note = r("GPU", set())
        self.assertEqual((device, backend), ("CPU", None))
        self.assertIn("CPU", note)


class SceneSettingsTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def test_property_defaults_and_clamps(self):
        scene = bpy.context.scene
        self.assertEqual(scene.propforge_render_device, "CPU")
        self.assertEqual(scene.propforge_resolution, 1024)
        self.assertEqual(scene.propforge_samples, 64)
        scene.propforge_resolution = 1
        scene.propforge_samples = 10 ** 6
        self.assertEqual(scene.propforge_resolution, 64)
        self.assertEqual(scene.propforge_samples, 4096)
        with self.assertRaises(TypeError):
            scene.propforge_render_device = "TPU"

    def test_settings_from_scene(self):
        scene = bpy.context.scene
        scene.propforge_render_device, scene.propforge_resolution, scene.propforge_samples = "GPU", 512, 32
        got = C.submodule("settings").settings_from_scene(scene)
        self.assertEqual((got.device, got.resolution, got.samples), ("GPU", 512, 32))

    def test_setup_render_scene_applies_settings(self):
        render, settings, stage_mod = C.submodule("render"), C.submodule("settings"), C.submodule("stage")
        with stage_mod._temporary_stage(bpy.context) as stage:
            render._setup_render_scene(stage, settings.RenderSettings("CPU", 256, 8), "CPU")
            self.assertEqual((stage.scene.render.resolution_x, stage.scene.render.resolution_y), (256, 256))
            self.assertEqual(stage.scene.cycles.samples, 8)
            self.assertEqual(stage.scene.cycles.device, "CPU")
            self.assertEqual(stage.scene.render.resolution_percentage, 100)

    def test_setup_render_scene_defaults_unchanged(self):
        render, stage_mod = C.submodule("render"), C.submodule("stage")
        with stage_mod._temporary_stage(bpy.context) as stage:
            render._setup_render_scene(stage)
            self.assertEqual((stage.scene.render.resolution_x, stage.scene.cycles.samples,
                              stage.scene.cycles.device), (1024, 64, "CPU"))

    def test_cpu_request_leaves_preferences_alone(self):
        render, settings = C.submodule("render"), C.submodule("settings")
        prefs = bpy.context.preferences.addons["cycles"].preferences
        before = prefs.compute_device_type
        with render._render_device(settings.RenderSettings("CPU")) as info:
            self.assertEqual(info, {"device": "CPU", "backend": None, "note": ""})
            self.assertEqual(prefs.compute_device_type, before)

    def test_gpu_request_falls_back_or_uses_gpu_and_restores_preferences(self):
        render, settings = C.submodule("render"), C.submodule("settings")
        prefs = bpy.context.preferences.addons["cycles"].preferences
        before_type = prefs.compute_device_type
        before_use = {d.name: d.use for d in prefs.devices}  # may be empty until first probed
        with render._render_device(settings.RenderSettings("GPU")) as info:
            self.assertIn(info["device"], ("CPU", "GPU"))
            if info["device"] == "CPU":  # no usable GPU here: must explain the fallback
                self.assertIsNone(info["backend"])
                self.assertIn("CPU", info["note"])
            else:
                self.assertIn(info["backend"], settings.GPU_BACKENDS)
        self.assertEqual(prefs.compute_device_type, before_type)
        after_use = {d.name: d.use for d in prefs.devices}
        for name, use in before_use.items():
            self.assertEqual(after_use.get(name), use, name)

    def test_preferences_restored_when_body_raises(self):
        render, settings = C.submodule("render"), C.submodule("settings")
        prefs = bpy.context.preferences.addons["cycles"].preferences
        before_type = prefs.compute_device_type
        with self.assertRaises(KeyError):
            with render._render_device(settings.RenderSettings("GPU")):
                raise KeyError("boom")
        self.assertEqual(prefs.compute_device_type, before_type)

    def test_info_text_unchanged_without_render_info_and_extended_with_it(self):
        render, settings = C.submodule("render"), C.submodule("settings")
        info = {"dimensions_cm": (1.0, 2.0, 3.0), "triangles": 12, "materials": 1, "material_slots": 1}
        clip = [{"filename": "a.png", "object_pixels": 10, "white_pixels": 0, "percent": 0.0, "passed": True}]
        plain = render._format_review_info("Obj", info, clip)
        self.assertNotIn("RENDER SETTINGS", plain)
        extended = render._format_review_info(
            "Obj", info, clip,
            (settings.RenderSettings("GPU", 256, 8),
             {"device": "CPU", "backend": None, "note": "No usable GPU was found; rendered on CPU instead."}))
        self.assertTrue(extended.startswith(plain.rstrip("\n")))
        self.assertIn("Requested device: GPU | Used: CPU", extended)
        self.assertIn("Resolution: 256 x 256 px | Samples: 8", extended)
        self.assertIn("NOTE: No usable GPU", extended)


@unittest.skipIf(flag("PROPFORGE_SKIP_RENDER") or flag("PROPFORGE_SKIP_SLOW"), "render tests skipped")
class RenderIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        C.add_cube()
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def test_custom_resolution_samples_and_device(self):
        for device in ("CPU", "GPU"):
            with self.subTest(device=device):
                scene = bpy.context.scene
                scene.propforge_render_device = device
                scene.propforge_resolution = 128
                scene.propforge_samples = 4
                folder = C.save_blend("render_settings_" + device.lower())
                self.assertEqual(bpy.ops.propforge.render(), {"FINISHED"})
                out = folder / "review" / "TestCube"
                for name in ("01_front.png", "05_silhouette.png", "06_clay_three_quarter.png"):
                    self.assertEqual(C.png_size(out / name), (128, 128), name)
                info = (out / "info.txt").read_text(encoding="utf-8")
                self.assertIn("Resolution: 128 x 128 px | Samples: 4", info)
                self.assertIn(f"Requested device: {device} | Used: ", info)
                if device == "CPU":
                    self.assertIn("Used: CPU", info)


if __name__ == "__main__":
    unittest.main()
