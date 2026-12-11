"""Shared helpers for the PropForge *extension* regression tests.

Runs inside Blender's Python. The extension package is loaded by file path as
a real package (so its relative imports work) under a private module name; it
is never installed into Blender and nothing in the user's profile is touched.
"""
import importlib.util
import sys
from pathlib import Path

import bpy

REPO = Path(__file__).resolve().parents[2]
PACKAGE_DIR = REPO / "propforge"
PROTOTYPE = REPO / "blender_prop_review_updated.py"
BASELINE_SHA = REPO / "tests" / "baseline_original.sha256"
OUTPUT = REPO / "tests" / "_output"
PKG_NAME = "propforge_ext_under_test"
EXPECTED_MODULES = ("__init__", "constants", "utils", "stage", "render", "uv_geometry",
                    "uv_audit", "export", "operators", "properties", "ui",
                    "settings", "topology_geometry", "topology", "presets", "batch")
VERSION = "0.7.0"
# Modules that must stay importable without Blender's bpy (pure Python logic).
PURE_MODULES = ("uv_geometry", "settings", "topology_geometry", "presets", "batch")

_pkg = None
_proto = None


def load_package():
    """Import the extension package once (cached) without registering it."""
    global _pkg
    if _pkg is None:
        spec = importlib.util.spec_from_file_location(
            PKG_NAME, PACKAGE_DIR / "__init__.py",
            submodule_search_locations=[str(PACKAGE_DIR)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules[PKG_NAME] = mod
        spec.loader.exec_module(mod)
        _pkg = mod
    return _pkg


def submodule(name):
    load_package()
    return importlib.import_module(f"{PKG_NAME}.{name}")


def load_prototype():
    """The untouched prototype, for behaviour-parity comparisons only."""
    global _proto
    if _proto is None:
        spec = importlib.util.spec_from_file_location("prop_review_parity_ref", PROTOTYPE)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _proto = mod
    return _proto


def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_cube(name="TestCube", size=2.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def make_mesh_object(name, verts, faces, edges=()):
    """Linked, selected, active mesh object built from raw data (no validation/cleanup)."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, list(edges), faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def save_blend(name):
    folder = OUTPUT / "extension" / name
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name + ".blend")))
    return folder


def png_size(path):
    data = Path(path).read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"not a PNG: {path}"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
