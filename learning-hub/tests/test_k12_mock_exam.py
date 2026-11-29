"""R17 K12 G4: the timed mock exam (backend/exam.py, /api/practice/exam routes).

An exam-shaped paper is drawn with the accepted mixed draw (practice.mixed_set, K10 G3) and laid out as
a blueprint shaped like learning-protocol/templates/assessment-blueprint.json. The deadline lives on the
server: the paper the client gets carries no answers, a submit after the deadline plus the grace is
refused, and every graded answer is filed as a quiz review under the paper's mix set (the K5 B8 rule),
so misses raise that topic's miss_rate and come back sooner. A handed-in exam counts as study (reason
``exam``).
"""
import json
import pathlib
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import exam  # noqa: E402
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402
import tutor_decisions  # noqa: E402
import tutor_engine  # noqa: E402

COURSE = "statistics"   # an inline package below: the real course guide is not read for the paper
NOW = datetime(2026, 10, 4, 9, 0, tzinfo=timezone.utc)


def _choice(title, i, correct):
    return {"question": f"{title} question {i}: which statement is true?",
            "options": [f"{title} option A{i}", f"{title} option B{i}", f"{title} option C{i}"], "correct": correct,
            "answer": f"{title} model explanation {i}."}


PKG = {"units": [
    {"number": "1", "title": "Sequences", "sections": [
        {"number": "1.1", "title": "Limits", "practice_problems": [_choice("Limits", i, i % 3) for i in range(1, 4)]},
        {"number": "1.2", "title": "Monotone sequences",
         "practice_problems": [_choice("Monotone", i, (i + 1) % 3) for i in range(1, 4)]}]},
    {"number": "2", "title": "Series", "sections": [
        # The open items come first: blocked practice reviews them, so the draw takes them (due reviews first).
        {"number": "2.1", "title": "Geometric series", "practice_problems": [
            {"question": "Write 1/3 as a decimal, to three places.", "answer": "0.333"},
            _choice("Geometric", 1, 0), _choice("Geometric", 2, 2)]},
        {"number": "2.2", "title": "Convergence tests", "practice_problems": [
            {"question": "When does an infinite series converge?", "answer": "When its sequence of partial sums converges."},
            _choice("Tests", 1, 1), _choice("Tests", 2, 0)]}]}]}
SECTIONS = ("s-1-1", "s-1-2", "s-2-1", "s-2-2")
ANSWERS = [p["answer"] for u in PKG["units"] for s in u["sections"] for p in s["practice_problems"]]


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    return tmp_path / "data"


def _blocked_practice():
    """Each section practised on its own once (blocked practice), so the mixed draw may mix them."""
    for sid in SECTIONS:
        quiz = practice.save_set(COURSE, f"section:{sid}", "quiz", package=PKG, now=NOW - timedelta(days=3))["set"]
        practice.review(quiz["items"][0]["card_id"], 4, set_id=quiz["set_id"], now=NOW - timedelta(days=2))


def _paper(exam_id):
    """The stored paper with its answers, as only the server holds it."""
    _, record = exam.find(exam_id)
    rubric = {i["id"]: i["answer_or_rubric"] for i in record["blueprint"]["items"]}
    return record, [{**row, **rubric[row["card_id"]]} for row in record["paper"]]


def _miss_rate(topic, moment):
    cfg, _ = tutor_engine.load_config()
    rows = tutor_engine.assess_course(practice._GuideTopics([{"id": topic, "title": topic}]), COURSE, cfg, moment)["topics"]
    row = next((r for r in rows if r["topic_id"] == topic), None)
    return (row or {}).get("terms", {}).get("miss_rate", {}).get("value", 0.0)


