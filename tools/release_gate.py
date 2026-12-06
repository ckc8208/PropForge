"""Offline release gate. Runs with Blender's bundled Python; never calls an API."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib


ROOT = Path(__file__).resolve().parents[1]
BYPASS_FLAGS = ('PROPFORGE_SKIP_RENDER', 'PROPFORGE_SKIP_SLOW',
                'PROPFORGE_ALLOW_OTHER_VERSION')


class ProcessCleanupError(RuntimeError):
    """Keep the gate lock when terminating a timed-out process tree failed."""


def run_process(command, env, stream, timeout):
    options = dict(cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if os.name == 'nt':
        options['creationflags'] = subprocess.CREATE_NO_WINDOW
    else:
        options['start_new_session'] = True
    process = subprocess.Popen(command, **options)
    try:
        return process.wait(timeout=timeout)
    except BaseException:
        # Kill only this stage's process tree, including verifier-spawned Blender.
        # Do it before wait() reaps the parent and before releasing the gate lock.
        try:
            if os.name == 'nt':
                killer = Path(os.environ['SystemRoot']) / 'System32' / 'taskkill.exe'
                killed = subprocess.run([str(killer), '/PID', str(process.pid), '/T', '/F'],
                                        stdout=stream, stderr=subprocess.STDOUT, timeout=30,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
                if killed.returncode:
                    raise RuntimeError('taskkill did not confirm process-tree termination')
            else:
                os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=30)
        except BaseException as error:
            raise ProcessCleanupError(
                f'Inspect stage process {process.pid} and its children before clearing the gate lock') from error
        raise


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args, root=ROOT):
    return subprocess.check_output(['git', '-C', str(root), *args],
                                   text=True, encoding='utf-8').strip()


def snapshot(root=ROOT):
    names = git('ls-files', '-z', '--cached', '--others', '--exclude-standard', root=root)
    return {name: sha256(root / name) if (root / name).is_file() else None
            for name in sorted(set(names.split('\0'))) if name}


def clean_environment(original, run):
    env = original.copy()
    for key in BYPASS_FLAGS:
        env.pop(key, None)
    # Isolate all child Blender processes from the user's profile.
    for key in ('RESOURCES', 'CONFIG', 'SCRIPTS', 'EXTENSIONS', 'DATAFILES'):
        folder = run / ('profile-' + key.lower())
        folder.mkdir(exist_ok=True)
        env['BLENDER_USER_' + key] = str(folder)
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def parse_suite_summary(output, label, minimum):
    pattern = (re.escape('[' + label + ']') +
               r' ran=(\d+) failures=(\d+) errors=(\d+) skipped=(\d+) -> (OK|FAILED)')
    matches = re.findall(pattern, output)
    if len(matches) != 1:
        raise RuntimeError(f'{label}: expected exactly one test summary')
    ran, failures, errors, skipped = map(int, matches[0][:4])
    if ran < minimum or failures or errors or skipped or matches[0][4] != 'OK':
        raise RuntimeError(f'{label}: incomplete or failed suite: {matches[0]}')
    return dict(ran=ran, failures=failures, errors=errors, skipped=skipped)


def validate_smoke_evidence(evidence, package, version, require_gpu):
    if (evidence.get('result') != 'PASS' or evidence.get('version') != version
            or evidence.get('sha256') != sha256(package)
            or Path(evidence.get('zip', '')).resolve() != package.resolve()):
        raise RuntimeError('Installed smoke evidence does not match this candidate')
    if require_gpu and not re.search(r'Used: GPU \((OPTIX|CUDA|HIP|METAL|ONEAPI)\)',
                                     evidence.get('render_device', ''), re.I):
        raise RuntimeError('A GPU render was required but not verified')


def run_gate(blender, require_gpu=False, timeout=900):
    output = ROOT / 'tests' / '_output' / 'release-gate'
    output.mkdir(parents=True, exist_ok=True)
    lock = output / 'running.lock'
    # Concurrent runs share test fixtures. Refuse, without changing an active run.
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as error:
        raise RuntimeError(f'Another gate may be running; inspect {lock} before retrying') from error
    with os.fdopen(handle, 'w') as stream:
        stream.write(json.dumps(dict(pid=os.getpid(), started_utc=now())))
    run = None
    report = dict(result='RUNNING', started_utc=now(), require_gpu=require_gpu, steps=[])
    try:
        run = Path(tempfile.mkdtemp(prefix='run-', dir=output))
        report['evidence_dir'] = str(run)
        report['commit'] = git('rev-parse', 'HEAD')
        report['working_tree_status'] = git('status', '--porcelain=v1')
        before = snapshot()
        report['source_digest'] = hashlib.sha256(
            json.dumps(before, sort_keys=True).encode()).hexdigest()
        write_json(run / 'source-files.json', before)
        write_json(run / 'result.json', report)
        write_json(output / 'latest.json', report)
        env = clean_environment(os.environ, run)
        base = [str(blender), '--background', '--factory-startup', '--offline-mode',
                '--python-exit-code', '1']

        def execute(label, args):
            log = run / (label + '.log')
            step = dict(name=label, started_utc=now(), log=str(log), command=base + args)
            report['steps'].append(step)
            print(f'[Release gate] {label}...', flush=True)
            # Stream directly to a durable log, including output before a timeout.
            with log.open('w', encoding='utf-8') as stream:
                exit_code = run_process(base + args, env, stream, timeout)
            step.update(exit_code=exit_code, finished_utc=now())
            if exit_code:
                raise RuntimeError(f'{label} failed ({exit_code}); see {log}')
            return log.read_text(encoding='utf-8', errors='replace')

        execute('gate-tests', ['--python', str(ROOT / 'tools' / 'tests' / 'test_release_gate.py')])
        report['tests'] = {}
        for name, runner, label, minimum in (
                ('baseline', 'blender_baseline/run_baseline.py', 'PropForge tests', 32),
                ('extension', 'extension/run_extension.py', 'PropForge ext tests', 146)):
            log = execute(name, ['--python', str(ROOT / 'tests' / runner), '--', '-v'])
            report['tests'][name] = parse_suite_summary(log, label, minimum)
            print(f'[Release gate] {name}: {report["tests"][name]}', flush=True)

        manifest = tomllib.loads((ROOT / 'propforge' / 'blender_manifest.toml').read_text())
        version = manifest['version']
        report['version'] = version
        build = run / 'package'
        build.mkdir()
        execute('validate-source', ['--command', 'extension', 'validate', str(ROOT / 'propforge')])
        execute('build', ['--command', 'extension', 'build', '--source-dir', str(ROOT / 'propforge'),
                          '--output-dir', str(build)])
        package = build / f'propforge-{version}.zip'
        evidence_path = run / 'installed-evidence.json'
        args = ['--python', str(ROOT / 'tools' / 'verify_release.py'), '--', '--zip',
                str(package), '--report', str(evidence_path)]
        if require_gpu:
            args.append('--require-gpu')
        execute('installed-package', args)
        evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
        validate_smoke_evidence(evidence, package, version, require_gpu)
        if snapshot() != before or git('rev-parse', 'HEAD') != report['commit']:
            raise RuntimeError('Source changed during verification; rerun on a stable checkout')

        checksum = sha256(package)
        checksum_file = package.with_suffix('.zip.sha256')
        checksum_file.write_text(checksum + '  ' + package.name + '\n', encoding='utf-8')
        dist = ROOT / 'dist'
        dist.mkdir(exist_ok=True)
        # Retain prior artifacts before promoting the fully verified candidate.
        for file in (package, checksum_file):
            destination = dist / file.name
            if destination.exists():
                previous = run / 'previous-dist'
                previous.mkdir(exist_ok=True)
                shutil.copy2(destination, previous / file.name)
            staged = dist / (file.name + '.tmp')
            shutil.copy2(file, staged)
            os.replace(staged, destination)
        report.update(result='PASS', finished_utc=now(), sha256=checksum,
                      package=str(dist / package.name), installed_evidence=evidence)
        print(f'[Release gate] PASS: {dist / package.name}\nSHA256: {checksum}', flush=True)
        return report
    except BaseException as error:
        report.update(result='FAIL', finished_utc=now(), error=str(error))
        if isinstance(error, ProcessCleanupError):
            report['cleanup_required'] = True
        raise
    finally:
        try:
            if run is not None:
                write_json(run / 'result.json', report)
                write_json(output / 'latest.json', report)
        finally:
            if not report.get('cleanup_required'):
                lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', type=Path)
    parser.add_argument('--require-gpu', action='store_true')
    parser.add_argument('--timeout', type=int, default=900, help='Seconds allowed per stage')
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    if args.timeout < 30:
        parser.error('--timeout must be at least 30 seconds')
    if args.blender is None:
        import bpy
        args.blender = Path(bpy.app.binary_path)
    run_gate(args.blender.resolve(strict=True), args.require_gpu, args.timeout)


if __name__ == '__main__':
    main()
