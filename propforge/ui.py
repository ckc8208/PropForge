# SPDX-License-Identifier: GPL-3.0-or-later
"""PropForge sidebar (3D Viewport > N > PropForge): one header panel + sections."""

import textwrap

import bpy


def _wrapped(layout, context, text, icon='NONE'):
    width = max(20, int(context.region.width / 7))
    for i, line in enumerate(textwrap.wrap(text, width=width)):
        layout.label(text=line, icon=icon if i == 0 else 'NONE')


def _result_box(layout, text):
    box = layout.box()
    for line in text.splitlines():
        box.label(text=line)
    return box


def _single_action_hint(context, require_saved=False):
    obj = context.active_object
    if not obj or obj.type != 'MESH' or not obj.select_get():
        return 'Select an active mesh.'
    if getattr(context, 'mode', None) not in {'OBJECT', 'EDIT_MESH'}:
        return 'Switch to Object or Edit Mode.'
    if require_saved and not bpy.data.filepath:
        return 'Save .blend before this operation.'
    return ''


def _cached_result_hint(layout, context, name):
    obj = context.active_object
    if obj and obj.type == 'MESH' and obj.name != name:
        layout.label(text='Result is for a different object.', icon='INFO')
    layout.label(text='Recheck after editing.', icon='INFO')


class PROPFORGE_PT_panel(bpy.types.Panel):
    bl_label = 'PropForge'
    bl_idname = 'PROPFORGE_PT_panel'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'PropForge'

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        obj = context.active_object
        layout.label(text='Active: ' + (obj.name if obj and obj.type == 'MESH' else '(select a mesh)'),
                     icon='OBJECT_DATA')
        if not bpy.data.filepath:
            layout.label(text='Save .blend for renders/export.', icon='ERROR')
        layout.label(text='Front: -Y     Up: +Z')
        if scene.propforge_last_action:
            box = layout.box()
            _wrapped(box, context, scene.propforge_last_action, 'INFO')


class _Section:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'PropForge'
    bl_parent_id = 'PROPFORGE_PT_panel'


class PROPFORGE_PT_render(_Section, bpy.types.Panel):
    bl_label = 'Review Render'
    bl_idname = 'PROPFORGE_PT_render'

    def draw(self, context):
        layout, scene = self.layout, context.scene
        col = layout.column(align=True)
        col.prop(scene, 'propforge_render_device', expand=True)
        col.prop(scene, 'propforge_resolution')
        col.prop(scene, 'propforge_samples')
        hint = _single_action_hint(context, require_saved=True)
        if hint:
            layout.label(text=hint, icon='INFO')
        row = layout.row()
        row.scale_y = 1.4
        row.enabled = not hint
        row.operator('propforge.render', icon='RENDER_STILL')


class PROPFORGE_PT_topology(_Section, bpy.types.Panel):
    bl_label = 'Topology'
    bl_idname = 'PROPFORGE_PT_topology'

    def draw(self, context):
        layout, scene = self.layout, context.scene
        col = layout.column(align=True)
        col.prop(scene, 'propforge_topology_allow_ngons')
        col.prop(scene, 'propforge_topology_allow_open')
        col.prop(scene, 'propforge_topology_merge_distance')
        col.prop(scene, 'propforge_topology_triangle_budget')
        row = layout.row()
        row.scale_y = 1.4
        row.operator('propforge.topology_check', icon='MESH_DATA')
        if scene.propforge_last_topology:
            name, _, rest = scene.propforge_last_topology.partition('\n')
            box = _result_box(layout, rest)
            box.label(text='Object: ' + name, icon='INFO')
            _cached_result_hint(box, context, name)


class PROPFORGE_PT_uv(_Section, bpy.types.Panel):
    bl_label = 'UV Check'
    bl_idname = 'PROPFORGE_PT_uv'

    def draw(self, context):
        layout, scene = self.layout, context.scene
        col = layout.column(align=True)
        col.prop(scene, 'propforge_texture_px', text='Texture (px)')
        col.prop(scene, 'propforge_density_tolerance', text='Tolerance (%)')
        row = layout.row()
        row.scale_y = 1.4
        row.operator('propforge.uv_check', icon='UV')
        if scene.propforge_last_uv:
            box = layout.box()
            box.label(text='Last UV check: ' + scene.propforge_last_uv_object)
            for line in scene.propforge_last_uv.splitlines():
                box.label(text=line)
            _cached_result_hint(box, context, scene.propforge_last_uv_object)


class PROPFORGE_PT_export(_Section, bpy.types.Panel):
    bl_label = 'Export'
    bl_idname = 'PROPFORGE_PT_export'

    def draw(self, context):
        layout, scene = self.layout, context.scene
        layout.prop(scene, 'propforge_export_preset', text='Engine')
        hint = _single_action_hint(context, require_saved=True)
        if hint:
            layout.label(text=hint, icon='INFO')
        row = layout.row()
        row.scale_y = 1.4
        row.enabled = not hint
        row.operator('propforge.export_preset', icon='EXPORT')


class PROPFORGE_PT_batch(_Section, bpy.types.Panel):
    bl_label = 'Batch'
    bl_idname = 'PROPFORGE_PT_batch'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout, scene = self.layout, context.scene
        count = sum(1 for o in context.selected_objects if o.type == 'MESH')
        layout.label(text=f'{count} selected mesh object(s)')
        col = layout.column(align=True)
        keys = ('topology', 'uv', 'render', 'export')
        for key in keys:
            col.prop(scene, 'propforge_batch_' + key)
        selected_steps = {key for key in keys if getattr(scene, 'propforge_batch_' + key)}
        if not count:
            hint = 'Select a mesh to process.'
        elif getattr(context, 'mode', None) not in {'OBJECT', 'EDIT_MESH'}:
            hint = 'Switch to Object or Edit Mode.'
        elif not selected_steps:
            hint = 'Select at least one batch step.'
        elif not bpy.data.filepath and selected_steps.intersection({'render', 'export'}):
            hint = 'Save .blend for selected batch steps.'
        else:
            hint = ''
        if hint:
            layout.label(text=hint, icon='INFO')
        row = layout.row()
        row.scale_y = 1.4
        row.enabled = not hint
        row.operator('propforge.batch', icon='PLAY')
        if scene.propforge_last_batch:
            _result_box(layout, scene.propforge_last_batch)


CLASSES = (PROPFORGE_PT_panel, PROPFORGE_PT_render, PROPFORGE_PT_topology,
           PROPFORGE_PT_uv, PROPFORGE_PT_export, PROPFORGE_PT_batch)
