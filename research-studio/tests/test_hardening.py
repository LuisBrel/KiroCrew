import asyncio
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from backend.common import StudioError, digest
from backend.context import projection
from backend.engine import STEPS
from backend.exports import project_zip
from backend.jobs import Jobs
from backend.providers import GatewayProvider, DispatchUnknown, RemoteStopUnknown
from tests.test_jobs import FakeProvider, start, wait


def test_workspace_companion_files_do_not_hold_authority(store, project):
    root = Path(project['workspace'])
    assert (root / 'PROJECT.md').is_file()
    assert (root / '.kiro/steering/research-studio.md').is_file()
    assert not (root / 'studio.sqlite3').exists()
    assert all((root / name).is_dir() for name in ['data', 'notebooks', 'code', 'outputs'])


def test_changed_executor_invalidates_approval(command, monkeypatch):
    plan = command('job.plan', {'kind': 'sampling', 'spec': {'n_small': 5, 'n_large': 20, 'repetitions': 20, 'seed': 1}})
    monkeypatch.setattr('backend.engine.execution_fingerprint', lambda _: 'changed')
    with pytest.raises(StudioError, match='executor changed'):
        command('job.start', {'plan_id': plan['id'], 'plan_hash': plan['hash'], 'confirm': True})


def test_context_projection_does_not_smuggle_execution_or_large_arrays():
    row = {'id': 'run1', 'kind': 'run', 'tool': 'docker', 'input': {'code': 'secret code'}, 'output': {'stdout': 'private stream', 'values': list(range(100))}, 'execution': {'stderr': 'secret'}}
    out = projection(row)
    assert 'secret' not in json.dumps(out)
    assert out['output']['values'] == {'omitted_array_length': 100}
    assert out['original_record_hash'] == digest(row)
    assert out['context_limits']['omitted_fields']


def test_research_plan_freezes_inspected_context(command, monkeypatch):
    monkeypatch.delenv('RESEARCH_STUDIO_ALLOW_CROSSREF', raising=False)
    source = command('source.save', {'title': 'Source one', 'url': 'https://example.org/a', 'access': 'full_text', 'passage': 'Observed result.', 'location': 'Table 1'})
    command('project.update', {'mode': 'autonomous'})
    plan = command('job.plan', {'kind': 'research', 'spec': {'max_calls': 3, 'seconds': 60, 'tokens': 1000, 'model': 'auto'}})
    assert plan['scope']['input_records'][0]['id'] == source['id']
    assert plan['scope']['input_records'][0]['passage'] == 'Observed result.'
    # Crossref is off by default, so the plan names only the configured provider.
    assert plan['scope']['crossref'] is False
    assert plan['scope']['data_destinations'] == ['Configured KiroCrew provider: approved projections and generated reports']


def test_research_plan_names_crossref_only_with_the_operator_opt_in(command, monkeypatch):
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF', '1')
    command('project.update', {'mode': 'autonomous'})
    plan = command('job.plan', {'kind': 'research', 'spec': {'max_calls': 3, 'seconds': 60, 'tokens': 1000, 'model': 'auto'}})
    assert plan['scope']['crossref'] is True
    assert plan['scope']['data_destinations'] == ['Crossref: project question', 'Configured KiroCrew provider: approved projections and generated reports']


@pytest.mark.asyncio
async def test_no_second_job_can_resume_over_running_job(store, project, command):
    jobs = Jobs(store)
    try:
        a = command('attempt.save', {'phase': 0, 'content': 'The learner tries a research question.'})
        spec = {'attempt_id': a['id'], 'max_calls': 1, 'seconds': 60, 'tokens': 1000, 'model': 'auto'}
        paused = start(command, 'feedback', spec)
        jobs.change(project['id'], paused['id'], status='paused')
        start(command, 'feedback', spec)
        with pytest.raises(StudioError, match='Another job'):
            await jobs.control(project['id'], paused['id'], 'resume', FakeProvider())
    finally:
        await jobs.close()


