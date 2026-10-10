"""The app version lives in app.json; every other place that carries it must say the same (R17 K6).

Carriers, each read for real: ``backend.__version__``; the controller's ``/health`` answer from a
real aiohttp server on loopback; the Crossref ``User-Agent`` the metadata client sends, captured by
a stand-in session so no connection is opened; the UI's ``VERSION`` as served and as Node imports
it; HANDOFF.json, the host-acceptance template and the GUI capture receipt; the documents that name
the current copy; and the head entry of CHANGELOG.md. Offline: no network, and nothing is written
outside pytest's temporary directory.
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import types
from pathlib import Path

import aiohttp
import pytest

from .test_api import B, H, client  # noqa: F401  (client is a fixture)

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
NODE = shutil.which('node')


def manifest_version() -> str:
    version = json.loads((ROOT / 'app.json').read_text(encoding='utf-8'))['version']
    assert SEMVER.match(version), version
    return version


def test_backend_package_reports_the_manifest_version():
    from backend import __version__
    assert __version__ == manifest_version()


async def test_health_reports_the_manifest_version(client):  # noqa: F811
    response = await client.get(B + '/health', headers=H)
    assert response.status == 200
    assert (await response.json())['version'] == manifest_version()


def test_crossref_user_agent_names_the_manifest_version(monkeypatch):
    from backend import providers
    from backend.common import StudioError
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF', '1')
    sent = []

    class Session:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        def get(self, url, **kwargs):
            sent.append((url, kwargs['headers']['User-Agent']))
            raise aiohttp.ClientConnectionError('offline test: no connection is opened')

    async def no_sleep(_seconds):
        return None

    monkeypatch.setattr(providers, 'aiohttp', types.SimpleNamespace(
        ClientSession=Session, ClientTimeout=aiohttp.ClientTimeout, ClientError=aiohttp.ClientError))
    monkeypatch.setattr(providers, 'asyncio', types.SimpleNamespace(sleep=no_sleep, TimeoutError=asyncio.TimeoutError))
    with pytest.raises(StudioError):
        asyncio.run(providers.crossref_search('version check', 1))
    assert sent and {url for url, _ in sent} == {'https://api.crossref.org/works'}
    assert {agent for _, agent in sent} == {f'Research-Studio/{manifest_version()} (local scholarly metadata client)'}


async def test_served_ui_module_exports_the_manifest_version(client):  # noqa: F811
    response = await client.get('/ui/presentation.mjs')
    assert response.status == 200
    found = re.findall(r"^export const VERSION = '([^']+)';$", await response.text(), re.M)
    assert found == [manifest_version()]


@pytest.mark.skipif(not NODE, reason='Node is not available to import the ESM module.')
def test_node_import_of_the_ui_module_gives_the_manifest_version():
    script = "import {VERSION} from '%s'; console.log(VERSION);" % (ROOT / 'ui/presentation.mjs').as_uri()
    run = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == manifest_version()


@pytest.mark.parametrize('relative', ['HANDOFF.json', 'docs/HOST_ACCEPTANCE_TEMPLATE.json', 'reports/gui-capture.json'])
def test_release_records_name_the_manifest_version(relative):
    assert json.loads((ROOT / relative).read_text(encoding='utf-8'))['release'] == manifest_version()


# (document, pattern with one group): statements that name THIS copy. Sentences about what an older
# release added, and dated receipts (VALIDATION.md, GUI_VALIDATION.md, reports/validation.json), are
# history and deliberately not listed.
DOCUMENTS = [
    ('README.md', r'^# Research Studio (\S+) source candidate$'),
    ('START_HERE.md', r'^# Start here — Research Studio (\S+) source candidate$'),
    ('START_HERE.md', r'^Version (\S+) keeps database schema 2,'),
    ('START_HERE.md', r'BEFORE starting (\S+)\. '),
    ('START_HERE.md', r'Extract (\S+) separately;'),
    ('START_HERE.md', r'Start/enable (\S+) only after'),
    ('AGENTS.md', r'This is the \*\*Research Studio (\S+) source candidate\*\*'),
    ('AGENTS.md', r'Version (\S+) keeps schema 2;'),
    ('AI_HANDOFF.md', r'^# Research Studio (\S+) — implementation handoff$'),
    ('docs/API_REFERENCE.md', r'^# Shared API route reference — (\S+)$'),
    ('docs/FEATURE_MATRIX.md', r'^# Implemented scope and verification boundary — (\S+)$'),
    ('docs/GUI_GUIDE.md', r'^# GUI guide — (\S+) source candidate$'),
    ('docs/KNOWN_LIMITATIONS.md', r'^# Known limitations and unfinished acceptance — (\S+) source candidate$'),
    ('docs/NEXT_AI_PROMPT.md', r'You are working with Research Studio (\S+) source candidate\.'),
    ('docs/HOST_SMOKE_TEST.md', r'with the current release \((\S+)\) first'),
    ('docs/HOST_SMOKE_TEST.md', r'^## 9\. GUI and handoff acceptance for (\S+)$'),
    ('docs/KIROCREW_WIRING.md', r'Versions 0\.3\.0 through (\S+) use schema 2\.'),
    ('docs/TESTING.md', r'Research-Studio-Consolidated-(\d+\.\d+\.\d+)\.zip'),
    ('docs/GUI_GALLERY.html', r'<title>Research Studio (\S+) — actual interface gallery</title>'),
    ('docs/GUI_GALLERY.html', r'<p class="tag">Research Studio · (\S+)</p>'),
]


@pytest.mark.parametrize('relative,pattern', DOCUMENTS, ids=[f'{d}:{i}' for i, (d, _) in enumerate(DOCUMENTS)])
def test_documents_name_the_manifest_version(relative, pattern):
    found = re.findall(pattern, (ROOT / relative).read_text(encoding='utf-8'), re.M)
    assert found, (relative, pattern, 'statement not found')
    assert set(found) == {manifest_version()}, (relative, found)


def test_changelog_heads_with_the_manifest_version():
    text = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    assert text.startswith('# Change log\n')
    heads = re.findall(r'^## (\S+)', text, re.M)
    assert heads and heads[0] == manifest_version(), heads[:2]
