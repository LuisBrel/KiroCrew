from __future__ import annotations
from datetime import date, datetime, UTC
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import yaml
import pytest
from fastapi.testclient import TestClient
from apple_agents_core.catalog import load_context, records, select_skills, validate_catalog
from apple_agents_core.source_catalog import app_skill_view, read_catalog, source_views, record_review
from apple_agents_core.task_packet import prepare, owned_scope, write_packet
from apple_agents_core.errors import AgentSystemError, PolicyViolationError

ROOT=Path(__file__).resolve().parents[1]


def test_one_entry_tree_and_complete_reference_mapping():
    _,skills=records(ROOT)
    active={s['name']:s for s in skills if s.get('discovery')=='entry'}
    references=[s for s in skills if s.get('discovery')=='reference']
    assert len(active)==34 and len(references)==97
    assert not (ROOT/'app-kit/.agents/skills').exists()
    assert {p.name for p in (ROOT/'.agents/skills').iterdir()}==set(active)
    for name,item in active.items():
        assert (ROOT/'.agents/skills'/name).resolve()==(ROOT/item['path']).parent
    assert all(s['replaced_by'] in active for s in references)


def test_source_and_skill_views_are_derived_not_separate_inventories():
    for path,text in source_views(ROOT).items():
        assert (ROOT/path).read_text()==text
    assert (ROOT/'app-kit/.agents/registry.json').read_text()==app_skill_view(ROOT)
    sources=read_catalog(ROOT)['sources']
    assert len(sources)==len({s['url'] for s in sources})
    shared=next(s for s in sources if 'A01' in s['aliases'])
    assert 'app-review' in shared['aliases']


def test_every_apple_gate_has_current_registered_entry_skills_and_sources():
    _,skills=records(ROOT);active={s['name'] for s in skills if s.get('discovery')=='entry'}
    source_aliases={a for s in read_catalog(ROOT)['sources'] for a in s['aliases']}
    gates=json.loads((ROOT/'app-kit/compliance/release-gates.json').read_text())['gates']
    assert {g['id'] for g in gates}=={f'G{i:03}' for i in range(1,91)}
    for gate in gates:
        assert gate['primary_skill'] in active
        assert set(gate.get('supporting_skills',[]))<=active
        assert set(gate['source_ids'])<=source_aliases


def test_premium_frontend_routes_companions_and_old_specialist_context():
    selected=select_skills(ROOT,['swiftui-frontend'],'Design a Liquid Glass interface and perform accessibility review')
    assert {'swiftui-frontend','design-system','accessibility-localization','visual-quality','liquid-glass'}<=set(selected)
    packet=load_context(ROOT,'swift-concurrency-reviewer')
    assert 'actor-isolation-review' in packet['skill_ids']
    assert 'swift-architecture' in packet['skill_ids']
    assert packet['product_profile'] is None
    assert 'docs/product/PRD.md' not in {s['path'].removeprefix('app-kit/') for s in packet['sources']}


def test_product_profile_is_explicit_and_traceable():
    packet=load_context(ROOT,'ios-engineer',product_profile='fieldbrief')
    assert packet['product_profile']=='fieldbrief'
    assert any(s['path']=='app-kit/docs/product/PRD.md' for s in packet['sources'])
    assert all(len(s['sha256'])==64 for s in packet['sources'])
    with pytest.raises(PolicyViolationError):load_context(ROOT,'ios-engineer',product_profile='../escape')
    with pytest.raises(PolicyViolationError):load_context(ROOT,'ios-engineer',product_profile='not-defined')


def test_task_preparation_does_not_modify_or_execute_application(tmp_path):
    repo=tmp_path/'app';repo.mkdir();(repo/'AGENTS.md').write_text('Preserve owner instructions.\n')
    before=(repo/'AGENTS.md').read_bytes()
    packet=prepare(ROOT,repo,'ios-engineer','fieldbrief','Implement a readable native job list',['Sources/**'],['The list handles empty and populated states'])
    assert packet['repo_root']==str(repo.resolve())
    assert packet['execution']=='NOT_STARTED' and packet['permissions_granted']==[]
    assert packet['required_gate_ids'] and packet['required_source_aliases']
    assert list(repo.iterdir())==[repo/'AGENTS.md'] and (repo/'AGENTS.md').read_bytes()==before
    output=tmp_path/'task.json';write_packet(output,packet)
    with pytest.raises(FileExistsError):write_packet(output,packet)


