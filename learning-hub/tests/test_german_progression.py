"""General German keeps its earlier lessons and opens its new C1 material."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "learning-protocol"
sys.path.insert(0, str(ROOT / "backend"))
import german_pace
import practice
import render_bridge
import service


@pytest.fixture(scope="module")
def published_german(tmp_path_factory):
    data = tmp_path_factory.mktemp("german-progressions")
    engines = render_bridge.load_engines(PROTOCOL)
    contracts = {
        "german": PROTOCOL / "input/german_a1_b2_researched/study_package.json",
        "german-c1": PROTOCOL / "knowledge/learning-hub/programs/german-c1/study_package.json",
    }
    for course, path in contracts.items():
        view = engines["learner_view"].learner_view(json.loads(path.read_text(encoding="utf-8")))
        out = data / "guides" / course / "learner_view.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(view, ensure_ascii=False), encoding="utf-8")
    return data, engines


def test_general_c1_keeps_prior_navigation_and_opens_a_verified_specialist_lesson(published_german, monkeypatch):
    data, engines = published_german
    monkeypatch.setattr(service.study_timer, "_app_data", lambda: data)
    kwargs = {"root": PROTOCOL, "data_root": data, "engines": engines}
    outline = service.course_outline("german", include_progress=False)
    assert outline["source"] == "published"
    assert [unit["id"] for unit in outline["units"] if unit.get("level") == "C1"] == [
        f"u{number}" for number in range(26, 32)
    ]
    before = render_bridge.study_section("german", "s-25-1", **kwargs)
    current = render_bridge.study_section("german", "s-26-1", **kwargs)
    assert before["next"]["id"] == current["section"]["id"] == "s-26-1"
    assert "specialist_companion" not in before["section"]
    assert current["prev"]["id"] == "s-25-1" and current["section"]["level"] == "C1"
    target = current["section"]["specialist_companion"]
    assert (target["course_id"], target["unit_id"], target["section_id"]) == ("german-c1", "u9", "s-9-3")
    specialist = render_bridge.study_section(target["course_id"], target["section_id"], **kwargs)
    assert specialist["section"]["title"] == target["title"]
    bad = {"specialist_companion": {**target, "unit_id": "u8"}}
    assert render_bridge._specialist_companion("german", bad, **kwargs) is None


def test_general_c1_practice_and_guide_coverage_are_separate_from_b2_estimate(published_german, monkeypatch):
    data, _ = published_german
    monkeypatch.setattr(service.study_timer, "_app_data", lambda: data)
    outline = service.course_outline("german", include_progress=False)
    deck = practice.guide("german", root=PROTOCOL)
    assert deck["state"] == "ready"
    unit = next(unit for unit in deck["units"] if unit["id"] == "u26")
    lesson = next(section for section in unit["sections"] if section["id"] == "s-26-1")
    assert lesson["topic_id"] == "section-26.1" and lesson["quiz"] and lesson["cards"]
    monkeypatch.setattr(practice, "guide", lambda course: deck)
    assert service.tutor_guide_location("german", "section-26.1", outline=outline) == {"unit": "u26", "section": "s-26-1"}
    card = german_pace.view(entries=[], prefs={}, now="2026-11-29T00:00:00Z")
    c1 = card["guide"]["levels"][-1]
    assert (c1["level"], c1["units"], c1["sections"]) == ("C1", 6, 11)
    assert c1["cumulative_teaching_units"] is None
    assert card["course_title"] == "German A1 to C1" and card["target_level"] == "B2"
