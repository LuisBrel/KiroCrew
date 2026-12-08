"""The practice store: guide-built quiz/flashcard sets per course, unit or section, tutor sets, SM-2 cards.

Offline. The app data root is a temp dir; the study guide is the bundled
learning-protocol/input/math_analysis/study_package.json, read only.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LP = ROOT / "learning-protocol"
sys.path.insert(0, str(ROOT / "backend"))
import practice  # noqa: E402
import study_timer  # noqa: E402

COURSE = "math-analysis"
NOW = datetime(2026, 10, 2, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


def tree_hashes(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file()}


def test_guide_builds_quiz_and_flashcards_per_unit_and_section_from_learner_view_atoms(data):
    index = practice.guide(COURSE)
    assert index["state"] == "ready" and index["learner_view"] is True
    module = practice.learner_view_module(LP)
    contract = json.loads((LP / "input/math_analysis/study_package.json").read_text(encoding="utf-8"))
    atoms = set(module.atoms(module.learner_view(contract)))
    counts = {}
    for scope in ("course", "unit:u1", "section:s-1-1"):
        for kind in practice.KINDS:
            items, meta = practice.scope_items(index, scope, kind)
            counts[(scope, kind)] = len(items)
            assert items and meta["title"]
            for item in items:
                assert item["item_id"] in atoms or (scope == "course" and item["item_id"].startswith("/unit-0-foundations/")), item["item_id"]
                assert item["prompt"].strip() and item["answer"].strip()
    assert counts[("section:s-1-1", "quiz")] == 3 and counts[("unit:u1", "quiz")] == 12
    assert counts[("section:s-1-1", "flashcards")] >= counts[("section:s-1-1", "quiz")]
    assert counts[("course", "quiz")] > counts[("unit:u1", "quiz")] > counts[("section:s-1-1", "quiz")]
    section_items = practice.scope_items(index, "section:s-1-1", "quiz")[0]
    assert {i["origin"] for i in section_items} == {"recall"}
    assert {i["topic_id"] for i in section_items} == {"section-1.1"}
    unit_quiz = practice.scope_items(index, "unit:u1", "quiz")[0]
    assert any(i["origin"] == "self-test" and i["topic_id"] == "unit-1" for i in unit_quiz)
    assert practice.scope_for_topic(index, "section-1.1") == "section:s-1-1"
    assert practice.scope_for_topic(index, "unit-1") == "unit:u1"


def test_installed_practice_uses_published_learner_view_without_the_input_contract(data, monkeypatch):
    path = data / "guides" / COURSE / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({
        "units": [{
            "id": "u1", "number": "1", "title": "Installed unit",
            "blocks": [],
            "sections": [{
                "id": "s-1-1", "number": "1.1", "title": "Published section",
                "blocks": [
                    {"kind": "qa", "data": {
                        "question": {"atom": "/units/0/sections/0/recall_questions/0/question",
                                     "text": "What is published?"},
                        "answer": [{"atom": "/units/0/sections/0/recall_questions/0/answer",
                                    "text": "The learner view."}],
                        "hint": [], "choices": [], "correct": None,
                        "tags": [{"atom": "/units/0/sections/0/recall_questions/0/type",
                                  "text": "recall"}],
                    }},
                    {"kind": "deflist", "data": {"items": [{"kind": "def", "data": {
                        "term": {"atom": "/units/0/sections/0/definitions/0/term", "text": "View"},
                        "definition": {"atom": "/units/0/sections/0/definitions/0/definition",
                                       "text": "Published JSON data."},
                    }}]}},
                ],
            }],
            "end": [{"kind": "practice", "data": {"children": [{"kind": "qa", "data": {
                "question": {"atom": "/units/0/unit_self_test/0/question",
                             "text": "What proves installed practice?"},
                "answer": [{"atom": "/units/0/unit_self_test/0/answer",
                            "text": "This published self-test."}],
                "hint": [], "choices": [], "correct": None,
                "tags": [{"atom": "/units/0/unit_self_test/0/type", "text": "self-test"}],
            }}]}}],
        }],
        "glossary": [{"kind": "gloss", "data": {
            "term": {"atom": "/glossary/0/term", "text": "Published"},
            "definition": {"atom": "/glossary/0/definition", "text": "Already installed."},
            "unit": {"atom": "/glossary/0/unit", "text": "1"},
        }}],
        "front": [], "back": [], "appendix": [],
    }), encoding="utf-8")

    monkeypatch.setattr(practice, "package_path",
                        lambda *args, **kwargs: pytest.fail("installed Practice must not read study_package.json"))
    index = practice.guide(COURSE)
    assert index["state"] == "ready" and index["source"] == "published" and index["learner_view"] is True
    section_quiz = practice.scope_items(index, "section:s-1-1", "quiz")[0]
    assert [item["prompt"] for item in section_quiz] == ["What is published?"]
    assert section_quiz[0]["topic_id"] == "section-1.1"
    section_cards = practice.scope_items(index, "section:s-1-1", "flashcards")[0]
    assert {item["prompt"] for item in section_cards} == {"View", "What is published?"}
    unit_quiz = practice.scope_items(index, "unit:u1", "quiz")[0]
    assert any(item["origin"] == "self-test" for item in unit_quiz)
    unit_cards = practice.scope_items(index, "unit:u1", "flashcards")[0]
    assert any(item["prompt"] == "Published" for item in unit_cards)
    assert practice.scope_for_topic(index, "section-1.1") == "section:s-1-1"
    saved = practice.save_set(COURSE, "section:s-1-1", "quiz", now=NOW)
    assert saved["status"] == "saved" and saved["set"]["count"] == 1
    foundations = index["units"][0]
    assert foundations["id"] == "unit-0-foundations" and len(foundations["sections"]) == 24
    for topic_id in ("P0.5.division", "P0.22"):
        scope = f"section:{topic_id}"
        assert practice.scope_for_topic(index, topic_id) == scope
        for kind in practice.KINDS:
            foundation_set = practice.save_set(COURSE, scope, kind, now=NOW)["set"]
            assert foundation_set["count"] >= 2
            assert {item["topic_id"] for item in foundation_set["items"]} == {topic_id}


def test_an_explicit_protocol_root_takes_precedence_over_a_published_view(data, monkeypatch):
    path = data / "guides" / COURSE / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": []}), encoding="utf-8")
    contract = {"units": [{"number": "1", "title": "Explicit", "sections": [{
        "number": "1.1", "title": "Explicit root",
        "practice_problems": [{"question": "From the explicit root?", "answer": "Yes."}],
    }]}]}
    monkeypatch.setattr(practice, "_load_contract",
                        lambda *args, **kwargs: (contract, "explicit-root", ("contract", 1)))
    monkeypatch.setattr(practice, "learner_view_module", lambda root: None)
    index = practice.guide(COURSE, root=data / "explicit-protocol")
    assert index["source"] == "explicit-root" and index["learner_view"] is False
    assert practice.scope_items(index, "section:s-1-1", "quiz")[0][0]["prompt"] == "From the explicit root?"


def test_installed_contract_fallback_preserves_an_explicit_source_contract(data, tmp_path):
    root = tmp_path / "protocol"
    catalog = root / "knowledge/learning-hub/catalog.json"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(json.dumps({"courses": [{"id": COURSE, "source_folder": "input/math"}]}), encoding="utf-8")
    stored = data / "course-contracts" / COURSE / "study_package.json"
    stored.parent.mkdir(parents=True)
    stored.write_text("{}", encoding="utf-8")
    assert practice.package_path(COURSE, root) == stored
    assert practice.package_path("python", root) is None

    authored = root / "input/math/study_package.json"
    authored.parent.mkdir(parents=True)
    authored.write_text("{}", encoding="utf-8")
    assert practice.package_path(COURSE, root) == authored


def test_without_the_learner_view_the_same_atoms_are_built_from_the_package(data, monkeypatch):
    with_view = practice.guide(COURSE)
    monkeypatch.setattr(practice, "learner_view_module", lambda root: None)
    without = practice.guide(COURSE)
    assert without["state"] == "ready" and without["learner_view"] is False
    for scope in ("unit:u2", "section:s-3-2"):
        for kind in practice.KINDS:
            a = [i["item_id"] for i in practice.scope_items(with_view, scope, kind)[0]]
            b = [i["item_id"] for i in practice.scope_items(without, scope, kind)[0]]
            assert a == b and a


def test_guide_sets_are_deterministic_idempotent_and_stored_only_in_app_data(data):
    before = tree_hashes(LP / "input/math_analysis")
    first = practice.save_set(COURSE, "unit:u1", "quiz", now=NOW)
    assert first["status"] == "saved" and first["set"]["count"] == 12 and first["set"]["source"] == "guide"
    stored = practice.sets_path(COURSE).read_bytes()
    again = practice.save_set(COURSE, "unit:u1", "quiz", now=NOW + timedelta(hours=1))
    assert again["status"] == "already-saved" and again["set"]["set_id"] == first["set"]["set_id"]
    assert practice.sets_path(COURSE).read_bytes() == stored
    assert not stored.startswith(b"\xef\xbb\xbf") and b"\r\n" not in stored
    flash = practice.save_set(COURSE, "section:s-1-1", "flashcards", now=NOW)["set"]
    assert flash["count"] >= 2
    listing = practice.list_sets(COURSE, now=NOW)
    assert {s["set_id"] for s in listing["sets"]} == {first["set"]["set_id"], flash["set_id"]}
    assert all(i["schedule"]["status"] == "new" and i["schedule"]["due"] for s in listing["sets"] for i in s["items"])
    assert listing["guide"]["state"] == "ready"
    outline = listing["guide"]["outline"]
    u1 = next(u for u in outline if u["id"] == "u1")
    assert u1["scope"] == "unit:u1" and u1["quiz"] == 12
    assert u1["sections"][0] == {"id": "s-1-1", "number": "1.1", "title": "Sequences: Convergence and Monotony",
                                         "scope": "section:s-1-1", "quiz": 3,
                                         "flashcards": u1["sections"][0]["flashcards"]}
    assert {a["kind"]: a["count"] for a in practice.list_sets(COURSE, "unit:u1")["available"]}["quiz"] == 12
    assert tree_hashes(LP / "input/math_analysis") == before
    assert sorted(p.relative_to(data).as_posix() for p in data.rglob("*") if p.is_file()) == \
        ["tutor/sets/math-analysis.json", "tutor/sets/math-analysis.lock"]


@pytest.mark.parametrize("scope", ["unit", "unit:1", "section:../x", "course:all", "", None, 5])
def test_bad_scopes_are_refused(data, scope):
    with pytest.raises(ValueError):
        practice.save_set(COURSE, scope, "quiz")


def test_unknown_unit_or_section_and_bad_kind_or_source_are_refused(data):
    for args in ((COURSE, "unit:u99", "quiz"), (COURSE, "section:s-9-9", "flashcards"),
                 (COURSE, "unit:u1", "essay"), ("not-a-course", "unit:u1", "quiz")):
        with pytest.raises(ValueError):
            practice.save_set(*args)
    with pytest.raises(ValueError):
        practice.save_set(COURSE, "unit:u1", "quiz", source="model")
    with pytest.raises(ValueError):
        practice.save_set(COURSE, "unit:u1", "quiz", items=[{"prompt": "x", "answer": "y"}], source="guide")


def test_tutor_sets_are_validated_and_inherit_the_scope_topic(data):
    items = [{"prompt": "State the ratio test.", "answer": "If lim |a_(n+1)/a_n| < 1 the series converges.",
              "hint": "Compare consecutive terms."},
             {"prompt": "Which converges?", "answer": "sum 1/n^2", "choices": ["sum 1/n", "sum 1/n^2"], "correct": 1,
              "item_id": "tutor:q2", "artifact_id": "artifact-7"}]
    saved = practice.save_set(COURSE, "section:s-1-2", "quiz", items, "tutor", title="Ratio test drill", now=NOW)["set"]
    assert saved["source"] == "tutor" and saved["title"] == "Ratio test drill" and saved["count"] == 2
    assert {i["topic_id"] for i in saved["items"]} == {"section-1.2"}
    assert saved["items"][1]["artifact_id"] == "artifact-7" and saved["items"][1]["correct"] == 1
    assert saved["items"][0]["card_id"] == practice.card_id_for(COURSE, saved["items"][0]["item_id"])
    for bad in ([], [{"prompt": "x"}], [{"prompt": "x", "answer": "y", "course_id": "german"}],
                [{"prompt": "x", "answer": "y", "item_id": "../etc"}],
                [{"prompt": "x", "answer": "y", "choices": ["a", "b"], "correct": 2}],
                [{"prompt": "x", "answer": "y", "item_id": "a"}, {"prompt": "z", "answer": "w", "item_id": "a"}],
                [{"prompt": "x" * (practice.MAX_PROMPT + 1), "answer": "y"}], "not a list"):
        with pytest.raises(ValueError):
            practice.save_set(COURSE, "unit:u1", "quiz", bad, "tutor")


def test_sm2_intervals_advance_and_a_lapse_resets_them():
    state, intervals = None, []
    moment = NOW
    for grade in (4, 4, 4, 5):
        state = practice.sm2(state, grade, moment)
        intervals.append(state["interval_days"])
        moment = moment + timedelta(days=state["interval_days"])
    assert intervals[:2] == [1, 3] and intervals[2] == round(3 * 2.5) and intervals[3] > intervals[2]
    assert state["repetitions"] == 4 and state["lapses"] == 0 and state["ease"] == 2.6
    lapsed = practice.sm2(state, 1, moment)
    assert (lapsed["repetitions"], lapsed["interval_days"], lapsed["lapses"]) == (0, 1, 1)
    assert lapsed["ease"] < state["ease"] and lapsed["reviews"] == 5
    assert lapsed["due_at"] == practice.iso(moment + timedelta(days=1))
    floor = None
    for _ in range(10):
        floor = practice.sm2(floor, 0, moment)
    assert floor["ease"] == 1.3 and floor["lapses"] == 10
    relearn = practice.sm2(lapsed, 4, moment)
    assert relearn["interval_days"] == 1 and relearn["repetitions"] == 1


def test_review_appends_events_and_quiz_and_flashcard_of_one_atom_share_a_card(data):
    quiz = practice.save_set(COURSE, "section:s-1-1", "quiz", now=NOW)["set"]
    flash = practice.save_set(COURSE, "section:s-1-1", "flashcards", now=NOW)["set"]
    card = quiz["items"][0]["card_id"]
    assert card in {i["card_id"] for i in flash["items"]}
    moment, seen = NOW, []
    for grade in ("good", "good", "good"):
        result = practice.review(card, grade, now=moment)
        seen.append(result["schedule"]["interval_days"])
        moment = moment + timedelta(days=result["schedule"]["interval_days"])
    assert seen == [1, 3, 8]
    lapse = practice.review(card, "again", now=moment)
    assert lapse["result"] == "fail" and lapse["schedule"]["interval_days"] == 1 and lapse["schedule"]["lapses"] == 1
    lines = practice.cards_path().read_text(encoding="utf-8").splitlines()
    assert len(lines) == 4 and all(json.loads(x)["card_id"] == card for x in lines)
    event = json.loads(lines[-1])
    assert event["item_id"] == quiz["items"][0]["item_id"] and event["topic_id"] == "section-1.1"
    assert event["set_id"] == quiz["set_id"] and event["kind"] == "quiz"
    listed = practice.list_sets(COURSE, "section:s-1-1", now=moment + timedelta(days=2))
    schedules = {i["card_id"]: i["schedule"] for s in listed["sets"] for i in s["items"]}
    assert schedules[card]["due"] is True and schedules[card]["lapses"] == 1 and schedules[card]["reviews"] == 4
    summary = practice.topic_summary(COURSE, now=moment + timedelta(days=2))
    assert summary["section-1.1"]["reviews"] == 4 and summary["section-1.1"]["lapses"] == 1
    assert summary["section-1.1"]["due_cards"] == [card]
    assert practice.topic_summary(COURSE, now=moment, kind="flashcards") == {}


def test_review_refuses_unknown_cards_and_bad_grades(data):
    card = practice.save_set(COURSE, "section:s-1-1", "quiz", now=NOW)["set"]["items"][0]["card_id"]
    with pytest.raises(KeyError):
        practice.review("c-" + "0" * 20, 4)
    for grade in (6, -1, True, 2.5, "maybe", None):
        with pytest.raises(ValueError):
            practice.review(card, grade)
    for bad in ("c-xyz", "../c", 7):
        with pytest.raises(ValueError):
            practice.review(bad, 4)
    assert not practice.cards_path().exists()


def test_a_course_without_a_study_package_degrades_but_tutor_sets_still_work(data, monkeypatch):
    monkeypatch.setattr(practice, "package_path", lambda *a: None)
    monkeypatch.setattr(practice, "_foundation_practice", lambda *a, **k: None)
    listing = practice.list_sets("communication-business")
    assert listing["guide"]["state"] == "not-available" and listing["available"] == [] and listing["sets"] == []
    with pytest.raises(ValueError):
        practice.save_set("communication-business", "course", "flashcards")
    saved = practice.save_set("communication-business", "course", "flashcards",
                              [{"prompt": "Stakeholder", "answer": "Anyone affected by a decision."}], "tutor")
    assert saved["status"] == "saved" and "topic_id" not in saved["set"]["items"][0]


def test_vocabulary_glossary_and_choices_from_an_inline_package(data):
    package = {"units": [{"number": "1", "title": "Begruessen", "sections": [{
        "number": "1.1", "title": "Hallo", "vocabulary": [
            {"term": "Hallo", "meaning": "hello", "example": "Hallo, ich bin Tom."},
            {"term": "Tschuess", "meaning": "bye"}],
        "practice_problems": [{"question": "Pick the greeting.", "options": ["Hallo", "Tisch"], "correct": 0,
                               "answer": "Hallo"}]}]}],
        "glossary": [{"term": "Anrede", "definition": "form of address", "unit": "1"}, ["Du", "informal you"]]}
    index = practice.guide("german", package=package)
    cards = practice.scope_items(index, "unit:u1", "flashcards")[0]
    assert [c["prompt"] for c in cards] == ["Hallo", "Tschuess", "Anrede"]
    assert cards[0]["answer"] == "hello\ne.g. Hallo, ich bin Tom." and cards[0]["item_id"] == "/units/0/sections/0/vocabulary/0/term"
    assert [c["prompt"] for c in practice.scope_items(index, "course", "flashcards")[0]][-1] == "Du"
    quiz = practice.scope_items(index, "section:s-1-1", "quiz")[0]
    assert quiz[0]["choices"] == ["Hallo", "Tisch"] and quiz[0]["correct"] == 0 and quiz[0]["origin"] == "practice"


def test_starter_packages_contain_no_internal_spec_strings():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "learning-protocol" / "knowledge" / "learning-hub" / "programs"
    banned = ("R22", "priority-rule.md", "clause C", "contract field")
    for cid in ("interdisciplinary-knowledge", "communication-business"):
        raw = (root / cid / "study_package.json").read_text(encoding="utf-8")
        for tok in banned:
            assert tok not in raw, f"{tok} leaked in {cid}/study_package.json"
        data = json.loads(raw)
        assert sum(len(s.get("recall_questions") or []) for u in data["units"] for s in u["sections"]) == 32


def test_stale_starter_published_guide_falls_back_to_bundled_package(data, monkeypatch):
    import json
    import render_bridge as rb
    import study_timer
    monkeypatch.setattr(study_timer, "_app_data", lambda: data)
    stale_dir = data / "guides" / "communication-business"
    stale_dir.mkdir(parents=True)
    stale_view = {"units": [{"id": "u1", "number": "1", "title": "Comm", "sections": [
        {"id": "s-1-1", "number": "1.1", "title": "Clear writing", "blocks": [{"kind": "focus", "text": "Old"}]}
    ]}]}
    unit0 = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    foundation = practice.learner_view_module(LP).learner_view({"unit0": unit0})["units"][0]
    stale_view["units"].insert(0, foundation)
    (stale_dir / "learner_view.json").write_text(json.dumps(stale_view), encoding="utf-8")
    listing = practice.list_sets("communication-business")
    u1 = next(u for u in listing["guide"]["outline"] if u["id"] == "u1")
    assert u1["quiz"] == 32
    view, src = rb.guide_view("communication-business", data_root=data)
    assert src == "contract" and view is not None
    assert any(b.get("kind") == "practice" for b in view["units"][0]["sections"][0]["blocks"])


def test_guide_cache_separates_explicit_package_from_default(data, monkeypatch, tmp_path):
    path = tmp_path / "study_package.json"
    path.write_text(json.dumps({"units": [{"number": "1", "title": "One", "sections": []}]}))
    monkeypatch.setattr(practice, "package_path", lambda *a, **k: path)
    monkeypatch.setattr(practice, "published_guide", lambda *a: None)
    for explicit_first in (True, False):
        practice._GUIDES.clear()
        def explicit():
            return practice.guide("python", package=path)
        def default():
            return practice.guide("python")
        first, second = (explicit, default) if explicit_first else (default, explicit)
        first(); second()
        assert all(u["id"] != "unit-0-foundations" for u in explicit()["units"])
        assert default()["units"][0]["id"] == "unit-0-foundations"
    practice._GUIDES.clear()


def test_explicit_foundation_only_package_includes_practice(data):
    unit0 = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    index = practice.guide(COURSE, package={"unit0": unit0})
    assert index["state"] == "ready"
    assert [u["id"] for u in index["units"]] == ["unit-0-foundations"]
    assert practice.scope_items(index, "section:P0.1", "quiz")[0]
    assert practice.scope_items(index, "section:P0.1", "flashcards")[0]


def test_published_inline_foundations_preserve_practice_banks(data):
    contract = json.loads((LP / "input/math_analysis/study_package.json").read_text(encoding="utf-8"))
    contract["unit0"] = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    before = practice.save_set(COURSE, "section:P0.1", "quiz", now=NOW)["set"]
    card = before["items"][0]
    reviewed = practice.review(card["card_id"], "good", now=NOW)["schedule"]
    view = practice.learner_view_module(LP).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    after = practice.save_set(COURSE, "section:P0.1", "quiz", now=NOW)["set"]
    published_card = next(item for item in after["items"] if item["item_id"] == card["item_id"])
    assert published_card["card_id"] == card["card_id"]
    listed = practice.list_sets(COURSE, "section:P0.1", now=NOW)
    schedule = next(item["schedule"] for saved in listed["sets"] if saved["set_id"] == after["set_id"]
                    for item in saved["items"] if item["card_id"] == card["card_id"])
    assert schedule == reviewed and schedule["reviews"] == 1
    unit = next(u for u in practice.guide(COURSE)["units"] if u["id"] == "unit-0-foundations")
    assert {f"P0.{i}" for i in range(1, 23)} <= {s["id"] for s in unit["sections"]}
    assert sum(len(s["quiz"]) for s in unit["sections"]) == 162
    assert sum(len(s["cards"]) for s in unit["sections"]) == 74
    for section in unit["sections"]:
        assert section["topic_id"] == section["id"]
        assert all(item["topic_id"] == section["id"] for item in section["quiz"] + section["cards"])


def test_published_custom_foundation_exercises_are_not_replaced(data):
    contract = json.loads((LP / "input/math_analysis/study_package.json").read_text(encoding="utf-8"))
    contract["unit0"] = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    contract["unit0"]["topics"][0]["exercises"] = [{"question": "Custom foundation question?", "answer": "Custom answer"}]
    view = practice.learner_view_module(LP).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    unit = practice.published_guide(COURSE)["units"][0]
    section = unit["sections"][0]
    assert [item["prompt"] for item in section["quiz"]] == ["Custom foundation question?"]
    assert all(item["topic_id"] == section["id"] for item in section["quiz"] + section["cards"])


def test_published_guide_tolerates_null_sections_and_non_string_ids(data):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [{"id": "u1", "sections": None},
                                                {"id": "u2", "sections": [{"id": ["x"]}]}]}), encoding="utf-8")
    index = practice.published_guide(COURSE)
    assert [unit["sections"] for unit in index["units"] if unit["id"] in {"u1", "u2"}] == [[], []]


def test_published_guide_retries_when_replaced_during_read(data, monkeypatch):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    old = {"units": [{"id": "u1", "number": "1", "title": "Old", "sections": []}]}
    new = {"units": [{"id": "u1", "number": "1", "title": "New publication", "sections": []}]}
    path.write_text(json.dumps(old), encoding="utf-8")
    original = type(path).read_text
    calls = []

    def replace_during_read(self, *args, **kwargs):
        text = original(self, *args, **kwargs)
        if self == path and not calls:
            calls.append(1)
            path.write_text(json.dumps(new), encoding="utf-8")
        return text

    monkeypatch.setattr(type(path), "read_text", replace_during_read)
    assert next(u for u in practice.published_guide(COURSE)["units"] if u["id"] == "u1")["title"] == "New publication"
    assert next(u for u in practice.published_guide(COURSE)["units"] if u["id"] == "u1")["title"] == "New publication"


def test_canonical_syllabus_does_not_rewrite_authored_foundation_id():
    view = {"units": [
        {"id": "unit-0-foundations", "sections": [{"id": "s-u1-1", "title": "Authored"}]},
        {"id": "u1", "sections": [{"id": "s-1-1", "number": "1.1"}]},
    ]}
    assert practice.normalize_published_view(view, COURSE)["units"][0]["sections"][0]["id"] == "s-u1-1"


def test_custom_foundation_without_assessments_stays_empty(data):
    contract = {"unit0": {"topics": [{"id": "P0.1", "title": "Custom intro"}]},
                "units": [{"number": "1", "sections": [{"number": "1.1", "title": "Lesson"}]}]}
    view = practice.learner_view_module(LP).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    section = practice.published_guide(COURSE)["units"][0]["sections"][0]
    assert section["id"] == "P0.1" and section["title"] == "Custom intro"
    assert section["quiz"] == [] and section["cards"] == []


def test_reordered_legacy_foundations_keep_distinct_ids_and_cards(data):
    contract = json.loads((LP / "input/math_analysis/study_package.json").read_text(encoding="utf-8"))
    unit0 = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    topics = unit0["topics"]
    topics.insert(0, topics.pop(next(i for i, topic in enumerate(topics) if topic["id"] == "P0.22")))
    contract["unit0"] = unit0
    view = practice.learner_view_module(LP).learner_view(contract)
    foundation = view["units"][0]
    for i, section in enumerate(foundation["sections"]):
        section["id"] = f"s-u1-{i + 1}"
        section.pop("id_origin", None)  # Simulate a publication made before identity markers.
    for ui, unit in enumerate(view["units"][1:]):
        for si, section in enumerate(unit["sections"]):
            section["id"] = f"s-u{ui + 2}-{si + 1}"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    sections = practice.published_guide(COURSE)["units"][0]["sections"]
    assert sections[0]["id"] == "P0.22"
    first = next(s for s in sections if s["id"] == "P0.1")
    a = {practice.card_id_for(COURSE, item["item_id"]) for item in sections[0]["quiz"] + sections[0]["cards"]}
    b = {practice.card_id_for(COURSE, item["item_id"]) for item in first["quiz"] + first["cards"]}
    assert a and b and a.isdisjoint(b)


def test_legacy_unknown_foundation_title_does_not_use_position():
    view = {"units": [{"id": "unit-0-foundations", "sections": [
        {"id": "s-u1-1", "title": "Unknown topic", "ptr": "/unit0/topics/0"}]},
        {"id": "u2", "sections": [{"id": "s-u2-1"}]}]}
    assert practice.normalize_published_view(view, COURSE)["units"][0]["sections"][0]["id"] == practice.learner_view_module(LP).foundation_section_id({"title": "Unknown topic"})


def test_numbered_foundation_does_not_make_starter_publication_usable():
    view = {"units": [{"id": "u1", "number": "0", "sections": [{"blocks": [{"kind": "practice"}]}]},
                      {"id": "u2", "number": "1", "sections": []}]}
    assert not practice.is_usable_published_view("communication-business", view)
    view["units"][1]["sections"] = [{"blocks": [{"kind": "practice"}]}]
    assert practice.is_usable_published_view("communication-business", view)


def test_authored_positional_looking_foundation_id_is_retained():
    module = practice.learner_view_module(LP)
    view = module.learner_view({"unit0": {"topics": [{"id": "s-u0-1", "title": "Authored"}]}})
    assert practice.normalize_published_view(view, COURSE)["units"][0]["sections"][0]["id"] == "s-u0-1"
