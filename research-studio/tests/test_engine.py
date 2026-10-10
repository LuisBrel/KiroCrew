import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
import pytest
from backend.common import StudioError,digest,dumps
from backend.engine import Engine,STEPS,BASELINE_PROMPT
from backend.evaluation import CASES,CORPUS_HASH,compare
from backend.store import Store


def test_idempotent_creation(store):
    a=store.create('A','Q','computational','key');b=store.create('A','Q','computational','key')
    assert a==b and len(store.projects())==1
    with pytest.raises(StudioError):store.create('Other','Q','computational','key')

def test_optimistic_revision(store,project,command):
    command('note.save',{'content':'An observation.'})
    with pytest.raises(StudioError,match='changed'):command('note.save',{'content':'Other'},expected=0)

def test_idempotent_command(store,project):
    e=Engine(store);a=e.command(project['id'],'note.save',{'content':'One'},expected=0,key='same')
    b=e.command(project['id'],'note.save',{'content':'One'},expected=0,key='same')
    assert a==b and len(store.snapshot(project['id'])['records'])==1
    with pytest.raises(StudioError):e.command(project['id'],'note.save',{'content':'Two'},expected=1,key='same')

@pytest.mark.parametrize('actor',['agent','controller','',None,'admin'])
def test_human_gate(command,actor):
    with pytest.raises(StudioError,match='human'):command('note.save',{'content':'bad'},actor=actor)

@pytest.mark.parametrize('phase',[-1,12,1,True,'0'])
def test_phase_bounds(command,phase):
    with pytest.raises(StudioError):command('attempt.save',{'phase':phase,'content':'A valid attempt'})

def test_guided_revision_invalidates_feedback(store,project,command):
    a=command('attempt.save',{'phase':0,'content':'I compare two sample sizes and measure uncertainty.'})
    f=command('feedback.structural',{'attempt_id':a['id']})
    assert all(c['score'] is None for c in f['criteria'])
    command('step.advance',{'attempt_id':a['id'],'feedback_id':f['id'],'reflection':'I revised my scope to a simulation.','acknowledge':True})
    assert store.snapshot(project['id'])['project']['phase']==1
    b=command('attempt.save',{'phase':0,'content':'I changed the question in my explanation.'})
    assert store.snapshot(project['id'])['project']['phase']==0
    with pytest.raises(StudioError):command('step.advance',{'attempt_id':b['id'],'feedback_id':f['id'],'reflection':'I reviewed all criteria.','acknowledge':True})

def test_assistance_is_retained(store,project,command):
    h=command('assistance.record',{'phase':0,'kind':'hint'})
    a=command('attempt.save',{'phase':0,'content':'My explained answer.'})
    assert a['assistance_ids']==[h['id']]
    assert len(store.snapshot(project['id'])['records'])==2

def test_autonomous_cannot_advance_learning(command):
    command('project.update',{'mode':'autonomous'})
    with pytest.raises(StudioError):command('attempt.save',{'phase':0,'content':'Model answer'})

def test_metadata_not_inspection(store,project,command):
    a=command('attempt.save',{'phase':0,'content':'My question and appropriate limitations.'});f=command('feedback.structural',{'attempt_id':a['id']})
    command('step.advance',{'attempt_id':a['id'],'feedback_id':f['id'],'reflection':'The target is specific and bounded.','acknowledge':True})
    command('source.save',{'title':'Paper','url':'https://example.org/paper','access':'metadata'})
    a=command('attempt.save',{'phase':1,'content':'A search and source explanation.'});f=command('feedback.structural',{'attempt_id':a['id']})
    with pytest.raises(StudioError,match='metadata'):command('step.advance',{'attempt_id':a['id'],'feedback_id':f['id'],'reflection':'I checked the query and its coverage.','acknowledge':True})

@pytest.mark.parametrize('url',['javascript:alert(1)','file:///etc/passwd','https://user:pass@example.org','data:text/html,hello'])
def test_bad_source_urls(command,url):
    with pytest.raises(StudioError):command('source.save',{'title':'Bad','url':url,'access':'metadata'})

def test_cross_project_reference(store,project,command):
    other=store.create('B','Q','computational','other')['project']
    record=store.mutate(other['id'],'seed',{},lambda tx:tx.record('source',{'title':'Foreign'}))['result']
    with pytest.raises(StudioError):command('claim.save',{'statement':'Claim','source_ids':[record['id']],'run_ids':[],'limitations':'Some'})

@pytest.mark.parametrize('field,value',[('seed',True),('n_small',1),('n_large',-1),('repetitions',100000),('seed',float('nan'))])
def test_sampling_input_bounds(command,field,value):
    spec={'n_small':25,'n_large':100,'repetitions':500,'seed':2026};spec[field]=value
    with pytest.raises((StudioError,ValueError)):command('job.plan',{'kind':'sampling','spec':spec})

