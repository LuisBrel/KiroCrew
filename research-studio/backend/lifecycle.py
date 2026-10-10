"""Opt-in data lifecycle. No background deletion and no native-session teardown.

Erasure is two-stage: archive, then approve a preview tied to the exact project
revision and workspace inventory. A tombstone records no title/content. Database
secure_delete and WAL truncation are best efforts, NOT secure media erasure.
"""
from __future__ import annotations
import hashlib
import os
import shutil
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .common import StudioError, digest, fields, integer, now, require, safe_id, text
from .admission import require_quiescent
from .store import Store, Tx


def archive_project(tx: Tx, data: dict) -> dict:
    fields(data, {'reason'}, {'reason'})
    require_quiescent(tx)
    p=tx.project()
    require(not p.get('archived_at'), 'already_archived', 'Project is already archived.',409)
    p.update(archived_at=now(), archive_reason=text(data['reason'], 'reason', 5000), phase=p['phase'])
    tx.set_project(p)
    return {'archived_at':p['archived_at'], 'notice':'Data retained. No native folders or sessions were changed.'}


def restore_project(tx: Tx, data: dict) -> dict:
    fields(data, set())
    p=tx.project()
    require(p.get('archived_at'), 'not_archived', 'Project is not archived.',409)
    p.pop('archived_at'); p.pop('archive_reason', None)
    # Paused jobs remain paused; none is automatically resumed.
    tx.set_project(p)
    return {'restored':True}


def _inventory(path: Path) -> list[dict]:
    """Only original managed workspace, without following any link or special file."""
    if not path.exists(): return []
    require(not path.is_symlink(), 'unsafe_workspace','Workspace is a symlink.',409)
    items=[]; size=0
    for root, dirs, files in os.walk(path, followlinks=False):
        for name in sorted(dirs+files):
            p=Path(root)/name; s=p.lstat()
            require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode), 'unsafe_workspace',
                    'Erasure refuses workspace links and special files. Inspect them first.',409)
            if stat.S_ISREG(s.st_mode): size+=s.st_size
            require(len(items)<10000 and size<=2_000_000_000, 'workspace_limit','Workspace exceeds managed-erasure limits.',409)
            items.append({'path':p.relative_to(path).as_posix(),'bytes':s.st_size if p.is_file() else 0,'mtime_ns':s.st_mtime_ns,'inode':s.st_ino,'type':'file' if p.is_file() else 'directory'})
    return sorted(items,key=lambda r:r['path'])


def delete_preview(store: Store,pid: str) -> dict:
    p=store.project_get(pid)
    with store.connection() as c:
        tx=Tx(c,pid); require_quiescent(tx)
        unknown=c.execute("SELECT COUNT(*) FROM requests WHERE project_id IS NULL AND COALESCE(json_extract(response,'$._retired_receipt'),0)!=1").fetchone()[0]
        require(unknown==0,'unattributed_receipts','Legacy request receipts cannot be attributed safely. Inspect and explicitly retire them with the stopped-controller data tool before erasure.',409)
        require(p.get('archived_at'), 'archive_first','Archive the project before previewing permanent deletion.',409)
        count=c.execute('SELECT COUNT(*) FROM records WHERE project_id=?',(pid,)).fetchone()[0]
    inventory=_inventory(store.workspace(pid))
    plan={'project_id':pid, 'revision':p['revision'], 'title':p['title'],
          'workspace':str(store.workspace(pid)), 'workspace_hash':digest(inventory),
          'records':count, 'files':sum(r['type']=='file' for r in inventory),
          'native_binding_preserved':p.get('binding',{}),
          'notice':'Deletes this local project, history, learner records and workspace. Existing native sessions, external exports and backups are NOT erased. No secure-media-erasure guarantee.'}
    return {**plan,'hash':digest(plan)}


