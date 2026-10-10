"""Layout audit is explicit about scope, absent corpora, and immutable inputs."""
import copy
import json

import pytest

from tools import audit_reading_layout as audit


def package(course_type='conceptual'):
    return {'meta': {'course_type': course_type}, 'units': [
        {'number': '1', 'sections': [{'number': '1.1',
          'summary': 'An input is measured before it is interpreted.',
          'explanation': 'Which signal is measured? The input is converted into a signal.',
          'definitions': [['input', 'A measured quantity']],
          'method_selection': ['If the input is missing, inspect the measurement.'],
          'considerations': ['The interpretation depends on the measured input.'],
          'learning_studios': [{'id': 'ST-1', 'explanation': 'The input is available. Explain its role.'}]
        }]}], 'reference_sections': [{'id': 'R', 'lessons': [
            {'id': 'R-1', 'explanation': 'A retained reference explanation.'}]}]}


@pytest.mark.parametrize('kind', ['conceptual', 'procedural', 'hybrid', 'language'])
def test_each_course_type_is_audited_without_mutation(kind):
    source = package(kind)
    before = copy.deepcopy(source)
    report = audit.audit_package(source)
    assert source == before
    assert report['valid']
    assert report['counts']['reading_fields'] == 4
    assert report['rendered_pages_checked'] == 0
    assert report['learner_state_changed'] is False
    assert all(row['source_preserved'] for row in report['fields'])
    assert any(row['locator'].endswith('learning_studios/0') for row in report['fields'])
    assert any(row['locator'].startswith('reference_sections') for row in report['fields'])


def test_stale_view_fails_with_source_locator():
    source = package()
    source['units'][0]['sections'][0]['reading_views'] = {'explanation': [{'text': 'Missing content.'}]}
    report = audit.audit_package(source)
    assert not report['valid']
    assert any('units/0/sections/0/explanation' in text for text in report['errors'])


@pytest.mark.parametrize('source', [[], {}, {'units': []}, {'meta': [], 'units': [{}]}])
def test_no_empty_or_invalid_corpus_pass(source):
    with pytest.raises(ValueError):
        audit.audit_package(source)


def test_default_empty_checkout_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(audit, 'ROOT', tmp_path)
    with pytest.raises(SystemExit) as exc:
        audit.main([])
    assert exc.value.code == 2


def test_cli_discovery_reports_exact_count_and_preserves_files(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(audit, 'ROOT', tmp_path)
    paths = []
    for slug, kind in [('cv', 'hybrid'), ('math', 'procedural'), ('german', 'language')]:
        path = tmp_path / 'input' / slug / 'study_package.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(package(kind)))
        paths.append(path)
    before = {path: path.read_bytes() for path in paths}
    assert audit.main([]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['courses_audited'] == 3
    assert {path: path.read_bytes() for path in paths} == before
    assert not (tmp_path / 'output').exists()


def test_invalid_contract_returns_failure_and_keeps_other_results(tmp_path, capsys):
    bad = tmp_path / 'bad.json'; bad.write_text('{broken')
    good = tmp_path / 'good.json'; good.write_text(json.dumps(package()))
    assert audit.main([str(bad), str(good)]) == 1
    rows = json.loads(capsys.readouterr().out)['courses']
    assert len(rows) == 2 and not rows[0]['valid'] and rows[1]['valid']


def test_report_cannot_overwrite_contract_or_prior_report(tmp_path):
    source = tmp_path / 'study_package.json'
    source.write_text(json.dumps(package()))
    before = source.read_bytes()
    with pytest.raises(SystemExit) as exc:
        audit.main([str(source), '--report', str(source)])
    assert exc.value.code == 2 and source.read_bytes() == before


def test_duplicate_section_number_fails():
    source = package()
    source['units'][0]['sections'].append(copy.deepcopy(source['units'][0]['sections'][0]))
    report = audit.audit_package(source)
    assert not report['valid']
    assert any('duplicate section' in error for error in report['errors'])
