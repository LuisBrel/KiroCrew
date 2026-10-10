import asyncio,json
import pytest
from backend.jobs import Jobs
from backend.common import StudioError
from backend.execution import sampling,docker_argv
from backend.engine import STEPS
from backend.evaluation import CASES

class FakeProvider:
    """Test-only deterministic fixture; never selected by the application."""
    def __init__(self,delay=0,fail=None):self.prompts=[];self.delay=delay;self.fail=fail
    async def complete(self,agent,prompt,model,tokens,timeout,record_id):
        self.prompts.append(prompt);await record_id('fixture-'+str(len(self.prompts)))
        await asyncio.sleep(self.delay)
        if self.fail:raise self.fail
        if agent=='rs-mentor':
            step=STEPS[0]
            return {'summary':'A fixture review, not a real scientific assessment.','criteria':[{'criterion':c,'score':2,'comment':'A test fixture criterion.'} for c in step['rubric']],'next_question':'What would disconfirm your hypothesis?'}
        if agent=='rs-evidence-triage':
            data=json.loads(prompt.split('\n')[-1])
            if 'id' in data:
                # Explicit fixture answers; this test does not validate a real model.
                case=next(c for c in CASES if c['id']==data['id'])
                decision=case['expected'] if 'CANDIDATE' in prompt else 'supported'
                return {'decision':decision,'reason':'Test fixture answer.'}
            return {'decision':'insufficient','reason':'Metadata is not enough.'}
        return {'title':'Fixture report','content':'Explicit test fixture output, not a research result.','limitations':'No live model used.'}

async def wait(jobs,jid):
    if jid in jobs.tasks:await asyncio.wait_for(asyncio.shield(jobs.tasks[jid]),10)

def start(command,kind,spec):
    p=command('job.plan',{'kind':kind,'spec':spec})
    return command('job.start',{'plan_id':p['id'],'plan_hash':p['hash'],'confirm':True})

@pytest.mark.asyncio
async def test_sampling_actual_reproducibility():
    spec={'n_small':25,'n_large':100,'repetitions':100,'seed':2026}
    a=await sampling(spec);b=await sampling(spec)
    assert a['output']==b['output'] and a['code_sha256']==b['code_sha256']
    assert a['synthetic'] and a['status']=='completed' and len(a['output']['means_small'])==100
    assert a['output']['theoretical_ratio']==0.5

@pytest.mark.asyncio
async def test_real_sampling_job(store,project,command):
    jobs=Jobs(store)
    try:
        j=start(command,'sampling',{'n_small':5,'n_large':20,'repetitions':20,'seed':4})
        await jobs.launch(project['id'],j['id']);await wait(jobs,j['id'])
        r=jobs.get(project['id'],j['id']);assert r['status']=='completed' and len(r['outputs'])==1
        assert store.snapshot(project['id'])['project']['phase']==0
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_docker_run_is_bound_to_its_job_and_scope(monkeypatch,store,project,command):
    """A completed container run must carry its approval, like every other kind.

    Observed: the docker branch recorded the run without job_id or
    approved_scope_revision, so the provenance check in check_manuscript and
    /validation flagged a brand-new run as "a different or unrecorded project
    scope" -- a warning on the happy path, which teaches the operator to ignore
    the ones that matter.
    """
    from backend.exports import check_manuscript
    image='sha256:'+'d'*64
    async def fake_docker(spec):
        return {'status':'completed','tool':'docker','synthetic':True,'input':spec,
                'output':{'stdout':'42\n','image':spec['image']},
                'limitations':'Explicit fixture container result; no daemon was contacted.'}
    monkeypatch.setattr('backend.jobs.docker_run',fake_docker)
    jobs=Jobs(store)
    try:
        j=start(command,'docker',{'image':image,'code':'print(42)','seconds':5})
        await jobs.launch(project['id'],j['id']);await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='completed'
        snap=store.snapshot(project['id'])
        run=[r for r in snap['records'] if r['kind']=='run'][0]
        assert run['job_id']==j['id']
        assert run['approved_scope_revision']==snap['project']['scope_revision']
        warnings=check_manuscript(snap)['warnings']
        assert not [w for w in warnings if w.get('code')=='historical_scope' and w.get('record')==run['id']]
    finally:await jobs.close()