def test_g4_the_paper_carries_no_answers_and_the_deadline_is_held_by_the_server(data):
    _blocked_practice()
    out = exam.start(COURSE, 10, 2, now=NOW, package=PKG)
    assert out["status"] == "started", out
    view = out["exam"]
    assert (view["status"], view["count"], view["time_limit_minutes"]) == ("running", 10, 2)
    assert view["remaining_seconds"] == 120 and view["grace_seconds"] == exam.GRACE_SECONDS
    assert view["deadline_at"] == "2026-10-04T09:02:00Z" and view["server_now"] == "2026-10-04T09:00:00Z"
    assert all(set(item) <= {"card_id", "number", "prompt", "choices"} for item in view["items"]), view["items"][0]
    assert "result" not in view
    text = json.dumps(view)
    assert not any(answer in text for answer in ANSWERS)
    assert '"correct"' not in text and '"answer' not in text and '"hint"' not in text
    # The paper is the accepted mixed draw: a saved mix set, interleaved across topics.
    record, paper = _paper(view["exam_id"])
    mix = [s for s in practice.list_sets(COURSE)["sets"] if s["set_id"] == record["set_id"]]
    assert len(mix) == 1 and mix[0]["scope"] == "mix"
    topics = [row["topic_id"] for row in paper]
    assert len(set(topics)) == 4 and all(a != b for a, b in zip(topics, topics[1:])), topics
    # The blueprint follows the protocol's assessment-blueprint template, key for key.
    template = json.loads((LH / "learning-protocol" / "templates" / "assessment-blueprint.json").read_text(encoding="utf-8"))
    blueprint = record["blueprint"]
    assert set(blueprint) == set(template)
    assert all(set(item) == set(template["items"][0]) for item in blueprint["items"])
    assert (blueprint["assessment_type"], blueprint["time_limit_minutes"], blueprint["assessment_id"]) == \
        ("mock-exam", 2, view["exam_id"])
    assert {i["hint_policy"] for i in blueprint["items"]} == {"none during scored attempt"}
    # One paper at a time: starting again while it runs answers the running paper.
    again = exam.start(COURSE, 10, 2, now=NOW + timedelta(seconds=30), package=PKG)
    assert (again["status"], again["exam"]["exam_id"], again["exam"]["remaining_seconds"]) == ("running", view["exam_id"], 90)
    # The client cannot set or move the deadline: the routes take no such field.
    for body in ({"course_id": COURSE, "deadline_at": "2030-01-01T00:00:00Z"}, {"course_id": COURSE, "remaining_seconds": 9999}):
        with pytest.raises(ValueError):
            server.dispatch(None, "POST", "/api/practice/exam", body)
    with pytest.raises(ValueError):
        server.dispatch(None, "POST", f"/api/practice/exam/{view['exam_id']}/submit", {"answers": {}, "submitted_at": "x"})