def test_plan_exact_bytes_and_single_use(command):
    p=command('job.plan',{'kind':'sampling','spec':{'n_small':25,'n_large':100,'repetitions':50,'seed':2026}})
    with pytest.raises(StudioError):command('job.start',{'plan_id':p['id'],'plan_hash':'wrong','confirm':True})
    j=command('job.start',{'plan_id':p['id'],'plan_hash':p['hash'],'confirm':True});assert j['status']=='queued'
    with pytest.raises(StudioError):command('job.start',{'plan_id':p['id'],'plan_hash':p['hash'],'confirm':True})
    with pytest.raises(StudioError):command('project.update',{'question':'Changed?'})

def test_approval_scope_change(command,monkeypatch):
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF','1')  # a metadata plan needs the operator's opt-in
    p=command('job.plan',{'kind':'metadata','spec':{'query':'sampling','limit':4}})
    command('project.update',{'mode':'autonomous'})
    with pytest.raises(StudioError,match='scope or mode'):command('job.start',{'plan_id':p['id'],'plan_hash':p['hash'],'confirm':True})

def test_expiring_approval(store,project,command,monkeypatch):
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF','1')
    p=command('job.plan',{'kind':'metadata','spec':{'query':'sampling','limit':4}})
    store.mutate(project['id'],'expire',{},lambda tx:tx.update(p['id'],dict(p,expires_at='2000-01-01T00:00:00+00:00')))
    with pytest.raises(StudioError,match='expired'):command('job.start',{'plan_id':p['id'],'plan_hash':p['hash'],'confirm':True})

def test_no_unknown_commands_or_fields(command):
    with pytest.raises(StudioError):command('security.disable',{})
    with pytest.raises(StudioError):command('project.update',{'phase':12})
    with pytest.raises(StudioError):command('note.save',{'content':'X','privilege':'admin'})

def test_concurrent_writes(store,project):
    def write(i):return store.mutate(project['id'],'note',{},lambda tx:tx.record('note',{'n':i}),actor='operator')
    with ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(write,range(25)))
    assert len(store.snapshot(project['id'])['records'])==25
    assert store.verify()['events_verified']==26

def test_rollback_transaction(store,project):
    def fail(tx):tx.record('note',{'content':'not committed'});raise RuntimeError('failure')
    with pytest.raises(RuntimeError):store.mutate(project['id'],'bad',{},fail)
    assert not store.snapshot(project['id'])['records']

def test_hash_chain_detects_tamper(store,project,command):
    command('note.save',{'content':'original'})
    with store.connection() as c:c.execute("UPDATE events SET hash='broken' WHERE seq=1")
    with pytest.raises(StudioError,match='chain'):store.verify()

def test_backup_and_reopen(store,project,command,tmp_path):
    command('note.save',{'content':'Survives backup'})
    path=tmp_path/'backup.sqlite3';store.backup(path)
    target=tmp_path/'restored';target.mkdir();(target/'studio.sqlite3').write_bytes(path.read_bytes())
    second=Store(target);assert second.verify()['events_verified']==2
    assert second.snapshot(project['id'])['records'][0]['content']=='Survives backup'


def test_a_wrong_typed_project_phase_is_labelled_not_a_typeerror(store,project,command):
    """The project phase is owner-editable; comparing a non-int raised TypeError.

    assistance.record (and the other step guards) compared the request phase with
    p['phase'] or min()'d it, so an edited phase surfaced as an unlabelled
    TypeError. A damaged phase now reads as 0: the first step stays open and any
    later step is refused with the labelled locked_phase the guard already uses.
    """
    from backend.common import dumps
    with store.connection() as c:
        orig=c.execute('SELECT body FROM projects WHERE id=?',(project['id'],)).fetchone()['body']
        body=json.loads(orig); body['phase']={'wrong':1}
        c.execute('BEGIN');c.execute('UPDATE projects SET body=? WHERE id=?',(dumps(body),project['id']));c.commit()
    try:
        # Step 0 is always open, so a damaged phase must not crash here.
        row=command('assistance.record',{'phase':0,'kind':'hint'})
        assert row['assistance_type']=='hint'
        # A later step is still gated, and the refusal is labelled, not a TypeError.
        with pytest.raises(StudioError) as caught: command('assistance.record',{'phase':3,'kind':'hint'})
        assert caught.value.code=='locked_phase'
    finally:
        with store.connection() as c:
            c.execute('BEGIN');c.execute('UPDATE projects SET body=? WHERE id=?',(orig,project['id']));c.commit()

