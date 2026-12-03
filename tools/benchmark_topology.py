"""Bounded Blender topology benchmarks; timings are observations, not pass gates.

Run in a disposable process, never the user's active Blender session:
  blender --background --factory-startup --offline-mode --python-exit-code 1 \
      --python tools/benchmark_topology.py

Writes machine-readable evidence to tests/_output/performance/topology-benchmark.json.
"""
import gc
import json
import math
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from propforge.topology import _check_topology
from propforge.topology_geometry import analyze_topology, evaluate


def grid(side):
    coords = [(x * 0.01, y * 0.01, math.sin(x * 0.1) * math.sin(y * 0.1) * 0.02)
              for y in range(side) for x in range(side)]
    faces = [(y * side + x, y * side + x + 1,
              (y + 1) * side + x + 1, (y + 1) * side + x)
             for y in range(side - 1) for x in range(side - 1)]
    return coords, faces


def timed(label, call):
    gc.collect()
    started = time.perf_counter()
    result = call()
    seconds = time.perf_counter() - started
    if 'result' in result:
        analysis, passed = result['result'], result['passed']
    else:
        analysis, passed = result, evaluate(result)[0]
    record = {
        'case': label, 'seconds': round(seconds, 6), 'passed_topology': passed,
        'vertices': analysis['vertex_count'], 'faces': analysis['face_count'],
        'duplicate_vertices': len(analysis['duplicate_vertices']),
        'degenerate_faces': len(analysis['degenerate_faces']),
        'loose_vertices': len(analysis['loose_vertices']),
    }
    print('[PropForge benchmark] ' + json.dumps(record), flush=True)
    return record, analysis


def main():
    if not bpy.app.background:
        raise RuntimeError('Run this benchmark in a disposable background Blender process.')
    records = []
    for side in (100, 317):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        coords, faces = grid(side)
        record, pure = timed(f'grid_{side}_pure', lambda: analyze_topology(coords, faces))
        records.append(record)
        assert record['passed_topology'] and record['duplicate_vertices'] == 0
        mesh = bpy.data.meshes.new('TopologyBenchmark')
        mesh.from_pydata(coords, [], faces)
        mesh.update()
        obj = bpy.data.objects.new('TopologyBenchmark', mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.context.view_layer.update()
        before = {name: len(getattr(bpy.data, name)) for name in ('scenes', 'objects', 'meshes')}
        record, evaluated = timed(f'grid_{side}_evaluated', lambda: _check_topology(bpy.context, obj))
        records.append(record)
        assert evaluated == pure, 'Evaluated grid changed the pure topology result'
        assert before == {name: len(getattr(bpy.data, name)) for name in before}, 'Temporary data leaked'
        if side == 100:
            obj.location = (1.0e9, -1.0e9, 1.0e9)
            obj.rotation_euler = (0.3, -0.4, 0.7)
            obj.scale = (2.0, 3.0, 4.0)
            bpy.context.scene.unit_settings.system = 'METRIC'
            bpy.context.scene.unit_settings.scale_length = 0.01
            bpy.context.view_layer.update()
            record, transformed = timed('grid_100_units_rotation_distant_origin',
                                         lambda: _check_topology(bpy.context, obj))
            records.append(record)
            assert transformed == pure, 'Unit/rotation/location changed valid topology classification'
        del pure, evaluated, coords, faces

    coincident = [(0.0, 0.0, 0.0)] * 100_000
    record, analysis = timed('100k_identical_points', lambda: analyze_topology(coincident, []))
    records.append(record)
    assert len(analysis['duplicate_vertices']) == 99_999
    del coincident, analysis

    # Two dense clusters in one grid cell, farther apart than the merge radius.
    # Keep these bounded: pathological occupancy may exhibit quadratic scaling.
    distance = 1.0e-4
    for count in (1_000, 5_000):
        half = count // 2
        clusters = [(0.0, 0.0, 0.0)] * half + [(distance * 0.9,) * 3] * half
        record, analysis = timed(f'two_dense_clusters_{count}',
                                 lambda: analyze_topology(clusters, [], merge_distance=distance))
        records.append(record)
        assert len(analysis['duplicate_vertices']) == count - 2
    output = REPO / 'tests' / '_output' / 'performance' / 'topology-benchmark.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'blender': bpy.app.version_string,
        'blender_build_hash': bpy.app.build_hash.decode(),
        'platform': platform.platform(), 'processor': platform.processor(),
        'python': platform.python_version(),
        'notes': ['One measured run per case; no timing thresholds.',
                  'Grid setup and garbage collection are excluded from measured calls.',
                  'Evaluated timings include snapshot creation and cleanup.',
                  'Dense stress data deliberately contain no faces; duplicate analysis still runs.'],
        'results': records,
    }
    output.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
    print('[PropForge benchmark] Evidence: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
