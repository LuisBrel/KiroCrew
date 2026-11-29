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


def test_section_audio_matches_the_published_lesson_and_recorded_script(published_german):
    from collections import Counter
    from hashlib import sha256

    data, engines = published_german
    catalog = json.loads((PROTOCOL / "knowledge/german-a1-b2/listening-studios.json").read_bytes())
    audio = ROOT / "ui/app/german-listening"
    recorded = json.loads((audio / "recordings.json").read_bytes())["recordings"]
    by_id = {studio["id"]: studio for studio in catalog["studios"]}
    assert set(recorded) == set(by_id)
    assert Counter(s["level"] for s in by_id.values()) == dict.fromkeys(("A1", "A2", "B1", "B2", "C1"), 2)
    for key, studio in by_id.items():
        assert sha256((audio / f"{key}.mp3").read_bytes()).hexdigest() == recorded[key]["sha256"]
        assert sha256(studio["transcript"].encode()).hexdigest() == recorded[key]["transcript_sha256"]
    for course, anchors in catalog["study_locations"].items():
        routed = []
        for section, keys in anchors.items():
            payload = render_bridge.study_section(course, section, root=PROTOCOL, data_root=data, engines=engines)
            assert [studio["id"] for studio in payload["listening_studios"]] == keys
            routed.extend(keys)
        assert sorted(routed) == sorted(key for key in by_id if course == "german" or by_id[key]["level"] == "C1")
    assert render_bridge._listening_studios("german", "unknown", PROTOCOL) == []
    assert render_bridge._listening_studios("spanish", "s-11-2", PROTOCOL) == []


def test_signed_study_recording_route_streams_only_the_selected_sections_audio(monkeypatch):
    import server
    monkeypatch.setattr(render_bridge, "protocol_root", lambda explicit=None: PROTOCOL)
    cid = "DE-LISTEN-A1-PLAN"
    url = "/api/courses/german/study/s-4-1/listening/" + cid
    assert not server.needs_hub(url.split("/")[2:])
    with server.dispatch(None, "GET", url, {}) as media:
        assert media.content_type == "audio/mpeg"
        assert media.name == cid + ".mp3"
        expected = (ROOT / "ui/app/german-listening" / media.name).read_bytes()
        assert media.size == len(expected)
        assert b"".join(media.chunks(start=2, end=7)) == expected[2:8]
    for other in (url.replace("german", "spanish"), url.replace("s-4-1", "s-5-1"), url + "0"):
        with pytest.raises(KeyError):
            server.dispatch(None, "GET", other, {})