def test_attempt_and_document_records_missing_a_field_are_labelled(store,project,command):
    """Attempt and document records are owner-editable too.

    feedback.structural/external indexed a['phase'] and document.quote indexed
    doc['pages']/['filename']/['source_id']/['text_sha256'], so a record with a
    deleted field raised a raw KeyError instead of the stale_attempt refusal or a
    labelled document refusal. Found by deleting every stored field and running
    the commands that read it.
    """
    from backend.evidence import store_document
    from backend.common import dumps
    source=command('source.save',{'title':'A paper','url':'https://example.org/p','access':'full_text','passage':'P.','location':'p1'})
    att=command('attempt.save',{'phase':0,'content':'An explanation.'})
    doc=store.mutate(project['id'],'document',{},lambda tx: store_document(tx,{'source_id':source['id'],'filename':'d.txt','content_sha256':'a'*64,'pages':['Some page text.'],'rights':'Original test text; permitted local use.','parser':'fixture'}))['result']
    def drop(rid,field):
        with store.connection() as c:
            orig=c.execute('SELECT body FROM records WHERE id=?',(rid,)).fetchone()['body']
            body=json.loads(orig); body.pop(field,None)
            c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(dumps(body),rid));c.commit()
        return orig
    def restore(rid,orig):
        with store.connection() as c:
            c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(orig,rid));c.commit()
    orig=drop(att['id'],'phase')
    with pytest.raises(StudioError) as caught: command('feedback.structural',{'attempt_id':att['id']})
    assert caught.value.code=='stale_attempt'
    restore(att['id'],orig)
    orig=drop(doc['id'],'pages')
    with pytest.raises(StudioError) as caught:
        command('document.quote',{'document_id':doc['id'],'page':1,'start':0,'end':5,'quote':'Some ','interpretation':'Records the metric sentence.'})
    assert caught.value.code=='invalid_document'
    restore(doc['id'],orig)
    # The other fields may degrade instead of refusing, but none may raise unlabelled.
    for field in ('filename','source_id','text_sha256'):
        orig=drop(doc['id'],field)
        try:
            command('document.quote',{'document_id':doc['id'],'page':1,'start':0,'end':5,'quote':'Some ','interpretation':'Records the metric sentence.'})
        except StudioError:
            pass
        restore(doc['id'],orig)

def test_an_event_body_missing_its_chain_link_is_audit_corrupt_not_a_keyerror(store,project,command):
    """Deleting any other event field already reports audit_corrupt.

    The chain comparison read body['previous'] by index, so a body whose link was
    deleted raised a raw KeyError out of Store.verify() -- i.e. out of /health --
    instead of the labelled refusal every other damaged field produces.
    """
    command('note.save',{'content':'A note the app wrote.','kind':'research'})
    with store.connection() as c: row=c.execute('SELECT seq,body FROM events ORDER BY seq LIMIT 1').fetchone()
    body=json.loads(row['body']); assert 'previous' in body
    del body['previous']
    with store.connection() as c:
        c.execute('BEGIN');c.execute('UPDATE events SET body=? WHERE seq=?',(dumps(body),row['seq']));c.commit()
    with pytest.raises(StudioError) as caught: store.verify()
    assert caught.value.code=='audit_corrupt'

def test_a_damaged_record_body_is_named_not_a_json_traceback(store,project,command):
    """A body that is not JSON at all used to escape as a stray JSONDecodeError.

    Reading a record happens before verify_connection compares it with its recorded
    version, so the app could not even start: Runtime() -> Jobs() -> snapshot() ->
    json.loads(). Name the row with the store's own audit code instead, and refuse
    a body that is valid JSON but not an object the same way.
    """
    command('note.save',{'content':'A note the app wrote.','kind':'research'})
    note=next(r for r in store.snapshot(project['id'])['records'] if r['kind']=='note')
    for damaged in ("{not json", "[]"):
        with store.connection() as c:
            c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(damaged,note['id']));c.commit()
        with pytest.raises(StudioError) as caught:store.snapshot(project['id'])
        assert caught.value.code=='audit_corrupt'
        assert note['id'] in caught.value.message

def test_verify_detects_an_edited_record_body(store,project,command):
    """An edit outside the app must fail verification, not be reported as healthy.

    Every write stores the body it wrote as a version row, so a record whose body no
    longer matches its newest version was edited directly. The app's health claim is
    "accidental-edit detection", and a hand-edited record is the accidental edit this
    check exists for (the scope note still disclaims malicious-owner proof).
    """
    command('note.save',{'content':'A note the app wrote.','kind':'research'})
    assert store.verify()['integrity']=='ok'
    note=next(r for r in store.snapshot(project['id'])['records'] if r['kind']=='note')
    with store.connection() as c:
        c.execute('BEGIN');c.execute("UPDATE records SET body=? WHERE id=?",(dumps(dict(note,content='Edited outside the app.')),note['id']));c.commit()
    with pytest.raises(StudioError) as caught:store.verify()
    assert caught.value.code=='audit_corrupt' and note['id'] in caught.value.message
    # The audit chain still verifies on its own: this is the record check, not the chain.
    with store.connection() as c:
        c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(dumps(note),note['id']));c.commit()
    assert store.verify()['integrity']=='ok'

