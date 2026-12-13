# SPDX-License-Identifier: GPL-3.0-or-later
"""Export presets for Unreal Engine, Unity and Godot (pure data, no bpy).

All presets receive the same staged mesh: transforms baked, pivot at the world
origin, scene unit scale converted to metres. Only the exporter arguments,
file extension and output sub-folder differ.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ExportPreset:
    key: str
    label: str
    operator: str          # bpy.ops.export_scene.<operator>
    addon: str             # bundled add-on module that provides it
    extension: str
    subfolder: str         # '' = //export/ (v0.1.0 Unreal location)
    args: dict = field(default_factory=dict)
    notes: tuple = ()


_FBX_COMMON = dict(
    check_existing=False, use_selection=True, object_types={'MESH'},
    global_scale=1.0, apply_unit_scale=True,
    use_space_transform=True, bake_space_transform=True,
    use_mesh_modifiers=False, mesh_smooth_type='FACE',
    use_triangles=True, use_tspace=False,
    bake_anim=False, add_leaf_bones=False,
    path_mode='STRIP', embed_textures=False, use_custom_props=False)

PRESETS = {
    # Identical to the v0.1.0 export arguments.
    'UNREAL': ExportPreset(
        'UNREAL', 'Unreal Engine', 'fbx', 'io_scene_fbx', '.fbx', '',
        dict(_FBX_COMMON, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z'),
        ('UE: Scale 1; Convert Scene and Scene Unit ON.',
         'Force Front XAxis OFF; Import Normals.')),
    'UNITY': ExportPreset(
        'UNITY', 'Unity', 'fbx', 'io_scene_fbx', '.fbx', 'Unity',
        dict(_FBX_COMMON, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y'),
        ('Unity: Model Importer scale factor 1; Convert Units ON.',)),
    'GODOT': ExportPreset(
        'GODOT', 'Godot', 'gltf', 'io_scene_gltf2', '.glb', 'Godot',
        # Selection alone still lets glTF switch scenes under the stage's view-layer override.
        dict(export_format='GLB', use_selection=True, use_active_scene=True,
             export_yup=True, export_apply=False),
        ('Godot: drop the .glb into the project; defaults import it as a scene at 1 unit = 1 metre, pivot at the base.',
         'Front faces +Z in Godot. No scale or rotation correction was needed for the field radio (Godot 4.8, default import).')),
}

DEFAULT_PRESET = 'UNREAL'


def get_preset(key):
    try:
        return PRESETS[key]
    except KeyError:
        raise ValueError(f"Unknown export preset {key!r}. Choose one of: {', '.join(PRESETS)}.") from None


def preset_items():
    """(identifier, name, description) tuples for a Blender EnumProperty."""
    return [(p.key, p.label, f'Export {p.extension} for {p.label}') for p in PRESETS.values()]


def output_relative_path(preset, safe_name):
    """Path of the exported file relative to the //export folder."""
    return (preset.subfolder + '/' if preset.subfolder else '') + safe_name + preset.extension
