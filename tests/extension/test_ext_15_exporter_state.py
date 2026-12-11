"""Exporter registration is restored on success and error."""
import unittest
from unittest.mock import patch

import addon_utils
import common_ext as C


class ExporterStateTests(unittest.TestCase):
    def setUp(self):
        self.export = C.submodule('export')
        self.preset = C.submodule('presets').get_preset('UNREAL')

    def test_newly_loaded_exporter_is_disabled_after_failure(self):
        with patch.object(addon_utils, 'check', side_effect=[(False, False), (False, True)]), \
             patch.object(addon_utils, 'disable') as disable, \
             patch.object(self.export, '_exporter_operator', return_value=object()):
            with self.assertRaisesRegex(RuntimeError, 'export failed'):
                with self.export._scoped_exporter(self.preset):
                    raise RuntimeError('export failed')
            disable.assert_called_once_with(self.preset.addon, default_set=False)

    def test_previously_loaded_exporter_is_left_loaded(self):
        with patch.object(addon_utils, 'check', return_value=(True, True)), \
             patch.object(addon_utils, 'disable') as disable, \
             patch.object(self.export, '_exporter_operator', return_value=object()):
            with self.export._scoped_exporter(self.preset):
                pass
            disable.assert_not_called()

    def test_failed_lookup_still_restores_newly_loaded_addon(self):
        with patch.object(addon_utils, 'check', side_effect=[(False, False), (False, True)]), \
             patch.object(addon_utils, 'disable') as disable, \
             patch.object(self.export, '_exporter_operator', side_effect=RuntimeError('lookup failed')):
            with self.assertRaisesRegex(RuntimeError, 'lookup failed'):
                with self.export._scoped_exporter(self.preset):
                    pass
            disable.assert_called_once_with(self.preset.addon, default_set=False)