def test_g4_submit_grades_the_paper_files_reviews_and_counts_as_study(data):
    _blocked_practice()
    view = exam.start(COURSE, 10, 2, now=NOW, package=PKG)["exam"]
    record, paper = _paper(view["exam_id"])
    choice = [row for row in paper if row.get("choices")]
    numeric = next(row for row in paper if row["answer"] == "0.333")
    text = next(row for row in paper if row["answer"].startswith("When its"))
    right, wrong = choice[0], choice[1]
    answers = {right["card_id"]: {"choice": right["correct"]}, wrong["card_id"]: {"choice": (wrong["correct"] + 1) % 3},
               numeric["card_id"]: {"text": "1/3"}, text["card_id"]: {"text": "When the partial sums settle."}}
    before_rate = _miss_rate(wrong["topic_id"], NOW)
    before = len(practice.card_events(COURSE))
    out = exam.submit(view["exam_id"], answers, [wrong["card_id"]], now=NOW + timedelta(seconds=90))
    assert out["status"] == "submitted"
    result = out["exam"]["result"]
    assert result["handed_in"] is True and result["late"] is False
    verdicts = {row["card_id"]: row["verdict"] for row in result["items"]}
    assert verdicts[right["card_id"]] == "right" and verdicts[wrong["card_id"]] == "wrong"
    assert verdicts[numeric["card_id"]] == "to-mark" and verdicts[text["card_id"]] == "to-mark"
    blank = [c for c, v in verdicts.items() if v == "blank"]
    assert len(blank) == 6
    # The answers come back only now, with the learner's own response and flag.
    by_card = {row["card_id"]: row for row in result["items"]}
    assert by_card[numeric["card_id"]]["answer"] == "0.333" and by_card[numeric["card_id"]]["response"] == "1/3"
    assert by_card[wrong["card_id"]]["flagged"] is True and by_card[right["card_id"]]["correct"] == right["correct"]
    # Every graded answer is a quiz review filed under the paper's mix set: misses are review fails.
    events = practice.card_events(COURSE)[before:]
    assert {(e["set_id"], e["kind"], e["scope"]) for e in events} == {(record["set_id"], "quiz", "mix")}
    assert {e["card_id"]: e["result"] for e in events} == {right["card_id"]: "pass", wrong["card_id"]: "fail",
                                                           **{c: "fail" for c in blank}}
    assert _miss_rate(wrong["topic_id"], NOW + timedelta(seconds=90)) > before_rate
    # Per-unit scores: unit 1 and unit 2, each with its own counts.
    units = {u["unit_id"]: u for u in result["units"]}
    assert set(units) == {"u1", "u2"} and sum(u["total"] for u in units.values()) == 10
    assert result["score"]["to_mark"] == 2 and result["score"]["right"] == 1
    # The exam counts as study: 90 seconds, reason "exam".
    entries = [e for e in study_timer.read_entries(course_id=COURSE) if e.get("reason") == "exam"]
    assert len(entries) == 1 and entries[0]["kind"] == "session" and entries[0]["counted_seconds"] == 90.0
    assert result["study"]["counted"] is True and result["study"]["seconds"] == 90.0
    # Open answers are marked after the paper is in: the typed number by the number check, the text by the learner.
    exam.mark(view["exam_id"], numeric["card_id"], "right", by="number", now=NOW + timedelta(seconds=95))
    marked = exam.mark(view["exam_id"], text["card_id"], "wrong", now=NOW + timedelta(seconds=99))["exam"]["result"]
    assert marked["score"]["to_mark"] == 0 and marked["score"]["right"] == 2
    tail = practice.card_events(COURSE)[-2:]
    assert [(e["card_id"], e["grade"], e["set_id"]) for e in tail] == [(numeric["card_id"], 4, record["set_id"]),
                                                                       (text["card_id"], 1, record["set_id"])]
    with pytest.raises(ValueError):
        exam.mark(view["exam_id"], text["card_id"], "right", now=NOW + timedelta(seconds=100))
    with pytest.raises(ValueError):
        exam.mark(view["exam_id"], right["card_id"], "wrong", now=NOW + timedelta(seconds=100))
    # A repeated hand-in (a retry, or the auto-submit racing the button) changes nothing.
    count = len(practice.card_events(COURSE))
    again = exam.submit(view["exam_id"], {}, now=NOW + timedelta(seconds=100))
    assert again["status"] == "already-submitted" and len(practice.card_events(COURSE)) == count
    # A short exam is not a "very short session" friction signal.
    for k in range(3):
        study_timer._append_entry({**entries[0], "timer_id": f"ex-extra-{k}"})
    signals = study_timer.signals(study_timer.read_entries(), courses=[], catalog_by_course={}, prefs={},
                                  reviews_by_course={}, now="2026-10-04T09:10:00Z")
    assert not [s for s in signals if s["id"] == "repeated-short-cancelled"], signals


def test_g4_a_submit_after_the_deadline_plus_grace_is_refused(data):
    _blocked_practice()
    first = exam.start(COURSE, 4, 1, now=NOW, package=PKG)["exam"]
    edge = NOW + timedelta(seconds=60 + exam.GRACE_SECONDS)
    late = exam.submit(first["exam_id"], {}, now=edge)["exam"]
    assert late["status"] == "submitted" and late["result"]["late"] is True       # inside the grace: accepted
    later = NOW + timedelta(minutes=5)
    second = exam.start(COURSE, 4, 1, now=later, package=PKG)["exam"]
    events = len(practice.card_events(COURSE))
    with pytest.raises(ValueError, match="Time is up"):
        exam.submit(second["exam_id"], {}, now=later + timedelta(seconds=60 + exam.GRACE_SECONDS + 1))
    read = exam.read(second["exam_id"], now=later + timedelta(minutes=3))["exam"]
    assert read["status"] == "expired" and read["result"]["handed_in"] is False
    assert read["result"]["study"]["counted"] is False
    assert len(practice.card_events(COURSE)) == events                           # nothing filed for it
    assert len([e for e in study_timer.read_entries(course_id=COURSE) if e.get("reason") == "exam"]) == 1
    # A paper left open past its deadline closes on the next read, without a submit.
    third = exam.start(COURSE, 4, 1, now=later + timedelta(minutes=10), package=PKG)["exam"]
    assert third["exam_id"] != second["exam_id"]
    gone = exam.read(third["exam_id"], now=later + timedelta(minutes=12))["exam"]
    assert gone["status"] == "expired" and "items" in gone["result"]
    assert all(row["answer"] for row in gone["result"]["items"])                  # the answers are shown now


