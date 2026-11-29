"""Shared reading modules and authoring standard must travel with portable packs."""
import ast
import hashlib
import json
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT.parent / 'skills/study-pack'
SHARED = ('reading_layout.py', 'audit_reading_layout.py', 'annotated_teaching.py', 'unified_study_guide.py')


def test_reading_modules_match_portable_and_declared_hashes():
    manifest = json.loads((PORTABLE / 'runtime/shared-renderer-manifest.json').read_text())
    for name in SHARED:
        canonical = (ROOT / 'tools' / name).read_bytes()
        assert canonical == (PORTABLE / 'runtime/tools' / name).read_bytes(), name
        assert hashlib.sha256(canonical).hexdigest() == manifest['shared_modules'][name], name


def test_sync_command_includes_reading_modules():
    tree = ast.parse((ROOT / 'tools/sync_portable_visuals.py').read_text())
    values = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == 'shared' for t in node.targets))
    names = ast.literal_eval(values)
    assert len(names) == len(set(names))
    assert set(SHARED).issubset(set(names))


def test_portable_authoring_reference_matches_canonical_standard():
    assert (ROOT / 'docs/design/structured-reading-standard.md').read_bytes() == (
        PORTABLE / 'references/structured-reading.md').read_bytes()



def test_portable_adapter_has_no_drift():
    from tools.sync_portable_visuals import prepare
    drift = prepare()
    assert drift == {}, sorted(p.relative_to(ROOT.parent).as_posix() for p in drift)


def test_html_renderer_travels_whole_and_the_p9_reader_does_not():
    from tools.sync_portable_visuals import RETIRED, html_modules
    manifest = json.loads((PORTABLE / 'runtime/shared-renderer-manifest.json').read_text(encoding='utf-8'))
    names = html_modules()
    assert 'guide_coverage.py' in names and 'guide_html/render.py' in names and 'guide_html/learner_view.py' in names
    for name in names:
        canonical = (ROOT / 'tools' / name).read_bytes()
        assert canonical == (PORTABLE / 'runtime/tools' / name).read_bytes(), name
        assert hashlib.sha256(canonical).hexdigest() == manifest['shared_modules'][name], name
    assert 'guide_progress_reader.py' in RETIRED
    for name in RETIRED:
        assert not (PORTABLE / 'runtime/tools' / name).exists(), name
        assert name not in manifest['shared_modules'], name


@pytest.mark.parametrize("path", sorted((ROOT.parent / "setup").glob("unit0-*.json")), ids=lambda p: p.stem)
def test_inline_foundations_has_complete_guide_coverage(path):
    from tools.guide_coverage import check
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_guide

    unit0 = json.loads(path.read_text(encoding='utf-8'))
    unit0['unit_title'] = 'Unit 0 · Math Foundations'
    unit0['introduction'] = 'An introduction to the foundations.'
    contract = {'unit0': unit0, 'units': [{'number': '1', 'title': 'Unit 1',
                'sections': [{'number': '1.1', 'title': 'First section'}]}]}
    view = learner_view(contract)
    assert view["units"][1]["sections"][0]["id"] == "s-1-1"
    report = check(view, render_guide(view), contract=contract)
    assert report['ok'], report
    assert report['missing'] == 0 and report['mismatched'] == 0
    assert report['contract']['unaccounted_count'] == 0
    assert report['contract']['changed_count'] == 0


def test_schema_content_and_foundation_ids_are_preserved():
    from tools.guide_html.learner_view import learner_view, exclusion_rule

    contract = {'unit0': {'schema': 'v1', 'unit_title': [], 'topics': [
        {'id': 's-1-1', 'title': 'Foundation', 'exercises': [{'question': 'Custom question?', 'answer': 'Custom answer'}]},
        {'title': 'Another'}]}, 'units': [{'number': '1', 'title': 'Unit 1', 'sections': [
        {'number': '1.1', 'title': 'SQL', 'schema': 'A database schema'}]}]}
    view = learner_view(contract)
    assert exclusion_rule(('unit0', 'schema')) == 'version tag'
    assert exclusion_rule(('units', 0, 'sections', 0, 'schema')) is None
    assert view['units'][0]['title'] == 'Unit 0 · Foundations'
    ids = {section['title']: section['id'] for section in view['units'][0]['sections']}
    assert len(set(ids.values())) == 2 and all(sid.startswith('s-u0-') for sid in ids.values())
    assert view['units'][1]['sections'][0]['id'] == 's-1-1'
    contract['unit0']['topics'].reverse()
    sections = learner_view(contract)['units'][0]['sections']
    assert {section['title']: section['id'] for section in sections} == ids


@pytest.mark.parametrize("example", [
    {"question": "Question?", "steps": [{"work": "a", "reason": "Reason."}]},
    {"problem": "Problem?", "steps": [{"write": "a", "action": "Act.", "format": "math"}]},
    {"question": "Question?", "problem": "Additional problem.", "steps": [{"work": "a"}]},
])
def test_worked_example_aliases_preserve_coverage(example):
    from tools.guide_coverage import check
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_guide

    contract = {"units": [{"number": "1", "sections": [{"number": "1.1", "worked_examples": [example]}]}]}
    view = learner_view(contract)
    report = check(view, render_guide(view), contract=contract)
    assert report["ok"], report
    assert report["contract"]["unaccounted_count"] == 0


def test_inline_foundation_list_fields_have_complete_coverage():
    from tools.guide_coverage import check
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_guide

    contract = {"unit0": {"topics": [{"title": "Foundation"}],
                          "introduction": ["First introduction.", "Second introduction."],
                          "learning_objectives": ["Learn the foundations."]}}
    view = learner_view(contract)
    report = check(view, render_guide(view), contract=contract)
    assert report["ok"], report
    assert report["missing"] == 0 and report["mismatched"] == 0
    assert report["contract"]["unaccounted_count"] == 0
