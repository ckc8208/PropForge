"""Create, open and remove an installed PropForge upgrade in a disposable profile."""
import argparse
import importlib
import json
from pathlib import Path
import sys
import tomllib

import addon_utils
import bpy


MODULE = 'bl_ext.upgrade_test.propforge'
SETTINGS = {
    'propforge_texture_px': 4096,
    'propforge_density_tolerance': 17.5,
    'propforge_last_uv': 'Saved UV report\nPreserve this value',
    'propforge_last_uv_object': 'UpgradeAsset',
    'propforge_last_action': 'Saved before upgrade',
    'propforge_render_device': 'GPU',
    'propforge_resolution': 512,
    'propforge_samples': 23,
    'propforge_export_preset': 'GODOT',
    'propforge_topology_allow_ngons': False,
    'propforge_topology_allow_open': False,
    'propforge_topology_merge_distance': 0.00035,
    'propforge_last_topology': 'Saved topology report\nPreserve this value',
    'propforge_batch_topology': False,
    'propforge_batch_uv': True,
    'propforge_batch_render': False,
    'propforge_batch_export': True,
    'propforge_last_batch': 'Saved batch report',
}
OPERATORS = ('render', 'uv_check', 'topology_check', 'export', 'export_preset', 'batch')


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def installed_package(output, version):
    assert not bpy.app.online_access, 'Upgrade check must run offline'
    assert MODULE in bpy.context.preferences.addons, 'Installed extension did not survive restart'
    package = importlib.import_module(MODULE)
    directory = Path(package.__file__).resolve().parent
    assert directory == (output / 'installed' / 'propforge').resolve(), 'Loaded source instead of installed ZIP'
    manifest = tomllib.loads((directory / 'blender_manifest.toml').read_text(encoding='utf-8'))
    assert manifest['version'] == version, f'Expected {version}, got {manifest["version"]}'
    for operator in OPERATORS:
        getattr(bpy.ops.propforge, operator).get_rna_type()
    return package


def object_snapshot():
    result = {}
    for obj in bpy.context.scene.objects:
        item = dict(type=obj.type, matrix=[list(row) for row in obj.matrix_world],
                    custom_marker=obj.get('upgrade_user_marker'))
        if obj.type == 'MESH':
            item.update(vertices=[list(vertex.co) for vertex in obj.data.vertices],
                        polygons=[list(face.vertices) for face in obj.data.polygons],
                        uv=[[list(loop.uv) for loop in layer.data] for layer in obj.data.uv_layers],
                        materials=[slot.material.name if slot.material else None for slot in obj.material_slots],
                        modifiers=[(modifier.name, modifier.type) for modifier in obj.modifiers])
        result[obj.name] = item
    # Convert tuples to the same representation as the on-disk JSON fixture.
    return json.loads(json.dumps(result))


def settings_snapshot(keys):
    return {scene.name: {key: getattr(scene, key) for key in keys}
            for scene in bpy.data.scenes}


def assert_user_data(fixture):
    assert object_snapshot() == fixture['objects'], 'Upgrade changed scene objects or mesh data'
    assert bpy.data.texts['User Notes'].as_string() == fixture['user_notes'], 'User text changed'
    assert bpy.context.view_layer.objects.active.name == 'UpgradeAsset'
    assert bpy.context.mode == 'OBJECT'


def create_fixture(output, version):
    package = installed_package(output, version)
    settings = SETTINGS.copy()
    if version == '1.0.0':
        settings['propforge_topology_triangle_budget'] = 12345
    assert set(settings) == set(package.properties.PROPS), 'Fixture must cover every scene property'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    obj.name = 'UpgradeAsset'
    obj.location = (2.5, -3.25, 0.75)
    obj.scale = (0.6, 0.4, 1.2)
    obj['upgrade_user_marker'] = 'keep mesh metadata'
    bevel = obj.modifiers.new('User bevel', 'BEVEL')
    bevel.width, bevel.segments = 0.06, 2
    material = bpy.data.materials.new('User Material')
    material.diffuse_color = (0.12, 0.3, 0.42, 1)
    obj.data.materials.append(material)
    marker = bpy.data.objects.new('UserMarker', None)
    bpy.context.scene.collection.objects.link(marker)
    marker.location = (1.5, 0.25, -2)
    marker['upgrade_user_marker'] = 'keep empty metadata'
    notes = bpy.data.texts.new('User Notes')
    notes.write('A user-authored note that extension upgrades must preserve.\n')
    second = bpy.data.scenes.new('Another User Scene')
    for scene in bpy.data.scenes:
        for key, value in settings.items():
            setattr(scene, key, value)
    second.propforge_texture_px = 1024
    second.propforge_render_device = 'CPU'
    second.propforge_export_preset = 'UNITY'
    second.propforge_batch_uv = False
    bpy.context.view_layer.update()
    fixture = dict(version=version, settings=settings_snapshot(settings), objects=object_snapshot(),
                   user_notes=notes.as_string(), properties=list(package.properties.PROPS),
                   classes=[cls.__name__ for cls in package._CLASSES])
    assert bpy.ops.wm.save_as_mainfile(filepath=str(output / 'upgrade-source.blend')) == {'FINISHED'}
    write_json(output / 'fixture.json', fixture)
    print(f'[Upgrade smoke] v{version} scene saved with all settings and user data', flush=True)


