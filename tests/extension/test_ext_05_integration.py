"""Integration through the extension's operators + extension build/validate.

PROPFORGE_SKIP_RENDER=1 skips the Cycles render test; PROPFORGE_SKIP_SLOW=1
also skips FBX export and the Blender extension build/validate subprocesses.
"""
import os
import subprocess
import unittest
import zipfile

import bpy

import common_ext as C

REVIEW_FILES = ("01_front.png", "02_back.png", "03_three_quarter.png", "04_top.png",
                "05_silhouette.png", "06_clay_three_quarter.png")


def flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


class _Base(unittest.TestCase):
    def setUp(self):
        self.pkg = C.load_package()
        C.fresh_scene()
        self.obj = C.add_cube(size=2.0)
        self.pkg.register()

    def tearDown(self):
        self.pkg.unregister()

    def assert_clean_state(self):
        self.assertEqual([s.name for s in bpy.data.scenes if "__PropReview" in s.name], [])
        self.assertEqual([o.name for o in bpy.data.objects
                          if o.name.startswith(("__Review", "__PropReview"))], [])


class UVCheckTests(_Base):
    def test_uv_check_selects_faces_and_writes_report(self):
        for item in self.obj.data.uv_layers[0].uv:
            item.vector = (0.5, 0.5)
        folder = C.save_blend("uv_check")
        self.assertEqual(bpy.ops.propforge.uv_check(), {"FINISHED"})
        self.assertTrue((folder / "review" / "TestCube" / "uv_report.txt").is_file())
        report = (folder / "review" / "TestCube" / "uv_report.txt").read_text(encoding="utf-8")
        self.assertTrue(report.startswith("PROPFORGE -- UV CHANNEL 0"))
        self.assertEqual(bpy.context.scene.propforge_last_uv_object, "TestCube")
        self.assertIn("uv_report.txt", bpy.context.scene.propforge_last_action)

    def test_uv_check_without_saved_blend_uses_text_block(self):
        self.assertEqual(bpy.data.filepath, "")
        self.assertEqual(bpy.ops.propforge.uv_check(), {"FINISHED"})
        self.assertIn("UV Review - TestCube", bpy.data.texts)


class ExportTests(_Base):
    def test_export_requires_saved_blend(self):
        self.assertEqual(bpy.data.filepath, "")
        with self.assertRaisesRegex(RuntimeError, "Save your .blend file first"):
            bpy.ops.propforge.export()
        self.assert_clean_state()

    @unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
    def test_fbx_export(self):
        folder = C.save_blend("fbx_export")
        location, mesh_name = tuple(self.obj.location), self.obj.data.name
        self.assertEqual(bpy.ops.propforge.export(), {"FINISHED"})
        fbx = folder / "export" / "TestCube.fbx"
        self.assertTrue(fbx.is_file())
        self.assertTrue(fbx.read_bytes().startswith(b"Kaydara FBX Binary"))
        self.assertEqual((tuple(self.obj.location), self.obj.data.name), (location, mesh_name))
        self.assert_clean_state()


class RenderTests(_Base):
    @unittest.skipIf(flag("PROPFORGE_SKIP_RENDER") or flag("PROPFORGE_SKIP_SLOW"),
                     "render tests skipped")
    def test_review_renders(self):
        folder = C.save_blend("review_render")
        self.assertEqual(bpy.ops.propforge.render(), {"FINISHED"})
        out = folder / "review" / "TestCube"
        for name in REVIEW_FILES:
            self.assertEqual(C.png_size(out / name), (1024, 1024), name)
        info = (out / "info.txt").read_text(encoding="utf-8")
        self.assertTrue(info.startswith("PROPFORGE REVIEW"))
        self.assertIn("200.000000 x 200.000000 x 200.000000", info)
        self.assertIn("Triangle count: 12", info)
        self.assertEqual([p.name for p in out.iterdir() if p.name.startswith(".")], [])
        self.assert_clean_state()


@unittest.skipIf(flag("PROPFORGE_SKIP_SLOW"), "PROPFORGE_SKIP_SLOW set")
class ExtensionBuildTests(unittest.TestCase):
    """Uses Blender's own offline `extension validate/build` commands (no install)."""

    def run_blender(self, *args):
        return subprocess.run(
            [bpy.app.binary_path, "--command", "extension", *args],
            capture_output=True, text=True, timeout=300)

    def test_validate(self):
        proc = self.run_blender("validate", str(C.PACKAGE_DIR))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_build_contains_expected_files(self):
        out = C.OUTPUT / "extension" / "build"
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("propforge-*.zip"):
            old.unlink()
        proc = self.run_blender("build", "--source-dir", str(C.PACKAGE_DIR),
                                "--output-dir", str(out))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        zips = list(out.glob(f"propforge-{C.VERSION}*.zip"))
        self.assertEqual(len(zips), 1, [z.name for z in out.iterdir()])
        names = set(zipfile.ZipFile(zips[0]).namelist())
        self.assertIn("blender_manifest.toml", names)
        self.assertIn("__init__.py", names)
        for module in C.EXPECTED_MODULES:
            self.assertIn(f"{module}.py", names)
        self.assertFalse([n for n in names if "__pycache__" in n or n.endswith(".pyc")])


if __name__ == "__main__":
    unittest.main()
