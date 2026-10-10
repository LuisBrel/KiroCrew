import asyncio,json
import pytest
from backend.jobs import Jobs
from backend.common import StudioError,digest
from backend.evidence import store_document
from tests.test_jobs import start,wait


class CampaignFixture:
    def __init__(self,wrong=False,delay=0,lines=False):self.prompts=[];self.wrong=wrong;self.delay=delay;self.lines=lines
    async def complete(self,agent,prompt,model,tokens,timeout,record_id):
        self.prompts.append(prompt);await record_id('fixture-'+str(len(self.prompts)));await asyncio.sleep(self.delay)
        data=json.loads(prompt.split('\n')[-1])
        if 'inventory' in data:
            return {'action_id':'shell:bad' if self.wrong else data['inventory'][0]['action_id'],'rationale':'This approved observation distinguishes the question’s competing explanations.'}
        limitations='No live model was used; semantic research quality was not tested.'
        if self.lines: limitations=[limitations,'The model returned prose as an array, which must be joined losslessly.']
        return {'title':'Fixture synthesis','content':'Test-only explanation linked to the actual recorded calculation or source text.','limitations':limitations,'evidence_ids':[e['id'] for e in data['evidence']]}


def campaign_spec(documents=[]):
    return {'rounds':2,'document_ids':documents,'experiments':[{'tool':'iris','spec':{'seeds':[42],'test_per_class':15}}], 'max_calls':4,'seconds':120,'tokens':1000,'model':'auto'}


def seed_document(store,project,command):
    s=command('source.save',{'title':'Local protocol excerpt','url':'https://example.org/protocol','access':'metadata'})
    return store.mutate(project['id'],'document',{},lambda tx:store_document(tx,{'source_id':s['id'],'filename':'protocol.txt','content_sha256':'a'*64,'pages':['The primary metric is held-out accuracy. Preprocessing is fitted only to the training subset.'],'rights':'Original test text; permitted local use.','parser':'fixture'}))['result']

@pytest.mark.asyncio
async def test_prose_returned_as_an_array_is_joined_not_refused(store,project,command):
    """A correct synthesis was refused because `limitations` arrived as an array.

    Observed live with a real model through the gateway: the finalizer returned the
    right title, content and evidence ids but `limitations` as a JSON array of
    strings, and the whole approved campaign (three model calls plus a completed
    experiment) was stranded with `invalid_text`. Joining the array is lossless, so the
    campaign finishes and every stored record keeps the string shape it always had.
    """
    doc=seed_document(store,project,command);command('project.update',{'mode':'autonomous'})
    jobs=Jobs(store)
    try:
        j=start(command,'campaign',campaign_spec([doc['id']]))
        fixture=CampaignFixture(lines=True);await jobs.launch(project['id'],j['id'],fixture);await wait(jobs,j['id'])
        end=jobs.get(project['id'],j['id'])
        assert end['status']=='completed' and end['calls']==4
        reports=[r for r in store.snapshot(project['id'])['records'] if r['kind']=='report']
        assert len(reports)==2
        assert all(isinstance(r['limitations'],str) and 'joined losslessly' in r['limitations'] for r in reports)
        assert all(r['limitations'].count('\n')>=1 for r in reports)
    finally:await jobs.close()


@pytest.mark.asyncio
async def test_real_experiment_and_source_read_then_report(store,project,command):
    doc=seed_document(store,project,command);command('project.update',{'mode':'autonomous'})
    jobs=Jobs(store)
    try:
        j=start(command,'campaign',campaign_spec([doc['id']]))
        fixture=CampaignFixture();await jobs.launch(project['id'],j['id'],fixture);await wait(jobs,j['id'])
        end=jobs.get(project['id'],j['id'])
        assert end['status']=='completed' and end['research_status']=='review_required' and end['calls']==4
        records=store.snapshot(project['id'])['records']
        assert len([r for r in records if r['kind']=='run'])==1
        assert len([r for r in records if r['kind']=='agent_read'])==1
        assert len([r for r in records if r['kind']=='report'])==2
        assert store.project_get(project['id'])['phase']==0
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_no_arbitrary_action_executes(store,project,command):
    command('project.update',{'mode':'autonomous'});jobs=Jobs(store)
    try:
        j=start(command,'campaign',campaign_spec());await jobs.launch(project['id'],j['id'],CampaignFixture(wrong=True));await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='blocked'
        assert not any(r['kind']=='run' for r in store.snapshot(project['id'])['records'])
    finally:await jobs.close()

@pytest.mark.asyncio
async def test_campaign_pause_resume_never_repeats_completed_action(store,project,command):
    command('project.update',{'mode':'autonomous'});jobs=Jobs(store)
    try:
        j=start(command,'campaign',campaign_spec());fixture=CampaignFixture(delay=.07)
        await jobs.launch(project['id'],j['id'],fixture)
        for _ in range(200):
            if fixture.prompts:break
            await asyncio.sleep(.001)
        await jobs.control(project['id'],j['id'],'pause');await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='paused'
        await jobs.control(project['id'],j['id'],'resume',fixture);await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['status']=='completed'
        assert len([r for r in store.snapshot(project['id'])['records'] if r['kind']=='run'])==1
    finally:await jobs.close()


def test_campaign_guided_mode_has_no_automatic_execution(command):
    with pytest.raises(StudioError,match='autonomous'):command('job.plan',{'kind':'campaign','spec':campaign_spec()})


def test_duplicate_experiments_refused(command):
    command('project.update',{'mode':'autonomous'});s=campaign_spec();s['experiments']*=2
    with pytest.raises(StudioError,match='Duplicate'):command('job.plan',{'kind':'campaign','spec':s})


def test_feedback_plan_freezes_exact_attempt(command):
    a=command('attempt.save',{'phase':0,'content':'An original scoped question with an operational measurement.'})
    p=command('job.plan',{'kind':'feedback','spec':{'attempt_id':a['id'],'max_calls':1,'seconds':60,'tokens':1000,'model':'auto'}})
    command('attempt.save',{'phase':0,'content':'A new and substantially different operational question.'})
    assert p['scope']['attempt']['content']==a['content']

@pytest.mark.asyncio
async def test_frozen_document_digest_is_checked_at_execution(store,project,command):
    doc=seed_document(store,project,command);command('project.update',{'mode':'autonomous'});jobs=Jobs(store)
    try:
        j=start(command,'campaign',campaign_spec([doc['id']]))
        store.mutate(project['id'],'test_tamper',{},lambda tx:tx.update(doc['id'],dict(doc,pages=['Tampered after approval.'])))
        await jobs.launch(project['id'],j['id'],CampaignFixture());await wait(jobs,j['id'])
        assert jobs.get(project['id'],j['id'])['error']['code']=='document_changed'
    finally:await jobs.close()