def erase_project(store: Store, data: dict) -> dict:
    fields(data, {'project_id','preview_hash','revision','confirm_title','confirm'}, {'project_id','preview_hash','revision','confirm_title','confirm'})
    pid=safe_id(data['project_id']); require(data['confirm'] is True,'confirmation_required','Explicit deletion confirmation required.')
    integer(data['revision'],'revision',0,10**9)
    preview=delete_preview(store,pid)
    require(data['preview_hash']==preview['hash'] and data['revision']==preview['revision'], 'stale_deletion','Project or workspace changed. Preview deletion again.',409)
    require(data['confirm_title']==preview['title'], 'confirmation_required','Type the exact project title.')
    workspace=store.workspace(pid); trash=store.root/'.erasing'
    require(not trash.is_symlink(), 'unsafe_workspace','Erasure staging path is a symlink.')
    trash.mkdir(exist_ok=True,mode=0o700)
    staged=trash/pid
    require(not staged.exists() and not staged.is_symlink(), 'erasure_pending','An earlier erasure is pending cleanup; use the recovery tool.',409)
    moved=False
    with store.connection() as c:
        c.execute('BEGIN IMMEDIATE')
        try:
            tx=Tx(c,pid); p=tx.project(); require_quiescent(tx)
            require(p.get('archived_at') and p['revision']==data['revision'], 'stale_deletion','Project changed; preview again.',409)
            require(digest(_inventory(workspace))==preview['workspace_hash'],'stale_deletion','Workspace changed; preview again.',409)
            if workspace.exists():
                try: os.rename(workspace,staged)
                except OSError as exc:
                    raise StudioError('workspace_in_use','The project folder could not be moved. Close programs or KiroCrew sessions using it, then preview again.',409) from exc
                moved=True
            c.execute('DELETE FROM record_versions WHERE id IN (SELECT id FROM records WHERE project_id=?)',(pid,))
            c.execute('DELETE FROM records WHERE project_id=?',(pid,))
            c.execute('DELETE FROM events WHERE project_id=?',(pid,))
            c.execute('DELETE FROM requests WHERE project_id=?',(pid,))
            c.execute('DELETE FROM projects WHERE id=?',(pid,))
            c.execute('INSERT INTO deletions VALUES(?,?)',(pid,now()))
            c.commit()
        except BaseException:
            c.rollback()
            if moved: os.rename(staged,workspace)
            raise
    cleanup=True
    if moved:
        try: shutil.rmtree(staged)
        except OSError: cleanup=False
    with store.connection() as c: c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    return {'deleted':True, 'project_id':pid, 'workspace_cleanup_confirmed':cleanup,
            'notice':'Native sessions, exports and backups were not deleted. Inspect .erasing if cleanup is pending.'}


def recover_erasure(store: Store) -> dict:
    """Stopped-controller crash recovery. Restore uncommitted moves; finish tombstones."""
    root=store.root/'.erasing'
    require(not root.is_symlink(),'unsafe_workspace','Invalid erasure directory.')
    recovered=[]
    if not root.exists(): return {'recovered':[]}
    for p in root.iterdir():
        pid=safe_id(p.name); require(not p.is_symlink() and p.is_dir(),'unsafe_workspace','Invalid staged workspace.')
        with store.connection() as c:
            live=c.execute('SELECT 1 FROM projects WHERE id=?',(pid,)).fetchone()
            gone=c.execute('SELECT 1 FROM deletions WHERE id=?',(pid,)).fetchone()
        if live:
            dest=store.workspace(pid); require(not dest.exists(),'recovery_conflict','Live and staged workspace both exist.',409)
            os.rename(p,dest); recovered.append({'id':pid,'action':'restored uncommitted move'})
        elif gone:
            _inventory(p); shutil.rmtree(p); recovered.append({'id':pid,'action':'finished committed erasure'})
        else:
            require(False,'recovery_unknown','Unknown staged workspace; manual inspection required.',409)
    return {'recovered':recovered}


def retention_preview(store: Store, days: int) -> dict:
    integer(days,'retention days',1,3650)
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    selected=[]
    for p in store.projects():
        if p.get('archived_at') and datetime.fromisoformat(p['archived_at'])<cutoff:
            selected.append({'id':p['id'],'title':p['title'],'archived_at':p['archived_at']})
    return {'days':days,'eligible':selected,'automatic_deletion':False,
            'notice':'Each project still needs a fresh exact deletion preview and confirmation.'}


def retire_unattributed_receipts(store: Store, confirm: bool) -> dict:
    """Stopped-controller maintenance: remove unknown response CONTENT, retain keys.

    Keeping request hashes prevents a retried old request from doing work again.
    No user project is guessed as the owner of a malformed or foreign receipt.
    """
    require(confirm is True,'confirmation_required','Explicitly confirm retiring unattributed response bodies.')
    with store.connection() as c:
        c.execute('BEGIN IMMEDIATE')
        rows=c.execute("SELECT key FROM requests WHERE project_id IS NULL AND COALESCE(json_extract(response,'$._retired_receipt'),0)!=1").fetchall()
        for row in rows:
            c.execute('UPDATE requests SET response=? WHERE key=?',('{"_retired_receipt":true,"notice":"Legacy response retired by operator; no replay authorized."}',row['key']))
        c.commit();c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    return {'retired_responses':len(rows),'notice':'Request keys and hashes retained; old requests are refused, never replayed. This is not secure media erasure.'}
