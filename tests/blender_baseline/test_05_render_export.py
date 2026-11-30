"""Integration: review renders (Cycles, CPU) and FBX export (slow).

Set PROPFORGE_SKIP_RENDER=1 to skip the render test only.
"""
import unittest

import bpy

import common

REVIEW_FILES = ("01_front.png", "02_back.png", "03_three_quarter.png", "04_top.png",
                "05_silhouette.png", "06_clay_three_quarter.png")


class _Base(unittest.TestCase):
    def setUp(self):
        self.pr = common.load_prototype()
        common.fresh_scene()
        self.obj = common.add_cube(size=2.0)
        self.pr.register()

    def tearDown(self):
        self.pr.unregister()

    def assert_clean_state(self, location_before, mesh_name_before):
        self.assertEqual(tuple(self.obj.location), location_before)
        self.assertEqual(self.obj.data.name, mesh_name_before)
        self.assertEqual([s.name for s in bpy.data.scenes if "__PropReview" in s.name], [])
        self.assertEqual([o.name for o in bpy.data.objects if o.name.startswith("__Review")
                          or o.name.startswith("__PropReview")], [])


class ReviewRenderTests(_Base):
    @unittest.skipIf(common.env_flag("PROPFORGE_SKIP_RENDER"), "PROPFORGE_SKIP_RENDER set")
    def test_review_renders(self):
        folder = common.save_blend("review_render")
        before = (tuple(self.obj.location), self.obj.data.name)
        self.assertEqual(bpy.ops.prop_review.render(), {"FINISHED"})
        out = folder / "review" / "TestCube"
        for name in REVIEW_FILES:
            path = out / name
            self.assertTrue(path.is_file(), name)
            self.assertEqual(common.png_size(path), (1024, 1024), name)
        info = (out / "info.txt").read_text(encoding="utf-8")
        self.assertIn("200.000000 x 200.000000 x 200.000000", info)  # 2 m cube in cm
        self.assertIn("Triangle count: 12", info)
        self.assertEqual([p.name for p in out.iterdir() if p.name.startswith(".")], [],
                         "temporary staging folders must be cleaned up")
        self.assert_clean_state(*before)


class FBXExportTests(_Base):
    def test_fbx_export(self):
        folder = common.save_blend("fbx_export")
        before = (tuple(self.obj.location), self.obj.data.name)
        self.assertEqual(bpy.ops.prop_review.export(), {"FINISHED"})
        fbx = folder / "export" / "TestCube.fbx"
        self.assertTrue(fbx.is_file())
        self.assertGreater(fbx.stat().st_size, 0)
        self.assertTrue(fbx.read_bytes().startswith(b"Kaydara FBX Binary"))
        self.assert_clean_state(*before)

    def test_export_requires_saved_blend(self):
        # fresh_scene() leaves the session without a file path.
        self.assertEqual(bpy.data.filepath, "")
        # Blender 5.3: an operator that reports ERROR and returns CANCELLED makes
        # bpy.ops raise RuntimeError carrying the report message.
        files_before = sorted(common.OUTPUT.rglob("*")) if common.OUTPUT.exists() else []
        fbx_calls = []
        original = self.pr._fbx_operator
        self.pr._fbx_operator = lambda *a, **k: fbx_calls.append(1) or original(*a, **k)
        try:
            with self.assertRaisesRegex(RuntimeError, "Save your .blend file first"):
                bpy.ops.prop_review.export()
        finally:
            self.pr._fbx_operator = original
        # No export happened: the FBX exporter was never reached, no files were written.
        self.assertEqual(fbx_calls, [])
        self.assertEqual(sorted(common.OUTPUT.rglob("*")) if common.OUTPUT.exists() else [],
                         files_before)
        self.assertEqual(bpy.data.filepath, "")
        self.assert_clean_state(tuple(self.obj.location), self.obj.data.name)
