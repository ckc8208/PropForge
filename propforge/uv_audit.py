# SPDX-License-Identifier: GPL-3.0-or-later
"""UV0 audit: read UVs, classify problem faces, select them, build the report."""

import math

import bmesh
import bpy

from .constants import UV_AREA_EPS, UV_EPS
from .uv_geometry import (_bounds, _density_stats, _overlapping_faces, _tile_coverage,
                          _triangle_area, _uv_islands)
from .utils import _meters_per_unit

def _read_uv0(mesh):
    if not mesh.uv_layers:
        return None
    layer = mesh.uv_layers[0]
    # Modern attribute API; do not rely on the deprecated MeshUVLoop.data API.
    if hasattr(layer, 'uv'):
        return [tuple(item.vector) for item in layer.uv]
    return [tuple(item.uv) for item in layer.data]


def _audit_uv(src, scene, texture_size, tolerance, progress=None):
    mesh = src.data
    if not mesh.polygons:
        raise RuntimeError('The selected mesh has no faces to check.')
    mesh.calc_loop_triangles()
    count = len(mesh.polygons)
    uv = _read_uv0(mesh)
    mpu = _meters_per_unit(scene)
    basis = src.matrix_world.to_3x3()
    positions = [mpu * (basis @ v.co) for v in mesh.vertices]
    finite_points = [p for p in positions if all(math.isfinite(x) for x in p)]
    if finite_points:
        diagonal_sq = sum((max(p[i] for p in finite_points) - min(p[i] for p in finite_points)) ** 2
                          for i in range(3))
    else:
        diagonal_sq = 0.0
    world_area_eps = max(1.0e-24, diagonal_sq * 1.0e-14)
    invalid_uv, invalid_geometry = set(), set()
    outside_direct, zero_uv, zero_geometry = set(), set(), set()
    triangles, samples, face_edges = [], [], []
    triangle_counts = [0] * count
    for poly in mesh.polygons:
        face = poly.index
        if any(not all(math.isfinite(x) for x in positions[v]) for v in poly.vertices):
            invalid_geometry.add(face)
        if uv is None:
            continue
        indices = list(poly.loop_indices)
        if any(not all(math.isfinite(x) for x in uv[i]) for i in indices):
            invalid_uv.add(face)
        for i, li in enumerate(indices):
            p = uv[li]
            if all(math.isfinite(x) for x in p):
                if p[0] < -UV_EPS or p[0] > 1 + UV_EPS or p[1] < -UV_EPS or p[1] > 1 + UV_EPS:
                    outside_direct.add(face)
            lj = indices[(i + 1) % len(indices)]
            a, b = uv[li], uv[lj]
            if not all(math.isfinite(x) for x in a + b):
                continue
            if mesh.loops[li].vertex_index > mesh.loops[lj].vertex_index:
                a, b = b, a
            face_edges.append((face, mesh.loops[li].edge_index, a, b))
    for tri in mesh.loop_triangles:
        face = tri.polygon_index
        triangle_counts[face] += 1
        world_area = None
        if face not in invalid_geometry:
            a, b, c = (positions[i] for i in tri.vertices)
            world_area = (b - a).cross(c - a).length * 0.5
            if world_area <= world_area_eps:
                zero_geometry.add(face)
        if uv is None or face in invalid_uv:
            continue
        coords = tuple(uv[i] for i in tri.loops)
        uv_area = _triangle_area(coords)
        if uv_area <= UV_AREA_EPS:
            zero_uv.add(face)
        else:
            triangles.append(dict(face=face, uv=coords, area=uv_area, box=_bounds(coords)))
            if world_area is not None and world_area > world_area_eps:
                samples.append((face, uv_area, world_area))
    for face, num in enumerate(triangle_counts):
        if num == 0:
            zero_geometry.add(face)
            if uv is not None:
                zero_uv.add(face)
    islands = _uv_islands(face_edges, count) if uv is not None else []
    outside_islands = [island for island in islands if island & outside_direct]
    outside = set().union(*outside_islands) if outside_islands else set()
    overlap = _overlapping_faces(triangles, progress) if uv is not None else set()
    density, density_bad = _density_stats(samples, texture_size, tolerance)
    categories = {
        'Missing UV0': set(range(count)) if uv is None else set(),
        'Invalid UV coordinates': invalid_uv,
        'Overlapping UV faces': overlap,
        'Faces in islands outside 0-1': outside,
        'Collapsed UV faces / triangles': zero_uv,
        'Degenerate geometry faces / triangles': zero_geometry,
        'Invalid geometry coordinates': invalid_geometry,
        'Texel density outlier faces': density_bad,
    }
    bad = set().union(*categories.values())
    return dict(categories=categories, selected=bad, density=density,
                tile_coverage=_tile_coverage(tri['uv'] for tri in triangles) if uv is not None else None,
                uv_area_sum=math.fsum(tri['area'] for tri in triangles),
                density_world_area=math.fsum(sample[2] for sample in samples),
                density_uv_area=math.fsum(sample[1] for sample in samples),
                islands=islands, outside_islands=outside_islands,
                missing=uv is None, uv_name=mesh.uv_layers[0].name if uv is not None else '(missing)',
                face_count=count, world_area_eps=world_area_eps, meters_per_unit=mpu)


