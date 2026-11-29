import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "backend"))
import non_exam_engine as engine
import non_exam_store as store


MODULES = {
    "DLBDSOOFPP": ("Portfolio", "portfolio", False),
    "DLBSEPCP_E": ("Portfolio", "portfolio", False),
    "DLBAIPCV": ("Project Report", "project-report", False),
    "DLBAIPNLP": ("Project Report", "project-report", False),
    "DLBDSMLUSL": ("Case Study", "case-study", False),
    "DLBDSNNDL": ("Oral Assignment", "oral-assignment", True),
    "DLBDSMTP": ("Oral Project Report", "oral-project-report", True),
    "DLBDSSECDS": ("Research Essay", "research-essay", False),
}


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "non-exam.sqlite3"


def test_all_pending_non_exam_modules_are_listed_with_metadata_and_stats(db_path, tmp_path, monkeypatch):
    progress = tmp_path / "degree.json"
    titles = {code: f"Example {assessment} module {index}" for index, (code, (assessment, _, _)) in
              enumerate(MODULES.items(), start=1)}
    progress.write_text(json.dumps({"modules": [
        {"code": code, "title": titles[code], "exam_type": assessment, "credits": 5, "status": "pending"}
        for code, (assessment, _, _) in MODULES.items()
    ] + [{"code": "EXAMPLE-EXAM", "title": "Unrelated timed exam", "status": "pending"}]}), encoding="utf-8")
    monkeypatch.setattr(engine, "_PROGRESS", progress)
    rows = engine.list_non_exam_modules(db_path=db_path)
    assert {row["code"] for row in rows} == set(MODULES)
    by_code = {row["code"]: row for row in rows}
    for code, (assessment, slug, oral) in MODULES.items():
        row = by_code[code]
        assert row["assessment_type"] == assessment
        assert row["guideline_slug"] == slug
        assert row["skill_id"]
        assert row["oral_timer_enabled"] is oral
        assert row["status"] == "pending"
        assert row["title"] == titles[code]
        assert (row["exam_type"], row["credits"]) == (assessment, 5)
        assert row["stats"]["milestone_count"] == 3
        assert row["stats"]["checklist_count"] >= 3


def test_workspace_store_initialization_and_updates_are_idempotent(db_path):
    one = store.ensure_project_initialized("DLBDSOOFPP", db_path=db_path)
    two = store.ensure_project_initialized("DLBDSOOFPP", db_path=db_path)
    assert len(one["milestones"]) == len(two["milestones"]) == 3
    assert [m["milestone_id"] for m in one["milestones"]] == ["phase_1", "phase_2", "phase_3"]
    updated = store.update_project("DLBDSOOFPP", {"working_title": "Prototype", "status": "drafting"}, db_path=db_path)
    assert updated["working_title"] == "Prototype"
    assert updated["status"] == "drafting"
    toggled = store.toggle_milestone("DLBDSOOFPP", "phase_1", db_path=db_path)
    assert toggled["milestones"][0]["completed"] == 1
    checked = store.toggle_checklist_item("DLBDSOOFPP", "affidavit_ready", evidence_note="Reminder noted", db_path=db_path)
    item = next(i for i in checked["checklist_items"] if i["item_id"] == "affidavit_ready")
    assert item["completed"] == 1 and item["evidence_note"] == "Reminder noted"


@pytest.mark.parametrize("code", ["DLBDSOOFPP", "DLBSEPCP_E"])
def test_portfolio_phases_encode_required_pebblepad_order(code, db_path):
    workspace = store.ensure_project_initialized(code, db_path=db_path)
    assert [m["title"] for m in workspace["milestones"]] == [
        "Conception phase", "Development/reflection phase", "Finalization phase"
    ]
    with pytest.raises(ValueError, match="in order"):
        store.toggle_milestone(code, "phase_2", db_path=db_path)
    store.toggle_milestone(code, "phase_1", db_path=db_path)
    workspace = store.toggle_milestone(code, "phase_2", db_path=db_path)
    assert [m["completed"] for m in workspace["milestones"]] == [1, 1, 0]
    with pytest.raises(ValueError, match="reverse order"):
        store.toggle_milestone(code, "phase_1", db_path=db_path)


