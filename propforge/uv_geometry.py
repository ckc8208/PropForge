# SPDX-License-Identifier: GPL-3.0-or-later
"""UV geometry and texel-density maths. Pure Python: no bpy dependency."""

import math
from collections import defaultdict

from .constants import OVERLAP_REL_EPS, UV_AREA_EPS, UV_EPS

def _cross2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _triangle_area(points):
    return abs(_cross2(*points)) * 0.5


def _tile_coverage(triangles, resolution=256):
    """Estimate union coverage in UV tile 0-1 using a grid of sample centers.

    Overlapping triangles count once. Invalid or collapsed triangles are
    excluded. Return None if finite coordinates overflow intermediate maths.
    """
    if not isinstance(resolution, int) or resolution <= 0:
        raise ValueError('coverage resolution must be a positive integer')
    rows = [0] * resolution
    full_row = (1 << resolution) - 1
    full_rows = 0
    # Bound the optimization's memory even for meshes with entirely unique UVs.
    seen = set()
    for points in triangles:
        if not all(math.isfinite(v) for point in points for v in point):
            continue
        area = _triangle_area(points)
        if not math.isfinite(area):
            return None
        if area <= UV_AREA_EPS:
            continue
        # Continue validating later triangles even when all samples are covered:
        # finite input can still overflow, in which case the estimate is N/A.
        if full_rows == resolution:
            continue
        if max(p[0] for p in points) < 0.0 or min(p[0] for p in points) > 1.0:
            continue
        bottom = max(0.0, min(p[1] for p in points))
        top = min(1.0, max(p[1] for p in points))
        if bottom > top:
            continue
        key = tuple(tuple(p) for p in points)
        if key in seen:
            continue
        if len(seen) < 65536:
            seen.add(key)
        first = max(0, math.ceil(bottom * resolution - 0.5))
        last = min(resolution - 1, math.floor(top * resolution - 0.5))
        for row in range(first, last + 1):
            if rows[row] == full_row:
                continue
            y = (row + 0.5) / resolution
            intersections = []
            for i in range(3):
                a, b = points[i], points[(i + 1) % 3]
                if min(a[1], b[1]) <= y <= max(a[1], b[1]):
                    if a[1] == b[1]:
                        intersections.extend((a[0], b[0]))
                    else:
                        denominator = b[1] - a[1]
                        numerator = y - a[1]
                        if not math.isfinite(denominator) or not math.isfinite(numerator):
                            return None
                        t = numerator / denominator
                        x = (1.0 - t) * a[0] + t * b[0]
                        if not math.isfinite(x):
                            return None
                        intersections.append(x)
            if not intersections:
                continue
            left, right = max(0.0, min(intersections)), min(1.0, max(intersections))
            if left > right:
                continue
            lo = max(0, math.ceil(left * resolution - 0.5))
            hi = min(resolution - 1, math.floor(right * resolution - 0.5))
            if lo <= hi:
                rows[row] |= ((1 << (hi - lo + 1)) - 1) << lo
                if rows[row] == full_row:
                    full_rows += 1
    return sum(row.bit_count() for row in rows) / (resolution * resolution)


def _intersection_area(a, b):
    """Sutherland-Hodgman clipping: containment counts; boundary contact does not."""
    polygon = list(a)
    if _cross2(*b) < 0:
        b = (b[0], b[2], b[1])
    for i in range(3):
        if not polygon:
            return 0.0
        start, end = b[i], b[(i + 1) % 3]
        output = []
        previous = polygon[-1]
        previous_d = _cross2(start, end, previous)
        for current in polygon:
            current_d = _cross2(start, end, current)
            if (current_d >= 0.0) != (previous_d >= 0.0):
                t = previous_d / (previous_d - current_d)
                output.append((previous[0] + t * (current[0] - previous[0]),
                               previous[1] + t * (current[1] - previous[1])))
            if current_d >= 0.0:
                output.append(current)
            previous, previous_d = current, current_d
        polygon = output
    if len(polygon) < 3:
        return 0.0
    # Translate to a polygon vertex to avoid cancellation far from UV origin.
    return abs(sum(_cross2(polygon[0], polygon[i], polygon[i + 1])
                   for i in range(1, len(polygon) - 1))) * 0.5


