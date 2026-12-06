"""Smoke the installed extension, never the source checkout or a real profile."""
import argparse
import importlib
import json
import re
from pathlib import Path
import struct
import sys
import time

import addon_utils
import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--require-gpu', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    started = time.perf_counter()
    module = 'bl_ext.rc_test.propforge'
    assert module in bpy.context.preferences.addons, 'Extension was not enabled across Blender restart'
    package = importlib.import_module(module)
    assert Path(package.__file__).resolve().is_relative_to(args.output / 'installed')
    assert not bpy.app.online_access
    for name in ('render', 'uv_check', 'topology_check', 'export', 'export_preset', 'batch'):
        getattr(bpy.ops.propforge, name).get_rna_type()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    obj.name = 'ReleaseSmoke'
    obj.scale = (0.65, 0.4, 1.0)
    bevel = obj.modifiers.new('Edge highlights', 'BEVEL')
    bevel.width, bevel.segments = 0.08, 3
    material = bpy.data.materials.new('Review teal')
    material.use_nodes = True
    material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.035, 0.23, 0.28, 1)
    material.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 0.42
    obj.data.materials.append(material)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output / 'release-smoke.blend'))
    scene = bpy.context.scene
    scene.propforge_resolution, scene.propforge_samples = 256, 16
    scene.propforge_render_device = 'GPU'
    source_state = (obj.data.as_pointer(), tuple(obj.matrix_world), len(obj.modifiers))
    assert bpy.ops.propforge.topology_check() == {'FINISHED'}
    assert 'Topology: PASS' in scene.propforge_last_topology
    render_started = time.perf_counter()
    assert bpy.ops.propforge.render() == {'FINISHED'}
    render_seconds = time.perf_counter() - render_started
    review = args.output / 'review' / obj.name
    files = sorted(review.glob('*.png'))
    assert len(files) == 6
    for file in files:
        data = file.read_bytes()
        assert data[:8] == b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>II', data[16:24]) == (256, 256)
    render_info = (review / 'info.txt').read_text(encoding='utf-8')
    if args.require_gpu:
        assert re.search(r'Used: GPU \((OPTIX|CUDA|HIP|METAL|ONEAPI)\)', render_info, re.I), render_info
    prefs = bpy.context.preferences.addons['cycles'].preferences
    devices = [{'name': d.name, 'type': d.type} for d in prefs.devices if d.type != 'CPU']
    for preset, relative in (('UNREAL', 'ReleaseSmoke.fbx'), ('UNITY', 'Unity/ReleaseSmoke.fbx'),
                             ('GODOT', 'Godot/ReleaseSmoke.glb')):
        scene.propforge_export_preset = preset
        assert bpy.ops.propforge.export_preset() == {'FINISHED'}
        assert (args.output / 'export' / relative).stat().st_size > 100
    assert (obj.data.as_pointer(), tuple(obj.matrix_world), len(obj.modifiers)) == source_state
    assert bpy.context.scene == scene and bpy.context.object == obj
    assert not [s for s in bpy.data.scenes if s.name.startswith('__PropReview')]
    addon_utils.disable(module, default_set=True)
    assert not hasattr(bpy.types, 'PROPFORGE_PT_panel')
    assert not hasattr(bpy.types.Scene, 'propforge_resolution')
    addon_utils.enable(module, default_set=True)
    assert hasattr(bpy.types, 'PROPFORGE_PT_panel')
    assert bpy.ops.propforge.topology_check() == {'FINISHED'}
    evidence = dict(blender=bpy.app.version_string, blender_build=bpy.app.build_hash.decode(),
                    installed_module=package.__file__, devices=devices,
                    render_device=next(x for x in render_info.splitlines() if x.startswith('Requested device:')),
                    render_seconds=round(render_seconds, 3), total_seconds=round(time.perf_counter() - started, 3),
                    outputs=[str(p) for p in files], result='PASS')
    (args.output / 'smoke.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print('[Installed release smoke] restart, GPU renders, three exports, state, disable/re-enable -> OK')


if __name__ == '__main__':
    main()
