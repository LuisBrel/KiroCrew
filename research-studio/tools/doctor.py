#!/usr/bin/env python3
"""Read-only package and optional live-host diagnostics. Does not install anything."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import importlib.metadata
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PIN = '65b08d3f963cb5b81b5ea7c06047e4dca763c602'


def enforce(condition: bool, description: str) -> None:
    # A release gate must still execute under python -O.
    if not condition:
        raise ValueError(description)


def check_package(root: Path = ROOT) -> dict:
    failures = []
    notes = []
    try:
        manifest = json.loads((root / 'app.json').read_text())
        enforce(manifest['name'] == 'research-studio', 'Wrong app identity')
        enforce(manifest['ui']['entry'] == 'index.mjs', 'Wrong UI entry')
        # The app's conductor reads every app skill. A controller role reads at least one
        # research skill, never the conductor's folder skill, in manifest order; nothing else.
        conductor_resources = ['skill://~/.kiro/crew/skills/research-studio/' + s.split('/')[-1] + '/SKILL.md' for s in manifest['skills']]
        role_resources = [u for u, s in zip(conductor_resources, manifest['skills']) if s.startswith('skills/')]
        for relative in manifest['agents']:
            agent = json.loads((root / relative).read_text())
            resources = agent.get('resources')
            if agent.get('name') == 'research-studio-conductor':
                resources_ok = resources == conductor_resources
            else:
                resources_ok = isinstance(resources, list) and bool(resources) and resources == [u for u in role_resources if u in resources]
            enforce(agent['tools'] == [] and agent['allowedTools'] == [], 'Agent tools must be empty')
            enforce(agent['model'] == 'auto' and agent['includeMcpJson'] is False, 'Unexpected model or ambient MCP grant')
            enforce(agent.get('includePowers') is False and resources_ok and agent.get('hooks') == {}, 'Unexpected ambient powers/resources/hooks')
            enforce(agent.get('permissions') == {'rules':[{'capability':'all','match':['*'],'effect':'deny'}]}, 'Missing defensive tool-deny rule')
        for relative in manifest['skills']:
            enforce((root / relative / 'SKILL.md').is_file(), 'Skill missing')
        for relative in ['ui/index.mjs', 'ui/app.mjs', 'ui/extensions.mjs', 'ui/presentation.mjs', 'ui/studio.css', 'backend/hooks.py', 'workflows/one_step.py', 'curriculum/core.json', 'curriculum/modules.json', 'backend/admission.py', 'backend/lock.py', 'examples/iris-study/data/iris.csv']:
            enforce((root / relative).is_file(), 'Resource missing')
        for source in [*root.glob('backend/*.py'), *root.glob('tools/*.py'), *root.glob('workflows/*.py')]:
            ast.parse(source.read_text(encoding='utf-8'), filename=str(source))
    except Exception as e:
        failures.append('Package manifest, resource or Python syntax check failed: ' + type(e).__name__)
    if sys.version_info < (3, 12):
        failures.append('Python 3.12 or newer is required by the controller.')
    if not importlib.util.find_spec('aiohttp'):
        notes.append('aiohttp is not available in this interpreter. KiroCrew supplies it; standalone mode needs requirements/standalone.lock.txt.')
    checksums = root / 'SHA256SUMS.json'
    checked = 0
    if checksums.is_file():
        try:
            listed = json.loads(checksums.read_text())
            enforce(isinstance(listed, dict), 'Checksum manifest must be an object')
            for name, expected in listed.items():
                path = root / name
                enforce(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), 'Unsafe checksum path')
                enforce(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'Checksum mismatch')
                checked += 1
            for path in root.rglob('*'):
                relative = path.relative_to(root)
                if '__pycache__' in relative.parts or '.pytest_cache' in relative.parts:
                    continue
                # Host-created runtime state that sits beside the reviewed files in an
                # installed app: the app secret, the install record, and the app's own
                # writable storage (``data/``, which the gateway gives every app and
                # which no reviewed file ships in this app). Without this, running the
                # doctor inside a correctly installed app reported the host's own
                # state as "an unexpected file was added" -- a false alarm on a healthy
                # install.
                if relative.name in {'.app_secret', 'installed.json'} or relative.parts[0] == 'data':
                    continue
                if path.is_file() or path.is_symlink():
                    if relative.as_posix() == 'SHA256SUMS.json' or relative.name == '.coverage' or relative.name.startswith('.coverage.'):
                        continue
                    enforce(not path.is_symlink() and relative.as_posix() in listed, 'Unexpected release file')
        except Exception:
            failures.append('A release file is missing/changed or an unexpected file was added. Compare against the original archive before installation.')
    else:
        notes.append('No release checksums are present (development tree).')
    return {'ok': not failures, 'failures': failures, 'notes': notes, 'checked_files': checked, 'version':manifest.get('version','unknown') if 'manifest' in locals() else 'unknown', 'optional_dependencies': {name:bool(importlib.util.find_spec(name)) for name in ('pypdf','cryptography')}, 'python': sys.version.split()[0], 'kirocrew_cli': bool(shutil.which('kirocrew')), 'docker_cli': bool(shutil.which('docker')), 'quarto_cli': bool(shutil.which('quarto')), 'reviewed_upstream_commit': PIN, 'live_host_verified': False}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def probe_gateway(base: str, token: str) -> dict:
    p = urlsplit(base)
    if p.scheme not in ('http', 'https') or p.hostname not in ('127.0.0.1', 'localhost', '::1') or p.path not in ('', '/') or p.username or p.password or p.query or p.fragment:
        raise ValueError('Only an explicit loopback gateway origin is accepted.')
    if not token:
        raise ValueError('Set RS_GATEWAY_TOKEN in this process to the bare token= value from `kirocrew token`; never put a token in an archive.')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    results = {}
    for path in ['/api/agents/installed', '/api/chat/folders', '/api/chat/slots', '/api/workflows/runs', '/api/apps/research-studio/health']:
        try:
            req = urllib.request.Request(base.rstrip('/') + path, headers={'Authorization': 'Bearer ' + token, 'X-Session-Key': 'dashboard:ui', 'Origin': base.rstrip('/')})
            with opener.open(req, timeout=20) as response:
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError('Response exceeded limit.')
                data = json.loads(raw)
                results[path] = {'reachable': True, 'response_type': type(data).__name__}
        except urllib.error.HTTPError as error:
            # The gateway answered, so it is reachable: 401/403 means this probe's
            # credential is not the one these dashboard routes accept (they want a
            # dashboard session cookie, not the CLI bearer token). Reporting that as
            # "unreachable" told an operator with a healthy host to debug the network.
            if error.code in (401, 403):
                results[path] = {'reachable': True, 'status': error.code, 'auth': 'refused: these routes need a dashboard session cookie, not a bearer token'}
            else:
                results[path] = {'reachable': True, 'status': error.code, 'note': 'the gateway answered with an error status'}
        except Exception as error:
            results[path] = {'reachable': False, 'error_type': type(error).__name__}
    return {'read_only_probes': results, 'note': 'Read availability is not a test of native writes, model dispatch, cancellation, or scientific output.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--gateway', help='Optional loopback KiroCrew origin; only read requests.')
    args = parser.parse_args()
    report = check_package()
    if args.gateway:
        try:
            report['gateway'] = probe_gateway(args.gateway, os.environ.get('RS_GATEWAY_TOKEN', ''))
        except ValueError as error:
            report['failures'].append(str(error)); report['ok'] = False
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['ok'] else 1)


if __name__ == '__main__':
    main()
