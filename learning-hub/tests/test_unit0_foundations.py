"""End-to-end tests for Mathematics: Analysis Unit 0 (Math Foundations)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import render_bridge
import service

EXPECTED_P0 = [
    "P0.1", "P0.2", "P0.3", "P0.4", "P0.5", "P0.5.division", "P0.5.mixed",
    "P0.6", "P0.7", "P0.8", "P0.9", "P0.10", "P0.11", "P0.12", "P0.13", "P0.14", "P0.15",
    "P0.16", "P0.17", "P0.18", "P0.19", "P0.20", "P0.21", "P0.22",
]


def test_unit0_rich_json_covers_all_24_topics():
    data = json.loads((ROOT / "setup" / "unit0-math-foundations.json").read_text(encoding="utf-8"))
    topics = {t["id"]: t for t in data["topics"]}
    assert list(topics) == EXPECTED_P0
    for tid, t in topics.items():
        assert len(t.get("intuitive_explanation", "")) > 40, tid
        assert len(t.get("how_to_guides", [])) >= 2, tid
        assert len(t["definitions"]) >= 2, tid
        assert len(t["formulas"]) >= 3, tid
        assert len(t["procedure"]) >= 4, tid
        assert len(t["worked_examples"]) >= 4, tid
        assert len(t["watch_out"]) >= 2, tid
        assert len(t["exercises"]) >= 5, tid
        assert len(t.get("recognition_signals", [])) >= 1, tid
        assert len(t.get("alternative_methods", [])) >= 1, tid
        assert len(t.get("notes", [])) >= 1, tid
        guide = t.get("exam_phrasing_guide") or {}
        for tier in ("easy", "medium", "hard"):
            assert isinstance(guide.get(tier), dict) and guide[tier].get("sample_phrasing"), f"{tid} missing {tier}"


def test_math_analysis_outline_has_unit0_and_units_1_to_5():
    outline = service.course_outline("math-analysis")
    assert outline["state"] == "ready"
    units = outline["units"]
    assert units[0]["id"] == "unit-0-foundations"
    assert units[0]["number"] == 0
    assert [s["id"] for s in units[0]["sections"]] == EXPECTED_P0
    assert units[1]["id"] == "u1"
    assert len(units) == 6


def test_all_24_unit0_sections_render_with_mathml_worked_and_recall():
    eng = render_bridge.load_engines()
    for tid in EXPECTED_P0:
        res = render_bridge.study_section("math-analysis", tid, engines=eng)
        assert res["state"] == "ready", tid
        html = res["html"]
        assert render_bridge.safe_fragment(html), tid
        assert "<math " in html, f"{tid} should render MathML"
        assert '<section class="defs">' in html, tid
        assert '<section class="grp role-formulas">' in html, tid
        assert '<section class="grp role-recognition">' in html, tid
        assert '<section class="grp role-alternatives">' in html, tid
        assert '<section class="grp role-notes">' in html, tid
        assert '<section class="grp role-exam-phrasing">' in html, tid
        assert '<section class="grp role-worked">' in html, tid
        assert '<section class="practice">' in html, tid


def test_foundation_worked_example_starts_steps(tmp_path, monkeypatch):
    import practice
    import study_timer
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    result = practice.start_steps("math-analysis", "P0.1")
    assert result["status"] == "ready"
    assert len(result["set"]["items"]) >= 2
    assert all(item["work"] for item in result["set"]["items"])
