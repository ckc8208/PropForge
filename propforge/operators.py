# SPDX-License-Identifier: GPL-3.0-or-later
"""PropForge operators: review renders, UV check, Unreal export."""

import traceback

import bpy

from .batch import STEP_ORDER, format_batch_summary, run_batch
from .export import _export_asset, _export_unreal
from .presets import get_preset, output_relative_path
from .render import _clipping_line, _clipping_summary, _review_renders
from .settings import settings_from_scene
from .topology import _check_topology
from .uv_audit import (_audit_uv, _capture_edit_history, _capture_selection,
                       _format_uv_report, _restore_edit_history,
                       _restore_selection, _select_problem_faces)
from .utils import _active_mesh, _folder, _message, _safe_name


def _write_report(src, filename, text):
    """Write a report next to the .blend. Return its //-relative path, or None if unsaved."""
    folder = _folder('review', src, require_saved=False)
    if not folder:
        return None
    (folder / filename).write_text(text, encoding='utf-8')
    return '//review/' + _safe_name(src.name) + '/' + filename


class _MeshButton:
    @classmethod
    def poll(cls, context):
        obj = getattr(context, 'active_object', None)
        return bool(obj and obj.type == 'MESH' and getattr(context, 'mode', None) in {'OBJECT', 'EDIT_MESH'})


