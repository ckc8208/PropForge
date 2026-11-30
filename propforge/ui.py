# SPDX-License-Identifier: GPL-3.0-or-later
"""PropForge sidebar panel (3D Viewport > N > PropForge)."""

import textwrap

import bpy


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
        layout.label(text='Active: ' + (obj.name if obj and obj.type == 'MESH' else '(select a mesh)'))
        if not bpy.data.filepath:
            layout.label(text='Save .blend for renders/export.', icon='ERROR')
        layout.label(text='Front: -Y     Up: +Z')
        column = layout.column(align=True)
        column.scale_y = 1.4
        column.operator('propforge.render', icon='RENDER_STILL')
        column.operator('propforge.uv_check', icon='UV')
        column.operator('propforge.export', icon='EXPORT')
        box = layout.box()
        box.label(text='UV density assumptions')
        box.prop(scene, 'propforge_texture_px', text='Texture (px)')
        box.prop(scene, 'propforge_density_tolerance', text='Tolerance (%)')
        if scene.propforge_last_uv:
            box = layout.box()
            box.label(text='Last UV check: ' + scene.propforge_last_uv_object)
            for line in scene.propforge_last_uv.splitlines():
                box.label(text=line)
            box.label(text='Recheck after editing.', icon='INFO')
        if scene.propforge_last_action:
            box = layout.box()
            # Wrap status to fit typical sidebar widths, without extra buttons.
            width = max(20, int(context.region.width / 7))
            for line in textwrap.wrap(scene.propforge_last_action, width=width):
                box.label(text=line)


CLASSES = (PROPFORGE_PT_panel,)
