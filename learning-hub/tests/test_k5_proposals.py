"""R17 K5: yesterday's open proposal does not stay listed next to today's for the same topic.

The engine makes at most one proposal per topic per UTC day, but an open proposal was never
retired, so from day two the Practice view listed one proposal per day for the same topic
("Recall drill" twice, three times...). The open list now keeps the newest open proposal per topic.
"""
import pathlib
import sys
from datetime import datetime, timedelta, timezone

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
import study_timer  # noqa: E402
import tutor_engine  # noqa: E402

COURSE = "math-analysis"
TOPICS = [{"id": "section-1.1", "title": "Sequences"}, {"id": "section-1.2", "title": "Series"}]


class Hub:
    def resume(self, course):
        return {"course": {"id": course, "topics": TOPICS}, "progress": {"attempts": [], "topics": {}},
                "reviews": {"items": []}, "misconceptions": {"items": []}}

    def catalog(self):
        return {"courses": [{"id": COURSE, "topics": TOPICS}]}


@pytest.fixture
def missed(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    quiz = practice.save_set(COURSE, "section:s-1-2", "quiz", now=now - timedelta(days=3))["set"]
    a, b = [i["card_id"] for i in quiz["items"][:2]]
    practice.review(a, 1, set_id=quiz["set_id"], now=now - timedelta(days=2))
    practice.review(b, 1, set_id=quiz["set_id"], now=now - timedelta(days=2))
    return now


def test_k5_the_open_list_keeps_one_proposal_per_topic(missed):
    now = missed
    first = tutor_engine.weak_areas(Hub(), COURSE, now=now - timedelta(days=1))["proposals"]
    second = tutor_engine.weak_areas(Hub(), COURSE, now=now)["proposals"]
    assert [p["topic_id"] for p in first] == [p["topic_id"] for p in second] == ["section-1.2"]
    assert first[0]["proposal_id"] != second[0]["proposal_id"]           # one per day, as designed
    listed = tutor_engine.list_proposals(COURSE, "open")["proposals"]
    assert [p["proposal_id"] for p in listed] == [second[0]["proposal_id"]], listed
    every = tutor_engine.list_proposals(COURSE, "all")["proposals"]
    assert len(every) == 2                                               # history is kept


def test_k5_a_decision_on_the_newest_is_what_the_open_list_follows(missed):
    now = missed
    tutor_engine.weak_areas(Hub(), COURSE, now=now - timedelta(days=1))
    today = tutor_engine.weak_areas(Hub(), COURSE, now=now)["proposals"][0]
    tutor_engine.decide(today["proposal_id"], "dismiss", now=now)
    assert tutor_engine.list_proposals(COURSE, "open")["proposals"] == []  # yesterday's does not come back
