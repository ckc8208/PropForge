"""Single-object panel readiness and cached result context."""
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

    def box(self):
        return self

    def prop(self, *args, **kwargs):
        pass

    def operator(self, name, **kwargs):
        self.operators.append((name, self.enabled))


def mesh(name='Cube', selected=True):
    return SimpleNamespace(type='MESH', name=name, select_get=lambda: selected)


class SingleActionPanelTests(unittest.TestCase):
    def draw(self, panel, obj, mode='OBJECT', saved=True, **scene_values):
        ui = C.submodule('ui')
        layout = Layout()
        scene = SimpleNamespace(**scene_values)
        context = SimpleNamespace(scene=scene, active_object=obj, mode=mode)
        fake_bpy = SimpleNamespace(data=SimpleNamespace(filepath='saved.blend' if saved else ''))
        with patch.object(ui, 'bpy', fake_bpy):
            getattr(ui, panel).draw(SimpleNamespace(layout=layout), context)
        return layout

    def test_render_and_export_explain_prerequisites(self):
        panels = (('PROPFORGE_PT_render', 'propforge.render'),
                  ('PROPFORGE_PT_export', 'propforge.export_preset'))
        cases = ((None, 'OBJECT', True, 'Select an active mesh.'),
                 (mesh(selected=False), 'OBJECT', True, 'Select an active mesh.'),
                 (mesh(), 'SCULPT', True, 'Switch to Object or Edit Mode.'),
                 (mesh(), 'OBJECT', False, 'Save .blend before this operation.'))
        for panel, operator in panels:
            for obj, mode, saved, hint in cases:
                with self.subTest(panel=panel, hint=hint):
                    layout = self.draw(panel, obj, mode, saved)
                    self.assertIn(hint, layout.labels)
                    self.assertEqual(layout.operators, [(operator, False)])
            for mode in ('OBJECT', 'EDIT_MESH'):
                with self.subTest(panel=panel, mode=mode):
                    layout = self.draw(panel, mesh(), mode)
                    self.assertEqual(layout.operators, [(operator, True)])
                    self.assertFalse(layout.labels)

    def test_cached_results_explain_object_and_edit_staleness(self):
        cases = (('PROPFORGE_PT_topology', dict(propforge_last_topology='Old\nTopology: PASS')),
                 ('PROPFORGE_PT_uv', dict(propforge_last_uv='No issues',
                                          propforge_last_uv_object='Old')))
        for panel, values in cases:
            with self.subTest(panel=panel):
                other = self.draw(panel, mesh('New'), **values)
                self.assertIn('Result is for a different object.', other.labels)
                self.assertIn('Recheck after editing.', other.labels)
                same = self.draw(panel, mesh('Old'), **values)
                self.assertNotIn('Result is for a different object.', same.labels)
                self.assertIn('Recheck after editing.', same.labels)
