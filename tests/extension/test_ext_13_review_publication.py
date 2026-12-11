"""Review output publication keeps recoverable previous files on errors."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import common_ext as C


class ReviewPublicationTests(unittest.TestCase):
    def setUp(self):
        self.render = C.submodule('render')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.work = self.folder / 'staged'
        self.work.mkdir()
        self.names = ['01.png', '02.png', 'info.txt']
        for name in self.names:
            (self.work / name).write_text('new ' + name)

    def test_late_publication_failure_restores_old_and_removes_new(self):
        (self.folder / '01.png').write_text('old 01')
        (self.folder / 'info.txt').write_text('old info')
        replace = os.replace

        def fail_info(source, dest):
            if Path(source) == self.work / 'info.txt':
                raise OSError('injected publication failure')
            return replace(source, dest)

        with patch.object(self.render.os, 'replace', side_effect=fail_info):
            with self.assertRaisesRegex(OSError, 'injected publication failure'):
                self.render._publish_review(self.work, self.folder, self.names)
        self.assertEqual((self.folder / '01.png').read_text(), 'old 01')
        self.assertFalse((self.folder / '02.png').exists())
        self.assertEqual((self.folder / 'info.txt').read_text(), 'old info')
        self.assertEqual(list(self.folder.glob('.review-recovery_*')), [])

    def test_failed_restore_keeps_backup_and_reports_location(self):
        (self.folder / '01.png').write_text('old 01')
        replace = os.replace

        def fail_publication_and_restore(source, dest):
            source = Path(source)
            if source == self.work / '02.png' or source.parent.name.startswith('.review-recovery_'):
                raise OSError('injected failure')
            return replace(source, dest)

        with patch.object(self.render.os, 'replace', side_effect=fail_publication_and_restore):
            with self.assertRaisesRegex(RuntimeError, 'restoration was incomplete') as error:
                self.render._publish_review(self.work, self.folder, self.names)
        recovery, = self.folder.glob('.review-recovery_*')
        self.assertIn(str(recovery), str(error.exception))
        self.assertEqual((recovery / '01.png').read_text(), 'old 01')

    def test_success_replaces_complete_set_and_cleans_backup(self):
        (self.folder / '01.png').write_text('old')
        self.render._publish_review(self.work, self.folder, self.names)
        for name in self.names:
            self.assertEqual((self.folder / name).read_text(), 'new ' + name)
        self.assertEqual(list(self.folder.glob('.review-recovery_*')), [])
