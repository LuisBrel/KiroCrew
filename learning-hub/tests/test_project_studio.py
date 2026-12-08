"""Tests for Project Studio workspace state machine, security guards, and Tutor routes."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import project_studio  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402


@pytest.fixture()
def isolated_app_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(study_timer, "_app_data", lambda: data_dir)
    return data_dir


def test_project_studio_initializes_python_and_sql_workspaces(isolated_app_data):
    py = project_studio.workspace("python")
    assert py["project"]["runner"] == "python-tests"
    assert py["project"]["stage"] == "align"
    assert any(f["path"] == "spec.md" for f in py["project"]["files"])
    assert any(f["path"] == "tests/test_pipeline.py" for f in py["project"]["files"])

    sql = project_studio.workspace("sql-databases")
    assert sql["project"]["runner"] == "sql-suite"
    assert {f["path"] for f in sql["project"]["files"]} >= {"spec.md", "schema.sql", "seed.sql", "queries.sql"}


def test_imported_project_brief_uses_normal_workspace_and_preserves_saved_files(isolated_app_data):
    imported = isolated_app_data / "imported-projects"
    imported.mkdir()
    (imported / "python.json").write_text(json.dumps({
        "version": 1, "course_id": "python", "projects": [
            {"id": "roadmap-cli", "title": "Notes CLI", "spec": "# Notes CLI\n\nList saved notes."},
            {"id": "../unsafe", "title": "Invalid", "spec": "Invalid"},
        ],
    }))
    default = project_studio.workspace("python")["project"]
    assert default["runner"] == "python-tests"
    opened = project_studio.workspace("python", "roadmap-cli")
    assert opened["project"]["runner"] == "markdown"
    assert {t["id"] for t in opened["templates"]} >= {default["project_id"], "roadmap-cli"}
    assert "../unsafe" not in {t["id"] for t in opened["templates"]}
    assert not any(t["id"] == "roadmap-cli" for t in project_studio.workspace("sql-databases")["templates"])
    assert {f["path"]: f["content"] for f in opened["project"]["files"]}["spec.md"].endswith("List saved notes.")
    project_studio.save_file("python", "roadmap-cli", "work.md", "My acceptance evidence")
    reopened = project_studio.workspace("python", "roadmap-cli")["project"]
    assert {f["path"]: f["content"] for f in reopened["files"]}["work.md"] == "My acceptance evidence"


def test_project_studio_stage_gate_and_non_stub_review_enforcement(isolated_app_data):
    ws = project_studio.workspace("python")
    pid = ws["project"]["project_id"]

    # Cannot submit for review before manually modifying a non-spec implementation/test file
    with pytest.raises(ValueError, match="Edit at least one"):
        project_studio.prepare_review("python", pid)

    # Reject path traversal
    with pytest.raises(ValueError, match="Invalid relative file path"):
        project_studio.save_file("python", pid, "../escape.py", "print(1)")

    # Save learner implementation -> unlocks review and flips stub flag
    updated = project_studio.save_file(
        "python",
        pid,
        "src/pipeline.py",
        "def score_batch(records):\n    if not records:\n        raise ValueError('empty')\n    return {'count': len(records), 'mean': sum(r['score'] for r in records)/len(records)}\n",
    )
    impl = next(f for f in updated["project"]["files"] if f["path"] == "src/pipeline.py")
    assert impl["is_stub"] is False
    assert updated["project"]["stage"] == "implement"

    # Record sandbox run and build Tutor review prompt
    project_studio.record_run("python", pid, {"ok": True, "passed": 2, "failed": 0, "errors": 0, "total": 2, "excerpt": "Ran 2 tests OK"})
    rev = project_studio.prepare_review("python", pid)
    assert rev["project"]["stage"] == "review"
    assert rev["project"]["attempt_num"] == 1
    assert "Ran 2 tests OK" in rev["tutor_prompt"]
    assert "src/pipeline.py" in rev["tutor_prompt"]


def test_apply_skeleton_never_clobbers_learner_edited_file(isolated_app_data):
    ws = project_studio.workspace("python")
    pid = ws["project"]["project_id"]
    custom_code = "def score_batch(rows):\n    return {'count': 0, 'mean': 0.0}\n"
    project_studio.save_file("python", pid, "src/pipeline.py", custom_code)

    res = project_studio.apply_skeleton(
        "python",
        pid,
        [
            {"path": "src/pipeline.py", "content": "# overwrite attempt"},
            {"path": "src/new_helper.py", "content": "# added helper stub"},
        ],
    )
    by_path = {f["path"]: f["content"] for f in res["project"]["files"]}
    assert by_path["src/pipeline.py"] == custom_code
    assert by_path["src/new_helper.py"] == "# added helper stub"


def test_tutor_routes_and_needs_hub_handle_project_studio(isolated_app_data):
    assert not server.needs_hub(["courses", "python", "project-studio"])
    assert tutor_routes.handles(["courses", "python", "project-studio"])
    out = tutor_routes.dispatch_tutor(None, "GET", ["courses", "python", "project-studio"], None, "")
    assert out["course_id"] == "python" and out["project"]["files"]


def test_project_studio_delete_file_respects_spec_and_locked_files(isolated_app_data):
    ws = project_studio.workspace("python")
    pid = ws["project"]["project_id"]
    with pytest.raises(ValueError, match="spec.md"):
        project_studio.delete_file("python", pid, "spec.md")

    project_studio.save_file("python", pid, "src/temp.py", "x = 1\n")
    db = project_studio._conn()
    try:
        db.execute(
            "UPDATE studio_files SET locked=1 WHERE course_id='python' AND project_id=? AND path='src/temp.py'",
            (pid,),
        )
        db.commit()
    finally:
        db.close()

    with pytest.raises(ValueError, match="locked"):
        project_studio.delete_file("python", pid, "src/temp.py")

    project_studio.save_file("python", pid, "src/extra.py", "y = 2\n")
    after = project_studio.delete_file("python", pid, "src/extra.py")
    assert all(f["path"] != "src/extra.py" for f in after["project"]["files"])


def test_tutor_mode_action_validators_enforce_project_weak_and_exam_params():
    import tutor_modes

    assert tutor_modes.validate_action_item({"kind": "open_project_studio", "params": {"project_id": "cli-text-scorer"}}) == {
        "kind": "open_project_studio",
        "label": "Open Project Studio",
        "params": {"project_id": "cli-text-scorer"},
    }
    assert tutor_modes.validate_action_item({"kind": "open_project_studio", "params": {"unexpected": 1}}) is None
    assert tutor_modes.validate_action_item({"kind": "show_weak_areas", "params": {"scope": "section:PY0.1", "section_id": "PY0.1"}}) == {
        "kind": "show_weak_areas",
        "label": "View weak areas",
        "params": {"scope": "section:PY0.1", "section_id": "PY0.1"},
    }
    assert tutor_modes.validate_action_item({"kind": "show_weak_areas", "params": {"scope": "bad"}}) is None
    assert tutor_modes.validate_action_item({"kind": "start_mock_exam", "params": {"scope": "unit:u1", "section_id": "s-1-1", "timed": True}}) == {
        "kind": "start_mock_exam",
        "label": "Start mock exam",
        "params": {"section_id": "s-1-1", "scope": "unit:u1", "timed": True},
    }


def test_project_studio_stem_templates_cover_stats_math_cv_and_ai(isolated_app_data):
    for cid, expected_prefix, expected_file in (
        ("statistics", "stats-", "src/stats_lab.py"),
        ("math-analysis", "math-", "src/analysis_lab.py"),
        ("computer-vision", "cv-", "src/conv_lab.py"),
        ("artificial-intelligence", "ai-", "src/astar_lab.py"),
        ("german", "de-", "aufsatz.md"),
        ("communication-business", "cb-", "executive_brief.md"),
        ("interdisciplinary-knowledge", "ik-", "synthesis_memo.md"),
    ):
        ws = project_studio.workspace(cid)
        assert ws["project"]["project_id"].startswith(expected_prefix), cid
        paths = {f["path"] for f in ws["project"]["files"]}
        assert {"spec.md", expected_file} <= paths, (cid, paths)


def test_project_studio_reset_stub_restores_template_file(isolated_app_data):
    ws = project_studio.workspace("python")
    pid = ws["project"]["project_id"]
    project_studio.save_file("python", pid, "src/pipeline.py", "def score_batch(rows):\n    return {}\n")
    edited = next(f for f in project_studio.workspace("python", pid)["project"]["files"] if f["path"] == "src/pipeline.py")
    assert edited["is_stub"] is False

    restored = project_studio.reset_stub("python", pid, "src/pipeline.py")
    restored_file = next(f for f in restored["project"]["files"] if f["path"] == "src/pipeline.py")
    assert restored_file["is_stub"] is True
    assert "NotImplementedError" in restored_file["content"]
