import json,hashlib,sqlite3,uuid
import pytest
from backend.common import StudioError,digest,dumps,now
from backend.store import Store
from backend.lock import ProcessLock
from backend.lifecycle import delete_preview,retire_unattributed_receipts


def downgrade_schema_only(store):
    with store.connection() as c:
        c.execute('DROP INDEX IF EXISTS requests_project')
        c.execute('ALTER TABLE requests DROP COLUMN project_id')
        c.execute('PRAGMA user_version=1')


def test_v1_authority_reset_is_atomic_and_history_is_retained(store,project,command):
    a=command('attempt.save',{'phase':0,'content':'An earlier learning attempt with an operational question.'})
    f=command('feedback.structural',{'attempt_id':a['id']})
    command('step.advance',{'attempt_id':a['id'],'feedback_id':f['id'],'reflection':'I reviewed this previous first-step answer.','acknowledge':True})
    def old_policy(tx):
        c=tx.record('candidate',{'prompt':'old public-only promoted fixture','hash':'not a real signature'})
        p=tx.project();p['active_policy']=c['id'];p['canary_remaining']=2;tx.set_project(p)
    store.mutate(project['id'],'fixture-old-promotion',{},old_policy)
    downgrade_schema_only(store)
    migrated=Store(store.root);p=migrated.project_get(project['id'])
    assert p['phase']==0 and p['gates']=={} and p['active_policy'] is None
    history=migrated.snapshot(project['id'])['records']
    assert any(r['id']==a['id'] for r in history)
    reviews=[r for r in history if r['kind']=='upgrade_review'];assert len(reviews)==1 and reviews[0]['previous']['phase']==1
    assert Store(store.root).snapshot(project['id'])==migrated.snapshot(project['id'])
    migrated.verify()


def test_upgrade_refuses_while_controller_lock_is_held(store,project):
    downgrade_schema_only(store)
    with ProcessLock(store.root):
        with pytest.raises(StudioError,match='Another controller'):Store(store.root)
        with store.connection() as c:assert c.execute('PRAGMA user_version').fetchone()[0]==1
    assert Store(store.root).verify()['integrity']=='ok'


def test_unattributed_receipt_can_be_retired_without_replaying_old_request(store,project,command):
    payload={'content':'Unattributed private response.'};key='legacy-key'
    command('note.save',payload,key=key)
    with store.connection() as c:
        c.execute('UPDATE requests SET project_id=NULL,response=? WHERE key=?',(dumps({'result':{'content':'UNATTRIBUTED SENSITIVE RESPONSE'}}),key))
    command('project.archive',{'reason':'Explicit archive before local erasure.'})
    with pytest.raises(StudioError,match='Legacy request'):delete_preview(store,project['id'])
    with ProcessLock(store.root):
        assert retire_unattributed_receipts(store,True)['retired_responses']==1
    assert delete_preview(store,project['id'])['project_id']==project['id']
    # The old key remains unavailable; redaction must never make it executable again.
    with pytest.raises(StudioError,match='not replayed'):
        command('note.save',payload,key=key)
    with store.connection() as c:assert 'SENSITIVE' not in c.execute('SELECT response FROM requests WHERE key=?',(key,)).fetchone()[0]


def test_focus_window_retains_an_old_selected_attempt_and_practice(store,project,command):
    old=command('attempt.save',{'phase':0,'content':'Original attempt with an operational outcome.'})
    task=command('practice.start',{'module_id':'arithmetic'})
    for i in range(35):
        store.mutate(project['id'],'fixture-history',{},lambda tx,i=i:(tx.record('attempt',{'phase':1,'content':str(i)}),tx.record('practice',{'module_id':'fractions','status':'answered'}))[0])
    snap=store.snapshot(project['id'],window=3,focus_phase=0,focus_module='arithmetic')
    assert {old['id'],task['id']} <= {r['id'] for r in snap['records']}
    assert len(snap['records'])<=10 and snap['truncated']


def test_new_protocol_marks_prior_screening_stale(store,project,command):
    source=command('source.save',{'title':'Screening sample','url':'https://example.org/source','access':'abstract','passage':'A candidate paper describes two groups.','location':'Abstract'})
    p=command('protocol.save',{'content':'Select studies describing two groups.','primary_outcome':'Selection count','stopping_rule':'Screen the fixed set.'})
    command('screening.save',{'source_id':source['id'],'protocol_id':p['id'],'stage':'title_abstract','decision':'include','reason':'The abstract matches the explicit two-group criterion.','reviewer':'Fixture reviewer'})
    command('protocol.save',{'content':'Amended protocol: only three-group studies qualify.','primary_outcome':'Selection count','stopping_rule':'Rescreen the fixed set.'})
    from backend.evidence import screening_summary
    from backend.store import Tx
    with store.connection() as c:summary=screening_summary(Tx(c,project['id']))
    assert summary['rows'][0]['stale'] and summary['rows'][0]['decision']=='unresolved'


def test_new_backup_captures_v1_without_migrating_or_resetting_it(store,project,command,tmp_path):
    from tools.data import backup
    import io,zipfile
    attempt=command('attempt.save',{'phase':0,'content':'Preserve the pre-upgrade rollback state.'})
    feedback=command('feedback.structural',{'attempt_id':attempt['id']})
    command('step.advance',{'attempt_id':attempt['id'],'feedback_id':feedback['id'],'reflection':'I inspected the complete first-step response.','acknowledge':True})
    before=store.project_get(project['id'])
    downgrade_schema_only(store)
    target=tmp_path/'v1-backup.zip'
    backup(store.root,target)
    with sqlite3.connect(store.db) as c:
        assert c.execute('PRAGMA user_version').fetchone()[0]==1
        assert json.loads(c.execute('SELECT body FROM projects').fetchone()[0])['phase']==before['phase']==1
        assert 'project_id' not in {r[1] for r in c.execute('PRAGMA table_info(requests)')}
    with zipfile.ZipFile(target) as z:
        db=tmp_path/'backup.sqlite3';db.write_bytes(z.read('studio.sqlite3'))
    with sqlite3.connect(db) as c:assert c.execute('PRAGMA user_version').fetchone()[0]==1


def test_backup_refuses_symlinked_workspace_root(store,project,tmp_path):
    from tools.data import backup
    import shutil
    # Replace the entire projects root, not merely a leaf inside it.
    shutil.rmtree(store.root/'projects')
    outside=tmp_path/'outside-root';outside.mkdir();(outside/'private.txt').write_text('NOT FOR BACKUP')
    try: (store.root/'projects').symlink_to(outside,target_is_directory=True)
    except OSError: pytest.skip('This test host cannot create symlinks.')
    with pytest.raises(StudioError,match='symlinks'):backup(store.root,tmp_path/'unsafe.zip')
    assert not (tmp_path/'unsafe.zip').exists()
