"""Verification tests for v0.26.26: metrics_store, coaching_engine, mode hysteresis,
lh-mode/lh-action render sanitization, Gemini URL validation, effort gate, MCP boundary,
and macOS Apple Reminders & iMessage outreach firewalls.
"""
from __future__ import annotations

import asyncio
import json
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import apple_outreach  # noqa: E402
import coaching_engine  # noqa: E402
import metrics_store  # noqa: E402
import practice  # noqa: E402
import render_bridge  # noqa: E402
import study_timer  # noqa: E402
import tutor_modes  # noqa: E402
import voice_sessions  # noqa: E402
from backend import gateway_routes  # noqa: E402


@pytest.fixture
def isolated_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    (data_dir / "study").mkdir(parents=True)
    (data_dir / "tutor").mkdir(parents=True)
    monkeypatch.setattr(study_timer, "_app_data", lambda: data_dir)
    return data_dir


def test_metrics_store_sync_rebuild_and_corrupt_recovery(isolated_data):
    ledger = study_timer.ledger_path()
    ledger.write_text(
        json.dumps({"id": "l-1", "course_id": "python", "topic_id": "u5", "ended_at": "2026-11-24T10:00:00Z", "kind": "completed", "counted_seconds": 1500}) + "\n",
        encoding="utf-8",
    )
    practice.cards_path().write_text(
        json.dumps({"course_id": "python", "card_id": "c-" + "a" * 20, "topic_id": "u5", "at": "2026-11-24T10:05:00Z", "grade": 2}) + "\n",
        encoding="utf-8",
    )
    metrics_store.record_check_attempt("python", check_id="chk-1", kind="mcq", correct=False, section_id="s-5-1", topic_id="u5")
    metrics_store.record_check_attempt("python", check_id="chk-2", kind="mcq", correct=False, section_id="s-5-1", topic_id="u5")
    metrics_store.record_worksheet_run("python", language="python", ok=True, duration_ms=120, section_id="s-5-1")

    s1 = metrics_store.sync_from_canonical()
    assert s1["rebuilt"] is False
    m1 = metrics_store.get_course_metrics("python", section_id="s-5-1")
    # Sync twice -> idempotent counts
    metrics_store.sync_from_canonical()
    m2 = metrics_store.get_course_metrics("python", section_id="s-5-1")
    assert m1["focus_minutes_30d"] == 25.0
    assert m1["card_reviews_30d"] == 1
    assert m1["card_lapses_30d"] == 1
    assert m1["section_consecutive_misses_24h"] == 2
    assert m1["worksheet_runs_total"] == 1
    assert m1 == m2

    # Delete DB and rebuild from canonical + verify identical canonical totals
    db_file = metrics_store.default_db_path()
    db_file.unlink()
    rb = metrics_store.rebuild_from_canonical()
    assert rb["rebuilt"] is True
    m3 = metrics_store.get_course_metrics("python", section_id="s-5-1")
    assert m3["focus_minutes_30d"] == 25.0
    assert m3["card_reviews_30d"] == 1

    # Corrupt file recovery
    db_file.write_bytes(b"NOT A SQLITE DATABASE")
    m4 = metrics_store.get_course_metrics("python", section_id="s-5-1")
    assert m4["focus_minutes_30d"] == 25.0


def test_card_review_timestamp_replays_an_existing_watermark(isolated_data):
    reviewed = "2026-11-23T10:00:00Z"
    legacy = "2026-11-24T10:00:00Z"
    cards = [{"course_id": "python", "card_id": "c1", "reviewed_at": reviewed, "at": legacy, "grade": 2},
             {"course_id": "python", "card_id": "c2", "at": legacy, "grade": 5}]
    practice.cards_path().write_text("".join(json.dumps(row) + "\n" for row in cards), encoding="utf-8")
    metrics_store.record_worksheet_run("python", language="python", ok=True)
    metrics_store.sync_from_canonical()
    conn = metrics_store.connect()
    try:
        conn.execute("DELETE FROM schema_meta WHERE key = 'cards_reviewed_at'")
        conn.execute("UPDATE study_events SET ts = ? WHERE event_type = 'card_review'", (legacy,))
        conn.commit()
    finally:
        conn.close()

    for _ in range(2):
        metrics_store.sync_from_canonical()
    conn = metrics_store.connect()
    try:
        assert [row["ts"] for row in conn.execute(
            "SELECT ts FROM study_events WHERE event_type = 'card_review' ORDER BY ts")] == [reviewed, legacy]
        assert conn.execute("SELECT count(*) FROM worksheet_runs").fetchone()[0] == 1
    finally:
        conn.close()


