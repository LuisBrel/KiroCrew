"""Crossref is the app's only external call, and it is off unless the operator opts in.

The gate is documented in policies/authority-contract.json ("external_network") and
enforced in three places: providers.crossref_search, planning.plan and the research run
in jobs.py. These tests pin each one, and pin the policy file to the code.
"""
import json
import re
from pathlib import Path

import pytest

from backend import providers
from backend.common import StudioError
from backend.jobs import Jobs
from tests.test_jobs import FakeProvider, start, wait

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / 'policies/authority-contract.json').read_text(encoding='utf-8'))
OPT_IN = 'RESEARCH_STUDIO_ALLOW_CROSSREF'
RESEARCH = {'max_calls': 3, 'seconds': 60, 'tokens': 1000, 'model': 'auto'}


def plans(store, project):
    return [r for r in store.snapshot(project['id'])['records'] if r['kind'] == 'plan']


def test_metadata_plan_is_refused_without_the_opt_in(store, project, command, monkeypatch):
    monkeypatch.delenv(OPT_IN, raising=False)
    with pytest.raises(StudioError) as refused:
        command('job.plan', {'kind': 'metadata', 'spec': {'query': 'sampling', 'limit': 4}})
    assert refused.value.code == 'external_network_disabled'
    assert refused.value.message == providers.CROSSREF_DISABLED
    assert plans(store, project) == []


def test_metadata_plan_with_the_opt_in_names_crossref(command, monkeypatch):
    monkeypatch.setenv(OPT_IN, '1')
    plan = command('job.plan', {'kind': 'metadata', 'spec': {'query': 'sampling', 'limit': 4}})
    assert plan['scope']['data_destinations'] == ['Crossref: approved query']


def recorder(monkeypatch):
    calls = []

    async def search(query, limit):
        calls.append((query, limit))
        return [{'title': 'Fixture metadata', 'doi': '10.1234/x', 'url': 'https://doi.org/10.1234/x', 'access': 'metadata', 'passage': ''}]

    monkeypatch.setattr('backend.jobs.crossref_search', search)
    return calls


async def run_research(store, project, command):
    command('project.update', {'mode': 'autonomous'})
    jobs = Jobs(store)  # before the job is queued: a new controller interrupts queued jobs
    try:
        j = start(command, 'research', RESEARCH)
        await jobs.launch(project['id'], j['id'], FakeProvider())
        await wait(jobs, j['id'])
        return jobs.get(project['id'], j['id'])
    finally:
        await jobs.close()


@pytest.mark.asyncio
async def test_research_run_makes_no_crossref_call_by_default(store, project, command, monkeypatch):
    monkeypatch.delenv(OPT_IN, raising=False)
    calls = recorder(monkeypatch)
    job = await run_research(store, project, command)
    assert job['status'] == 'completed' and job['calls'] == 3
    assert calls == []
    assert [r for r in store.snapshot(project['id'])['records'] if r['kind'] == 'source'] == []


@pytest.mark.asyncio
async def test_research_run_calls_crossref_once_with_the_opt_in(store, project, command, monkeypatch):
    monkeypatch.setenv(OPT_IN, '1')
    calls = recorder(monkeypatch)
    job = await run_research(store, project, command)
    assert job['status'] == 'completed'
    assert calls == [(project['question'], 10)]
    sources = [r for r in store.snapshot(project['id'])['records'] if r['kind'] == 'source']
    assert [s['title'] for s in sources] == ['Fixture metadata']


@pytest.mark.asyncio
async def test_withdrawing_the_opt_in_after_approval_stops_the_call(store, project, command, monkeypatch):
    monkeypatch.setenv(OPT_IN, '1')
    calls = recorder(monkeypatch)
    command('project.update', {'mode': 'autonomous'})
    jobs = Jobs(store)
    try:
        j = start(command, 'research', RESEARCH)
        monkeypatch.delenv(OPT_IN)
        await jobs.launch(project['id'], j['id'], FakeProvider())
        await wait(jobs, j['id'])
        assert jobs.get(project['id'], j['id'])['status'] == 'completed'
    finally:
        await jobs.close()
    assert calls == []


def test_policy_file_documents_the_gate_the_code_enforces():
    net = POLICY['external_network']
    assert net['default'] == 'off'
    assert net['opt_in_environment_variable'] == providers.CROSSREF_OPT_IN == OPT_IN
    assert net['opt_in_value'] == '1'
    assert net['services'] == ['https://api.crossref.org/works']
    assert [e.split(' ')[0] for e in net['enforced_in']] == ['backend/providers.py', 'backend/planning.py', 'backend/jobs.py']
    for path in ('backend/planning.py', 'backend/jobs.py'):
        assert 'crossref_allowed()' in (ROOT / path).read_text(encoding='utf-8'), path


def test_the_only_external_host_the_backend_calls_is_the_documented_one():
    """Every literal http(s) origin passed to an aiohttp call in backend/ is listed in the policy."""
    hosts = set()
    for path in sorted((ROOT / 'backend').glob('*.py')):
        source = path.read_text(encoding='utf-8')
        hosts |= set(re.findall(r"\.(?:get|post|put|patch|delete|request)\(\s*(?:'[A-Z]+',\s*)?'https?://([^'/]+)", source))
    assert hosts == {'api.crossref.org'}
    assert {re.match(r'https?://([^/]+)', s).group(1) for s in POLICY['external_network']['services']} == hosts
