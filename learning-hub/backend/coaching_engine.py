"""Deterministic coaching engine: mode recommendations, timed study steps,
full-feature course awareness, and per-course/cross-course coach briefs.

Zero shadow authority: reads only canonical Learning Protocol/practice/timer/
voice state plus derived telemetry from ``metrics_store``. Never certifies mastery.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import metrics_store
import plan
import practice
import pz_readiness
import service
import tutor_engine
import tutor_modes
import voice_sessions
from course_catalog import COURSE_TITLES, COURSES

COACHING_SETTINGS_SCHEMA = "learning-hub.coaching-settings/v1"
COACHING_DEFAULTS = {"mode_switching": tutor_modes.DEFAULT_SWITCH_POLICY if hasattr(tutor_modes, "DEFAULT_SWITCH_POLICY") else "ask"}
MODE_SWITCH_POLICIES = ("ask", "auto", "manual")
MAX_SETTINGS_BYTES = 16 * 1024

CODING_COURSES = frozenset({"python", "oop-functional-python", "sql-databases"})
PYTHON_WORKSHEET_COURSES = frozenset({
    "python", "oop-functional-python", "statistics", "math-analysis",
    "computer-vision", "artificial-intelligence", "cloud-computing",
})
SCRATCHPAD_WORKSHEET_COURSES = frozenset({"german", "german-c1", "spanish", "interdisciplinary-knowledge", "communication-business"})
SIMULATORS_BY_COURSE = {
    "math-analysis": ["series-ratio-plot", "function-shift-explorer"],
    "statistics": ["bayes-explorer", "distribution-ci-explorer"],
    "computer-vision": ["conv2d-stepper"],
    "sql-databases": ["sql-join-explorer"],
    "python": ["scope-frame-stepper"],
    "oop-functional-python": ["mro-dispatch-stepper", "scope-frame-stepper"],
    "artificial-intelligence": ["search-mdp-stepper"],
    "german": ["german-syntax-builder"],
    "german-c1": ["german-syntax-builder"],
    "spanish": ["german-syntax-builder"],
    "cloud-computing": ["cloud-sla-architecture-sim"],
    "interdisciplinary-knowledge": ["argument-evidence-mapper"],
    "communication-business": ["comm-framework-studio"],
}
DEBATE_HINT_RE = re.compile(
    r"\b(compare|versus|vs\.?|trade-?off|converge|continuity|theorem|proof|hypothesis|fallacy"
    r"|ethics|bias|scalability|availability|negotiation|stakeholder|heuristic|policy|architecture|falsif\w+)\b",
    re.I,
)


def coaching_settings_path() -> Path:
    return practice.tutor_root() / "coaching-settings.json"


def read_coaching_settings() -> dict[str, Any]:
    with practice.STORE_LOCK:
        try:
            raw = practice.read_json(coaching_settings_path(), MAX_SETTINGS_BYTES)
        except (ValueError, OSError, UnicodeError):
            raw = None
        vals = raw.get("settings") if isinstance(raw, dict) and isinstance(raw.get("settings"), dict) else {}
        policy = vals.get("mode_switching") if vals.get("mode_switching") in MODE_SWITCH_POLICIES else COACHING_DEFAULTS["mode_switching"]
        return {"mode_switching": policy}


def update_coaching_settings(payload: Any) -> dict[str, Any]:
    if payload is None:
        return read_coaching_settings()
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    extra = set(payload) - set(COACHING_DEFAULTS)
    if extra:
        raise ValueError(f"Unknown coaching setting: {sorted(extra)[0]}")
    if "mode_switching" in payload and payload["mode_switching"] not in MODE_SWITCH_POLICIES:
        raise ValueError("mode_switching must be one of: ask, auto, manual")
    with practice.STORE_LOCK:
        cur = read_coaching_settings()
        merged = {**cur, **payload}
        practice.atomic_write_json(coaching_settings_path(), {"schema": COACHING_SETTINGS_SCHEMA, "settings": merged})
        return dict(merged)


def recommend_mode(
    metrics: dict[str, Any],
    *,
    weak_areas: dict[str, Any] | None = None,
    voice_signals: dict[str, Any] | None = None,
    section_ctx: dict[str, Any] | None = None,
    current_mode: str = "default",
    mode_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministic 6-tier mode recommendation with 2/5/3-turn hysteresis guards."""
    sec = section_ctx or {}
    course_id = str(metrics.get("course_id") or sec.get("course_id") or "")
    sec_id = str(sec.get("section_id") or "")
    sec_title = str(sec.get("section_title") or "")
    state = mode_state if isinstance(mode_state, dict) else {}
    turns_since = int(state.get("turnsSinceSwitch", 99))
    manual_pin = int(state.get("manualPinTurns", 0))
    dismissed = state.get("dismissed") if isinstance(state.get("dismissed"), dict) else {}

    # Priority decision tree (top-down short circuit):
    target = "default"
    reason = "Balanced default explanation fits this turn."
    trigger = "fallback"

    if sec.get("quick_lookup") is True:
        target = "default"
        reason = "Quick reference request fits direct Normal explanations."
        trigger = "quick_lookup"
    else:
        misses_24h = int(metrics.get("section_consecutive_misses_24h") or 0)
        weak_list = [w for w in ((weak_areas or {}).get("topics") or []) if isinstance(w, dict) and str(w.get("label") or "").lower() == "weak"]
        voice_misc = (voice_signals or {}).get("misconceptions") or []
        voice_doubts = (voice_signals or {}).get("unresolved_doubts") or []

        sec_attempts = int(metrics.get("section_attempts") or 0)
        sec_passed = int(metrics.get("section_passed") or 0)
        ws_runs = int(metrics.get("worksheet_runs_section") or 0)
        ws_passed = int(metrics.get("worksheet_passed_section") or 0)

        if misses_24h >= 2 or weak_list or (voice_misc and sec_attempts == 0):
            target = "coach"
            if misses_24h >= 2:
                reason = f"{misses_24h} recent missed checks on this section — Coach mode debugs one step at a time."
            elif weak_list:
                top = weak_list[0].get("title") or weak_list[0].get("topic_id") or "this topic"
                reason = f"Recorded weak area on {top} — Coach mode targets the exact step where mistakes happen."
            else:
                reason = f"{len(voice_misc)} voice misconception(s) recorded — Coach mode probes your reasoning first."
            trigger = "acute_struggle"
        elif sec_attempts < 2 and sec_passed == 0 and ws_passed == 0:
            target = "guided"
            reason = f"Cold/new section ({sec_attempts} checks recorded) — Guided mode builds step by step with quick checks."
            trigger = "cold_section"
        elif course_id in CODING_COURSES and (sec_passed >= 1 or ws_passed >= 1):
            target = "apply"
            reason = f"Foundations checked ({sec_passed} pass, {ws_passed} passed Worksheet run(s)) — Apply mode sets a runnable task."
            trigger = "coding_ready"
        elif DEBATE_HINT_RE.search(sec_title) or (voice_doubts and len(voice_doubts) >= 2):
            target = "debate"
            reason = "Theorem/comparison focus — Debate mode stress-tests your claim and edge cases."
            trigger = "debate_topic"
        else:
            target = "default"
            reason = "Direct Normal mode fits steady exploration."
            trigger = "fallback"

    blocked_by = None
    if target == current_mode:
        blocked_by = "already_active"
    elif manual_pin > 0:
        blocked_by = f"manual_pin:{manual_pin}"
    elif turns_since < 2:
        blocked_by = f"dwell_cooldown:{turns_since}"
    elif int(dismissed.get(target, 0)) > 0:
        blocked_by = f"dismissed_backoff:{dismissed[target]}"

    return {
        "current_mode": current_mode,
        "recommended_mode": target,
        "should_switch": bool(target != current_mode and blocked_by is None),
        "blocked_by": blocked_by,
        "trigger": trigger,
        "reason": reason[:160],
    }