def test_coaching_engine_priority_and_hysteresis(isolated_data):
    # 1. Acute 2 misses -> recommends coach
    rec = coaching_engine.recommend_mode(
        {"course_id": "math-analysis", "section_consecutive_misses_24h": 2, "section_attempts": 2, "section_passed": 0},
        section_ctx={"course_id": "math-analysis", "section_id": "s-1-1", "section_title": "Sequences"},
        current_mode="default",
    )
    assert rec["recommended_mode"] == "coach" and rec["should_switch"] is True
    assert "2 recent missed checks" in rec["reason"]

    # 2. Dwell cooldown < 2 suppresses flip
    blocked_dwell = coaching_engine.recommend_mode(
        {"course_id": "math-analysis", "section_consecutive_misses_24h": 2, "section_attempts": 2, "section_passed": 0},
        section_ctx={"course_id": "math-analysis", "section_id": "s-1-1"},
        current_mode="default",
        mode_state={"turnsSinceSwitch": 1},
    )
    assert blocked_dwell["should_switch"] is False and "dwell_cooldown" in blocked_dwell["blocked_by"]

    # 3. Dismissed backoff suppresses dismissed mode
    blocked_dismiss = coaching_engine.recommend_mode(
        {"course_id": "math-analysis", "section_consecutive_misses_24h": 2, "section_attempts": 2, "section_passed": 0},
        section_ctx={"course_id": "math-analysis", "section_id": "s-1-1"},
        current_mode="default",
        mode_state={"turnsSinceSwitch": 5, "dismissed": {"coach": 5}},
    )
    assert blocked_dismiss["should_switch"] is False and "dismissed_backoff" in blocked_dismiss["blocked_by"]

    # 4. Coding course after check pass -> apply
    coding_rec = coaching_engine.recommend_mode(
        {"course_id": "sql-databases", "section_consecutive_misses_24h": 0, "section_attempts": 2, "section_passed": 2, "worksheet_runs_section": 0},
        section_ctx={"course_id": "sql-databases", "section_id": "s-3-1", "section_title": "Joins"},
        current_mode="default",
    )
    assert coding_rec["recommended_mode"] == "apply" and coding_rec["should_switch"] is True


def test_render_bridge_mode_and_action_sanitization():
    # Rejects unsafe actions & keeps only allowlisted ones
    bad_md = (
        "Here is prose.\n\n"
        '```lh-mode\n{"version":1,"mode":"coach","action":"apply","reason":"2 misses"}\n```\n\n'
        '```lh-action\n[\n'
        '  {"kind":"copy_gemini_prompt","label":"Practice orally","params":{"section_id":"s-1-1"}},\n'
        '  {"kind":"copy_gemini_prompt","label":"Evil","params":{"prompt":"http://evil.com"}},\n'
        '  {"kind":"open_url","label":"Hack","params":{"url":"javascript:alert(1)"}},\n'
        '  {"kind":"switch_mode","label":"Coach mode","params":{"mode":"coach"}},\n'
        '  {"kind":"open_tab","label":"Practice","params":{"tab":"practice"}},\n'
        '  {"kind":"open_worksheet","label":"Try SQL","params":{"section_id":"s-3-1","language":"sql"}},\n'
        '  {"kind":"start_timer","label":"25m Focus","params":{"minutes":25}}\n'
        ']\n```\n'
    )
    out = render_bridge.render_text(bad_md, engines={})
    assert "lh-mode" not in out["html"] and "lh-action" not in out["html"]
    assert out["mode_suggestion"] == {"version": 1, "mode": "coach", "action": "apply", "reason": "2 misses"}
    assert len(out["actions"]) == 4  # capped at MAX_ACTIONS=4, rejected unknown & raw prompt URLs
    assert [a["kind"] for a in out["actions"]] == ["copy_gemini_prompt", "switch_mode", "open_tab", "open_worksheet"]


def test_validate_gemini_live_url_strict():
    assert voice_sessions.validate_gemini_live_url("https://gemini.google.com/share/abc12345") == "https://gemini.google.com/share/abc12345"
    for bad in (
        "http://gemini.google.com/share/abc12345",
        "https://evil.com/share/abc12345",
        "https://gemini.google.com@evil.com/share/abc12345",
        "https://gemini.google.com:8443/share/abc12345",
        "https://gemini.google.com/share/../../etc/passwd",
    ):
        with pytest.raises(ValueError):
            voice_sessions.validate_gemini_live_url(bad)


