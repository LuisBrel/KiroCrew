"""Execute the native workflow source against deterministic model doubles.

This exercises actual workflow Python, not live model/tool admission or host
receipts. The separate optional test validates with an installed Core validator.
"""
from __future__ import annotations

import ast
import asyncio
from contextlib import contextmanager
import copy
import importlib.util
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / 'workflows/coordination_plan.py'
SPEC = importlib.util.spec_from_file_location('venture_coordination_plan', SOURCE)
W = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(W)


def args():
    return dict(request_id='synthetic-example', objective='Plan a bounded website feature',
                repository='example/project', candidate_sha='a'*40,
                working_mode='build-with-me', constraints=['No implementation in this planning run'])


def outputs(area='web-aws', verdict='ready-for-owner-review'):
    return [dict(area=area, reason='Synthetic routing explanation'),
            dict(summary='A proposed plan, not an implementation',
                 steps=['Confirm scope', 'Implement in a later approved run', 'Review and verify'],
                 risks=['Host capability admission is not yet verified'], questions=[]),
            dict(verdict=verdict, findings=['Synthetic review: verify the host capabilities'])]


class Context:
    def __init__(self, inputs=None, results=None):
        self.args = args() if inputs is None else inputs
        self.results = outputs() if results is None else results
        self.calls = []
        self.phases = []

    @contextmanager
    def phase(self, title):
        self.phases.append(title)
        yield

    async def agent(self, prompt, **kwargs):
        self.calls.append((prompt, kwargs))
        value = self.results[len(self.calls)-1]
        if isinstance(value, BaseException):
            raise value
        return copy.deepcopy(value)


def run(ctx):
    return asyncio.run(W.workflow(ctx))


@pytest.mark.parametrize('area', sorted(W.ROUTES))
@pytest.mark.parametrize('mode', W.MODES)
def test_coordinator_lead_and_separate_reviewer_with_all_modes(area, mode):
    inputs = args(); inputs['working_mode'] = mode
    ctx = Context(inputs, outputs(area)); before = copy.deepcopy(inputs)
    result = run(ctx)
    planner, reviewer = W.ROUTES[area]
    assert planner != reviewer
    assert [x[1]['agent'] for x in ctx.calls] == ['chief-of-staff', planner, reviewer]
    assert result['requested_agents'] == ['chief-of-staff', planner, reviewer]
    assert len(ctx.phases) == 3 and len(ctx.calls) == 3
    assert inputs == before
    assert all(set(options) == {'agent', 'label', 'schema'} for _, options in ctx.calls)
    assert result['status'] == 'ready-for-owner-review'
    assert result['implementation_authorized'] is False
    assert result['reviewer_identity_authenticated_here'] is False
    assert result['artifact_saved'] is False
    assert result['artifact_proposal']['kind'] == 'json'
    assert 'slug' not in result['artifact_proposal'] and 'version' not in result['artifact_proposal']
    assert 'task_id' not in result and 'workflow_run_id' not in result
    assert all('Do not execute commands' in prompt for prompt, _ in ctx.calls)


@pytest.mark.parametrize('bad', [None, False, [], 'text', {}, {'area':'other','reason':'x'},
                                 {'area':[],'reason':'x'}, {'area':'web-aws','reason':''},
                                 {'area':'web-aws','reason':'x','agent':'unapproved'}])
def test_invalid_routing_result_never_invokes_a_specialist(bad):
    ctx = Context(results=[bad])
    result = run(ctx)
    assert len(ctx.calls) == 1 and result['status'] == 'blocked-invalid-routing-result'
    assert result['plan'] is None and result['artifact_proposal'] is None


@pytest.mark.parametrize('bad', [None, False, [], {},
    {'summary':'x','steps':[],'risks':[],'questions':[]},
    {'summary':'x','steps':['x']*13,'risks':[],'questions':[]},
    {'summary':'x','steps':['x'],'risks':False,'questions':[]},
    {'summary':'x','steps':['x'],'risks':[],'questions':[], 'approved':True}])
def test_invalid_plan_stops_before_review(bad):
    values = outputs();values[1] = bad
    ctx = Context(results=values);result=run(ctx)
    assert len(ctx.calls)==2 and result['status']=='blocked-invalid-specialist-result'
    assert result['review'] is None and result['artifact_proposal'] is None


@pytest.mark.parametrize('bad', [None,False,[],{}, {'verdict':'PASS','findings':[]},
    {'verdict':'needs-revision','findings':[]},
    {'verdict':'ready-for-owner-review','findings':[], 'authorized':True}])