def test_running_exam_drafts_survive_reload_without_exposing_answer_keys(data):
    _blocked_practice()
    view = exam.start(COURSE, 4, 3, now=NOW, package=PKG)["exam"]
    record, paper = _paper(view["exam_id"])
    choice = next(row for row in paper if row.get("choices"))
    written = next(row for row in paper if not row.get("choices"))
    answers = {choice["card_id"]: {"choice": 1}, written["card_id"]: {"text": "My saved draft reasoning."}}
    saved = exam.save_answers(view["exam_id"], answers, [written["card_id"]],
                              now=NOW + timedelta(seconds=20))["exam"]
    assert saved["saved_answers"] == answers
    assert saved["saved_flagged"] == [written["card_id"]]
    assert all(set(item) <= {"card_id", "number", "prompt", "choices"} for item in saved["items"])
    assert '"correct"' not in json.dumps(saved) and '"answer"' not in json.dumps(saved)
    restored = exam.latest(COURSE, now=NOW + timedelta(seconds=30))["exam"]
    assert restored["exam_id"] == view["exam_id"]
    assert restored["saved_answers"] == answers
    fresh = exam.start(COURSE, 4, 3, package=PKG)["exam"]
    route = server.dispatch(None, "GET", f"/api/practice/exam?course_id={COURSE}", None)
    assert route["status"] == "running" and route["exam"]["exam_id"] == fresh["exam_id"]
    with pytest.raises(ValueError):
        exam.save_answers(view["exam_id"], {"c-" + "0" * 20: {"text": "x"}},
                          now=NOW + timedelta(seconds=31))


def test_g4_a_tutor_written_question_is_reported_under_its_sections_unit(data):
    _blocked_practice()
    tutor = practice.save_set(COURSE, "section:s-2-2", "quiz", source="tutor", package=PKG, now=NOW - timedelta(days=1),
                              items=[{"prompt": "Tutor question: is the harmonic series convergent?", "answer": "No."}])["set"]
    practice.review(tutor["items"][0]["card_id"], 1, set_id=tutor["set_id"], now=NOW - timedelta(days=2))
    view = exam.start(COURSE, 12, 5, now=NOW, package=PKG)["exam"]
    _, paper = _paper(view["exam_id"])
    row = next(r for r in paper if r["card_id"] == tutor["items"][0]["card_id"])
    assert (row["unit_id"], row["unit_title"], row["topic_id"]) == ("u2", "Series", "section-2.2")
    result = exam.submit(view["exam_id"], {}, now=NOW + timedelta(seconds=30))["exam"]["result"]
    assert [u["unit_id"] for u in result["units"]] == ["u1", "u2"]


def test_g4_a_mock_exam_needs_two_topics_practised_first(data):
    out = exam.start(COURSE, 10, 2, now=NOW, package=PKG)
    assert (out["status"], out["exam"]) == ("not-enough-practice", None)
    assert not exam.exams_path(COURSE).exists()


def test_g4_the_exam_routes_validate_their_input(data):
    out = server.dispatch(None, "POST", "/api/practice/exam", {"course_id": "math-analysis"})
    assert out["status"] == "not-enough-practice" and out["exam"] is None
    for bad in ({}, {"course_id": "nope"}, {"course_id": "math-analysis", "n": 2}, {"course_id": "math-analysis", "n": True},
                {"course_id": "math-analysis", "minutes": 0}, {"course_id": "math-analysis", "minutes": 181},
                {"course_id": "math-analysis", "minutes": 2.5}):
        with pytest.raises(ValueError):
            server.dispatch(None, "POST", "/api/practice/exam", bad)
    with pytest.raises(ValueError):
        server.dispatch(None, "GET", "/api/practice/exam", None)
    with pytest.raises(ValueError):
        server.dispatch(None, "GET", "/api/practice/exam/not-an-id", None)
    with pytest.raises(KeyError):
        server.dispatch(None, "GET", "/api/practice/exam/ex-" + "0" * 20, None)
    _blocked_practice()
    view = exam.start(COURSE, 4, 1, now=NOW, package=PKG)["exam"]
    card = view["items"][0]["card_id"]
    for bad in ({"answers": {"c-" + "0" * 20: {"text": "x"}}}, {"answers": {card: {"choice": 9}}},
                {"answers": {card: {"text": "x" * 5000}}}, {"answers": {card: {"colour": "red"}}}, {"answers": []},
                {"answers": {}, "flagged": ["c-" + "1" * 20]}):
        with pytest.raises(ValueError):
            exam.submit(view["exam_id"], bad.get("answers"), bad.get("flagged"), now=NOW + timedelta(seconds=10))
    with pytest.raises(ValueError):                     # an answer cannot be marked before the paper is in
        exam.mark(view["exam_id"], card, "right", now=NOW + timedelta(seconds=10))


