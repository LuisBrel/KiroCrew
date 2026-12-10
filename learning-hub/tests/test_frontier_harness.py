"""Frontier Learning Harness tests:
- All 18 native toolbar/coaching/practice ``lh-action`` kinds & fail-closed validation
- All 13 ``lh-sim`` simulator validators (including C3 MRO cycle/conflict rejection, bounds, XSS/URL, bool-as-int)
- 11-course parity across ``coaching_engine``, ``agents/*.json`` (zero cross-course leaks), ``conductor``, and ``SKILL.md``
- Policy x Mode matrix, 7 explanation styles parity, & anti-meta-narration ``DEBATE_CONTRACT``
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import coaching_engine  # noqa: E402
import render_bridge  # noqa: E402
import render_sims  # noqa: E402
import tutor_modes  # noqa: E402


VALID_ACTIONS = [
    {"kind": "open_section", "label": "Open unit 1", "params": {"unit_id": "u1", "section_id": "s-u1-1"}},
    {"kind": "open_tab", "label": "Go to Practice", "params": {"tab": "practice"}},
    {"kind": "start_timer", "label": "Start 25m focus", "params": {"minutes": 25}},
    {"kind": "review_flashcards", "label": "Due flashcards", "params": {"scope": "unit:u1"}},
    {"kind": "open_worksheet", "label": "Open scratchpad", "params": {"language": "scratchpad", "seed_text": "Gestern habe ich..."}},
    {"kind": "copy_gemini_prompt", "label": "Copy voice prompt", "params": {"section_id": "s-u1-1"}},
    {"kind": "open_voice_import", "label": "Import voice notes", "params": {}},
    {"kind": "switch_mode", "label": "Switch to Coach", "params": {"mode": "coach"}},
    {"kind": "draft_reminders_preview", "label": "Preview reminders", "params": {"cadence": "daily", "minutes": 20}},
    {"kind": "start_quiz", "label": "Quiz me", "params": {"scope": "section:s-u1-1", "count": 5}},
    {"kind": "start_tense_contrast", "label": "Tense contrast", "params": {"section_id": "s-11-3", "response_type": "recognition"}},
    {"kind": "open_guided_study", "label": "Guided study", "params": {"section_id": "s-u1-1", "phase": "warm_up"}},
    {"kind": "run_worked_solution", "label": "Worked solution", "params": {"topic": "Convergence", "section_id": "s-u1-1"}},
    {"kind": "run_exam_exercise", "label": "Exam exercise", "params": {"topic": "Monotony", "section_id": "s-u1-1"}},
    {"kind": "start_trivia", "label": "Quick trivia", "params": {"section_id": "s-u1-1", "count": 5}},
    {"kind": "start_mixed_practice", "label": "Mixed practice", "params": {"section_id": "s-u1-1", "count": 6}},
    {"kind": "start_mock_exam", "label": "Mock exam", "params": {"unit_id": "u1", "timed": True}},
    {"kind": "start_exam_steps", "label": "Exam-sheet steps", "params": {"section_id": "s-u1-1"}},
    {"kind": "open_project_studio", "label": "Open Project Studio", "params": {"project_id": "py-eval-pipeline"}},
    {"kind": "show_weak_areas", "label": "View weak areas", "params": {"scope": "course"}},
    {"kind": "open_end_session", "label": "End session", "params": {}},
]


def test_all_action_kinds_registered_and_valid():
    assert {a["kind"] for a in VALID_ACTIONS} == set(tutor_modes.ACTION_KINDS)
    assert set(tutor_modes.WORKSHEET_LANGUAGES) == {"python", "sql", "scratchpad"}
    for item in VALID_ACTIONS:
        cleaned = tutor_modes.validate_action_item(item)
        assert cleaned is not None, f"Failed valid action: {item}"
        assert cleaned["kind"] == item["kind"]

    for i in range(0, len(VALID_ACTIONS), 4):
        batch = VALID_ACTIONS[i : i + 4]
        parsed = render_bridge.parse_actions(json.dumps(batch))
        assert len(parsed) == len(batch)


@pytest.mark.parametrize(
    "bad_item",
    [
        {"kind": "unknown_kind", "label": "Nope", "params": {}},
        {"kind": "open_section", "label": "Bad https://evil.example", "params": {"section_id": "u1"}},
        {"kind": "open_section", "label": "Missing id", "params": {}},
        {"kind": "open_section", "label": "Bad id", "params": {"section_id": "../etc/passwd"}},
        {"kind": "open_tab", "label": "Bad tab", "params": {"tab": "admin"}},
        {"kind": "open_worksheet", "label": "Bad lang", "params": {"language": "bash"}},
        {"kind": "open_worksheet", "label": "XSS seed", "params": {"language": "scratchpad", "seed_text": "<script>alert(1)</script>"}},
        {"kind": "open_worksheet", "label": "URL seed", "params": {"language": "scratchpad", "seed_text": "Visit https://evil.test"}},
        {"kind": "switch_mode", "label": "Bad mode", "params": {"mode": "godmode"}},
        {"kind": "start_timer", "label": "Zero min", "params": {"minutes": 0}},
        {"kind": "start_timer", "label": "Bool min", "params": {"minutes": True}},
        {"kind": "draft_reminders_preview", "label": "Bool min", "params": {"minutes": True}},
        {"kind": "draft_reminders_preview", "label": "URL cadence", "params": {"cadence": "https://evil.test"}},
        {"kind": "start_quiz", "label": "Bool count", "params": {"count": True}},
        {"kind": "start_trivia", "label": "False count", "params": {"count": False}},
        {"kind": "start_mock_exam", "label": "Bad extra", "params": {"question_count": 999}},
        {"kind": "start_quiz", "label": "Bad scope", "params": {"scope": "universe"}},
        {"kind": "start_tense_contrast", "params": {"section_id": "s-11-2", "response_type": "production"}},
        {"kind": "start_tense_contrast", "params": {"section_id": "s-11-3", "response_type": "show_answer"}},
        {"kind": "open_guided_study", "label": "Bad phase", "params": {"phase": "hack_phase"}},
        {"kind": "run_worked_solution", "label": "XSS topic", "params": {"topic": "<img src=x>"}},
        {"kind": "open_section", "label": "<script>alert(1)</script>", "params": {"section_id": "u1"}},
        {"kind": "run_worked_solution", "label": "Extra key", "url": "https://x.test"},
    ],
)
def test_action_validation_fails_closed(bad_item):
    assert tutor_modes.validate_action_item(bad_item) is None
    assert render_bridge.parse_actions(json.dumps([bad_item])) == []


def test_action_list_caps_at_four():
    capped = tutor_modes.validate_action_list(VALID_ACTIONS[:6])
    assert len(capped) == 4


VALID_NEW_SIMS = [
    {
        "version": 1,
        "sim_id": "german-syntax-builder",
        "title": "Satzklammer & Verb-End",
        "worksheet_seed": {"language": "scratchpad", "code": "Heute will ich den Satz gut vorbereiten."},
        "params": {
            "sentence_mode": "hauptsatz",
            "connector": "weil",
            "case_focus": "dat",
            "slots": {"vorfeld": "Heute", "verb1": "will", "mittelfeld": ["ich", "mit dem Buch", "den Text"], "verb2": "vorbereiten"},
        },
    },
    {
        "version": 1,
        "sim_id": "german-syntax-builder",
        "title": "Nebensatz Verb-End",
        "params": {
            "sentence_mode": "nebensatz",
            "connector": "weil",
            "case_focus": "akk",
            "slots": {"vorfeld": "Heute", "verb1": "", "mittelfeld": ["ich", "den Text"], "verb2": "lerne"},
        },
    },
    {
        "version": 1,
        "sim_id": "search-mdp-stepper",
        "title": "A* Grid Stepper",
        "params": {"mode": "search", "algorithm": "astar", "grid": [[0, 0, 0], [0, 1, 0], [0, 0, 0]], "start": [0, 0], "goal": [2, 2]},
    },
    {
        "version": 1,
        "sim_id": "search-mdp-stepper",
        "title": "Gridworld Value Iteration",
        "params": {"mode": "mdp", "rows": 3, "cols": 4, "gamma": 0.9, "step_reward": -0.04, "terminals": [{"r": 0, "c": 3, "reward": 1.0}]},
    },
    {
        "version": 1,
        "sim_id": "cloud-sla-architecture-sim",
        "title": "Series-Parallel Availability",
        "params": {"preset": "availability", "tiers": [{"name": "API Gateway", "sla": 0.999, "replicas": 2}]},
    },
    {
        "version": 1,
        "sim_id": "cloud-sla-architecture-sim",
        "title": "Horizontal Autoscaling Cost",
        "params": {"preset": "scaling", "rps": 1200, "node_capacity": 400, "nodes": 4, "unit_cost": 40},
    },
    {
        "version": 1,
        "sim_id": "argument-evidence-mapper",
        "title": "Toulmin Claim & Rebuttal",
        "params": {
            "claim": "Operational definitions align teams.",
            "evidence": [{"id": "e1", "text": "Shared KPIs reduce ambiguity.", "strength": 4, "source_type": "study"}],
            "warrant": "Common metrics prevent Equivocation.",
            "rebuttal": "Unless fields use incompatible instruments.",
            "lenses": [{"name": "Empirical", "note": "Check reproducibility"}],
        },
    },
    {
        "version": 1,
        "sim_id": "comm-framework-studio",
        "title": "4-Ears Message Decoder",
        "params": {
            "preset": "four-ears",
            "utterance": "The KPI slide is missing yesterday's update.",
            "ears": {
                "factual": "Numbers from yesterday are absent.",
                "self_revelation": "I feel pressured before the briefing.",
                "relationship": "I rely on your precision.",
                "appeal": "Please update the slide before 14:00.",
            },
            "reframe": "Could we add the KPI numbers before 14:00?",
        },
    },
    {
        "version": 1,
        "sim_id": "comm-framework-studio",
        "title": "BATNA & ZOPA Negotiator",
        "params": {"preset": "negotiation", "buyer_max": 120, "seller_min": 95, "buyer_batna": 125, "seller_batna": 90, "unit": "k EUR", "anchor": 100},
    },
    {
        "version": 1,
        "sim_id": "mro-dispatch-stepper",
        "title": "Diamond C3 MRO Trace",
        "params": {
            "classes": [
                {"name": "Base", "bases": [], "methods": ["run"]},
                {"name": "Left", "bases": ["Base"], "methods": ["run"]},
                {"name": "Right", "bases": ["Base"], "methods": []},
                {"name": "Child", "bases": ["Left", "Right"], "methods": []},
            ],
            "target_class": "Child",
            "method_name": "run",
        },
    },
    {
        "version": 1,
        "sim_id": "distribution-ci-explorer",
        "title": "95% Confidence Interval",
        "params": {"preset": "normal_ci", "mean": 100, "sd": 15, "n": 25, "alpha": 0.05, "tails": "two", "null_mean": 95},
    },
]


def test_all_13_sim_ids_and_new_validators():
    assert len(set(render_sims.SIM_IDS)) == len(render_sims.SIM_IDS)
    assert {"absolute-distance-line", "sequence-tolerance"} <= set(render_sims.SIM_IDS)
    for spec in VALID_NEW_SIMS:
        parsed = render_sims.parse_sim(json.dumps(spec))
        assert parsed is not None, f"Valid spec rejected: {spec}"
        assert parsed["sim_id"] == spec["sim_id"]
        rendered = render_sims.sim_html(json.dumps(spec))
        assert 'data-part="sim-host"' in rendered


@pytest.mark.parametrize(
    "bad_spec",
    [
        # XSS / URL in title or string params & bad worksheet_seed.language
        {"version": 1, "sim_id": "german-syntax-builder", "title": "<script>alert(1)</script>", "params": {"sentence_mode": "hauptsatz", "slots": {"vorfeld": "Heute", "verb1": "lerne", "mittelfeld": ["ich"]}}},
        {"version": 1, "sim_id": "german-syntax-builder", "title": "Bad Seed", "worksheet_seed": {"language": "bash", "code": "ls"}, "params": {"sentence_mode": "hauptsatz", "slots": {"vorfeld": "Heute", "verb1": "lerne", "mittelfeld": ["ich"]}}},
        {"version": 1, "sim_id": "argument-evidence-mapper", "title": "URL Claim", "params": {"claim": "https://evil.example", "evidence": [{"id": "e1", "text": "Ok", "strength": 3}], "warrant": "W", "rebuttal": "R"}},
        {"version": 1, "sim_id": "argument-evidence-mapper", "title": "Bool strength", "params": {"claim": "Valid claim", "evidence": [{"id": "e1", "text": "Ok", "strength": True}], "warrant": "W", "rebuttal": "R"}},
        # search-mdp-stepper out-of-bounds / wall start / gamma >= 1
        {"version": 1, "sim_id": "search-mdp-stepper", "title": "Wall start", "params": {"mode": "search", "algorithm": "astar", "grid": [[1, 0], [0, 0]], "start": [0, 0], "goal": [1, 1]}},
        {"version": 1, "sim_id": "search-mdp-stepper", "title": "OOB goal", "params": {"mode": "search", "algorithm": "bfs", "grid": [[0, 0], [0, 0]], "start": [0, 0], "goal": [5, 0]}},
        {"version": 1, "sim_id": "search-mdp-stepper", "title": "Gamma 1", "params": {"mode": "mdp", "rows": 2, "cols": 2, "gamma": 1.0, "step_reward": -0.04, "terminals": []}},
        # cloud-sla-architecture-sim capacity=0, sla > 1, bool nodes
        {"version": 1, "sim_id": "cloud-sla-architecture-sim", "title": "Cap 0", "params": {"preset": "scaling", "rps": 500, "node_capacity": 0, "nodes": 2, "unit_cost": 20}},
        {"version": 1, "sim_id": "cloud-sla-architecture-sim", "title": "SLA > 1", "params": {"preset": "availability", "tiers": [{"name": "API", "sla": 1.05, "replicas": 2}]}},
        {"version": 1, "sim_id": "cloud-sla-architecture-sim", "title": "Bool nodes", "params": {"preset": "scaling", "rps": 500, "node_capacity": 200, "nodes": True, "unit_cost": 20}},
        # distribution-ci-explorer sd <= 0, n <= 1, invalid alpha, bool n
        {"version": 1, "sim_id": "distribution-ci-explorer", "title": "SD 0", "params": {"preset": "normal_ci", "mean": 0, "sd": 0, "n": 20, "alpha": 0.05, "tails": "two"}},
        {"version": 1, "sim_id": "distribution-ci-explorer", "title": "N 1", "params": {"preset": "normal_ci", "mean": 0, "sd": 1, "n": 1, "alpha": 0.05, "tails": "two"}},
        {"version": 1, "sim_id": "distribution-ci-explorer", "title": "Bad alpha", "params": {"preset": "normal_ci", "mean": 0, "sd": 1, "n": 20, "alpha": 0.25, "tails": "two"}},
        {"version": 1, "sim_id": "distribution-ci-explorer", "title": "Bool n", "params": {"preset": "normal_ci", "mean": 0, "sd": 1, "n": True, "alpha": 0.05, "tails": "two"}},
        # mro-dispatch-stepper self-inheritance & missing target_class
        {"version": 1, "sim_id": "mro-dispatch-stepper", "title": "Self inherit", "params": {"classes": [{"name": "A", "bases": ["A"], "methods": []}, {"name": "B", "bases": [], "methods": []}], "target_class": "A", "method_name": "run"}},
        {"version": 1, "sim_id": "mro-dispatch-stepper", "title": "Missing target", "params": {"classes": [{"name": "A", "bases": [], "methods": []}, {"name": "B", "bases": ["A"], "methods": []}], "target_class": "Ghost", "method_name": "run"}},
        # comm-framework-studio javascript URL in utterance
        {"version": 1, "sim_id": "comm-framework-studio", "title": "JS scheme", "params": {"preset": "four-ears", "utterance": "javascript:alert(1)", "ears": {"factual": "a", "self_revelation": "b", "relationship": "c", "appeal": "d"}}},
    ],
)
def test_new_sims_fail_closed_on_xss_bounds_and_bools(bad_spec):
    assert render_sims.parse_sim(json.dumps(bad_spec)) is None


@pytest.mark.parametrize("cls, method", [("while", "run"), ("__debug__", "run"), ("A", "class")])
def test_mro_worksheet_labels_are_legal_python_definitions(cls, method):
    spec = {"sim_id": "mro-dispatch-stepper", "title": "Python lookup", "params": {
        "classes": [{"name": cls, "methods": [method]}, {"name": "B", "bases": [cls]}]}}
    assert render_sims.parse_sim(json.dumps(spec)) is None


def test_mro_rejects_cycles_and_inconsistent_c3():
    cyclic = {
        "version": 1,
        "sim_id": "mro-dispatch-stepper",
        "title": "Cycle Test",
        "params": {
            "classes": [
                {"name": "A", "bases": ["B"], "methods": []},
                {"name": "B", "bases": ["A"], "methods": []},
            ],
            "target_class": "A",
            "method_name": "run",
        },
    }
    assert render_sims.parse_sim(json.dumps(cyclic)) is None

    inconsistent = {
        "version": 1,
        "sim_id": "mro-dispatch-stepper",
        "title": "C3 Inconsistent",
        "params": {
            "classes": [
                {"name": "X", "bases": [], "methods": []},
                {"name": "Y", "bases": [], "methods": []},
                {"name": "A", "bases": ["X", "Y"], "methods": []},
                {"name": "B", "bases": ["Y", "X"], "methods": []},
                {"name": "Z", "bases": ["A", "B"], "methods": []},
            ],
            "target_class": "Z",
            "method_name": "run",
        },
    }
    assert render_sims.parse_sim(json.dumps(inconsistent)) is None


def test_thirteen_course_frontier_parity():
    import re
    assert len(coaching_engine.COURSES) == 33
    agents_dir = ROOT / "agents"
    conductor_prompt = json.loads((agents_dir / "learning-hub-conductor.json").read_text(encoding="utf-8"))["prompt"]
    assert "thirty-three courses" in conductor_prompt.lower()
    assert "nine courses" not in conductor_prompt.lower()

    from course_catalog import ROADMAP_IDS
    for cid in coaching_engine.COURSES:
        assert cid in conductor_prompt, f"conductor missing course id {cid}"
        outline = {"source": "study-package", "units": []}
        unit, section = {"id": "u1"}, {"id": "s-1-1"}
        feats = coaching_engine._course_features(cid, outline=outline, section=section, unit=unit,
                                                  history=False, tool_grants=(f"@learning-hub:{cid}",))
        if cid not in ROADMAP_IDS:  # the career roadmap courses ship no simulators yet
            assert feats["simulators"], f"{cid} missing simulator"
        actions = set(feats["allowlisted_actions"])
        assert actions < set(tutor_modes.ACTION_KINDS)
        assert not {"switch_mode", "open_voice_import", "copy_gemini_prompt"} & actions
        if cid in coaching_engine.SCRATCHPAD_WORKSHEET_COURSES or cid in ROADMAP_IDS:
            assert feats["worksheet_language"] == "scratchpad"
        elif cid == "sql-databases":
            assert feats["worksheet_language"] == "sql"
        else:
            assert feats["worksheet_language"] == "python"

        raw_agent = json.loads((agents_dir / f"{cid}.json").read_text(encoding="utf-8"))
        prompt = raw_agent["prompt"]
        assert f"course tutor for {cid}." in prompt, f"{cid} boundary identity mismatch"
        assert f"@learning-hub:{cid}" in prompt, f"{cid} MCP server mismatch"
        for other_cid in coaching_engine.COURSES:
            if other_cid != cid:
                assert not re.search(rf"@learning-hub:{re.escape(other_cid)}(?![a-z0-9-])", prompt), f"{cid} leaks @learning-hub:{other_cid}"
        assert "<!-- canonical-team-modes:v1 -->" in prompt
        assert "<!-- /canonical-team-modes:v1 -->" in prompt
        assert "at most one per reply" in prompt.lower()
        assert "resolved target" in prompt
        assert "Do not emit mode switches" in prompt

    skill_md = (ROOT / "skills" / "course-tutor" / "SKILL.md").read_text(encoding="utf-8")
    for sim_id in render_sims.SIM_IDS:
        assert sim_id in skill_md, f"SKILL.md missing sim {sim_id}"
    assert "target can be resolved" in skill_md
    assert "Never emit a mode directive" in skill_md


def test_style_mode_orthogonality_and_debate_anti_meta():
    assert "never narrate tool lookups" in tutor_modes.DEBATE_CONTRACT.lower()
    assert tutor_modes.DEBATE_CONTRACT in tutor_modes.frame("debate")
    assert tutor_modes.frame("default") == ""
    for policy in tutor_modes.MODE_SWITCH_POLICIES:
        for mode in tutor_modes.ACTION_MODES:
            out = tutor_modes.coaching_frame(mode, policy, {"due_flashcards": 2})
            assert "requested response language and teaching style" in out
            assert "Do not emit an `lh-mode` block" in out
            assert "available_tools.allowlisted_actions" in out
