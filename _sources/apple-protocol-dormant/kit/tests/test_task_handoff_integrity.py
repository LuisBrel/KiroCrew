from __future__ import annotations
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import pytest
from apple_agents_core.errors import PolicyViolationError
from apple_agents_core.task_packet import prepare, verify_packet, write_packet

ROOT = Path(__file__).resolve().parents[1]


def setup(repo):
    (repo/'Sources').mkdir()
    (repo/'Sources/main.swift').write_text('struct Example {}\n')
    (repo/'AGENTS.md').write_text('Owner instructions: preserve customer records.\n')
    return prepare(ROOT, repo, 'ios-engineer', 'fieldbrief', 'Inspect the native source without changing its behavior', ['Sources/**'], ['Explain the current behavior'])


def rehash(packet):
    packet.pop('packet_sha256', None)
    packet['packet_sha256'] = hashlib.sha256(json.dumps(packet, sort_keys=True).encode()).hexdigest()
    return packet


def test_current_packet_has_real_source_and_steering_hashes(tmp_path):
    packet = setup(tmp_path)
    result = verify_packet(ROOT, tmp_path, packet)
    assert result['status'] == 'CURRENT_NOT_AUTHORIZED'
    assert result['source_files_checked'] == 2
    assert result['permissions_granted'] == []
    assert {item['path'] for item in packet['repository_snapshot']['files']} == {'AGENTS.md', 'Sources/main.swift'}


@pytest.mark.parametrize('change', ['code', 'new_file', 'instruction', 'delete', 'executable'])
def test_dirty_changes_without_a_new_git_commit_invalidate_packet(tmp_path, change):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    packet = setup(tmp_path)
    if change == 'code': (tmp_path/'Sources/main.swift').write_text('struct Changed {}\n')
    if change == 'new_file': (tmp_path/'Sources/new.swift').write_text('struct New {}\n')
    if change == 'instruction': (tmp_path/'AGENTS.md').write_text('Changed instructions.\n')
    if change == 'delete': (tmp_path/'Sources/main.swift').unlink()
    if change == 'executable': (tmp_path/'Sources/main.swift').chmod(0o755)
    with pytest.raises(PolicyViolationError, match='PACKET_STALE'):
        verify_packet(ROOT, tmp_path, packet)


def test_changed_task_or_execution_claim_fails_integrity(tmp_path):
    packet = setup(tmp_path)
    tampered = deepcopy(packet); tampered['task'] = 'Different work requested'
    with pytest.raises(PolicyViolationError, match='PACKET_INTEGRITY'): verify_packet(ROOT, tmp_path, tampered)
    tampered = deepcopy(packet); tampered['permissions_granted'] = ['publish']; rehash(tampered)
    with pytest.raises(PolicyViolationError, match='PACKET_STALE'): verify_packet(ROOT, tmp_path, tampered)


def test_existing_packet_is_not_authority_for_another_repo(tmp_path):
    repo = tmp_path/'one'; repo.mkdir(); packet = setup(repo)
    other = tmp_path/'two'; other.mkdir()
    with pytest.raises(PolicyViolationError, match='PACKET_REPOSITORY'): verify_packet(ROOT, other, packet)


def test_packet_expiry_is_explicit(tmp_path):
    packet = setup(tmp_path)
    packet['prepared_at'] = (datetime.now(UTC)-timedelta(days=8)).isoformat(); rehash(packet)
    with pytest.raises(PolicyViolationError, match='PACKET_TIME'): verify_packet(ROOT, tmp_path, packet)


def test_packet_is_private_and_never_overwritten(tmp_path):
    repo = tmp_path/'app'; repo.mkdir(); packet = setup(repo)
    output = tmp_path/'handoff.json'; write_packet(output, packet)
    assert output.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError): write_packet(output, packet)
    assert json.loads(output.read_text())['packet_sha256'] == packet['packet_sha256']


def test_secret_and_unowned_files_are_not_in_claimed_snapshot(tmp_path):
    packet = setup(tmp_path)
    (tmp_path/'.env').write_text('PRIVATE_FIXTURE=not-for-agent-context\n')
    (tmp_path/'outside-scope.txt').write_text('Unowned data')
    assert verify_packet(ROOT, tmp_path, packet)['status'] == 'CURRENT_NOT_AUTHORIZED'
    assert '.env' not in {row['path'] for row in packet['repository_snapshot']['files']}