def test_gateway_effort_capability_checks():
    assert gateway_routes._slot_effort_capabilities(None, None, "claude-haiku-5.5")[0] is True
    assert gateway_routes._slot_effort_capabilities(None, None, "claude-haiku-4.5")[0] is False
    assert gateway_routes._slot_effort_capabilities(None, None, "occamy")[0] is False
    assert gateway_routes._slot_effort_capabilities(None, None, "claude-sonnet-5.5")[0] is True

    fake_mod = types.ModuleType("kiro_crew.dashboard.chat_persistence")
    fake_mod.save_slot_off_loop = AsyncMock(return_value=True)

    async def call_effort(model_id):
        slot = types.SimpleNamespace(key="learning-python-s1", running=False, agent_kind="template", reasoning_effort="", model=model_id)
        hub = types.SimpleNamespace(resume=lambda c: {"progress": {"sessions": [{"slot_key": "learning-python-s1", "agent": "learning-hub--python"}]}})
        req = types.SimpleNamespace(json=AsyncMock(return_value={"slot_key": "learning-python-s1", "reasoning_effort": "high"}), app={"state": object()})
        with patch.dict(sys.modules, {"kiro_crew": types.ModuleType("kiro_crew"), "kiro_crew.dashboard": types.ModuleType("kiro_crew.dashboard"), "kiro_crew.dashboard.chat_persistence": fake_mod}), \
             patch.object(gateway_routes, "_admit", AsyncMock(return_value=("python", {"agent": "learning-hub--python", "model": model_id}))), \
             patch.object(gateway_routes, "load_hub", return_value=(hub, {})), \
             patch.object(gateway_routes, "_slot", AsyncMock(return_value=(object(), slot))), \
             patch.object(gateway_routes, "write_effort_choice", lambda *a: None):
            return await gateway_routes.effort(req)

    res_bad = asyncio.run(call_effort("occamy"))
    assert res_bad.status == 400
    res_ok = asyncio.run(call_effort("claude-haiku-5.5"))
    assert res_ok.status == 200


def test_apple_outreach_firewalls(isolated_data, tmp_path, monkeypatch):
    # Non-macOS fails closed
    monkeypatch.setattr(sys, "platform", "linux")
    assert apple_outreach.check_support()["supported"] is False

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(apple_outreach, "fcntl", apple_outreach.fcntl or types.SimpleNamespace(LOCK_EX=1, LOCK_UN=2, flock=lambda *a: None))
    monkeypatch.setattr(apple_outreach.shutil, "which", lambda name: "/usr/bin/shortcuts")
    monkeypatch.setenv("KIRO_APPLESCRIPT_BRIDGE_SCRIPT", str(tmp_path / "current.applescript"))

    # Single-handle enforcement: 0 or 2 handles rejected
    cfg = tmp_path / "kiro.json"
    cfg.write_text(json.dumps({"imessage": {"enabled": True, "allowed_handles": []}}), encoding="utf-8")
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach._read_kirocrew_single_handle(config_path=cfg)
    cfg.write_text(json.dumps({"imessage": {"enabled": True, "allowed_handles": ["a@icloud.com", "b@icloud.com"]}}), encoding="utf-8")
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach._read_kirocrew_single_handle(config_path=cfg)
    cfg.write_text(json.dumps({"imessage": {"enabled": True, "allowed_handles": ["owner@icloud.com"]}}), encoding="utf-8")
    assert apple_outreach._read_kirocrew_single_handle(config_path=cfg) == "owner@icloud.com"

    # Off by default -> commit_reminders refused until enabled
    prev = apple_outreach.create_reminders_preview("math-analysis")
    assert prev["reminders_enabled"] is False
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach.commit_reminders(prev["preview_token"])

    # Enable reminders, test single-use preview_token + runner shell=False
    apple_outreach.save_settings({"reminders_enabled": True, "imessage_enabled": True, "daily_digest_enabled": True})
    seen_calls = []

    def fake_runner(cmd, **kw):
        seen_calls.append((cmd, kw))
        out_idx = cmd.index("-o") + 1
        Path(cmd[out_idx]).write_text("REMINDERS_OK\n", encoding="utf-8")
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")

    prev2 = apple_outreach.create_reminders_preview("math-analysis")
    res = apple_outreach.commit_reminders(prev2["preview_token"], runner=fake_runner)
    assert res["status"] == "sent" and res["added"] >= 1
    assert seen_calls and seen_calls[0][1].get("shell") is False

    # Reuse same token -> rejected
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach.commit_reminders(prev2["preview_token"], runner=fake_runner)

    # Scheduled iMessage digest enforces quiet hours (23:00 blocked) & 20h cooldown
    late = datetime(2026, 11, 24, 23, 30, tzinfo=timezone.utc)
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach.send_imessage(scheduled_digest=True, config_path=cfg, now=late)

    evening = datetime(2026, 11, 24, 19, 0, tzinfo=timezone.utc)
    sent = apple_outreach.send_imessage(
        scheduled_digest=True,
        config_path=cfg,
        notifier=lambda text, session=None: {"delivered_to": "imessage"},
        now=evening,
    )
    assert sent["status"] == "sent" and sent["via"] == "kirocrew-notify"
    with pytest.raises(apple_outreach.OutreachBlocked):
        apple_outreach.send_imessage(
            scheduled_digest=True,
            config_path=cfg,
            notifier=lambda text, session=None: {"delivered_to": "imessage"},
            now=evening,
        )


