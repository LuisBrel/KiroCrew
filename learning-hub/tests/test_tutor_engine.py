"""The weak-areas engine: scores, labels, typed proposals, decisions, and that it never writes protocol state.

Offline. A fake hub serves hand-built course state for the scoring cases; the
byte-identity case drives the real Learning Protocol adapter on a temp state
root, with its real file locks on every OS.
"""
from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import practice  # noqa: E402
import study_timer  # noqa: E402
import tutor_engine  # noqa: E402

COURSE = "math-analysis"
NOW = datetime(2026, 10, 2, 12, 0, tzinfo=timezone.utc)
TOPICS = [{"id": "unit-1", "title": "Sequences and Series"},
          {"id": "section-1.1", "title": "Sequences: Convergence and Monotony"},
          {"id": "section-1.2", "title": "Series: Definition and Convergence"},
          {"id": "section-1.3", "title": "Specific Sequences and Series"},
          {"id": "P0.1", "title": "Basic arithmetic"}]
_ids = itertools.count(1)


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


class FakeHub:
    def __init__(self, **courses):
        self.courses = {k.replace("_", "-"): v for k, v in courses.items()}

    def resume(self, course):
        if course not in self.courses:
            raise ValueError("Course is not initialized")
        return self.courses[course]

    def catalog(self):
        return {"courses": [{"id": c, "topics": TOPICS} for c in self.courses]}


def attempt(topic, result, *, confirmed=True, support=(), stage="independent-execution", confidence=None,
            days_ago=2, **extra):
    return {"id": f"attempt-{next(_ids)}", "topic_id": topic, "result": result, "support_used": list(support),
            "stage": stage, "confidence": confidence, "confirmed": confirmed,
            "created_at": practice.iso(NOW - timedelta(days=days_ago, minutes=next(_ids))), "course_id": COURSE, **extra}


def review_item(topic, *, due_days, priority="high", status="pending"):
    return {"id": f"review-{next(_ids)}", "topic_id": topic, "due_at": practice.iso(NOW + timedelta(days=due_days)),
            "status": status, "priority": priority, "reason": "Check independent execution"}


def state(attempts=(), reviews=(), misconceptions=(), topics=None):
    return {"course": {"id": COURSE, "topics": TOPICS},
            "progress": {"attempts": list(attempts), "topics": topics or {}},
            "reviews": {"items": list(reviews)}, "misconceptions": {"items": list(misconceptions)}}


def run(hub, now=NOW, course=COURSE):
    return tutor_engine.weak_areas(hub, course, now=now)


def rows(result):
    return {r["topic_id"]: r for r in result["courses"][0]["topics"]}


def test_no_attempts_is_insufficient_evidence_never_weak(data):
    result = run(FakeHub(math_analysis=state()))
    block = result["courses"][0]
    assert block["topics"] == [] and block["proposals"] == []
    assert block["untouched"] == {"label": "insufficient evidence", "count": len(TOPICS),
                                  "topic_ids": [t["id"] for t in TOPICS]}
    assert block["counts"] == {"weak": 0, "watch": 0, "on track": 0, "insufficient evidence": len(TOPICS)}
    one_fail = run(FakeHub(math_analysis=state([attempt("section-1.1", "fail")])))
    row = rows(one_fail)["section-1.1"]
    assert row["label"] == "insufficient evidence" and row["ranked"] is False
    assert row["terms"]["miss_rate"]["value"] == 1.0
    assert one_fail["courses"][0]["proposals"] == []
    not_started = tutor_engine.weak_areas(FakeHub(), "statistics", now=NOW)["courses"][0]
    assert not_started["state"] == "no-learning-record" and "not initialized" in not_started["detail"]
    assert not_started["topics"] == []