def test_linked_source_is_rejected_without_following_it(tmp_path):
    packet = setup(tmp_path)
    (tmp_path/'Sources/alias.swift').symlink_to(tmp_path/'AGENTS.md')
    with pytest.raises(PolicyViolationError, match='SYMLINK_FORBIDDEN'):
        verify_packet(ROOT, tmp_path, packet)


def test_obsolete_packet_requires_explicit_regeneration(tmp_path):
    with pytest.raises(PolicyViolationError, match='PACKET_VERSION'):
        verify_packet(ROOT, tmp_path, {'schema_version': 1})


@pytest.mark.parametrize('path', ['.cursor/rules/app.mdc', '.claude/rules/safety.md', '.codex/config.toml'])
def test_client_specific_steering_changes_invalidate_packet(tmp_path, path):
    target = tmp_path/path; target.parent.mkdir(parents=True); target.write_text('original instructions')
    packet = setup(tmp_path)
    target.write_text('changed instructions')
    with pytest.raises(PolicyViolationError, match='PACKET_STALE'):
        verify_packet(ROOT, tmp_path, packet)


@pytest.mark.parametrize('path', [
    '.agents/skills/local/SKILL.md', '.agents/skills/local/scripts/check.py',
    'Client/.agents/skills/local/SKILL.md', 'Client/.cursor/rules/native.mdc',
    'Client/.claude/rules/native.md', '.codex/agents/reviewer.toml',
    '.claude/skills/local/SKILL.md', '.claude/agents/reviewer.md',
    '.claude/commands/check.md', '.claude/hooks/check.sh',
    '.cursor/mcp.json', '.mcp.json', '.cursorrules',
])
def test_nested_client_controls_and_skill_support_invalidate_old_packet(tmp_path, path):
    target = tmp_path/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Initial nonsecret client guidance')
    packet = setup(tmp_path)
    assert path in {row['path'] for row in packet['repository_snapshot']['files']}
    target.write_text('Changed client guidance or supporting implementation')
    with pytest.raises(PolicyViolationError, match='PACKET_STALE'):
        verify_packet(ROOT, tmp_path, packet)


def test_contained_skill_alias_hashes_target_and_retargeting_invalidates_packet(tmp_path):
    for folder in ['shared-one','shared-two']:
        target=tmp_path/folder;target.mkdir();(target/'SKILL.md').write_text('Same skill content')
    alias=tmp_path/'.agents/skills/local';alias.parent.mkdir(parents=True)
    alias.symlink_to('../../shared-one', target_is_directory=True)
    packet=setup(tmp_path)
    assert verify_packet(ROOT,tmp_path,packet)['status']=='CURRENT_NOT_AUTHORIZED'
    assert packet['repository_snapshot']['instruction_links'][0]['target']=='shared-one'
    alias.unlink();alias.symlink_to('../../shared-two', target_is_directory=True)
    with pytest.raises(PolicyViolationError,match='PACKET_STALE'):verify_packet(ROOT,tmp_path,packet)


def test_editing_shared_skill_target_invalidates_packet(tmp_path):
    target=tmp_path/'shared';target.mkdir();(target/'SKILL.md').write_text('Initial skill')
    alias=tmp_path/'.agents/skills/local';alias.parent.mkdir(parents=True)
    alias.symlink_to('../../shared',target_is_directory=True)
    packet=setup(tmp_path)
    (target/'SKILL.md').write_text('Changed shared skill')
    with pytest.raises(PolicyViolationError,match='PACKET_STALE'):verify_packet(ROOT,tmp_path,packet)


def test_contained_rule_file_alias_is_included(tmp_path):
    target=tmp_path/'shared-rule.md';target.write_text('Initial rule')
    alias=tmp_path/'.claude/rules/local.md';alias.parent.mkdir(parents=True)
    alias.symlink_to('../../shared-rule.md')
    packet=setup(tmp_path)
    assert any(row['path']=='shared-rule.md' and row['instruction'] for row in packet['repository_snapshot']['files'])
    target.write_text('Changed rule')
    with pytest.raises(PolicyViolationError,match='PACKET_STALE'):verify_packet(ROOT,tmp_path,packet)


@pytest.mark.parametrize('kind',['external','missing','self','ancestor','secret'])
def test_unsafe_control_alias_fails_closed_without_following_external_data(tmp_path,kind):
    repo=tmp_path/'app';repo.mkdir()
    alias=repo/'.agents/skills/local';alias.parent.mkdir(parents=True)
    if kind=='external':
        target=tmp_path/'external';target.mkdir();(target/'SKILL.md').write_text('External context')
        alias.symlink_to(target,target_is_directory=True)
    elif kind=='missing':alias.symlink_to('../../missing')
    elif kind=='self':alias.symlink_to('local')
    elif kind=='ancestor':alias.symlink_to('../..',target_is_directory=True)
    else:
        (repo/'.env').write_text('PRIVATE_FIXTURE=not-for-context')
        alias.symlink_to('../../.env')
    with pytest.raises(PolicyViolationError,match='STEERING_LINK'):setup(repo)


