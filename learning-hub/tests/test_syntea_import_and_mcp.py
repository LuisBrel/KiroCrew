"""Tests for Syntea Courses Analysis importer, exam-prep store, routes, and MCP tools."""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "mcp"))

import course as mcp_course
import practice
import syntea_import
import tutor_routes


def _make_sample_analysis(base: Path) -> Path:
    course_dir = base / "Statistics - Probability and Descriptive Statistics"
    (course_dir / "materials").mkdir(parents=True, exist_ok=True)
    (course_dir / "analytics").mkdir(parents=True, exist_ok=True)

    # Valid minimal PDF
    (course_dir / "materials" / "00_Course_Book.pdf").write_bytes(b"%PDF-1.4\n%test\n")

    qb = {
        "schema_version": "1.0.0",
        "course_name": "Statistics - Probability and Descriptive Statistics",
        "course_slug": "statistics",
        "course_code": "DLBDSSPDS01-01",
        "generated_at": "2026-11-21T12:00:00Z",
        "total_runs": {"cycle_quiz": 2, "mock_exam": 1, "study_loop": 1},
        "pz_rules_inferred": {"summary": "Best result per cycle counts toward PZ."},
        "questions": [
            {
                "question_id": "aaaa1111bbbb2222",
                "question_type": "mcq",
                "stem": "Which distribution models rare independent events in a fixed interval?",
                "options": ["Poisson", "Uniform", "Normal", "Beta"],
                "correct_answer": "Poisson",
                "explanation": "Poisson models counts of rare independent events.",
                "source_modes": ["cycle_quiz", "mock_exam"],
                "appearance_count": 3,
                "eligible_run_count": 3,
                "frequency_rate": 1.0,
                "difficulty_score": 0.35,
                "difficulty_tier": "medium",
                "unit_id": "Unit 2",
                "cycle_id": "2.4",
                "coursebook_section": "2.4 Poisson and exponential distributions",
                "page_refs": [42],
                "open_ended_rubric": None,
            },
            {
                "question_id": "cccc3333dddd4444",
                "question_type": "open_ended",
                "stem": "Explain Bayes' theorem and name each term.",
                "options": [],
                "correct_answer": None,
                "explanation": "",
                "source_modes": ["cycle_quiz"],
                "appearance_count": 2,
                "eligible_run_count": 3,
                "frequency_rate": 0.667,
                "difficulty_score": 0.82,
                "difficulty_tier": "hard",
                "unit_id": "Unit 1",
                "cycle_id": "1.4",
                "coursebook_section": "1.4 Bayesian statistics",
                "page_refs": [19],
                "guide_section_id": "section-1.4",
                "guide_section_number": "1.4",
                "guide_section_title": "Bayesian statistics",
                "guide_formula_name": "Bayes' Theorem",
                "open_ended_rubric": {
                    "answer_format_blueprint": "1. Name Concept -> 2. Map Values -> 3. Substitute -> 4. Interpret",
                    "desired_output_hint": "Name Bayes' theorem and show the denominator.",
                    "what_to_include": ["Formula P(A|B) = P(B|A)P(A)/P(B)", "Prior, likelihood, marginal likelihood"],
                    "what_to_avoid": ["Confusing P(A|B) with P(B|A)"],
                    "common_fail_traps": ["Omitting the normalizing denominator P(B)"],
                    "required_keywords": ["prior", "likelihood", "posterior"],
                    "model_answer": "P(A|B) = P(B|A)P(A)/P(B)...",
                },
            },
        ],
    }
    ui = {
        "schema_version": "1.0.0",
        "course_slug": "statistics",
        "units": [
            {"unit_id": "Unit 2", "question_count": 1, "total_appearances": 3, "exam_weight_pct": 60.0, "avg_difficulty": 0.35, "mcq_count": 1, "open_ended_count": 0},
            {"unit_id": "Unit 1", "question_count": 1, "total_appearances": 2, "exam_weight_pct": 40.0, "avg_difficulty": 0.82, "mcq_count": 0, "open_ended_count": 1},
        ],
    }
    (course_dir / "analytics" / "question_bank.json").write_text(json.dumps(qb), encoding="utf-8")
    (course_dir / "analytics" / "unit_importance.json").write_text(json.dumps(ui), encoding="utf-8")
    return course_dir