@pytest.mark.parametrize("code", ["DLBDSNNDL", "DLBDSMTP"])
def test_oral_rehearsal_sessions_are_logged(code, db_path):
    result = store.save_oral_rehearsal(code, 865, target_seconds=900, notes="Tighten conclusion", prompts=["Explain the model choice"], db_path=db_path)
    assert result["module_code"] == code
    assert result["duration_seconds"] == 865
    assert result["target_seconds"] == 900
    assert result["prompts"] == ["Explain the model choice"]
    assert store.get_workspace(code, db_path=db_path)["stats"]["oral_rehearsal_sessions"] == 1


@pytest.mark.parametrize("code", ["DLBDSNNDL", "DLBDSMTP"])
def test_oral_guideline_linter_reminds_15_minutes_and_pdf(code):
    result = engine.run_structure_citation_check(code, "Presentation outline")
    findings = {finding["code"]: finding["message"] for finding in result["findings"]}
    assert "15 minutes" in findings["oral_duration"]
    assert findings["pdf_submission"]


@pytest.mark.parametrize("code", ["DLBAIPCV", "DLBAIPNLP"])
def test_project_report_linter_checks_length_sections_and_affidavit(code):
    draft = "Introduction\n" + ("Project implementation and main body describe steps. " * 600) + "\nConclusion"
    result = engine.run_structure_citation_check(code, draft)
    assert result["page_bounds"] == {"min": 7, "max": 10}
    assert result["estimated_pages"] > 10
    assert "above_length" in {finding["code"] for finding in result["findings"]}
    assert "affidavit" in {finding["code"] for finding in result["findings"]}


def test_static_citation_linter_matches_author_date_and_numeric_refs():
    draft = """Introduction\nResearch question\nTheory\nArgument\nConclusion
The findings support this view (Smith, 2020). A second claim is supported [2].
References
Smith, J. (2020). A study.
[2] Jones, A. (2019). Another study.
Electronic Affidavit complete.
"""
    result = engine.run_structure_citation_check("DLBDSSECDS", draft)
    codes = {finding["code"] for finding in result["findings"]}
    assert "citation_unmatched" not in codes
    assert "references_missing" not in codes
    assert "affidavit" not in codes
    broken = engine.run_structure_citation_check("DLBDSSECDS", draft.replace("[2] Jones, A.", "[3] Jones, A."))
    assert "citation_unmatched" in {finding["code"] for finding in broken["findings"]}


def test_portfolio_linter_flags_phase_order_and_reminds_about_affidavit():
    draft = "Finalization phase\nDevelopment/reflection phase\nConception phase"
    result = engine.run_structure_citation_check("DLBDSOOFPP", draft)
    codes = {finding["code"] for finding in result["findings"]}
    assert "portfolio_phase_order" in codes
    assert "affidavit" in codes


@pytest.mark.parametrize("code", MODULES)
def test_rubric_scores_validate_weights_compute_and_persist(code, db_path):
    weights = engine.RUBRIC_WEIGHTS[MODULES[code][1]]
    scores = {criterion: 80 for criterion in weights}
    result = engine.score_rubric(code, "self-review", scores, "Solid draft", db_path=db_path)
    assert sum(result["criterion_weights"].values()) == 100
    assert result["weighted_score"] == 80
    assert result["passed"] is True
    assert result["criterion_scores"] == scores
    assert store.get_workspace(code, db_path=db_path)["stats"]["rubric_evaluations"] == 1


def test_rubric_rejects_missing_criteria_and_applies_pass_floor(db_path):
    scores = {key: 30 for key in engine.RUBRIC_WEIGHTS["case-study"]}
    result = engine.score_rubric("DLBDSMLUSL", "reviewer", scores, db_path=db_path)
    assert result["weighted_score"] == 30
    assert result["passed"] is False
    with pytest.raises(ValueError, match="Criterion scores"):
        engine.score_rubric("DLBDSMLUSL", "reviewer", {"Analysis": 80}, db_path=db_path)