@pytest.mark.parametrize('scope',['../outside','/absolute','Sources/../outside','.git/**','Sources//file','C:/path','Sources\\file'])
def test_task_paths_reject_ambiguous_or_authority_scopes(scope):
    with pytest.raises(PolicyViolationError):owned_scope(scope)


def test_task_scope_symlink_cannot_escape_application(tmp_path):
    repo=tmp_path/'app';repo.mkdir();outside=tmp_path/'outside';outside.mkdir();(repo/'Sources').symlink_to(outside,target_is_directory=True)
    with pytest.raises(PolicyViolationError):prepare(ROOT,repo,'ios-engineer','fieldbrief','Implement a safe task scope',['Sources/**'],['No scope escape'])


def test_application_git_revision_is_observed_without_running_hooks(tmp_path):
    subprocess.run(['git','init','-q',str(tmp_path)],check=True)
    packet=prepare(ROOT,tmp_path,'ios-engineer','fieldbrief','Inspect the native feature boundaries',['Sources/**'],['Report the inspected state'])
    assert packet['repository']['revision']=='UNBORN'


def test_source_review_rejects_fabricated_or_future_evidence(tmp_path):
    target=tmp_path/'agent-system/registries';target.mkdir(parents=True)
    shutil.copy2(ROOT/'agent-system/registries/source-catalog.json',target/'source-catalog.json')
    before=(target/'source-catalog.json').read_bytes()
    with pytest.raises(PolicyViolationError):record_review(tmp_path,'A01',{'baseline_sha256':'not-a-hash'},'missing.json')
    assert (target/'source-catalog.json').read_bytes()==before


def test_gui_snapshot_reports_library_without_live_activation(monkeypatch,tmp_path):
    monkeypatch.setenv('APPLE_AGENTS_WORKSPACE',str(tmp_path));monkeypatch.setenv('APPLE_AGENTS_API_TOKEN','integration-test-token')
    module=importlib.reload(importlib.import_module('control_plane_api.app'))
    client=TestClient(module.app)
    assert client.get('/v1/snapshot').status_code==401
    data=client.get('/v1/snapshot',headers={'Authorization':'Bearer integration-test-token'}).json()
    assert data['capabilities']['entry_skills']==34
    assert data['capabilities']['release_requirements']==90
    assert data['capabilities']['live_agents_activated'] is False
    assert data['readiness']['ready'] is False


def test_placeholder_lint_distinguishes_sentinel_literals_from_unfinished_work(tmp_path):
    sys.path.insert(0,str(ROOT/'scripts'))
    from check_placeholders import scan
    validator=tmp_path/'app-kit/scripts/release_preflight.py';validator.parent.mkdir(parents=True)
    validator.write_text("UNSET={'TODO','UNSET'}\n")
    assert scan(tmp_path)==[]
    validator.write_text(validator.read_text()+"# TODO: implement verification\n")
    assert scan(tmp_path)[0]['line']==2
    validator.write_text("UNSET={'TODO'}\nraise NotImplementedError\n")
    assert any('NotImplementedError' in item['pattern'] for item in scan(tmp_path))


def test_app_kit_runner_rejects_empty_and_skipped_suites():
    import io, unittest, importlib.util
    spec=importlib.util.spec_from_file_location('integrated_unit_runner',ROOT/'scripts/test_app_kit.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    with pytest.raises(ValueError,match='empty'):module.evaluate(unittest.TestSuite(),io.StringIO())
    class Skipped(unittest.TestCase):
        @unittest.skip('Synthetic skipped-check negative test')
        def test_skipped(self):pass
    result=module.evaluate(unittest.defaultTestLoader.loadTestsFromTestCase(Skipped),io.StringIO())
    assert result['status']=='FAIL' and result['skipped']==1