def test_mcp_boundaries():
    import mcp.course as c
    import mcp.conductor as cond
    c_names = {t["name"] for t in c.TOOLS}
    k_names = {t["name"] for t in cond.TOOLS}
    assert "get_learning_coach_brief" in c_names
    assert "get_cross_course_coach_brief" in k_names
    for name in c_names | k_names:
        assert not any(bad in name for bad in ("imessage", "reminder", "outreach"))


def test_p2_polish_regressions(isolated_data):
    import tutor_routes

    # 1. Failed worksheet run (ok=False) keeps coding course in guided, not apply
    metrics_store.record_worksheet_run("python", language="python", ok=False, section_id="s-2")
    m = metrics_store.get_course_metrics("python", section_id="s-2")
    assert m["worksheet_runs_section"] == 1
    assert m["worksheet_passed_section"] == 0
    rec = coaching_engine.recommend_mode(
        m, current_mode="default", weak_areas={"topics": []}, voice_signals={}
    )
    assert rec["recommended_mode"] == "guided"

    # 2. null integer JSON fields map cleanly without TypeError
    res = tutor_routes.dispatch_tutor(
        types.SimpleNamespace(),
        "POST",
        ["courses", "python", "worksheet", "run"],
        {"language": "python", "ok": True, "duration_ms": None, "section_id": "s-2"},
        "",
    )
    assert res["ok"] is True

    # 3. previewed outreach logs prune at 48h while sent logs remain until 90d
    old_72h = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
    now_ref = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    metrics_store.log_outreach("reminders", dedup_key="prev1", status="previewed", title_or_preview="Preview item", course_id="python", now=old_72h)
    metrics_store.log_outreach("reminders", dedup_key="sent1", status="sent", title_or_preview="Sent item", course_id="python", now=old_72h)
    conn = metrics_store.connect()
    try:
        metrics_store.prune_retention(conn, now=now_ref)
        conn.commit()
        rows = [r["dedup_key"] for r in conn.execute("SELECT dedup_key FROM outreach_log").fetchall()]
        assert "prev1" not in rows and "sent1" in rows
    finally:
        conn.close()


def test_course_roadmap_onboarding_and_starter_banks(isolated_data):
    import practice
    import tutor_modes

    # Cold course includes course_roadmap + onboarding_trigger even under manual policy (without lh-mode)
    brief = coaching_engine.build_course_brief(None, "math-analysis", section_id="s-1-1")
    roadmap = brief["course_roadmap"]
    assert roadmap["total_units"] >= 5 and roadmap["completed_sections"] == 0
    assert roadmap["onboarding_trigger"] is True
    assert len(roadmap["next_units"]) >= 1 and len(roadmap["cadence"]) == 4

    frame_manual = tutor_modes.coaching_frame("default", "manual", brief)
    assert "Course-Book Onboarding" in frame_manual
    assert "do NOT emit an `lh-mode` block" in frame_manual

    # Both starter courses resolve tracked question banks & flashcards offline (isolated data, no data/guides/)
    for cid in ("interdisciplinary-knowledge", "communication-business"):
        p = practice.package_path(cid, practice.protocol_root())
        assert p and p.is_file(), f"Missing tracked study_package.json for {cid}"
        g = practice.guide(cid, root=practice.protocol_root())
        assert g["state"] == "ready"
        quiz_count = sum(len(u["quiz"]) + sum(len(s["quiz"]) for s in u["sections"]) for u in g["units"])
        card_count = sum(len(u["cards"]) + sum(len(s["cards"]) for s in u["sections"]) for u in g["units"])
        assert quiz_count >= 32 and card_count >= 16