def test_a_fail_heavy_topic_ranks_first_with_its_numbers(data):
    attempts = ([attempt("section-1.1", r) for r in ("fail", "fail", "fail", "pass")]
                + [attempt("section-1.2", "pass") for _ in range(3)]
                + [attempt("section-1.3", r) for r in ("partial", "pass")])
    reviews = [review_item("section-1.1", due_days=1) for _ in range(3)]
    result = run(FakeHub(math_analysis=state(attempts, reviews)))
    ranked = result["courses"][0]["topics"]
    assert [r["topic_id"] for r in ranked][0] == "section-1.1"
    assert ranked[0]["label"] == "weak" and ranked[0]["score"] > ranked[1]["score"]
    assert rows(result)["section-1.2"]["label"] == "on track"
    terms = ranked[0]["terms"]
    assert terms["miss_rate"]["value"] == 0.75 and "3 fail + 0 partial of the last 4 scored" in terms["miss_rate"]["detail"]
    assert terms["open_items"]["value"] == 1.0 and terms["overdue"]["value"] == 0.0
    assert "card_lapse_rate" not in terms
    weights = result["weights"]
    present = sum(weights[t] for t in terms)
    expected = sum(weights[t] * v["value"] for t, v in terms.items()) / present
    assert abs(ranked[0]["score"] - round(expected, 3)) <= 0.002
    proposal = result["proposals"][0]
    assert proposal["topic_id"] == "section-1.1" and proposal["type"] == "retrieval-drill"
    assert "0.75" in proposal["why"] and proposal["action"] == {"practice_scope": "section:s-1-1", "questions": 3}
    assert set(proposal["evidence_ids"]) >= {a["id"] for a in attempts[:4]} | {r["id"] for r in reviews}


def test_an_overdue_review_proposes_review_now(data):
    attempts = [attempt("section-1.2", "partial"), attempt("section-1.2", "pass")]
    overdue = review_item("section-1.2", due_days=-1, priority="normal")
    result = run(FakeHub(math_analysis=state(attempts, [overdue, review_item("section-1.3", due_days=3)])))
    row = rows(result)["section-1.2"]
    assert row["terms"]["overdue"]["value"] == 1.0
    assert row["signals"]["overdue_reviews"][0]["id"] == overdue["id"]
    proposal = next(p for p in result["proposals"] if p["topic_id"] == "section-1.2")
    assert proposal["type"] == "review-now" and proposal["action"]["review_id"] == overdue["id"]
    assert f"review overdue since {overdue['due_at']}" in proposal["why"]
    assert overdue["id"] in proposal["evidence_ids"]
    assert not any(p["topic_id"] == "section-1.3" for p in result["proposals"])


def test_a_misconception_proposes_misconception_fix(data):
    attempts = [attempt("section-1.3", "fail", feedback="Treats bounded as convergent"),
                attempt("section-1.3", "partial", feedback="Treats bounded as convergent")]
    mis = {"id": "focus-1", "topic_id": "section-1.3", "description": "Treats bounded as convergent",
           "status": "needs-review"}
    solved = {"id": "focus-2", "topic_id": "section-1.1", "description": "old", "status": "resolved"}
    result = run(FakeHub(math_analysis=state(attempts, [review_item("section-1.3", due_days=-2)], [mis, solved])))
    proposal = next(p for p in result["proposals"] if p["topic_id"] == "section-1.3")
    assert proposal["type"] == "misconception-fix"
    assert proposal["action"]["misconception_id"] == "focus-1"
    assert "Treats bounded as convergent" in proposal["why"] and "focus-1" in proposal["evidence_ids"]
    assert "section-1.1" not in rows(result)
    assert proposal["mastery_certified"] is False


def test_unconfirmed_attempts_weigh_half_and_both_confidence_scales_normalise(data):
    hub = FakeHub(math_analysis=state(
        [attempt("section-1.1", "pass"), attempt("section-1.1", "fail", confirmed=False),
         attempt("section-1.2", "pass"), attempt("section-1.2", "pass"),
         attempt("section-1.3", "pass"), attempt("section-1.3", "pass")],
        topics={"section-1.2": {"confidence": 0.25}, "section-1.3": {"confidence": 2}}))
    by = rows(run(hub))
    assert by["section-1.1"]["terms"]["miss_rate"]["value"] == round(0.5 / 1.5, 3)
    assert by["section-1.1"]["evidence"]["unconfirmed"] == 1
    assert by["section-1.2"]["terms"]["low_confidence"]["value"] == 0.75
    assert by["section-1.3"]["terms"]["low_confidence"]["value"] == 0.75
    assert [tutor_engine.normalise_confidence(v) for v in (1, 5, 3, 0.0, 1.0, 0.4, 0, True, "4", 9)] == \
        [0.0, 1.0, 0.5, 0.0, 1.0, 0.4, 0.0, None, None, None]


