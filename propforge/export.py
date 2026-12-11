# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-destructive static-mesh FBX export for Unreal Engine."""

import math
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .presets import get_preset
from .stage import _snapshot, _temporary_stage
from .utils import _folder, _meters_per_unit, _object_mode, _safe_name

def _transform_mesh(mesh, matrix):
    """Bake the transform and preserve custom corner normals, including mirrors."""
    if any(not math.isfinite(value) for row in matrix for value in row):
        raise RuntimeError("The object has an invalid transform. Fix its location, rotation or scale.")
    determinant = matrix.to_3x3().determinant()
    if not math.isfinite(determinant):
        raise RuntimeError("The object's scale is too large to export. Reduce its scale first.")
    if abs(determinant) < 1.0e-20:
        raise RuntimeError("The object has a zero/near-zero scale. Fix its scale before export.")
    custom = bool(mesh.has_custom_normals)
    saved = None
    if custom:
        normals = [n.vector.copy() for n in mesh.corner_normals]
        saved = [{mesh.loops[i].vertex_index: normals[i] for i in p.loop_indices}
                 for p in mesh.polygons]
    mesh.transform(matrix)
    if determinant < 0.0:
        mesh.flip_normals()
    mesh.update()
    if any(not all(math.isfinite(value) for value in vertex.co) for vertex in mesh.vertices):
        raise RuntimeError("The transformed mesh has invalid coordinates. Reduce its scale before export.")
    if saved is not None:
        normal_matrix = matrix.to_3x3().inverted().transposed()
        values = [(0.0, 0.0, 0.0)] * len(mesh.loops)
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                old = saved[poly.index][mesh.loops[i].vertex_index]
                values[i] = tuple((normal_matrix @ old).normalized())
        mesh.normals_split_custom_set(values)
        mesh.update()


def _exporter_operator(preset):
    name = preset.operator
    try:
        getattr(bpy.ops.export_scene, name).get_rna_type()
    except Exception:
        # This is a bundled Blender module, not a network install.
        try:
            import addon_utils
            addon_utils.enable(preset.addon, default_set=False, persistent=False)
            getattr(bpy.ops.export_scene, name).get_rna_type()
        except Exception as exc:
            raise RuntimeError(f"Enable Blender's bundled {preset.label} exporter "
                               f"({preset.addon}) in Preferences > Add-ons.") from exc
    return getattr(bpy.ops.export_scene, name)


def _fbx_operator():
    return _exporter_operator(get_preset('UNREAL'))


@contextmanager
def _scoped_exporter(preset):
    """Restore the runtime add-on state if obtaining the exporter enables it."""
    import addon_utils
    _, was_loaded = addon_utils.check(preset.addon)
    try:
        yield _exporter_operator(preset)
    finally:
        _, is_loaded = addon_utils.check(preset.addon)
        if is_loaded and not was_loaded:
            addon_utils.disable(preset.addon, default_set=False)


def _export_unreal(context, src):
    return _export_asset(context, src, 'UNREAL')


def _export_asset(context, src, preset_key='UNREAL'):
    """Export `src` with an engine preset (UNREAL, UNITY or GODOT); return the file path."""
    preset = get_preset(preset_key)
    if not bpy.data.filepath:
        raise RuntimeError('Save your .blend file first (File > Save As).')
    unit_scale = _meters_per_unit(context.scene)
    with _scoped_exporter(preset) as operator, _object_mode(context), _temporary_stage(context) as stage:
        required = set(preset.args) | {'filepath'}
        available = set(operator.get_rna_type().properties.keys())
        missing = required - available
        if missing:
            raise RuntimeError(f"This {preset.label} exporter lacks required settings: "
                               + ', '.join(sorted(missing)))
        obj, world_matrix = _snapshot(context, src, stage)
        # Origin becomes (0,0,0), without translating the shape relative to its pivot.
        world_matrix.translation = Vector((0.0, 0.0, 0.0))
        _transform_mesh(obj.data, Matrix.Scale(unit_scale, 4) @ world_matrix)
        obj.matrix_world = Matrix.Identity(4)
        obj.name = _safe_name(src.name) + '_Export'
        stage.scene.unit_settings.system = 'METRIC'
        stage.scene.unit_settings.scale_length = 1.0
        # Preserve object material slot overrides in the temporary FBX object.
        stage.activate()
        stage.layer.objects.active = obj
        obj.select_set(True, view_layer=stage.layer)
        stage.layer.update()
        folder = _folder('export', src)
        if preset.subfolder:
            folder = folder / preset.subfolder
            folder.mkdir(parents=True, exist_ok=True)
        output = folder / (_safe_name(src.name) + preset.extension)
        with tempfile.TemporaryDirectory(prefix='.fbx_', dir=str(folder)) as work:
            staged = Path(work) / output.name
            args = dict(preset.args, filepath=str(staged))
            with context.temp_override(scene=stage.scene, view_layer=stage.layer,
                                       active_object=obj, object=obj,
                                       selected_objects=[obj], selected_editable_objects=[obj]):
                result = operator(**args)
            if 'FINISHED' not in result or not staged.is_file() or staged.stat().st_size == 0:
                raise RuntimeError(f"{preset.extension} export did not finish. "
                                   "No existing file was replaced.")
            os.replace(staged, output)
    return output