def _bounds(points):
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def _boxes_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class _UVTree:
    """2D bounding-volume tree: broad phase only; triangles are tested exactly."""
    def __init__(self, items, indices=None):
        if indices is None:
            indices = list(range(len(items)))
        self.indices = None
        self.left = self.right = None
        boxes = [items[i]['box'] for i in indices]
        self.box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                    max(b[2] for b in boxes), max(b[3] for b in boxes))
        if len(indices) <= 8:
            self.indices = indices
        else:
            axis = 0 if self.box[2] - self.box[0] >= self.box[3] - self.box[1] else 1
            indices.sort(key=lambda i: items[i]['box'][axis] + items[i]['box'][axis + 2])
            half = len(indices) // 2
            self.left = _UVTree(items, indices[:half])
            self.right = _UVTree(items, indices[half:])

    def query(self, box):
        stack = [self]
        while stack:
            node = stack.pop()
            if not _boxes_overlap(box, node.box):
                continue
            if node.indices is not None:
                yield from node.indices
            else:
                stack.extend((node.left, node.right))


def _overlapping_faces(triangles, progress=None):
    if not triangles:
        return set()
    tree = _UVTree(triangles)
    bad = set()
    for i, first in enumerate(triangles):
        if progress and i % 250 == 0:
            progress(i / len(triangles))
        # Query ALL triangles, including earlier/flagged faces. Once a face is
        # flagged it needs no more source queries, but remains a valid target.
        # This also avoids quadratic work on heavily stacked UVs.
        if first['face'] in bad:
            continue
        for j in tree.query(first['box']):
            if i == j:
                continue
            second = triangles[j]
            if not _boxes_overlap(first['box'], second['box']):
                continue
            threshold = max(UV_AREA_EPS, min(first['area'], second['area']) * OVERLAP_REL_EPS)
            if _intersection_area(first['uv'], second['uv']) > threshold:
                bad.update((first['face'], second['face']))
                break
    return bad


def _uv_islands(face_edges, face_count):
    """Join across mesh edges only when BOTH UV endpoints match."""
    parents = list(range(face_count))
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i
    edges = defaultdict(list)
    # Exact repeats can share a representative: they have the same tolerance
    # relationship to every future UV pair, so retaining each copy is redundant.
    # This keeps highly stacked non-manifold edges from growing quadratically.
    exact = defaultdict(dict)
    def close(a, b):
        return abs(a[0] - b[0]) <= UV_EPS and abs(a[1] - b[1]) <= UV_EPS
    for face, edge, uv_start, uv_end in face_edges:
        pair = (tuple(uv_start), tuple(uv_end))
        finite = all(math.isfinite(value) for uv in pair for value in uv)
        representative = exact[edge].get(pair) if finite else None
        if representative is not None:
            parents[root(face)] = root(representative)
            continue
        for other, other_start, other_end in edges[edge]:
            if close(uv_start, other_start) and close(uv_end, other_end):
                parents[root(face)] = root(other)
        edges[edge].append((face, uv_start, uv_end))
        if finite:
            exact[edge][pair] = face
    groups = defaultdict(set)
    for face in range(face_count):
        groups[root(face)].add(face)
    return sorted(groups.values(), key=min)


def _density_stats(samples, texture_size, tolerance):
    """samples = (face, UV area, world area in square meters)."""
    if not samples:
        return None, set()
    values = [(texture_size * math.sqrt(uv_area / area), area, face)
              for face, uv_area, area in samples]
    values.sort(key=lambda item: item[0])
    total_area = sum(v[1] for v in values)
    half = total_area * 0.5
    cumulative = 0.0
    median = values[-1][0]
    for density, area, _face in values:
        cumulative += area
        if cumulative >= half:
            median = density
            break
    mean = sum(d * a for d, a, _ in values) / total_area
    variance = sum(a * (d - mean) ** 2 for d, a, _ in values) / total_area
    lower, upper = median * (1 - tolerance / 100), median * (1 + tolerance / 100)
    bad = {face for d, _a, face in values if d < lower or d > upper}
    stats = dict(minimum=values[0][0], maximum=values[-1][0], median=median,
                 mean=mean, cv=math.sqrt(variance) / mean * 100,
                 ratio=values[-1][0] / values[0][0], triangles=len(values),
                 lower=lower, upper=upper)
    return stats, bad
