#!/usr/bin/env python3
"""Explicitly rerun exported fixed experiments AFTER reviewing their source.

The manifest proves internal consistency, not authenticity: an untrusted sender can
replace a program AND its checksum. This utility is not a sandbox. It never selects
custom Docker code, notebooks, model traces or third-party programs for execution.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import os


def checked_bytes(path: Path, root: Path, manifest: dict) -> bytes:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Unsafe exported path')
    relative = path.relative_to(root).as_posix()
    raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError('Exported file exceeds reproduction size limit: ' + relative)
    if hashlib.sha256(raw).hexdigest() != manifest['files'].get(relative):
        raise ValueError('Integrity mismatch: ' + relative)
    return raw


def main():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / 'export-manifest.json').read_text())
    successes = 0
    workers=sorted((root/'experiments').glob('*/sampling_worker.py'))+sorted((root/'experiments').glob('*/iris_worker.py'))
    for worker in workers:
        relative = worker.relative_to(root).as_posix()
        checked_bytes(worker, root, manifest)
        if worker.name=='iris_worker.py':
            checked_bytes(worker.parent/'iris.csv',root,manifest)
            checked_bytes(worker.parent/'data-provenance.json',root,manifest)
        inputs = checked_bytes(worker.parent / 'input.json', root, manifest)
        expected = json.loads(checked_bytes(worker.parent / 'expected.json', root, manifest))
        run = subprocess.run(
            [sys.executable, '-I', str(worker)], input=inputs,
            capture_output=True, timeout=30, check=True, env={**({'SYSTEMROOT':os.environ['SYSTEMROOT']} if 'SYSTEMROOT' in os.environ else {}),'PATH':os.defpath,'PYTHONIOENCODING':'utf-8'},
        )
        actual = json.loads(run.stdout)
        actual_python = actual.pop('python', None)
        expected_python = expected.pop('python', None)
        if actual != expected:
            raise ValueError('Numerical output differs: ' + relative + '; inspect the environment and inputs.')
        successes += 1
        print('MATCH', worker.parent.name)
        if actual_python != expected_python:
            print('Interpreter metadata differs; numerical payload matched exactly.')
    if not successes:
        raise ValueError('No supported fixed experiment is included in this export.')
    print(f'{successes} experiment(s) matched. This is reproducibility, not scientific validity.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(type(error).__name__ + ': ' + str(error))
