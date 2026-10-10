import json,io,zipfile,uuid
import pytest
from backend.common import StudioError,digest
from backend.engine import Engine
from backend.exports import archive_import,project_zip
from backend.store import Store


def apply(store,pid,payload):
    return Engine(store).command(pid,'archive.adopt',payload,expected=store.project_get(pid)['revision'],key=uuid.uuid4().hex)


def archive_for(store,pid):
    with zipfile.ZipFile(io.BytesIO(project_zip(store,pid,True))) as z:return json.loads(z.read('private-snapshot.json'))


def seed(command):
    source=command('source.save',{'title':'Historical source','url':'https://example.org/source','access':'full_text','passage':'A previously inspected statement.','location':'Page 1'})
    claim=command('claim.save',{'statement':'A historical statement.','source_ids':[source['id']],'run_ids':[],'limitations':'Limited evidence from the historical source.'})
    paper=command('manuscript.save',{'section':'results','content':'An earlier draft based on a historical source.','claim_ids':[claim['id']]})
    return source,claim,paper


def test_archive_can_be_selectively_adopted_without_importing_authority(store,project,command):
    source,claim,paper=seed(command);body=archive_for(store,project['id']);pid=archive_import(store,body,'adoption')['result']['project_id']
    engine=Engine(store);payload={'original_ids':[paper['id'],claim['id'],source['id']],'reason':'I inspected these historical materials and will recheck the evidence before use.','confirm':True}
    first=apply(store,pid,payload)['result'];second=apply(store,pid,payload)['result']
    assert first['mapping']==second['mapping']
    snap=store.snapshot(pid);assert snap['project']['phase']==0 and not snap['project']['active_policy']
    new_source=store.record_get(pid,first['mapping'][source['id']]);assert new_source['access']=='metadata' and not new_source['passage']
    new_claim=store.record_get(pid,first['mapping'][claim['id']]);assert new_claim['source_ids']==[new_source['id']]
    new_paper=store.record_get(pid,first['mapping'][paper['id']]);assert new_paper['claim_ids']==[new_claim['id']]
    assert 'not validated' in new_paper['status']


def test_missing_adoption_dependency_rolls_back_all_selected_records(store,project,command):
    source,claim,paper=seed(command);pid=archive_import(store,archive_for(store,project['id']),'rollback-import')['result']['project_id']
    before=store.snapshot(pid)
    with pytest.raises(StudioError,match='referenced'):
        apply(store,pid,{'original_ids':[paper['id'],source['id']],'reason':'This lacks the required claim and must fail as a whole transaction.','confirm':True})
    assert store.snapshot(pid)==before


def test_duplicate_archive_ids_are_refused_before_creation(store,project,command):
    source,_,_=seed(command);body=archive_for(store,project['id']);body['snapshot']['records'].append(source);body['snapshot_hash']=digest(body['snapshot'])
    with pytest.raises(StudioError,match='duplicate'):archive_import(store,body,'bad-archive')
    assert len(store.projects())==1


def test_an_imported_record_without_its_original_identity_is_refused(store,project,command):
    """The imported_record body is owner-editable.

    adopt built its original-id index with r['original'].get('id'), so an archive
    record whose original was deleted (or left as a non-object, or without a
    kind) raised an unlabelled KeyError/AttributeError instead of a labelled
    refusal. Every damaged archive now names the fault.
    """
    seed(command);body=archive_for(store,project['id']);pid=archive_import(store,body,'damaged-original')['result']['project_id']
    rec=next(r for r in store.snapshot(pid)['records'] if r['kind']=='imported_record')
    with store.connection() as c:
        c.execute('BEGIN');c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps({k:v for k,v in rec.items() if k!='original'}),rec['id']));c.commit()
    with pytest.raises(StudioError) as caught: apply(store,pid,{'original_ids':['missing'],'reason':'adopting a reviewed historical record.','confirm':True})
    assert caught.value.code=='damaged_import'

def test_historical_experiment_never_becomes_new_completed_run(store,project,command):
    run=store.mutate(project['id'],'fixture',{},lambda tx:tx.record('run',{'tool':'fixture','status':'completed','input':{},'output':{'value':42},'limitations':'Historical fixture only.'}))['result']
    pid=archive_import(store,archive_for(store,project['id']),'old-run')['result']['project_id']
    result=apply(store,pid,{'original_ids':[run['id']],'reason':'Keep this observation but explicitly rerun the experiment before relying on it.','confirm':True})['result']
    new=store.record_get(pid,result['adopted_ids'][0]);assert new['kind']=='investigation' and 'NOT executed' in new['content']
    assert not any(r['kind']=='run' for r in store.snapshot(pid)['records'])
