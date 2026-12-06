"""Regression checks for release decisions; run inside Blender's bundled Python."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import release_gate as gate
import verify_release


class ReleaseGateTests(unittest.TestCase):
    def summary(self, **changes):
        values = dict(ran=146, failures=0, errors=0, skipped=0, result='OK')
        values.update(changes)
        return ('[PropForge ext tests] ran={ran} failures={failures} errors={errors} '
                'skipped={skipped} -> {result}').format(**values)

    def parse(self, text):
        return gate.parse_suite_summary(text, 'PropForge ext tests', 146)

    def test_complete_suite_passes(self):
        self.assertEqual(self.parse(self.summary())['ran'], 146)

    def test_skips_cannot_pass_release_gate(self):
        with self.assertRaises(RuntimeError):
            self.parse(self.summary(skipped=1))

    def test_reduced_discovery_cannot_pass(self):
        with self.assertRaises(RuntimeError):
            self.parse(self.summary(ran=145))

    def test_failure_even_with_ok_marker_cannot_pass(self):
        for change in (dict(failures=1), dict(errors=1), dict(result='FAILED')):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                self.parse(self.summary(**change))

    def test_missing_and_duplicate_summaries_cannot_pass(self):
        for text in ('', self.summary() + '\n' + self.summary()):
            with self.subTest(text=text), self.assertRaises(RuntimeError):
                self.parse(text)

    def test_bypasses_removed_only_from_child_environment(self):
        original = dict(os.environ)
        original.update({name: '1' for name in gate.BYPASS_FLAGS})
        with tempfile.TemporaryDirectory() as directory:
            env = gate.clean_environment(original, Path(directory))
            for name in gate.BYPASS_FLAGS:
                self.assertNotIn(name, env)
                self.assertEqual(original[name], '1')
            self.assertTrue(Path(env['BLENDER_USER_CONFIG']).is_dir())

    def evidence(self, package, device='GPU (OPTIX)'):
        return dict(result='PASS', version='0.2.0', zip=str(package),
                    sha256=gate.sha256(package), render_device='Used: ' + device)

    def test_gpu_requirement_accepts_supported_backends(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / 'candidate.zip'
            package.write_bytes(b'candidate')
            for backend in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
                gate.validate_smoke_evidence(self.evidence(package, f'GPU ({backend})'),
                                             package, '0.2.0', True)

    def test_cpu_fallback_does_not_satisfy_gpu_requirement(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / 'candidate.zip'
            package.write_bytes(b'candidate')
            with self.assertRaises(RuntimeError):
                gate.validate_smoke_evidence(self.evidence(package, 'CPU'), package, '0.2.0', True)

    def test_stale_smoke_evidence_cannot_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / 'candidate.zip'
            package.write_bytes(b'candidate')
            for change in (dict(result='RUNNING'), dict(version='0.1.0'),
                           dict(sha256='old'), dict(zip=str(package.parent / 'old.zip'))):
                evidence = self.evidence(package)
                evidence.update(change)
                with self.subTest(change=change), self.assertRaises(RuntimeError):
                    gate.validate_smoke_evidence(evidence, package, '0.2.0', True)

    def test_failed_verification_replaces_prior_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / 'evidence.json'
            report.write_text('{"result":"PASS"}', encoding='utf-8')
            argv = ['blender', '--', '--zip', str(Path(directory) / 'absent.zip'),
                    '--report', str(report)]
            with patch.object(sys, 'argv', argv), self.assertRaises(FileNotFoundError):
                verify_release.main()
            self.assertEqual(json.loads(report.read_text())['result'], 'FAIL')

    def test_failed_stage_preserves_dist_and_records_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'dist').mkdir()
            package = root / 'dist' / 'propforge-0.2.0.zip'
            package.write_bytes(b'prior candidate')
            with patch.object(gate, 'ROOT', root), patch.object(gate, 'git', return_value='revision'), \
                    patch.object(gate, 'snapshot', return_value={}), \
                    patch.object(gate, 'run_process', return_value=1), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                gate.run_gate(Path('blender'))
            self.assertEqual(package.read_bytes(), b'prior candidate')
            evidence = root / 'tests' / '_output' / 'release-gate'
            self.assertEqual(json.loads((evidence / 'latest.json').read_text())['result'], 'FAIL')
            self.assertFalse((evidence / 'running.lock').exists())

    def test_timeout_terminates_process_tree_before_returning(self):
        process = Mock(pid=43210)
        process.wait.side_effect = [subprocess.TimeoutExpired('blender', 30), 1]
        with patch.object(gate.subprocess, 'Popen', return_value=process), \
                patch.object(gate.subprocess, 'run', return_value=Mock(returncode=0)) as terminate, \
                patch.object(gate.os, 'killpg', create=True) as kill_group, \
                self.assertRaises(subprocess.TimeoutExpired):
            gate.run_process(['blender'], {}, io.StringIO(), 30)
        if os.name == 'nt':
            self.assertEqual(terminate.call_args.args[0][1:], ['/PID', '43210', '/T', '/F'])
        else:
            kill_group.assert_called_once_with(43210, gate.signal.SIGKILL)
        self.assertEqual(process.wait.call_count, 2)

    def test_cleanup_failure_keeps_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(gate, 'ROOT', root), patch.object(gate, 'git', return_value='revision'), \
                    patch.object(gate, 'snapshot', return_value={}), \
                    patch.object(gate, 'run_process', side_effect=gate.ProcessCleanupError('inspect children')), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(gate.ProcessCleanupError):
                gate.run_gate(Path('blender'))
            evidence = root / 'tests' / '_output' / 'release-gate'
            self.assertTrue((evidence / 'running.lock').exists())
            self.assertTrue(json.loads((evidence / 'latest.json').read_text())['cleanup_required'])

    def test_concurrent_gate_is_rejected_without_changing_active_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / 'tests' / '_output' / 'release-gate'
            evidence.mkdir(parents=True)
            (evidence / 'running.lock').write_text('active')
            (evidence / 'latest.json').write_text('{"result":"RUNNING"}')
            with patch.object(gate, 'ROOT', root), self.assertRaises(RuntimeError):
                gate.run_gate(Path('blender'))
            self.assertEqual((evidence / 'running.lock').read_text(), 'active')
            self.assertEqual(json.loads((evidence / 'latest.json').read_text())['result'], 'RUNNING')


if __name__ == '__main__':
    unittest.main(argv=[__file__], verbosity=2)
