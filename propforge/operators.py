# SPDX-License-Identifier: GPL-3.0-or-later
"""PropForge operators: review renders, UV check, Unreal export."""

import traceback

import bpy

from .export import _export_unreal
from .render import _clipping_line, _clipping_summary, _review_renders
from .uv_audit import _audit_uv, _format_uv_report, _select_problem_faces
from .utils import _active_mesh, _folder, _message, _safe_name


class _MeshButton:
    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return bool(obj and obj.type == 'MESH' and context.mode in {'OBJECT', 'EDIT_MESH'})


class PROPFORGE_OT_render(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.render'
    bl_label = 'Review Renders'
    bl_description = 'Render four views, silhouette and matte clay; save info.txt with asset stats and clipping checks'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            folder, clipping = _review_renders(context, src)
            summary = _clipping_summary(clipping)
            passed = all(result['passed'] for result in clipping)
            original_scene.propforge_last_action = (
                'Saved 6 PNGs + info.txt in //review/' + _safe_name(src.name) + '. ' + summary)
            self.report({'INFO'} if passed else {'WARNING'}, summary + ' Saved: ' + str(folder))
            _message(context, 'Review renders saved',
                     ['6 PNGs, 1024 x 1024 + info.txt', summary] +
                     [_clipping_line(result) for result in clipping] + [str(folder)],
                     'INFO' if passed else 'ERROR')
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class PROPFORGE_OT_uv_check(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.uv_check'
    bl_label = 'UV Check'
    bl_description = 'Audit original mesh UV0, report issues and select their faces (Ctrl+Z to undo selection)'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        wm = context.window_manager
        started = False
        try:
            src = _active_mesh(context)
            if src.library or src.data.library:
                raise RuntimeError('Make the linked mesh local before selecting its UV problem faces.')
            if context.object.mode == 'EDIT':
                bpy.ops.object.mode_set(mode='OBJECT')
            scene = context.scene
            size = scene.propforge_texture_px
            tolerance = scene.propforge_density_tolerance
            wm.progress_begin(0, 100)
            started = True
            result = _audit_uv(src, scene, size, tolerance,
                               progress=lambda fraction: wm.progress_update(fraction * 100))
            summary, report = _format_uv_report(src, result, size, tolerance)
            name = 'UV Review - ' + src.name
            text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
            text.clear()
            text.write(report)
            scene.propforge_last_uv = '\n'.join(summary[1:])
            scene.propforge_last_uv_object = src.name
            path_line = 'Full report: Text Editor > ' + text.name
            try:
                folder = _folder('review', src, require_saved=False)
                if folder:
                    (folder / 'uv_report.txt').write_text(report, encoding='utf-8')
                    path_line = 'Full report: //review/' + _safe_name(src.name) + '/uv_report.txt'
            except OSError as exc:
                path_line = 'Disk write failed; full report is in Blender Text Editor.'
                self.report({'WARNING'}, str(exc))
            _select_problem_faces(context, src, result['selected'])
            scene.propforge_last_action = path_line
            self.report({'INFO'}, f"UV Check: {len(result['selected'])} faces selected. " + path_line)
            _message(context, 'UV Check', summary + [path_line],
                     'ERROR' if result['selected'] else 'INFO')
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if started:
                wm.progress_end()


class PROPFORGE_OT_export(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.export'
    bl_label = 'Export to Unreal'
    bl_description = 'Export active mesh as static FBX, preserving original mesh, modifiers and pivot'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            output = _export_unreal(context, src)
            original_scene.propforge_last_action = 'Saved //export/' + output.name
            self.report({'INFO'}, 'FBX saved: ' + str(output))
            _message(context, 'FBX exported', [str(output),
                     'UE: Scale 1; Convert Scene and Scene Unit ON.',
                     'Force Front XAxis OFF; Import Normals.',
                     'Static mesh only. Original object unchanged.'])
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


CLASSES = (PROPFORGE_OT_render, PROPFORGE_OT_uv_check, PROPFORGE_OT_export)
