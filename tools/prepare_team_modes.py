#!/usr/bin/env python3
"""Project one canonical collaboration contract into existing app candidates.

Reads committed source only. No Git writes, network, installation, credentials,
new app registration, live folders or learner state. Preview is the default.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

APPS = frozenset({'venture-control',
                  'aws-operations', 'apple-engineering-control', 'learning-hub',
                  'software-engineering-control'})
# The one canonical collaboration contract, committed in this repository (kirocrew_apps).
# It moved here from nibelung-vault/agents on 2026-10-01; no other repository is read.
MODE_PATH = 'docs/shared-team-working-modes.md'
MARKER = '\n\n<!-- canonical-team-modes:v1 -->\n'
END = '\n<!-- /canonical-team-modes:v1 -->'
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 80 * 1024 * 1024
# learning-hub bundles the Learning Protocol. Its owner-authoring inputs and audit
# journal exceed MAX_FILE, and its third-party examples, dated history and reports
# are source-checkout material; none is installed.
# Mirror learning-hub/prepare_install.py EXCLUDED_PATHS so they are not read, counted
# or copied here either.
EXCLUDED_PATHS = {'learning-hub': frozenset({
    'learning-protocol/input',
    'learning-protocol/knowledge/german-a1-b2/morphology-migration-journal.json',
    'learning-protocol/examples',
    'learning-protocol/docs/history',
    'learning-protocol/docs/reports',
})}


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(['git', '-C', str(root), *args], check=True,
                            capture_output=True, timeout=30)
    return result.stdout


def repository(root: Path, expected: str) -> tuple[Path, str]:
    root = root.expanduser().resolve(strict=True)
    if Path(git(root, 'rev-parse', '--show-toplevel').decode().strip()).resolve() != root:
        raise ValueError('Use the exact repository root')
    origin = git(root, 'remote', 'get-url', 'origin').decode().strip()
    if origin not in {f'https://github.com/nibelung-vault/{expected}.git',
                      f'https://github.com/nibelung-vault/{expected}',
                      f'git@github.com:nibelung-vault/{expected}.git'}:
        raise ValueError('Repository origin does not match its canonical identity')
    revision = git(root, 'rev-parse', 'HEAD').decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Expected an exact committed revision')
    return root, revision


def read_blob(root: Path, revision: str, path: str) -> bytes:
    size = int(git(root, 'cat-file', '-s', revision + ':' + path))
    if size > MAX_FILE:
        raise ValueError('Committed source file exceeds the size bound')
    return git(root, 'show', revision + ':' + path)


def excluded(app: str, relative: PurePosixPath) -> bool:
    """True for a path at or under one of the app's excluded source paths."""
    return any(relative == PurePosixPath(p) or PurePosixPath(p) in relative.parents
               for p in EXCLUDED_PATHS.get(app, ()))


def project_prompt(prompt: str, contract: str) -> str:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError('Agent prompt is missing')
    if not isinstance(contract, str) or len(contract) > 32000:
        raise ValueError('Invalid canonical mode contract')
    for heading in ('## Teach me', '## Build with me', '## Execute and report'):
        if heading not in contract:
            raise ValueError('Canonical mode contract is incomplete')
    if prompt.count(MARKER) != prompt.count(END) or prompt.count(MARKER) > 1:
        raise ValueError('Existing projection markers conflict')
    if MARKER in prompt:
        prefix, rest = prompt.split(MARKER, 1)
        _prior, suffix = rest.split(END, 1)
        if suffix.strip():
            raise ValueError('Do not discard user text after a projected contract')
        prompt = prefix
    # Earlier authored tutors carry this exact contract without markers.
    # Upgrade only an exact suffix, never split on a coincidental heading.
    if prompt.rstrip().endswith(contract.rstrip()):
        prompt = prompt.rstrip()[:-len(contract.rstrip())]
    return prompt.rstrip() + MARKER + contract.rstrip() + END + '\n'


