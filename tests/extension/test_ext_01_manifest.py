"""Manifest + licensing checks (no Blender API needed beyond import)."""
import re
import tomllib
import unittest

import common_ext as C

MANIFEST = C.PACKAGE_DIR / "blender_manifest.toml"


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_required_fields(self):
        for key in ("schema_version", "id", "version", "name", "tagline",
                    "maintainer", "type", "blender_version_min", "license"):
            self.assertIn(key, self.m, key)

    def test_identity(self):
        self.assertEqual(self.m["id"], "propforge")
        self.assertEqual(self.m["id"], C.PACKAGE_DIR.name)
        self.assertRegex(self.m["id"], r"^[a-z][a-z0-9_]*$")
        self.assertEqual(self.m["name"], "PropForge")
        self.assertEqual(self.m["version"], C.VERSION)
        self.assertRegex(self.m["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(self.m["type"], "add-on")
        self.assertEqual(self.m["schema_version"], "1.0.0")

    def test_license_is_gpl3_or_later(self):
        self.assertEqual(self.m["license"], ["SPDX:GPL-3.0-or-later"])
        self.assertTrue((C.PACKAGE_DIR / "LICENSE").is_file())
        text = (C.PACKAGE_DIR / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("GNU General Public License", text)
        # The verbatim FSF text has no SPDX tag; check its GPLv3 markers instead.
        self.assertIn("Version 3, 29 June 2007", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)
        self.assertIn("any later version", text)
        root = C.PACKAGE_DIR.parent / "LICENSE"  # repo-root copy must match
        self.assertEqual(root.read_bytes(), (C.PACKAGE_DIR / "LICENSE").read_bytes())

    def test_tagline_rules(self):
        tagline = self.m["tagline"]
        self.assertLessEqual(len(tagline), 64)
        self.assertNotRegex(tagline, r"[.!?,;:]$")

    def test_blender_version_range(self):
        self.assertEqual(self.m["blender_version_min"], "5.3.0")
        self.assertNotIn("blender_version_max", self.m)
        init = (C.PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("_MIN_BLENDER = (5, 3, 0)", init)
        gi = (C.PACKAGE_DIR.parent / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("*.zip", gi.splitlines())  # built zips are never committed

    def test_permissions_declared_and_valid(self):
        perms = self.m.get("permissions", {})
        self.assertIn("files", perms)  # writes next to the .blend
        self.assertNotIn("network", perms)  # no network access is used
        for reason in perms.values():
            self.assertLessEqual(len(reason), 64)
            self.assertFalse(reason.endswith("."))

    def test_no_wheels(self):
        self.assertNotIn("wheels", self.m)  # no external Python packages

    def test_no_bl_info_in_extension(self):
        init = (C.PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^\s*bl_info\s*=", init, re.M))


if __name__ == "__main__":
    unittest.main()
