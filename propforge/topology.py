# SPDX-License-Identifier: GPL-3.0-or-later
"""Topology validation of the evaluated mesh (modifiers applied, world scale)."""

import math

from .stage import _snapshot, _temporary_stage
from .topology_geometry import analyze_topology, evaluate, format_topology_report
from .utils import _meters_per_unit, _object_mode


def _check_topology(context, src, allow_ngons=True, allow_open=True, merge_distance=1.0e-4,
                    triangle_budget=0):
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
        mesh.calc_loop_triangles()
        triangulated_count = len(mesh.loop_triangles)
    result = analyze_topology(coords, faces, edges, merge_distance=merge_distance)
    result['triangle_count'] = triangulated_count
    passed, findings = evaluate(result, allow_ngons, allow_open)
    if triangle_budget and triangulated_count > triangle_budget:
        findings.append(('WARNING', f'Triangle budget exceeded ({triangulated_count:,} / '
                         f'{triangle_budget:,}); simplify the evaluated mesh or raise the budget', 1))
    basis = src.matrix_world.to_3x3()
    scales = [basis.col[i].length for i in range(3)]
    if not all(math.isfinite(value) for value in scales):
        findings.append(('WARNING', 'Invalid world transform; correct non-finite values', 1))
    elif any(abs(value - 1.0) > 1.0e-5 for value in scales):
        findings.append(('WARNING', 'World scale is not unit; check target engine scale and apply '
                         'transforms on a copy if needed', 1))
    if basis.determinant() < 0:
        findings.append(('WARNING', 'Mirrored world transform; check winding and normals after export', 1))
    report = format_topology_report(src.name, result, passed, findings, merge_distance)
    if coords:
        dimensions = [max(point[i] for point in coords) - min(point[i] for point in coords)
                      for i in range(3)]
        report += ('Evaluated world-axis bounds (m): ' + ' x '.join(f'{v:g}' for v in dimensions) + '\n')
    else:
        report += 'Evaluated world-axis bounds (m): N/A (no vertices)\n'
    report += ('World basis axis lengths: ' + ' x '.join(f'{v:g}' for v in scales) + '\n')
    summary = ['Topology: ' + ('PASS' if passed else 'FAIL')] + [
        f'{sev}: {label}: {count:,}' for sev, label, count in findings]
    if not findings:
        summary.append('No issues found.')
    return dict(passed=passed, findings=findings, result=result, report=report, summary=summary)
