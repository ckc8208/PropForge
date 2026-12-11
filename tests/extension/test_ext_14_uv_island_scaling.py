"""UV island connectivity remains correct for large shared-edge stacks."""
import random
import unittest

import common_ext as C


def reference_islands(entries, count, epsilon):
    """Independent pairwise graph walk for small fixtures."""
    adjacency = [set() for _ in range(count)]
    for i, (face, edge, start, end) in enumerate(entries):
        for other, other_edge, other_start, other_end in entries[:i]:
            if edge == other_edge and all(
                abs(a - b) <= epsilon
                for point, other_point in ((start, other_start), (end, other_end))
                for a, b in zip(point, other_point)
            ):
                adjacency[face].add(other)
                adjacency[other].add(face)
    remaining = set(range(count))
    islands = []
    while remaining:
        stack = [min(remaining)]
        remaining.remove(stack[0])
        component = set(stack)
        while stack:
            for other in adjacency[stack.pop()] & remaining:
                remaining.remove(other)
                component.add(other)
                stack.append(other)
        islands.append(component)
    return islands


class UVIslandScalingTests(unittest.TestCase):
    def setUp(self):
        self.geometry = C.submodule('uv_geometry')
        self.eps = C.submodule('constants').UV_EPS

    def test_exact_repeats_and_tolerance_bridges_match_pairwise_graph(self):
        # A repeated exact pair and a later intermediate pair bridge pairs that
        # do not directly match; distant and separate-edge faces stay isolated.
        e = self.eps
        values = [0, 1.8 * e, 0, 0.9 * e, 5 * e, 5 * e, 8 * e]
        entries = [(i, 0, (v, 0), (1, 0)) for i, v in enumerate(values)]
        entries += [(7, 1, (0, 0), (1, 0)), (8, 1, (0, 0), (1, 0))]
        expected = reference_islands(entries, 10, e)
        self.assertEqual(self.geometry._uv_islands(entries, 10), expected)
        self.assertEqual(expected, [{0, 1, 2, 3}, {4, 5}, {6}, {7, 8}, {9}])

    def test_seeded_mixed_uv_pairs_match_pairwise_graph(self):
        randomizer = random.Random(73)
        e = self.eps
        entries = []
        for face in range(100):
            start = (randomizer.randrange(12) * e / 2, randomizer.randrange(3) * e)
            end = (1.0, randomizer.randrange(4) * e)
            entries.append((face, randomizer.randrange(3), start, end))
        self.assertEqual(self.geometry._uv_islands(entries, 100),
                         reference_islands(entries, 100, e))

    def test_large_identical_stack_forms_one_island(self):
        count = 20000
        entries = [(face, 42, (0.0, 0.0), (1.0, 0.0)) for face in range(count)]
        self.assertEqual(self.geometry._uv_islands(entries, count), [set(range(count))])

    def test_nonfinite_coordinates_do_not_match_themselves(self):
        nan = float('nan')
        entries = [(0, 1, (nan, 0), (1, 0)), (1, 1, (nan, 0), (1, 0))]
        self.assertEqual(self.geometry._uv_islands(entries, 2), [{0}, {1}])