def test_nonowner_executable_bit_changes_also_invalidate_packet(tmp_path):
    packet=setup(tmp_path)
    source=tmp_path/'Sources/main.swift';source.chmod(0o654)
    with pytest.raises(PolicyViolationError,match='PACKET_STALE'):verify_packet(ROOT,tmp_path,packet)


@pytest.mark.parametrize('path',['Sources/PRODUCTION.ENV','Sources/Signing.P12','.agents/skills/local/.ENV.production'])
def test_case_insensitive_credential_exclusions_do_not_expand_packet(tmp_path,path):
    packet=setup(tmp_path)
    target=tmp_path/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text('PRIVATE_FIXTURE=excluded')
    assert verify_packet(ROOT,tmp_path,packet)['status']=='CURRENT_NOT_AUTHORIZED'


def test_multiple_contained_aliases_do_not_duplicate_target_bytes(tmp_path):
    target=tmp_path/'shared';target.mkdir();(target/'SKILL.md').write_text('Shared skill')
    for name in ('one','two'):
        alias=tmp_path/'.agents/skills'/name;alias.parent.mkdir(parents=True,exist_ok=True)
        alias.symlink_to('../../shared',target_is_directory=True)
    packet=setup(tmp_path)
    assert len(packet['repository_snapshot']['instruction_links'])==2
    paths=[row['path'] for row in packet['repository_snapshot']['files']]
    assert paths.count('shared/SKILL.md')==1
    assert verify_packet(ROOT,tmp_path,packet)['status']=='CURRENT_NOT_AUTHORIZED'


def test_contained_alias_directory_cycle_is_rejected(tmp_path):
    target=tmp_path/'shared';target.mkdir();(target/'SKILL.md').write_text('Shared skill')
    alias=tmp_path/'.agents/skills/local';alias.parent.mkdir(parents=True)
    alias.symlink_to('../../shared',target_is_directory=True)
    (target/'cycle').symlink_to('../.agents/skills',target_is_directory=True)
    with pytest.raises(PolicyViolationError,match='STEERING_LINK_CYCLE'):setup(tmp_path)


def test_unreadable_steering_enumeration_cannot_pass_silently(tmp_path,monkeypatch):
    from apple_agents_core import task_snapshot
    def unreadable(path,followlinks=False,onerror=None):
        assert onerror is not None
        onerror(PermissionError('Synthetic enumeration denial'))
        yield str(path),[],[]
    monkeypatch.setattr(task_snapshot.os,'walk',unreadable)
    with pytest.raises(PolicyViolationError,match='TASK_SNAPSHOT_UNREADABLE'):setup(tmp_path)


def test_instruction_alias_edit_during_read_is_rejected(tmp_path,monkeypatch):
    from apple_agents_core import task_snapshot
    for name in ('first','second'):
        directory=tmp_path/name;directory.mkdir();(directory/'SKILL.md').write_text('Skill')
    alias=tmp_path/'.agents/skills/local';alias.parent.mkdir(parents=True)
    alias.symlink_to('../../first',target_is_directory=True)
    original=task_snapshot.bounded_bytes
    def changing(root,path,limit):
        data=original(root,path,limit)
        if path=='first/SKILL.md':
            alias.unlink();alias.symlink_to('../../second',target_is_directory=True)
        return data
    monkeypatch.setattr(task_snapshot,'bounded_bytes',changing)
    with pytest.raises(PolicyViolationError,match='STEERING_LINK_CHANGED'):setup(tmp_path)


@pytest.mark.parametrize('mode',[0o745,0o754,0o655])
def test_each_executable_bit_is_bound_even_if_other_bits_remain(tmp_path,mode):
    setup(tmp_path)
    source=tmp_path/'Sources/main.swift';source.chmod(0o755)
    packet=prepare(ROOT,tmp_path,'ios-engineer','fieldbrief','Inspect the current application safely',['Sources/**'],['Read without writing'])
    source.chmod(mode)
    with pytest.raises(PolicyViolationError,match='PACKET_STALE'):verify_packet(ROOT,tmp_path,packet)
