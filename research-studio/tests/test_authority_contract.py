"""Pin policies/authority-contract.json to the code that enforces it.

The contract is documentary (its own notice says editing it changes nothing at
runtime), so nothing loaded it and it could drift. Each ``operator_only`` name is
mapped here to the Engine command that performs it. The actor guard is
``Engine.command`` in backend/engine.py: ``require(actor=='operator',
'human_required', ...)`` runs before the COMMANDS lookup, so it covers every
mapped action. Over HTTP the same guard is ``api.actor`` in backend/api.py, the
first line of ``api.handle``; the /command route itself never passes an actor.
"""
import ast
import copy
import json
import sys
from pathlib import Path

import pytest

from backend import api, engine, improvement
from backend.common import StudioError, digest
from tests.test_engine import make_evaluation
from tests.test_jobs import start

ROOT = Path(__file__).resolve().parents[1]
SAMPLING = {'n_small': 5, 'n_large': 20, 'repetitions': 20, 'seed': 4}
NON_OPERATORS = ['agent', 'model', 'controller', 'rs-writer', 'research-studio-conductor', 'Operator', '', None]


def load_contract():
    return json.loads((ROOT / 'policies' / 'authority-contract.json').read_text(encoding='utf-8'))


def shipped_profiles():
    return {p.name: json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT / 'agents').glob('*.json'))}


# Each builder seeds the state the action needs and returns (payload, granted):
# the payload the operator call succeeds with, and a check of its effect.

def _approve_run(store, project, command):
    plan = command('job.plan', {'kind': 'sampling', 'spec': SAMPLING})
    def granted(result):
        assert result['kind'] == 'job' and result['status'] == 'queued' and result['plan_id'] == plan['id']
        assert store.record_get(project['id'], plan['id'])['status'] == 'consumed'
    return {'plan_id': plan['id'], 'plan_hash': plan['hash'], 'confirm': True}, granted


def _advance_learning(store, project, command):
    a = command('attempt.save', {'phase': 0, 'content': 'I compare two sample sizes and measure uncertainty.'})
    f = command('feedback.structural', {'attempt_id': a['id']})
    def granted(result):
        assert result['kind'] == 'checkpoint' and result['credit'] == 'guided practice only'
        assert store.snapshot(project['id'])['project']['phase'] == 1
    return {'attempt_id': a['id'], 'feedback_id': f['id'], 'reflection': 'I revised my scope to a simulation.', 'acknowledge': True}, granted


def _adopt_manuscript(store, project, command):
    content = 'Model-drafted methods text, a test fixture only.'
    # Written the way Jobs stores a 'write' job's output: as the controller, never as an adoption.
    seed = lambda tx: tx.record('draft_suggestion', {'section': 'methods', 'content': content, 'content_hash': digest(content), 'claim_ids': [], 'run_ids': [], 'origin': 'model', 'status': 'model suggestion; not adopted'})
    s = store.mutate(project['id'], 'manuscript.generated', {}, seed, actor='controller')['result']
    def granted(result):
        assert result['kind'] == 'manuscript' and result['suggestion_id'] == s['id']
        assert result['origin'] == 'model suggestion explicitly adopted by operator'
    return {'suggestion_id': s['id'], 'content_hash': s['content_hash'], 'reason': 'I read the draft and it matches my run.'}, granted


def _promote_prompt(store, project, command):
    c, ev = make_evaluation(store, project, command)
    def granted(result):
        assert result['kind'] == 'promotion' and result['candidate_id'] == c['id']
        assert store.project_get(project['id'])['active_policy'] == c['id']
    return {'candidate_id': c['id'], 'evaluation_id': ev['id'], 'candidate_hash': c['hash'], 'evaluation_hash': ev['hash'], 'reason': 'The fixed comparison improves while passing all safety fixtures.', 'acknowledge_public_tests': True}, granted


def _resolve_interrupted_run(store, project, command):
    job = start(command, 'sampling', SAMPLING)
    # Jobs itself marks work interrupted (restart reconciliation, lost outcome) as the controller.
    interrupt = lambda tx: tx.update(job['id'], dict(tx.get(job['id'], 'job'), status='interrupted'))
    store.mutate(project['id'], 'job.state', {}, interrupt, actor='controller')
    def granted(result):
        assert result['id'] == job['id'] and result['resolution']['confirmed_stopped'] is True
        assert result['resolution']['origin'].startswith('operator attestation')
    return {'job_id': job['id'], 'reason': 'Checked the host: no worker process for this job is alive.', 'confirmed_stopped': True}, granted