def test_weights_come_from_data_tutor_config_json(data):
    hub = FakeHub(math_analysis=state([attempt("section-1.1", r) for r in ("fail", "pass", "pass", "pass")]))
    run(hub)
    assert json.loads(tutor_engine.config_path().read_text(encoding="utf-8")) == tutor_engine.DEFAULT_CONFIG
    only_miss = {t: 0 for t in tutor_engine.TERMS}
    only_miss["miss_rate"] = 1
    practice.atomic_write_json(tutor_engine.config_path(), {"weights": only_miss, "label_weak": 0.2})
    result = run(hub)
    row = rows(result)["section-1.1"]
    assert result["config"] == "ok" and row["score"] == row["terms"]["miss_rate"]["value"] == 0.25
    assert row["label"] == "weak"
    practice.atomic_write_json(tutor_engine.config_path(), {"weights": {"miss_rate": -1, "bogus": 2}, "x": 1})
    result = run(hub)
    assert result["weights"]["miss_rate"] == 0.25 and "weights.miss_rate" in result["config"]
    tutor_engine.config_path().write_bytes(b"{not json")
    result = run(hub)
    assert "malformed" in result["config"] and result["weights"] == tutor_engine.DEFAULT_CONFIG["weights"]
    assert tutor_engine.config_path().read_bytes() == b"{not json"


def test_repeated_misses_of_one_question_propose_explain_differently(data):
    attempts = [attempt("section-1.2", "fail", item_id="q-ratio"), attempt("section-1.2", "fail", item_id="q-ratio"),
                attempt("section-1.2", "pass", item_id="q-other")]
    result = run(FakeHub(math_analysis=state(attempts)))
    proposal = result["proposals"][0]
    assert rows(result)["section-1.2"]["signals"]["repeat_misses"] == ["q-ratio"]
    assert proposal["type"] == "explain-differently" and proposal["action"]["item_ids"] == ["q-ratio"]
    assert "analogy" in proposal["action"]["styles"]


def test_heavy_support_proposes_worked_example_and_a_low_stage_proposes_stage_up(data):
    helped = [attempt("section-1.1", "fail", support=["hint"]) for _ in range(2)] + \
        [attempt("section-1.1", "partial", support=["worked example"])]
    stuck = [attempt("section-1.2", "pass", stage="recall", confidence=1, days_ago=30) for _ in range(3)]
    result = run(FakeHub(math_analysis=state(helped + stuck)))
    types_by_topic = {p["topic_id"]: p["type"] for p in result["proposals"]}
    assert types_by_topic["section-1.1"] == "worked-example-then-try"
    assert types_by_topic["section-1.2"] == "stage-up"
    stage_up = next(p for p in result["proposals"] if p["type"] == "stage-up")
    assert stage_up["action"]["from_stage"] == "recall" and stage_up["action"]["to_stage"] == "explanation"


def test_due_flashcards_propose_flashcards_due_and_feed_the_lapse_rate(data):
    deck = practice.save_set(COURSE, "section:s-1-1", "flashcards", now=NOW - timedelta(days=5))["set"]
    first, second = deck["items"][0]["card_id"], deck["items"][1]["card_id"]
    practice.review(first, "again", now=NOW - timedelta(days=3))
    practice.review(second, "good", now=NOW - timedelta(days=3))
    result = run(FakeHub(math_analysis=state()))
    row = rows(result)["section-1.1"]
    assert row["terms"]["card_lapse_rate"]["value"] == 0.5 and row["evidence"]["flashcard_reviews"] == 2
    assert sorted(row["signals"]["due_cards"]) == sorted([first, second])
    proposal = result["proposals"][0]
    assert proposal["type"] == "flashcards-due" and sorted(proposal["action"]["card_ids"]) == sorted([first, second])
    assert proposal["action"]["practice_scope"] == "section:s-1-1"


