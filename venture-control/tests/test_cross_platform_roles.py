"""Source contracts for the two reconciled existing roles, not live admission."""
from pathlib import Path
import json
import pytest
ROOT=Path(__file__).parents[1]
# R13: roles declare minimal tools; only reads are auto-approved, writes/commands ask.
KEYS={'name','description','model','prompt','tools','allowedTools','resources','includeMcpJson'}
READ_ONLY={'fs_read','grep','glob','code','thinking'}
SKILL_URI='skill://~/.kiro/crew/skills/venture-control/{}/SKILL.md'

@pytest.mark.parametrize('name',['evaluation-engineer','integration-engineer'])
def test_existing_identity_no_new_permissions(name):
    spec=json.loads((ROOT/'agents'/f'{name}.json').read_text())
    assert set(spec)==KEYS and spec['includeMcpJson'] is False
    assert spec['name']==name and spec['model']=='auto'
    assert set(spec['allowedTools'])<=READ_ONLY and set(spec['allowedTools'])<=set(spec['tools'])
    assert 'execute_bash' not in spec['allowedTools'] and 'fs_write' not in spec['allowedTools']
    assert 'grants no tools' not in spec['prompt'] and 'Tools: ' in spec['prompt']
    assert 'cross-platform' in spec['prompt']
    assert 'Native Apple implementation remains a written plan inside Venture' in spec['prompt']

@pytest.mark.parametrize('name',['evaluation-engineer','integration-engineer'])
def test_uses_native_work_not_legacy_authority(name):
    p=json.loads((ROOT/'agents'/f'{name}.json').read_text())['prompt']
    assert 'App-local skill references: venture-workspace, software-delivery, venture-security-review.' in p
    assert 'apple-platform-skill-pack' not in p
    assert 'Requested capability policy (not a grant): apple-' not in p
    assert 'Task graph node completes with durable evidence in the kit' not in p
    assert 'native Tasks' in p and 'native Artifacts' in p
    assert 'actual task/run IDs' in p and 'artifact IDs/versions' in p

@pytest.mark.parametrize('name',['evaluation-engineer','integration-engineer'])
def test_modes_privacy_and_aws_still_gated(name):
    p=json.loads((ROOT/'agents'/f'{name}.json').read_text())['prompt']
    for term in ('Teach me','Build with me','Execute and report','private scope','scoped owner approval','AWS execution remains outside Venture','independent'):
        assert term in p
    assert 'Do not copy journal' in p
    assert 'Assisted work is not independent learner mastery.' in p


def test_evaluation_has_method_and_uncertainty_not_only_good_scores():
    p=json.loads((ROOT/'agents/evaluation-engineer.json').read_text())['prompt']
    for term in ('held-out','adversarial','answer leakage','model-graded','latency','cost','failed, skipped and unavailable'):
        assert term in p


def test_integration_preserves_work_and_requires_a_real_build():
    p=json.loads((ROOT/'agents/integration-engineer.json').read_text())['prompt']
    for term in ('uncommitted work','unique branch history','smallest reviewed','partial read','generated output synchronized','real documented build'):
        assert term in p


def test_specialization_hashes_and_requested_policy_match_actual_role_sources():
    import hashlib
    extension=json.loads((ROOT/'company/workspace-extension.v1.json').read_text())
    assert extension['historical_index_preserved'] is True
    profiles=extension['roleSpecializations']
    assert {p['agentId'] for p in profiles}=={'evaluation-engineer','integration-engineer'}
    for p in profiles:
        raw=(ROOT/p['agentPath']).read_bytes();spec=json.loads(raw)
        assert p['sourceAgentSha256']==hashlib.sha256(raw).hexdigest()
        assert spec['name']==p['agentId'] and spec['tools']==p['declaredToolAccess']
        assert spec['resources']==[SKILL_URI.format(s) for s in p['skillRefs']]
        assert p['targetStatus']=='staged' and p['toolBindingState']=='unbound'
        assert 'App-local skill references: '+', '.join(p['skillRefs'])+'.' in spec['prompt']
        assert 'Requested capability policy (not a grant): '+', '.join(p['requestedCapabilityIds'])+'.' in spec['prompt']


def test_coordinator_handles_serialization_without_broadening_tools():
    spec=json.loads((ROOT/'agents/chief-of-staff.json').read_text())
    assert spec['name']=='chief-of-staff' and spec['model']=='auto'
    assert set(spec['tools'])<=READ_ONLY and spec['allowedTools']==spec['tools']  # read-only coordinator
    for term in ('venture-plan-v1','needs-owner-input','Do not guess a repository','one Venture dashboard with internal tabs'):
        assert term in spec['prompt']
