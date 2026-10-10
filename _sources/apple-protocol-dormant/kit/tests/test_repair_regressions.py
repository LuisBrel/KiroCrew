from __future__ import annotations
import importlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from apple_agents_core.catalog import load_context
from apple_agents_core.checkpoints import create_checkpoint, validate_checkpoint
from apple_agents_core.engine import AgentEngine, run_demo
from apple_agents_core.errors import AgentSystemError, PolicyViolationError
from apple_agents_core.models import CyclePolicy, RunState
from apple_agents_core.providers import MockAgentProvider

ROOT = Path(__file__).resolve().parents[1]


def feature(path: Path) -> Path:
    path.write_text('# Feature\n\n## Problem\nP\n\n## User outcome\nO\n\n## In scope\nI\n\n## Out of scope\nO\n\n## Acceptance criteria\n- A\n')
    return path


def planned(tmp_path: Path, approve=True, policy=None):
    engine = AgentEngine(tmp_path, policy=policy)
    specification = feature(tmp_path/'FEATURE.md')
    result = engine.plan(specification, auto_approve=approve)
    return engine, result, specification


def expire(engine, result):
    with engine.db.transaction() as conn:
        conn.execute('UPDATE approvals SET expires_at = ? WHERE id = ?', ((datetime.now(UTC)-timedelta(seconds=1)).isoformat(), result['approval_id']))


def test_dry_run_and_empty_snapshot_do_not_initialize(tmp_path):
    engine = AgentEngine(tmp_path)
    assert not engine.state_dir.exists()
    assert engine.dashboard_snapshot()['run'] is None
    assert engine.initialize(dry_run=True)['dry_run']
    assert not engine.state_dir.exists()
    assert engine.plan(feature(tmp_path/'F.md'),dry_run=True)['dry_run']
    assert not engine.state_dir.exists()


def test_reject_live_and_spoofed_mock_before_execution(tmp_path):
    class Fake:
        name = 'mock'
        def execute(self, request): pytest.fail('must not execute')
    class Derived(MockAgentProvider): pass
    for provider in (Fake(), Derived()):
        with pytest.raises(PolicyViolationError,match='simulator'):
            AgentEngine(tmp_path,provider=provider)
    engine, result, _ = planned(tmp_path)
    engine.provider = Fake()
    with pytest.raises(PolicyViolationError,match='Live providers'):
        engine.run()
    assert engine.db.get_run(result['run_id'])['state'] == 'AWAITING_APPROVAL'
    assert engine.db.budget_totals(result['run_id'])['tool_calls'] is None


def test_mock_completion_is_not_test_review_or_release_evidence(tmp_path):
    engine, result, _ = planned(tmp_path)
    assert engine.validate()['ok'] is False
    completed = engine.run()
    assert completed['execution_mode'] == 'SIMULATION'
    assert completed['release_ready'] is False
    assert not engine.release_check()['ready']
    assert engine.validate()['scope'] == 'simulation_record_consistency_only'
    for item in engine.db.list_handoffs(result['run_id']):
        payload = item['payload']
        assert not payload['tests_executed']
        assert not payload['files_changed']
        assert not payload['commands_executed']
        assert not payload['acceptance_criteria_addressed']
        assert payload['tests_not_executed'] and payload['remaining_work']
        assert payload['starting_commit'] == 'NOT_APPLICABLE_SIMULATION'
    assert all(review['status'] == 'SIMULATED' for review in engine.db.list_reviews(result['run_id']))
    assert engine.dashboard_snapshot()['tests'] == []


def test_approval_expires_between_decision_and_consumption(tmp_path):
    engine, result, _ = planned(tmp_path,approve=False)
    engine.db.decide_approval(result['approval_id'],True,'operator')
    expire(engine,result)
    with pytest.raises(PolicyViolationError,match='expired'):
        engine.db.consume_approval(result['approval_id'],'plan.execute',engine._approval_scope(result['run_id']))
    with pytest.raises(PolicyViolationError): engine.run()
    assert engine.db.get_run(result['run_id'])['state'] == 'AWAITING_APPROVAL'
    assert engine.dashboard_snapshot()['approvals'][0]['state'] == 'EXPIRED'


