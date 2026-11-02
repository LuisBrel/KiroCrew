"""R16 H4: the end-of-session pack -- build (preview) and save to the course's practice deck.

Offline and deterministic: a temp app data root, the bundled math-analysis study guide
(read only) and a fake Learning Protocol hub. No model is called.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import practice  # noqa: E402
import session_pack  # noqa: E402
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402

COURSE = "math-analysis"
NOW = datetime(2026, 10, 2, 12, 0, tzinfo=timezone.utc)
SESSION = "session-abc123"
TOPICS = [{"id": f"section-{u}.{s}", "title": t} for u, s, t in (
    (1, 1, "Sequences"), (1, 2, "Series"), (1, 3, "Specific series"), (2, 1, "Functions"), (2, 2, "Exp and log"),
    (3, 1, "First derivative"))]
SERIES_CHAT = [
    {"role": "user", "text": "Can you explain when an infinite series converges? I mix up the terms and the partial sums."},
    {"role": "assistant", "text": "Good question. The **partial sum** is what matters:\n\n"
     "- **Telescoping series**: a series whose partial sums collapse so that only a few terms remain.\n"
     "- **Necessary term test** - if the series converges, the terms tend to zero.\n\n"
     "The harmonic series shows the converse fails: its terms tend to zero but the partial sums grow."},
    {"role": "user", "text": "So convergence of the series means the partial sums converge?"},
    {"role": "assistant", "text": "Exactly: an infinite series converges when its sequence of partial sums has a finite limit."},
]


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


class FakeHub:
    def __init__(self, attempts=()):
        self.attempts = list(attempts)

    def resume(self, course):
        if course != COURSE:
            raise ValueError("Course is not initialized")
        return {"course": {"id": course, "topics": TOPICS},
                "progress": {"attempts": [dict(a) for a in self.attempts], "topics": {}},
                "reviews": {"items": []}, "misconceptions": {"items": []}}

    def catalog(self):
        return {"courses": [{"id": COURSE, "topics": TOPICS}]}


def attempt(n, topic, result="fail", session=None, feedback="", said=""):
    return {"id": f"attempt-{n:04d}", "session_id": session or "session-older", "topic_id": topic, "result": result,
            "support_used": [], "stage": "recall", "confidence": None, "confirmed": True, "feedback": feedback,
            "learner_output": said, "created_at": f"2026-10-0{1 + n % 2}T10:{n:02d}:00Z"}


def body(turns=SERIES_CHAT, **extra):
    return {"session_id": SESSION, "turns": turns, **extra}


def build(hub=None, **kw):
    return session_pack.build(hub, COURSE, body(**kw), now=NOW)


def test_a_pack_comes_from_what_the_conversation_covered(data):
    pack = build()
    assert pack["state"] == "ready", pack
    assert 6 <= len(pack["cards"]) <= 10 and 3 <= len(pack["questions"]) <= 5
    assert pack["covered_sections"][0]["id"] == "s-1-2"
    prompts = [c["prompt"] for c in pack["cards"]]
    # The tutor's own bold definitions become cards, first.
    assert prompts[0] == "Telescoping series" and pack["cards"][0]["item_id"].startswith("session:")
    assert "Necessary term test" in prompts and "Partial sum" in prompts
    # A term the guide also defines is the guide's own card (its answer and its schedule).
    ntt = next(c for c in pack["cards"] if c["prompt"] == "Necessary term test")
    assert ntt["item_id"].startswith("/units/0/sections/1/definitions/") and ntt["why"] == "From this conversation"
    # The guide's own questions come before the conversation's terms asked as questions.
    assert not pack["questions"][0]["prompt"].startswith("What does")
    assert {c["origin"] for c in pack["cards"]} == {"covered"} and pack["sources"]["weak_areas"] == "unavailable"
    section_quiz = [i["item_id"] for i in practice.scope_items(practice.guide(COURSE), "section:s-1-2", "quiz")[0]]
    assert set(section_quiz) <= {q["item_id"] for q in pack["questions"]}
    for item in pack["cards"] + pack["questions"]:
        assert item["prompt"].strip() and item["answer"].strip() and item["why"]
        assert item["card_id"] == practice.card_id_for(COURSE, item["item_id"])
    # Deterministic: the same conversation gives the same pack, and a preview writes nothing.
    assert build() == pack
    assert not practice.sets_path(COURSE).exists()


def test_the_open_section_counts_as_covered_even_when_the_words_do_not_match(data):
    pack = build(turns=[{"role": "user", "text": "Help me with this part please."}], section_id="s-3-1")
    assert pack["state"] == "ready" and pack["covered_sections"][0]["id"] == "s-3-1"
    assert {q["topic_id"] for q in pack["questions"] if q["origin"] == "covered"} >= {"section-3.1"}


def test_recorded_mistakes_and_weak_areas_join_the_pack(data):
    # A missed flashcard in the deck (latest review a lapse) ...
    flash = practice.save_set(COURSE, "section:s-2-1", "flashcards", now=NOW)["set"]
    missed = flash["items"][0]
    practice.review(missed["card_id"], "again", now=NOW)
    # ... and protocol attempts: this session's wrong answer with feedback, older fails on a weak topic.
    hub = FakeHub([attempt(1, "section-1.1", session=SESSION, feedback="Monotone AND bounded, not just bounded.",
                           said="Every bounded sequence converges."),
                   attempt(2, "section-2.2"), attempt(3, "section-2.2"), attempt(4, "section-2.2", "partial")])
    pack = build(hub=hub)
    assert pack["state"] == "ready", pack
    assert pack["sources"]["weak_areas"] == "ok" and pack["sources"]["attempts"] == "ok"
    origins = [i["origin"] for i in pack["cards"] + pack["questions"]]
    assert {"covered", "mistake", "weak"} <= set(origins)
    fix = next(c for c in pack["cards"] if c["item_id"] == "attempt:attempt-0001")
    assert fix["origin"] == "mistake" and fix["why"] == "A mistake from this session"
    assert "Every bounded sequence converges." in fix["prompt"] and fix["answer"].startswith("Monotone AND bounded")
    # The missed flashcard is already in the flashcard deck, so it comes back as a question instead.
    assert missed["card_id"] not in {c["card_id"] for c in pack["cards"]}
    assert missed["card_id"] in {q["card_id"] for q in pack["questions"]}
    weak = [i for i in pack["cards"] + pack["questions"] if i["origin"] == "weak"]
    assert weak and all(i["why"].startswith("A weak area:") for i in weak)
    assert len(pack["cards"]) <= 10 and len(pack["questions"]) <= 5
    assert pack["counts"]["mistake"] >= 2 and pack["counts"]["weak"] >= 1


def test_cards_already_in_the_deck_are_left_out(data):
    first = build()
    guide_cards = practice.save_set(COURSE, "section:s-1-2", "flashcards", now=NOW)["set"]["items"]
    held = {i["card_id"] for i in guide_cards}
    again = build()
    assert again["skipped"] >= len(held & {c["card_id"] for c in first["cards"]})
    assert not held & {c["card_id"] for c in again["cards"]}
    assert not {practice.norm_prompt(i["prompt"]) for i in guide_cards} & {practice.norm_prompt(c["prompt"]) for c in again["cards"]}


def test_an_empty_conversation_has_nothing_to_pack_yet(data):
    for turns in ([], [{"role": "user", "text": "   "}], None):
        pack = session_pack.build(FakeHub(), COURSE, {"session_id": SESSION, "turns": turns}, now=NOW)
        assert pack["state"] == "empty" and pack["reason"] == "no-conversation"
        assert pack["message"] == "Nothing to pack yet. Ask the tutor about this section first, then end the session."
        assert pack["cards"] == [] and pack["questions"] == []


def test_a_conversation_with_nothing_to_turn_into_cards_says_so(data):
    pack = build(turns=[{"role": "user", "text": "Hello!"}, {"role": "assistant", "text": "Hi, what shall we study?"}])
    assert pack["state"] == "empty" and pack["reason"] == "nothing-found" and pack["message"] == session_pack.NOTHING


def test_tool_status_is_not_turned_into_a_flashcard(data):
    turns = [
        {"role": "assistant", "text": "**Pinhole and lens cameras -- quick check**: narration script, scriptid cs-eb5966e366f554a353d39716, created 2026-10-22 09:08 UTC. Find it in the Library; nothing was rendered, so it is text only until you build it in Content studio."},
        *SERIES_CHAT,
    ]
    pack = build(turns=turns)
    assert pack["state"] == "ready"
    assert all("scriptid" not in c["answer"] and "nothing was rendered" not in c["answer"]
               for c in pack["cards"])
    assert "Pinhole and lens cameras -- quick check" not in {c["prompt"] for c in pack["cards"]}


def test_saved_operational_session_pack_rows_are_hidden_from_the_deck(data):
    operational = {
        "item_id": "session:57ab06ae83a6f745",
        "prompt": "Pinhole and lens cameras -- quick check",
        "answer": "narration script, scriptid cs-eb5966e366f554a353d39716, created 2026-10-22 09:08 UTC. Find it in the Library; nothing was rendered.",
        "origin": "covered",
        "card_id": practice.card_id_for(COURSE, "session:57ab06ae83a6f745"),
    }
    # Simulate a row written by an older build. New saves are refused by
    # save_pack_set; legacy rows remain on disk for audit but must not reach
    # the learner's deck.
    set_id = "ps-57ab06ae83a6f7450001"
    practice.atomic_write_json(practice.sets_path(COURSE), {
        "schema": practice.SET_SCHEMA,
        "course_id": COURSE,
        "sets": {set_id: {
            "schema": practice.SET_SCHEMA,
            "set_id": set_id,
            "course_id": COURSE,
            "scope": "section:s-1-2",
            "kind": "flashcards",
            "source": "tutor",
            "title": "Legacy tutor cards",
            "created_at": practice.iso(NOW),
            "count": 1,
            "items": [operational],
            "provenance": {"kind": "session-pack", "session_id": SESSION},
        }},
    })
    assert practice.list_sets(COURSE, now=NOW)["sets"] == []


def test_saving_writes_two_tutor_sets_with_provenance_and_the_practice_view_reads_them_back(data):
    pack = build()
    kept_cards = pack["cards"][:-1]   # the learner removed one card in the preview
    out = session_pack.save(COURSE, {"session_id": SESSION, "section_id": "s-1-2", "cards": kept_cards,
                                     "questions": pack["questions"]}, now=NOW)
    assert out["status"] == "saved" and out["scope"] == "section:s-1-2"
    assert out["counts"] == {"cards": len(kept_cards), "questions": len(pack["questions"])}
    listing = practice.list_sets(COURSE, now=NOW)
    sets = {s["kind"]: s for s in listing["sets"]}
    assert set(sets) == {"flashcards", "quiz"}
    for kind, sent in (("flashcards", kept_cards), ("quiz", pack["questions"])):
        rec = sets[kind]
        assert rec["source"] == "tutor" and rec["scope"] == "section:s-1-2"
        assert rec["title"] == ("Flashcards" if kind == "flashcards" else "Quiz") + " - Tutor session 2026-10-02"
        assert rec["provenance"]["kind"] == "session-pack" and rec["provenance"]["session_id"] == SESSION
        assert rec["provenance"]["date"] == "2026-10-02" and rec["provenance"]["saved_at"] == "2026-10-02T12:00:00Z"
        assert [i["card_id"] for i in rec["items"]] == [i["card_id"] for i in sent]
        assert all(i["schedule"]["status"] == "new" and i["schedule"]["due"] for i in rec["items"])
        assert all("why" not in i for i in rec["items"])
    # A guide atom keeps its own card id, so the pack card shares that atom's schedule.
    guide_ids = {i["item_id"] for i in practice.scope_items(practice.guide(COURSE), "section:s-1-2", "flashcards")[0]}
    assert guide_ids & {i["item_id"] for i in sets["flashcards"]["items"]}
    # The removed card was not saved; the saved ones can be reviewed like any other card.
    assert pack["cards"][-1]["card_id"] not in {i["card_id"] for i in sets["flashcards"]["items"]}
    reviewed = practice.review(sets["quiz"]["items"][0]["card_id"], "good", now=NOW)
    assert reviewed["status"] == "reviewed"
    raw = practice.sets_path(COURSE).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r\n" not in raw
    # Saving the same pack again adds nothing, and the next build leaves those cards out.
    again = session_pack.save(COURSE, {"session_id": SESSION, "section_id": "s-1-2", "cards": kept_cards,
                                       "questions": pack["questions"]}, now=NOW)
    assert again["status"] == "nothing-new" and again["skipped"] == len(kept_cards) + len(pack["questions"])
    assert len(practice.list_sets(COURSE, now=NOW)["sets"]) == 2
    later = build()
    assert not {c["card_id"] for c in later["cards"]} & {c["card_id"] for c in kept_cards}


def test_save_dedupes_on_the_server_even_when_the_client_sends_a_duplicate(data):
    held = practice.save_set(COURSE, "section:s-1-2", "flashcards", now=NOW)["set"]["items"][0]
    dup = {"item_id": held["item_id"], "prompt": held["prompt"], "answer": held["answer"], "origin": "covered"}
    same_text = {"item_id": "session:0123456789abcdef", "prompt": "  " + held["prompt"].upper() + " ", "answer": "x", "origin": "covered"}
    new = {"item_id": "session:fedcba9876543210", "prompt": "A brand new card", "answer": "Yes.", "origin": "covered"}
    out = session_pack.save(COURSE, {"cards": [dup, same_text, new], "questions": []}, now=NOW)
    assert out["status"] == "saved" and out["skipped"] == 2 and out["scope"] == "course"
    assert [i["prompt"] for i in out["flashcards"]["items"]] == ["A brand new card"]


def call(method, target, payload=None, hub=None):
    parsed = urlsplit(target)
    parts = [unquote(x) for x in parsed.path.split("/") if x]
    if parts and parts[0] == "api":
        parts.pop(0)
    assert tutor_routes.handles(parts), target
    return tutor_routes.dispatch_tutor(hub or FakeHub(), method, parts, payload if payload is not None else {}, parsed.query)


def test_routes_build_and_save_with_strict_bodies(data):
    pack = call("POST", f"/api/courses/{COURSE}/practice/pack", body(section_title="1.2 Series"))
    assert pack["state"] == "ready" and pack["cards"]
    saved = call("POST", f"/api/courses/{COURSE}/practice/pack/save",
                 {"session_id": SESSION, "cards": pack["cards"], "questions": pack["questions"]})
    assert saved["status"] == "saved" and len(saved["sets"]) == 2
    assert len(call("GET", f"/api/courses/{COURSE}/practice")["sets"]) == 2
    bad_builds = [{"turns": SERIES_CHAT, "course_id": "german"}, {"turns": [{"role": "system", "text": "x"}]},
                  {"turns": [{"role": "user", "text": "x", "extra": 1}]}, {"turns": "hello"},
                  {"turns": [{"role": "user", "text": "x" * 8001}]},
                  {"turns": [{"role": "user", "text": "x" * 8000}] * 13},
                  {"session_id": "../etc", "turns": SERIES_CHAT}, {"section_id": "unit:u1", "turns": SERIES_CHAT},
                  {"slot": "bad slot", "turns": SERIES_CHAT}, {"section_title": 3, "turns": SERIES_CHAT}]
    for payload in bad_builds:
        with pytest.raises(ValueError):
            call("POST", f"/api/courses/{COURSE}/practice/pack", payload)
    item = {"item_id": "session:0000000000000000", "prompt": "Q", "answer": "A"}
    bad_saves = [{"cards": [], "questions": []}, {"cards": [item]}, {"cards": "x", "questions": []},
                 {"cards": [{**item, "item_id": "../x"}], "questions": []},
                 {"cards": [{**item, "path": "/etc"}], "questions": []},
                 {"cards": [{**item, "origin": "guide"}], "questions": []},
                 {"cards": [item] * 21, "questions": []},
                 {"cards": [item, item], "questions": []},
                 {"cards": [{**item, "prompt": ""}], "questions": []}]
    for payload in bad_saves:
        with pytest.raises(ValueError):
            call("POST", f"/api/courses/{COURSE}/practice/pack/save", payload)
    with pytest.raises(ValueError):
        call("POST", "/api/courses/nope/practice/pack", body())
    with pytest.raises(ValueError):
        call("POST", f"/api/courses/{COURSE}/practice/pack?x=1", body())
    for method, target in (("GET", f"/api/courses/{COURSE}/practice/pack"),
                           ("POST", f"/api/courses/{COURSE}/practice/pack/delete"),
                           ("GET", f"/api/courses/{COURSE}/practice/pack/save")):
        with pytest.raises(KeyError):
            call(method, target, {})


def test_the_pack_reads_the_protocol_but_never_writes_it(data):
    class Recording(FakeHub):
        def __getattr__(self, name):
            raise AssertionError(f"the pack must not call hub.{name}")
    hub = Recording([attempt(1, "section-1.1", session=SESSION, feedback="Check monotony.")])
    pack = build(hub=hub)
    assert pack["state"] == "ready"
    stored = json.dumps(pack)
    assert "Check monotony." in stored
