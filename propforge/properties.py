# SPDX-License-Identifier: GPL-3.0-or-later
"""Scene properties used by the PropForge panel and operators."""

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from .constants import RENDER_SAMPLES, RENDER_SIZE
from .presets import DEFAULT_PRESET, preset_items
from .settings import MAX_RESOLUTION, MAX_SAMPLES, MIN_RESOLUTION, MIN_SAMPLES

PROPS = ('propforge_texture_px', 'propforge_density_tolerance',
         'propforge_last_uv', 'propforge_last_uv_object', 'propforge_last_action',
         # v0.2.0
         'propforge_render_device', 'propforge_resolution', 'propforge_samples',
         'propforge_export_preset',
         'propforge_topology_allow_ngons', 'propforge_topology_allow_open',
         'propforge_topology_merge_distance', 'propforge_topology_triangle_budget', 'propforge_last_topology',
         'propforge_batch_topology', 'propforge_batch_uv', 'propforge_batch_render',
         'propforge_batch_export', 'propforge_last_batch')


def register():
    S = bpy.types.Scene
    S.propforge_texture_px = IntProperty(
        name='Texture (px)', default=2048, min=16, max=32768,
        description='Assumed square UV0 texture size; changes px/m, not density ratios')
    S.propforge_density_tolerance = FloatProperty(
        name='Tolerance (%)', default=25.0, min=0.1, max=99.0, precision=1,
        description='Flag triangle density outside this percentage of the area-weighted median')
    S.propforge_last_uv = StringProperty(default='')
    S.propforge_last_uv_object = StringProperty(default='')
    S.propforge_last_action = StringProperty(default='')

    S.propforge_render_device = EnumProperty(
        name='Device', default='CPU',
        items=[('CPU', 'CPU', 'Render on the CPU (works everywhere)'),
               ('GPU', 'GPU', 'Render on the best available GPU; falls back to CPU if none is found')],
        description='Cycles compute device for review renders')
    S.propforge_resolution = IntProperty(
        name='Resolution', default=RENDER_SIZE, min=MIN_RESOLUTION, max=MAX_RESOLUTION,
        description='Square render size in pixels for every review image')
    S.propforge_samples = IntProperty(
        name='Samples', default=RENDER_SAMPLES, min=MIN_SAMPLES, max=MAX_SAMPLES,
        description='Cycles samples for the shaded and clay renders')
    S.propforge_export_preset = EnumProperty(
        name='Preset', items=preset_items(), default=DEFAULT_PRESET,
        description='Target engine for the export')

    S.propforge_topology_allow_ngons = BoolProperty(
        name='Allow N-gons', default=True,
        description='Do not report faces with five or more sides')
    S.propforge_topology_allow_open = BoolProperty(
        name='Allow open boundaries', default=True,
        description='Do not report open (boundary) edges')
    S.propforge_topology_merge_distance = FloatProperty(
        name='Merge distance (m)', default=1.0e-4, min=0.0, max=1.0, precision=5,
        description='Vertices closer than this many metres are reported as duplicates; 0 disables')
    S.propforge_topology_triangle_budget = IntProperty(
        name='Triangle budget', default=0, min=0, max=1000000000,
        description='Warn when the evaluated mesh exceeds this triangle count; 0 disables')
    S.propforge_last_topology = StringProperty(default='')

    for key, label, default in (('topology', 'Topology check', True), ('uv', 'UV check', True),
                                ('render', 'Review renders', False), ('export', 'Export', False)):
        setattr(S, 'propforge_batch_' + key,
                BoolProperty(name=label, default=default,
                             description=f'Include {label.lower()} in batch processing'))
    S.propforge_last_batch = StringProperty(default='')


def unregister():
    for name in PROPS:
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)
