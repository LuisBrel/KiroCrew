"""The tutor/practice HTTP surface (F7): route shapes, strict fields and the 400/404 mapping.

Drives ``dispatch_tutor`` the way ``server.dispatch`` will (path segments after
``/api``, the raw query string) against a fake hub, in a temp app data root.
"""
from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402
from tutor_routes import dispatch_tutor, handles  # noqa: E402

COURSE = "math-analysis"
TOPICS = [{"id": "section-1.1", "title": "Sequences"}, {"id": "section-1.2", "title": "Series"}]


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


class FakeHub:
    def resume(self, course):
        if course != COURSE:
            raise ValueError("Course is not initialized")
        attempts = [{"id": f"a-{i}", "topic_id": "section-1.1", "result": "fail", "support_used": [],
                     "stage": "recall", "confidence": None, "confirmed": True,
                     "created_at": "2026-10-01T10:0%d:00Z" % i} for i in range(3)]
        return {"course": {"id": course, "topics": TOPICS}, "progress": {"attempts": attempts, "topics": {}},
                "reviews": {"items": []}, "misconceptions": {"items": []}}

    def catalog(self):
        return {"courses": [{"id": COURSE, "topics": TOPICS}]}


def call(method, target, payload=None, hub=None):
    """The same split server.dispatch does: unquoted segments after /api, raw query string."""
    parsed = urlsplit(target)
    parts = [unquote(x) for x in parsed.path.split("/") if x]
    if parts and parts[0] == "api":
        parts.pop(0)
    assert handles(parts), target
    return dispatch_tutor(hub or FakeHub(), method, parts, payload if payload is not None else {}, parsed.query)


@pytest.mark.parametrize("parts,expected", [
    (["courses", COURSE, "weak-areas"], True), (["courses", COURSE, "practice"], True),
    (["tutor", "proposals"], True), (["practice", "cards", "c-1", "review"], True),
    (["courses", COURSE], False), (["courses", COURSE, "attempts"], False), (["study", "timer"], False),
    ([], False), (["courses"], False)])
def test_handles_claims_exactly_the_tutor_and_practice_paths(parts, expected):
    assert handles(parts) is expected


def test_weak_areas_route_returns_the_engine_snapshot(data):
    result = call("GET", f"/api/courses/{COURSE}/weak-areas")
    assert result["courses"][0]["course_id"] == COURSE
    assert result["courses"][0]["topics"][0]["topic_id"] == "section-1.1"
    with pytest.raises(ValueError):
        call("GET", "/api/courses/nope/weak-areas")
    with pytest.raises(ValueError):
        call("GET", f"/api/courses/{COURSE}/weak-areas?refresh=1")
    with pytest.raises(KeyError):
        call("POST", f"/api/courses/{COURSE}/weak-areas")


def test_proposal_routes_list_and_decide(data):
    proposals = call("GET", f"/api/courses/{COURSE}/weak-areas")["proposals"]
    pid = proposals[0]["proposal_id"]
    listed = call("GET", f"/api/tutor/proposals?course_id={COURSE}")
    assert [p["proposal_id"] for p in listed["proposals"]] == [pid] and listed["status"] == "open"
    assert call("POST", f"/api/tutor/proposals/{pid}/accept")["status"] == "accepted"
    assert call("GET", "/api/tutor/proposals?status=accepted")["count"] == 1
    assert dispatch_tutor(FakeHub(), "GET", ["tutor", "proposals"], {}, {"status": ["all"]})["count"] == 1
    for target in ("/api/tutor/proposals?status=weird", "/api/tutor/proposals?owner=me",
                   "/api/tutor/proposals?course_id=x", "/api/tutor/proposals?status=open&status=all"):
        with pytest.raises(ValueError):
            call("GET", target)
    with pytest.raises(ValueError):
        call("POST", f"/api/tutor/proposals/{pid}/dismiss", {"note": "x"})
    with pytest.raises(ValueError):
        call("POST", f"/api/tutor/proposals/{pid}/dismiss")
    with pytest.raises(KeyError):
        call("POST", "/api/tutor/proposals/tp-0000000000000000/accept")
    with pytest.raises(KeyError):
        call("POST", f"/api/tutor/proposals/{pid}/delete")


def test_practice_routes_create_list_and_review(data):
    created = call("POST", f"/api/courses/{COURSE}/practice", {"scope": "unit:u1", "kind": "quiz"})
    assert created["status"] == "saved" and created["set"]["count"] == 11
    tutor = call("POST", f"/api/courses/{COURSE}/practice",
                 {"scope": "section:s-1-1", "kind": "flashcards", "source": "tutor", "title": "Mine",
                  "items": [{"prompt": "Bounded?", "answer": "Finite bounds exist."}]})
    assert tutor["set"]["source"] == "tutor" and tutor["set"]["items"][0]["topic_id"] == "section-1.1"
    listed = call("GET", f"/api/courses/{COURSE}/practice?scope=unit%3Au1")
    assert [s["set_id"] for s in listed["sets"]] == [created["set"]["set_id"]]
    assert len(call("GET", f"/api/courses/{COURSE}/practice")["sets"]) == 2
    card = created["set"]["items"][0]["card_id"]
    reviewed = call("POST", f"/api/practice/cards/{card}/review", {"grade": "good"})
    assert reviewed["status"] == "reviewed" and reviewed["schedule"]["interval_days"] == 1
    for payload in ({"scope": "unit:u1"}, {"scope": "unit:u1", "kind": "quiz", "course_id": "german"},
                    {"scope": "unit:u1", "kind": "quiz", "path": "/etc"}, {"scope": "../x", "kind": "quiz"}):
        with pytest.raises(ValueError):
            call("POST", f"/api/courses/{COURSE}/practice", payload)
    for target, payload in ((f"/api/practice/cards/{card}/review", {}),
                            (f"/api/practice/cards/{card}/review", {"grade": 4, "card": "x"}),
                            (f"/api/practice/cards/{card}/review?x=1", {"grade": 4}),
                            (f"/api/courses/{COURSE}/practice?kind=quiz", None)):
        with pytest.raises(ValueError):
            call("POST" if payload is not None else "GET", target, payload)
    with pytest.raises(KeyError):
        call("POST", f"/api/practice/cards/c-{'0' * 20}/review", {"grade": 4})
    with pytest.raises(KeyError):
        call("DELETE", f"/api/courses/{COURSE}/practice")
    with pytest.raises(KeyError):
        call("GET", "/api/practice/cards")


def test_payload_must_be_an_object(data):
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(FakeHub(), "POST", ["courses", COURSE, "practice"], ["scope"], "")