@pytest.mark.parametrize('changed',['feature','task','policy'])
def test_plan_scope_changes_invalidate_approval(tmp_path, changed):
    engine,result,specification=planned(tmp_path)
    if changed=='feature': specification.write_text(specification.read_text()+'\nChanged criterion.\n')
    elif changed=='policy': engine.policy.maximum_tool_calls += 1
    else:
        with engine.db.transaction() as conn:
            conn.execute('UPDATE tasks SET title = ? WHERE run_id = ? AND id = ?',('Modified task',result['run_id'],'PROD-001'))
    with pytest.raises(PolicyViolationError): engine.run()
    assert engine.db.get_run(result['run_id'])['iteration'] == 0


def test_expired_resume_preserves_paused_state(tmp_path):
    engine,result,_=planned(tmp_path)
    engine.db.transition_run(result['run_id'],RunState.RUNNING,actor='test')
    engine.pause(); expire(engine,result)
    with pytest.raises(PolicyViolationError): engine.run()
    assert engine.db.get_run(result['run_id'])['state']=='PAUSED'
    with pytest.raises(PolicyViolationError): engine.resume()
    assert engine.db.get_run(result['run_id'])['state']=='PAUSED'


def test_budget_and_iteration_limits_cannot_be_reset_by_calling_run_again(tmp_path):
    budget_dir=tmp_path/'budget'; budget_dir.mkdir()
    engine,result,_=planned(budget_dir,policy=CyclePolicy(maximum_tool_calls=1))
    with pytest.raises(PolicyViolationError,match='budget'): engine.run()
    assert engine.db.budget_totals(result['run_id'])['tool_calls']==1
    with pytest.raises(PolicyViolationError): engine.run()
    assert engine.db.budget_totals(result['run_id'])['tool_calls']==1
    loop_dir=tmp_path/'loop'; loop_dir.mkdir()
    engine,result,_=planned(loop_dir,policy=CyclePolicy(maximum_iterations=1))
    with pytest.raises(AgentSystemError,match='maximum iterations'): engine.run()
    assert engine.db.get_run(result['run_id'])['iteration']==1
    with pytest.raises(AgentSystemError): engine.run()
    assert engine.db.get_run(result['run_id'])['iteration']==1


def test_checkpoint_identity_overwrite_and_stored_digest(tmp_path):
    engine,result,_=planned(tmp_path)
    cp=create_checkpoint(engine.db,engine.state_dir,result['run_id'],1,{'run_id':'spoof','iteration':99})
    metadata=validate_checkpoint(Path(cp['path']),cp['sha256'])
    assert metadata['run_id']==result['run_id'] and metadata['iteration']==1
    with pytest.raises(AgentSystemError,match='replace'): create_checkpoint(engine.db,engine.state_dir,result['run_id'],1,{})
    with pytest.raises(AgentSystemError): validate_checkpoint(Path(cp['path']),'f'*64)


def test_restore_invalidates_previous_authority(tmp_path):
    engine,result,_=planned(tmp_path)
    cp=create_checkpoint(engine.db,engine.state_dir,result['run_id'],1,{})
    engine.restore_checkpoint(cp['id'])
    assert all(a['state']=='EXPIRED' for a in engine.db.list_approvals(result['run_id']))
    with pytest.raises(PolicyViolationError): engine.run()


def test_legacy_records_never_become_live_evidence(tmp_path):
    engine,result,_=planned(tmp_path)
    with engine.db.transaction() as conn: conn.execute("UPDATE runs SET execution_mode='UNVERIFIED' WHERE id=?",(result['run_id'],))
    with pytest.raises(PolicyViolationError,match='Legacy'): engine.run()
    assert engine.db.get_run(result['run_id'])['state']=='AWAITING_APPROVAL'
    assert not engine.release_check()['ready']


def test_demo_returns_existing_paths(tmp_path):
    result=run_demo(tmp_path)
    assert Path(result['workspace']).is_dir()
    assert Path(result['report']).is_file()
    assert Path(result['report']).is_relative_to(result['workspace'])