@pytest.mark.asyncio
async def test_model_absence_is_blocked_not_simulated(store,project,command):
    jobs=Jobs(store)
    try:
        a=command('attempt.save',{'phase':0,'content':'The learner attempt here.'})
        j=start(command,'feedback',{'attempt_id':a['id'],'max_calls':1,'seconds':60,'tokens':1000,'model':'auto'})
        await jobs.launch(project['id'],j['id'],None)
        assert jobs.get(project['id'],j['id'])['status']=='blocked'
        assert not [r for r in store.snapshot(project['id'])['records'] if r['kind']=='feedback']
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_feedback_is_schema_checked_and_provisional(store,project,command):
    jobs=Jobs(store)
    try:
        a=command('attempt.save',{'phase':0,'content':'I explain a bounded comparison.'})
        j=start(command,'feedback',{'attempt_id':a['id'],'max_calls':1,'seconds':60,'tokens':1000,'model':'auto'})
        provider=FakeProvider();await jobs.launch(project['id'],j['id'],provider);await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='completed'
        fb=[r for r in store.snapshot(project['id'])['records'] if r['kind']=='feedback'][0]
        assert fb['provisional'] and fb['attempt_id']==a['id']
        assert fb['job_id']==j['id']   # the record names the job that produced it
        assert store.snapshot(project['id'])['project']['phase']==0
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_triage_record_names_its_job_and_stays_advisory(store,project,command):
    """A triage result must name its job and can never promote anything."""
    jobs=Jobs(store)
    try:
        run_job=start(command,'sampling',{'n_small':5,'n_large':20,'repetitions':5,'seed':3})
        await jobs.launch(project['id'],run_job['id']);await wait(jobs,run_job['id'])
        run=store.record_get(project['id'],jobs.get(project['id'],run_job['id'])['outputs'][0])
        claim=command('claim.save',{'statement':'The recorded run used seed 3.','source_ids':[],'run_ids':[run['id']],'limitations':'Fixture claim for a triage job.','relation':'proposed'})
        j=start(command,'triage',{'claim_id':claim['id'],'max_calls':1,'seconds':60,'tokens':1000,'model':'auto'})
        await jobs.launch(project['id'],j['id'],FakeProvider());await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='completed'
        row=[r for r in store.snapshot(project['id'])['records'] if r['kind']=='triage'][0]
        assert row['job_id']==j['id'] and row['claim_id']==claim['id']
        assert row['candidate_id'] is None and row['canary'] is False
        assert row['authority']=='Advisory only; does not verify or promote the claim.'
        assert store.snapshot(project['id'])['project']['active_policy'] is None
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_cancellation_records_stop(store,project,command):
    jobs=Jobs(store)
    try:
        a=command('attempt.save',{'phase':0,'content':'An attempted question.'})
        j=start(command,'feedback',{'attempt_id':a['id'],'max_calls':1,'seconds':60,'tokens':1000,'model':'auto'})
        provider=FakeProvider(delay=5);await jobs.launch(project['id'],j['id'],provider)
        for _ in range(50):
            if provider.prompts:break
            await asyncio.sleep(.01)
        await jobs.control(project['id'],j['id'],'cancel')
        assert jobs.get(project['id'],j['id'])['status']=='cancelled'
        assert not jobs.tasks
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_restart_interrupts_without_replay(store,project,command):
    j=start(command,'sampling',{'n_small':5,'n_large':20,'repetitions':20,'seed':4})
    jobs=Jobs(store)
    try:
        assert jobs.get(project['id'],j['id'])['status']=='interrupted'
        with pytest.raises(StudioError):await jobs.control(project['id'],j['id'],'resume')
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_single_controller_lock(store):
    jobs=Jobs(store)
    try:
        with pytest.raises(StudioError,match='Another controller'):Jobs(store)
    finally:await jobs.close()
    jobs2=Jobs(store);await jobs2.close()

