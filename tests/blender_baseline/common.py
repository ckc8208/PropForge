"""Shared helpers for the PropForge Blender baseline tests.

Runs inside Blender's Python. The prototype is loaded by file path under a
module name other than "__main__", so its register() is NOT called on import.
"""
import hashlib
import importlib.util
import os
import sys
from pathlib import Path

import bpy

REPO = Path(__file__).resolve().parents[2]
PROTOTYPE = REPO / "blender_prop_review_updated.py"
OUTPUT = REPO / "tests" / "_output"
TARGET_VERSION = (5, 3)

_module = None


def load_prototype():
    """Import the prototype once (cached) without registering it."""
    global _module
    if _module is None:
        spec = importlib.util.spec_from_file_location("prop_review_under_test", PROTOTYPE)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _module = mod
    return _module


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def fresh_scene():
    """Empty factory-like state: remove all objects/meshes, no .blend path."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_cube(name="TestCube", size=2.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def save_blend(name):
    """Save the current file under tests/_output/<name>/ and return that folder."""
    folder = OUTPUT / name
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name + ".blend")))
    return folder


def png_size(path):
    """Read width/height from a PNG header without any imaging library."""
    data = Path(path).read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"not a PNG: {path}"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def env_flag(name):
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}
