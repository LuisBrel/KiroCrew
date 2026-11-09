"""Venture 0.13.0: the two reconciled roles retired; their duties moved, they were not dropped.

evaluation-engineer and integration-engineer were the last roles with a staged role specialization.
Venture 0.13.0 retired both (data/roster.v1.json): AI evaluation went to the software-engineering-control
app's ai-evaluation skill and integrations to its integrations skill, and the backend and data contract
review (coverage control-12) to final-verification-agent. Source contracts only, not live admission.
"""
from pathlib import Path
import json
import pytest
ROOT=Path(__file__).parents[1]
SWE=ROOT.parent/'software-engineering-control'
# R13: roles declare minimal tools; only reads are auto-approved, writes/commands ask.
READ_ONLY={'fs_read','grep','glob','code','thinking'}
RETIRED={'evaluation-engineer':'ai-evaluation','integration-engineer':'integrations'}
def read(rel):return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def declared():return {read(p)['name'] for p in read('app.json')['agents']}
def row(name):
    rows=[r for r in read('data/roster.v1.json')['retired'] if r['role']==name]
    assert len(rows)==1,name
    return rows[0]

@pytest.mark.parametrize('name',sorted(RETIRED))
def test_retired_role_has_no_file_and_no_manifest_entry(name):
    assert not (ROOT/'agents'/f'{name}.json').exists()
    assert f'agents/{name}.json' not in read('app.json')['agents']
    assert name not in declared()

@pytest.mark.parametrize('name',sorted(RETIRED))
def test_every_duty_has_a_named_new_owner(name):
    r=row(name)
    assert r['release']=='0.13.0' and r['change']=='moved' and r['duties']
    swe=[d for d in r['duties'] if d['app']=='software-engineering-control']
    assert swe and all(d['newOwner'].endswith('-swe') and d['skill']==RETIRED[name] for d in swe)
    for d in r['duties']:
        assert d['app'] in ('venture-control','software-engineering-control'),d
        if d['app']=='venture-control':assert d['newOwner'] in declared(),d

def test_the_evaluation_duty_keeps_its_method_and_its_honest_report():
    duties=' '.join(d['duty'] for d in row('evaluation-engineer')['duties'])
    for term in ('held-out','adversarial','model-graded','failed, skipped and unavailable'):
        assert term in duties,term

def test_the_integration_duty_keeps_the_contract_review_in_venture():
    duties=row('integration-engineer')['duties']
    assert [d['newOwner'] for d in duties if d['app']=='venture-control']==['final-verification-agent']
    assert any('contract' in d['duty'] for d in duties if d['app']=='software-engineering-control')

@pytest.mark.parametrize('name',sorted(RETIRED))
def test_the_new_owner_skill_ships_in_the_software_engineering_app(name):
    if not (SWE/'app.json').is_file():pytest.skip('this checkout has no software-engineering-control folder')
    skill=RETIRED[name]
    assert (SWE/'skills'/skill/'SKILL.md').is_file(),skill
    assert f'skills/{skill}' in json.loads((SWE/'app.json').read_text(encoding='utf-8'))['skills']

# Venture 0.18.0 chain review: the method words of the two moved duties, in the SWE skills that own them now.
METHOD_WORDS = {
    'ai-evaluation': ('held-out', 'adversarial', 'model-graded', 'answer leakage', 'cost and time'),
    'integrations': ('reviewed change', 'uncommitted work', 'unique history', 'generated output',
                     'documented build', 'compatible'),
}

@pytest.mark.parametrize('skill',sorted(METHOD_WORDS))
def test_the_new_owner_skill_carries_the_method(skill):
    if not (SWE/'app.json').is_file():pytest.skip('this checkout has no software-engineering-control folder')
    body=' '.join((SWE/'skills'/skill/'SKILL.md').read_text(encoding='utf-8').split()).lower()
    for term in METHOD_WORDS[skill]:
        assert term in body,(skill,term)

def test_no_role_specialization_is_left_staged():
    extension=read('company/workspace-extension.v1.json')
    assert extension['historical_index_preserved'] is True
    assert extension['roleSpecializations']==[]
    assert not set(RETIRED)&{r['agentId'] for r in extension['agents']}


def test_coordinator_handles_serialization_without_broadening_tools():
    spec=json.loads((ROOT/'agents/chief-of-staff.json').read_text())
    assert spec['name']=='chief-of-staff' and spec['model']=='auto'
    assert set(spec['tools'])<=READ_ONLY and spec['allowedTools']==spec['tools']  # read-only coordinator
    for term in ('venture-plan-v1','needs-owner-input','Do not guess a repository','one Venture dashboard with internal tabs'):
        assert term in spec['prompt']
