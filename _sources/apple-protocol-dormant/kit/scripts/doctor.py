#!/usr/bin/env python3
"""Read-only environment preflight. Missing required tools produce a failing exit.

No dependency installation, account access, network request or simulator change.
Optional output is a new file only; historical validation reports are untouched.
"""
from __future__ import annotations
import argparse
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version as package_version
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tomllib
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]


def probe(command: str, arguments: list[str]) -> dict[str, object]:
    executable = shutil.which(command)
    if not executable:
        return {'available': False, 'status': 'MISSING', 'command': command}
    try:
        result = subprocess.run([executable, *arguments], capture_output=True, text=True, timeout=10, check=False)
        lines = (result.stdout or result.stderr).strip().splitlines()
        return {'available': True, 'status': 'PASS' if result.returncode == 0 else 'FAIL',
                'version': lines[0][:250] if lines else '', 'exit_code': result.returncode}
    except (OSError, subprocess.SubprocessError) as error:
        return {'available': True, 'status': 'FAIL', 'error': type(error).__name__}


def report(root: Path, profile: str = 'core', *, inspect: Callable = probe,
           installed: Callable = package_version, python: tuple[int, int] | None = None,
           in_venv: bool | None = None, system: str | None = None,
           xcodegen: str | None = None) -> dict[str, object]:
    if profile not in {'core', 'native'}:
        raise ValueError('Select the core or native verification profile')
    root = root.resolve(strict=True)
    python = python or (sys.version_info.major, sys.version_info.minor)
    in_venv = (sys.prefix != sys.base_prefix) if in_venv is None else in_venv
    system = platform.system() if system is None else system
    checks: list[dict] = []
    def check(name: str, passed: bool, detail: object, required: bool = True) -> None:
        checks.append({'name': name, 'status': 'PASS' if passed else 'BLOCKED' if required else 'UNAVAILABLE_OPTIONAL', 'required': required, 'detail': detail})
    check('python', (3, 12) <= python < (3, 15), '.'.join(map(str, python)))
    check('virtual_environment', in_venv, 'Activate the dedicated environment before bootstrap/verification')
    configuration = tomllib.loads((root/'pyproject.toml').read_text())
    for requirement in configuration['project']['dependencies']:
        match = re.fullmatch(r'([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)', requirement)
        if not match:
            raise ValueError('Doctor requires explicit runtime dependency pins: '+requirement)
        name, wanted = match.groups()
        try:
            actual = installed(name)
        except PackageNotFoundError:
            actual = None
        check('python_dependency:'+name, actual == wanted, {'expected': wanted, 'installed': actual})
    for tool, arguments in (('node', ['--version']), ('npm', ['--version']), ('git', ['--version'])):
        result = inspect(tool, arguments)
        valid = result.get('status') == 'PASS'
        if tool == 'node' and valid:
            match = re.match(r'^v?(\d+)\.', str(result.get('version', '')))
            valid = bool(match and 22 <= int(match[1]) < 27)
        check(tool, valid, result)
    expected_typescript = json.loads((root/'package.json').read_text())['devDependencies']['typescript']
    try:
        actual_typescript = json.loads((root/'node_modules/typescript/package.json').read_text())['version']
    except (OSError, ValueError, KeyError):
        actual_typescript = None
    check('local_typescript', actual_typescript == expected_typescript and (root/'node_modules/typescript/bin/tsc').is_file(),
          {'expected': expected_typescript, 'installed': actual_typescript, 'action': 'Run reviewed npm ci via bootstrap'})
    if profile == 'native':
        check('macOS', system == 'Darwin', system)
        xcode = inspect('xcodebuild', ['-version'])
        match = re.match(r'^Xcode\s+(\d+)(?:\.|$)', str(xcode.get('version', '')))
        check('xcode', xcode.get('status') == 'PASS' and bool(match and int(match[1]) >= 26), xcode)
        swift = inspect('swift', ['--version'])
        check('swift', swift.get('status') == 'PASS', swift)
        lock = json.loads((root/'app-kit/config/toolchain-lock.json').read_text())['xcodegen']['version']
        generator = inspect(xcodegen or os.environ.get('XCODEGEN', 'xcodegen'), ['--version'])
        check('xcodegen', generator.get('status') == 'PASS' and re.search(r'(?<![\d.])'+re.escape(lock)+r'(?![\d.])', str(generator.get('version', ''))) is not None, {'expected': lock, **generator})
    passed = all(item['status'] == 'PASS' for item in checks if item['required'])
    return {'status': 'PASS' if passed else 'BLOCKED', 'profile': profile, 'checked_at': datetime.now(UTC).isoformat(),
            'root': str(root), 'checks': checks, 'scope': 'environment_preflight_not_build_or_release_evidence',
            'not_checked': ['simulator availability for a selected device', 'actual builds and tests', 'live coding-agent behavior', 'account/signing/release readiness'],
            'side_effects': 'none unless --output explicitly creates a new report'}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=['core', 'native'], default='core')
    parser.add_argument('--xcodegen')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        result = report(ROOT, args.profile, xcodegen=args.xcodegen)
        text = json.dumps(result, indent=2, sort_keys=True)+'\n'
        if args.output:
            path = args.output.expanduser()
            if not path.parent.is_dir() or path.is_symlink():
                raise ValueError('Choose a new regular output file in an existing directory')
            with path.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(text, end='')
        return 0 if result['status'] == 'PASS' else 2
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({'status': 'BLOCKED', 'error': str(error)}))
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