@pytest.mark.asyncio
async def test_generate_candidate_is_not_promotion(store, project, command):
    class Proposer(FakeProvider):
        async def complete(self, agent, prompt, model, tokens, timeout, record_id):
            await record_id('proposal-fixture')
            assert agent == 'rs-methodologist'
            return {'prompt': 'Require a passage that supports the exact scope; metadata alone is insufficient.', 'hypothesis': 'Reduce evidence claims based only on metadata.'}
    jobs = Jobs(store)
    try:
        note = command('note.save', {'kind': 'setback', 'content': 'Metadata was mistaken for claim verification.'})
        j = start(command, 'improve', {'max_calls': 1, 'seconds': 60, 'tokens': 1000, 'model': 'auto', 'evidence_ids': [note['id']]})
        await jobs.launch(project['id'], j['id'], Proposer())
        await wait(jobs, j['id'])
        snap = store.snapshot(project['id'])
        assert jobs.get(project['id'], j['id'])['status'] == 'completed'
        assert len([r for r in snap['records'] if r['kind'] == 'candidate']) == 1
        assert snap['project']['active_policy'] is None
        assert snap['project']['phase'] == 0
    finally:
        await jobs.close()


@pytest.mark.asyncio
async def test_pdf_worker_missing_dependency_names_the_dependency(monkeypatch,tmp_path):
    """A parser the app can see but the isolated worker cannot must name the dependency.

    Reproduced live with the app on an interpreter that has no pypdf of its own and
    PYTHONPATH supplying it (the same happens for a user-site install, which ``-I`` also
    ignores): ``extract_document`` passed its own guard, the isolated worker could not
    import the parser, and the app answered 422 "Text extraction failed or exceeded
    limits. Review the original document; images/scans are not OCR processed." — blaming
    the file for a dependency gap. A genuinely unreadable PDF, where the parser *is*
    present, must still be that 422.
    """
    from backend import documents

    find_spec = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, 'find_spec',
                        lambda name, *args, **kwargs: object() if name == 'pypdf' else find_spec(name, *args, **kwargs))

    async def dependent(argv, payload, seconds, env=None):
        return {'returncode': 3, 'stdout': '', 'stderr': 'optional dependency unavailable: pypdf'}

    monkeypatch.setattr(documents, 'bounded_process', dependent)
    with pytest.raises(StudioError) as caught:
        await documents.extract_document('probe.pdf', documents.__dict__['base64'].b64encode(b'%PDF-1.4').decode())
    assert caught.value.code == 'pdf_unavailable' and 'pypdf' in caught.value.message

    async def broken(argv, payload, seconds, env=None):
        return {'returncode': 1, 'stdout': '', 'stderr': 'Document extraction refused: ValueError'}

    monkeypatch.setattr(documents, 'bounded_process', broken)
    with pytest.raises(StudioError) as caught:
        await documents.extract_document('probe.pdf', documents.__dict__['base64'].b64encode(b'%PDF-1.4').decode())
    assert caught.value.code == 'document_refused'   # an unreadable document stays that


@pytest.mark.asyncio
async def test_model_draft_records_assistance_without_mastery(store, project, command):
    class Writer(FakeProvider):
        async def complete(self, agent, prompt, model, tokens, timeout, record_id):
            await record_id('writer-fixture')
            assert agent == 'rs-writer'
            return {'content': 'We describe the proposed method; it has not been executed.', 'claim_ids': [], 'run_ids': [], 'limitations': 'A fixture draft with no empirical result.'}
    jobs = Jobs(store)
    try:
        j = start(command, 'write', {'section': 'methods', 'max_calls': 1, 'seconds': 60, 'tokens': 1000, 'model': 'auto'})
        await jobs.launch(project['id'], j['id'], Writer())
        await wait(jobs, j['id'])
        snap = store.snapshot(project['id'])
        assert jobs.get(project['id'], j['id'])['status'] == 'completed'
        assert next(r for r in snap['records'] if r['kind'] == 'draft_suggestion')['status'] == 'model suggestion; not adopted'
        assert next(r for r in snap['records'] if r['kind'] == 'assistance')['assistance_type'] == 'model_draft'
        assert not [r for r in snap['records'] if r['kind']=='manuscript']
        suggestion=next(r for r in snap['records'] if r['kind']=='draft_suggestion')
        # Every model-derived record names the job that produced it, like run/report do.
        assert suggestion['job_id']==j['id']
        assert suggestion['prompt_hash']   # and the prompt it was drafted from
        command('draft.adopt',{'suggestion_id':suggestion['id'],'content_hash':suggestion['content_hash'],'reason':'I reviewed the proposal and retained its explicit no-result caveat.'})
        assert [r for r in store.snapshot(project['id'])['records'] if r['kind']=='manuscript']
        assert snap['project']['phase'] == 0
    finally:
        await jobs.close()