def plan(apps_root: Path, app: str) -> tuple[dict, dict[str, bytes]]:
    if app not in APPS:
        raise ValueError('Unknown app; this tool cannot create new apps')
    apps_root, apps_sha = repository(Path(apps_root), 'kirocrew_apps')
    if git(apps_root, 'status', '--porcelain', '--', app).strip():
        raise ValueError('Commit or preserve changes in the app before packaging')
    if git(apps_root, 'status', '--porcelain', '--', MODE_PATH).strip():
        raise ValueError('Canonical contract is dirty')
    contract_bytes = read_blob(apps_root, apps_sha, MODE_PATH)
    contract = contract_bytes.decode('utf-8')
    project_prompt('Contract preflight', contract)  # validate even for the AWS pass-through path
    entries = git(apps_root, 'ls-tree', '-r', '-z', '--full-tree', apps_sha, '--', app)
    files: dict[str, bytes] = {}
    total = 0
    modes = {}
    for raw in entries.split(b'\0'):
        if not raw:
            continue
        header, filename = raw.split(b'\t', 1)
        mode, kind, _sha = header.decode().split()
        full = filename.decode('utf-8')
        relative = PurePosixPath(full).relative_to(app)
        if excluded(app, relative):
            continue
        if kind != 'blob' or mode not in {'100644', '100755'} or '..' in relative.parts:
            raise ValueError('App source contains a link, submodule or unsafe file')
        if len(files) >= 5000:
            raise ValueError('App source exceeds its file bound')
        data = read_blob(apps_root, apps_sha, full)
        total += len(data)
        if total > MAX_TOTAL:
            raise ValueError('App source exceeds its total byte bound')
        files[str(relative)] = data
        modes[str(relative)] = int(mode, 8) & 0o777
    manifest = json.loads(files['app.json'])
    if manifest.get('name') != app or not isinstance(manifest.get('agents'), list):
        raise ValueError('App manifest identity or agent list is invalid')
    records, identities = [], set()
    for relative in manifest['agents']:
        if not isinstance(relative, str) or relative not in files:
            raise ValueError('A declared agent is not in the committed app')
        before = files[relative]
        spec = json.loads(before)
        name = spec.get('name')
        if not isinstance(name, str) or not name or name in identities:
            raise ValueError('Declared agent identities are missing or duplicated')
        identities.add(name)
        updated = copy.deepcopy(spec)
        if app == 'aws-operations':
            # aws-operations is the canonical source of aws-agent and its conductor; neither is re-projected here.
            if name not in {'aws-agent', 'aws-operations-conductor'}:
                raise ValueError('aws-operations must declare only the canonical aws-agent and aws-operations-conductor')
            if contract.rstrip() not in spec.get('prompt', ''):
                raise ValueError('Canonical AWS agent must carry the shared mode contract first')
            after = before
        else:
            updated['prompt'] = project_prompt(spec.get('prompt'), contract)
            after = (json.dumps(updated, indent=2, ensure_ascii=False) + '\n').encode()
            if {k:v for k,v in updated.items() if k != 'prompt'} != {k:v for k,v in spec.items() if k != 'prompt'}:
                raise ValueError('Mode projection cannot alter capabilities or identities')
        files[relative] = after
        records.append({'path': relative, 'agent': name,
                        'before_sha256': hashlib.sha256(before).hexdigest(),
                        'after_sha256': hashlib.sha256(after).hexdigest()})
    if not records:
        raise ValueError('App has no declared agents to project')
    # Prompt projection changes source bytes. Update ONLY the generated active
    # roster's hashes; never rewrite historical indexes or capability grants.
    current_index_path = 'company/suite-display-index.v2.json'
    if app == 'venture-control' and current_index_path in files:
        current_index = json.loads(files[current_index_path])
        rows = current_index.get('agents', [])
        if ({r.get('agentPath') for r in rows} != set(manifest['agents'])
                or len(rows) != len(manifest['agents'])):
            raise ValueError('Current Venture roster does not match declared agents')
        for row in rows:
            raw = files[row['agentPath']]
            if json.loads(raw).get('name') != row.get('agentId'):
                raise ValueError('Current Venture roster agent identity differs')
            row['sourceSha256'] = hashlib.sha256(raw).hexdigest()
        files[current_index_path] = (json.dumps(current_index, indent=2) + '\n').encode()
    receipt = {'schema': 'team-mode-candidate.v1', 'app': app,
               'apps_revision': apps_sha, 'canonical_revision': apps_sha,
               'contract_sha256': hashlib.sha256(contract_bytes).hexdigest(),
               'file_modes': modes, 'agents': records, 'installed': False, 'permissions_changed': False,
               'new_app_created': False, 'runtime_verified': False,
               'next_gate': 'owner-reviewed installation and live admission'}
    files['team-mode-provenance.json'] = (json.dumps(receipt, indent=2) + '\n').encode()
    return receipt, files


def prepare(apps_root: Path, app: str, output_name: str | None = None) -> dict:
    if output_name is not None and (not isinstance(output_name, str)
                                    or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', output_name)):
        raise ValueError('Candidate name must be one bounded simple name')
    receipt, files = plan(apps_root, app)
    if output_name is None:
        return {**receipt, 'status': 'preview-only', 'files': len(files)}
    root = Path(apps_root).resolve(strict=True) / app
    parent = root / '.team-candidates'
    # The candidate is the ONLY place this writes. is_symlink() does not see a
    # Windows junction, and a junction here once led writes into the app's own
    # agents/ folder, so compare where the path really leads instead.
    expected = root.resolve(strict=True) / '.team-candidates'
    if parent.is_symlink() or (parent.exists() and parent.resolve(strict=True) != expected):
        raise ValueError('Candidate directory cannot be a symlink or junction')
    parent.mkdir(exist_ok=True)
    destination = parent / output_name
    destination.mkdir(exist_ok=False)
    if destination.resolve(strict=True) != expected / output_name:
        raise ValueError('Candidate directory moved while it was being created')
    # A failed build remains visibly incomplete, never installed or overwritten.
    incomplete = destination / '.incomplete'
    incomplete.write_text('Do not install: candidate build has not completed.\n', encoding='utf-8')
    for relative, data in files.items():
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)
        path.chmod(receipt['file_modes'].get(relative, 0o644))
    incomplete.unlink()
    return {**receipt, 'status': 'candidate-created-not-installed', 'candidate': str(destination)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apps-root', type=Path, required=True)
    parser.add_argument('--app', choices=sorted(APPS), required=True)
    parser.add_argument('--output-name', help='Omit for read-only preview')
    args = parser.parse_args()
    print(json.dumps(prepare(args.apps_root, args.app, args.output_name), indent=2))
