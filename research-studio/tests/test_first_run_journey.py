"""A new user's first-run journey, end to end, with no network.

Install preview -> standalone controller -> first project -> own attempt, structural
review and advance -> inspected source -> protocol -> reviewed and approved sampling
experiment (the real fixed worker, a local subprocess) -> claim linked to the run ->
manuscript Methods and Results -> provenance check -> exported research bundle.

It follows docs/TUTORIAL.md through the same HTTP routes the UI calls. Any outbound
connection other than loopback fails the test, so nothing here can reach a model,
Crossref or any other service.
"""
import asyncio
import io
import json
import socket
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import pytest_asyncio
from aiohttp.test_utils import TestServer, TestClient

from backend.server import create_app

ROOT = Path(__file__).resolve().parents[1]
TOKEN = 'j' * 32
H = {'Authorization': 'Bearer ' + TOKEN, 'X-Studio-Client': '1'}
B = '/api/apps/research-studio'


@pytest.fixture
def loopback_only(monkeypatch):
    """Refuse every connection that is not to this machine's loopback interface."""
    original = socket.socket.connect

    def guarded(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ('127.0.0.1', '::1', 'localhost'):
            raise AssertionError(f'unexpected network connection to {address!r}')
        return original(self, address)
    monkeypatch.setattr(socket.socket, 'connect', guarded)


@pytest_asyncio.fixture
async def client(tmp_path, loopback_only):
    app = create_app(tmp_path / 'first-run-home', TOKEN)
    async with TestClient(TestServer(app)) as c:
        yield c


def test_install_preview_changes_nothing_and_names_the_next_step(tmp_path):
    before = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    run = subprocess.run([sys.executable, 'tools/install.py'], cwd=ROOT, capture_output=True, text=True, timeout=120,
                         env={'PATH': '', 'PYTHONDONTWRITEBYTECODE': '1', **({'SYSTEMROOT': __import__('os').environ['SYSTEMROOT']} if 'SYSTEMROOT' in __import__('os').environ else {})})
    assert run.returncode == 0, run.stderr
    report = json.loads(run.stdout[:run.stdout.rindex('}') + 1])
    assert report['mode'] == 'preview only'
    assert report['commands'][0][:3] == ['kirocrew', 'app', 'install']
    assert 'No changes made' in run.stdout and 'docs/TUTORIAL.md' in run.stdout
    after = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    assert before == after


@pytest.mark.asyncio
async def test_first_project_reaches_an_exported_research_output(client):
    # The standalone page and its modules are served.
    page = await client.get('/')
    assert page.status == 200 and 'Research Studio' in await page.text()
    for asset in ('/ui/standalone.mjs', '/ui/app.mjs', '/ui/presentation.mjs', '/ui/extensions.mjs', '/ui/studio.css'):
        assert (await client.get(asset)).status == 200, asset
    # The UI's boot requests.
    for path in ('/curriculum', '/projects', '/health', '/catalog'):
        assert (await client.get(B + path, headers=H)).status == 200, path

    async def post(path, body, expect=200):
        r = await client.post(B + path, headers=H, json=body)
        data = await r.json()
        assert r.status == expect, (path, r.status, data)
        return data

    project = (await post('/projects', {'title': 'First reproducibility study', 'question': 'How does increasing sample size change the variability of sample means?', 'method': 'computational', 'key': 'journey-create'}))['project']
    pid, count = project['id'], 0

    async def snapshot():
        return await (await client.get(B + '/projects/' + pid, headers=H)).json()

    async def command(action, payload):
        nonlocal count
        count += 1
        revision = (await snapshot())['project']['revision']
        return (await post('/command', {'project_id': pid, 'action': action, 'payload': payload, 'revision': revision, 'key': f'journey-{count}'}))['result']

    # Tutorial step 2: the learner's own attempt, a structural review, an explicit advance.
    await command('assistance.record', {'phase': 0, 'kind': 'lesson'})
    attempt = await command('attempt.save', {'phase': 0, 'content': 'I will compare the spread of sample means for samples of 25 and 100. If the standard error is sigma over root n, the larger samples should vary about half as much.'})
    feedback = await command('feedback.structural', {'attempt_id': attempt['id']})
    assert feedback['provisional'] is True and all(c['score'] is None for c in feedback['criteria'])
    await command('step.advance', {'attempt_id': attempt['id'], 'feedback_id': feedback['id'], 'reflection': 'I narrowed the question to two sample sizes and one outcome.', 'acknowledge': True})
    assert (await snapshot())['project']['phase'] == 1

    # Steps 3-4: an inspected source and a protocol written before the experiment.
    source = await command('source.save', {'title': 'Standard error of the mean (teaching note)', 'url': 'https://example.org/standard-error', 'access': 'provided_material', 'passage': 'For independent draws with common variance, the variance of the mean is the variance divided by n.', 'location': 'Section 2', 'limitations': 'A teaching note, not a primary study.'})
    await command('protocol.save', {'content': 'Draw 500 samples of each size from a standard normal distribution with seed 2026; compare the standard deviations of the sample means.', 'primary_outcome': 'Ratio of the two standard deviations', 'stopping_rule': 'One fixed run'})

    # Step 5: review the exact plan, approve it, and let the fixed worker execute.
    plan = await command('job.plan', {'kind': 'sampling', 'spec': {'n_small': 25, 'n_large': 100, 'repetitions': 500, 'seed': 2026}})
    assert plan['status'] == 'awaiting_approval' and plan['hash']
    await command('job.start', {'plan_id': plan['id'], 'plan_hash': plan['hash'], 'confirm': True})
    run = None
    for _ in range(150):
        snap = await snapshot()
        runs = [r for r in snap['records'] if r['kind'] == 'run']
        if runs:
            run = runs[-1]
            break
        await asyncio.sleep(0.2)
    assert run is not None, 'the approved sampling experiment did not produce an execution record'
    assert run['status'] == 'completed' and run['synthetic'] is True
    assert abs(run['output']['theoretical_ratio'] - 0.5) < 1e-9 and 0.35 < run['output']['observed_ratio'] < 0.65

    # Step 6-7: a claim tied to the run and the source, then the manuscript sections.
    claim = await command('claim.save', {'statement': 'In this seeded simulation, means of samples of 100 varied about half as much as means of samples of 25.', 'source_ids': [source['id']], 'run_ids': [run['id']], 'limitations': 'Synthetic standard-normal draws and one seed.', 'relation': 'supported_by_operator_review'})
    await command('manuscript.save', {'section': 'methods', 'content': 'We drew 500 samples of 25 and of 100 values from a standard normal distribution (seed 2026) and compared the standard deviations of their means.', 'claim_ids': [], 'run_ids': [run['id']]})
    await command('manuscript.save', {'section': 'results', 'content': f"The observed ratio of standard deviations was {run['output']['observed_ratio']:.3f}, close to the predicted 0.5.", 'claim_ids': [claim['id']], 'run_ids': [run['id']]})
    check = await (await client.get(B + '/projects/' + pid + '/validation', headers=H)).json()
    assert isinstance(check, dict)
    assert not [w for w in check.get('warnings', []) if w.get('code') in ('missing_claim', 'missing_run', 'unknown_claim', 'unknown_run', 'stale_link')], check

    # Step 8: the first finished research output.
    exported = await client.get(B + '/projects/' + pid + '/export', headers=H)
    assert exported.status == 200 and exported.content_type == 'application/zip'
    with zipfile.ZipFile(io.BytesIO(await exported.read())) as z:
        names = z.namelist()
        assert 'export-manifest.json' in names
        manuscript = z.read('manuscript/manuscript.md').decode('utf-8')
        assert 'We drew 500 samples' in manuscript and 'observed ratio' in manuscript
        assert not any('/attempt/' in n for n in names), 'learner records must stay out of the research bundle'
