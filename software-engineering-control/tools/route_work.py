#!/usr/bin/env python3
"""Executable cross-team router for the Software Engineering Control app.

Turns the ownership registry into a decision: for each requested domain, who owns
it, which conductor receives it, and what the conductor must do.

This tree never dispatches. KiroCrew Core is the only dispatcher. With
``--verify-host`` the router additionally checks that the neighbour conductor's
``host_agent`` is a name the host agent directory actually DECLARES, so a handoff
is only emitted for a target Core can really address. Core dispatches by the
declared ``name`` field, not by the file stem: an app agent's file is namespaced
(``<app>--<agent>.json``) while its declared name stays the app's own. That
verification is opt-in because it needs this host; without it each target is
reported ``unverified``, never assumed. A routing entry grants no capability and
transfers no approval.

Exit codes
  0  decision produced; every domain is owned and routable
  2  a domain is unknown/unclassified (fail closed - never assume "we own it")
  3  escalation required: the owning team declares no conductor
  4  --verify-host was requested and a routed target, or any candidate declared by an
     owner-select team, is not registered on the host
  5  the owning team requires an owner to select a target from the declared candidates
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
REGISTRY_CANDIDATES = (
    TREE / 'library/agent-system/registries/neighbour-teams.yaml',
)
DEFAULT_HOST_AGENTS = Path('~/.kiro/agents')
ROSTER = TREE / 'data/roster.v1.json'

LOCAL = 'local'
ROUTE = 'route'
ESCALATE = 'escalate'


def default_registry() -> Path:
    for candidate in REGISTRY_CANDIDATES:
        if candidate.is_file():
            return candidate
    return REGISTRY_CANDIDATES[0]


def load_registry(path: Path) -> dict:
    try:
        import yaml
    except ImportError:  # pragma: no cover
        raise SystemExit('pyyaml is required to read the routing registry')
    if not path.is_file():
        raise SystemExit(f'routing registry not found: {path}')
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def build_index(registry: dict) -> dict[str, dict]:
    """domain (and alias) -> {team, conductor, canonical}"""
    index: dict[str, dict] = {}
    for team in registry.get('teams', []):
        for domain in team.get('owns') or []:
            index[domain] = {'team': team['id'], 'canonical': domain,
                             'conductor': team.get('conductor') or {}}
    aliases = registry.get('aliases') or {}
    for alias, canonical in aliases.items():
        if canonical in index and alias not in index:
            index[alias] = dict(index[canonical], canonical=canonical, alias_of=canonical)
    return index


def load_specialists(path: Path = ROSTER) -> dict[str, str]:
    """In-team domain -> the one specialist agent that owns it (roster ``specialistDomains``).

    Empty when the roster is absent, so a registry used outside this app still routes.
    """
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text(encoding='utf-8')).get('specialistDomains') or {})


def declared_agent_names(host_dir: Path) -> frozenset[str]:
    """Every agent name DECLARED by the specs in *host_dir*.

    Core dispatches by the spec's declared ``name`` field, not by its file
    (``config/loader._scan_materialized_agents``: an app agent is written to a
    namespaced file ``<app>--<agent>.json`` while the declared name inside stays
    the app's own, and the file stem is deliberately not dispatchable). Checking
    for ``<host_agent>.json`` on disk therefore reported a routed target as
    registered even when Core would have refused the name or silently answered
    with the default agent -- the false-OK this function replaces.

    The filename stem is used only when a spec declares no name, matching Core.
    Unreadable or nameless files are skipped, so a genuinely unknown target stays
    unregistered rather than assumed.
    """
    if not host_dir.is_dir():
        return frozenset()
    names: set[str] = set()
    for path in sorted(host_dir.iterdir()):
        if path.name.startswith('._') or not path.is_file():
            continue
        try:
            if path.suffix == '.json':
                data = json.loads(path.read_text(encoding='utf-8'))
            elif path.suffix == '.md':
                text = path.read_text(encoding='utf-8')
                if not text.startswith('---'):
                    continue
                block = text.split('---', 2)[1]
                import yaml  # optional dependency, as in load_registry
                data = yaml.safe_load(block)
            else:
                continue
        except Exception:
            # An unreadable or malformed spec declares no usable name; skip it
            # rather than treat it as a registered target.
            continue
        if not isinstance(data, dict):
            continue
        name = data.get('name')
        if isinstance(name, str) and name.strip():
            names.add(name.strip())
        elif path.stem:
            names.add(path.stem)
    return frozenset(names)


def decide(reg: dict, domains: list[str], host_dir: Path | None = None) -> dict:
    this_team = reg['this_team']
    index = build_index(reg)
    registered_names = declared_agent_names(host_dir) if host_dir is not None else None
    specialists = load_specialists()
    unknown, local, routed, escalated, owner_selects = [], [], [], [], []
    local_specialists: dict[str, str | None] = {}

    for domain in sorted(set(domains)):
        entry = index.get(domain)
        if entry is None:
            unknown.append(domain)
            continue
        if entry['team'] == this_team:
            local.append(domain)
            # None means the roster names no owner: the conductor assigns one explicitly.
            local_specialists[domain] = specialists.get(entry['canonical'])
            continue
        conductor = entry['conductor']
        status = conductor.get('status')
        host_agent = conductor.get('host_agent')
        if host_dir is None:
            registered = None
        elif host_agent:
            registered = host_agent in registered_names
        else:
            registered = False
        record = {'domain': domain, 'owner': entry['team'],
                  'conductor_role': conductor.get('role'),
                  'conductor_agent': conductor.get('agent'),
                  'conductor_host_agent': host_agent,
                  'conductor_status': status,
                  'target_registered': registered,
                  'state': 'routed-pending'}
        if status in ('not-declared', 'no-target'):
            record['state'] = 'escalation-required'
            record['note'] = conductor.get('note')
            escalated.append(record)
        elif status == 'owner-selects':
            record['state'] = 'owner-selection-required'
            record['note'] = conductor.get('note')
            candidates = []
            for candidate in conductor.get('candidates') or []:
                cand_host = candidate.get('host_agent')
                if host_dir is None:
                    cand_registered = None
                else:
                    cand_registered = bool(cand_host) and cand_host in registered_names
                candidates.append({'role': candidate.get('role'),
                                   'host_agent': cand_host,
                                   'target_registered': cand_registered})
            if not candidates:
                raise SystemExit(f"routing: team {entry['team']!r} is owner-selects "
                                 f"but declares no candidates")
            record['candidates'] = candidates
            record.pop('conductor_host_agent', None)
            record.pop('target_registered', None)
            owner_selects.append(record)
        else:
            routed.append(record)

    if unknown:
        verdict = 'unknown-domain'
    elif escalated:
        verdict = 'escalation-required'
    elif owner_selects:
        verdict = 'owner-selection-required'
    elif routed:
        verdict = 'route'
    else:
        verdict = 'local'

    return {
        'verdict': verdict,
        'this_team': this_team,
        'local_domains': local,
        'local_specialists': local_specialists,
        'routed': routed,
        'owner_selections': owner_selects,
        'escalations': escalated,
        'unknown_domains': unknown,
        'dispatch': reg.get('dispatch') or {},
        'policy': {'routing_grants_no_capability': True, 'one_owner_per_domain': True,
                   'handoff_target_must_be_host_registered': True,
                   'never_record_a_routed_item_as_done': True},
    }


def exit_code(decision: dict, verified: bool = False) -> int:
    if decision['unknown_domains']:
        return 2
    if decision['escalations']:
        return 3
    if verified:
        # An owner-select team is only routable if every declared candidate actually
        # resolves on the host; otherwise the owner would be choosing among targets
        # that cannot receive the handoff.
        unregistered = any(r.get('target_registered') is not True
                           for r in decision['routed'])
        unregistered = unregistered or any(
            c.get('target_registered') is not True
            for selection in decision['owner_selections']
            for c in selection.get('candidates') or [])
        if unregistered:
            return 4
    if decision['owner_selections']:
        return 5
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--domain', action='append', default=[], help='a domain to route (repeatable)')
    ap.add_argument('--registry', type=Path, default=None)
    ap.add_argument('--list-domains', action='store_true')
    ap.add_argument('--list-teams', action='store_true')
    ap.add_argument('--verify-host', action='store_true',
                    help='require the neighbour conductor host agent to be registered')
    ap.add_argument('--host-agents', type=Path, default=DEFAULT_HOST_AGENTS,
                    help='host agent directory (default: ~/.kiro/agents)')
    ap.add_argument('--emit', type=Path, default=None,
                    help='write the handoff decision to this path (outside the tree)')
    args = ap.parse_args()

    registry_path = args.registry or default_registry()
    reg = load_registry(registry_path)

    if args.list_teams:
        for team in reg['teams']:
            c = team.get('conductor') or {}
            print(f"{team['id']:28} conductor={str(c.get('role') or '-'):28} "
                  f"status={str(c.get('status')):14} host_agent={str(c.get('host_agent') or '-'):52} "
                  f"domains={len(team.get('owns') or [])}")
        return 0

    if args.list_domains:
        index = build_index(reg)
        for domain in sorted(index):
            print(f'{domain:34} {index[domain]["team"]}')
        return 0

    if not args.domain:
        ap.error('provide at least one --domain (or use --list-domains / --list-teams)')

    host_dir = args.host_agents.expanduser() if args.verify_host else None
    decision = decide(reg, args.domain, host_dir)
    decision['registry'] = str(registry_path)
    if args.verify_host:
        decision['host_agents_dir'] = str(host_dir)
        if not host_dir.is_dir():
            print(f'NOTE host agent directory does not exist: {host_dir} '
                  f'(every target reports target_registered: false)', file=sys.stderr)

    payload = json.dumps(decision, indent=2)
    print(payload)
    if args.emit:
        target = args.emit.expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload + '\n', encoding='utf-8')
        print(f'handoff written: {target}', file=sys.stderr)
    return exit_code(decision, args.verify_host)


if __name__ == '__main__':
    sys.exit(main())