class PROPFORGE_OT_render(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.render'
    bl_label = 'Review Renders'
    bl_description = 'Render four views, silhouette and matte clay; save info.txt with asset stats and clipping checks'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            settings = settings_from_scene(original_scene)
            device = {}
            folder, clipping = _review_renders(context, src, settings, device)
            summary = _clipping_summary(clipping)
            passed = all(result['passed'] for result in clipping)
            note = (' ' + device['note']) if device.get('note') else ''
            original_scene.propforge_last_action = (
                'Saved 6 PNGs + info.txt in //review/' + _safe_name(src.name) + '. ' + summary + note)
            self.report({'INFO'} if passed else {'WARNING'}, summary + note + ' Saved: ' + str(folder))
            _message(context, 'Review renders saved',
                     [f'6 PNGs, {settings.resolution} x {settings.resolution} + info.txt, '
                      f'{settings.samples} samples, {device.get("device", "CPU")}', summary] +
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
        old_mode = context.object.mode if context.object else 'OBJECT'
        completed = False
        selection_state = None
        edit_history = None
        scene = context.scene
        old_status = (scene.propforge_last_uv, scene.propforge_last_uv_object,
                      scene.propforge_last_action)
        try:
            src = _active_mesh(context)
            if src.library or src.data.library:
                raise RuntimeError('Make the linked mesh local before selecting its UV problem faces.')
            if context.object.mode == 'EDIT':
                edit_history = _capture_edit_history(context)
                bpy.ops.object.mode_set(mode='OBJECT')
            scene = context.scene
            size = scene.propforge_texture_px
            tolerance = scene.propforge_density_tolerance
            wm.progress_begin(0, 100)
            started = True
            result = _audit_uv(src, scene, size, tolerance,
                               progress=lambda fraction: wm.progress_update(fraction * 100))
            summary, report = _format_uv_report(src, result, size, tolerance, include_metrics=True)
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
            selection_state = _capture_selection(context, src, old_mode)
            _select_problem_faces(context, src, result['selected'])
            scene.propforge_last_action = path_line
            self.report({'INFO'}, f"UV Check: {len(result['selected'])} faces selected. " + path_line)
            _message(context, 'UV Check', summary + [path_line],
                     'ERROR' if result['selected'] else 'INFO')
            completed = True
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if started:
                wm.progress_end()
            if not completed:
                (scene.propforge_last_uv, scene.propforge_last_uv_object,
                 scene.propforge_last_action) = old_status
                if selection_state is not None:
                    _restore_selection(context, src, selection_state)
                elif old_mode == 'EDIT' and context.object and context.object.mode != 'EDIT':
                    bpy.ops.object.mode_set(mode='EDIT')
                if edit_history is not None and context.mode == 'EDIT_MESH':
                    _restore_edit_history(edit_history)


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


class PROPFORGE_OT_topology_check(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.topology_check'
    bl_label = 'Topology Check'
    bl_description = ('Validate the evaluated mesh: non-manifold edges, degenerate faces, winding, '
                      'loose and duplicate geometry, n-gons and open edges')

    def execute(self, context):
        try:
            src = _active_mesh(context)
            scene = context.scene
            outcome = _check_topology(
                context, src, scene.propforge_topology_allow_ngons,
                scene.propforge_topology_allow_open, scene.propforge_topology_merge_distance,
                scene.propforge_topology_triangle_budget)
            name = 'Topology Review - ' + src.name
            text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
            text.clear()
            text.write(outcome['report'])
            path_line = 'Full report: Text Editor > ' + text.name
            try:
                saved = _write_report(src, 'topology_report.txt', outcome['report'])
                if saved:
                    path_line = 'Full report: ' + saved
            except OSError as exc:
                self.report({'WARNING'}, str(exc))
            scene.propforge_last_topology = src.name + '\n' + '\n'.join(outcome['summary'])
            scene.propforge_last_action = path_line
            self.report({'INFO'} if outcome['passed'] else {'WARNING'}, outcome['summary'][0] + '. ' + path_line)
            _message(context, 'Topology Check', outcome['summary'] + [path_line],
                     'INFO' if outcome['passed'] else 'ERROR')
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class PROPFORGE_OT_export_preset(_MeshButton, bpy.types.Operator):
    bl_idname = 'propforge.export_preset'
    bl_label = 'Export'
    bl_description = 'Export the active mesh for the engine chosen in the Export preset (Unreal, Unity or Godot)'

    def execute(self, context):
        try:
            src = _active_mesh(context)
            original_scene = context.scene
            preset = get_preset(original_scene.propforge_export_preset)
            output = _export_asset(context, src, preset.key)
            original_scene.propforge_last_action = 'Saved //export/' + output_relative_path(
                preset, _safe_name(src.name))
            self.report({'INFO'}, f'{preset.label} export saved: {output}')
            _message(context, f'{preset.label} export', [str(output), *preset.notes,
                     'Static mesh only. Original object unchanged.'])
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def _selected_meshes(context):
    return sorted((o for o in context.selected_objects if o.type == 'MESH'), key=lambda o: o.name)


def _check_output_names(names, steps=STEP_ORDER, scene_names=()):
    """Reject ambiguous portable paths before a batch writes any object output."""
    seen = {}
    for name in names:
        key = _safe_name(name).casefold()
        if key == 'batch_summary.txt' and any(step in steps for step in ('topology', 'uv', 'render')):
            raise RuntimeError(
                f'Output name collision: "{name}" conflicts with the batch summary file. '
                'Rename the object before processing the batch.')
        if key in seen:
            raise RuntimeError(
                f'Output name collision: "{seen[key]}" and "{name}". '
                'Rename one object before processing the batch.')
        seen[key] = name
    selected_names = set(names)
    for name in scene_names:
        if name in selected_names:
            continue
        selected = seen.get(_safe_name(name).casefold())
        if selected is not None:
            raise RuntimeError(
                f'Output name collision: "{selected}" and "{name}". '
                'Rename one object before processing the batch.')


def _batch_step(context, obj, step):
    """Run one PropForge step on `obj` (already the active object). Return (ok, detail)."""
    scene = context.scene
    if step == 'topology':
        outcome = _check_topology(
            context, obj, scene.propforge_topology_allow_ngons,
            scene.propforge_topology_allow_open, scene.propforge_topology_merge_distance,
            scene.propforge_topology_triangle_budget)
        _write_report(obj, 'topology_report.txt', outcome['report'])
        detail = '; '.join(outcome['summary'][1:]) or 'no issues'
        return outcome['passed'], detail
    if step == 'uv':
        size, tolerance = scene.propforge_texture_px, scene.propforge_density_tolerance
        result = _audit_uv(obj, scene, size, tolerance)
        _, report = _format_uv_report(obj, result, size, tolerance, include_metrics=True)
        _write_report(obj, 'uv_report.txt', report)
        count = len(result['selected'])
        return count == 0, (f'{count} problem faces; batch treats all findings, '
                            'including advisories, as failed' if count else 'no problem faces')
    if step == 'render':
        settings = settings_from_scene(scene)
        device = {}
        _, clipping = _review_renders(context, obj, settings, device)
        return all(r['passed'] for r in clipping), _clipping_summary(clipping)
    if step == 'export':
        preset = get_preset(scene.propforge_export_preset)
        output = _export_asset(context, obj, preset.key)
        return True, f'{preset.label}: {output}'
    raise ValueError('Unknown batch step ' + step)


class PROPFORGE_OT_batch(bpy.types.Operator):
    bl_idname = 'propforge.batch'
    bl_label = 'Process Selected'
    bl_description = ('Run the ticked steps (topology, UV, renders, export) on every selected mesh; '
                      'one failure does not stop the rest')

    @classmethod
    def poll(cls, context):
        return getattr(context, 'mode', None) in {'OBJECT', 'EDIT_MESH'} and any(
            o.type == 'MESH' for o in getattr(context, 'selected_objects', ()))

    def execute(self, context):
        wm = context.window_manager
        scene = context.scene
        started = False
        view_layer = context.view_layer
        old_active = view_layer.objects.active
        old_selected = [o.name for o in context.selected_objects]
        old_mode = context.object.mode if context.object else 'OBJECT'
        selection_changed = False
        try:
            steps = [s for s in STEP_ORDER if getattr(scene, 'propforge_batch_' + s)]
            if not steps:
                raise RuntimeError('Tick at least one batch step.')
            if any(s in steps for s in ('render', 'export')) and not bpy.data.filepath:
                raise RuntimeError('Save your .blend file first (File > Save As).')
            targets = [o.name for o in _selected_meshes(context)]
            if bpy.data.filepath:
                _check_output_names(targets, steps,
                                    (o.name for o in scene.objects if o.type == 'MESH'))
            if context.object and context.object.mode == 'EDIT':
                bpy.ops.object.mode_set(mode='OBJECT')
            selection_changed = True
            wm.progress_begin(0, 100)
            started = True

            def runner(name, step):
                obj = bpy.data.objects[name]
                for other in list(context.selected_objects):
                    other.select_set(False)
                obj.select_set(True)
                view_layer.objects.active = obj
                return _batch_step(context, obj, step)

            results = run_batch(targets, steps, runner,
                                progress=lambda fraction: wm.progress_update(fraction * 100))
            report = format_batch_summary(results, steps)
            text = bpy.data.texts.get('PropForge Batch') or bpy.data.texts.new('PropForge Batch')
            text.clear()
            text.write(report)
            line = 'Full report: Text Editor > ' + text.name
            if bpy.data.filepath:
                try:
                    (_folder('review', None) / 'batch_summary.txt').write_text(report, encoding='utf-8')
                    line = 'Full report: //review/batch_summary.txt'
                except OSError as exc:
                    self.report({'WARNING'}, str(exc))
            failed = [r for r in results if not r['ok']]
            scene.propforge_last_batch = (
                f'{len(results) - len(failed)}/{len(results)} objects passed.\n' + line)
            scene.propforge_last_action = line
            self.report({'WARNING'} if failed else {'INFO'},
                        f'Batch: {len(results) - len(failed)}/{len(results)} passed. ' + line)
            return {'FINISHED'}
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if started:
                wm.progress_end()
            if selection_changed:
                for other in list(context.selected_objects):
                    other.select_set(False)
                for name in old_selected:
                    if name in bpy.data.objects:
                        bpy.data.objects[name].select_set(True)
                view_layer.objects.active = old_active
                if old_mode == 'EDIT' and old_active and old_active.mode != 'EDIT':
                    bpy.ops.object.mode_set(mode='EDIT')


CLASSES = (PROPFORGE_OT_render, PROPFORGE_OT_uv_check, PROPFORGE_OT_export,
           PROPFORGE_OT_topology_check, PROPFORGE_OT_export_preset, PROPFORGE_OT_batch)
