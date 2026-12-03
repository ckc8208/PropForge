"""Release regressions for export integrity and failure-path resource ownership."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import bpy
from mathutils import Matrix, Vector

import common_ext as C


def flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def data_ids():
    return {name: {item.as_pointer() for item in getattr(bpy.data, name)}
            for name in ("scenes", "objects", "meshes", "materials", "worlds", "lights", "cameras")}


class ResourceFailureTests(unittest.TestCase):
    def setUp(self):
        C.fresh_scene()
        self.obj = C.add_cube()
        self.stage = C.submodule("stage")
        self.export = C.submodule("export")
        self.render = C.submodule("render")

    def test_safe_names_protect_windows_devices_and_path_components(self):
        safe_name = C.submodule("utils")._safe_name
        for name in ("COM¹", "lpt².txt", "COM³.mesh", "CON .txt", "..", "../outside", "name. "):
            with self.subTest(name=name):
                result = safe_name(name)
                self.assertNotEqual(result, name)
                self.assertEqual(Path(result).name, result)
                self.assertFalse(result.endswith((" ", ".")))
                if name.startswith(("COM", "lpt", "CON")):
                    self.assertTrue(result.startswith("Prop_"))

    def test_snapshot_failure_cleans_all_owned_ids(self):
        empty = C.make_mesh_object("Empty", [], [])
        before = data_ids()
        scene, layer = bpy.context.scene, bpy.context.view_layer
        with self.assertRaisesRegex(RuntimeError, "no evaluated mesh faces"):
            with self.stage._temporary_stage(bpy.context) as stage:
                self.stage._snapshot(bpy.context, empty, stage)
        self.assertEqual(data_ids(), before)
        self.assertEqual((bpy.context.scene, bpy.context.view_layer), (scene, layer))

    def test_stage_restores_scene_and_all_owned_ids_on_error(self):
        before = data_ids()
        scene, layer = bpy.context.scene, bpy.context.view_layer
        with self.assertRaisesRegex(RuntimeError, "injected failure"):
            with self.stage._temporary_stage(bpy.context) as stage:
                self.stage._snapshot(bpy.context, self.obj, stage)
                self.render._setup_render_scene(stage)
                self.render._camera_rig(stage, 1.0)
                self.render._neutral_material(stage)
                self.render._clay_material(stage)
                stage.activate()
                raise RuntimeError("injected failure")
        self.assertEqual(data_ids(), before)
        self.assertEqual((bpy.context.scene, bpy.context.view_layer), (scene, layer))
        self.assertIs(bpy.context.active_object, self.obj)
        self.assertTrue(self.obj.select_get())

    def test_snapshot_rejects_nonfinite_object_transform(self):
        self.obj.location.x = float("nan")
        bpy.context.view_layer.update()
        before = data_ids()
        with self.assertRaisesRegex(RuntimeError, "invalid transform"):
            with self.stage._temporary_stage(bpy.context) as stage:
                self.stage._snapshot(bpy.context, self.obj, stage)
        self.assertEqual(data_ids(), before)

    def test_transform_rejects_nonfinite_values_before_mutation(self):
        before = [tuple(v.co) for v in self.obj.data.vertices]
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=value):
                matrix = Matrix.Identity(4)
                matrix[0][0] = value
                with self.assertRaisesRegex(RuntimeError, "invalid transform"):
                    self.export._transform_mesh(self.obj.data, matrix)
                self.assertEqual([tuple(v.co) for v in self.obj.data.vertices], before)

    def test_transform_preserves_custom_normals_under_mirror(self):
        mesh = self.obj.data
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        normals = [Vector((0.3, 0.4, 0.5)).normalized()] * len(mesh.loops)
        mesh.normals_split_custom_set(normals)
        matrix = Matrix.Diagonal((-2.0, 3.0, 4.0, 1.0))
        expected = (matrix.to_3x3().inverted().transposed() @ normals[0]).normalized()
        self.export._transform_mesh(mesh, matrix)
        self.assertTrue(mesh.has_custom_normals)
        for normal in mesh.corner_normals:
            self.assertGreater(normal.vector.dot(expected), 0.999)

    def test_export_failure_preserves_previous_file_mode_and_selection(self):
        folder = C.save_blend("failed_export_resources")
        output = folder / "export" / "TestCube.fbx"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"previous valid export")
        C.add_cube("Other")
        self.obj.select_set(True)
        bpy.context.view_layer.objects.active = self.obj
        before = data_ids()
        scene, layer = bpy.context.scene, bpy.context.view_layer
        bpy.ops.object.mode_set(mode="EDIT")
        selected = {obj.name for obj in bpy.context.selected_objects}
        operator = self.export._exporter_operator(C.submodule("presets").get_preset("UNREAL"))

        class FailingExporter:
            get_rna_type = staticmethod(operator.get_rna_type)

            def __call__(self, **kwargs):
                Path(kwargs["filepath"]).write_bytes(b"partial new file")
                raise RuntimeError("injected export failure")

        try:
            with patch.object(self.export, "_exporter_operator", return_value=FailingExporter()):
                with self.assertRaisesRegex(RuntimeError, "injected export failure"):
                    self.export._export_asset(bpy.context, self.obj)
            self.assertEqual(output.read_bytes(), b"previous valid export")
            self.assertEqual(bpy.context.mode, "EDIT_MESH")
            self.assertEqual({obj.name for obj in bpy.context.selected_objects}, selected)
            self.assertIs(bpy.context.active_object, self.obj)
            self.assertEqual((bpy.context.scene, bpy.context.view_layer), (scene, layer))
            self.assertEqual(data_ids(), before)
            self.assertFalse([p for p in output.parent.iterdir() if p.name.startswith(".")])
        finally:
            bpy.ops.object.mode_set(mode="OBJECT")

    def test_render_failure_preserves_previous_files_and_cleans_stage(self):
        folder = C.save_blend("failed_render_resources") / "review" / "TestCube"
        folder.mkdir(parents=True, exist_ok=True)
        output = folder / "01_front.png"
        output.write_bytes(b"previous render")
        before = data_ids()
        scene, layer = bpy.context.scene, bpy.context.view_layer
        with patch.object(self.render, "_camera_rig", side_effect=RuntimeError("injected render failure")):
            with self.assertRaisesRegex(RuntimeError, "injected render failure"):
                self.render._review_renders(bpy.context, self.obj)
        self.assertEqual(output.read_bytes(), b"previous render")
        self.assertEqual(data_ids(), before)
        self.assertEqual((bpy.context.scene, bpy.context.view_layer), (scene, layer))
        self.assertFalse([p for p in folder.iterdir() if p.name.startswith(".")])

    def test_review_bounds_are_independent_of_distant_world_location(self):
        C.save_blend("far_location_review")
        radii = []
        dimensions = []
        original = self.render._review_asset_info

        def capture_info(*args):
            info = original(*args)
            dimensions.append(info["dimensions_cm"])
            return info

        def stop_before_render(stage, radius):
            radii.append(radius)
            raise RuntimeError("stop after bounds")

        for location in ((0.0, 0.0, 0.0), (1e9, -1e9, 1e9)):
            self.obj.location = location
            bpy.context.view_layer.update()
            with patch.object(self.render, "_review_asset_info", side_effect=capture_info), \
                    patch.object(self.render, "_camera_rig", side_effect=stop_before_render):
                with self.assertRaisesRegex(RuntimeError, "stop after bounds"):
                    self.render._review_renders(bpy.context, self.obj)
        self.assertEqual(dimensions, [(200.0, 200.0, 200.0)] * 2)
        self.assertAlmostEqual(radii[0], radii[1], places=6)
        self.assertGreater(radii[1], 1.7)


@unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
class ExportRoundTripTests(unittest.TestCase):
    def test_transformed_mesh_round_trips_with_units_pivot_and_material(self):
        export = C.submodule("export")
        for key in ("UNREAL", "UNITY", "GODOT"):
            with self.subTest(preset=key):
                C.fresh_scene()
                obj = C.add_cube("RoundTrip", size=2.0)
                # Offset geometry relative to its pivot, then mirror and scale it.
                for vertex in obj.data.vertices:
                    vertex.co += Vector((0.25, 0.5, 0.75))
                obj.location = (37.0, -21.0, 12.0)
                obj.scale = (-2.0, 3.0, 4.0)
                modifier = obj.modifiers.new("TwoProps", "ARRAY")
                modifier.count = 2
                modifier.use_relative_offset = False
                modifier.use_constant_offset = True
                modifier.constant_offset_displace = (0.0, 0.0, 3.0)
                scene = bpy.context.scene
                scene.unit_settings.system = "METRIC"
                scene.unit_settings.scale_length = 0.01
                material = bpy.data.materials.new("OverrideMaterial")
                obj.data.materials.append(None)
                obj.material_slots[0].link = "OBJECT"
                obj.material_slots[0].material = material
                bpy.context.view_layer.update()
                source_vertices = [tuple(v.co) for v in obj.data.vertices]
                source_matrix = obj.matrix_world.copy()
                expected = sorted(tuple(round(c, 5) for c in
                                        (source_matrix.to_3x3() @ (v.co + Vector((0, 0, z)))) * 0.01)
                                  for z in (0, 3) for v in obj.data.vertices)
                C.save_blend("roundtrip_" + key.lower())
                before = data_ids()
                path = export._export_asset(bpy.context, obj, key)
                self.assertEqual(data_ids(), before)
                self.assertEqual([tuple(v.co) for v in obj.data.vertices], source_vertices)
                self.assertEqual(obj.matrix_world, source_matrix)
                self.assertEqual([(m.name, m.type, m.count) for m in obj.modifiers],
                                 [("TwoProps", "ARRAY", 2)])
                self.assertEqual(obj.material_slots[0].link, "OBJECT")
                self.assertIs(obj.material_slots[0].material, material)
                # Reimport in a clean scene with metre units to verify the actual file.
                C.fresh_scene()
                bpy.context.scene.unit_settings.system = "METRIC"
                bpy.context.scene.unit_settings.scale_length = 1.0
                if key == "GODOT":
                    bpy.ops.import_scene.gltf(filepath=str(path))
                else:
                    bpy.ops.import_scene.fbx(filepath=str(path))
                meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
                self.assertEqual(len(meshes), 1)
                imported = meshes[0]
                bpy.context.view_layer.update()
                actual = sorted(set(tuple(round(c, 5) for c in imported.matrix_world @ v.co)
                                    for v in imported.data.vertices))
                self.assertEqual(actual, expected)
                self.assertLess(imported.matrix_world.translation.length, 1e-6)
                imported.data.calc_loop_triangles()
                self.assertEqual(len(imported.data.loop_triangles), 24)
                signed_volume = 0.0
                for triangle in imported.data.loop_triangles:
                    a, b, c = [imported.matrix_world @ imported.data.vertices[i].co
                               for i in triangle.vertices]
                    signed_volume += a.dot(b.cross(c)) / 6.0
                self.assertAlmostEqual(signed_volume, 0.000384, places=8)
                self.assertTrue(any(slot.material and slot.material.name.startswith("OverrideMaterial")
                                    for slot in imported.material_slots))


if __name__ == "__main__":
    unittest.main()
