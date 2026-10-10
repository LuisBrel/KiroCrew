from __future__ import annotations
from copy import deepcopy
from datetime import UTC, datetime
import fcntl
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tomllib
from unittest.mock import patch
import jsonschema
import pytest
from referencing.exceptions import Unresolvable
from apple_agents_core.errors import PolicyViolationError
from apple_agents_core.schema_validation import local_validator
from apple_agents_core.source_catalog import record_review, source_views

ROOT = Path(__file__).resolve().parents[1]


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def source_fixture(root):
    today = datetime.now(UTC).date().isoformat()
    previous = {'baseline_sha256': '1'*64, 'last_semantic_review': today, 'verification': 'page_read', 'content_profile': 'default_v2'}
    url = 'https://developer.apple.com/app-store/review/guidelines/'
    item = {'id': 'app-review', 'aliases': ['app-review', 'A01'], 'url': url, 'review': previous,
            'views': {'legacy': {'id': 'app-review'}, 'app_kit': {'id': 'A01'}}}
    write(root/'agent-system/registries/source-catalog.json', {'schema_version': 1, 'sources': [item], 'metadata': {'legacy': {}, 'app_kit': {}}})
    (root/'docs/sources').mkdir(parents=True)
    (root/'app-kit/research').mkdir(parents=True)
    for name, text in source_views(root).items():
        (root/name).write_text(text)
    result = {'source_id': 'A01', 'previous_baseline': '1'*64, 'previous_semantic_review': today,
              'previous_review_record': None, 'baseline_sha256': '2'*64, 'baseline_content_profile': 'default_v2',
              'normalizer_version': 2, 'last_semantic_review': today, 'verification': 'page_read',
              'review_origin': 'explicit_reviewer_record', 'reviewer': 'fixture-reviewer',
              'summary': 'Synthetic review fixture verifies prior-state binding; not an actual policy review.',
              'retrieved_at': datetime.now(UTC).isoformat()}
    relative = 'research/source-reviews/fixture.json'
    receipt = {**result, 'schema_version': 1, 'source_url': url, 'observation_sha256': 'a'*64}
    write(root/'app-kit'/relative, receipt)
    return result, relative, receipt


def test_review_atomically_updates_one_canonical_record_and_derived_views(tmp_path):
    result, relative, _ = source_fixture(tmp_path)
    record_review(tmp_path, 'A01', result, relative)
    data = json.loads((tmp_path/'agent-system/registries/source-catalog.json').read_text())
    assert data['sources'][0]['review']['baseline_sha256'] == '2'*64
    assert data['sources'][0]['review']['baseline_review_record'] == relative
    for path, text in source_views(tmp_path).items():
        assert (tmp_path/path).read_text() == text


@pytest.mark.parametrize('field', ['summary', 'reviewer', 'retrieved_at', 'previous_baseline', 'source_url'])
def test_tampered_review_record_cannot_authorize_other_fields(tmp_path, field):
    result, relative, receipt = source_fixture(tmp_path)
    original = (tmp_path/'agent-system/registries/source-catalog.json').read_bytes()
    receipt[field] = 'different'
    write(tmp_path/'app-kit'/relative, receipt)
    with pytest.raises(PolicyViolationError, match='SOURCE_REVIEW_INVALID'):
        record_review(tmp_path, 'A01', result, relative)
    assert (tmp_path/'agent-system/registries/source-catalog.json').read_bytes() == original


def test_stale_review_cannot_overwrite_a_later_review(tmp_path):
    result, relative, _ = source_fixture(tmp_path)
    record_review(tmp_path, 'A01', result, relative)
    after = (tmp_path/'agent-system/registries/source-catalog.json').read_bytes()
    with pytest.raises(PolicyViolationError, match='SOURCE_REVIEW_STALE'):
        record_review(tmp_path, 'A01', result, relative)
    assert (tmp_path/'agent-system/registries/source-catalog.json').read_bytes() == after