def test_bad_review_preserves_plan_but_never_converts_to_success(bad):
    values=outputs();values[2]=bad;ctx=Context(results=values);result=run(ctx)
    assert len(ctx.calls)==3 and result['status']=='blocked-invalid-review-result'
    assert result['plan']==values[1] and result['implementation_authorized'] is False
    assert result['artifact_proposal']['content']['review'] is None


def test_reviewer_rejection_is_visible_without_autonomous_retry():
    ctx=Context(results=outputs(verdict='needs-revision'));result=run(ctx)
    assert result['status']=='needs-revision' and len(ctx.calls)==3


@pytest.mark.parametrize('field,value', [
    ('request_id','../other'), ('request_id',True), ('objective',''), ('objective','x'*6001),
    ('repository','https://github.com/example/project'), ('repository','../project'),
    ('candidate_sha','main'), ('candidate_sha','A'*40), ('working_mode','auto-approve'),
    ('constraints','text'), ('constraints',['x']*13), ('objective','hidden\u200btext'),
    ('objective','hidden\ud800text'), ('repository','example/project\n'),
])
def test_invalid_input_is_refused_before_any_agent_call(field,value):
    data=args();data[field]=value;ctx=Context(inputs=data)
    with pytest.raises(ValueError):run(ctx)
    assert ctx.calls == []


@pytest.mark.parametrize('field', ['agent','model','cwd','session','auto_approve','approved'])
def test_caller_cannot_inject_dispatch_or_permission_fields(field):
    data=args();data[field]='unapproved';ctx=Context(inputs=data)
    with pytest.raises(ValueError):run(ctx)
    assert ctx.calls==[]


def test_cancellation_is_propagated_without_retry_or_fake_completion():
    ctx=Context(results=[asyncio.CancelledError()])
    with pytest.raises(asyncio.CancelledError):run(ctx)
    assert len(ctx.calls)==1


def test_unexpected_context_error_is_not_silenced_as_an_approved_plan():
    ctx=Context(results=[RuntimeError('host unavailable')])
    with pytest.raises(RuntimeError):run(ctx)
    assert len(ctx.calls)==1


def test_workflow_has_no_imports_io_private_context_or_unwired_ports():
    tree=ast.parse(SOURCE.read_text())
    for node in ast.walk(tree):
        assert not isinstance(node,(ast.Import,ast.ImportFrom))
        if isinstance(node,ast.Name):
            assert node.id not in {'open','eval','exec','compile','__import__','getattr','setattr'}
        if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name) and node.value.id=='ctx':
            assert node.attr in {'args','phase','agent'}
    meta=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='META' for t in n.targets))
    assert isinstance(ast.literal_eval(meta.value),dict)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='agent']
    assert len(calls)==3
    assert not any(isinstance(n,(ast.For,ast.While,ast.AsyncFor)) for n in ast.walk(next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef))))


def test_native_core_validator_when_an_exact_checkout_is_supplied(monkeypatch):
    root=os.environ.get('KIROCREW_TEST_ROOT')
    if not root:pytest.skip('Native Core checkout not connected; not a host acceptance result')
    source=Path(root).resolve(strict=True)/'src/kiro_crew/workflows/validate.py'
    spec=importlib.util.spec_from_file_location('native_workflow_validator',source)
    module=importlib.util.module_from_spec(spec);monkeypatch.setitem(sys.modules,spec.name,module);spec.loader.exec_module(module)
    result=module.validate(SOURCE.read_text())
    assert result.ok, result.errors
    assert module.check_ctx_surface(SOURCE.read_text(),module.CORE_CTX_SURFACE)==[]


def test_uncovered_task_is_not_forced_into_the_nearest_specialist():
    ctx=Context(results=[{'area':'uncovered','reason':'This request is outside the four mapped planning areas'}])
    result=run(ctx)
    assert len(ctx.calls)==1 and result['status']=='blocked-uncovered-scope'
    assert result['implementation_authorized'] is False


def test_total_request_budget_is_checked_before_dispatch():
    value=args();value['objective']='x'*6000;value['constraints']=['x'*1000]*12
    ctx=Context(inputs=value)
    with pytest.raises(ValueError,match='budget'):run(ctx)
    assert ctx.calls==[]


def test_large_combined_plan_does_not_overflow_the_review_prompt():
    values=outputs();values[1]['steps']=['x'*1500]*12;values[1]['risks']=['x'*1500]*12
    ctx=Context(results=values);result=run(ctx)
    assert len(ctx.calls)==2 and result['status']=='blocked-invalid-specialist-result'
