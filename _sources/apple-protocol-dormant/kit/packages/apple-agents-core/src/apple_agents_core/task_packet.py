"""Read-only preparation for a supervised coding client; never executes the task."""
from __future__ import annotations
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from typing import Any
from .catalog import load_context, records, read_source
from .errors import PolicyViolationError
from .task_snapshot import digest, excluded, snapshot
from .file_safety import contained


def owned_scope(value: str) -> str:
    if not value or '\x00' in value or '\\' in value or ':' in value or value.startswith('/'):
        raise PolicyViolationError('SCOPE_INVALID', 'Owned paths must be repository-relative patterns')
    if any(character in value for character in '?[]') or ('*' in value and value != '**' and not (value.endswith('/**') and '*' not in value[:-3])):
        raise PolicyViolationError('SCOPE_INVALID', 'Use exact files or one terminal /** directory pattern')
    pieces = value.split('/')
    if any(p in {'', '.', '..', '.git', '.apple-agents'} for p in pieces):
        raise PolicyViolationError('SCOPE_INVALID', 'Ambiguous or authority-state paths are not writable scopes')
    if any(excluded(part) for part in pieces):
        raise PolicyViolationError('SCOPE_INVALID', 'Generated, runtime and credential paths are not source scopes')
    return value


def inspect_git(repo: Path) -> dict[str, str] | None:
    if not (repo/'.git').exists():
        return None
    env = {k: v for k,v in os.environ.items() if k in {'PATH','HOME','LANG','LC_ALL','TMPDIR'}}
    env['GIT_CONFIG_NOSYSTEM'] = '1'
    env['GIT_CONFIG_GLOBAL'] = os.devnull
    base = ['git','-c','core.fsmonitor=false','-c',f'core.hooksPath={os.devnull}','--no-optional-locks','-C',str(repo)]
    top = subprocess.run([*base,'rev-parse','--show-toplevel'],env=env,capture_output=True,text=True,timeout=10)
    if top.returncode or Path(top.stdout.strip()).resolve() != repo:
        raise PolicyViolationError('REPOSITORY_MISMATCH', 'Select the exact Git repository/worktree root')
    head = subprocess.run([*base,'rev-parse','--verify','HEAD'],env=env,capture_output=True,text=True,timeout=10)
    revision = head.stdout.strip() if head.returncode == 0 else None
    if revision is not None and not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', revision):
        raise PolicyViolationError('REVISION_INVALID', 'Unexpected Git revision format')
    return {'root': str(repo), 'revision': revision or 'UNBORN'}