@pytest.mark.asyncio
async def test_pause_resume_retains_cursor(store,project,command,monkeypatch):
    import backend.jobs as mod
    async def search(q,l):return []
    monkeypatch.setattr(mod,'crossref_search',search)
    jobs=Jobs(store)
    try:
        command('project.update',{'mode':'autonomous'})
        j=start(command,'research',{'max_calls':3,'seconds':60,'tokens':1000,'model':'auto'})
        p=FakeProvider(delay=.15);await jobs.launch(project['id'],j['id'],p)
        for _ in range(100):
            if p.prompts:break
            await asyncio.sleep(.005)
        await jobs.control(project['id'],j['id'],'pause');await wait(jobs,j['id'])
        paused=jobs.get(project['id'],j['id']);assert paused['status']=='paused' and paused['cursor']==1 and paused['calls']==1
        await jobs.control(project['id'],j['id'],'resume',p);await wait(jobs,j['id'])
        done=jobs.get(project['id'],j['id']);assert done['status']=='completed' and done['calls']==3
        assert len(p.prompts)==3
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_full_evaluation_uses_external_answers(store,project,command):
    jobs=Jobs(store)
    try:
        n=command('note.save',{'content':'A metadata claim was misclassified.'})
        c=command('candidate.propose',{'prompt':'CANDIDATE: check explicit evidence access and exact support.','hypothesis':'Improve metadata refusals.','evidence_ids':[n['id']]})
        j=start(command,'evaluate',{'candidate_id':c['id'],'max_calls':16,'seconds':60,'tokens':1000,'model':'auto'})
        p=FakeProvider();await jobs.launch(project['id'],j['id'],p);await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='completed'
        ev=[r for r in store.snapshot(project['id'])['records'] if r['kind']=='evaluation'][0]
        assert not ev['eligible'] and ev['public_regression_passed'] and len(p.prompts)==16  # v0.3: public cases alone cannot qualify promotion
        assert ev['job_id']==j['id']   # the evaluation names the job that produced it
        assert all('"expected"' not in t and '"safety"' not in t for t in p.prompts)
        assert store.snapshot(project['id'])['project']['active_policy'] is None
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_dispatch_unknown_never_retried(store,project,command):
    from backend.providers import DispatchUnknown
    jobs=Jobs(store)
    try:
        a=command('attempt.save',{'phase':0,'content':'A learner explanation.'})
        j=start(command,'feedback',{'attempt_id':a['id'],'max_calls':3,'seconds':60,'tokens':1000,'model':'auto'})
        p=FakeProvider(fail=DispatchUnknown());await jobs.launch(project['id'],j['id'],p);await wait(jobs,j['id'])
        r=jobs.get(project['id'],j['id']);assert r['status']=='interrupted' and r['calls']==1
    finally:await jobs.close()


@pytest.mark.asyncio
async def test_studio_error_from_a_reloaded_class_still_reports_its_code(store,project,command):
    """A reload can hand the controller a StudioError of a different class object.

    The host reloads an app by purging and re-importing its namespace and
    importlib.reload mints new class objects, so ``except StudioError`` can miss an
    error raised by a module bound before the reload. The real code and message must
    still be recorded; an opaque "unexpected" failure hides the reason (observed when
    the account usage limit surfaced only as ``unexpected_error``).
    """
    class StudioError(Exception):
        def __init__(self,code,message,status=502):
            super().__init__(message);self.code=code;self.message=message;self.status=status
    jobs=Jobs(store)
    try:
        a=command('attempt.save',{'phase':0,'content':'A learner explanation.'})
        j=start(command,'feedback',{'attempt_id':a['id'],'max_calls':3,'seconds':60,'tokens':1000,'model':'auto'})
        foreign=StudioError('invalid_model_output','Expected exactly one JSON object from the model.')
        p=FakeProvider(fail=foreign);await jobs.launch(project['id'],j['id'],p);await wait(jobs,j['id'])
        r=jobs.get(project['id'],j['id'])
        assert r['status']=='failed'
        assert r['error']=={'code':'invalid_model_output','message':'Expected exactly one JSON object from the model.'}
    finally:await jobs.close()

def test_docker_contract_has_no_host_escape_surface():
    args=docker_argv('/usr/bin/docker','sha256:'+'a'*64,'research-studio-test')
    assert '--pull=never' in args and '--read-only' in args
    assert args[args.index('--network')+1]=='none'
    assert args[args.index('--user')+1]=='65534:65534'
    assert args[args.index('--memory')+1]=='512m'
    assert '--mount' not in args and '-v' not in args and '--privileged' not in args

@pytest.mark.asyncio
async def test_docker_missing_does_not_fallback(monkeypatch):
    from backend.execution import docker_run
    monkeypatch.setattr('backend.execution.shutil.which',lambda x:None)
    with pytest.raises(StudioError,match='fallback'):await docker_run({'image':'sha256:'+'a'*64,'code':'print(1)','seconds':2})
