"""Regression & security tests for Unit 0 fixes, guided mode, lh-check, lh-sim, and PZ readiness."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import practice
import pz_readiness
import render_bridge
import render_checks
import render_sims
import service
import tutor_modes
import tutor_routes
import degree_progress


def test_guided_mode_registered_without_breaking_existing_modes():
    assert set(tutor_modes.CORE_MODES) == {"default", "debate", "coach", "apply", "guided"}
    assert len(tutor_modes.MODES) == 10
    assert tutor_modes.ACTION_MODES == frozenset(tutor_modes.MODES)
    framed = tutor_modes.frame("guided")
    assert '<tutor_mode name="guided">' in framed
    assert "Loop guard" in framed
    assert "Opt-out" in framed
    assert "lh-check" in framed
    assert "never both" not in framed
    assert tutor_modes.frame("default") == ""


def test_lh_check_validation_and_safe_fragment():
    mcq = json.dumps({
        "version": 1,
        "id": "bayes-q1",
        "kind": "mcq",
        "prompt": "What is P(D|+) here?",
        "mcq": {"options": ["8.3%", "90%"], "correct_index": 0},
        "feedback": {"correct": "Exact.", "incorrect": "Check base rate.", "misconception_label": "Base rate fallacy"},
    })
    out = render_bridge.render_text(f"Try this:\n```lh-check\n{mcq}\n```")
    assert out["engine"] == "markdown"
    assert "lh-check-host" in out["html"]
    assert "<script" not in out["html"].lower()
    assert render_bridge.safe_fragment(out["html"])

    # Cloze + numeric
    num = json.dumps({
        "version": 1, "id": "num-1", "kind": "numeric",
        "prompt": "Compute 9 / 108 as percent.",
        "numeric": {"expected": 8.33, "tolerance": 0.1, "unit": "%"},
        "feedback": {"correct": "Yes", "incorrect": "Try again"},
    })
    assert render_checks.parse_check(num) is not None

    cloze = json.dumps({
        "version": 1, "id": "de-1", "kind": "cloze",
        "prompt": "Complete Konjunktiv II:",
        "cloze": {"template": "Wenn ich Zeit {{blank}} {{blank}}.", "blanks": [
            {"accepted": ["gehabt"]}, {"accepted": ["hätte", "haette"]}
        ]},
        "feedback": {"correct": "Prima", "incorrect": "Check auxiliary"},
    })
    assert render_checks.parse_check(cloze) is not None

    # Bad inputs degrade safely
    assert render_checks.parse_check("{bad json") is None
    assert render_checks.parse_check(json.dumps({"version": 1, "id": "bad", "kind": "mcq", "prompt": "Test?",
                                                 "mcq": {"options": ["a", "b"], "correct_index": 5},
                                                 "feedback": {"correct": "y", "incorrect": "n"}})) is None
    assert render_checks.parse_check(json.dumps({"version": 1, "id": "nan", "kind": "numeric", "prompt": "Test?",
                                                 "numeric": {"expected": float("nan"), "tolerance": 0.1},
                                                 "feedback": {"correct": "y", "incorrect": "n"}})) is None
    assert render_checks.parse_check(json.dumps({"version": 1, "id": "clz", "kind": "cloze", "prompt": "Test?",
                                                 "cloze": {"template": "One {{blank}} only", "blanks": [{"accepted": ["a"]}, {"accepted": ["b"]}]},
                                                 "feedback": {"correct": "y", "incorrect": "n"}})) is None
    # Max 2 checks rendered per message
    three = "\n\n".join(f"```lh-check\n{mcq}\n```" for _ in range(3))
    res3 = render_bridge.render_text(three)
    assert res3["html"].count('data-part="check-host"') == 2


def test_lh_sim_validation_and_bounds():
    valid_specs = [
        {"version": 1, "sim_id": "bayes-explorer", "title": "Bayes", "params": {"prior": 0.01, "sensitivity": 0.9, "false_positive_rate": 0.1, "population": 1000}},
        {"version": 1, "sim_id": "conv2d-stepper", "title": "Conv2D", "params": {"input": [[1, 0, 1], [0, 1, 0], [1, 0, 1]], "kernel": [[1, 0], [0, 1]], "stride": 1, "padding": 0}},
        {"version": 1, "sim_id": "series-ratio-plot", "title": "Series", "params": {"preset": "geometric", "r": 0.5, "p": 2.0, "n_terms": 12}},
        {"version": 1, "sim_id": "sql-join-explorer", "title": "SQL Join", "params": {"join_type": "LEFT", "left_rows": [{"id": 1}], "right_rows": [{"id": 1}], "left_key": "id", "right_key": "id"}},
        {"version": 1, "sim_id": "function-shift-explorer", "title": "Shift", "params": {"preset": "quadratic", "a": 1.0, "h": 1.5}},
        {"version": 1, "sim_id": "scope-frame-stepper", "title": "Scope Frames", "params": {"code": "x = 1\ndef f(): return x", "frames": [{"label": "module", "scope": "global", "vars": {"x": 1}, "note": "Module binding."}]}},
    ]
    for s in valid_specs:
        out = render_bridge.render_text(f"```lh-sim\n{json.dumps(s)}\n```")
        assert 'data-part="sim-host"' in out["html"]
        assert "<script" not in out["html"].lower()
        assert render_bridge.safe_fragment(out["html"])

    # Unknown sim & oversized 8x8 matrix rejected
    assert render_sims.parse_sim(json.dumps({"version": 1, "sim_id": "evil", "title": "Bad", "params": {}})) is None
    big_mat = [[1] * 8 for _ in range(8)]
    assert render_sims.parse_sim(json.dumps({
        "version": 1, "sim_id": "conv2d-stepper", "title": "Too big",
        "params": {"input": big_mat, "kernel": [[1, 0], [0, 1]]}
    })) is None
    # Max 1 sim per reply
    two = f"```lh-sim\n{json.dumps(valid_specs[0])}\n```\n\n```lh-sim\n{json.dumps(valid_specs[4])}\n```"
    assert render_bridge.render_text(two)["html"].count('data-part="sim-host"') == 1

    # Alias normalization observed in live model replies (without relaxing safety bounds)
    sql_alias = json.dumps({
        "kind": "sql-join-explorer",
        "left": {"name": "customers", "rows": [{"id": 1, "name": "Ana"}]},
        "right": {"name": "orders", "rows": [{"oid": 101, "cid": 1, "amt": 50}]},
        "join_key": {"left": "id", "right": "cid"},
        "modes": ["LEFT", "INNER"],
    })
    assert 'data-part="sim-host"' in render_bridge.render_text(f"```lh-sim\n{sql_alias}\n```")["html"]
    series_alias = json.dumps({"type": "series-ratio-plot", "title": "Ratio Test", "description": "Watch L.", "threshold": 1.0})
    assert 'data-part="sim-host"' in render_bridge.render_text(f"```lh-sim\n{series_alias}\n```")["html"]
    mcq_alias = json.dumps({"type": "mcq", "prompt": "What is 2+2?", "options": ["3", "4"], "correct_index": 1, "explanation": "Basic sum."})
    assert 'data-part="check-host"' in render_bridge.render_text(f"```lh-check\n{mcq_alias}\n```")["html"]
    # Single missing trailing brace in deeply nested scope-frame-stepper recovers safely
    unclosed_tail = json.dumps(valid_specs[5])[:-1]
    assert 'data-part="sim-host"' in render_bridge.render_text(f"```lh-sim\n{unclosed_tail}\n```")["html"]
    cloze_no_prompt = json.dumps({"version": 1, "id": "k2-cloze-1", "kind": "cloze", "cloze": {"template": "Wenn ich Zeit {{blank}}, würde ich mehr lesen.", "blanks": [{"accepted": ["hätte"]}]}})
    assert 'data-part="check-host"' in render_bridge.render_text(f"```lh-check\n{cloze_no_prompt}\n```")["html"]
    q_alias = json.dumps({"question": "2+2?", "options": ["3", "4"], "correct_index": 1})
    assert 'data-part="check-host"' in render_bridge.render_text(f"```lh-check\n{q_alias}\n```")["html"]


def test_pz_readiness_enforces_min_questions_and_80_percent(monkeypatch):
    monkeypatch.setattr(pz_readiness, "_unit_catalog", lambda c: [
        {"unit_id": "u1", "title": "Unit 1"},
        {"unit_id": "u2", "title": "Unit 2"},
    ])
    monkeypatch.setattr(practice, "guide", lambda c: {"state": "ready", "units": [
        {"id": "u1", "quiz": [{"card_id": f"u1-{i}"} for i in range(6)], "sections": []},
        {"id": "u2", "quiz": [{"card_id": f"u2-{i}"} for i in range(6)], "sections": []},
    ]})
    monkeypatch.setattr(practice, "list_sets", lambda c: {"sets": []})

    # 1/1 = 100% still IN_PROGRESS because < 6 Qs
    monkeypatch.setattr(practice, "card_states", lambda c: {"u1-0": {"last_grade": 5}})
    r1 = pz_readiness.unit_readiness("math-analysis")
    assert r1["units"][0]["status"] == "IN_PROGRESS"
    assert r1["eligible_for_exam"] is False

    # u1: 5/6 (83.3%), u2: 4/6 (66.7%) -> u1 READY_FOR_PZ, u2 BELOW_THRESHOLD, eligible False
    states = {f"u1-{i}": {"last_grade": 4 if i < 5 else 1} for i in range(6)}
    states.update({f"u2-{i}": {"last_grade": 4 if i < 4 else 1} for i in range(6)})
    monkeypatch.setattr(practice, "card_states", lambda c: states)
    r2 = pz_readiness.unit_readiness("math-analysis")
    assert r2["units"][0]["status"] == "READY_FOR_PZ"
    assert r2["units"][1]["status"] == "BELOW_THRESHOLD"
    assert r2["eligible_for_exam"] is False

    # Both >= 80% -> eligible True
    for i in range(6):
        states[f"u2-{i}"] = {"last_grade": 4 if i < 5 else 1}
    r3 = pz_readiness.unit_readiness("math-analysis")
    assert r3["eligible_for_exam"] is True

    # Route dispatch works
    route_out = tutor_routes.dispatch_tutor(None, "GET", ["courses", "math-analysis", "exam-prep", "readiness"], None, "")
    assert route_out["eligible_for_exam"] is True


def test_pz_readiness_dedupes_syntea_and_guide_unit_ids(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda c: {"state": "ready", "units": [
        {"id": "u1", "title": "Unit 1", "quiz": [{"card_id": f"u1-{i}"} for i in range(6)], "sections": []},
        {"id": "u2", "title": "Unit 2", "quiz": [], "sections": []},
    ]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda c: {"units": [
        {"unit_id": "Unit 1", "title": "Probability"},
        {"unit_id": "unit-2", "title": "Distributions"},
    ]})
    monkeypatch.setattr(practice, "list_sets", lambda c: {
        "sets": [{"id": "s1", "kind": "quiz", "items": [{"card_id": f"syn-{i}", "unit_id": "Unit 1"} for i in range(6)]}]
    })
    states = {f"u1-{i}": {"last_grade": 4} for i in range(6)}
    states.update({f"syn-{i}": {"last_grade": 4} for i in range(6)})
    monkeypatch.setattr(practice, "card_states", lambda c: states)
    res = pz_readiness.unit_readiness("statistics")
    assert res["total_units"] == 2
    assert len(res["units"]) == 2
    assert [u["unit_id"] for u in res["units"]] == ["u1", "u2"]
    assert res["units"][0]["answered_count"] == 12
    assert pz_readiness._norm_unit_id("Unit 01: Probability") == "u1"
    assert pz_readiness._norm_unit_id("P0.5.division") == "P0.5.division"
    assert res["units"][0]["status"] == "READY_FOR_PZ"


def test_unit0_order_diagrams_and_underbrace_mathml():
    outline = service.course_outline("math-analysis")
    p0_ids = [s["id"] for s in outline["units"][0]["sections"]]
    assert p0_ids.index("P0.5.division") == p0_ids.index("P0.5") + 1
    assert p0_ids.index("P0.5.mixed") == p0_ids.index("P0.5") + 2
    assert p0_ids[-7:] == [f"P0.{number}" for number in range(16, 23)]
    assert len(p0_ids) == 24

    eng = render_bridge.load_engines()
    sec_div = render_bridge.study_section("math-analysis", "P0.5.division", engines=eng)
    assert 'class="grp role-diagrams"' in sec_div["html"]
    assert "<svg " in sec_div["html"]

    sec_p14 = render_bridge.study_section("math-analysis", "P0.14", engines=eng)
    assert "Cartesian plane" in sec_p14["html"]
    assert "seesaw" not in sec_p14["html"]

    # Lowercase or invalid priority_tier in degree_progress is rejected
    dp_rec = degree_progress.load()
    assert len(dp_rec["modules"]) >= 1
    bad_rec = json.loads(json.dumps(dp_rec))
    bad_rec["modules"][0]["priority_tier"] = "Tier 9"
    import pytest
    with pytest.raises(ValueError, match="priority_tier"):
        degree_progress.validate_record(bad_rec)

    # \underbrace renders cleanly as MathML instead of leaking raw TeX
    res_ub = render_bridge.render_text(r"\[ \underbrace{\frac{(n+1)^2}{n^2}}_{\text{poly}} \]")
    assert "<munder" in res_ub["html"]
    rendered_only = res_ub["html"].split("<annotation", 1)[0]
    assert "underbrace" not in rendered_only