def test_syntea_import_idempotent_and_mcp(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("LEARNING_HUB_DATA_DIR", str(tmp_path / "app_data"))
    monkeypatch.setattr(practice.study_timer, "_app_data", lambda: tmp_path / "app_data")

    analysis_dir = _make_sample_analysis(tmp_path / "research")
    fake_repo = tmp_path / "repo"
    (fake_repo / "learning-protocol" / "input" / "statistics" / "sources").mkdir(parents=True)

    res1 = syntea_import.import_course_analysis(analysis_dir, "statistics", fake_repo)
    assert res1["store"]["inserted"] == 2
    assert res1["store"]["rubrics_loaded"] == 1
    assert res1["materials"]["copied"] == 1

    # Second run is idempotent
    res2 = syntea_import.import_course_analysis(analysis_dir, "statistics", fake_repo)
    assert res2["store"]["inserted"] == 0
    assert res2["store"]["updated"] == 2
    assert res2["materials"]["copied"] == 0
    assert res2["materials"]["skipped"] == 1

    # MCP provider tools (course-bound, no path leakage)
    ov = mcp_course.invoke(None, "statistics", "get_exam_prep_overview", {})
    assert ov["has_syntea_data"] is True
    assert ov["counts"]["open_ended"] == 1

    qs = mcp_course.invoke(None, "statistics", "get_high_yield_questions", {"mode": "hardest", "limit": 5})
    assert qs["questions"][0]["question_id"] == "cccc3333dddd4444"

    qs_sec = mcp_course.invoke(None, "statistics", "get_high_yield_questions", {"mode": "all", "section_id": "1.4", "limit": 5})
    assert len(qs_sec["questions"]) == 1
    assert qs_sec["questions"][0]["question_id"] == "cccc3333dddd4444"

    import service
    sec_intel = service._syntea_section_intelligence("statistics", "1.4")
    assert sec_intel is not None
    assert sec_intel["question_counts"]["total"] == 1
    assert sec_intel["top_high_frequency_questions"][0]["question_id"] == "cccc3333dddd4444"

    rub = mcp_course.invoke(None, "statistics", "get_open_ended_rubric", {"question_id": "cccc3333dddd4444"})
    assert "Confusing P(A|B) with P(B|A)" in rub["what_to_avoid"]

    # Routes work cleanly
    route_ov = tutor_routes.dispatch_tutor(None, "GET", ["courses", "statistics", "exam-prep", "overview"], None, "")
    assert route_ov["counts"]["total"] == 2

    # Concurrent read/write under STORE_LOCK
    errors = []
    def reader():
        try:
            for _ in range(10):
                practice.query_exam_prep_questions("statistics", mode="high_frequency", limit=5)
        except Exception as exc:
            errors.append(exc)

    t = threading.Thread(target=reader)
    t.start()
    syntea_import.import_course_analysis(analysis_dir, "statistics", fake_repo, sync_materials=False)
    t.join()
    assert not errors

    # Materials route + path traversal guard
    portfolio_dir = analysis_dir / "materials" / "evaluation_and_portfolio"
    portfolio_dir.mkdir(parents=True, exist_ok=True)
    (portfolio_dir / "Guidelines_Portfolio.pdf").write_bytes(b"%PDF-1.4\n%portfolio\n")
    syntea_import.import_course_analysis(analysis_dir, "statistics", fake_repo, sync_materials=True)
    mats = tutor_routes.dispatch_tutor(None, "GET", ["courses", "statistics", "exam-prep", "materials"], None, "")
    assert any(f["filename"] == "Guidelines_Portfolio.pdf" and f["category"] == "portfolio" for f in mats["files"])
    reply = tutor_routes.dispatch_tutor(
        None, "GET", ["courses", "statistics", "exam-prep", "materials", "file"], None,
        "path=evaluation_and_portfolio/Guidelines_Portfolio.pdf",
    )
    with reply:
        assert reply.content_type == "application/pdf"
        assert b"%PDF-1.4" in b"".join(reply.chunks())
    import pytest
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(
            None, "GET", ["courses", "statistics", "exam-prep", "materials", "file"], None,
            "path=../../etc/passwd",
        )

    # Radio podcast enrichment & on-demand full-script route
    long_turn = (
        "Bayes theorem updates prior odds P(A) into posterior probability P(A|B) using likelihood P(B|A). "
        "A very common fail trap is confusing P(A|B) with P(B|A) when the base rate is small, so always write the full denominator."
    )
    enriched = syntea_import.enrich_radio_episode(
        [
            {"speaker": "1", "startTime": 5, "text": "Welcome to Radio Syntea."},
            {"speaker": "2", "startTime": 42, "text": long_turn},
        ],
        concept_terms=["Bayes theorem", "posterior probability"],
    )
    assert len(enriched["turns"]) == 2
    assert enriched["key_insights"][0] == long_turn  # zero mid-word truncation
    assert enriched["highlights"][0]["is_key"] if "is_key" in enriched["highlights"][0] else enriched["turns"][1]["is_key"]
    assert "Bayes theorem" in enriched["highlights"][0]["matched_terms"]


def test_probe_evidence_survives_import_one_per_tier(tmp_path: Path, monkeypatch):
    """Graded sample answers (fail / partial / full) reach the rubric API, one per tier, bounded."""
    monkeypatch.setenv("LEARNING_HUB_DATA_DIR", str(tmp_path / "app_data"))
    monkeypatch.setattr(practice.study_timer, "_app_data", lambda: tmp_path / "app_data")
    analysis_dir = _make_sample_analysis(tmp_path / "research")
    qb_path = analysis_dir / "analytics" / "question_bank.json"
    qb = json.loads(qb_path.read_text(encoding="utf-8"))
    qb["questions"][1]["open_ended_rubric"]["probe_evidence"] = [
        {"tier": "tier_2_full", "submitted_answer": "full", "syntea_feedback": "", "score_pct": 100.0,
         "points_earned": 6, "max_points": 6},
        {"tier": "tier_0_fail", "submitted_answer": "idk", "syntea_feedback": "Nothing to award.", "score_pct": 0.0,
         "points_earned": 0, "max_points": 6},
        {"tier": "tier_0_fail", "submitted_answer": "dup", "syntea_feedback": "duplicate tier is dropped"},
        {"tier": "bogus", "syntea_feedback": "unknown tier is dropped"},
        {"tier": "tier_1_partial", "submitted_answer": "half", "syntea_feedback": "x" * 5000, "score_pct": 50.0,
         "points_earned": 3, "max_points": 6},
    ]
    qb_path.write_text(json.dumps(qb), encoding="utf-8")
    fake_repo = tmp_path / "repo"
    (fake_repo / "learning-protocol" / "input" / "statistics" / "sources").mkdir(parents=True)
    syntea_import.import_course_analysis(analysis_dir, "statistics", fake_repo)

    rub = mcp_course.invoke(None, "statistics", "get_open_ended_rubric", {"question_id": "cccc3333dddd4444"})
    ev = rub["probe_evidence"]
    assert [e["tier"] for e in ev] == ["tier_0_fail", "tier_1_partial", "tier_2_full"]
    assert ev[0]["syntea_feedback"] == "Nothing to award."
    assert len(ev[1]["syntea_feedback"]) <= 1500
    assert ev[2]["points_earned"] == 6.0 and ev[2]["syntea_feedback"] == ""

    import service
    intel = service._syntea_section_intelligence("statistics", "1.4")
    card = intel["top_high_frequency_questions"][0]["open_ended_rubric"]
    assert [p["tier"] for p in card["probe_evidence"]] == ["tier_0_fail", "tier_1_partial", "tier_2_full"]
