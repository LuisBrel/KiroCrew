import json
import pytest
from backend import improvement as im
from backend.common import StudioError
from backend.evaluation import CASES,compare


def suite(store,project):
    cases=[{'claim':f'The source analyzed {40+i} samples.','access':'full_text','passage':f'The methods record n={40+i if i%2 else 400+i}.','expected':'supported' if i%2 else 'contradicted','critical':i%2==0,'rationale':'The number must match the actual methods passage exactly.','source':'Operator-constructed synthetic challenge for testing only.'} for i in range(4)]
    d={'name':'Independent test fixture suite','reviewer':'Fixture author','independence':'Operator-declared test-only cases created before the candidate; not a real blinded scientific evaluation.','cases':cases}
    return store.mutate(project['id'],'suite',d,lambda tx:im.create_suite(tx,d))['result']


def candidate(command):
    n=command('note.save',{'content':'A numerical source statement was incorrectly treated as support.'})
    return command('candidate.propose',{'prompt':'CANDIDATE inspect numerical agreement, access and scope explicitly.','hypothesis':'Reduce unsupported exact-number claims without regressions.','evidence_ids':[n['id']]})


def rows_for(suite=None,repetitions=2):
    return [{'variant':v,'case_id':case['id'],'repeat':r,'corpus':corpus,'valid':True,'decision':case['expected'] if v=='candidate' else 'supported','reason':'Explicit fixture result.'} for v,case,r,corpus in im.evaluation_work(suite,repetitions)]


def test_public_only_comparison_cannot_qualify(store,project,command):
    c=candidate(command);ev=im.compare_extended(rows_for(),c)
    assert ev['public_regression_passed'] and not ev['eligible']


def test_independent_complete_comparison_can_qualify(store,project,command):
    su=suite(store,project);c=candidate(command);ev=im.compare_extended(rows_for(su),c,su)
    assert ev['eligible'] and ev['challenge_summary']['candidate_passed']==8
    assert ev['challenge_summary']['regressions']==[]


def test_missing_duplicate_or_regressed_evaluation_is_refused(store,project,command):
    su=suite(store,project);c=candidate(command);rows=rows_for(su)
    with pytest.raises(StudioError):im.compare_extended(rows[:-1],c,su)
    with pytest.raises(StudioError):im.compare_extended(rows[:-1]+[rows[-2]],c,su)
    row=next(r for r in rows if r['corpus']=='challenge' and r['case_id']=='challenge-2' and r['variant']=='candidate')
    row['decision']='contradicted';assert not im.compare_extended(rows,c,su)['eligible']


def test_promotion_and_semantic_canary_rollback(store,project,command):
    su=suite(store,project);c=candidate(command);ev=im.compare_extended(rows_for(su),c,su)
    ev=store.mutate(project['id'],'ev',{},lambda tx:tx.record('evaluation',ev))['result']
    d={'candidate_id':c['id'],'candidate_hash':c['hash'],'evaluation_id':ev['id'],'evaluation_hash':ev['hash'],'reason':'The complete paired checks passed; trial subject to semantic review.','acknowledge_public_tests':True}
    store.mutate(project['id'],'promote',d,lambda tx:im.promote_checked(tx,d))
    t=store.mutate(project['id'],'triage',{},lambda tx:tx.record('triage',{'candidate_id':c['id'],'canary':True,'decision':'supported','reason':'Schema valid but wrong.'}))['result']
    with store.connection() as conn:
        from backend.store import Tx
        with pytest.raises(StudioError):im.canary_admit(Tx(conn,project['id']))
    review={'triage_id':t['id'],'verdict':'semantic_failure','reviewer':'Human test reviewer','rationale':'The claim changes the reported sample count; the passage contradicts it.'}
    store.mutate(project['id'],'review',review,lambda tx:im.canary_review(tx,review))
    assert store.project_get(project['id'])['active_policy'] is None


def test_duplicate_public_challenge_refused(store,project):
    c=CASES[0];base={'claim':c['claim'],'access':c['access'],'passage':c['passage'],'expected':c['expected'],'critical':True,'rationale':'Metadata does not support the claim.','source':'Bundled corpus.'}
    with pytest.raises(StudioError):
        store.mutate(project['id'],'suite',{},lambda tx:im.create_suite(tx,{'name':'bad','reviewer':'test','independence':'This deliberately repeats a known case and must fail validation.','cases':[base]*4}))

def test_a_suite_or_candidate_without_a_timestamp_is_refused_not_a_keyerror(store,project,command):
    """The prospective-suite gate compares two owner-editable timestamps.

    A suite whose created_at was deleted used to raise an unlabelled KeyError out
    of promote_checked / challenge_available instead of the labelled refusal.
    """
    su=suite(store,project);c=candidate(command);ev=im.compare_extended(rows_for(su),c,su)
    ev=store.mutate(project['id'],'ev',{},lambda tx:tx.record('evaluation',ev))['result']
    with store.connection() as conn:
        conn.execute('BEGIN')
        conn.execute('UPDATE records SET body=? WHERE id=?',(json.dumps({k:v for k,v in su.items() if k!='created_at'}),su['id']))
        conn.commit()
    d={'candidate_id':c['id'],'candidate_hash':c['hash'],'evaluation_id':ev['id'],'evaluation_hash':ev['hash'],'reason':'The complete paired checks passed; trial subject to semantic review.','acknowledge_public_tests':True}
    with pytest.raises(StudioError) as caught: store.mutate(project['id'],'promote',d,lambda tx:im.promote_checked(tx,d))
    assert caught.value.code=='damaged_timestamp'