@pytest.mark.asyncio
async def test_export_can_be_reproduced_from_its_actual_code(store, project, command, tmp_path):
    jobs = Jobs(store)
    try:
        j = start(command, 'sampling', {'n_small': 5, 'n_large': 20, 'repetitions': 20, 'seed': 1})
        await jobs.launch(project['id'], j['id'])
        await wait(jobs, j['id'])
        out = tmp_path / 'export'
        with zipfile.ZipFile(io.BytesIO(project_zip(store, project['id']))) as package:
            # Only the archive produced by our own exporter, not an external upload.
            package.extractall(out)
        result = subprocess.run([sys.executable, str(out / 'tools/reproduce.py')], capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, result.stderr
        assert 'MATCH' in result.stdout
    finally:
        await jobs.close()


def gateway():
    return GatewayProvider('http://127.0.0.1:5476', {'Authorization': 'Bearer fixture-only'}, poll_seconds=.001)


def inventory():
    return {'agents': [{'name': 'rs-mentor', 'filename': 'research-studio--rs-mentor.json', 'mcp_servers': []}]}


@pytest.mark.asyncio
async def test_cancel_during_launch_is_unknown_not_false_cancelled():
    p = gateway()
    entered = asyncio.Event()
    async def request(method, path, data=None):
        if path.endswith('installed'): return inventory()
        entered.set()
        await asyncio.sleep(10)
    p.request = request
    async def record(rid): pass
    task = asyncio.create_task(p.complete('rs-mentor', 'P', 'auto', 1000, 60, record))
    await entered.wait()
    task.cancel()
    with pytest.raises(DispatchUnknown): await task


@pytest.mark.asyncio
async def test_polling_failure_cancels_known_remote_run():
    p = gateway()
    calls = []
    stopped = False
    async def request(method, path, data=None):
        nonlocal stopped
        calls.append(path)
        if path.endswith('installed'): return inventory()
        if path.endswith('/run'): return {'run_id': 'known'}
        if path.endswith('/cancel'): stopped = True; return {'cancelled': True}
        if stopped: return {'status': 'cancelled'}
        raise StudioError('gateway_unavailable', 'Polling failed.', 503)
    p.request = request
    async def record(rid): pass
    with pytest.raises(StudioError, match='Polling failed'):
        await p.complete('rs-mentor', 'P', 'auto', 1000, 60, record)
    assert stopped and calls.count('/api/workflows/run') == 1


@pytest.mark.asyncio
async def test_unconfirmed_stop_preserves_uncertainty():
    p = gateway()
    async def request(method, path, data=None):
        if path.endswith('installed'): return inventory()
        if path.endswith('/run'): return {'run_id': 'known'}
        raise StudioError('gateway_unavailable', 'Connection lost.', 503)
    p.request = request
    async def record(rid): pass
    with pytest.raises(RemoteStopUnknown):
        await p.complete('rs-mentor', 'P', 'auto', 1000, 60, record)


@pytest.mark.asyncio
async def test_all_twelve_guided_steps_require_real_records(store, project, command):
    jobs = Jobs(store)
    try:
        for i in range(12):
            if i == 1:
                source = command('source.save', {'title': 'Synthetic-method teaching reference', 'url': 'https://example.org/teaching', 'access': 'provided_material', 'passage': 'Under independent draws, variance of the mean is variance divided by sample size.', 'location': 'Teaching example, not an empirical citation'})
            if i == 3:
                command('protocol.save', {'content': 'Compare synthetic independent standard normal draws at n=5 and n=20.', 'primary_outcome': 'Standard deviation of sample means.', 'stopping_rule': 'Twenty repetitions, no reruns selected by outcome.'})
            if i == 5:
                j = start(command, 'sampling', {'n_small': 5, 'n_large': 20, 'repetitions': 20, 'seed': 1})
                await jobs.launch(project['id'], j['id'])
                await wait(jobs, j['id'])
                run_id = jobs.get(project['id'], j['id'])['outputs'][0]
            if i == 7:
                claim = command('claim.save', {'statement': 'This fixed synthetic study compares uncertainty at two sample sizes.', 'source_ids': [source['id']], 'run_ids': [run_id], 'limitations': 'A synthetic demonstration, not a claim about every population.'})
            if i == 8:
                command('manuscript.save', {'section': 'methods', 'content': 'We ran the prespecified synthetic comparison.', 'claim_ids': [claim['id']], 'run_ids': [run_id]})
            if i == 10:
                command('venue.save', {'name': 'Internal teaching report only', 'official_url': 'https://example.org', 'policy_url': 'https://example.org/policy', 'notes': 'Illustrative entry. No actual venue approval or publication.'})
            a = command('attempt.save', {'phase': i, 'content': f'Fixture attempt for step {i+1}. The test checks controller gates, not learner competence.'})
            f = command('feedback.structural', {'attempt_id': a['id']})
            command('step.advance', {'attempt_id': a['id'], 'feedback_id': f['id'], 'reflection': 'This test explicitly acknowledges structural self-review, not scientific verification.', 'acknowledge': True})
        snap = store.snapshot(project['id'])
        assert snap['project']['phase'] == 12
        assert all(r['credit'] == 'guided practice only' for r in snap['records'] if r['kind'] == 'checkpoint')
        assert not [r for r in snap['records'] if r['kind'] == 'assessment']
    finally:
        await jobs.close()


def test_source_correction_reaches_existing_claims(store, project, command):
    from backend.exports import check_manuscript
    source = command('source.save', {'title':'An article', 'url':'https://example.org/a', 'access':'metadata'})
    command('claim.save', {'statement':'A provisional claim.', 'source_ids':[source['id']], 'run_ids':[], 'limitations':'Source needs checking.'})
    command('source.annotate', {'source_id':source['id'], 'retracted':True, 'reason':'The official publication page now carries a retraction notice.'})
    warnings = check_manuscript(store.snapshot(project['id']))['warnings']
    assert any(w['code']=='retracted_source' for w in warnings)
    with store.connection() as c:
        assert c.execute('SELECT count(*) FROM record_versions WHERE id=?',(source['id'],)).fetchone()[0] == 2


@pytest.mark.asyncio
async def test_uncertain_work_must_be_resolved_before_new_job(store, project, command):
    jobs = Jobs(store)
    try:
        spec={'n_small':5,'n_large':20,'repetitions':20,'seed':1}
        old=start(command,'sampling',spec)
        jobs.change(project['id'],old['id'],status='interrupted',error={'code':'dispatch_unknown','message':'Uncertain.'})
        plan=command('job.plan',{'kind':'sampling','spec':spec})
        with pytest.raises(StudioError,match='resolve interrupted'):
            command('job.start',{'plan_id':plan['id'],'plan_hash':plan['hash'],'confirm':True})
        command('job.resolve',{'job_id':old['id'],'confirmed_stopped':True,'reason':'I inspected the relevant native execution record and confirmed a terminal state.'})
        fresh=command('job.start',{'plan_id':plan['id'],'plan_hash':plan['hash'],'confirm':True})
        assert fresh['status']=='queued'
    finally: await jobs.close()


def test_an_oversized_idempotency_receipt_is_retired_not_duplicated(store,project):
    """A keyed write must not keep a second permanent copy of a huge record.

    Observed: every keyed write stored the whole response in `requests`, and an
    approved plan's scope may legally reach 1.8 MB, so a long-lived project
    accumulated an unbounded duplicate of its largest records with no retention
    window. Above the bound the receipt now stores the documented "unavailable
    outcome" marker, so a replay refuses cleanly instead of re-inserting a body the
    controller chose not to keep -- while the first response still returns the real
    result.
    """
    from backend.store import MAX_RECEIPT_BYTES
    blob='x'*(MAX_RECEIPT_BYTES+1024)
    def op(tx):return {'id':'fixture-record','blob':blob}
    first=store.mutate(project['id'],'fixture.big',{},op,key='big-receipt')
    assert first['result']['blob']==blob
    with store.connection() as c:
        stored=json.loads(c.execute('SELECT response FROM requests WHERE key=?',('big-receipt',)).fetchone()[0])
    assert stored.get('_retired_receipt') is True and 'result' not in stored
    with pytest.raises(StudioError,match='unavailable outcome'):
        store.mutate(project['id'],'fixture.big',{},op,key='big-receipt')
