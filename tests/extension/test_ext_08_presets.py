"""v0.2.0: Unreal / Unity / Godot export presets."""
import json
import os
import struct
import unittest

import bpy

import common_ext as C


def flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


# The exact keyword arguments v0.1.0 passed to export_scene.fbx (minus filepath).
V010_UNREAL_ARGS = dict(
    check_existing=False, use_selection=True, object_types={'MESH'},
    global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
    axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=True,
    use_mesh_modifiers=False, mesh_smooth_type='FACE', use_triangles=True, use_tspace=False,
    bake_anim=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
    use_custom_props=False)


class PresetDataTests(unittest.TestCase):
    def setUp(self):
        self.p = C.submodule("presets")

    def test_three_presets_with_unreal_default(self):
        self.assertEqual(list(self.p.PRESETS), ["UNREAL", "UNITY", "GODOT"])
        self.assertEqual(self.p.DEFAULT_PRESET, "UNREAL")

    def test_unreal_arguments_identical_to_v010(self):
        self.assertEqual(self.p.get_preset("UNREAL").args, V010_UNREAL_ARGS)

    def test_unity_arguments(self):
        a = self.p.get_preset("UNITY").args
        self.assertEqual((a["axis_forward"], a["axis_up"]), ("-Z", "Y"))
        self.assertEqual(a["apply_scale_options"], "FBX_SCALE_ALL")
        self.assertTrue(a["use_selection"] and a["bake_space_transform"])
        self.assertEqual(a["object_types"], {"MESH"})

    def test_godot_arguments(self):
        preset = self.p.get_preset("GODOT")
        self.assertEqual((preset.operator, preset.extension), ("gltf", ".glb"))
        self.assertEqual(preset.args["export_format"], "GLB")
        self.assertTrue(preset.args["use_selection"] and preset.args["export_yup"])
        self.assertTrue(preset.args["use_active_scene"])
        self.assertFalse(preset.args["export_apply"])  # modifiers are already evaluated

    def test_output_paths(self):
        rel = self.p.output_relative_path
        self.assertEqual(rel(self.p.get_preset("UNREAL"), "Crate"), "Crate.fbx")
        self.assertEqual(rel(self.p.get_preset("UNITY"), "Crate"), "Unity/Crate.fbx")
        self.assertEqual(rel(self.p.get_preset("GODOT"), "Crate"), "Godot/Crate.glb")

    def test_unknown_preset_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown export preset 'MAYA'"):
            self.p.get_preset("MAYA")

    def test_enum_items(self):
        items = self.p.preset_items()
        self.assertEqual([i[0] for i in items], ["UNREAL", "UNITY", "GODOT"])
        self.assertTrue(all(len(i) == 3 and i[1] for i in items))

    def test_presets_are_immutable_records(self):
        with self.assertRaises(Exception):
            self.p.get_preset("UNITY").label = "x"


class ExporterSettingsExistTests(unittest.TestCase):
    """Every argument a preset passes must exist in this Blender's exporter."""

    def test_arguments_are_known_to_blender_exporters(self):
        export, presets = C.submodule("export"), C.submodule("presets")
        C.load_package()
        for key, preset in presets.PRESETS.items():
            with self.subTest(preset=key):
                operator = export._exporter_operator(preset)
                available = set(operator.get_rna_type().properties.keys())
                self.assertFalse(set(preset.args) - available,
                                 f"{key}: {sorted(set(preset.args) - available)}")


class SceneAndOperatorTests(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.obj = C.add_cube()
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def test_scene_property_default_and_choices(self):
        scene = bpy.context.scene
        self.assertEqual(scene.propforge_export_preset, "UNREAL")
        for key in ("UNITY", "GODOT", "UNREAL"):
            scene.propforge_export_preset = key
            self.assertEqual(scene.propforge_export_preset, key)
        with self.assertRaises(TypeError):
            scene.propforge_export_preset = "MAYA"

    def test_export_preset_requires_saved_blend(self):
        with self.assertRaisesRegex(RuntimeError, "Save your .blend file first"):
            bpy.ops.propforge.export_preset()

    def test_export_preset_poll(self):
        self.assertTrue(bpy.ops.propforge.export_preset.poll())
        C.fresh_scene()
        self.pkg.register()
        self.assertFalse(bpy.ops.propforge.export_preset.poll())

    def assert_exported(self, preset, relative, magic):
        folder = C.save_blend("preset_" + preset.lower())
        bpy.context.scene.propforge_export_preset = preset
        location, mesh_name = tuple(self.obj.location), self.obj.data.name
        self.assertEqual(bpy.ops.propforge.export_preset(), {"FINISHED"})
        path = folder / "export" / relative
        self.assertTrue(path.is_file(), path)
        self.assertTrue(path.read_bytes().startswith(magic), path.read_bytes()[:20])
        self.assertIn(relative, bpy.context.scene.propforge_last_action)
        self.assertEqual((tuple(self.obj.location), self.obj.data.name), (location, mesh_name))
        self.assertEqual([s.name for s in bpy.data.scenes if "__PropReview" in s.name], [])
        self.assertEqual([p.name for p in path.parent.iterdir() if p.name.startswith(".")], [])

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_unreal_preset_matches_v010_location(self):
        self.assert_exported("UNREAL", "TestCube.fbx", b"Kaydara FBX Binary")

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_unity_preset_exports_fbx_in_subfolder(self):
        self.assert_exported("UNITY", "Unity/TestCube.fbx", b"Kaydara FBX Binary")

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_godot_preset_exports_glb(self):
        self.assert_exported("GODOT", "Godot/TestCube.glb", b"glTF")

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_godot_exports_only_staged_mesh_with_another_object_in_source_scene(self):
        scene, layer = bpy.context.scene, bpy.context.view_layer
        target = C.add_cube("Target")
        target.location = (2, 3, 4)
        folder = C.save_blend("preset_godot_extra_object")
        scene.propforge_export_preset = "GODOT"
        self.assertEqual(bpy.ops.propforge.export_preset(), {"FINISHED"})
        data = (folder / "export/Godot/Target.glb").read_bytes()
        size, kind = struct.unpack_from("<I4s", data, 12)
        self.assertEqual(kind, b"JSON")
        doc = json.loads(data[20:20 + size])
        self.assertEqual(len(doc["scenes"]), 1)
        self.assertEqual(len(doc["meshes"]), 1)
        self.assertEqual([node["name"] for node in doc["nodes"]], ["Target_Export"])
        self.assertEqual((bpy.context.scene, bpy.context.view_layer), (scene, layer))
        self.assertEqual(bpy.context.active_object, target)
        self.assertEqual(bpy.context.selected_objects, [target])
        self.assertEqual(tuple(target.location), (2, 3, 4))
        self.assertEqual(set(scene.objects), {self.obj, target})
        self.assertEqual(len(bpy.data.scenes), 1)

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_legacy_export_operator_still_writes_unreal_fbx(self):
        folder = C.save_blend("preset_legacy")
        self.assertEqual(bpy.ops.propforge.export(), {"FINISHED"})
        self.assertTrue((folder / "export" / "TestCube.fbx").is_file())


if __name__ == "__main__":
    unittest.main()