def test_proposals_are_capped_once_per_topic_per_day_and_decisions_are_logged(data):
    attempts = [attempt(t, "fail") for t in ("unit-1", "section-1.1", "section-1.2", "section-1.3") for _ in range(3)]
    hub = FakeHub(math_analysis=state(attempts))
    first = run(hub)["proposals"]
    assert len(first) == 3 and len({p["topic_id"] for p in first}) == 3
    assert all(p["type"] in tutor_engine.PROPOSAL_TYPES and p["why"] and p["evidence_ids"] for p in first)
    lines = tutor_engine.proposals_path().read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert [p["proposal_id"] for p in run(hub, now=NOW + timedelta(hours=2))["proposals"]] == \
        [p["proposal_id"] for p in first]
    assert len(tutor_engine.proposals_path().read_text(encoding="utf-8").splitlines()) == 3
    accepted = tutor_engine.decide(first[0]["proposal_id"], "accept", now=NOW)
    assert accepted["status"] == "accepted" and accepted["proposal"]["status"] == "accepted"
    assert tutor_engine.decide(first[0]["proposal_id"], "accept")["status"] == "already-accepted"
    with pytest.raises(ValueError):
        tutor_engine.decide(first[0]["proposal_id"], "dismiss")
    assert tutor_engine.decide(first[1]["proposal_id"], "dismiss")["status"] == "dismissed"
    with pytest.raises(KeyError):
        tutor_engine.decide("tp-" + "0" * 16, "accept")
    for pid, decision in (("p-1", "accept"), (first[2]["proposal_id"], "maybe")):
        with pytest.raises(ValueError):
            tutor_engine.decide(pid, decision)
    same_day = run(hub, now=NOW + timedelta(hours=3))["proposals"]
    assert first[1]["topic_id"] not in {p["topic_id"] for p in same_day}
    assert {p["proposal_id"]: p["status"] for p in same_day}[first[0]["proposal_id"]] == "accepted"
    assert tutor_engine.list_proposals(COURSE, "accepted")["count"] == 1
    assert tutor_engine.list_proposals(status="all")["count"] == 4
    next_day = run(hub, now=NOW + timedelta(days=1))["proposals"]
    assert {p["date"] for p in next_day} == {"2026-10-03"}
    events = [json.loads(x)["event"] for x in tutor_engine.proposals_path().read_text(encoding="utf-8").splitlines()]
    assert events.count("accepted") == 1 and events.count("dismissed") == 1


def test_the_snapshot_is_merged_per_course_and_never_claims_mastery(data):
    hub = FakeHub(math_analysis=state([attempt("section-1.1", "pass") for _ in range(4)]),
                  statistics=state([attempt("section-1.1", "fail", course_id="statistics") for _ in range(3)]))
    everything = tutor_engine.weak_areas(hub, now=NOW)
    assert [c["course_id"] for c in everything["courses"]] == list(tutor_engine.COURSES)
    run(hub)
    snapshot = json.loads(tutor_engine.weak_areas_path().read_text(encoding="utf-8"))
    assert set(snapshot["courses"]) == set(tutor_engine.COURSES)
    assert snapshot["courses"]["statistics"]["topics"][0]["label"] == "weak"
    text = json.dumps(everything)
    labels = {r["label"] for c in everything["courses"] for r in c["topics"]}
    assert labels <= {"weak", "watch", "on track", "insufficient evidence"} and "master" not in text.replace(
        "mastery_automatic", "").replace("mastery_certified", "")
    assert everything["policy"]["writes_protocol_state"] is False and everything["policy"]["mastery_certified"] is False
    assert all(p["mastery_certified"] is False for p in everything["proposals"])
    assert sorted(p.name for p in tutor_engine.tutor_root().iterdir()) == \
        ["config.json", "proposals.jsonl", "weak-areas.json"]


