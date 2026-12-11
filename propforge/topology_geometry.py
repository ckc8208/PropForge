# SPDX-License-Identifier: GPL-3.0-or-later
"""Mesh topology analysis on plain Python data (no bpy, fully unit-testable).

Input is a list of vertex coordinates, a list of faces (tuples of vertex
indices, in winding order) and an optional list of edges (vertex pairs, used to
find loose edges). Results are sets of indices, so callers can report or select.
"""

import math
from collections import defaultdict


def _face_area(coords, face):
    """Newell's method: area of a (possibly non-planar) polygon."""
    sx = sy = sz = 0.0
    for i, a in enumerate(face):
        b = face[(i + 1) % len(face)]
        pa, pb = coords[a], coords[b]
        sx += (pa[1] - pb[1]) * (pa[2] + pb[2])
        sy += (pa[2] - pb[2]) * (pa[0] + pb[0])
        sz += (pa[0] - pb[0]) * (pa[1] + pb[1])
    return 0.5 * math.sqrt(sx * sx + sy * sy + sz * sz)


def analyze_topology(coords, faces, edges=None, area_eps=1.0e-12, merge_distance=1.0e-4):
    """Return a dict of topology findings (index sets plus counts)."""
    edge_faces = defaultdict(list)       # undirected edge -> [(face, directed a, b)]
    used_vertices = set()
    ngons, tris, quads, triangle_count = set(), 0, 0, 0
    degenerate_faces, repeated_vertex_faces = set(), set()
    duplicate_faces, face_keys = set(), {}
    for fi, face in enumerate(faces):
        n = len(face)
        triangle_count += max(0, n - 2)
        used_vertices.update(face)
        if n == 3:
            tris += 1
        elif n == 4:
            quads += 1
        elif n > 4:
            ngons.add(fi)
        if len(set(face)) != n:
            repeated_vertex_faces.add(fi)
        elif n >= 3:
            # The same polygon may start at any corner and use either winding.
            start = face.index(min(face))
            forward = tuple(face[start:]) + tuple(face[:start])
            key = min(forward, (forward[0],) + forward[:0:-1])
            if key in face_keys:
                duplicate_faces.update((face_keys[key], fi))
            else:
                face_keys[key] = fi
        if n < 3 or not (_face_area(coords, face) > area_eps):
            degenerate_faces.add(fi)
        for i, a in enumerate(face):
            b = face[(i + 1) % n]
            if a != b:
                edge_faces[(a, b) if a < b else (b, a)].append((fi, a, b))

    non_manifold_edges = {e for e, users in edge_faces.items() if len(users) > 2}
    boundary_edges = {e for e, users in edge_faces.items() if len(users) == 1}
    # Two faces that walk a shared edge in the same direction disagree on orientation.
    inconsistent_edges = set()
    for e, users in edge_faces.items():
        if len(users) == 2 and (users[0][1], users[0][2]) == (users[1][1], users[1][2]):
            inconsistent_edges.add(e)
    inconsistent_faces = {fi for e in inconsistent_edges for fi, _, _ in edge_faces[e]}
    non_manifold_faces = {fi for e in non_manifold_edges for fi, _, _ in edge_faces[e]}

    loose_edges = set()
    for a, b in (edges or ()):
        used_vertices.update((a, b))
        key = (a, b) if a < b else (b, a)
        if key not in edge_faces:
            loose_edges.add(key)
    loose_vertices = set(range(len(coords))) - used_vertices

    zero_length_edges = {e for e in set(edge_faces) | loose_edges
                         if math.dist(coords[e[0]], coords[e[1]]) <= 1.0e-12}

    duplicate_vertices = _duplicate_vertices(coords, range(len(coords)), merge_distance)

    return {
        'vertex_count': len(coords), 'face_count': len(faces),
        'edge_count': len(edge_faces) + len(loose_edges),
        'triangles': tris, 'quads': quads, 'ngon_faces': ngons,
        'triangle_count': triangle_count,
        'degenerate_faces': degenerate_faces,
        'repeated_vertex_faces': repeated_vertex_faces,
        'duplicate_faces': duplicate_faces,
        'non_manifold_edges': non_manifold_edges, 'non_manifold_faces': non_manifold_faces,
        'boundary_edges': boundary_edges,
        'inconsistent_winding_faces': inconsistent_faces,
        'loose_vertices': loose_vertices, 'loose_edges': loose_edges,
        'zero_length_edges': zero_length_edges,
        'duplicate_vertices': duplicate_vertices,
    }


