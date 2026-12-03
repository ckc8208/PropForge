# SPDX-License-Identifier: GPL-3.0-or-later
"""Topology validation of the evaluated mesh (modifiers applied, world scale)."""

from .stage import _snapshot, _temporary_stage
from .topology_geometry import analyze_topology, evaluate, format_topology_report
from .utils import _meters_per_unit, _object_mode


def _check_topology(context, src, allow_ngons=True, allow_open=True, merge_distance=1.0e-4):
    """Return dict(passed, findings, result, report, summary) for `src`.

    Coordinates are measured in metres, so merge_distance is in metres.
    """
    mpu = _meters_per_unit(context.scene)
    with _object_mode(context), _temporary_stage(context) as stage:
        model, matrix = _snapshot(context, src, stage)
        mesh = model.data
        # Translation cannot affect topology; including it in Blender's float32
        # vector math destroys small edge lengths far from the world origin.
        scale = matrix.to_3x3()
        coords = [tuple(mpu * c for c in (scale @ v.co)) for v in mesh.vertices]
        faces = [tuple(p.vertices) for p in mesh.polygons]
        edges = [tuple(e.vertices) for e in mesh.edges]
    result = analyze_topology(coords, faces, edges, merge_distance=merge_distance)
    passed, findings = evaluate(result, allow_ngons, allow_open)
    report = format_topology_report(src.name, result, passed, findings, merge_distance)
    summary = ['Topology: ' + ('PASS' if passed else 'FAIL')] + [
        f'{sev}: {label}: {count:,}' for sev, label, count in findings]
    if not findings:
        summary.append('No issues found.')
    return dict(passed=passed, findings=findings, result=result, report=report, summary=summary)