def verify_upgrade(output, version):
    package = installed_package(output, version)
    fixture = json.loads((output / 'fixture.json').read_text(encoding='utf-8'))
    assert bpy.ops.wm.open_mainfile(filepath=str(output / 'upgrade-source.blend'), load_ui=False) == {'FINISHED'}
    assert settings_snapshot(fixture['properties']) == fixture['settings'], 'Settings did not survive upgrade/open'
    if fixture['version'] == '0.2.0':
        assert all(scene.propforge_topology_triangle_budget == 0 for scene in bpy.data.scenes)
    assert_user_data(fixture)
    scene = bpy.context.scene
    assert bpy.ops.propforge.topology_check() == {'FINISHED'}
    assert 'Topology: PASS' in scene.propforge_last_topology
    assert bpy.ops.propforge.export() == {'FINISHED'}, 'Legacy export operator failed after upgrade'
    export = output / 'export' / 'UpgradeAsset.fbx'
    assert export.is_file() and export.stat().st_size > 100
    assert scene.propforge_export_preset == 'GODOT', 'Legacy export changed the chosen preset'
    assert_user_data(fixture)
    extra_checks = []
    if version == '1.0.1':
        assert bpy.ops.propforge.export_preset() == {'FINISHED'}, 'GLB export failed after upgrade'
        glb = output / 'export' / 'Godot' / 'UpgradeAsset.glb'
        assert glb.read_bytes().startswith(b'glTF')
        assert_user_data(fixture)
        extra_checks.append('godot-export')
    classes = [cls.__name__ for cls in package._CLASSES]
    properties = list(package.properties.PROPS)
    addon_utils.disable(MODULE, default_set=True)
    assert MODULE not in bpy.context.preferences.addons
    for name in classes:
        assert not hasattr(bpy.types, name), f'Orphaned class after disable: {name}'
    for name in properties:
        assert not hasattr(bpy.types.Scene, name), f'Orphaned scene property after disable: {name}'
    addon_utils.enable(MODULE, default_set=True)
    assert MODULE in bpy.context.preferences.addons
    for operator in OPERATORS:
        getattr(bpy.ops.propforge, operator).get_rna_type()
    # Reports can change after an operation; persistent settings must not.
    for name, old_settings in fixture['settings'].items():
        for key, value in old_settings.items():
            if not key.startswith('propforge_last_'):
                assert getattr(bpy.data.scenes[name], key) == value, f'Setting changed: {name}/{key}'
    assert_user_data(fixture)
    assert bpy.ops.wm.save_userpref() == {'FINISHED'}
    write_json(output / 'upgraded.json', dict(result='PASS', version=version,
               settings_checked=sum(len(values) for values in fixture['settings'].values()),
               scenes_checked=len(fixture['settings']), legacy_export=str(export),
               classes=classes, properties=properties,
               checks=['restart', 'old-scene-open', 'all-old-settings', 'user-data',
                       'legacy-operators', 'topology', 'legacy-export', 'disable-reenable'] + extra_checks))
    print('[Upgrade smoke] old scene, settings, legacy operations, disable/re-enable -> OK', flush=True)


def verify_removed(output):
    assert not bpy.app.online_access
    assert MODULE not in bpy.context.preferences.addons, 'Removed extension still enabled'
    assert not (output / 'installed' / 'propforge').exists(), 'Removed extension files remain'
    upgraded = json.loads((output / 'upgraded.json').read_text(encoding='utf-8'))
    for name in upgraded['classes']:
        assert not hasattr(bpy.types, name), f'Orphaned class after removal/restart: {name}'
    for name in upgraded['properties']:
        assert not hasattr(bpy.types.Scene, name), f'Orphaned scene property after removal/restart: {name}'
    fixture = json.loads((output / 'fixture.json').read_text(encoding='utf-8'))
    assert bpy.ops.wm.open_mainfile(filepath=str(output / 'upgrade-source.blend'), load_ui=False) == {'FINISHED'}
    assert_user_data(fixture)
    write_json(output / 'removed.json', dict(result='PASS', checks=['removal', 'restart', 'no-orphaned-rna', 'user-data']))
    print('[Upgrade smoke] removal, restart, no orphaned RNA, intact user data -> OK', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', required=True, choices=('create', 'upgraded', 'removed'))
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--expected-version')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve(strict=True)
    if args.phase == 'create':
        create_fixture(output, args.expected_version)
    elif args.phase == 'upgraded':
        verify_upgrade(output, args.expected_version)
    else:
        verify_removed(output)


if __name__ == '__main__':
    main()