def test_exam_handoff_rejects_foreign_and_stale_attempts_and_does_not_relink_papers(data):
    slot, foreign = "learning-statistics-session-1", "learning-statistics-session-2"
    offer = tutor_decisions.record_turn(slot, "apply", "requested_mock", {
        "action": {"kind": "start_mock_exam", "params": {}},
    })["suggestion"]
    identifier = offer["id"]
    tutor_decisions.decide(slot, identifier, "accepted", 0)
    tutor_decisions.decide(slot, identifier, "failed", 1)
    tutor_decisions.decide(slot, identifier, "accepted", 1)
    for origin, attempt in ((foreign, 2), (slot, 1)):
        hub = SimpleNamespace(resume=lambda course: {"progress": {"sessions": [{"id": "supplied", "slot_key": origin}]}})
        with pytest.raises(ValueError, match="no longer available"):
            server.dispatch(hub, "POST", "/api/practice/exam", {"course_id": COURSE,
                "handoff": {"session_id": "supplied", "id": identifier, "attempt": attempt}})
    _blocked_practice()
    first = exam.start(COURSE, 4, 1, now=NOW, package=PKG)["exam"]
    reference = (slot, identifier, 2)
    existing = exam.start(COURSE, 4, 1, now=NOW, package=PKG, handoff=reference)
    assert existing["status"] == "running" and existing["exam"]["exam_id"] == first["exam_id"]
    assert tutor_decisions.activity_for("exam", first["exam_id"]) is None
    next_start = NOW + timedelta(minutes=5)
    linked = exam.start(COURSE, 4, 1, now=next_start, package=PKG, handoff=reference)["exam"]
    assert linked["exam_id"] != first["exam_id"]
    retry = exam.start(COURSE, 4, 1, now=next_start, package=PKG, handoff=reference)["exam"]
    assert retry["exam_id"] == linked["exam_id"]
    exam.submit(linked["exam_id"], {}, now=next_start + timedelta(seconds=20))
    assert tutor_decisions.decide(slot, identifier, "executed", 2)["suggestion"]["state"] == "executed"


def test_persisted_exam_result_repairs_an_interrupted_handoff_receipt(data, monkeypatch):
    _blocked_practice()
    slot = "learning-statistics-session-1"
    offer = tutor_decisions.record_turn(slot, "apply", "requested_mock", {
        "action": {"kind": "start_mock_exam", "params": {}},
    })["suggestion"]
    identifier = offer["id"]
    tutor_decisions.decide(slot, identifier, "accepted", 0)
    ref = (slot, identifier, 1)
    view = exam.start(COURSE, 4, 1, now=NOW, package=PKG, handoff=ref)["exam"]
    exam_id = view["exam_id"]
    answers = {row["card_id"]: {"choice": 0} if row.get("choices") else {"text": "My answer."} for row in view["items"]}

    def interrupted(*args):
        raise OSError("simulated interruption after saving the graded paper")

    with monkeypatch.context() as patch:
        patch.setattr(tutor_decisions, "complete_activity", interrupted)
        graded = exam.submit(exam_id, answers, now=NOW + timedelta(seconds=20))["exam"]
        assert graded["result"]["handed_in"]
    assert tutor_decisions.decide(slot, identifier, "executed", 1)["suggestion"]["state"] == "executed"
    reopened = exam.read(exam_id, now=NOW + timedelta(seconds=21))["exam"]
    assert reopened["status"] == "submitted"
    assert tutor_decisions.decide(slot, identifier, "executed", 1)["suggestion"]["state"] == "completed"
    assert exam.start(COURSE, 4, 1, now=NOW + timedelta(seconds=21), package=PKG, handoff=ref)["exam"]["exam_id"] == exam_id