def _capture_edit_history(context):
    """Save active face and ordered BMesh selection history before leaving Edit Mode."""
    saved = []
    for obj in context.objects_in_mode_unique_data:
        bm = bmesh.from_edit_mesh(obj.data)
        for sequence in (bm.verts, bm.edges, bm.faces):
            sequence.index_update()
        types = ((bmesh.types.BMVert, 'verts'), (bmesh.types.BMEdge, 'edges'),
                 (bmesh.types.BMFace, 'faces'))
        history = [(name, item.index) for item in bm.select_history
                   for kind, name in types if isinstance(item, kind)]
        saved.append((obj, history, bm.faces.active.index if bm.faces.active else None))
    return saved


def _restore_edit_history(saved):
    for obj, history, active_face in saved:
        bm = bmesh.from_edit_mesh(obj.data)
        for sequence in (bm.verts, bm.edges, bm.faces):
            sequence.ensure_lookup_table()
        bm.select_history.clear()
        for name, index in history:
            getattr(bm, name)[index].select_set(True)
            bm.select_history.add(getattr(bm, name)[index])
        bm.faces.active = bm.faces[active_face] if active_face is not None else None
        bmesh.update_edit_mesh(obj.data, loop_triangles=False, destructive=False)


def _capture_selection(context, src, old_mode):
    """Snapshot state changed by UV face selection, after leaving edit mode."""
    mesh = src.data
    return {
        'mode': old_mode,
        'active': context.view_layer.objects.active,
        'selected_objects': tuple(context.selected_objects),
        'mesh_selection': tuple(tuple((item.select, item.hide) for item in collection)
                                for collection in (mesh.vertices, mesh.edges, mesh.polygons)),
        'uv_index': mesh.uv_layers.active_index if mesh.uv_layers else None,
        'select_mode': tuple(context.scene.tool_settings.mesh_select_mode),
        'uv_sync': context.scene.tool_settings.use_uv_select_sync,
    }


def _restore_selection(context, src, state):
    """Restore UV selection changes on failure; preserve successful behavior."""
    if context.object and context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for collection, values in zip((src.data.vertices, src.data.edges, src.data.polygons),
                                  state['mesh_selection']):
        for item, (selected, hidden) in zip(collection, values):
            item.hide = hidden
            item.select = selected
    if state['uv_index'] is not None:
        src.data.uv_layers.active_index = state['uv_index']
    for obj in list(context.selected_objects):
        obj.select_set(False)
    for obj in state['selected_objects']:
        obj.select_set(True)
    context.view_layer.objects.active = state['active']
    settings = context.scene.tool_settings
    settings.mesh_select_mode = state['select_mode']
    settings.use_uv_select_sync = state['uv_sync']
    if state['mode'] == 'EDIT':
        bpy.ops.object.mode_set(mode='EDIT')


def _select_problem_faces(context, src, faces):
    if context.object and context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for obj in list(context.selected_objects):
        obj.select_set(False)
    src.select_set(True)
    context.view_layer.objects.active = src
    if src.data.uv_layers:
        src.data.uv_layers.active_index = 0
    context.scene.tool_settings.mesh_select_mode = (False, False, True)
    context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(src.data)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bm.select_mode = {'FACE'}
    # Reveal hidden problem faces too. Ctrl+Z restores selection/visibility.
    for sequence in (bm.faces, bm.edges, bm.verts):
        for element in sequence:
            element.hide_set(False)
            element.select_set(False)
    for face in bm.faces:
        if face.index in faces:
            face.select_set(True)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(src.data, loop_triangles=False, destructive=False)


