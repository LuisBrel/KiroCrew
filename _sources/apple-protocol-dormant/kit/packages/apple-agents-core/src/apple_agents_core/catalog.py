"""Single-source role, skill and product context with bounded progressive loading."""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from typing import Any
import yaml
from .errors import PolicyViolationError
from .file_safety import bounded_bytes

REGISTRY = 'agent-system/registries/skills-index.yaml'
ROLES = 'agent-system/registries/personas.yaml'


def read_source(root: Path, relative: str) -> str:
    # Canonical source files are bounded and may not follow links out of the kit.
    return bounded_bytes(root, relative, 500_000).decode('utf-8')


def records(root: Path) -> tuple[list[dict], list[dict]]:
    roles = yaml.safe_load(read_source(root, ROLES))['personas']
    skills = yaml.safe_load(read_source(root, REGISTRY))['skills']
    if len({s['name'] for s in skills}) != len(skills) or len({r['id'] for r in roles}) != len(roles):
        raise PolicyViolationError('DUPLICATE_CATALOG_ID', 'Catalog IDs must be unique')
    return roles, skills


def dependency_order(index: dict[str, dict], requested: list[str]) -> list[str]:
    selected: list[str] = []
    active: set[str] = set()
    def visit(name: str) -> None:
        if name in active:
            raise PolicyViolationError('SKILL_CYCLE', 'Skill dependency cycle')
        if name in selected:
            return
        if name not in index:
            raise PolicyViolationError('SKILL_UNKNOWN', 'Requested skill is not registered')
        active.add(name)
        for other in index[name].get('dependencies', []):
            visit(other)
        active.remove(name)
        selected.append(name)
    for name in requested:
        visit(name)
    return selected


def select_skills(root: Path, requested: list[str], task_text: str = '') -> list[str]:
    _, skills = records(root)
    index = {s['name']: s for s in skills}
    routes = json.loads(read_source(root, 'app-kit/.agents/routes.json'))
    seeds = list(dict.fromkeys([*requested, *routes.get('always_consider', [])]))
    text = task_text.casefold()
    if text:
        for name, triggers in routes.get('safety_routes', {}).items():
            if any(trigger.casefold() in text for trigger in triggers):
                seeds.append(name)
        for skill in skills:
            if skill.get('discovery') == 'entry' and any(trigger.casefold() in text for trigger in skill['triggers']):
                seeds.append(skill['name'])
    selected = dependency_order(index, seeds)
    # Companion links can legitimately be mutual; dependency cycles cannot.
    cursor = 0
    while cursor < len(selected):
        entry = index[selected[cursor]]
        additions = list(entry.get('app_kit', {}).get('companion_skills', []))
        if entry.get('replaced_by'):
            additions.append(entry['replaced_by'])
        for name in dependency_order(index, additions):
            if name not in selected:
                selected.append(name)
        cursor += 1
    return selected


def load_context(kit: Path, role_id: str, extra_skills: list[str] | None = None, *, task_text: str = '', product_profile: str | None = None) -> dict[str, Any]:
    kit = kit.resolve()
    roles, skills = records(kit)
    role = next((r for r in roles if r['id'] == role_id), None)
    if role is None:
        raise PolicyViolationError('ROLE_UNKNOWN', 'Role is not in the canonical registry')
    index = {s['name']: s for s in skills}
    requested = [*role['capabilities'], *role.get('reference_skills', []), *(extra_skills or [])]
    selected = select_skills(kit, requested, task_text)
    paths = ['agent-system/CORE_CONTRACT.md', 'app-kit/PROTOCOL_ADAPTER.md', role['file']]
    if product_profile is not None:
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', product_profile):
            raise PolicyViolationError('PROFILE_INVALID', 'Select a named, registered product profile')
        relative = f'product-ux/profiles/{product_profile}.yaml'
        profile = yaml.safe_load(read_source(kit, relative))
        if profile.get('profile_id') != product_profile:
            raise PolicyViolationError('PROFILE_INVALID', 'Profile identity does not match its file')
        paths.extend([relative, *profile.get('context_files', [])])
    paths.extend(index[name]['path'] for name in selected)
    contents = [(path, read_source(kit, path)) for path in dict.fromkeys(paths)]
    instructions = '\n\n'.join(f'<!-- source: {path} -->\n{text}' for path, text in contents)
    if len(instructions.encode()) > 220_000:
        raise PolicyViolationError('CONTEXT_LIMIT', 'Split this task; the selected context exceeds its budget')
    return {'role_id': role_id, 'product_profile': product_profile, 'skill_ids': selected, 'sources': [{'path': path, 'sha256': hashlib.sha256(text.encode()).hexdigest()} for path, text in contents], 'instructions': instructions, 'context_sha256': hashlib.sha256(instructions.encode()).hexdigest(), 'scope': 'context_selection_not_execution_or_authorization'}


