"""Verify a real v0.2.0 to v1.0.0 ZIP upgrade in a disposable offline profile.

Run inside Blender with --background --factory-startup --offline-mode
--python-exit-code 1 --python tools/verify_upgrade.py --
--from-zip dist/propforge-0.2.0.zip --to-zip dist/propforge-1.0.0.zip.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import zipfile

import bpy


PUBLISHED_V020_SHA256 = 'a96527c935a74c6aa4a6ad001b10a2c14dab365b14ba358af1bc4437b81e6df3'


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, f'Corrupt package: {path.name}'
        return tomllib.loads(archive.read('blender_manifest.toml').decode('utf-8'))


def verify(args, root):
    old_package = args.from_zip.resolve(strict=True)
    new_package = args.to_zip.resolve(strict=True)
    old_manifest, new_manifest = manifest(old_package), manifest(new_package)
    assert old_manifest['id'] == new_manifest['id'] == 'propforge'
    assert old_manifest['version'] == '0.2.0'
    assert new_manifest['version'] == '1.0.0', 'This gate verifies the stable v1.0.0 upgrade'
    assert sha256(old_package) == PUBLISHED_V020_SHA256, 'Baseline differs from published v0.2.0 ZIP'
    output = root / 'tests' / '_output' / 'upgrade'
    output.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='verify-', dir=output))
    env = os.environ.copy()
    for key in ('RESOURCES', 'CONFIG', 'SCRIPTS', 'EXTENSIONS', 'DATAFILES'):
        folder = run / ('profile-' + key.lower())
        folder.mkdir()
        env['BLENDER_USER_' + key] = str(folder)
    base = [bpy.app.binary_path, '--background', '--offline-mode', '--python-exit-code', '1']
    steps = []

    def execute(label, arguments):
        log = run / (label + '.log')
        with log.open('w', encoding='utf-8') as stream:
            process = subprocess.run(base + arguments, cwd=root, env=env,
                                     stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        steps.append(dict(name=label, exit_code=process.returncode, log=str(log)))
        assert process.returncode == 0, f'{label} failed ({process.returncode}); see {log}'
        print(f'[Upgrade verification] {label}: OK', flush=True)

    def smoke(phase, version=None):
        args = ['--python', str(root / 'tests' / 'upgrade_smoke.py'), '--',
                '--phase', phase, '--output', str(run)]
        if version:
            args += ['--expected-version', version]
        execute(phase, args)

    execute('create-repository', ['--command', 'extension', 'repo-add', 'upgrade_test',
                                  '--directory', str(run / 'installed'), '--clear-all'])
    execute('install-v020', ['--command', 'extension', 'install-file', str(old_package),
                              '--repo', 'upgrade_test', '--enable'])
    smoke('create', old_manifest['version'])
    saved_scene = run / 'upgrade-source.blend'
    saved_hash = sha256(saved_scene)
    execute('upgrade-v100', ['--command', 'extension', 'install-file', str(new_package),
                              '--repo', 'upgrade_test', '--enable'])
    smoke('upgraded', new_manifest['version'])
    execute('remove-v100', ['--command', 'extension', 'remove', 'upgrade_test.propforge'])
    smoke('removed')
    assert sha256(saved_scene) == saved_hash, 'Upgrade workflow rewrote the original saved scene'
    return dict(result='PASS', blender=bpy.app.version_string, blender_build=bpy.app.build_hash.decode(),
                from_version=old_manifest['version'], to_version=new_manifest['version'],
                from_zip=str(old_package), from_sha256=sha256(old_package),
                to_zip=str(new_package), to_sha256=sha256(new_package),
                original_scene_sha256=saved_hash, original_scene_unchanged=True,
                evidence_dir=str(run), steps=steps,
                upgraded=json.loads((run / 'upgraded.json').read_text(encoding='utf-8')),
                removed=json.loads((run / 'removed.json').read_text(encoding='utf-8')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-zip', required=True, type=Path)
    parser.add_argument('--to-zip', required=True, type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    root = Path(__file__).resolve().parents[1]
    report = args.report or root / 'tests' / '_output' / 'upgrade' / 'latest.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    evidence = dict(result='RUNNING', started_utc=datetime.now(timezone.utc).isoformat())
    report.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    try:
        evidence.update(verify(args, root))
        print('[Upgrade verification] v0.2.0 -> v1.0.0, settings, user data, removal -> OK', flush=True)
    except BaseException as error:
        evidence.update(result='FAIL', error=str(error))
        raise
    finally:
        evidence['finished_utc'] = datetime.now(timezone.utc).isoformat()
        temporary = report.with_suffix(report.suffix + '.tmp')
        temporary.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, report)


if __name__ == '__main__':
    main()
