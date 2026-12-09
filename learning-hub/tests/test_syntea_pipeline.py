"""The Syntea ingestion pipeline's offline parts: course registry, status, derived files and the builder.

The browser harvest (syntea-research/pipeline/syntea_harvest.mjs) needs a logged-in Syntea session and is
not run here; these tests build a tiny harvested course on disk and check what the Python side makes of it.
"""
import json
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "syntea-research"))

from pipeline import build_course_bank, config, derive, syntea_course  # noqa: E402

FOLDER = "Pipeline Test Course"


@pytest.fixture
def research(monkeypatch, tmp_path):
    monkeypatch.setenv("SYNTEA_RESEARCH_ROOT", str(tmp_path))
    course = config.resolve_course("math-analysis", folder=FOLDER)
    root = tmp_path / "Courses Analysis" / FOLDER
    raw = root / "raw_runs"
    raw.mkdir(parents=True)
    cycles = [{"unit_id": "U1", "cycle_id": "C11", "unit_index": 1, "cycle_index": 1},
              {"unit_id": "U2", "cycle_id": "C21", "unit_index": 2, "cycle_index": 1}]
    mcq = {"id": "q1", "question": "Which sequence is geometric?", "type": "ssq", "difficulty": "easy",
           "options": ["5, 10, 20", "5, 10, 15"], "unit_id": "U1", "cycle_id": "C11", "appearances": 3}
    oeq = {"id": "q2", "question": "Explain monotony.", "type": "oeq", "difficulty": "easy", "max_points": 6,
           "unit_id": "U1", "cycle_id": "C11", "appearances": 2}
    mock_only = {"id": "q3", "question": "Describe the inverse of an exponential function.", "type": "oeq",
                 "difficulty": "hard", "max_points": 10, "unit_id": "U2", "cycle_id": None, "appearances": 1}
    (raw / "cycle_quiz_saturation.json").write_text(json.dumps({"cycles": cycles, "cycleStats": [{"cycle": "1.1", "draws": 20}],
                                                                "questions": [{**mcq, "unit_index": 1, "cycle_index": 1}]}))
    (raw / "mock_exam_saturation.json").write_text(json.dumps({"totalRuns": 50, "consecutive_zero_new": 40,
                                                               "questions": [mcq, oeq, mock_only]}))
    keys = [{"id": "q1", "question": mcq["question"], "type": "single_choice", "options": mcq["options"],
             "correct_answer": "5, 10, 20", "max_points": 3, "feedback": []},
            {"id": "q2", "question": oeq["question"], "type": "open_question", "correct_answer": "A sequence is monotone when it never turns. It only increases or only decreases.",
             "max_points": 6, "feedback": [{"syntea_feedback": "You did not say what monotone means.", "points_earned": 0, "max_points": 6}]},
            {"id": "q3", "question": mock_only["question"], "type": "open_question", "correct_answer": "The logarithm is the inverse function.",
             "max_points": 10, "feedback": []}]
    (raw / "answer_keys.json").write_text(json.dumps({"keys": keys}))
    probes = {"q2": [{"tier": "tier_0_fail", "syntea_feedback": "Nothing to award.", "score_pct": 0.0, "points_earned": 0, "max_points": 6},
                     {"tier": "tier_1_partial", "syntea_feedback": "Missing the decreasing case.", "score_pct": 50.0, "points_earned": 3, "max_points": 6},
                     {"tier": "tier_2_full", "syntea_feedback": "", "score_pct": 100.0, "points_earned": 6, "max_points": 6}]}
    (raw / "open_ended_probes.json").write_text(json.dumps({"probes": probes}))
    (root / "analytics").mkdir()
    (root / "analytics" / "radio_transcripts.json").write_text(json.dumps({"courseCode": "DLBDSMFC01", "courseName": "Mathematics: Analysis",
        "episodes": [{"episodeNumber": 1, "unitNumber": 1, "cycleNumber": 1, "cycleTitle": "Sequences", "title": "Sequences, simply",
                      "durationSeconds": 600, "turnCount": 1, "turns": [{"speaker": "1", "text": "Welcome.", "startTime": 0}]}]}))
    return course, root


