"""R14 regressions: UTF-8 reads off a cp1252 locale, lost-root recovery, manuscript
window, long archived notes, a held workspace folder, and the job.start launch check."""
import ast
import asyncio
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import zipfile

import pytest

from backend.common import StudioError
from backend.engine import Engine
from backend.exports import archive_import, project_zip
from backend.lifecycle import archive_project, delete_preview, erase_project
from backend.native import NativeBinder
from backend import lifecycle
from tests.test_adapters import NativeFixture, team_folders

ROOT = Path(__file__).resolve().parents[1]


def test_backend_imports_without_utf8_mode():
    """On Windows the default code page cannot decode curriculum/*.json; UTF-8 mode hid it."""
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONUTF8'}
    done = subprocess.run([sys.executable, '-X', 'utf8=0', '-B', '-c',
                           'import backend.engine, backend.learning, backend.api; print("ok")'],
                          cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]


def test_backend_text_reads_name_their_encoding():
    missing = []
    for path in sorted((ROOT / 'backend').glob('*.py')):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ('read_text', 'write_text')
                    and 'encoding' not in {k.arg for k in node.keywords}):
                missing.append(f'{path.name}:{node.lineno}')
    assert not missing


class LostRootReply(NativeFixture):
    async def request(self, method, path, data=None):
        result = await super().request(method, path, data)
        if method == 'POST' and path == '/api/chat/folders' and data.get('project_dir') == '':
            raise StudioError('dispatch_unknown', 'Root create response lost.', 503)
        return result


def _pending(store, project, transport):
    with pytest.raises(StudioError, match='response lost'):
        asyncio.run(NativeBinder(store).bind(project['id'], transport))
    assert store.snapshot(project['id'])['project']['binding'] == {'root_create_pending': True}


def _root_posts(transport):
    return [c for c in transport.calls if c[0] == 'POST' and c[1] == '/api/chat/folders' and c[2].get('project_dir') == '']


def test_pending_root_with_no_folder_left_still_refuses_and_never_reposts(store, project):
    t = LostRootReply()
    _pending(store, project, t)
    t.folders.clear()  # the lost POST never landed
    with pytest.raises(StudioError) as refused:
        asyncio.run(NativeBinder(store).bind(project['id'], t))
    assert refused.value.code == 'native_root_uncertain'
    assert len(_root_posts(t)) == 1 and not t.slots


def test_pending_root_beside_an_unclean_root_still_refuses(store, project):
    t = LostRootReply()
    _pending(store, project, t)
    t.folders.append({'id': 'stray', 'name': 'Notes', 'parent_id': t.folders[0]['id'], 'project_dir': '', 'default_agent': ''})
    with pytest.raises(StudioError) as refused:
        asyncio.run(NativeBinder(store).bind(project['id'], t))
    assert refused.value.code == 'native_root_uncertain'
    assert len(_root_posts(t)) == 1 and not t.slots


def test_pending_root_adopts_the_root_another_project_saved(store, project):
    t = NativeFixture()
    other = store.create('Another study', 'What is the comparison?', 'literature', 'second-create')['project']
    first = asyncio.run(NativeBinder(store).bind(other['id'], t))

    def mark_pending(tx):
        current = tx.project()
        current['binding'] = {'root_create_pending': True}
        tx.set_project(current)
        return current['binding']
    store.mutate(project['id'], 'native.root.reserve', {'pending': True}, mark_pending, actor='operator')
    bound = asyncio.run(NativeBinder(store).bind(project['id'], t))
    assert bound['root_folder_id'] == first['root_folder_id']
    assert len(_root_posts(t)) == 1


def test_every_manuscript_section_survives_the_bounded_snapshot(store, project, command):
    command('manuscript.save', {'section': 'title', 'content': 'A title that must stay visible'})
    for i in range(21):
        command('manuscript.save', {'section': 'methods', 'content': f'Methods revision {i}.'})
    snap = store.snapshot(project['id'], window=20)
    sections = [r.get('section') for r in snap['records'] if r.get('kind') == 'manuscript']
    assert 'title' in sections
    assert sum(1 for s in sections if s == 'methods') >= 20


def test_a_long_archived_note_is_truncated_not_refused(store, project, command):
    note = command('note.save', {'content': 'n' * 19000})
    with zipfile.ZipFile(io.BytesIO(project_zip(store, project['id'], True))) as z:
        body = json.loads(z.read('private-snapshot.json'))
    pid = archive_import(store, body, 'long-note')['result']['project_id']
    result = Engine(store).command(pid, 'archive.adopt',
                                   {'original_ids': [note['id']], 'reason': 'I inspected this archived note and accept it as unverified.', 'confirm': True},
                                   expected=store.project_get(pid)['revision'], key=uuid.uuid4().hex)['result']
    adopted = store.record_get(pid, result['mapping'][note['id']])
    assert 'Truncated' in adopted['content'] and len(adopted['content']) <= 18100


def test_a_held_workspace_folder_is_a_labelled_409_and_nothing_is_erased(store, project, monkeypatch):
    store.mutate(project['id'], 'project.archive', {'reason': 'Research is archived.'},
                 lambda tx: archive_project(tx, {'reason': 'Research is archived.'}))
    preview = delete_preview(store, project['id'])

    def busy(*_args):
        raise PermissionError('in use')
    monkeypatch.setattr(lifecycle.os, 'rename', busy)
    with pytest.raises(StudioError) as refused:
        erase_project(store, {'project_id': preview['project_id'], 'preview_hash': preview['hash'],
                              'revision': preview['revision'], 'confirm_title': preview['title'], 'confirm': True})
    assert refused.value.code == 'workspace_in_use' and refused.value.status == 409
    assert store.project_get(project['id'])['id'] == project['id']
    assert store.workspace(project['id']).exists()


def test_job_start_launch_check_uses_the_normalised_action():
    source = (ROOT / 'backend/api.py').read_text(encoding='utf-8')
    assert "action=text(d['action'],'action',80)" in source
    assert "if action=='job.start':" in source
    assert "if d['action']=='job.start':" not in source
