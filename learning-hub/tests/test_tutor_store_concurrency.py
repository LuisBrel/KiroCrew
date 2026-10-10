"""The tutor store under concurrent requests: reads never rewrite it, writes never collide.

R14-Y, fixing R13 D1's Windows 503s.

GET ``/weak-areas`` calls ``tutor_engine.weak_areas`` on every request. It used to
rewrite ``data/tutor/weak-areas.json`` on each call, and several first calls raced to
write the default ``config.json``. On Windows an ``os.replace`` over a file another
thread has open raises ``PermissionError``, which ``server.py`` answers 503
(``race_http.py``: 12-15 of 75). A read whose answer matches the stored snapshot must
now write nothing, and the writes that are needed happen once, under the store lock.
The same lock covers the practice-set file, whose read-modify-write used to let two
saves at once drop one set (and race ``os.replace`` the same way).
"""
from __future__ import annotations

import json
import sys
import threading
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
TOPICS = [{"id": "section-1.1", "title": "Sequences"}, {"id": "section-1.2", "title": "Series"}]


class FakeHub:
    def __init__(self, attempts):
        self.state = {"course": {"id": COURSE, "topics": TOPICS},
                      "progress": {"attempts": list(attempts), "topics": {}},
                      "reviews": {"items": []}, "misconceptions": {"items": []}}

    def resume(self, course):
        if course != COURSE:
            raise ValueError("Course is not initialized")
        return self.state

    def catalog(self):
        return {"courses": [{"id": COURSE, "topics": TOPICS}]}


def attempt(n, result="fail"):
    return {"id": f"attempt-{n}", "topic_id": "section-1.1", "result": result, "support_used": [],
            "stage": "recall", "confidence": 2, "confirmed": True,
            "created_at": practice.iso(NOW - timedelta(days=1, minutes=n))}


@pytest.fixture
def writes(tmp_path, monkeypatch):
    """A temp app data root, and the name of every file the store replaces, in order."""
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    seen = []
    real = practice.atomic_write_json

    def counting(path, data):
        seen.append(Path(path).name)
        real(path, data)  # the real os.replace, so a Windows sharing race still surfaces

    monkeypatch.setattr(practice, "atomic_write_json", counting)
    monkeypatch.setattr(tutor_engine, "atomic_write_json", counting)
    return seen


def hammer(hub, *, threads=8, rounds=6):
    """*rounds* bursts of *threads* weak-areas reads started together; the errors they raised."""
    errors = []

    def worker(barrier):
        try:
            barrier.wait(10)
            tutor_engine.weak_areas(hub, COURSE, now=NOW)
        except Exception as exc:  # recorded, asserted by the caller
            errors.append(f"{type(exc).__name__}: {exc}")

    for _ in range(rounds):
        barrier = threading.Barrier(threads)
        pool = [threading.Thread(target=worker, args=(barrier,)) for _ in range(threads)]
        for thread in pool:
            thread.start()
        for thread in pool:
            thread.join(60)
        assert not any(thread.is_alive() for thread in pool), "a weak_areas call hung"
    return errors


def test_concurrent_first_reads_write_each_file_once(writes):
    assert hammer(FakeHub([attempt(n) for n in range(3)]), rounds=1) == []
    assert sorted(writes) == ["config.json", "weak-areas.json"]


def test_concurrent_repeat_reads_write_nothing_and_never_fail(writes):
    hub = FakeHub([attempt(n) for n in range(3)])
    first = tutor_engine.weak_areas(hub, COURSE, now=NOW)
    snapshot = tutor_engine.weak_areas_path().read_bytes()
    proposals = tutor_engine.proposals_path().read_bytes()
    writes.clear()
    assert hammer(hub) == []
    assert writes == []  # 48 reads that change nothing write nothing
    assert tutor_engine.weak_areas_path().read_bytes() == snapshot
    assert tutor_engine.proposals_path().read_bytes() == proposals  # no duplicate proposals
    assert tutor_engine.weak_areas(hub, COURSE, now=NOW)["courses"] == first["courses"]


def test_a_changed_assessment_is_still_written(writes):
    hub = FakeHub([attempt(n) for n in range(3)])
    tutor_engine.weak_areas(hub, COURSE, now=NOW)
    writes.clear()
    hub.state["progress"]["attempts"].append(attempt(9, "pass"))
    tutor_engine.weak_areas(hub, COURSE, now=NOW)
    assert writes == ["weak-areas.json"]
    stored = json.loads(tutor_engine.weak_areas_path().read_text(encoding="utf-8"))
    assert stored["courses"][COURSE]["topics"][0]["evidence"]["protocol_attempts"] == 4


SETS = (("unit:u1", "quiz"), ("unit:u1", "flashcards"), ("section:s-1-1", "flashcards"),
        ("section:s-1-2", "quiz"))


def test_concurrent_saves_keep_every_set_and_lists_never_fail(writes):
    errors, barrier = [], threading.Barrier(len(SETS) * 2)

    def run(fn, *args):
        try:
            barrier.wait(10)
            fn(*args)
        except Exception as exc:  # recorded, asserted below
            errors.append(f"{type(exc).__name__}: {exc}")

    pool = [threading.Thread(target=run, args=(practice.save_set, COURSE, scope, kind)) for scope, kind in SETS]
    pool += [threading.Thread(target=run, args=(practice.list_sets, COURSE)) for _ in SETS]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join(120)
    assert not any(thread.is_alive() for thread in pool), "a practice call hung"
    assert errors == []
    saved = practice.list_sets(COURSE)["sets"]
    assert sorted((s["scope"], s["kind"]) for s in saved) == sorted(SETS)
    assert writes == [f"{COURSE}.json"] * len(SETS)
