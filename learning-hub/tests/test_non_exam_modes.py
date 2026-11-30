"""Assessment mode contracts, IU context, and browser picker parity."""
from __future__ import annotations

import asyncio
import importlib
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import guidelines_store
import non_exam_engine
import study_timer
import tutor_engine
import tutor_modes


ASSESSMENTS = {
    "case_study": ("case-study", "Case study", "text_pages"),
    "portfolio": ("portfolio", "Portfolio", "phases"),
    "project_report": ("project-report", "Project report", "writing_style"),
    "research_essay": ("research-essay", "Research essay", "text_pages"),
    "oral_defense": ("oral-assignment", "Oral exam", "duration_minutes"),
}
GENERAL = {"academic-formatting", "citation-guidelines", "plagiarism-guidelines", "ai-usage-guidelines"}
ORAL = {"oral-project-report", "online-presentations"}

# Synthetic normalized rules exercise the shipped contract without claiming
# that these values came from an institution or an owner's private records.
FIXTURE_RULES = {
    "case-study": {"text_pages": {"min": 4, "max": 8}},
    "portfolio": {"phases": ["Conception", "Development", "Finalization"], "phase_order_required": True},
    "project-report": {"writing_style": "third-person"},
    "research-essay": {"text_pages": {"min": 6, "max": 12}},
    "oral-assignment": {"duration_minutes": 15},
    "oral-project-report": {"duration_minutes": 20},
    "online-presentations": {"submission_format": "pdf"},
    "academic-formatting": {"numbered_headings": True},
    "citation-guidelines": {"citation_style": "APA 7th"},
    "plagiarism-guidelines": {"attribute_paraphrases": True},
    "ai-usage-guidelines": {"disclosure_note": "Describe the assistance used."},
}


@pytest.fixture
def reviewed_guidelines(tmp_path, monkeypatch):
    root = tmp_path / "guidelines"
    monkeypatch.setattr(guidelines_store, "GUIDELINES_ROOT", root)
    now = datetime(2026, 11, 29, tzinfo=timezone.utc)
    clock = guidelines_store.check_staleness
    monkeypatch.setattr(guidelines_store, "check_staleness", lambda: clock(now=now))

    def install(selected_slug):
        ages = {selected_slug: 45, "citation-guidelines": 32, "plagiarism-guidelines": 7}
        rules = {}
        documents = {}
        for slug, fields in FIXTURE_RULES.items():
            assessment = slug in {value[0] for value in ASSESSMENTS.values()} | {"oral-project-report"}
            rules[slug] = {**fields}
            if assessment:
                rules[slug]["rubric"] = [{"criterion": "Structure", "weight_pct": 40},
                                         {"criterion": "Reasoning", "weight_pct": 60}]
            imported = guidelines_store.import_guideline_file(
                slug, f"{slug}.pdf", f"%PDF-1.4\nSynthetic fixture for {slug}\n%%EOF".encode(),
                f"https://example.invalid/guidelines/{slug}",
            )
            entry = guidelines_store.load_manifest()["documents"][slug]
            entry["verified_against_iu"] = slug in ages
            entry["fetched_at"] = (now - timedelta(days=ages.get(slug, 0))).isoformat()
            normalized = {**imported, "rules": rules[slug]}
            (root / entry["normalized_path"]).write_text(json.dumps(normalized), encoding="utf-8")
            documents[slug] = entry
        (root / "manifest.json").write_text(json.dumps({
            "staleness_policy": {"warn_after_days": 28, "expired_after_days": 42}, "documents": documents,
        }), encoding="utf-8")
        return rules

    return install


def test_assessment_contracts_and_action_modes():
    assert tutor_modes.ASSESSMENT_MODES == tuple(ASSESSMENTS)
    assert tutor_modes.ASSESSMENT_MODE_TO_SLUG == {mode: item[0] for mode, item in ASSESSMENTS.items()}
    assert tutor_modes.frame("default") == ""
    for mode in ASSESSMENTS:
        assert f'<tutor_mode name="{mode}">' in tutor_modes.frame(mode)
        assert tutor_modes.validate_action_item({"kind": "switch_mode", "params": {"mode": mode}})["params"] == {"mode": mode}
    assert "Conception, Development/Reflection, then Finalization" in tutor_modes.PORTFOLIO_CONTRACT
    assert "third-person" in tutor_modes.PROJECT_REPORT_CONTRACT


@pytest.mark.parametrize("mode", ASSESSMENTS)
def test_selected_mode_loads_reviewed_rules_without_assessment_keywords(mode, monkeypatch, reviewed_guidelines):
    slug, _, rule = ASSESSMENTS[mode]
    rules = reviewed_guidelines(slug)
    monkeypatch.setattr(non_exam_engine, "course_assessments", lambda _: [])
    context = tutor_engine.iu_guideline_context("math-analysis", "Where should I start?", mode=mode)
    assert context["active_assessment_mode"] == mode
    expected = GENERAL | {slug} | (ORAL if mode == "oral_defense" else set())
    assert context["rules"] == {key: rules[key] for key in expected}
    assert context["rules"][slug][rule]
    assert sum(item["weight_pct"] for item in context["rules"][slug]["rubric"]) == 100
    assert "APA 7th" in context["rules"]["citation-guidelines"]["citation_style"]
    assert "disclosure_note" in context["rules"]["ai-usage-guidelines"]
    assert {key: entry["staleness"] for key, entry in context["warnings"].items()} == {
        key: {slug: "stale_expired", "citation-guidelines": "stale_warn"}.get(key, "unverified_seed")
        for key in expected - {"plagiarism-guidelines"}
    }


