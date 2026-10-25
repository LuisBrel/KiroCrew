#!/usr/bin/env python3
"""Read-only structural validation for the Software Engineering Control library.

Fails on: a broken persona or skill reference, a resolved-path mismatch, a
vendor-specific role or skill, or an accidental activation surface.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VENDOR = re.compile(r'\b(apple|macos|ios|ipados|watchos|visionos|swift|xcode|appstore|testflight|storekit)\b', re.I)
REQUIRED_PERSONA_KEYS = ('id', 'name', 'file', 'capabilities', 'config_file', 'reference_skills')


def host_agent_problem(value: object) -> str | None:
    """A neighbour's ``host_agent`` must be a declared agent NAME, never a file.

    Core dispatches by the agent spec's declared ``name`` field
    (``config/loader._scan_materialized_agents``): an app agent is written to a
    namespaced FILE ``<app>--<agent>.json`` while the declared name inside stays
    the app's own (``aws-agent``, ``rs-supervisor``, ``learning-hub--<course>``).
    An earlier version of this check required the ``<app>--<agent>`` spelling and
    so demanded exactly the file stem Core cannot address. Only shape is checked
    here; the authoritative proof that a target exists is
    ``tools/route_work.py --verify-host``, which looks up declared names in the
    host agent directory.
    """
    text = str(value or '').strip()
    if not text:
        return 'host_agent is empty'
    if text != str(value):
        return f'{text!r} has surrounding whitespace'
    if any(ch in text for ch in '/\\:'):
        return f'{text!r} looks like a path or filename, not a declared agent name'
    if text.endswith('.json') or text.endswith('.md'):
        return f'{text!r} is a spec filename, not the declared agent name'
    if ' ' in text:
        return f'{text!r} contains a space'
    return None


def neighbour_app_dirs(root: Path, teams: list) -> set[str]:
    """Folder names of the neighbour apps whose conductors the registry names by path."""
    dirs = set()
    for team in teams or []:
        ref = str((team.get('conductor') or {}).get('agent') or '')
        parts = Path(ref).parts
        if len(parts) > 1 and parts[0] == '..':
            dirs.add(parts[1])
    return dirs


def is_standalone(root: Path) -> bool:
    """True for a copy of this app on its own: no neighbour app folder beside it.

    Inside the kirocrew_apps checkout every neighbour app sits beside this one, so
    the cross-app checks stay strict there; a copy with only SOME neighbours
    missing is a broken checkout, not a standalone copy, and still fails.
    """
    registry = root / 'library/agent-system/registries/neighbour-teams.yaml'
    if not registry.is_file():
        return False
    teams = (_yaml().safe_load(registry.read_text(encoding='utf-8')) or {}).get('teams') or []
    dirs = neighbour_app_dirs(root, teams)
    return bool(dirs) and not any((root.parent / d).is_dir() for d in dirs)


def _yaml():
    try:
        import yaml
    except ImportError:  # pragma: no cover
        print('ERROR pyyaml unavailable; cannot validate registries')
        raise SystemExit(2)
    return yaml


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = ap.parse_args()
    root = args.root.resolve()
    yaml = _yaml()
    errors: list[str] = []
    standalone = is_standalone(root)
    not_beside: list[str] = []
    kit = root / 'library'

    # --- the app ships agents and skills only: no UI, backend or package --
    if not (root / 'app.json').is_file():
        errors.append('app.json missing: this tree is the installable app')
    for forbidden in ('ui', 'backend', 'package.json'):
        if (root / forbidden).exists():
            errors.append(f'unexpected activation surface present: {forbidden}')

    # --- personas ---------------------------------------------------------
    personas_doc = yaml.safe_load((kit / 'agent-system/registries/personas.yaml').read_text(encoding='utf-8'))
    personas = personas_doc['personas']
    ids = set()
    for p in personas:
        for key in REQUIRED_PERSONA_KEYS:
            if key not in p:
                errors.append(f"persona {p.get('id')!r} missing key {key!r}")
        pid = p.get('id')
        if pid in ids:
            errors.append(f'duplicate persona id {pid!r}')
        ids.add(pid)
        f = kit / str(p.get('file') or '')
        if p.get('file') and not f.is_file():
            errors.append(f'persona {pid!r} file missing: {p["file"]}')
        for cap in p.get('capabilities') or []:
            if VENDOR.search(cap):
                errors.append(f'persona {pid!r} vendor capability {cap!r}')

    persona_files = {f.stem for f in (kit / 'agent-system/personas').glob('*.md')}
    for orphan in sorted(persona_files - ids):
        errors.append(f'persona doc with no registry entry: {orphan}.md')
    for orphan in sorted(ids - persona_files):
        errors.append(f'registry persona with no doc: {orphan}')

    # --- skills -----------------------------------------------------------
    skills_doc = yaml.safe_load((kit / 'agent-system/registries/skills-index.yaml').read_text(encoding='utf-8'))
    names = set()
    for s in skills_doc['skills']:
        name = s.get('name')
        if name in names:
            errors.append(f'duplicate skill name {name!r}')
        names.add(name)
        path = s.get('path')
        if not path:
            errors.append(f'skill {name!r} has no path')
        elif not (kit / path).is_file():
            errors.append(f'skill {name!r} path does not resolve: {path}')
        owner = s.get('owner')
        if owner and owner not in ids:
            errors.append(f'skill {name!r} owner {owner!r} is not a registered persona')
        if s.get('platforms') and any(VENDOR.search(str(x)) for x in s['platforms']):
            errors.append(f'skill {name!r} vendor platform {s["platforms"]!r}')

    # --- persona reference_skills must resolve to a known skill -----------
    known = names | {p.stem for p in (kit / 'agent-system/skills').iterdir() if p.is_dir()}
    for p in personas:
        for ref in p.get('reference_skills') or []:
            if ref not in known:
                errors.append(f'persona {p.get("id")!r} references unknown skill {ref!r}')

    # --- teams + control --------------------------------------------------
    teams = yaml.safe_load((kit / 'agent-system/registries/teams.yaml').read_text(encoding='utf-8'))
    for role in teams.get('default_team', []):
        if role not in ids:
            errors.append(f'default_team role {role!r} is not a registered persona')
    for key in ('role', 'planner', 'independent_reviewer'):
        role = (teams.get('conductor') or {}).get(key)
        if role and role not in ids:
            errors.append(f'conductor.{key} {role!r} is not a registered persona')
    conductor_roles = teams.get('conductor') or {}
    if conductor_roles.get('role') and conductor_roles.get('role') == conductor_roles.get('independent_reviewer'):
        errors.append('conductor must not also be the independent reviewer')
    control = root / ((teams.get('control') or {}).get('contract') or '')
    if not control.is_file():
        errors.append('control contract missing')
    agent = (teams.get('control') or {}).get('control_agent')
    if agent and not (root / agent).is_file():
        errors.append(f'control agent missing: {agent}')
    elif agent:
        payload = json.loads((root / agent).read_text(encoding='utf-8'))
        if payload.get('status') != 'active':
            errors.append("control agent is not marked status: active")

    # --- cross-team ownership and routing ---------------------------------
    registry_path = kit / 'agent-system/registries/neighbour-teams.yaml'
    if not registry_path.is_file():
        errors.append('routing registry missing: neighbour-teams.yaml')
    else:
        reg = yaml.safe_load(registry_path.read_text(encoding='utf-8'))
        this_team = reg.get('this_team')
        reg_teams = reg.get('teams') or []
        ids_seen: set[str] = set()
        domain_owner: dict[str, str] = {}
        owners: dict[str, list[str]] = {}
        for team in reg_teams:
            tid = team.get('id')
            if tid in ids_seen:
                errors.append(f'routing: duplicate team id {tid!r}')
            ids_seen.add(tid)
            owns = team.get('owns') or []
            owners[tid] = owns
            if not owns:
                errors.append(f'routing: team {tid!r} owns no domain')
            for domain in owns:
                if domain in domain_owner:
                    errors.append(f'routing: domain {domain!r} claimed by both '
                                  f'{domain_owner[domain]!r} and {tid!r}')
                domain_owner[domain] = tid
            conductor = team.get('conductor') or {}
            status = conductor.get('status')
            agent_ref = conductor.get('agent')
            if status in ('declared', 'chosen'):
                if not agent_ref:
                    errors.append(f'routing: team {tid!r} conductor has no agent')
                elif not (root / agent_ref).exists():
                    if standalone:
                        not_beside.append(tid)
                    else:
                        errors.append(f'routing: team {tid!r} conductor does not resolve: {agent_ref}')
                host_agent = conductor.get('host_agent')
                problem = host_agent_problem(host_agent)
                if problem:
                    errors.append(f'routing: team {tid!r} conductor host_agent {problem}')
            elif status == 'owner-selects':
                if agent_ref is not None:
                    errors.append(f'routing: team {tid!r} owner-selects yet names a single agent')
                if not conductor.get('note'):
                    errors.append(f'routing: team {tid!r} owner-selects without a selection note')
                if not conductor.get('candidates'):
                    errors.append(f'routing: team {tid!r} owner-selects without candidates')
            elif status in ('not-declared', 'no-target'):
                if agent_ref is not None:
                    errors.append(f'routing: team {tid!r} {status} yet names an agent')
                if not conductor.get('note'):
                    errors.append(f'routing: team {tid!r} {status} without an escalation note')
            else:
                errors.append(f'routing: team {tid!r} unknown conductor status {status!r}')
            # Candidates are checked under any status: a declared conductor (learning-hub)
            # still lists the course agents it hands to.
            for candidate in conductor.get('candidates') or []:
                problem = host_agent_problem(candidate.get('host_agent'))
                if not candidate.get('role') or problem:
                    errors.append(f'routing: team {tid!r} candidate is missing a role or an '
                                  f'addressable host_agent: {candidate!r}'
                                  + (f' -- {problem}' if problem else ''))
        if this_team not in ids_seen:
            errors.append(f'routing: this_team {this_team!r} is not in the registry')
        if not reg_teams or this_team != reg_teams[0].get('id'):
            errors.append('routing: this_team must be the first registry entry')

        # aliases must resolve to a canonical domain this tree owns
        neighbour_domains = {d for t, ds in owners.items() if t != this_team for d in ds}
        local_domains = set(owners.get(this_team, []))
        aliases = reg.get('aliases') or {}
        for alias, canonical in aliases.items():
            if canonical not in domain_owner:
                errors.append(f'routing: alias {alias!r} points at unknown domain {canonical!r}')
            if alias in domain_owner:
                errors.append(f'routing: alias {alias!r} collides with a real domain')
            if canonical in neighbour_domains:
                errors.append(f'routing: alias {alias!r} resolves into neighbour-owned '
                              f'domain {canonical!r}')

        # every persona capability must map onto a domain THIS tree owns
        for p in personas:
            if p.get('owned_by') != this_team:
                errors.append(f"persona {p.get('id')!r} owned_by {p.get('owned_by')!r} "
                              f'must be {this_team!r}')
            for cap in p.get('capabilities') or []:
                if cap in neighbour_domains:
                    errors.append(f'persona {p.get("id")!r} claims neighbour-owned domain {cap!r}')
                    continue
                target = cap if cap in local_domains else aliases.get(cap)
                if target not in local_domains:
                    errors.append(f'persona {p.get("id")!r} capability {cap!r} maps to no '
                                  f'owned domain (add it to {this_team}.owns or to aliases)')

        # documented role coincidences must be real
        for inst in (reg.get('app_local_role_instances') or {}).get('instances', []):
            if inst.get('team') not in ids_seen:
                errors.append(f'routing: instance team {inst.get("team")!r} unknown')
            for role in inst.get('shared_roles') or []:
                if role not in ids:
                    errors.append(f'routing: documented shared role {role!r} is not a local persona')

        # teams.yaml must agree with the registry
        declared_neighbours = {t for t in (teams.get('neighbours') or [])}
        if declared_neighbours - ids_seen:
            errors.append(f'routing: teams.yaml names unknown neighbours '
                          f'{sorted(declared_neighbours - ids_seen)}')
        if ids_seen - declared_neighbours - {this_team}:
            errors.append(f'routing: registry teams missing from teams.yaml: '
                          f'{sorted(ids_seen - declared_neighbours - {this_team})}')
        expected = (teams.get('routing') or {}).get('registry')
        if expected != 'agent-system/registries/neighbour-teams.yaml':
            errors.append('routing: teams.yaml routing.registry does not point at the registry')

    if errors:
        for e in errors:
            print('ERROR ' + e)
        print(f'FAILED {len(errors)} check(s)')
        return 1
    routed = len(reg.get('teams', [])) - 1 if registry_path.is_file() else 0
    if not_beside:
        print(f'NOTE standalone copy: {len(not_beside)} neighbour conductor(s) are not installed beside this '
              f'app ({", ".join(not_beside)}); work routed to them is reported routed-pending')
    print(f'PASS personas={len(ids)} skills={len(names)} persona_docs={len(persona_files)} '
          f'neighbour_teams={routed} domains={len(domain_owner)} status=active app.json=yes ui=no')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