def prepare(root: Path, repo: Path, role: str, profile: str, task: str, scopes: list[str], criteria: list[str]) -> dict[str, Any]:
    root = root.resolve(); repo = repo.expanduser().resolve()
    if not repo.is_dir():
        raise PolicyViolationError('REPO_REQUIRED', 'Choose an existing application directory; no repository is created implicitly')
    if not isinstance(task,str) or len(task.strip()) < 10 or len(task) > 8000:
        raise PolicyViolationError('TASK_REQUIRED', 'Provide a bounded task description')
    if not scopes or not criteria or len(scopes)>100 or len(criteria)>100 or any(not isinstance(c,str) or not c.strip() or len(c)>4000 for c in criteria):
        raise PolicyViolationError('ACCEPTANCE_REQUIRED', 'Explicit owned paths and acceptance criteria are required')
    scopes = list(dict.fromkeys(owned_scope(s) for s in scopes))
    for scope in scopes:
        literal = scope.split('*',1)[0].rstrip('/')
        if literal and not (repo/literal).resolve().is_relative_to(repo):
            raise PolicyViolationError('SCOPE_ESCAPE', 'An owned scope resolves outside the application directory')
    context = load_context(root,role,task_text=task,product_profile=profile)
    _, skills = records(root); index = {s['name']:s for s in skills}
    gates = sorted({gate for name in context['skill_ids'] for gate in index[name].get('app_kit',{}).get('gate_ids',[])})
    sources = sorted({source for name in context['skill_ids'] for source in index[name].get('app_kit',{}).get('source_ids',[])})
    supporting = sorted({'app-kit/'+name for skill in context['skill_ids'] for name in index[skill].get('app_kit',{}).get('required_context',[])})
    workflows = sorted({'app-kit/'+index[skill]['app_kit']['workflow'] for skill in context['skill_ids'] if index[skill].get('app_kit',{}).get('workflow')})
    referenced = [{'path': path, 'sha256': hashlib.sha256(read_source(root,path).encode()).hexdigest(), 'included_in_context_text': False} for path in dict.fromkeys([*supporting,*workflows])]
    packet = {'referenced_workflows':workflows,'additional_context_to_read':referenced,'schema_version':2,'prepared_at':datetime.now(UTC).isoformat(),'protocol_root':str(root),'repo_root':str(repo),'repository':inspect_git(repo),'role':role,'product_profile':profile,'task':task.strip(),'proposed_owned_paths':scopes,'acceptance_criteria':criteria,'required_gate_ids':gates,'required_source_aliases':sources,'context':context,'execution':'NOT_STARTED','permissions_granted':[],'required_next_steps':['Inspect the selected repository and its own instructions before execution.','Resolve source freshness and project-specific configuration for affected capabilities.','Use the coding client sandbox and bounded build/test/repair workflow.','Record real command/test evidence and obtain independent review.'],'limitations':'This packet selects context, not effective tool permissions, customer approval, release readiness or model execution.'}
    packet['repository_snapshot'] = snapshot(repo, scopes)
    packet['protocol_controls'] = [{'path':name,'sha256':hashlib.sha256(read_source(root,name).encode()).hexdigest()} for name in ('agent-system/registries/personas.yaml','agent-system/registries/skills-index.yaml','agent-system/registries/source-catalog.json','app-kit/.agents/routes.json','app-kit/compliance/release-gates.json')]
    packet['packet_sha256'] = hashlib.sha256(json.dumps(packet,sort_keys=True).encode()).hexdigest()
    return packet


def verify_packet(root: Path, repo: Path, packet: dict[str, Any]) -> dict[str, Any]:
    """Reject stale or altered context before a supervised handoff; grant nothing."""
    if not isinstance(packet, dict) or packet.get('schema_version') != 2:
        raise PolicyViolationError('PACKET_VERSION', 'Regenerate older or unsupported task packets')
    original = dict(packet)
    expected = original.pop('packet_sha256', None)
    if expected != hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest():
        raise PolicyViolationError('PACKET_INTEGRITY', 'Task packet contents changed')
    if packet.get('protocol_root') != str(root.resolve()) or packet.get('repo_root') != str(repo.expanduser().resolve()):
        raise PolicyViolationError('PACKET_REPOSITORY', 'Explicit selected roots do not match this packet')
    from datetime import timedelta
    try:
        prepared = datetime.fromisoformat(packet['prepared_at'])
        age = datetime.now(UTC)-prepared
    except (TypeError, ValueError) as error:
        raise PolicyViolationError('PACKET_TIME', 'Task preparation time is invalid') from error
    if prepared.tzinfo is None or not timedelta(0) <= age <= timedelta(days=7):
        raise PolicyViolationError('PACKET_TIME', 'Task packet is future-dated or older than seven days')
    current = prepare(root, repo, packet['role'], packet['product_profile'], packet['task'], packet['proposed_owned_paths'], packet['acceptance_criteria'])
    for key in ('repository', 'repository_snapshot', 'protocol_controls', 'context', 'additional_context_to_read',
                'referenced_workflows', 'required_gate_ids', 'required_source_aliases', 'execution', 'permissions_granted'):
        if packet.get(key) != current[key]:
            raise PolicyViolationError('PACKET_STALE', 'Current source, steering or task context differs; regenerate the packet', {'changed_field': key})
    return {'status': 'CURRENT_NOT_AUTHORIZED', 'packet_sha256': expected,
            'source_files_checked': len(current['repository_snapshot']['files']), 'permissions_granted': [],
            'limitations': 'Hashes prove consistency, not reviewer identity, model execution or authority to change the app.'}


def write_packet(path: Path, packet: dict[str, Any]) -> None:
    # Explicit private output, never overwrite instructions or previous task records.
    path = path.expanduser()
    if not path.parent.is_dir():
        raise ValueError('Choose an existing output directory')
    if path.is_symlink():
        raise ValueError('Output may not be a symbolic link')
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(packet, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise
