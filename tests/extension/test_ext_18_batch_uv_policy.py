"""Batch UV results explain its strict treatment of advisory findings."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import common_ext as C


class BatchUVPolicyTests(unittest.TestCase):
    def test_findings_fail_and_explain_advisory_policy(self):
        ops = C.submodule('operators')
        context = SimpleNamespace(scene=SimpleNamespace(propforge_texture_px=1024,
                                                        propforge_density_tolerance=25))
        for category in ('Overlapping UV faces', 'Invalid UV coordinates'):
            with self.subTest(category=category), \
                 patch.object(ops, '_audit_uv', return_value={'selected': {0}, 'categories': {category: {0}}}), \
                 patch.object(ops, '_format_uv_report', return_value=([], 'report')), \
                 patch.object(ops, '_write_report'):
                ok, detail = ops._batch_step(context, object(), 'uv')
                self.assertFalse(ok)
                self.assertIn('including advisories', detail)

    def test_clean_uv_passes(self):
        ops = C.submodule('operators')
        context = SimpleNamespace(scene=SimpleNamespace(propforge_texture_px=1024,
                                                        propforge_density_tolerance=25))
        with patch.object(ops, '_audit_uv', return_value={'selected': set()}), \
             patch.object(ops, '_format_uv_report', return_value=([], 'report')), \
             patch.object(ops, '_write_report'):
            self.assertEqual(ops._batch_step(context, object(), 'uv'), (True, 'no problem faces'))