def _format_uv_report(src, result, size, tolerance, include_metrics=False):
    cats = result['categories']
    stats = result['density']
    missing = result['missing']
    summary = [f"Object: {src.name}",
               f"UV0: {'MISSING' if missing else result['uv_name']}",
               f"Overlapping faces: {'N/A' if missing else len(cats['Overlapping UV faces'])}",
               f"Outside 0-1 islands: {'N/A' if missing else len(result['outside_islands'])}",
               f"Collapsed UV faces: {'N/A' if missing else len(cats['Collapsed UV faces / triangles'])}",
               f"Degenerate 3D faces: {len(cats['Degenerate geometry faces / triangles'])}",
               f"Invalid UV/3D: {len(cats['Invalid UV coordinates'])}/{len(cats['Invalid geometry coordinates'])}"]
    if stats:
        summary += [f"Density min/median/max (px/m):",
                    f"{stats['minimum']:.1f} / {stats['median']:.1f} / {stats['maximum']:.1f}",
                    f"Spread: {stats['ratio']:.2f}x; outlier faces: {len(cats['Texel density outlier faces'])}"]
    else:
        summary.append("Texel density: N/A (no valid triangles)")
    summary.append(f"Selected faces: {len(result['selected'])} / {result['face_count']}")
    lines = ["PROPFORGE -- UV CHANNEL 0", '=' * 60, *summary, '',
             f"Blender version: {bpy.app.version_string}",
             f"Texture assumption: {size} x {size} pixels, direct UV0 mapping.",
             f"Density tolerance: +/-{tolerance:g}% of surface-area-weighted median.",
             f"Meters per Blender unit: {result['meters_per_unit']:g}",
             f"UV islands: {len(result['islands']) if not missing else 'N/A'}", '',
             "FACE INDICES BELOW ARE ZERO-BASED BLENDER POLYGON INDICES."]
    for label, ids in cats.items():
        lines += [f"\n{label}: {len(ids)}", ', '.join(map(str, sorted(ids))) or '(none)']
    if stats:
        lines += ['', f"Surface-area-weighted mean: {stats['mean']:.3f} px/m",
                  f"Weighted coefficient of variation: {stats['cv']:.3f}%",
                  f"Accepted interval: {stats['lower']:.3f} to {stats['upper']:.3f} px/m",
                  f"Valid density samples (triangles): {stats['triangles']}"]
    if include_metrics:
        lines += ['', 'FINDING SEVERITY',
                  'Errors: missing or invalid UVs, collapsed UVs, and invalid or degenerate geometry.',
                  'Advisories: overlaps, islands outside 0-1, and texel density outliers may be intentional.',
                  'All findings remain selected for inspection.',
                  'Batch treats any finding, including advisories, as a failed UV step.']
        if missing:
            lines += ['', 'UV area: N/A (UV0 missing)',
                      'Estimated 0-1 tile coverage: N/A (UV0 missing)']
        else:
            coverage = result['tile_coverage']
            lines += ['', f"Summed UV triangle area: {result['uv_area_sum']:.6g} UV units squared",
                      ('Estimated 0-1 tile coverage: N/A (numeric overflow)' if coverage is None else
                       f'Estimated 0-1 tile coverage: {coverage * 100:.2f}% (256 x 256 center samples)'),
                      f"Valid density sample UV area: {result['density_uv_area']:.6g} UV units squared",
                      f"Valid density sample surface area: {result['density_world_area']:.6g} square metres",
                      'UV areas include overlaps and tiles outside 0-1; they are not unique coverage.',
                      'Coverage counts overlapping UVs once and excludes invalid or collapsed triangles.',
                      'Sampling may miss or overestimate small or thin islands; it does not measure padding or UDIMs.']
    lines += ['', 'INTERPRETATION',
              '- Checks original editable geometry, not modifier-generated faces.',
              '- Both faces of a UV overlap are selected, including intentional stacks.',
              '- Touching edges/vertices are not overlaps; overlap uses triangle clipping.',
              '- An outside island is selected in full, not only its outside faces.',
              '- Collapsed/degenerate includes a face containing ANY near-zero-area triangle.',
              '- Density outliers are diagnostic, not automatically artistic mistakes.',
              '- Density spread does not measure directional distortion or island padding.',
              '- Tile/UDIM/material mapping changes and texture size differences are not inferred.',
              '- Missing UV0 cannot be distinguished into per-face missing assignments:',
              '  a UV layer contains values for every corner; uninitialized UVs collapse.',
              '- Source modifiers can create extra UV issues: check an applied COPY if needed.',
              f'- UV weld/bounds tolerance: {UV_EPS:g}; UV area epsilon: {UV_AREA_EPS:g}.',
              f'- 3D area epsilon for this object: {result["world_area_eps"]:g} square meters.']
    return summary, '\n'.join(lines) + '\n'
