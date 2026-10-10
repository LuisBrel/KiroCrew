import pytest
from backend import learning as l
from backend.common import StudioError


def mutate(store,p,fn,d):return store.mutate(p['id'],'practice.test',d,lambda tx:fn(tx,d))['result']

def start(store,p,mid='arithmetic'):return mutate(store,p,l.start,{'module_id':mid,'override_reason':'Explicit test and prerequisite verification outside this task.'})

def answer(store,p,task,value,confidence=50):return mutate(store,p,l.answer,{'practice_id':task['id'],'answer':value,'reasoning':'I choose the rule and check it against the given values.','confidence':confidence,'external_assistance':'none declared'})


def test_all_modules_have_nontrivial_instruction():
    assert l.validate_graph()
    assert len(l.MODULES)==24
    assert all(len(m['lesson'].split())>=130 for m in l.MODULES)
    assert all(m['worked_example'] and m['references'] and m['self_check'] for m in l.MODULES)

@pytest.mark.parametrize('modules',[[{'id':'a','prerequisites':['a']}],[{'id':'a','prerequisites':['missing']}],[{'id':'a','prerequisites':[]},{'id':'a','prerequisites':[]}]])
def test_invalid_prereq_graph(modules):
    with pytest.raises(StudioError):l.validate_graph(modules)

@pytest.mark.parametrize('mid',list(l.BY_ID))
def test_every_module_generates_and_scores_a_problem(store,project,mid):
    task=start(store,project,mid);q=l.problem(mid,task['seed'])
    assert 'answer' not in task['problem'] and 'solution' not in task['problem']
    value=q['answer'] if q['type']=='choice' else str(q['answer'])
    result=answer(store,project,task,value)
    assert result['correct'] and not result['assisted'] and result['review_due']
    with pytest.raises(StudioError):answer(store,project,task,value)


def test_a_wrong_typed_assistance_field_still_records_help(store,project):
    """The stored practice record's assistance list is owner-editable.

    A record whose assistance is not a list made help_task raise TypeError on the
    membership test and then AttributeError on .append, so recording help failed
    with an unlabelled server error instead of recording the assistance. Found by
    sweeping stored record fields and then running the commands that read them.
    """
    from backend.common import dumps
    task=start(store,project)
    with store.connection() as c:
        c.execute('BEGIN')
        c.execute('UPDATE records SET body=? WHERE id=?',(dumps(dict(task,assistance={'wrong':1})),task['id']))
        c.commit()
    out=mutate(store,project,l.help_task,{'practice_id':task['id'],'level':'hint'})
    assert out['assistance_recorded'] is True
    reloaded=next(r for r in store.snapshot(project['id'])['records'] if r['id']==task['id'])
    assert reloaded['assistance']==['hint']

def test_an_unknown_module_id_in_a_stored_task_is_refused_not_a_keyerror(store,project):
    """Indexing BY_ID with the stored module_id raised a raw KeyError.

    The store is owner-editable, so a practice record can name a module that is not
    in the curriculum (or hold a non-string). help_task and answer then failed with
    an unlabelled server error instead of the curriculum-changed refusal this path
    already uses for a changed module hash.
    """
    from backend.common import dumps
    for bad_id in ('not-a-module',['wrong'],12345):
        task=start(store,project)
        with store.connection() as c:
            c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(dumps(dict(task,module_id=bad_id)),task['id']));c.commit()
        with pytest.raises(StudioError) as caught:
            mutate(store,project,l.help_task,{'practice_id':task['id'],'level':'hint'})
        assert caught.value.code=='curriculum_changed'
        with pytest.raises(StudioError) as caught:
            mutate(store,project,l.answer,{'practice_id':task['id'],'answer':'1','reasoning':'because','confidence':50,'external_assistance':'none declared'})
        assert caught.value.code=='curriculum_changed'

def test_help_and_lesson_access_cannot_be_erased(store,project):
    task=start(store,project);q=l.problem('arithmetic',task['seed'])
    mutate(store,project,l.help_task,{'practice_id':task['id'],'level':'hint'})
    mutate(store,project,l.module_access,{'module_id':'arithmetic','kind':'lesson'})
    result=answer(store,project,task,str(q['answer']))
    assert result['assisted'] and set(result['assistance'])=={'hint','lesson'}


def test_prereq_refusal_and_override_do_not_award_credit(store,project):
    with pytest.raises(StudioError):mutate(store,project,l.start,{'module_id':'standard-error'})
    task=start(store,project,'standard-error');assert task['prerequisites_at_start']
    with store.connection() as c:
        from backend.store import Tx
        assert all(s['unassisted_correct_checks']==0 for s in l.state(Tx(c,project['id']))['modules'])


def test_unchanged_task_is_not_duplicated(store,project):
    task=start(store,project);assert start(store,project)['id']==task['id']

@pytest.mark.parametrize('raw',['1/0','NaN','Infinity','__import__("os")','2**9999999','1e99999'])
def test_numeric_inputs_never_execute_or_overflow(store,project,raw):
    task=start(store,project)
    with pytest.raises(StudioError):answer(store,project,task,raw)


def test_wrong_confident_response_has_explanatory_feedback(store,project):
    task=start(store,project);result=answer(store,project,task,'-999',95)
    assert not result['correct'] and 'confidence' in result['diagnostic'] and result['solution']


def test_stale_curriculum_refuses_grading(store,project,monkeypatch):
    task=start(store,project);old=l.BY_ID['arithmetic'];monkeypatch.setitem(l.BY_ID,'arithmetic',{**old,'lesson':'changed'})
    with pytest.raises(StudioError):answer(store,project,task,'10')
    assert mutate(store,project,l.withdraw,{'practice_id':task['id'],'reason':'Curriculum changed.'})['status']=='withdrawn'


def test_portfolio_tracks_cross_project_checks_without_imported_or_assisted_credit(store,project,command):
    import uuid,json
    from backend.learning import portfolio,BY_ID
    from backend.common import digest
    from backend.store import Tx
    from backend.engine import Engine
    other=store.create('Another study','An unrelated question.','computational','portfolio-other')['project']
    def outcome(tx,assisted=False):
        return tx.record('practice_outcome',{'module_id':'arithmetic','module_hash':digest(BY_ID['arithmetic']),'correct':True,'assisted':assisted,'reasoning':'PRIVATE not returned by rollup'})
    store.mutate(project['id'],'fixture',{},outcome)
    store.mutate(other['id'],'fixture',{},lambda tx:outcome(tx,True))
    store.mutate(other['id'],'fixture-import',{},lambda tx:tx.record('imported_record',{'original':{'kind':'practice_outcome','correct':True}}))
    with store.connection() as c:
        tx=Tx(c,project['id']);tx.project();result=portfolio(tx)
    row=next(m for m in result['modules'] if m['module_id']=='arithmetic')
    assert row['attempts']==2 and row['project_count']==2 and row['unassisted_correct_checks']==1 and row['assisted_checks']==1
    assert 'PRIVATE' not in json.dumps(result)
    from backend.lifecycle import delete_preview,erase_project
    Engine(store).command(other['id'],'project.archive',{'reason':'Erase the unrelated practice example.'},expected=store.project_get(other['id'])['revision'],key=uuid.uuid4().hex)
    preview=delete_preview(store,other['id'])
    erase_project(store,{'project_id':other['id'],'preview_hash':preview['hash'],'revision':preview['revision'],'confirm_title':other['title'],'confirm':True})
    with store.connection() as c:result=portfolio(Tx(c,project['id']))
    row=next(m for m in result['modules'] if m['module_id']=='arithmetic');assert row['attempts']==1 and row['project_count']==1