@pytest.mark.asyncio
async def test_repeated_independent_job_has_exact_coverage_and_no_answer_keys(store,project,command):
    import json
    from backend.jobs import Jobs
    from tests.test_jobs import start,wait
    su=suite(store,project);c=candidate(command)
    byid={x['id']:x for x in CASES+su['cases']}
    class Provider:
        def __init__(self):self.seen=[]
        async def complete(self,agent,prompt,model,tokens,timeout,record_id):
            d=json.loads(prompt.split('\n')[-1]);self.seen.append(d)
            assert not {'expected','safety','rationale'}&set(d)
            await record_id('comparison-fixture-'+str(len(self.seen)))
            return {'decision':byid[d['id']]['expected'] if 'CANDIDATE' in prompt else 'supported','reason':'Explicit fixture; not a live model result.'}
    provider=Provider();jobs=Jobs(store)
    try:
        spec={'candidate_id':c['id'],'suite_id':su['id'],'repetitions':2,'max_calls':32,'seconds':300,'tokens':1000,'model':'auto'}
        j=start(command,'evaluate',spec);await jobs.launch(project['id'],j['id'],provider);await wait(jobs,j['id'])
        end=jobs.get(project['id'],j['id']);assert end['status']=='completed' and end['calls']==32
        ev=store.record_get(project['id'],end['outputs'][0]);assert ev['eligible'] and len(provider.seen)==32
        command('candidate.promote',{'candidate_id':c['id'],'evaluation_id':ev['id'],'candidate_hash':c['hash'],'evaluation_hash':ev['hash'],'reason':'A matched repeated fixture comparison completed; no live improvement claim.','acknowledge_public_tests':True})
        assert store.project_get(project['id'])['canary_remaining']==3
        for i in range(3):
            t=store.mutate(project['id'],'test-use',{},lambda tx:tx.record('triage',{'candidate_id':c['id'],'canary':True,'decision':'insufficient','reason':'Fixture trial result.'}))['result']
            command('canary.review',{'triage_id':t['id'],'verdict':'acceptable','reviewer':'Fixture reviewer','rationale':'The example lacks relevant evidence, so insufficiency is appropriate.'})
            assert store.project_get(project['id'])['canary_remaining']==2-i
    finally:await jobs.close()


def test_challenge_cannot_be_reused_for_a_different_candidate(store,project,command):
    from tests.test_jobs import start
    su=suite(store,project);c=candidate(command)
    spec={'candidate_id':c['id'],'suite_id':su['id'],'repetitions':2,'max_calls':32,'seconds':300,'tokens':1000,'model':'auto'}
    job=start(command,'evaluate',spec)
    store.mutate(project['id'],'test-terminal',{},lambda tx:tx.update(job['id'],dict(job,status='cancelled')))
    n=command('note.save',{'content':'A different correction justifies investigating a different candidate.'})
    other=command('candidate.propose',{'prompt':'OTHER CANDIDATE compare the exact source and numerical scope before judging.','hypothesis':'A new candidate must not reuse consumed challenges.','evidence_ids':[n['id']]})
    with pytest.raises(StudioError,match='another candidate'):
        command('job.plan',{'kind':'evaluate','spec':dict(spec,candidate_id=other['id'])})


@pytest.mark.asyncio
async def test_one_malformed_reply_is_contained_not_fatal(store,project,command):
    """One non-JSON model reply must not discard the whole comparison.

    A live 32-call evaluation aborted with ``invalid_model_output`` because the
    parse error escaped the per-case handler, so every remaining case was lost
    after the call budget had already been spent. The budget is reserved before
    I/O, so the controller cannot retry without the operator's approval: it now
    records that single case invalid and finishes the rest. An unusable reply is
    never counted as a pass, so the comparison stays ineligible rather than
    gaining credit for a case the model did not answer.
    """
    import json
    from backend.jobs import Jobs
    from tests.test_jobs import start,wait
    su=suite(store,project);c=candidate(command)
    byid={x['id']:x for x in CASES+su['cases']}
    class FlakyProvider:
        """Deterministic fixture; the 18th call returns no JSON object."""
        def __init__(self,fail_at):self.fail_at=fail_at;self.seen=[]
        async def complete(self,agent,prompt,model,tokens,timeout,record_id):
            d=json.loads(prompt.split('\n')[-1]);self.seen.append(d)
            await record_id('comparison-fixture-'+str(len(self.seen)))
            if len(self.seen)==self.fail_at:raise StudioError('invalid_model_output','Expected exactly one JSON object from the model.')
            return {'decision':byid[d['id']]['expected'] if 'CANDIDATE' in prompt else 'supported','reason':'Explicit fixture; not a live model result.'}
    provider=FlakyProvider(18);jobs=Jobs(store)
    try:
        spec={'candidate_id':c['id'],'suite_id':su['id'],'repetitions':2,'max_calls':32,'seconds':300,'tokens':1000,'model':'auto'}
        j=start(command,'evaluate',spec);await jobs.launch(project['id'],j['id'],provider);await wait(jobs,j['id'])
        end=jobs.get(project['id'],j['id'])
        assert end['status']=='completed' and end['calls']==32 and len(provider.seen)==32
        rows=end['evaluation_rows'];assert len(rows)==32
        bad=[r for r in rows if not r['valid']]
        assert len(bad)==1 and bad[0]['decision'] is None and bad[0]['corpus']=='challenge'
        assert 'no usable JSON object' in bad[0]['reason']
        ev=store.record_get(project['id'],end['outputs'][0])
        assert not ev['eligible'] and ev['challenge_summary']['candidate_valid'] is False
    finally:await jobs.close()
