# SPDX-License-Identifier: GPL-3.0-or-later
"""PropForge: review renders, UV0 audit, topology checks and static-mesh export
(Unreal, Unity, Godot), with batch processing.

Blender extension (see blender_manifest.toml). Derived from the PropForge
single-file prototype ``blender_prop_review_updated.py``; see README/LICENSE.

No ``bl_info``: extensions take their metadata from the manifest only.
"""

import bpy

from . import operators, properties, ui

_CLASSES = operators.CLASSES + ui.CLASSES
_MIN_BLENDER = (5, 3, 0)


def _unregister_classes():
    for cls in reversed(_CLASSES):
        old = getattr(bpy.types, cls.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)


def unregister():
    _unregister_classes()
    properties.unregister()


def register():
    if bpy.app.version < _MIN_BLENDER:
        raise RuntimeError('PropForge needs Blender 5.3 or newer.')
    unregister()  # Safe to register twice: no duplicate panel/classes/properties.
    properties.register()
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    print('[PropForge] Ready: 3D Viewport > N > PropForge')
