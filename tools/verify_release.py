"""Verify ZIP contents and install/execute it using a disposable Blender profile.

Run inside Blender with --python-exit-code 1 --python tools/verify_release.py --
--zip dist/propforge-0.2.0.zip [--require-gpu]. All evidence stays in tests/_output.
"""
import argparse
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', required=True, type=Path)
    parser.add_argument('--require-gpu', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    root = Path(__file__).resolve().parents[1]
    package = args.zip.resolve(strict=True)
    source = root / 'propforge'
    expected = {p.name: p.read_bytes() for p in source.iterdir() if p.is_file()}
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)), 'Duplicate ZIP entries'
        assert set(names) == set(expected), f'Unexpected ZIP contents: {set(names) ^ set(expected)}'
        assert archive.testzip() is None, 'Corrupt ZIP member'
        for name, data in expected.items():
            assert archive.read(name) == data, f'ZIP differs from working source: {name}'
        manifest = tomllib.loads(archive.read('blender_manifest.toml').decode())
        assert archive.read('LICENSE') == (root / 'LICENSE').read_bytes()
    output = root / 'tests' / '_output' / 'release'
    output.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='verify-', dir=output))
    env = os.environ.copy()
    for key, folder in {
        'BLENDER_USER_RESOURCES': 'profile', 'BLENDER_USER_CONFIG': 'config',
        'BLENDER_USER_SCRIPTS': 'scripts', 'BLENDER_USER_EXTENSIONS': 'extensions',
        'BLENDER_USER_DATAFILES': 'datafiles',
    }.items():
        path = run / folder
        path.mkdir()
        env[key] = str(path)
    base = [bpy.app.binary_path, '--background', '--offline-mode', '--python-exit-code', '1']

    def execute(label, arguments):
        proc = subprocess.run(base + arguments, env=env, capture_output=True,
                              text=True, encoding='utf-8', errors='replace', timeout=300)
        (run / (label + '.log')).write_text(proc.stdout + proc.stderr, encoding='utf-8')
        assert proc.returncode == 0, f'{label} failed ({proc.returncode}); see {run / (label + ".log")}'
        print(f'[Release verification] {label}: OK', flush=True)

    execute('validate-zip', ['--command', 'extension', 'validate', str(package)])
    execute('create-repo', ['--command', 'extension', 'repo-add', 'rc_test',
                           '--directory', str(run / 'installed'), '--clear-all'])
    execute('install-enable', ['--command', 'extension', 'install-file', str(package),
                              '--repo', 'rc_test', '--enable'])
    smoke_args = ['--python', str(root / 'tests' / 'release_smoke.py'), '--', '--output', str(run)]
    if args.require_gpu:
        smoke_args.append('--require-gpu')
    execute('installed-smoke', smoke_args)
    evidence = json.loads((run / 'smoke.json').read_text(encoding='utf-8'))
    evidence.update(zip=str(package), sha256=hashlib.sha256(package.read_bytes()).hexdigest(),
                    version=manifest['version'], archive_members=len(names), evidence_dir=str(run))
    (output / 'latest.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence, indent=2))
    print('[Release verification] ZIP, isolated install, restart, render/export, disable/re-enable -> OK')


if __name__ == '__main__':
    main()