def test_oral_context_identifies_mapped_format_and_warns_about_missing_rules(monkeypatch):
    monkeypatch.setattr(non_exam_engine, "course_assessments", lambda _: ["DLBDSMTP", "DLBDSOOFPP"])
    monkeypatch.setattr(guidelines_store, "check_staleness", lambda: {"oral-project-report": "fresh"})
    monkeypatch.setattr(guidelines_store, "get_guideline", lambda slug: {"rules": None})
    context = tutor_engine.iu_guideline_context("computer-vision", "Help me rehearse", mode="oral_defense")
    assert [row["module_code"] for row in context["non_exam_assessments"]] == ["DLBDSMTP"]
    assert context["rules"]["oral-project-report"] is None
    assert "myCampus" in context["warnings"]["oral-project-report"]["message"]
    assert tutor_engine.iu_guideline_context("computer-vision", "Help me rehearse", mode="default") is None


def test_gateway_frames_the_assessment_and_passes_iu_rules_to_the_turn(monkeypatch, tmp_path, reviewed_guidelines):
    rules = reviewed_guidelines("portfolio")
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "app-data")
    monkeypatch.setattr(non_exam_engine, "course_assessments", lambda _: [])
    monkeypatch.syspath_prepend(str(ROOT))
    gateway = importlib.import_module("backend.gateway_routes")
    coaching = importlib.import_module("backend.coaching_engine")
    monkeypatch.setattr(coaching, "read_coaching_settings", lambda: {"mode_switching": "auto"})
    brief = Mock(return_value={})
    monkeypatch.setattr(coaching, "build_course_brief", brief)
    course, key, session_id = "math-analysis", "slot-1", "session-1"
    verified = {"agent": "learning-hub--math-analysis"}
    selected = {"id": session_id, "slot_key": key, "agent": verified["agent"], "carry_context": False}
    hub = SimpleNamespace(resume=lambda _: {"progress": {"sessions": [selected]}})
    state = SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    transcript, prompts = [], []
    slot = SimpleNamespace(key=key, running=False, append=lambda *row: transcript.append(row))

    async def run_chat(state, slot, prompt):
        prompts.append(prompt)

    async def bounded_turn(turn, **kwargs):
        await turn

    for name, attributes in {
        "kiro_crew": {}, "kiro_crew.dashboard": {},
        "kiro_crew.dashboard.chat_runner": {"_run_chat": run_chat},
        "kiro_crew.dashboard.turn_dispatch": {"bounded_chat_turn": bounded_turn},
    }.items():
        module = ModuleType(name)
        module.__path__ = []
        module.__dict__.update(attributes)
        monkeypatch.setitem(sys.modules, name, module)

    monkeypatch.setattr(gateway, "_admit", AsyncMock(return_value=(course, verified)))
    monkeypatch.setattr(gateway, "load_hub", lambda: (hub, {"state_root": str(tmp_path)}))
    monkeypatch.setattr(gateway, "with_model_choice", lambda identity, _, config=None: identity)
    monkeypatch.setattr(gateway, "_slot", AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(gateway, "read_effort_choice", lambda _: None)
    monkeypatch.setattr(gateway, "inspect_host", lambda _: verified)
    monkeypatch.setattr(gateway, "check_slot", lambda *_: None)
    monkeypatch.setattr(gateway._tutor_context, "remember", lambda *_: None)

    message = "Where should I start?"
    request = SimpleNamespace(json=AsyncMock(return_value={"message": message, "slot_key": key, "mode": "portfolio"}))

    async def send():
        response = await gateway.send(request)
        assert response.status == 200, response.text
        await slot.task

    asyncio.run(send())
    assert transcript == [("user", message)]
    assert len(prompts) == 1
    assert '<tutor_mode name="portfolio">' in prompts[0]
    assert "<tutor_coaching>" not in prompts[0]
    brief.assert_not_called()
    scope = json.loads(prompts[0].split("<course_record>\n", 1)[1].split("\n</course_record>", 1)[0])
    assert scope["iu_guidelines"]["active_assessment_mode"] == "portfolio"
    assert scope["iu_guidelines"]["rules"] == {name: rules[name] for name in GENERAL | {"portfolio"}}
    assert scope["iu_guidelines"]["rules"]["portfolio"]["phase_order_required"] is True


def test_frontend_picker_glyphs_and_starters_match_the_contracts():
    program = """
import {TUTOR_MODE_ITEMS} from './ui/app/chat.mjs';
import {ICON_NAMES} from './ui/app/icons.mjs';
import {prompts} from './ui/app/views/tutor.mjs';
console.log(JSON.stringify(TUTOR_MODE_ITEMS.map(item => ({...item,
  glyph: ICON_NAMES.includes(item.icon), starters: prompts('Research', 'python', false, item.id)}))));
"""
    result = subprocess.run(["node", "--input-type=module", "-"], input=program,
                            cwd=ROOT, check=True, capture_output=True, text=True)
    items = json.loads(result.stdout)
    assert [item["id"] for item in items] == list(tutor_modes.MODES)
    assert all(item["glyph"] for item in items)
    assert items[0]["starters"][0][0] == "How to study this course"
    for item in (item for item in items if item["id"] in tutor_modes.ASSESSMENT_MODES):
        slug, label, _ = ASSESSMENTS[item["id"]]
        assert item["label"] == label
        assert item["assessmentSlugs"] == ([slug, "oral-project-report"] if item["id"] == "oral_defense" else [slug])
        assert item["starters"][0][0] == "Find an angle"
        assert "Roter Faden" in item["starters"][1][1]
        assert "10–20 minute" in item["starters"][2][1]
        assert "IU rubric" in item["starters"][3][1]
