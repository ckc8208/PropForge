"""Package structure, licensing headers, isolation and prototype integrity."""
import ast
import unittest

import common_ext as C


class StructureTests(unittest.TestCase):
    def py_files(self):
        return sorted(C.PACKAGE_DIR.rglob("*.py"))

    def test_expected_modules_exist(self):
        for name in C.EXPECTED_MODULES:
            self.assertTrue((C.PACKAGE_DIR / f"{name}.py").is_file(), name)

    def test_every_python_file_has_spdx_header(self):
        for path in self.py_files():
            first = path.read_text(encoding="utf-8").splitlines()[0]
            self.assertEqual(first, "# SPDX-License-Identifier: GPL-3.0-or-later", path.name)

    def test_all_files_parse(self):
        for path in self.py_files():
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_extension_does_not_import_prototype(self):
        # AST-based: docstrings/comments may mention the prototype; real imports may not.
        target = "blender_prop_review_updated"

        def hits(name):
            return bool(name) and target in name.split(".")

        for path in self.py_files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                found = []
                if isinstance(node, ast.Import):
                    found = [a.name for a in node.names if hits(a.name)]
                elif isinstance(node, ast.ImportFrom):
                    # `from blender_prop_review_updated import x`, `from x.blender_prop_review_updated import y`
                    # (level>0 is a relative import; module may still name the prototype),
                    # and `from . import blender_prop_review_updated`
                    if hits(node.module):
                        found.append(node.module)
                    found += [a.name for a in node.names if hits(a.name)]
                elif isinstance(node, ast.Call):
                    # dynamic imports: importlib.import_module("...") / __import__("...")
                    fn = node.func
                    fname = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                    if fname in {"import_module", "__import__"} and node.args:
                        arg = node.args[0]
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and hits(arg.value):
                            found.append(arg.value)
                self.assertFalse(found, f"{path.name}:{getattr(node, 'lineno', '?')} imports prototype: {found}")

    def test_no_network_modules(self):
        banned = {"urllib", "http", "socket", "requests", "ftplib", "smtplib", "xmlrpc"}
        for path in self.py_files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module.split(".")[0]]
                self.assertFalse(banned & set(names), f"{path.name}: {names}")

    def test_relative_imports_stay_inside_package(self):
        for path in self.py_files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom) and node.level:
                    self.assertEqual(node.level, 1, path.name)

    def test_pure_modules_do_not_use_blender(self):
        for module in C.PURE_MODULES:
            tree = ast.parse((C.PACKAGE_DIR / f"{module}.py").read_text(encoding="utf-8"))
            roots = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    roots.add(node.module.split(".")[0])
            self.assertFalse({"bpy", "bmesh", "mathutils"} & roots, module)

    def test_original_prototype_unchanged(self):
        expected = C.BASELINE_SHA.read_text(encoding="utf-8").split()[0].upper()
        import hashlib
        actual = hashlib.sha256(C.PROTOTYPE.read_bytes()).hexdigest().upper()
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