def test_review_lock_is_enforced_for_direct_callers(tmp_path):
    result, relative, _ = source_fixture(tmp_path)
    (tmp_path/'.local').mkdir()
    with (tmp_path/'.local/source-catalog.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(PolicyViolationError, match='SOURCE_REVIEW_BUSY'):
            record_review(tmp_path, 'A01', result, relative)


def test_unsafe_projection_is_refused_before_canonical_commit(tmp_path):
    result, relative, _ = source_fixture(tmp_path)
    before = (tmp_path/'agent-system/registries/source-catalog.json').read_bytes()
    view = tmp_path/'docs/sources/source-index.yaml'
    view.unlink()
    outside = tmp_path/'outside.yaml'; outside.write_text('preserve')
    view.symlink_to(outside)
    with pytest.raises(PolicyViolationError, match='SYMLINK_FORBIDDEN'):
        record_review(tmp_path, 'A01', result, relative)
    assert (tmp_path/'agent-system/registries/source-catalog.json').read_bytes() == before
    assert outside.read_text() == 'preserve'


def test_projection_interruption_leaves_explicit_recoverable_canonical_state(tmp_path, monkeypatch):
    result, relative, _ = source_fixture(tmp_path)
    import apple_agents_core.source_catalog as module
    original_write = module.atomic_text
    def fail_view(root, path, text):
        if path.startswith('docs/'):
            raise OSError('injected view write interruption')
        original_write(root, path, text)
    monkeypatch.setattr(module, 'atomic_text', fail_view)
    with pytest.raises(PolicyViolationError, match='SOURCE_VIEW_REGENERATION_REQUIRED'):
        record_review(tmp_path, 'A01', result, relative)
    data = json.loads((tmp_path/'agent-system/registries/source-catalog.json').read_text())
    assert data['sources'][0]['review']['baseline_sha256'] == '2'*64
    assert source_views(tmp_path)['docs/sources/source-index.yaml'] != (tmp_path/'docs/sources/source-index.yaml').read_text()


def test_local_schema_refs_resolve_without_deprecated_or_network_loader(tmp_path):
    write(tmp_path/'schemas/entry.schema.json', {'$ref': '../shared/value.schema.json'})
    write(tmp_path/'shared/value.schema.json', {'type': 'integer', 'minimum': 1})
    validator = local_validator(tmp_path/'schemas/entry.schema.json', tmp_path)
    validator.validate(3)
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(0)


@pytest.mark.parametrize('reference', ['https://untrusted.invalid/schema.json', 'file:///etc/private.json'])
def test_schema_network_and_external_file_refs_fail_closed(tmp_path, reference):
    write(tmp_path/'entry.json', {'$ref': reference})
    with patch('urllib.request.urlopen', side_effect=AssertionError('network retrieval must not happen')):
        with pytest.raises(Unresolvable):
            local_validator(tmp_path/'entry.json', tmp_path).validate({})


def test_schema_symlink_and_read_budget_are_enforced(tmp_path):
    write(tmp_path/'value.json', {'type': 'string'})
    (tmp_path/'alias.json').symlink_to(tmp_path/'value.json')
    write(tmp_path/'entry.json', {'$ref': 'alias.json'})
    with pytest.raises(Unresolvable): local_validator(tmp_path/'entry.json', tmp_path).validate('x')
    (tmp_path/'large.json').write_text(' '*1_000_001)
    write(tmp_path/'entry.json', {'$ref': 'large.json'})
    with pytest.raises(Unresolvable): local_validator(tmp_path/'entry.json', tmp_path).validate('x')


def test_doctor_required_failures_propagate_without_writing_reports(tmp_path):
    spec = importlib.util.spec_from_file_location('protocol_doctor', ROOT/'scripts/doctor.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    for name in ('pyproject.toml', 'package.json', 'app-kit/config/toolchain-lock.json'):
        target = tmp_path/name; target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT/name, target)
    write(tmp_path/'node_modules/typescript/package.json', {'version': '5.9.3'})
    (tmp_path/'node_modules/typescript/bin').mkdir(); (tmp_path/'node_modules/typescript/bin/tsc').write_text('fixture')
    versions = dict(requirement.split('==') for requirement in tomllib.loads((ROOT/'pyproject.toml').read_text())['project']['dependencies'])
    def healthy(command, args):
        return {'status': 'PASS', 'available': True, 'version': {'node': 'v22.20.0', 'xcodebuild': 'Xcode 26.6', 'xcodegen': 'Version: 2.46.0'}.get(command, '1.0')}
    kwargs = {'inspect': healthy, 'installed': versions.__getitem__, 'python': (3, 13), 'in_venv': True, 'system': 'Darwin'}
    assert module.report(tmp_path, 'core', **kwargs)['status'] == 'PASS'
    assert module.report(tmp_path, 'native', **kwargs)['status'] == 'PASS'
    def missing_node(command, args):
        return {'status': 'MISSING', 'available': False} if command == 'node' else healthy(command, args)
    assert module.report(tmp_path, 'core', **(kwargs | {'inspect': missing_node}))['status'] == 'BLOCKED'
    assert module.report(tmp_path, 'core', **(kwargs | {'in_venv': False}))['status'] == 'BLOCKED'
    assert module.report(tmp_path, 'native', **(kwargs | {'system': 'Linux'}))['status'] == 'BLOCKED'
    assert not (tmp_path/'docs/reports').exists()