@pytest.fixture
def real_hub(tmp_path, monkeypatch):
    """The real Learning Protocol adapter on a temp state root, with its real file locks."""
    import service
    config = tmp_path / "hub-config.json"
    config.write_text(json.dumps({"protocol_root": str(ROOT / "learning-protocol"),
                                  "state_root": str(tmp_path / "state")}), encoding="utf-8")
    before = set(sys.modules)
    hub, _ = service.load_hub(config)
    yield hub, tmp_path / "state"
    for name in set(sys.modules) - before:
        if name in ("state_store", "tutor_handoff", "family_courses", "learning_hub_protocol_adapter"):
            sys.modules.pop(name, None)


def tree_hashes(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file()}


def test_the_protocol_state_is_byte_identical_before_and_after(data, real_hub):
    hub, state_root = real_hub
    hub.initialize(COURSE, "learner-1")
    session = hub.start_session(COURSE, "section-1.1", "weak areas check")["session"]["id"]
    ids = []
    for result, feedback in (("fail", "Confuses bounded with convergent"), ("partial", ""), ("pass", "")):
        ids.append(hub.record_attempt(COURSE, session, "section-1.1", "my answer", result, [],
                                      confidence=2, feedback=feedback, review_days=0)["attempt"]["id"])
    for attempt_id in ids[:2]:
        hub.confirm_attempt(COURSE, attempt_id)
    before = tree_hashes(state_root)
    assert before
    result = tutor_engine.weak_areas(hub, COURSE, now=datetime.now(timezone.utc) + timedelta(days=1))
    everything = tutor_engine.weak_areas(hub)
    assert tree_hashes(state_root) == before
    row = rows(result)["section-1.1"]
    assert row["evidence"]["protocol_attempts"] == 3 and row["evidence"]["unconfirmed"] == 1
    assert row["evidence"]["open_misconceptions"] == 1 and row["terms"]["overdue"]["value"] == 1.0
    assert result["proposals"][0]["type"] == "misconception-fix"
    assert {c["course_id"]: c["state"] for c in everything["courses"]}["statistics"] == "no-learning-record"
    assert not any(p.is_relative_to(state_root) for p in tutor_engine.tutor_root().rglob("*"))


