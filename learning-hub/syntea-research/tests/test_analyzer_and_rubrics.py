"""Tests for Syntea Courses Analysis rubric extraction and analyzer."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.analyzer import generate_analytics
from pipeline.config import classify_and_rename_material, ensure_course_dirs
from pipeline.rubric_extractor import extract_rubric_from_probes
from pipeline.schemas import ProbeAttempt, RubricProbeRecord, question_hash


def test_classify_and_rename_material():
    cat, name = classify_and_rename_material("001-v3-2026-0924_DLBDSSPDS01-01_Course_Book.pdf", "DLBDSSPDS01-01")
    assert cat == "course_book"
    assert name.startswith("00_") and name.endswith(".pdf")

    cat2, name2 = classify_and_rename_material("DLBDSSPDS01-01 Session3", "DLBDSSPDS01-01")
    assert cat2 == "session"
    assert name2.startswith("sessions/Session_03_")


def test_rubric_extraction_and_analytics(tmp_path: Path):
    course = "Test Course"
    dirs = ensure_course_dirs(course, root=tmp_path)

    stem_oe = "Explain Bayes' theorem and state the role of the prior and marginal likelihood."
    qid_oe = question_hash(stem_oe)
    stem_mcq = "Which distribution models rare independent events in a fixed interval?"
    qid_mcq = question_hash(stem_mcq)

    run1 = {
        "run_id": "quiz_cycle_1_run_1",
        "mode": "cycle_quiz",
        "course_name": course,
        "course_code": "TEST01",
        "started_at": "2026-11-21T12:00:00Z",
        "questions": [
            {
                "question_id": qid_mcq,
                "question_type": "mcq",
                "stem": stem_mcq,
                "options": ["Poisson", "Uniform", "Cauchy", "Beta"],
                "correct_answer": "Poisson",
                "explanation": "Poisson models count of rare events in a fixed interval.",
                "is_correct": True,
                "unit_id": "Unit 2",
                "cycle_id": "2.4",
            },
            {
                "question_id": qid_oe,
                "question_type": "open_ended",
                "stem": stem_oe,
                "is_correct": False,
                "unit_id": "Unit 1",
                "cycle_id": "1.4",
            },
        ],
    }
    (dirs["raw_runs"] / "quiz_cycle_1_run_1.json").write_text(json.dumps(run1), encoding="utf-8")

    probe = RubricProbeRecord(
        question_id=qid_oe,
        stem=stem_oe,
        unit_id="Unit 1",
        cycle_id="1.4",
        probes=[
            ProbeAttempt(
                tier="tier_0_fail",
                submitted_answer="It reverses probabilities.",
                syntea_feedback="Your answer is missing the formula P(A|B) = P(B|A)P(A)/P(B). Avoid confusing P(A|B) with P(B|A).",
                score_pct=15.0,
                passed=False,
            ),
            ProbeAttempt(
                tier="tier_2_full",
                submitted_answer="Bayes' theorem computes posterior P(A|B) = P(B|A)P(A)/P(B), where P(A) is prior, P(B|A) is likelihood, and P(B) is marginal likelihood.",
                syntea_feedback="Complete and accurate.",
                score_pct=100.0,
                passed=True,
            ),
        ],
    )
    (dirs["rubric_probes"] / f"oe_probe_{qid_oe}.json").write_text(json.dumps(probe.to_dict()), encoding="utf-8")

    qb_path, ui_path, md_path = generate_analytics(course, "test-course", "TEST01", root=tmp_path)
    assert qb_path.is_file() and ui_path.is_file() and md_path.is_file()

    qb = json.loads(qb_path.read_text(encoding="utf-8"))
    assert len(qb["questions"]) == 2
    oe_item = next(q for q in qb["questions"] if q["question_type"] == "open_ended")
    assert oe_item["open_ended_rubric"]["what_to_include"]
    assert oe_item["open_ended_rubric"]["what_to_avoid"]
    assert oe_item["open_ended_rubric"]["model_answer"].startswith("Bayes' theorem")
