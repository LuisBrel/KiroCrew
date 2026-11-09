#!/usr/bin/env python3
"""Offline, support-limited discovery-tree replay. No native/runtime authority.

Original demonstrator inspired by history-replay research, NOT Dream-RSI code or
reproduction. Policies reorder only recorded children after their parent is
visited. They never see the child's score, status, cost or unrevealed descendants.
Input provenance is checked structurally, never authenticated. No model, network,
shell, training, app registration, artifact save or deployment is invoked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

POLICIES = ('breadth-first', 'depth-first', 'best-observed-parent')
MAX_BYTES = 4 * 1024 * 1024
MAX_TRACES = 64
MAX_NODES = 2000
MAX_TOTAL_NODES = 10000
MAX_STEPS = 1000
CONTEXT_FIELDS = {'model_sha256', 'prompt_sha256', 'evaluator_sha256', 'environment_sha256', 'metric_sha256', 'tool_contract_sha256', 'benchmark_manifest_sha256'}
IDENTITY = re.compile(r'[a-z0-9][a-z0-9._-]{0,127}\Z')
DIGEST = re.compile(r'[a-f0-9]{64}\Z')


class ReplayError(ValueError):
    """Malformed, mixed-context or unsupported input; no experiment was run."""


def exact(value: object, fields: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) != fields:
        raise ReplayError(f'{label} has missing or unknown fields')
    return value


def identity(value: object, label: str) -> str:
    if not isinstance(value, str) or not IDENTITY.fullmatch(value):
        raise ReplayError(f'{label} is not a bounded simple identity')
    return value


def canonical(value: object) -> bytes:
    try:
        result = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (ValueError, TypeError, RecursionError, UnicodeError) as exc:
        raise ReplayError('Expected bounded finite JSON') from exc
    if len(result) > MAX_BYTES:
        raise ReplayError('Input exceeds the byte budget')
    return result


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def finite(value: object, minimum: float, maximum: float, label: str) -> float:
    if type(value) not in (int, float):
        raise ReplayError(f'{label} must be a number, not a boolean')
    try:
        good = math.isfinite(value) and minimum <= value <= maximum
    except (OverflowError, ValueError):
        good = False
    if not good:
        raise ReplayError(f'{label} is nonfinite or outside its bounds')
    return float(value)


def validate_trace(trace: object) -> dict[str, Any]:
    t = exact(trace, {'schema', 'id', 'task_family', 'split', 'context', 'provenance', 'nodes'}, 'trace')
    canonical(t)
    if t['schema'] != 'venture.recorded-discovery.v1':
        raise ReplayError('Unknown trace schema')
    identity(t['id'], 'trace ID'); identity(t['task_family'], 'task family')
    if not isinstance(t['split'], str) or t['split'] not in ('development', 'held-out'):
        raise ReplayError('Unknown data split')
    context = exact(t['context'], CONTEXT_FIELDS, 'context')
    if any(not isinstance(v, str) or not DIGEST.fullmatch(v) for v in context.values()):
        raise ReplayError('Freeze exact model/prompt/evaluator/environment/metric/tool/benchmark digests')
    p = exact(t['provenance'], {'kind', 'native_run_id', 'artifact_ref'}, 'provenance')
    if p['kind'] == 'synthetic':
        if p['native_run_id'] is not None or p['artifact_ref'] is not None:
            raise ReplayError('Synthetic traces cannot claim native run or artifact identity')
    elif p['kind'] == 'unverified-export':
        identity(p['native_run_id'], 'unverified native run ID')
        ref = exact(p['artifact_ref'], {'id', 'version'}, 'artifact reference')
        identity(ref['id'], 'artifact ID')
        if type(ref['version']) is not int or not 1 <= ref['version'] <= 1000000:
            raise ReplayError('Invalid unverified artifact version')
    else:
        raise ReplayError('Provenance cannot claim authentication by this offline checker')
    nodes = t['nodes']
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= MAX_NODES:
        raise ReplayError('Expected a bounded, nonempty node list')
    by_id, children, roots = {}, {}, []
    for n in nodes:
        exact(n, {'id', 'parent', 'order', 'status', 'score', 'cost_units'}, 'node')
        nid = identity(n['id'], 'node ID')
        if nid in by_id:
            raise ReplayError('Duplicate node ID')
        if n['parent'] is not None:
            identity(n['parent'], 'parent ID')
        else:
            roots.append(nid)
        if type(n['order']) is not int or not 0 <= n['order'] <= MAX_NODES:
            raise ReplayError('Invalid generation ordinal')
        if not isinstance(n['status'], str) or n['status'] not in ('pass', 'fail', 'unknown'):
            raise ReplayError('Unknown recorded evaluation status')
        if n['status'] == 'pass':
            finite(n['score'], 0, 1, 'normalized higher-is-better score')
        elif n['score'] is not None:
            raise ReplayError('Failed/unknown evaluations cannot carry a successful score')
        finite(n['cost_units'], 0, 1000000000, 'recorded cost')
        by_id[nid] = dict(n)
    if len(roots) != 1:
        raise ReplayError('A trace must have exactly one root')
    root = roots[0]
    if by_id[root]['status'] != 'pass':
        raise ReplayError('The initial incumbent requires a recorded successful evaluation')
    ordinals = set()
    for nid, n in by_id.items():
        if n['parent'] is None:
            continue
        if n['parent'] not in by_id:
            raise ReplayError('Unrecorded parent transition is unsupported')
        key = (n['parent'], n['order'])
        if key in ordinals:
            raise ReplayError('Duplicate sibling generation ordinal')
        ordinals.add(key)
        children.setdefault(n['parent'], []).append(nid)
    for ids in children.values():
        ids.sort(key=lambda nid: by_id[nid]['order'])
    # Every non-root has one parent, so reachability of all nodes excludes cycles.
    seen, stack = set(), [root]
    while stack:
        nid = stack.pop()
        if nid in seen:
            raise ReplayError('Recorded graph contains a cycle')
        seen.add(nid)
        stack.extend(children.get(nid, []))
    if len(seen) != len(by_id):
        raise ReplayError('Disconnected nodes or cyclic parent relations')
    return {'trace': t, 'nodes': by_id, 'children': children, 'root': root, 'sha256': digest(t)}


def replay(trace: object, policy: str, max_evaluations: int) -> dict:
    if not isinstance(policy, str) or policy not in POLICIES:
        raise ReplayError('Only the three built-in, non-executable policies are supported')
    if type(max_evaluations) is not int or not 1 <= max_evaluations <= MAX_STEPS:
        raise ReplayError('Evaluation budget must be 1..1000')
    prepared = validate_trace(trace)
    nodes, children, root = prepared['nodes'], prepared['children'], prepared['root']
    observed = {root: nodes[root]}
    frontier, serial = [], 0

    def reveal(parent: str, depth: int) -> None:
        nonlocal serial
        for nid in children.get(parent, []):
            # Only information known when the parent has been evaluated.
            # Candidate IDs, scores, costs, status and child counts never rank it.
            parent_value = observed[parent]['score']
            frontier.append((nid, depth, serial, -1.0 if parent_value is None else parent_value))
            serial += 1

    reveal(root, 1)
    selected, unknown = [], []
    score = nodes[root]['score']
    best_id, charged = root, 0.0
    while frontier and len(selected) < max_evaluations:
        def priority(item):
            _nid, depth, ordinal, parent_value = item
            if policy == 'depth-first':
                return (-depth, ordinal)
            if policy == 'best-observed-parent':
                return (-parent_value, ordinal)
            return (depth, ordinal)
        next_item = min(frontier, key=priority)
        frontier.remove(next_item)
        nid, depth, _ordinal, _parent_value = next_item
        # Reveal outcome ONLY AFTER selecting the action; exact recorded support.
        outcome = nodes[nid]
        observed[nid] = outcome
        selected.append(nid)
        charged += outcome['cost_units']
        if outcome['status'] == 'pass' and outcome['score'] > score:
            score, best_id = outcome['score'], nid
        if outcome['status'] == 'unknown':
            unknown.append(nid)
        reveal(nid, depth + 1)
    return {'trace_id': trace['id'], 'task_family': trace['task_family'],
            'trace_sha256': prepared['sha256'], 'policy': policy,
            'recorded_best_score': score, 'best_recorded_node': best_id,
            'evaluated_nodes': selected, 'unknown_evaluations': unknown,
            'remaining_recorded_frontier': len(frontier),
            'selected_recorded_cost_units': charged,
            'original_collection_cost_units': sum(n['cost_units'] for n in nodes.values()),
            'prospective_score': None, 'promotion_authorized': False,
            'interpretation': 'retrospective-on-recorded-tree-only'}


def study(packet: object) -> dict:
    data = exact(packet, {'schema', 'incumbent_policy', 'max_evaluations', 'traces'}, 'study')
    canonical(data)
    if data['schema'] != 'venture.replay-study.v1':
        raise ReplayError('Unknown study schema')
    incumbent = data['incumbent_policy']
    if not isinstance(incumbent, str) or incumbent not in POLICIES:
        raise ReplayError('Unknown incumbent policy')
    traces = data['traces']
    if not isinstance(traces, list) or not 2 <= len(traces) <= MAX_TRACES:
        raise ReplayError('Need 2..64 traces including both declared splits')
    parsed = [validate_trace(t) for t in traces]
    if sum(len(p['nodes']) for p in parsed) > MAX_TOTAL_NODES:
        raise ReplayError('Combined study exceeds the node budget')
    if len({t['id'] for t in traces}) != len(traces):
        raise ReplayError('Duplicate trace ID')
    if len({digest(t['context']) for t in traces}) != 1:
        raise ReplayError('Different model/prompt/evaluator/environment/metric/tool/benchmark contexts cannot share this replay study')
    splits = {s: [t for t in traces if t['split'] == s] for s in ('development', 'held-out')}
    if any(not t for t in splits.values()):
        raise ReplayError('Both development and held-out traces are required')
    dev_families = {t['task_family'] for t in splits['development']}
    hold_families = {t['task_family'] for t in splits['held-out']}
    if dev_families & hold_families:
        raise ReplayError('Task-family leakage across development and held-out splits')
    # Prevent exact outcomes being relabelled as a different supposedly held-out task.
    if {digest(t['nodes']) for t in splits['development']} & {digest(t['nodes']) for t in splits['held-out']}:
        raise ReplayError('Identical discovery histories relabelled across splits')
    if any(n['status'] == 'unknown' for t in traces for n in t['nodes']):
        raise ReplayError('Study cannot select a policy from incomplete recorded outcomes')

    def evaluate(policy, batch):
        results = [replay(t, policy, data['max_evaluations']) for t in batch]
        # Equal weight per task family, not per repeated run or tree node.
        families = sorted({r['task_family'] for r in results})
        means = [sum(r['recorded_best_score'] for r in results if r['task_family'] == f)
                 / sum(r['task_family'] == f for r in results) for f in families]
        return {'mean_family_score': sum(means) / len(means), 'results': results}

    development = {p: evaluate(p, splits['development']) for p in POLICIES}
    # Incumbent wins ties. Held-out results do not influence this selection.
    ranking = [incumbent] + [p for p in POLICIES if p != incumbent]
    selected = max(ranking, key=lambda p: development[p]['mean_family_score'])
    hold_candidate = evaluate(selected, splits['held-out'])
    hold_incumbent = evaluate(incumbent, splits['held-out'])
    delta = hold_candidate['mean_family_score'] - hold_incumbent['mean_family_score']
    return {'schema': 'venture.replay-report.v1', 'input_sha256': digest(data),
            'status': 'retrospective-evidence-only', 'selected_policy': selected,
            'incumbent_policy': incumbent, 'development': development,
            'held_out_candidate': hold_candidate, 'held_out_incumbent': hold_incumbent,
            'held_out_mean_difference': delta,
            'recorded_holdout_regression': delta < 0,
            'promotion_authorized': False, 'live_execution': False,
            'artifact_saved': False, 'provenance_authenticated': False,
            'limitations': [
                'Not Dream-RSI reproduction or a learned world model.',
                'No new branch/action outcome can be inferred from this archive.',
                'Model/evaluator prompts and environment are frozen by declared hashes, not authenticated here.',
                'Recorded costs exclude new policy generation, collection overhead and real scheduling interference.',
                'Hold-out labels are caller-supplied; repeated reuse or semantic duplication is not detectable here.',
                'Only declared families receive equal weight; no confidence interval or prospective efficacy is claimed.',
                'Native permission, artifact, approval and live evaluation gates remain external and mandatory.',
            ]}


def load(path: Path) -> object:
    path = path.expanduser().absolute()
    if path.resolve(strict=True) != path:
        raise ReplayError('Input path must not redirect through symlinks')
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
        raise ReplayError('Input must be a bounded regular file')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        after = os.fstat(stream.fileno())
        if not stat.S_ISREG(after.st_mode) or (after.st_dev, after.st_ino) != (info.st_dev, info.st_ino):
            raise ReplayError('Input changed while opening')
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ReplayError('Input grew beyond its read budget')
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ReplayError('Duplicate JSON object key')
            obj[key] = value
        return obj
    try:
        return json.loads(raw, object_pairs_hook=no_duplicates,
                          parse_constant=lambda _value: (_ for _ in ()).throw(ReplayError('Nonfinite JSON constant')))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ReplayError('Malformed JSON input') from exc


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, required=True, help='Explicit source-controlled synthetic or owner-exported JSON')
    args = parser.parse_args(argv)
    try:
        result = study(load(args.study))
    except (ReplayError, OSError, RecursionError, ValueError) as exc:
        print(json.dumps({'status': 'blocked-invalid-input', 'reason': str(exc) if isinstance(exc, ReplayError) else 'Unreadable or malformed input',
                          'promotion_authorized': False, 'live_execution': False}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))
    return 0  # Means valid offline computation only, NEVER deployment acceptance.


if __name__ == '__main__':
    raise SystemExit(main())
