"""Reproductions of both findings in the 0.2.0 gap audit (no live calls)."""
import asyncio
import importlib
import pytest
from backend import common
from backend.common import StudioError
from backend.jobs import Jobs
from backend.providers import DispatchUnknown
from tests.test_jobs import FakeProvider, start, wait


def test_studio_error_identity_survives_a_module_reload():
    """Reloading ``common`` must not orphan the class the other modules caught.

    The host reloads an app by re-executing its modules. A ``class`` statement
    then publishes a SECOND ``StudioError``, and every holder bound before the
    reload stops matching it: observed live as a bounded ``invalid_integer`` from
    ``store`` surfacing to the operator as an opaque HTTP 500 ``internal_error``.
    The class identity must therefore survive re-execution.
    """
    bound = common.StudioError  # as a module that imported it earlier would hold
    importlib.reload(common)
    assert common.StudioError is bound
    with pytest.raises(bound):
        common.require(False, 'boom', 'A bounded refusal.')
    importlib.reload(common)
    assert common.StudioError is bound


def test_dispatch_errors_keep_their_identity_across_a_module_reload():
    """A hook reload of ``providers`` must not orphan ``except DispatchUnknown`` holders.

    Observed: tests/test_hardening's two cancellation tests failed whenever the host-hook
    lifecycle test (which reloads ``providers``) ran before them."""
    from backend import providers
    bound = (providers.DispatchUnknown, providers.RemoteStopUnknown)
    importlib.reload(providers)
    assert (providers.DispatchUnknown, providers.RemoteStopUnknown) == bound
    assert DispatchUnknown is bound[0]

@pytest.mark.asyncio
async def test_resume_must_refuse_other_unresolved_execution(store, project, command, monkeypatch):
    async def search(*args): return []
    monkeypatch.setattr('backend.jobs.crossref_search', search)
    jobs = Jobs(store)
    try:
        command('project.update', {'mode': 'autonomous'})
        spec = {'max_calls': 3, 'seconds': 60, 'tokens': 1000, 'model': 'auto'}
        a = start(command, 'research', spec)
        provider = FakeProvider(delay=.05)
        await jobs.launch(project['id'], a['id'], provider)
        for _ in range(100):
            if provider.prompts: break
            await asyncio.sleep(.002)
        await jobs.control(project['id'], a['id'], 'pause')
        await wait(jobs, a['id'])
        assert jobs.get(project['id'], a['id'])['status'] == 'paused'
        b = start(command, 'research', spec)
        await jobs.launch(project['id'], b['id'], FakeProvider(fail=DispatchUnknown()))
        await wait(jobs, b['id'])
        assert jobs.get(project['id'], b['id'])['status'] == 'interrupted'
        with pytest.raises(StudioError, match='interrupted'):
            await jobs.control(project['id'], a['id'], 'resume', provider)
        command('job.resolve', {'job_id':b['id'], 'confirmed_stopped':True, 'reason':'This fixture was inspected; it has no real remote execution and is explicitly resolved.'})
        await jobs.control(project['id'], a['id'], 'resume', provider)
        await wait(jobs,a['id'])
        assert jobs.get(project['id'],a['id'])['status']=='completed'
        assert len(provider.prompts)==3  # the completed first stage was not replayed
    finally:
        await jobs.close()


def test_identical_resubmission_after_scope_change_gets_current_scope(store, project, command):
    original = command('attempt.save', {'phase': 0, 'content': 'I compare uncertainty under two sample sizes.'})
    old_feedback=command('feedback.structural',{'attempt_id':original['id']})
    command('project.update', {'question': 'Does increasing sample size from 25 to 100 reduce standard error?'})
    revised = command('attempt.save', {'phase': 0, 'content': original['content']})
    assert revised['scope_revision'] == store.snapshot(project['id'])['project']['scope_revision']
    assert revised['id'] != original['id']
    with pytest.raises(StudioError,match='Feedback'):
        command('step.advance',{'attempt_id':revised['id'],'feedback_id':old_feedback['id'],'reflection':'This old feedback must not transfer to a revised scope.','acknowledge':True})
    fresh=command('feedback.structural',{'attempt_id':revised['id']})
    command('step.advance',{'attempt_id':revised['id'],'feedback_id':fresh['id'],'reflection':'I reconsidered the unchanged answer under the clarified scope.','acknowledge':True})
    assert store.project_get(project['id'])['phase']==1

@pytest.mark.asyncio
async def test_cancel_before_coroutine_entry_is_terminal(store,project,command):
    from backend.jobs import Jobs
    runner=Jobs(store)
    plan=command('job.plan',{'kind':'sampling','spec':{'n_small':4,'n_large':16,'repetitions':10,'seed':1}})
    job=command('job.start',{'plan_id':plan['id'],'plan_hash':plan['hash'],'confirm':True})
    await runner.launch(project['id'],job['id'])
    result=await runner.control(project['id'],job['id'],'cancel')
    assert result['status']=='cancelled' and result['calls']==0
    await runner.close()

@pytest.mark.asyncio
async def test_shutdown_before_coroutine_entry_is_terminal(store,project,command):
    from backend.jobs import Jobs
    runner=Jobs(store)
    plan=command('job.plan',{'kind':'sampling','spec':{'n_small':4,'n_large':16,'repetitions':10,'seed':1}})
    job=command('job.start',{'plan_id':plan['id'],'plan_hash':plan['hash'],'confirm':True})
    await runner.launch(project['id'],job['id'])
    await runner.close()
    assert store.record_get(project['id'],job['id'])['status']=='cancelled'


def test_lock_refuses_symlink(store,tmp_path):
    from backend.jobs import ProcessLock
    target=tmp_path/'target';target.write_text('do not alter')
    (store.root/'controller.lock').unlink(missing_ok=True)
    try: (store.root/'controller.lock').symlink_to(target)
    except OSError: pytest.skip('This test host cannot create symlinks.')
    with pytest.raises(StudioError):ProcessLock(store.root)
    assert target.read_text()=='do not alter'
