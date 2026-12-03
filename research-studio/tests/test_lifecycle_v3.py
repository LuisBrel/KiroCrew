import importlib.util
import json,os,sqlite3
from pathlib import Path
import pytest
from backend.common import StudioError
from backend.store import Store
from backend.lifecycle import archive_project,restore_project,delete_preview,erase_project,retention_preview,recover_erasure
from backend.backup_crypto import seal,unseal


def archived(store, project):
    store.mutate(project['id'],'project.archive',{'reason':'Research is archived.'}, lambda tx:archive_project(tx,{'reason':'Research is archived.'}))
    return delete_preview(store,project['id'])


def erase(store, preview):
    return erase_project(store,{'project_id':preview['project_id'],'preview_hash':preview['hash'],'revision':preview['revision'],'confirm_title':preview['title'],'confirm':True})


def test_keyset_pages_are_complete_nonoverlapping(store,project):
    for i in range(231): store.mutate(project['id'],'seed',{},lambda tx:tx.record('note',{'n':i}))
    result=[];before=None;revision=store.project_get(project['id'])['revision']
    while True:
        page=store.record_page(project['id'],kind='note',before=before,limit=17,revision=revision)
        result.extend(page['records']);before=page['next_before']
        if before is None:break
    assert len({r['id'] for r in result})==231
    assert [r['n'] for r in result]==list(reversed(range(231)))
    snap=store.snapshot(project['id'],window=10)
    assert snap['truncated'] and len(snap['records'])==10 and snap['record_counts']['note']==231


def test_stale_page_rejected(store,project,command):
    rev=store.project_get(project['id'])['revision'];command('note.save',{'content':'New record.'})
    with pytest.raises(StudioError,match='changed'):store.record_page(project['id'],revision=rev)


def test_erasure_removes_project_private_receipts_history_and_workspace(store,project,command):
    command('note.save',{'content':'Private sensitive research note.'})
    other=store.create('Other','A separate question.','mathematical','other-project')['project']
    p=archived(store,project);assert erase(store,p)['workspace_cleanup_confirmed']
    assert not store.workspace(project['id']).exists()
    assert store.project_get(other['id'])['id']==other['id']
    with store.connection() as c:
        for table in ('projects','records','events','requests','record_versions'):
            assert 'Private sensitive' not in str([tuple(x) for x in c.execute('SELECT * FROM '+table)])
    store.verify()


def test_delete_preview_stale_on_workspace_edit(store,project):
    p=archived(store,project)
    (store.workspace(project['id'])/'PROJECT.md').write_text('Changed after preview.')
    with pytest.raises(StudioError):erase(store,p)
    assert store.project_get(project['id'])


def test_delete_refuses_links_and_never_follows_them(store,project,tmp_path):
    target=tmp_path/'outside';target.write_text('keep me')
    try: (store.workspace(project['id'])/'external').symlink_to(target)
    except OSError: pytest.skip('This test host cannot create symlinks.')
    with pytest.raises(StudioError,match='links'):archived(store,project)
    assert target.read_text()=='keep me'


def test_crash_before_database_commit_restores_staged_workspace(store,project):
    root=store.root/'.erasing';root.mkdir()
    os.rename(store.workspace(project['id']),root/project['id'])
    assert recover_erasure(store)['recovered'][0]['action']=='restored uncommitted move'
    assert store.workspace(project['id']).exists()


@pytest.mark.skipif(importlib.util.find_spec('cryptography') is None, reason='optional cryptography dependency not installed')
def test_crypto_roundtrip_randomness_tamper_wrong_password():
    plain=b'private project data';pw='four unrelated words and 47'
    a=seal(plain,pw);b=seal(plain,pw)
    assert a!=b and plain not in a and unseal(a,pw)==plain
    for bad in (a[:-1],a+b'X',a[:30]+bytes([a[30]^1])+a[31:]):
        with pytest.raises(StudioError):unseal(bad,pw)
    with pytest.raises(StudioError):unseal(a,'a different passphrase entirely')


@pytest.mark.skipif(importlib.util.find_spec('cryptography') is None, reason='optional cryptography dependency not installed')
def test_encrypted_backup_restore_actually_reopens(store,project,command,tmp_path):
    from tools.data import encrypted_backup,encrypted_restore
    command('note.save',{'content':'Keep this private content.'})
    dst=tmp_path/'backup.rsenc';restored=tmp_path/'restored';pw='four unrelated words 739'
    encrypted_backup(store.root,dst,pw);encrypted_restore(dst,restored,pw)
    s=Store(restored);snap=s.snapshot(project['id'])
    assert snap['records'][0]['content']=='Keep this private content.'
    assert snap['project']['phase']==0 and snap['project']['gates']=={}
    s.verify()