def test_coaching_frame_three_way_onboarding_guard():
    import tutor_modes

    # 1. Cold start -> COLD START diagnostic-first + partial-answer rule
    cold = tutor_modes.coaching_frame(
        "default",
        "ask",
        {"course_roadmap": {"onboarding_trigger": True, "completed_sections": 0}},
    )
    assert "COLD START" in cold
    assert "Partial-answer rule" in cold
    assert "Returning Learner" not in cold

    # 2. Returning learner -> Returning Learner branch (no level-0 reset)
    returning = tutor_modes.coaching_frame(
        "default",
        "ask",
        {"course_roadmap": {"onboarding_trigger": False, "completed_sections": 3}},
    )
    assert "Returning Learner" in returning
    assert "COLD START" not in returning

    # 3. Neutral fallback -> zero progress without onboarding_trigger or empty roadmap
    neutral_zero = tutor_modes.coaching_frame(
        "default",
        "ask",
        {"course_roadmap": {"onboarding_trigger": False, "completed_sections": 0}},
    )
    assert "Returning Learner" not in neutral_zero
    assert "COLD START" not in neutral_zero
    assert "check `course_roadmap` before assuming prior progress" in neutral_zero

    neutral_empty = tutor_modes.coaching_frame("default", "ask", {})
    assert "Returning Learner" not in neutral_empty
    assert "COLD START" not in neutral_empty


def test_turn1_guided_onboarding_vs_diagnostic_and_artifact_bindings():
    import tutor_modes

    assert tutor_modes.resolve_turn1_mode("I want to learn German from zero", 1, "default") == "guided_onboarding"
    assert tutor_modes.resolve_turn1_mode("Give me a diagnostic and full roadmap", 1, "default") == "diagnostic"
    assert tutor_modes.resolve_turn1_mode("1) der Mann", 2, "default") == "default"

    cold_guided = tutor_modes.coaching_frame(
        "default",
        "ask",
        {"course_roadmap": {"onboarding_trigger": True, "completed_sections": 0}},
        course_id="german",
        user_message="Hello I want to learn German from scratch",
        turn_count=1,
    )
    assert "Compact Guided Entry" in cold_guided
    assert "900–1,350 chars" in cold_guided

    turn2_v2 = tutor_modes.coaching_frame(
        "default",
        "ask",
        {"course_roadmap": {"onboarding_trigger": True, "completed_sections": 0}},
        course_id="german",
        user_message="Heute ich lerne Deutsch",
        turn_count=2,
    )
    assert "lh-sim:german-syntax-builder" in turn2_v2
    assert tutor_modes.match_artifact_binding("sql-databases", "WHERE amount = NULL") == "lh-sim:sql-join-explorer"
    assert tutor_modes.match_artifact_binding("python", "mutable list aliasing") == "lh-sim:scope-frame-stepper"
    assert tutor_modes.match_artifact_binding("statistics", "conditional Bayes prior") == "lh-sim:bayes-explorer"
    assert tutor_modes.match_artifact_binding("math-analysis", "function shift domain") == "lh-sim:function-shift-explorer"
    assert tutor_modes.match_artifact_binding("oop-functional-python", "MRO super() diamond") == "lh-sim:mro-dispatch-stepper"
    assert tutor_modes.match_artifact_binding("computer-vision", "conv kernel stride padding") == "lh-sim:conv2d-stepper"
    assert tutor_modes.match_artifact_binding("artificial-intelligence", "A* heuristic MDP") == "lh-sim:search-mdp-stepper"
    assert tutor_modes.match_artifact_binding("cloud-computing", "multi-tier SLA replica") == "lh-sim:cloud-sla-architecture-sim"
    assert tutor_modes.match_artifact_binding("communication-business", "4-ears BATNA feedback") == "lh-sim:comm-framework-studio"
    assert tutor_modes.match_artifact_binding("interdisciplinary-knowledge", "claim evidence warrant") == "lh-sim:argument-evidence-mapper"
