"""Batch panel explains unmet prerequisites without changing operator validation."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import common_ext as C


class Layout:
    def __init__(self):
        self.labels = []
        self.operators = []
        self.enabled = True

    def label(self, text, icon='NONE'):
        self.labels.append(text)

    def column(self, **kwargs):
        return self

    def row(self, **kwargs):
        return self

    def prop(self, *args, **kwargs):
        pass

    def operator(self, name, **kwargs):
        self.operators.append((name, self.enabled))


class BatchPanelReadinessTests(unittest.TestCase):
    def draw_panel(self, selected, steps, saved, mode='OBJECT'):
        scene = SimpleNamespace(propforge_last_batch='')
        for key in ('topology', 'uv', 'render', 'export'):
            setattr(scene, 'propforge_batch_' + key, key in steps)
        context = SimpleNamespace(scene=scene, mode=mode,
                                  selected_objects=[SimpleNamespace(type=kind) for kind in selected])
        layout = Layout()
        ui = C.submodule('ui')
        fake_bpy = SimpleNamespace(data=SimpleNamespace(filepath='saved.blend' if saved else ''))
        with patch.object(ui, 'bpy', fake_bpy):
            ui.PROPFORGE_PT_batch.draw(SimpleNamespace(layout=layout), context)
        return layout

    def test_missing_mesh_has_actionable_hint(self):
        layout = self.draw_panel(['LIGHT'], {'topology'}, saved=True)
        self.assertIn('Select a mesh to process.', layout.labels)
        self.assertEqual(layout.operators, [('propforge.batch', False)])

    def test_no_steps_has_actionable_hint(self):
        layout = self.draw_panel(['MESH'], set(), saved=True)
        self.assertIn('Select at least one batch step.', layout.labels)
        self.assertEqual(layout.operators, [('propforge.batch', False)])

    def test_unsaved_render_or_export_has_hint(self):
        for step in ('render', 'export'):
            with self.subTest(step=step):
                layout = self.draw_panel(['MESH'], {step}, saved=False)
                self.assertIn('Save .blend for selected batch steps.', layout.labels)
                self.assertEqual(layout.operators, [('propforge.batch', False)])

    def test_unsupported_mode_has_actionable_hint(self):
        layout = self.draw_panel(['MESH'], {'topology'}, saved=True, mode='SCULPT')
        self.assertIn('Switch to Object or Edit Mode.', layout.labels)
        self.assertEqual(layout.operators, [('propforge.batch', False)])

    def test_object_and_edit_modes_allow_batch(self):
        for mode in ('OBJECT', 'EDIT_MESH'):
            with self.subTest(mode=mode):
                layout = self.draw_panel(['MESH'], {'topology'}, saved=True, mode=mode)
                self.assertEqual(layout.operators, [('propforge.batch', True)])

    def test_checks_work_unsaved_and_outputs_work_saved(self):
        for steps, saved in (({'topology', 'uv'}, False), ({'render', 'export'}, True)):
            with self.subTest(steps=steps, saved=saved):
                layout = self.draw_panel(['MESH'], steps, saved)
                self.assertEqual(layout.operators, [('propforge.batch', True)])
                self.assertEqual(layout.labels, ['1 selected mesh object(s)'])
