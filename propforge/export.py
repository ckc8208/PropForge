# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-destructive static-mesh FBX export for Unreal Engine."""

import os
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .stage import _snapshot, _temporary_stage
from .utils import _folder, _meters_per_unit, _object_mode, _safe_name

def _transform_mesh(mesh, matrix):
    """Bake the transform and preserve custom corner normals, including mirrors."""
    if abs(matrix.to_3x3().determinant()) < 1.0e-20:
        raise RuntimeError("The object has a zero/near-zero scale. Fix its scale before export.")
    custom = bool(mesh.has_custom_normals)
    saved = None
    if custom:
        normals = [n.vector.copy() for n in mesh.corner_normals]
        saved = [{mesh.loops[i].vertex_index: normals[i] for i in p.loop_indices}
                 for p in mesh.polygons]
    mesh.transform(matrix)
    if matrix.to_3x3().determinant() < 0.0:
        mesh.flip_normals()
    mesh.update()
    if saved is not None:
        normal_matrix = matrix.to_3x3().inverted().transposed()
        values = [(0.0, 0.0, 0.0)] * len(mesh.loops)
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                old = saved[poly.index][mesh.loops[i].vertex_index]
                values[i] = tuple((normal_matrix @ old).normalized())
        mesh.normals_split_custom_set(values)
        mesh.update()


def _fbx_operator():
    try:
        bpy.ops.export_scene.fbx.get_rna_type()
    except Exception:
        # This is Blender's bundled FBX module, not a network install.
        try:
            import addon_utils
            addon_utils.enable('io_scene_fbx', default_set=False, persistent=False)
            bpy.ops.export_scene.fbx.get_rna_type()
        except Exception as exc:
            raise RuntimeError("Enable Blender's bundled FBX (Legacy) / FBX exporter in Preferences > Add-ons.") from exc
    return bpy.ops.export_scene.fbx


def _export_unreal(context, src):
    folder = _folder('export', src)
    output = folder / (_safe_name(src.name) + '.fbx')
    unit_scale = _meters_per_unit(context.scene)
    operator = _fbx_operator()
    with _object_mode(context), _temporary_stage(context) as stage:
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
        with tempfile.TemporaryDirectory(prefix='.fbx_', dir=str(folder)) as work:
            staged = Path(work) / output.name
            args = dict(filepath=str(staged), check_existing=False,
                        use_selection=True, object_types={'MESH'},
                        global_scale=1.0, apply_unit_scale=True,
                        apply_scale_options='FBX_SCALE_UNITS',
                        axis_forward='-Y', axis_up='Z',
                        use_space_transform=True, bake_space_transform=True,
                        use_mesh_modifiers=False, mesh_smooth_type='FACE',
                        use_triangles=True, use_tspace=False,
                        bake_anim=False, add_leaf_bones=False,
                        path_mode='STRIP', embed_textures=False,
                        use_custom_props=False)
            required = set(args)
            available = set(operator.get_rna_type().properties.keys())
            missing = required - available
            if missing:
                raise RuntimeError("This FBX exporter lacks required settings: " + ', '.join(sorted(missing)))
            with context.temp_override(scene=stage.scene, view_layer=stage.layer,
                                       active_object=obj, object=obj,
                                       selected_objects=[obj], selected_editable_objects=[obj]):
                result = operator(**args)
            if 'FINISHED' not in result or not staged.is_file() or staged.stat().st_size == 0:
                raise RuntimeError("FBX export did not finish. No existing FBX was replaced.")
            os.replace(staged, output)
    return output
