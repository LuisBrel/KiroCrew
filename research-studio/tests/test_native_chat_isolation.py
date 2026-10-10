"""G3 (round 2): the rs-mentor native chat's working folder denies Claude's built-in tools.

The agent profile already declares no tools; Claude ACP ignores that for its built-ins
and reads <work_dir>/.claude/settings.local.json instead. backend/native.py writes the
deny there before any native folder or session is created. These tests pin the file,
its merge and refusal rules, and the order. Whether the deny holds on a live Claude
backend is NOT established here (HOST_SMOKE_TEST negative test).
"""
import json
import os
from pathlib import Path

import pytest

from backend.common import StudioError
from backend.native import CHAT_TOOL_DENY, NativeBinder, ensure_chat_tool_deny
from tests.test_adapters import NativeFixture

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ['Bash', 'BashOutput', 'KillShell', 'Read', 'Write', 'Edit', 'MultiEdit', 'NotebookEdit', 'NotebookRead',
            'Glob', 'Grep', 'LS', 'WebFetch', 'WebSearch', 'Task', 'Agent', 'SlashCommand', 'mcp__acp']


def settings(workspace):
    return Path(workspace) / '.claude' / 'settings.local.json'


def test_the_deny_list_is_pinned():
    assert list(CHAT_TOOL_DENY) == EXPECTED


def test_the_mentor_profile_and_the_deny_say_the_same_thing():
    mentor = json.loads((ROOT / 'agents/rs-mentor.json').read_text(encoding='utf-8'))
    assert mentor['tools'] == [] and mentor['allowedTools'] == []
    assert mentor['permissions']['rules'] == [{'capability': 'all', 'match': ['*'], 'effect': 'deny'}]


@pytest.mark.asyncio
async def test_bind_writes_the_deny_before_any_folder_or_session_is_created(store, project):
    t = NativeFixture()
    seen = []
    original = t.request

    async def watched(method, path, data=None):
        if method == 'POST':
            seen.append((path, settings(project['workspace']).exists()))
        return await original(method, path, data)

    t.request = watched
    await NativeBinder(store).bind(project['id'], t)
    assert seen and all(present for _, present in seen), seen
    body = json.loads(settings(project['workspace']).read_text(encoding='utf-8'))
    assert body == {'permissions': {'deny': EXPECTED}}


@pytest.mark.asyncio
async def test_a_refused_settings_file_stops_the_link_before_any_host_write(store, project):
    path = settings(project['workspace'])
    path.parent.mkdir()
    path.write_text('[1, 2]', encoding='utf-8')
    t = NativeFixture()
    with pytest.raises(StudioError) as refused:
        await NativeBinder(store).bind(project['id'], t)
    assert refused.value.code == 'native_settings_conflict'
    assert [c for c in t.calls if c[0] != 'GET'] == []
    assert path.read_text(encoding='utf-8') == '[1, 2]'


def test_existing_keys_and_deny_entries_are_kept_and_the_write_is_idempotent(tmp_path):
    path = settings(tmp_path)
    path.parent.mkdir()
    path.write_text(json.dumps({'model': 'x', 'permissions': {'defaultMode': 'default', 'deny': ['Read', 'mcp__other']}}), encoding='utf-8')
    written = ensure_chat_tool_deny(tmp_path)
    assert written == ['Read', 'mcp__other'] + [r for r in EXPECTED if r != 'Read']
    body = json.loads(path.read_text(encoding='utf-8'))
    assert body == {'model': 'x', 'permissions': {'defaultMode': 'default', 'deny': written}}
    before = path.read_bytes()
    os.utime(path, (1_000_000, 1_000_000))
    assert ensure_chat_tool_deny(tmp_path) == written
    assert path.read_bytes() == before and path.stat().st_mtime == 1_000_000
    assert sorted(p.name for p in path.parent.iterdir()) == ['settings.local.json']


@pytest.mark.parametrize('raw', ['not json', '[]', '{"permissions": []}', '{"permissions": {"deny": "Bash"}}',
                                 '{"permissions": {"deny": ["Bash", 3]}}'])
def test_an_unexpected_file_is_refused_and_left_byte_for_byte(tmp_path, raw):
    path = settings(tmp_path)
    path.parent.mkdir()
    path.write_text(raw, encoding='utf-8')
    with pytest.raises(StudioError) as refused:
        ensure_chat_tool_deny(tmp_path)
    assert refused.value.code == 'native_settings_conflict'
    assert path.read_text(encoding='utf-8') == raw


def test_a_missing_workspace_is_refused(tmp_path):
    with pytest.raises(StudioError) as refused:
        ensure_chat_tool_deny(tmp_path / 'absent')
    assert refused.value.code == 'native_workspace'
    assert not (tmp_path / 'absent').exists()


def test_a_linked_settings_folder_is_not_followed(tmp_path):
    outside = tmp_path / 'outside'
    outside.mkdir()
    workspace = tmp_path / 'ws'
    workspace.mkdir()
    try:
        os.symlink(outside, workspace / '.claude', target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip('This host does not let the test create a symlink.')
    with pytest.raises(StudioError) as refused:
        ensure_chat_tool_deny(workspace)
    assert refused.value.code == 'native_settings_conflict'
    assert list(outside.iterdir()) == []


def test_the_chat_warning_names_the_deny_and_keeps_the_unverified_caveat():
    source = (ROOT / 'ui/presentation.mjs').read_text(encoding='utf-8')
    line = [l for l in source.splitlines() if l.startswith('export const NATIVE_CHAT_WARNING = ')]
    assert line == ["export const NATIVE_CHAT_WARNING = 'Native mentor chat may access local private files even after a "
                    "simple greeting. There is no verified per-agent file isolation: Research Studio writes a deny for "
                    "Claude built-in file, shell and web tools into each linked project folder, but no live host has "
                    "confirmed that it holds. Public or synthetic prompts do not isolate local files. Use the Studio "
                    "controls for private project work and approvals.';"]
