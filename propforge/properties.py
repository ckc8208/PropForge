# SPDX-License-Identifier: GPL-3.0-or-later
"""Scene properties used by the PropForge panel and operators."""

import bpy
from bpy.props import FloatProperty, IntProperty, StringProperty

PROPS = ('propforge_texture_px', 'propforge_density_tolerance',
         'propforge_last_uv', 'propforge_last_uv_object', 'propforge_last_action')


def register():
    bpy.types.Scene.propforge_texture_px = IntProperty(
        name='Texture (px)', default=2048, min=16, max=32768,
        description='Assumed square UV0 texture size; changes px/m, not density ratios')
    bpy.types.Scene.propforge_density_tolerance = FloatProperty(
        name='Tolerance (%)', default=25.0, min=0.1, max=99.0, precision=1,
        description='Flag triangle density outside this percentage of the area-weighted median')
    bpy.types.Scene.propforge_last_uv = StringProperty(default='')
    bpy.types.Scene.propforge_last_uv_object = StringProperty(default='')
    bpy.types.Scene.propforge_last_action = StringProperty(default='')


def unregister():
    for name in PROPS:
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)