def load_conductor(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    spec = importlib.util.spec_from_file_location("conductor_b1", ROOT / "mcp/conductor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_conductor_get_weak_areas_tool_returns_real_data(data, monkeypatch):
    conductor = load_conductor(monkeypatch)
    hub = FakeHub(math_analysis=state([attempt("section-1.1", "fail") for _ in range(3)]))
    one = conductor.invoke("get_weak_areas", {"course_id": COURSE}, load=lambda: hub)
    assert one.get("state") != "not-built" and one["schema"] == tutor_engine.SNAPSHOT_SCHEMA
    assert one["courses"][0]["topics"][0]["topic_id"] == "section-1.1"
    pid = one["proposals"][0]["proposal_id"]
    assert conductor.invoke("accept_proposal", {"proposal_id": pid}, load=None)["status"] == "accepted"
    with pytest.raises(ValueError):
        conductor.invoke("dismiss_proposal", {"proposal_id": pid}, load=None)
    every = conductor.invoke("get_weak_areas", {}, load=lambda: hub)
    assert len(every["courses"]) == len(tutor_engine.COURSES)


def test_readiness_uses_recent_independent_passes_and_aliases():
    import render_bridge
    topic = next(t for t in render_bridge._load_unit0_rich(course="math-analysis").values() if t.get("micro_steps"))
    tid = topic["id"]
    step = next(render_bridge._u0_micro_steps(topic))[0]
    events = [attempt(tid, "fail", stage="delayed-retention", days_ago=10-i) for i in range(5)]
    events += [attempt(step, "pass", days_ago=4), attempt(tid, "pass", days_ago=3)]
    assert tutor_engine.topic_readiness(events, topic_id=tid, course_id=COURSE)["status"] == "in_progress"
    events += [attempt(step, "pass", days_ago=i) for i in (2, 1, 0)]
    result = tutor_engine.topic_readiness(events, topic_id=tid, course_id=COURSE)
    assert result["status"] == "ready" and result["independent_accuracy"] == 1
    assert result["stage"] == "independent-execution"
    assert tutor_engine.topic_readiness([attempt(tid, "pass", score=1)], topic_id=tid)["status"] != "ready"
    assert tutor_engine.topic_readiness([attempt(tid, "fail", stage="transfer")], topic_id=tid)["stage"] is None


def test_readiness_rejects_missing_support_and_replayed_ids():
    for value in (None, False, "", {}):
        event = attempt("topic", "pass")
        event["support_used"] = value
        assert tutor_engine.topic_readiness([event, dict(event)], topic_id="topic")["independent_accuracy"] is None
    event = attempt("topic", "pass")
    del event["support_used"]
    assert tutor_engine.topic_readiness([event], topic_id="topic")["independent_accuracy"] is None
    event = attempt("topic", "pass")
    assert tutor_engine.topic_readiness([event, dict(event)], topic_id="topic")["status"] == "in_progress"


def test_readiness_sorts_before_rolling_window():
    events = [attempt("topic", "pass", days_ago=i) for i in (1, 2, 3, 4, 5)]
    events += [attempt("topic", "fail", days_ago=20)]
    assert tutor_engine.topic_readiness(events, topic_id="topic")["status"] == "ready"


def test_readiness_scopes_aliases_and_rejects_unregistered_steps(monkeypatch):
    import render_bridge
    courses = {"one": {"A": {"id": "A", "aliases": ["shared"], "micro_steps": [{"id": "A.real"}]}},
               "two": {"B": {"id": "B", "aliases": ["shared"]}}}
    monkeypatch.setattr(render_bridge, "_load_unit0_rich", lambda *, course: courses[course])
    tutor_engine._READINESS_ALIAS_INDEX.clear()
    events = [attempt("shared", "pass", course_id="two"), attempt("B", "pass", course_id="two")]
    assert tutor_engine.topic_readiness(events, topic_id="B", course_id="two")["status"] == "ready"
    assert tutor_engine.topic_readiness([attempt("shared", "pass", course_id="one")], topic_id="A", course_id="one")["status"] == "in_progress"
    assert tutor_engine.topic_readiness([attempt("A.fake", "pass", course_id="one")], topic_id="A", course_id="one")["independent_accuracy"] is None
    assert tutor_engine.topic_readiness([attempt("A.fake", "pass")], topic_id="A")["independent_accuracy"] is None


def test_readiness_rejects_ambiguous_ids_and_foreign_courses(monkeypatch):
    import render_bridge
    topics = {"A": {"id": "A", "aliases": ["shared", "B"]},
              "B": {"id": "B", "aliases": ["shared"]}}
    monkeypatch.setattr(render_bridge, "_load_unit0_rich", lambda *, course: topics)
    tutor_engine._READINESS_ALIAS_INDEX.clear()
    events = [attempt("shared", "pass", course_id="one"), attempt("shared", "pass", course_id="one"),
              attempt("B", "pass", course_id="one"), attempt("B", "pass", course_id="one")]
    for topic in ("A", "B", "shared"):
        assert tutor_engine.topic_readiness(events, topic_id=topic, course_id="one")["independent_accuracy"] is None
    foreign = [attempt("A", "pass", course_id="two") for _ in range(2)]
    assert tutor_engine.topic_readiness(foreign, topic_id="A", course_id="one")["independent_accuracy"] is None


def test_readiness_rejects_invalid_ids_and_timestamps():
    events = [attempt("topic", "pass", id=value) for value in (None, "", "  ", 1)]
    events.append(attempt("topic", "pass", created_at="invalid"))
    assert tutor_engine.topic_readiness(events, topic_id="topic")["independent_accuracy"] is None


def test_readiness_filters_course_and_malformed_topics_and_normalizes_ids():
    for course in ("", None, "foreign"):
        event = attempt("P0.1", "pass", course_id=course)
        assert tutor_engine.topic_readiness([event], topic_id="P0.1", course_id=COURSE)["independent_accuracy"] is None
    event = attempt("P0.1", "pass", id="att-1")
    assert tutor_engine.topic_readiness([event], topic_id="P0.1", course_id=COURSE)["independent_accuracy"] == 1
    assert tutor_engine.topic_readiness([event, {**event, "id": " att-1 "}], topic_id="P0.1", course_id=COURSE)["status"] == "in_progress"
    for bad in (["bad"], {}):
        assert tutor_engine.topic_readiness([attempt(bad, "pass")], topic_id="P0.1", course_id=COURSE)["independent_accuracy"] is None


def test_readiness_sorts_timezone_offsets_chronologically():
    events = [attempt("topic", "pass", created_at=f"2026-01-01T0{i}:00:00Z") for i in range(2, 7)]
    events.append(attempt("topic", "fail", created_at="2026-01-01T03:30:00+02:00"))
    assert tutor_engine.topic_readiness(events, topic_id="topic")["status"] == "ready"


def test_practice_readiness_merges_registered_aliases(monkeypatch):
    import render_bridge
    topics = {"A": {"id": "A", "aliases": ["alias"]}}
    monkeypatch.setattr(render_bridge, "_load_unit0_rich", lambda *, course: topics)
    monkeypatch.setattr(practice, "card_events", lambda course: [])
    tutor_engine._READINESS_ALIAS_INDEX.clear()
    events = [attempt("A", "pass", course_id="one"), attempt("alias", "pass", course_id="one")]
    summary = practice.topic_summary("one", attempts=events)
    for topic in ("A", "alias"):
        assert summary[topic]["readiness"] == tutor_engine.topic_readiness(events, topic_id=topic, course_id="one")
        assert summary[topic]["readiness"]["status"] == "ready"


def test_practice_foundation_fallback_and_empty_topic(monkeypatch, tmp_path):
    monkeypatch.setattr(practice, "published_guide", lambda course: None)
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    assert practice.guide("python", root=tmp_path)["units"][0]["id"] == "unit-0-foundations"
    monkeypatch.setattr(practice, "package_path", lambda *a, **k: None)
    monkeypatch.setattr(practice, "_foundation_practice", lambda *a, **k: None)
    assert practice.guide("python", root=tmp_path)["state"] == "not-available"
    monkeypatch.setattr(practice, "card_events", lambda course: [])
    assert not practice.topic_summary("python", attempts=[attempt(" ", "pass")])


def test_foundation_merge_ignores_invalid_topic_ids(monkeypatch, tmp_path):
    scripts = str(ROOT / "learning-protocol" / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import family_courses
    import learning_hub
    protocol = tmp_path / "protocol"
    setup = tmp_path / "setup"
    setup.mkdir()
    (setup / "unit0-test.json").touch()
    existing = [{"id": []}, {"id": {}}, {"id": " existing "}]
    foundation = {"course_id": "test", "topics": [{"id": []}, {"id": {}}, {"id": " "},
                                                        {"id": " existing "}, {"id": " new "}]}
    monkeypatch.setattr(learning_hub, "ROOT", protocol)
    monkeypatch.setattr(learning_hub, "read_json", lambda path: foundation if path.name == "unit0-test.json" else {})
    monkeypatch.setattr(family_courses, "merge_catalog", lambda _: {"courses": [{"id": "test", "topics": existing}]})
    hub = learning_hub.LearningHub(tmp_path / "state")
    assert hub.courses["test"]["topics"] == [{"id": []}, {"id": {}}, {"id": "existing"}, {"id": "new"}]
    assert sum(t.get("id") == "existing" for t in hub.courses["test"]["topics"]) == 1


def test_all_foundation_topics_are_recordable(tmp_path, monkeypatch):
    scripts = str(ROOT / "learning-protocol" / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import learning_hub
    ticks = itertools.count()
    monkeypatch.setattr(learning_hub, "utc_now", lambda: (NOW + timedelta(seconds=next(ticks))).isoformat())
    hub = learning_hub.LearningHub(tmp_path)
    paths = sorted((ROOT / "setup").glob("unit0-*.json"))
    assert len(paths) == 13
    for path in paths:
        foundation = json.loads(path.read_text())
        course = foundation.get("course_id") or "math-analysis"
        ids = [t["id"] for t in hub.courses[course]["topics"]]
        assert len(ids) == len(set(ids))
        hub.initialize(course, "learner")
        for row in foundation["topics"]:
            topic = row["id"]
            session = hub.start_session(course, topic, "Foundation")["session"]["id"]
            recorded = [hub.record_attempt(course, session, topic, "Answer", "pass", [])["attempt"] for _ in range(2)]
            assert len({a["id"] for a in recorded}) == 2
            assert len({a["created_at"] for a in recorded}) == 2
            for event in recorded:
                hub.confirm_attempt(course, event["id"])
            events = hub.resume(course)["progress"]["attempts"]
            assert tutor_engine.topic_readiness(events, topic_id=topic, course_id=course)["status"] == "ready"


def test_contract_practice_adds_foundations_once_before_cache(monkeypatch, tmp_path):
    contract = {"units": [{"number": "1", "title": "First", "sections": []}]}
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (contract, "test", "foundation-test"))
    monkeypatch.setattr(practice, "learner_view_module", lambda root: None)
    practice._GUIDES.clear()
    result = practice.guide("python", root=tmp_path)
    assert [u["id"] for u in result["units"]].count("unit-0-foundations") == 1
    assert result["units"][0]["id"] == "unit-0-foundations"
    assert practice.guide("python", root=tmp_path) is result
    practice._GUIDES.clear()


def test_readiness_missing_course_and_unhashable_fallback_topics(monkeypatch):
    monkeypatch.setattr(practice, "card_events", lambda course: [])
    events = [attempt("v2", "pass") for _ in range(5)]
    for event in events:
        del event["course_id"]
    assert tutor_engine.topic_readiness(events, topic_id="v2", course_id=COURSE)["status"] != "ready"
    for topic in (["v2"], {"id": "v2"}):
        events = [attempt(None, "pass"), attempt(None, "pass")]
        for event in events:
            event["topic"] = topic
        assert tutor_engine.topic_readiness(events, topic_id=None, course_id=COURSE)["status"] != "ready"
        assert not practice.topic_summary(COURSE, attempts=events)


def test_legacy_persisted_attempts_keep_readiness_credit(tmp_path):
    scripts = str(ROOT / "learning-protocol" / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import learning_hub
    hub = learning_hub.LearningHub(tmp_path)
    hub.initialize(COURSE, "learner")
    events = [attempt("P0.1", "pass"), attempt("P0.1", "pass")]
    for event in events:
        del event["course_id"]
    foreign = {**attempt("P0.1", "pass"), "course_id": "python"}
    def save(data):
        data["progress"]["attempts"] = events + [foreign]
        return {}
    hub._change(COURSE, save)
    projected = hub.resume(COURSE)["progress"]["attempts"]
    assert projected[-1]["course_id"] == "python"
    assert tutor_engine.topic_readiness(projected, topic_id="P0.1", course_id=COURSE)["status"] == "ready"
    assert tutor_engine.topic_readiness(events, topic_id="P0.1", course_id=COURSE)["status"] != "ready"


def test_assess_course_rejects_attempts_from_another_course(data):
    attempts = [{**attempt("section-1.1", "fail"), "course_id": "python"} for _ in range(2)]
    result = run(FakeHub(math_analysis=state(attempts, reviews=[review_item("section-1.1", due_days=1)])))
    row = rows(result)["section-1.1"]
    assert row["label"] != "weak" and row["evidence"]["protocol_attempts"] == 0
    assert row["readiness"]["status"] == "needs_independent_check"


def test_assess_course_combines_aliases_and_legacy_attempts(data):
    events = [attempt("P0.1", "pass"), attempt("P0.1.place-value", "pass")]
    events[0].pop("course_id")
    events[1]["course_id"] = None
    events += [attempt("P0.1", "fail", course_id=foreign) for foreign in ("python", "")]
    result = rows(run(FakeHub(math_analysis=state(events))))["P0.1"]
    assert result["readiness"]["status"] == "ready"
    assert result["terms"]["miss_rate"]["value"] == 0