def test_symlink_data_root_refused(tmp_path):
    target=tmp_path/'target';target.mkdir();link=tmp_path/'link'
    try: link.symlink_to(target,target_is_directory=True)
    except OSError: pytest.skip('This test host cannot create symlinks.')
    with pytest.raises(StudioError):Store(link)

def test_unknown_future_schema_refused(tmp_path):
    s=Store(tmp_path/'home')
    with s.connection() as c:c.execute('PRAGMA user_version=99')
    with pytest.raises(StudioError):Store(tmp_path/'home')

def test_proposal_needs_recorded_failure(command):
    with pytest.raises(StudioError):command('candidate.propose',{'prompt':'Be more careful about every evidence decision.','hypothesis':'Improve quality','evidence_ids':[]})

def make_evaluation(store,project,command):
    # v0.3 requires a prospective, repeated independent comparison in addition
    # to the original public-regression fixture. All responses here are fixtures.
    from backend.improvement import compare_extended,evaluation_work
    cases=[{'claim':f'Field record {i} contains 20 observations.','access':'provided_material','passage':f'Field record {i}: n={20 if i%2 else 10}.','expected':'supported' if i%2 else 'contradicted','critical':i%2==0,'rationale':'Compare the claimed number with the field record.','source':'Explicit synthetic test fixture.'} for i in range(4)]
    suite=command('suite.create',{'name':'Prospective fixture','reviewer':'Test author','independence':'These fixtures test controller mechanics only, not actual blind scientific performance.','cases':cases})
    n=command('note.save',{'content':'The source was metadata, but the claim was treated as verified.'})
    cand=command('candidate.propose',{'prompt':'Inspect actual passages and scope. Metadata is never enough. Return the exact requested JSON.','hypothesis':'Explicit access-level reasoning reduces false support.','evidence_ids':[n['id']]})
    rows=[{'variant':v,'case_id':c['id'],'decision':c['expected'] if v=='candidate' else 'supported','valid':True,'repeat':r,'corpus':corpus} for v,c,r,corpus in evaluation_work(suite,2)]
    result=compare_extended(rows,cand,suite,2)
    ev=store.mutate(project['id'],'test_evaluation',{},lambda tx:tx.record('evaluation',result),actor='controller')['result']
    return cand,ev

def test_promote_and_rollback_exact_candidate(store,project,command):
    c,ev=make_evaluation(store,project,command)
    command('candidate.promote',{'candidate_id':c['id'],'evaluation_id':ev['id'],'candidate_hash':c['hash'],'evaluation_hash':ev['hash'],'reason':'The fixed comparison improves while passing all safety fixtures.','acknowledge_public_tests':True})
    assert store.snapshot(project['id'])['project']['active_policy']==c['id']
    command('candidate.rollback',{'reason':'A new regression appeared in use.'})
    assert store.snapshot(project['id'])['project']['active_policy'] is None

@pytest.mark.parametrize('field,value',[('candidate_hash','bad'),('evaluation_hash','bad'),('acknowledge_public_tests',False)])
def test_promotion_guard(store,project,command,field,value):
    c,ev=make_evaluation(store,project,command)
    d={'candidate_id':c['id'],'evaluation_id':ev['id'],'candidate_hash':c['hash'],'evaluation_hash':ev['hash'],'reason':'The comparison passes the checks.','acknowledge_public_tests':True};d[field]=value
    with pytest.raises(StudioError):command('candidate.promote',d)

def test_evaluator_ties_do_not_promote():
    rows=[{'variant':v,'case_id':c['id'],'decision':c['expected'],'valid':True} for c in CASES for v in ('baseline','candidate')]
    assert not compare(rows,'a','b','c')['eligible']

def test_evaluator_missing_duplicate_coverage():
    rows=[{'variant':v,'case_id':c['id'],'decision':c['expected'],'valid':True} for c in CASES for v in ('baseline','candidate')]
    with pytest.raises(StudioError):compare(rows[:-1],'a','b','c')
    rows[1]=rows[0]
    with pytest.raises(StudioError):compare(rows,'a','b','c')

def test_learner_score_requires_named_rationale(command):
    with pytest.raises(StudioError):command('assessment.save',{'task':'Transfer task','answer':'My answer','assistance':'none declared','confidence':60,'score':4})
    a=command('assessment.save',{'task':'Transfer task','answer':'My answer','assistance':'hint','confidence':60})
    assert a['score'] is None and 'not certification' in a['verification']