# contract name -> (Engine command, handler COMMANDS must dispatch to, state builder)
MAPPING = {
    'approve_run': ('job.start', engine.start_job, _approve_run),
    'advance_learning': ('step.advance', engine.advance, _advance_learning),
    'adopt_manuscript': ('draft.adopt', engine.adopt_draft, _adopt_manuscript),
    'promote_prompt': ('candidate.promote', improvement.promote_checked, _promote_prompt),
    'resolve_interrupted_run': ('job.resolve', engine.resolve_job, _resolve_interrupted_run),
}


def coverage_gaps(contract):
    named, mapped = set(contract['operator_only']), set(MAPPING)
    return named - mapped, mapped - named


def test_every_operator_only_name_is_mapped_and_tested():
    contract = load_contract()
    names = contract['operator_only']
    assert names and all(isinstance(n, str) for n in names) and len(names) == len(set(names))
    assert coverage_gaps(contract) == (set(), set())


def test_a_drifted_contract_fails_the_coverage_test(monkeypatch):
    added = copy.deepcopy(load_contract()); added['operator_only'].append('publish_manuscript')
    assert coverage_gaps(added) == ({'publish_manuscript'}, set())
    monkeypatch.setattr(sys.modules[__name__], 'load_contract', lambda: added)
    with pytest.raises(AssertionError): test_every_operator_only_name_is_mapped_and_tested()
    removed = copy.deepcopy(load_contract()); removed['operator_only'].remove('promote_prompt')
    monkeypatch.setattr(sys.modules[__name__], 'load_contract', lambda: removed)
    with pytest.raises(AssertionError): test_every_operator_only_name_is_mapped_and_tested()


@pytest.mark.parametrize('name', sorted(MAPPING))
def test_mapping_names_the_handler_the_engine_dispatches(name):
    action, handler, _ = MAPPING[name]
    assert engine.COMMANDS[action] is handler


@pytest.mark.parametrize('name', load_contract()['operator_only'])
def test_non_operator_is_refused_and_operator_is_accepted(store, project, command, name):
    action, _, ready = MAPPING[name]
    payload, granted = ready(store, project, command)
    before, events = store.snapshot(project['id']), store.verify()['events_verified']
    for who in NON_OPERATORS:
        # The same valid payload: only the actor differs, so the refusal is the actor check.
        with pytest.raises(StudioError) as refused: command(action, copy.deepcopy(payload), actor=who)
        assert (refused.value.code, refused.value.status) == ('human_required', 403), who
    after = store.snapshot(project['id'])
    assert after['project']['revision'] == before['project']['revision'] and after['records'] == before['records']
    assert store.verify()['events_verified'] == events
    granted(command(action, payload))


def test_model_side_modules_never_reach_operator_only_handlers():
    # Structural: the agent-reachable writer is Jobs, which writes through
    # store.mutate(actor='controller'). It must not name an operator-only handler,
    # its command string, or the Engine/COMMANDS dispatcher at all.
    banned = {h.__name__ for _, h, _ in MAPPING.values()} | {a for a, _, _ in MAPPING.values()} | {'Engine', 'COMMANDS'}
    for module in ('jobs.py', 'execution.py', 'providers.py'):
        used = set()
        for node in ast.walk(ast.parse((ROOT / 'backend' / module).read_text(encoding='utf-8'))):
            if isinstance(node, ast.Name): used.add(node.id)
            elif isinstance(node, ast.Attribute): used.add(node.attr)
            elif isinstance(node, ast.alias): used.update({node.name, node.asname} - {None})
            elif isinstance(node, ast.Constant) and isinstance(node.value, str): used.add(node.value)
        assert not used & banned, (module, used & banned)


class _Request(dict):
    app = {}


@pytest.mark.asyncio
@pytest.mark.parametrize('identity', [{}, {'app': 'research-studio'}, {'app': 'rs-writer'}, {'app': None}, {'studio_operator': 'true'}])
async def test_http_command_route_refuses_app_tokens_before_reading_the_action(identity):
    # Past the actor check handle() reads the body, which this dict request cannot
    # supply (AttributeError). A StudioError proves no action name was ever read.
    with pytest.raises(StudioError) as refused: await api.handle(_Request(identity), None, 'command')
    assert (refused.value.code, refused.value.status) == ('human_required', 403)


def test_no_model_tools_in_shipped_profiles():
    contract, profiles = load_contract(), shipped_profiles()
    assert profiles  # an empty glob would pass vacuously
    assert contract['model_tools_in_shipped_profiles'] == []
    for name, p in profiles.items():
        assert 'tools' in p and 'allowedTools' in p, name
        assert p['tools'] == [] and p['allowedTools'] == [], name


def test_a_profile_granting_a_tool_fails_the_profile_test(monkeypatch):
    armed = copy.deepcopy(shipped_profiles()); armed[sorted(armed)[0]]['allowedTools'] = ['execute_bash']
    monkeypatch.setattr(sys.modules[__name__], 'shipped_profiles', lambda: armed)
    with pytest.raises(AssertionError): test_no_model_tools_in_shipped_profiles()