def _course_features(course_id: str) -> dict[str, Any]:
    lang = "sql" if course_id == "sql-databases" else ("python" if course_id in PYTHON_WORKSHEET_COURSES else "scratchpad")
    return {
        "modes": list(tutor_modes.MODES),
        "allowlisted_actions": list(tutor_modes.ACTION_KINDS),
        "simulators": SIMULATORS_BY_COURSE.get(course_id, []),
        "inline_checks": ["mcq", "numeric", "cloze"],
        "worksheet_language": lang,
        "practice_tools": ["flashcards", "quiz", "rapid_trivia", "mixed_practice", "mock_exam", "exam_sheet_steps"],
        "content_studio_styles": ["analogy", "simpler_words", "step_by_step", "picture", "story", "questions", "exam_answer"],
        "guided_study_loop": ["warm_up", "reading", "deep_dive", "quiz", "summary"],
        "gemini_live": {"prompt_generator": True, "url_ingest_via_ego_lite": True},
    }


def _normalized_pz_summary(pz: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize unit_readiness's public shape and older summary-wrapped responses."""
    if not isinstance(pz, dict):
        return {}
    summary = pz.get("summary")
    if isinstance(summary, dict) and summary:
        out = dict(summary)
    else:
        out = {}
        for key in ("ready_units", "total_units", "eligible_for_exam", "units", "pass_threshold_pct", "min_questions_per_unit"):
            if key in pz:
                out[key] = pz[key]
    units = out.get("units")
    if isinstance(units, list):
        scored = [row.get("unit_avg_pct") for row in units
                  if isinstance(row, dict) and int(row.get("answered_count") or 0) > 0
                  and isinstance(row.get("unit_avg_pct"), (int, float))]
        if scored:
            out["avg_pct"] = round(sum(scored) / len(scored), 1)
    total = out.get("total_units")
    ready = out.get("ready_units")
    if isinstance(total, (int, float)) and total > 0 and isinstance(ready, (int, float)):
        out["readiness_pct"] = round((ready / total) * 100.0, 1)
    return out


def generate_timed_steps(
    course_id: str,
    metrics: dict[str, Any],
    *,
    section_id: str | None = None,
    section_title: str | None = None,
    due_cards: int = 0,
    weak_areas: dict[str, Any] | None = None,
    voice_signals: dict[str, Any] | None = None,
    pz_summary: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build deterministic time-boxed study steps tailored to the learner's live evidence."""
    steps: list[dict[str, Any]] = []
    idx = 1
    pz_summary = _normalized_pz_summary(pz_summary)

    if due_cards > 0:
        mins = max(5, min(15, round(due_cards * 0.6)))
        steps.append({
            "step": idx,
            "kind": "review_flashcards",
            "title": f"Clear {due_cards} due flashcard(s) in Practice",
            "duration_minutes": mins,
            "action": {"kind": "review_flashcards", "label": f"Review {due_cards} flashcards", "params": {"scope": f"section:{section_id}" if section_id else "course"}},
            "reason": "SM-2 cards due today prevent memory decay before learning new rules.",
        })
        idx += 1

    if section_id:
        sec_label = section_title or section_id
        steps.append({
            "step": idx,
            "kind": "read_study",
            "title": f"Read Study section: {sec_label}",
            "duration_minutes": 20 if int(metrics.get("section_attempts") or 0) == 0 else 10,
            "action": {"kind": "open_tab", "label": "Open Study section", "params": {"tab": "study"}},
            "reason": "Anchor definitions, formulas, and common traps in Study before drilling.",
        })
        idx += 1

    if course_id in CODING_COURSES or course_id in PYTHON_WORKSHEET_COURSES:
        lang = "sql" if course_id == "sql-databases" else "python"
        steps.append({
            "step": idx,
            "kind": "worksheet_drill",
            "title": f"Run one {lang.upper()} trace or check in Worksheet",
            "duration_minutes": 15,
            "action": {"kind": "open_worksheet", "label": f"Open {lang.upper()} Worksheet", "params": {"section_id": section_id or "s-1-1", "language": lang}},
            "reason": "Direct execution checks whether your mental trace matches actual runtime output.",
        })
        idx += 1
    elif course_id in SCRATCHPAD_WORKSHEET_COURSES and section_id:
        steps.append({
            "step": idx,
            "kind": "worksheet_drill",
            "title": f"Draft a structured response on {section_title or section_id} in Scratchpad",
            "duration_minutes": 12,
            "action": {"kind": "open_worksheet", "label": "Open Scratchpad", "params": {"section_id": section_id, "language": "scratchpad"}},
            "reason": "Drafting a complete argument or clause example without hints reveals structural blind spots.",
        })
        idx += 1

    voice_count = int((voice_signals or {}).get("count") or 0)
    open_doubts = len((voice_signals or {}).get("unresolved_doubts") or [])
    if course_id in ("german", "german-c1", "spanish") or open_doubts > 0 or voice_count == 0:
        steps.append({
            "step": idx,
            "kind": "gemini_live",
            "title": f"10–15 min Gemini Live oral drill on {section_title or COURSE_TITLES.get(course_id, course_id)}, then paste chat link back",
            "duration_minutes": 15,
            "action": {"kind": "copy_gemini_prompt", "label": "Copy Gemini Live prompt", "params": {"section_id": section_id or "s-1-1"}},
            "reason": f"{open_doubts} open voice doubt(s) to resolve" if open_doubts else "Explaining concepts aloud reveals gaps reading hides.",
        })
        idx += 1

    weak_topics = [w for w in ((weak_areas or {}).get("topics") or []) if isinstance(w, dict) and str(w.get("label") or "").lower() in ("weak", "watch")]
    if weak_topics and idx <= 4:
        top = weak_topics[0].get("title") or weak_topics[0].get("topic_id") or "Weak spot"
        steps.append({
            "step": idx,
            "kind": "practice_drill",
            "title": f"Targeted drill on {top}",
            "duration_minutes": 15,
            "action": {"kind": "start_quiz", "label": "Quiz weak spot", "params": {"section_id": section_id or "s-1-1"}},
            "reason": f"{weak_topics[0].get('why') or 'Recorded misses prioritize targeted retrieval.'}",
        })
        idx += 1
    elif pz_summary and (pz_summary.get("units_total") or pz_summary.get("readiness_pct") is not None) and idx <= 4:
        steps.append({
            "step": idx,
            "kind": "mock_exam_drill",
            "title": "Run a timed Mock Exam checkpoint",
            "duration_minutes": 20,
            "action": {"kind": "start_mock_exam", "label": "Start mock exam", "params": {"timed": True}},
            "reason": "Timed mixed retrieval prepares you for Syntea cycle quizzes and exam admission (80% threshold).",
        })

    return steps[:4]


def _build_course_roadmap(
    course_id: str,
    outline: dict[str, Any] | None,
    metrics: dict[str, Any],
    pz: dict[str, Any] | None,
    completed_sections: set[str],
) -> dict[str, Any]:
    units = [u for u in ((outline or {}).get("units") or []) if isinstance(u, dict)]
    total_secs = sum(len(u.get("sections") or []) for u in units)
    default_mode = "apply" if course_id in CODING_COURSES else "guided"
    next_units: list[dict[str, Any]] = []
    for u in units:
        secs = [s for s in (u.get("sections") or []) if isinstance(s, dict) and s.get("id")]
        unread = [s for s in secs if s.get("id") not in completed_sections]
        if unread and len(next_units) < 3:
            first = unread[0]
            num = str(first.get("number") or "").strip()
            ttl = str(first.get("title") or "").strip()
            sec_label = f"{num} · {ttl}" if num and ttl else (ttl or str(first.get("id") or ""))
            next_units.append({
                "unit_id": u.get("id"),
                "title": u.get("title") or u.get("id"),
                "first_section_number": num,
                "first_section_label": sec_label,
                "recommended_mode": default_mode,
            })
    pz_summary = _normalized_pz_summary(pz)
    pz_pct = pz_summary.get("readiness_pct")
    if pz_pct is None and isinstance(pz_summary.get("avg_pct"), (int, float)):
        pz_pct = pz_summary.get("avg_pct")
    return {
        "total_units": len(units),
        "total_sections": total_secs,
        "completed_sections": len(completed_sections),
        "pz_pct": pz_pct,
        "next_units": next_units,
        "cadence": [
            "1. Read & Time (Study)",
            "2. Interactive Tutor Check/Worksheet",
            "3. Practice MCQ & 80% PZ",
            "4. Scheduled Review (SRS)",
        ],
        "onboarding_trigger": (
            int(metrics.get("check_attempts_total") or 0) == 0
            and float(metrics.get("focus_minutes_7d") or 0.0) <= 0.0
            and len(completed_sections) == 0
        ),
    }


def build_course_brief(
    hub,
    course_id: str,
    *,
    section_id: str | None = None,
    current_mode: str = "default",
    mode_state: dict[str, Any] | None = None,
    max_chars: int = 6000,
) -> dict[str, Any]:
    """Unified telemetry, course feature awareness, mode recommendation, and timed coaching brief."""
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    metrics = metrics_store.get_course_metrics(course_id, section_id=section_id)
    sets = practice.list_sets(course_id)
    due_cards = int((sets or {}).get("due_count") or 0)
    weak = tutor_engine.weak_areas(hub, course_id=course_id) if hub is not None else {"topics": [], "proposals": []}
    voice = voice_sessions.recent_for_tutor(course_id, max_sessions=2)
    try:
        pz = pz_readiness.unit_readiness(course_id)
    except Exception:
        pz = {"units": [], "summary": {}}
    exam_date = plan.exam_date(course_id)

    completed_sections: set[str] = set()
    if hub is not None:
        try:
            rec = hub.resume(course_id) or {}
            comp = (rec.get("progress") or {}).get("completed_sections")
            if isinstance(comp, (list, set, tuple)):
                completed_sections = {str(x) for x in comp if isinstance(x, str)}
        except Exception:
            pass

    sec_title = ""
    outline = None
    try:
        outline = service.course_outline(course_id)
        for u in (outline.get("units") or []):
            for s in (u.get("sections") or []):
                if s.get("id") == section_id:
                    sec_title = s.get("title") or ""
                    break
    except Exception:
        pass

    roadmap = _build_course_roadmap(course_id, outline, metrics, pz, completed_sections)

    rec_mode = recommend_mode(
        metrics,
        weak_areas=weak,
        voice_signals=voice,
        section_ctx={"course_id": course_id, "section_id": section_id, "section_title": sec_title},
        current_mode=current_mode,
        mode_state=mode_state,
    )
    steps = generate_timed_steps(
        course_id,
        metrics,
        section_id=section_id,
        section_title=sec_title,
        due_cards=due_cards,
        weak_areas=weak,
        voice_signals=voice,
        pz_summary=pz,
    )
    brief = {
        "course_id": course_id,
        "course_title": COURSE_TITLES.get(course_id, course_id),
        "section_id": section_id,
        "section_title": sec_title,
        "coaching_settings": read_coaching_settings(),
        "metrics": metrics,
        "due_flashcards": due_cards,
        "exam_date": exam_date,
        "pz_summary": _normalized_pz_summary(pz),
        "weak_topics": [
            {"topic_id": t.get("topic_id"), "title": t.get("title"), "label": t.get("label"), "score": t.get("score"), "why": t.get("why")}
            for t in (weak.get("topics") or [])[:4] if isinstance(t, dict)
        ],
        "voice_signals": {
            "count": voice.get("count", 0),
            "unresolved_doubts": (voice.get("unresolved_doubts") or [])[:4],
            "misconceptions": (voice.get("misconceptions") or [])[:4],
            "formulas_struggled": (voice.get("formulas_struggled") or [])[:4],
        },
        "recommended_mode": rec_mode,
        "timed_steps": steps,
        "course_roadmap": roadmap,
        "available_tools": _course_features(course_id),
    }
    encoded = json.dumps(brief, ensure_ascii=False)
    if len(encoded) > max_chars:
        brief["weak_topics"] = brief["weak_topics"][:2]
        brief["voice_signals"]["unresolved_doubts"] = brief["voice_signals"]["unresolved_doubts"][:2]
        brief["voice_signals"]["misconceptions"] = brief["voice_signals"]["misconceptions"][:2]
        brief["timed_steps"] = brief["timed_steps"][:3]
    return brief


def build_cross_course_brief(hub=None, *, max_chars: int = 6000) -> dict[str, Any]:
    """Cross-course summary for learning-hub-conductor and learning-hub-study-coach."""
    overview = metrics_store.get_overview_metrics()
    ranked: list[dict[str, Any]] = []
    for cid in COURSES:
        cm = overview["courses"].get(cid, {})
        due = int((practice.list_sets(cid) or {}).get("due_count") or 0)
        voice = voice_sessions.recent_for_tutor(cid, max_sessions=1)
        weak = tutor_engine.weak_areas(hub, course_id=cid) if hub is not None else {"topics": []}
        weak_count = sum(1 for t in (weak.get("topics") or []) if isinstance(t, dict) and str(t.get("label") or "").lower() == "weak")
        edate = plan.exam_date(cid)
        urgency = due * 2 + weak_count * 5 + len(voice.get("unresolved_doubts") or []) * 3 + (10 if edate else 0)
        ranked.append({
            "course_id": cid,
            "title": COURSE_TITLES.get(cid, cid),
            "focus_minutes_7d": cm.get("focus_minutes_7d", 0.0),
            "due_flashcards": due,
            "weak_topics_count": weak_count,
            "open_voice_doubts": len(voice.get("unresolved_doubts") or []),
            "exam_date": edate,
            "urgency": urgency,
        })
    ranked.sort(key=lambda r: (r["urgency"], -r["focus_minutes_7d"]), reverse=True)
    out = {
        "updated_at": overview["updated_at"],
        "total_focus_minutes_7d": overview["total_focus_minutes_7d"],
        "total_check_attempts": overview["total_check_attempts"],
        "total_worksheet_runs": overview["total_worksheet_runs"],
        "priority_courses": ranked[:6],
    }
    if len(json.dumps(out, ensure_ascii=False)) > max_chars:
        out["priority_courses"] = out["priority_courses"][:4]
    return out