def _duplicate_vertices(coords, indices, distance):
    """Vertices within `distance` of an earlier vertex (grid hashing, 27 cells).

    Exact repeats need not occupy the grid again: they cannot affect any later
    distance test. Keep distinct nearby points, including already flagged ones,
    because they can put a later point within range when the first point cannot.
    """
    if distance <= 0.0:
        return set()
    cells = defaultdict(list)
    duplicates = set()
    exact = set()
    for i in sorted(indices):
        p = coords[i]
        point = tuple(p)
        if point in exact:
            duplicates.add(i)
            continue
        exact.add(point)
        cell = tuple(math.floor(c / distance) for c in p)
        found = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in cells.get((cell[0] + dx, cell[1] + dy, cell[2] + dz), ()):
                        if math.dist(p, coords[j]) <= distance:
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if found:
                break
        if found:
            duplicates.add(i)
        cells[cell].append(i)
    return duplicates


# (key, label, severity). ERROR makes the check fail; WARNING is advisory.
CHECKS = (
    ('non_manifold_edges', 'Non-manifold edges (3+ faces)', 'ERROR'),
    ('degenerate_faces', 'Degenerate (zero-area) faces', 'ERROR'),
    ('repeated_vertex_faces', 'Faces repeating a vertex', 'ERROR'),
    ('duplicate_faces', 'Duplicate faces', 'ERROR'),
    ('inconsistent_winding_faces', 'Faces with inconsistent winding', 'ERROR'),
    ('zero_length_edges', 'Zero-length edges', 'ERROR'),
    ('loose_vertices', 'Loose vertices', 'WARNING'),
    ('loose_edges', 'Loose edges', 'WARNING'),
    ('duplicate_vertices', 'Duplicate vertices (within merge distance)', 'WARNING'),
    ('boundary_edges', 'Open boundary edges', 'WARNING'),
    ('ngon_faces', 'N-gons (5+ sides)', 'WARNING'),
)


def evaluate(result, allow_ngons=True, allow_open=True):
    """Turn raw findings into (passed, [(severity, label, count)]) for reporting."""
    ignored = set()
    if allow_ngons:
        ignored.add('ngon_faces')
    if allow_open:
        ignored.add('boundary_edges')
    findings = []
    for key, label, severity in CHECKS:
        if key in ignored:
            continue
        count = len(result[key])
        if count:
            findings.append((severity, label, count))
    passed = not any(sev == 'ERROR' for sev, _, _ in findings)
    return passed, findings


def format_topology_report(name, result, passed, findings, merge_distance):
    lines = [
        'PROPFORGE -- TOPOLOGY CHECK',
        'Object: ' + name,
        f"Vertices: {result['vertex_count']:,} | Edges: {result['edge_count']:,} | "
        f"Faces: {result['face_count']:,}",
        f"Triangles: {result['triangles']:,} | Quads: {result['quads']:,} | "
        f"N-gons: {len(result['ngon_faces']):,}",
        f"Triangulated faces: {result['triangle_count']:,}",
        f'Merge distance: {merge_distance:g} metres (after modifiers and world scale)',
        '',
        'RESULT: ' + ('PASS' if passed else 'FAIL'),
    ]
    if findings:
        lines.extend(f'{sev}: {label}: {count:,}' for sev, label, count in findings)
    else:
        lines.append('No topology issues found.')
    lines.extend(['', 'Evaluated mesh (modifiers applied). Open boundaries and n-gons are '
                  'reported only when disallowed in the PropForge settings.'])
    return '\n'.join(lines) + '\n'
