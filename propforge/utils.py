# SPDX-License-Identifier: GPL-3.0-or-later
"""General utilities: safe names, output folders, mode handling, messages."""

import hashlib
import math
import re
from contextlib import contextmanager
from pathlib import Path

import bpy

from .constants import LOG_PREFIX

def _safe_name(name):
    """Keep normal names; replace Windows-invalid names without collisions."""
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(' .')
    reserved = {"CON", "PRN", "AUX", "NUL"}
    # Win32 also treats superscript 1/2/3 as device-number suffixes.
    # https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file
    reserved.update(f"{prefix}{i}" for prefix in ("COM", "LPT") for i in "123456789¹²³")
    if not clean or clean.split('.')[0].rstrip(' ').upper() in reserved:
        clean = "Prop_" + clean
    if len(clean) > 100:
        clean = clean[:100]
    if clean != name:
        clean += "_" + hashlib.sha256(name.encode('utf-8')).hexdigest()[:8]
    return clean


def _folder(kind, obj, require_saved=True):
    if not bpy.data.filepath:
        if require_saved:
            raise RuntimeError("Save your .blend file first (File > Save As).")
        return None
    folder = Path(bpy.path.abspath("//")) / kind
    if kind == "review" and obj is not None:  # obj=None: the shared //review root (batch summary)
        folder /= _safe_name(obj.name)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _active_mesh(context):
    obj = context.active_object
    if obj is None or obj.type != 'MESH' or not obj.select_get():
        raise RuntimeError("Select a mesh object first. Only the active mesh is processed.")
    if context.mode not in {'OBJECT', 'EDIT_MESH'}:
        raise RuntimeError("Switch to Object Mode or Edit Mode first.")
    return obj


def _meters_per_unit(scene):
    value = scene.unit_settings.scale_length if scene.unit_settings.system != 'NONE' else 1.0
    if not math.isfinite(value) or value <= 0.0:
        raise RuntimeError("The scene's unit scale must be a positive number.")
    return value


@contextmanager
def _object_mode(context):
    """Flush edits, but restore the original mode for render/export."""
    old_mode = context.object.mode if context.object else 'OBJECT'
    if old_mode == 'EDIT':
        bpy.ops.object.mode_set(mode='OBJECT')
    try:
        yield
    finally:
        if old_mode == 'EDIT' and context.object and context.object.mode != 'EDIT':
            bpy.ops.object.mode_set(mode='EDIT')


def _message(context, title, lines, icon='INFO'):
    for line in lines:
        print(LOG_PREFIX, line)
    if context.window and not bpy.app.background:
        saved = tuple(str(line) for line in lines)
        def draw(menu, _context):
            for line in saved:
                menu.layout.label(text=line)
        context.window_manager.popup_menu(draw, title=title, icon=icon)

