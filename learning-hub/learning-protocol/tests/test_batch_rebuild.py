import json
import sys
from types import SimpleNamespace
from docx import Document
import pytest
from tools import rebuild_unified_guides as batch
from tools import gen_utils
from tools.gen_utils import add_bookmark
from tools.release_checks import inspect_docx


def test_batch_only_builds_authored_contracts_and_never_publishes(tmp_path, monkeypatch):
    for slug in ('course_a', 'pending_course'):
        course = tmp_path/'input'/slug; course.mkdir(parents=True)
        (course/'COURSE_PROJECT.md').write_text('# Course')
    (tmp_path/'input/course_a/study_package.json').write_text('{}')
    monkeypatch.setattr(batch, 'ROOT', tmp_path)
    monkeypatch.setattr(gen_utils, "INPUT_DIR", tmp_path / "input")
    monkeypatch.setattr(gen_utils, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(gen_utils, "PROGRAMS_DIR", tmp_path / "knowledge/learning-hub/programs")
    monkeypatch.setattr(sys, 'argv', ['rebuild_unified_guides.py'])
    calls = []
    monkeypatch.setattr(batch.subprocess, 'run', lambda command, **kwargs: calls.append(command) or SimpleNamespace(returncode=0))
    assert batch.main() == 0
    assert len(calls) == 1
    report = json.loads((tmp_path/'output/_batch/assets/rebuild_report.json').read_text())
    assert report['pending_authored_contracts'] == ['pending_course']
    assert report['published'] is False and report['learner_state_changed'] is False


def test_batch_preserves_nonzero_build_status(tmp_path, monkeypatch):
    # The tool refuses a *named* course whose authored contract is absent with a usage
    # error, so this test must set up the contract it intends to build; without it the
    # run ended in SystemExit(2) and never exercised the non-zero build status.
    course = tmp_path/'input'/'course_a'; course.mkdir(parents=True)
    (course/'COURSE_PROJECT.md').write_text('# Course')
    (course/'study_package.json').write_text('{}')
    monkeypatch.setattr(batch, 'ROOT', tmp_path)
    monkeypatch.setattr(gen_utils, "INPUT_DIR", tmp_path / "input")
    monkeypatch.setattr(gen_utils, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(gen_utils, "PROGRAMS_DIR", tmp_path / "knowledge/learning-hub/programs")
    monkeypatch.setattr(sys, 'argv', ['rebuild_unified_guides.py', 'course_a'])
    monkeypatch.setattr(batch.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(returncode=7))
    assert batch.main() == 1


def test_batch_rejects_path_traversal_before_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(batch, 'ROOT', tmp_path)
    monkeypatch.setattr(gen_utils, "INPUT_DIR", tmp_path / "input")
    monkeypatch.setattr(gen_utils, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(gen_utils, "PROGRAMS_DIR", tmp_path / "knowledge/learning-hub/programs")
    monkeypatch.setattr(sys, 'argv', ['rebuild_unified_guides.py', '../elsewhere'])
    with pytest.raises(SystemExit):
        batch.main()
    assert not (tmp_path/'output').exists()


def test_localized_contents_do_not_cause_false_glossary_failure(tmp_path):
    doc = Document()
    add_bookmark(doc.add_heading('Interaktives Inhaltsverzeichnis', 1), 'contents')
    add_bookmark(doc.add_heading('Glossar', 1), 'glossary')
    add_bookmark(doc.add_heading('Einheit 1', 1), 'unit_1')
    path = tmp_path/'guide.docx'; doc.save(path)
    assert inspect_docx(path)['pass']