def test_registry_knows_math_and_needs_details_for_new_courses():
    c = config.resolve_course("math-analysis")
    assert (c.code, c.syntea_name, c.folder) == ("DLBDSMFC01", "Mathematics: Analysis", "Mathematics - Analysis")
    with pytest.raises(SystemExit):
        config.resolve_course("no-such-course")
    new = config.resolve_course("computer-vision", code="X1", folder="CV", syntea_name="Introduction to Computer Vision")
    assert new.study_folder == "computer_vision"


def test_derive_writes_probe_files_and_radio_markdown(research):
    _, root = research
    out = derive.derive_all(root)
    assert out["probe_files"] == 1 and out["radio_markdown"] == 1
    probe = json.loads(next((root / "rubric_probes").glob("oe_probe_*.json")).read_text())
    assert probe["unit_id"] == "Unit 1" and probe["cycle_id"] == "1.1"
    assert [p["tier"] for p in probe["probes"]] == ["tier_0_fail", "tier_1_partial", "tier_2_full"]
    md = (root / "materials" / "radio_transcripts" / "00_ALL_RADIO_PODCAST_TRANSCRIPTS.md").read_text()
    assert "Episode 1 (§1.1 Sequences)" in md and "**[00:00] Host**: Welcome." in md
    assert derive.derive_all(root)["probe_files"] == 1   # idempotent


def test_builder_maps_cycles_keys_probes_and_mock_only_questions(research):
    course, root = research
    assert build_course_bank.main(["--course", course.slug, "--folder", FOLDER]) == 0
    bank = json.loads((root / "analytics" / "question_bank.json").read_text())
    by_id = {q["syntea_id"]: q for q in bank["questions"]}
    assert set(by_id) == {"q1", "q2", "q3"}
    assert by_id["q1"]["correct_answer"] == "5, 10, 20" and by_id["q1"]["cycle_id"] == "1.1"
    assert set(by_id["q1"]["source_modes"]) == {"mock_exam", "cycle_quiz"}
    rubric = by_id["q2"]["open_ended_rubric"]
    assert [p["tier"] for p in rubric["probe_evidence"]] == ["tier_0_fail", "tier_1_partial", "tier_2_full"]
    assert rubric["model_answer"].startswith("A sequence is monotone")
    assert by_id["q3"]["unit_id"] == "Unit 2" and by_id["q3"]["section_routing"] == "inferred_from_text"
    assert by_id["q3"]["cycle_id"].startswith("2.")
    assert bank["saturation"]["mock_exam_consecutive_zero_new_runs"] == 40
    assert bank["radio_podcasts"]["total_episodes"] == 1


def test_status_reports_what_exists(research):
    course, _ = research
    st = syntea_course.course_status(course)
    assert st["exists"] and st["mock_exam_pool"]["questions"] == 3 and st["mock_exam_pool"]["zero_new_streak"] == 40
    assert st["answer_keys"]["count"] == 3
    assert st["open_question_probes"] == {"questions": 1, "by_tier": {"tier_0_fail": 1, "tier_1_partial": 1, "tier_2_full": 1}}
    assert st["radio"]["episodes"] == 1


def test_grading_needs_explicit_consent(research):
    course, _ = research
    with pytest.raises(SystemExit, match="--yes"):
        syntea_course.harvest(course, ["grade"], yes=False, from_zero=False, poll=60, max_graded=1, keep_space=True)


def test_from_zero_archives_instead_of_deleting(research):
    course, root = research
    dest = syntea_course.archive(course)
    assert dest and (pathlib.Path(dest) / "raw_runs" / "answer_keys.json").is_file()
    assert not (root / "raw_runs").exists()