def validate_catalog(kit: Path) -> dict[str, int]:
    kit = kit.resolve()
    roles, skills = records(kit)
    index = {s['name']: s for s in skills}
    role_ids = {r['id'] for r in roles}
    if role_ids != {p.stem for p in (kit/'agent-system/personas').glob('*.md')}:
        raise PolicyViolationError('ROLE_COVERAGE', 'Persona files and registry must cover exactly the same roles')
    actual = {p.relative_to(kit).as_posix() for folder in ('agent-system/skills', 'app-kit/skills') for p in (kit/folder).glob('*/SKILL.md')}
    if actual != {s['path'] for s in skills}:
        raise PolicyViolationError('SKILL_COVERAGE', 'Skill files and registry must cover exactly the same capabilities')
    teams = yaml.safe_load(read_source(kit, 'agent-system/registries/teams.yaml'))
    team = teams['default_team']
    if not team or len(team) != len(set(team)) or not set(team).issubset(role_ids):
        raise PolicyViolationError('TEAM_ROUTING', 'Team members must be distinct registered roles')
    for skill in skills:
        if skill['owner'] not in role_ids:
            raise PolicyViolationError('SKILL_OWNER_UNKNOWN', 'Every skill needs a registered owner')
        entry = skill.get('discovery') == 'entry'
        expected = f"app-kit/skills/{skill['name']}/SKILL.md" if entry else f"agent-system/skills/{skill['name']}/SKILL.md"
        if skill['path'] != expected:
            raise PolicyViolationError('SKILL_PATH_INVALID', 'Skill paths must be canonical')
        text = read_source(kit, skill['path'])
        if not text.startswith('---\n') or yaml.safe_load(text.split('---', 2)[1]).get('name') != skill['name']:
            raise PolicyViolationError('SKILL_METADATA', 'Skill frontmatter does not match the catalog')
        if not entry and (skill.get('replaced_by') not in index or index[skill['replaced_by']].get('discovery') != 'entry'):
            raise PolicyViolationError('SKILL_REPLACEMENT', 'Retained references require an entry-point mapping')
        if entry:
            meta = skill['app_kit']
            if meta['name'] != skill['name'] or meta['path'] != skill['path'].removeprefix('app-kit/'):
                raise PolicyViolationError('SKILL_METADATA', 'App-kit projection metadata drift')
            for other in meta.get('companion_skills', []):
                if other not in index or index[other].get('discovery') != 'entry':
                    raise PolicyViolationError('SKILL_COMPANION', 'Companion must be an entry-point skill')
            for other in skill.get('detail_references', []):
                if other not in index or index[other].get('replaced_by') != skill['name']:
                    raise PolicyViolationError('DETAIL_REFERENCE', 'Detailed skill mapping is inconsistent')
    dependency_order(index, list(index))
    for role in roles:
        text = read_source(kit, role['file'])
        required = text.split('## Required skills\n', 1)[1].split('\n## ', 1)[0]
        documented = re.findall(r'^- `([^`]+)`', required, flags=re.MULTILINE)
        if set(documented) != set(role['capabilities']):
            raise PolicyViolationError('ROLE_SKILL_DRIFT', 'Persona and canonical capabilities disagree')
        load_context(kit, role['id'])
    return {'roles': len(roles), 'skills': len(skills), 'entry_skills': sum(s.get('discovery') == 'entry' for s in skills), 'reference_skills': sum(s.get('discovery') == 'reference' for s in skills), 'core_team': len(team)}