def test_full_role_context_and_unknown_skill_rejection():
    packet=load_context(ROOT,'ios-engineer')
    assert 'Apple Protocol core execution contract' in packet['instructions']
    assert '## Mission' in packet['instructions']
    assert 'swiftui-component-construction' in packet['skill_ids']
    assert all(len(source['sha256'])==64 for source in packet['sources'])
    with pytest.raises(PolicyViolationError): load_context(ROOT,'not-registered')
    with pytest.raises(PolicyViolationError): load_context(ROOT,'ios-engineer',['does-not-exist'])


def api(monkeypatch,tmp_path):
    monkeypatch.setenv('APPLE_AGENTS_WORKSPACE',str(tmp_path))
    monkeypatch.setenv('APPLE_AGENTS_API_TOKEN','local-test-credential')
    module=importlib.reload(importlib.import_module('control_plane_api.app'))
    return module,TestClient(module.app),{'Authorization':'Bearer local-test-credential'}


def test_api_empty_snapshot_is_usable_and_secure(monkeypatch,tmp_path):
    module,client,headers=api(monkeypatch,tmp_path)
    assert client.get('/v1/snapshot').status_code==401
    response=client.get('/v1/snapshot',headers=headers)
    assert response.status_code==200 and response.json()['tasks']==[]
    assert response.json()['schema_version']==1
    assert response.headers['cache-control']=='no-store'
    assert response.headers['referrer-policy']=='no-referrer'
    assert not module.engine.state_dir.exists()


def test_api_mutations_bound_to_run_and_confirmation(monkeypatch,tmp_path):
    module,client,headers=api(monkeypatch,tmp_path)
    first=module.engine.plan(feature(tmp_path/'FIRST.md'))
    second=module.engine.plan(feature(tmp_path/'SECOND.md'))
    for payload,code in [({'run_id':second['run_id'],'confirmed':False,'approval_id':second['approval_id']},400),({'run_id':first['run_id'],'confirmed':True,'approval_id':first['approval_id']},409),({'run_id':second['run_id'],'confirmed':True,'approval_id':first['approval_id']},409)]:
        assert client.post('/v1/approvals/approve',headers=headers,json=payload).status_code==code
    response=client.post('/v1/approvals/approve',headers=headers,json={'run_id':second['run_id'],'confirmed':True,'approval_id':second['approval_id']})
    assert response.status_code==200
    assert client.get('/v1/snapshot',headers=headers).json()['approvals'][0]['state']=='APPROVED'


def test_missing_initialization_does_not_generate_token_on_read(monkeypatch,tmp_path):
    monkeypatch.setenv('APPLE_AGENTS_WORKSPACE',str(tmp_path)); monkeypatch.delenv('APPLE_AGENTS_API_TOKEN',raising=False)
    module=importlib.reload(importlib.import_module('control_plane_api.app'))
    response=TestClient(module.app).get('/v1/snapshot')
    assert response.status_code==503
    assert not module.engine.state_dir.exists()


def test_state_symlink_cannot_escape_workspace(tmp_path):
    workspace=tmp_path/'workspace'; workspace.mkdir()
    outside=tmp_path/'outside'; outside.mkdir()
    (workspace/'.apple-agents').symlink_to(outside,target_is_directory=True)
    with pytest.raises(PolicyViolationError): AgentEngine(workspace)
    assert list(outside.iterdir())==[]


def test_expected_run_binding_is_checked_under_mutation_lock(tmp_path):
    engine,first,_=planned(tmp_path)
    second=engine.plan(feature(tmp_path/'SECOND.md'),auto_approve=True)
    with pytest.raises(PolicyViolationError,match='selected run changed'):
        engine.run(expected_run_id=first['run_id'])
    assert engine.db.get_run(second['run_id'])['iteration']==0


def test_budget_stop_leaves_explicit_paused_audit_state(tmp_path):
    engine,result,_=planned(tmp_path,policy=CyclePolicy(maximum_tool_calls=1))
    with pytest.raises(PolicyViolationError): engine.run()
    assert engine.db.get_run(result['run_id'])['state']=='PAUSED'
    assert any(event['action']=='operation.blocked' for event in engine.db.list_audit(result['run_id']))
