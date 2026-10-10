from __future__ import annotations
import json
from pathlib import Path
import shutil
import urllib.request
import yaml
import pytest
from apple_agents_core.catalog import load_context, validate_catalog
from apple_agents_core.errors import PolicyViolationError
from knowledge_updater.registry import KnowledgeError, ValidatedRedirectHandler, check_offline, staleness_report, validate_official_url, verify_registry

ROOT=Path(__file__).resolve().parents[1]


def copy_catalog(tmp_path):
    for name in ['personas','registries','skills']:
        shutil.copytree(ROOT/'agent-system'/name,tmp_path/'agent-system'/name)
    shutil.copy2(ROOT/'agent-system/CORE_CONTRACT.md',tmp_path/'agent-system/CORE_CONTRACT.md')
    shutil.copytree(ROOT/'app-kit/.agents',tmp_path/'app-kit/.agents')
    shutil.copytree(ROOT/'app-kit/skills',tmp_path/'app-kit/skills')
    shutil.copy2(ROOT/'app-kit/PROTOCOL_ADAPTER.md',tmp_path/'app-kit/PROTOCOL_ADAPTER.md')
    return tmp_path


def test_canonical_catalog_covers_every_role_and_skill():
    result=validate_catalog(ROOT)
    assert result['roles']==len(yaml.safe_load((ROOT/'agent-system/registries/personas.yaml').read_text())['personas'])
    assert result['skills']==len(yaml.safe_load((ROOT/'agent-system/registries/skills-index.yaml').read_text())['skills'])
    assert result['core_team']>0


def test_missing_library_capability_is_not_hidden_by_core_team(tmp_path):
    root=copy_catalog(tmp_path)
    card=root/'agent-system/skills/backup-and-restore/SKILL.md';card.unlink()
    with pytest.raises(PolicyViolationError,match='same capabilities'): validate_catalog(root)


def test_skill_dependency_cycle_is_rejected(tmp_path):
    root=copy_catalog(tmp_path)
    registry=root/'agent-system/registries/skills-index.yaml'
    data=yaml.safe_load(registry.read_text());data['skills'][0]['dependencies']=[data['skills'][0]['name']]
    registry.write_text(yaml.safe_dump(data))
    with pytest.raises(PolicyViolationError,match='cycle'): validate_catalog(root)


def test_persona_and_registry_drift_is_detected(tmp_path):
    root=copy_catalog(tmp_path)
    persona=root/'agent-system/personas/ios-engineer.md'
    persona.write_text(persona.read_text().replace('- `swiftui-frontend`','- `source-maintenance`'))
    with pytest.raises(PolicyViolationError,match='disagree'): validate_catalog(root)


def test_explicit_empty_allowlist_does_not_fall_back_to_defaults():
    with pytest.raises(KnowledgeError): validate_official_url('https://developer.apple.com/documentation',set())


def test_github_domain_alone_is_not_official_provenance():
    with pytest.raises(KnowledgeError): validate_official_url('https://github.com/untrusted/forged-docs')
    assert validate_official_url('https://github.com/apple/swift-openapi-generator').startswith('https://')


def test_redirect_is_checked_before_following():
    request=urllib.request.Request('https://developer.apple.com/documentation')
    with pytest.raises(KnowledgeError):
        ValidatedRedirectHandler().redirect_request(request,None,302,'Found',{},'https://unapproved.invalid/target')


def test_offline_hash_is_not_semantic_verification(tmp_path):
    registry=tmp_path/'sources.yaml';fixtures=tmp_path/'fixtures';fixtures.mkdir()
    registry.write_text(yaml.safe_dump({'sources':[{'id':'sample'}]}));(fixtures/'sample.txt').write_text('Fixture text')
    result=check_offline(registry,fixtures)
    assert result[0].status=='OFFLINE_FIXTURE_HASHED_NOT_REVIEWED'
    assert len(result[0].sha256)==64


def test_current_registry_provenance_shape_and_allowlist():
    assert verify_registry(ROOT/'docs/sources/source-index.yaml')


def test_overdue_sources_fail_without_rewriting_review_dates(tmp_path):
    from datetime import date
    registry=tmp_path/'sources.yaml'
    registry.write_text(yaml.safe_dump({'sources':[{'id':'old','accessed':'2026-07-30','recheck_days':30,'critical':True}]}))
    before=registry.read_bytes()
    status=staleness_report(registry,today=date(2026,9,7))
    assert status['status']=='FAIL' and status['sources'][0]['stale']
    assert registry.read_bytes()==before
