"""Deterministic coaching engine: mode recommendations, timed study steps,
full-feature course awareness, and per-course/cross-course coach briefs.

Zero shadow authority: reads only canonical Learning Protocol/practice/timer/
voice state plus derived telemetry from ``metrics_store``. Never certifies mastery.
"""
from __future__ import annotations

from datetime import timedelta
import json
import logging
import re
import sqlite3
from pathlib import Path
from typing import Any

import metrics_store
import project_studio
import render_sims
import plan
import practice
import pz_readiness
import service
import tutor_engine
import tutor_modes
import voice_sessions
import worksheet_runtime
from course_catalog import ASSESSMENT_FORMATS, COURSE_TITLES, COURSES

COACHING_SETTINGS_SCHEMA = "learning-hub.coaching-settings/v1"
COACHING_DEFAULTS = {"mode_switching": tutor_modes.DEFAULT_SWITCH_POLICY if hasattr(tutor_modes, "DEFAULT_SWITCH_POLICY") else "ask"}
MODE_SWITCH_POLICIES = ("ask", "auto", "manual")
MAX_SETTINGS_BYTES = 16 * 1024

CODING_COURSES = frozenset({"python", "oop-functional-python", "sql-databases"})
PYTHON_WORKSHEET_COURSES = frozenset({
    "python", "oop-functional-python", "statistics", "math-analysis",
    "computer-vision", "artificial-intelligence", "cloud-computing", "research-methods",
})
SCRATCHPAD_WORKSHEET_COURSES = frozenset({"german", "german-c1", "spanish", "interdisciplinary-knowledge", "communication-business"})
SIMULATORS_BY_COURSE = {
    "math-analysis": ["sequence-tolerance", "absolute-distance-line", "series-ratio-plot", "function-shift-explorer"],
    "statistics": ["bayes-explorer", "distribution-ci-explorer"],
    "computer-vision": ["conv2d-stepper"],
    "sql-databases": ["sql-join-explorer"],
    "python": ["scope-frame-stepper"],
    "oop-functional-python": ["mro-dispatch-stepper", "scope-frame-stepper"],
    "artificial-intelligence": ["search-mdp-stepper", "bayes-explorer"],
    "german": ["german-syntax-builder"],
    "german-c1": ["german-syntax-builder"],
    "spanish": ["spanish-contrast-lab"],
    "cloud-computing": ["cloud-sla-architecture-sim"],
    "research-methods": ["argument-evidence-mapper", "bayes-explorer"],
    "interdisciplinary-knowledge": ["argument-evidence-mapper"],
    "communication-business": ["comm-framework-studio", "argument-evidence-mapper"],
}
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
    sec_id = str(sec.get("section_id") or ((metrics.get("evidence") or {}).get("scope") or {}).get("section_id") or "")
    state = mode_state if isinstance(mode_state, dict) else {}
    intent = sec.get("intent")
    turns_since = int(state.get("turnsSinceSwitch", 99))
    manual_pin = int(state.get("manualPinTurns", 0))
    dismissed = state.get("dismissed") if isinstance(state.get("dismissed"), dict) else {}

    # Priority decision tree (top-down short circuit):
    target = "default"
    reason = "Balanced default explanation fits this turn."
    trigger = "fallback"

    if sec.get("quick_lookup") is True:
        reason, trigger = "A focused question calls for a direct answer.", "quick_lookup"
    elif intent == "walkthrough":
        reason, trigger = "The learner requested a worked explanation.", "requested_walkthrough"
    elif intent == "planning":
        target, reason, trigger = "guided", "The learner requested help choosing a study path.", "requested_plan"
    else:
        misses = int(metrics.get("section_consecutive_misses_24h") or 0)
        attempts = int(metrics.get("section_attempts") or 0)
        correct = int(metrics.get("section_passed") or 0)
        independent = (metrics.get("evidence") or {}).get("independent_checks")
        independent_correct = independent["correct"] if independent is not None else correct
        weak = next((row for row in (weak_areas or {}).get("topics", [])
                     if row.get("label") == "weak" and _objective_matches(row, sec_id, sec.get("topic_id"))), None)
        if misses >= 2 or intent == "stalled":
            target, trigger = "coach", "acute_struggle"
            reason = (f"{misses} recent missed checks on this section suggest a worked step and a fresh attempt."
                      if misses >= 2 else "The learner reported being stuck on this step.")
        elif weak and not correct:
            target, trigger = "coach", "objective_weakness"
            reason = f"Recorded difficulty on {weak.get('title') or 'this objective'} calls for one targeted check."
        elif intent in _ACTIVITY_INTENTS or intent == "practice" or sec.get("practice_in_chat"):
            target, reason, trigger = "apply", "The learner asked to practise the current objective.", "requested_practice"
        elif intent == "beginner":
            target, reason, trigger = "guided", "The learner is starting this topic and may benefit from a first example.", "cold_section"
        elif course_id in CODING_COURSES and independent_correct:
            target, trigger = "apply", "coding_ready"
            reason = f"{independent_correct} correct independent check(s) support a small application task."
        elif intent == "debate":
            target, reason, trigger = "debate", "The learner requested a comparison or debate.", "requested_debate"
        elif not intent and sec_id and attempts < 2 and correct == 0:
            target, reason, trigger = "guided", "A new section may benefit from a small first check.", "cold_section"

    blocked_by = None
    if current_mode not in (tutor_modes.AUTO, tutor_modes.DEFAULT):
        blocked_by = "learner_selected"
    elif target == current_mode:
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


_LOGGER = logging.getLogger(__name__)
_EVIDENCE_ERRORS = (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error)
_UNIT0_PREFIXES = {
    "math-analysis": "P",
    "computer-vision": "CV",
    "statistics": "S",
    "artificial-intelligence": "AI",
    "german": "DE",
    "python": "PY",
    "cloud-computing": "CC",
    "oop-functional-python": "OOP",
    "sql-databases": "SQL",
    "german-c1": "DEC",
    "spanish": "ES",
    "research-methods": "RM",
    "interdisciplinary-knowledge": "IK",
    "communication-business": "CB",
}
_LANGUAGE_COURSES = frozenset({"german", "german-c1", "spanish"})
_INTENT_PATTERNS = tuple((intent, re.compile(pattern, re.I)) for intent, pattern in (
    ("mock", r"\b(mock exam|timed mock|prüfungssimulation|simulacro de examen)\b"),
    ("voice", r"\b(gemini live|spoken practice|oral drill|mündlich üben|práctica oral)\b"),
    ("worksheet", r"\b(worksheet|scratchpad|arbeitsblatt|hoja de ejercicios)\b"),
    ("project", r"\b(project studio|projektstudio|estudio de proyectos|"
                r"(?:example|good|real[- ]?world|mini[- ]?|small|hands[- ]?on|practice|coding|applied)?\s*project\s+(?:idea|example|for\b|on\b|using\b|with\b|to\b)|"
                r"(?:build|start|open|suggest|design|give me|show me|work on|recommend)\s+(?:an?\s+)?(?:example\s+(?:of\s+)?(?:an?\s+)?)?(?:good\s+|mini[- ]?|small\s+|hands[- ]?on\s+|real[- ]?world\s+|practice\s+|applied\s+)?project)\b"),
    ("guided", r"\b(guided study|study loop|geführtes lernen|estudio guiado)\b"),
    ("recall", r"\b(flashcards|flash cards|lernkarten|tarjetas)\b"),
    ("quiz", r"\b(quiz me|practice question|exam.style question|test me|prüfungsfrage|übungsfrage|pregunta de práctica|pregunta de examen)\b"),
    ("walkthrough", r"\b(?:explain(?: to me| me)? how to (?:solve|calculate|work out)|"
                    r"show me how (?:to|(?:I|we) (?:would|can|could|should)) (?:find|solve|calculate|derive|work out)|"
                    r"walk me through (?:the |this |a )?(?:solution|calculation|problem)|"
                    r"(?:show|give|write)(?: me)? (?:the |a )?(?:full |worked |step.by.step )(?:solution|calculation)|"
                    r"erklär(?:e)? mir (?:die lösung|wie (?:man|ich).{0,36}lös)|explícame cómo (?:resolver|calcular))\b"),
    ("stalled", r"\b(i(?:[’']m| am) (?:stuck|confused)|i (?:don[’']t|do not) understand|"
     r"(?:help me|i need help to) understand|where my reasoning (?:went wrong|needs attention)|"
     r"bin (?:festgefahren|blockiert)|ich komme nicht weiter|verstehe .* nicht|hilf mir,? .* zu verstehen|"
     r"estoy atascad[oa]|no entiendo|no sé cómo seguir|ayúdame a entender)\b"),
    ("planning", r"\b(what (?:should|can) (?:i|we) (?:do|practi[cs]e|work on) next|what(?:.s| is) next|guide (?:my|this) (?:study )?session|was (?:soll|kann) ich als nächstes|qué (?:hago|practico) (?:ahora|después)|start(?:ing)? from (?:zero|scratch)|from (?:zero|scratch)|how (?:do i|to) (?:learn|study) (?:the|this) course|study plan|roadmap|syllabus|diagnostic|von null|lernplan|desde cero|plan de estudio|diagnóstico)\b"),
    ("debate", r"\b(debate|debattiere|debate conmigo)\b"),
))
_CHAT_ONLY = re.compile(
    r"\b(?:(?:stay|keep (?:it|this)|practi[cs]e|continue|work|help me) (?:here|in (?:this |the )?chat)|"
    r"(?:only|just) (?:in|here in) (?:this |the )?chat|nur (?:hier|im chat)|solo (?:aquí|en (?:este |el )?chat))\b", re.I)
_DECLINE = re.compile(
    r"\b(?:no|without|decline|skip|avoid|do not|don[’']t|not|kein\w*|ohne|nicht|sin|rechazo)"
    r"(?:\s+(?:want|need|wish|to|use|open|start|take|do|give|me|a|an|any|the|"
    r"quiero|usar|hacer|un[ao]?|las?|los?|ein\w*|das|die|den))*\s*$", re.I)
_ACTIVITY_INTENTS = frozenset({"mock", "voice", "worksheet", "project", "guided", "recall", "quiz"})
_QUESTION_OPENING = r"what|why|how|which|when|where|was|warum|wie|wann|wo|welch\w*|¿?(?:qué|cómo|cuándo|cuál|dónde|por qué)"
_QUICK_QUESTION = re.compile(rf"^(?:{_QUESTION_OPENING})\b", re.I)
_QUICK = re.compile(rf"^(?:{_QUESTION_OPENING}|define|explain|definiere|erkläre|explica)\b", re.I)
_ACTIVITY_LOOKUP = re.compile(r"^(?:what (?:is|are|does|do)|define|was (?:ist|sind|bedeutet)|[¿]?qué (?:es|son|significa))\b", re.I)
_BEGINNER_REQUEST = re.compile(
    r"\b(?:i(?:[’']m| am) (?:new to|(?:a |an )?(?:complete )?beginner)|teach me the basics|"
    r"ich bin (?:neu (?:in|im|bei)|anfänger(?:in)?)|ich fange (?:gerade )?erst an|erklär(?:e)? mir die grundlagen|"
    r"soy (?:nuevo|nueva|principiante)|acabo de empezar|enséñame lo básico)\b", re.I)
_FOUNDATION_REQUEST = re.compile(
    r"\b(?:from (?:scratch|zero)|start (?:at|with) the (?:very )?(?:beginning|basics|foundations)|"
    r"(?:complete|absolute|total) beginner|(?:i(?:[’']ve| have) )?never (?:studied|learned|learnt|used|written|programmed)\b|"
    r"i (?:don[’']t|do not) know (?:any|the) (?:math|basics|notation|symbols?)|"
    r"(?:i (?:feel|am)|i[’']m) rusty|i(?:[’']ve| have) forgotten|i can never remember|"
    r"i(?:[’']m| am) just starting|ich fange gerade an|"
    r"(?:take|go) (?:one step|a step) back|(?:can we|let[’']s) back up|start at the very beginning|"
    r"(?:ich fange )?von null|ganz von vorn|von grund auf|noch nie (?:gelernt|benutzt)|"
    r"desde cero|desde el principio|nunca (?:he )?(?:estudiado|usado|aprendido))\b", re.I)
_DIRECT_DEPTH = re.compile(
    r"\b(?:skip (?:the )?(?:basics|warm[- ]?up|intro(?:duction)?|beginner (?:examples|explanation))|"
    r"go straight to (?:the )?(?:proof|formal|derivation)|"
    r"(?:use|give|show)(?: me)? (?:the )?(?:formal definition|rigorous proof) (?:now|directly)|"
    r"überspring(?:e|en)? die grundlagen|direkt (?:zum beweis|zur formalen definition)|"
    r"(?:omite|sáltate) (?:lo básico|la introducción)|directo a la definición formal)\b", re.I)
_PLANNING_DELIVERABLE = re.compile(r"\b(?:study plan|roadmap|syllabus|lernplan|plan de estudio)\b", re.I)


def teaching_depth(message, prior_rows=()):
    """Use explicit learner pacing and recent learner turns in this conversation."""
    if _PLANNING_DELIVERABLE.search(message) or tutor_modes.EXPLICIT_DIAGNOSTIC_RE.search(message):
        return None

    def request(text):
        if not isinstance(text, str):
            return None
        if _DIRECT_DEPTH.search(text):
            return "direct"
        if _BEGINNER_REQUEST.search(text) or _FOUNDATION_REQUEST.search(text):
            return "foundations"
        return None

    if depth := request(message):
        return depth
    recent = [row.get("content") for row in prior_rows if isinstance(row, dict) and row.get("role") == "user"][-4:]
    return next((depth for text in reversed(recent) if (depth := request(text))), None)


_PRACTICE_REQUEST = re.compile(
    r"\b(?:(?:give|set|prepare|offer) me (?:(?:an?|one|some|another|new|fresh|short|brief|small|course[- ]grounded|in[- ]chat) ){0,4}"
    r"(?:practi[cs]e|check|exercise|drill|task|problem)|(?:let[’']s|let us|help me|(?:can|could) we|i (?:want|would like) to) practi[cs]e|quiz me|"
    r"(?:(?:gib|stell) mir|(?:kannst|könntest) du mir) (?:bitte )?(?:noch )?(?:ein(?:e|en)? )?(?:kurz(?:e|en)? |neu(?:e|en)? )?(?:übung|aufgabe|verständnischeck)|"
    r"ich möchte .* üben|lass uns .* üben|hilf mir(?:,? hier)? (?:zu )?üben|"
    r"(?:dame|ponme|propónme|(?:puedes|podrías) (?:darme|ponerme|proponerme)) (?:una? |otr[ao] )?(?:breve |nuev[ao] )?(?:ejercicio|práctica|actividad)|"
    r"(?:quiero|ayúdame a|vamos a) practicar)\b", re.I)


def turn_intent(message):
    line = message.strip()
    if _CHAT_ONLY.search(line):
        return "in_chat"
    # A declined activity must never generate an invitation to open it. Use the
    # activity's own clause so "skip the mock; give me flashcards" still works.
    clauses = re.split(r"[.,;!?\n]|\b(?:but|instead|aber|sondern|pero)\b", line, flags=re.I)
    short = "\n" not in line and len(line) <= 220
    factual_question = short and any(
        _QUICK_QUESTION.match(question.strip()) for question in re.findall(r"[^.!?]+\?", line)
    )
    declined = False
    for intent, pattern in _INTENT_PATTERNS:
        for clause in clauses:
            for match in pattern.finditer(clause):
                if intent in _ACTIVITY_INTENTS:
                    if _DECLINE.search(clause[:match.start()]) or re.match(
                        r"\s+(?:please\s+)?(?:isn't wanted|nicht\b|not now\b)", clause[match.end():], re.I
                    ):
                        declined = True
                        continue
                    if _ACTIVITY_LOOKUP.match(clause.strip()):
                        return "lookup"
                if declined and intent not in _ACTIVITY_INTENTS:
                    return "in_chat"
                if intent == "stalled" and factual_question:
                    continue
                return intent
    if declined:
        return "in_chat"
    if factual_question:
        return "lookup"
    if _PRACTICE_REQUEST.search(line):
        return "practice"
    if _BEGINNER_REQUEST.search(line):
        return "beginner"
    if short and ("?" in line or _QUICK.match(line)):
        return "lookup"
    return "teaching" if line else ""


def _objective_matches(row, section_id, topic_id):
    if section_id:
        return row.get("practice_scope") == f"section:{section_id}" or row.get("topic_id") == section_id
    return bool(topic_id and row.get("topic_id") == topic_id)


def _course_features(course_id, *, outline, section, unit, history, due=None, voice_online=False,
                     tool_grants=None, hub=None, intent=""):
    # This route is the native renderer. Other coaching consumers can request a plan
    # but only a verified course grant allows a model to offer course MCP tools.
    granted = tool_grants is None or f"@learning-hub:{course_id}" in tool_grants
    language = ("sql" if course_id == "sql-databases" else "python" if course_id in PYTHON_WORKSHEET_COURSES
                else "scratchpad")
    foundation = next((u for u in (outline or {}).get("units", []) if u.get("id") == "unit-0-foundations"), None)
    source = (outline or {}).get("source")
    bound = bool(granted and source and section and unit)
    assessment = []
    mock_eligibility = None
    if granted:
        try:
            assessment = list(ASSESSMENT_FORMATS.get(course_id, ()))
            if intent == "mock" and "timed-exam" in assessment:
                mock_eligibility = (practice.mixed_eligibility(course_id, hub=hub) if history else
                                    {"status": "history-disabled", "practised_topics": None, "needed": 2})
        except _EVIDENCE_ERRORS:
            _LOGGER.warning("Tutor assessment availability could not be resolved", exc_info=True)
    actions = {"open_tab", "start_timer", "open_end_session"}
    if history:
        actions.add("show_weak_areas")
    if bound:
        actions.update({"open_section", "open_guided_study", "run_worked_solution", "run_exam_exercise"})
        if worksheet_runtime.available(language):
            actions.add("open_worksheet")
        try:
            index = practice.guide(course_id)
            if index["state"] == "ready" and practice.scope_items(index, f"section:{section['id']}", "quiz")[0]:
                actions.update({"start_quiz", "start_trivia"})
        except _EVIDENCE_ERRORS:
            _LOGGER.warning("Tutor practice availability could not be resolved", exc_info=True)
        if voice_online and (course_id in _LANGUAGE_COURSES or "oral-assignment" in assessment):
            actions.update({"copy_gemini_prompt", "open_voice_import"})
        if course_id in project_studio.TEMPLATES:
            actions.add("open_project_studio")
    if bound and "timed-exam" in assessment:
        actions.add("start_exam_steps")
    if (mock_eligibility or {}).get("status") == "ready":
        actions.update({"start_mock_exam", "start_mixed_practice"})
    if due and granted:
        actions.add("review_flashcards")
    return {
        "teaching_styles": ["analogy", "simpler_words", "step_by_step", "picture", "story", "questions", "exam_answer"],
        "allowlisted_actions": sorted(actions),
        # Offline controls teach the user's example without reading a lesson.
        "simulators": [sim for sim in SIMULATORS_BY_COURSE.get(course_id, []) if sim in render_sims.SIM_IDS] if granted else [],
        "inline_checks": ["mcq", "numeric", "cloze"],
        "worksheet_language": language if "open_worksheet" in actions else None,
        "assessment": assessment,
        "mock_eligibility": mock_eligibility,
        "course_tool_granted": granted,
        "foundation_anchor": ({"unit_id": foundation["id"], "section_pattern": f"{_UNIT0_PREFIXES.get(course_id, 'U')}0.*",
                               "first_section_id": next((x["id"] for x in foundation.get("sections", []) if x.get("id")), None)}
                              if granted and foundation else None),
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
    due_cards: int | None = None,
    weak_areas: dict[str, Any] | None = None,
    voice_signals: dict[str, Any] | None = None,
    pz_summary: dict[str, Any] | None = None,
    capabilities: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Plan only activities that resolve against this course and section."""
    actions = set((capabilities or {}).get("allowlisted_actions", ()))
    title = section_title or COURSE_TITLES[course_id]
    steps = []

    def add(kind, name, minutes, action, label, params, reason):
        if action in actions:
            steps.append({"step": len(steps) + 1, "kind": kind, "title": name, "duration_minutes": minutes,
                          "action": {"kind": action, "label": label, "params": params}, "reason": reason})

    if due_cards:
        add("review_flashcards", f"Review {due_cards} available flashcards", max(5, min(15, round(due_cards * 0.6))),
            "review_flashcards", "Review flashcards", {"scope": f"section:{section_id}" if section_id else "course"},
            "Retrieve the idea before revealing each answer.")
    if section_id:
        params = {"section_id": section_id}
        add("read_study", f"Read {title}", 10 if metrics.get("section_attempts") else 20, "open_section",
            "Open Study section", params, "Check the definition and follow one worked example.")
        if course_id in CODING_COURSES:
            language = capabilities["worksheet_language"] if capabilities else None
            add("worksheet_drill", f"Predict and check one {str(language).upper()} result", 15, "open_worksheet",
                "Open Worksheet", {**params, "language": language}, "Compare your prediction with the actual output.")
        if any(w.get("practice_scope") == f"section:{section_id}" for w in (weak_areas or {}).get("topics", [])):
            add("practice_drill", f"Try a fresh question on {title}", 10, "start_quiz", "Try a quiz question",
                params, "Check current understanding with a different example.")
    elif (capabilities or {}).get("foundation_anchor"):
        add("read_study", f"Choose one open topic in {title}", 15, "open_tab", "Open Study",
            {"tab": "study"}, "Select a topic and identify the first example you want to work through.")
    return steps[:4]


def _suggest_activity(brief, intent, available):
    """Pick one feasible next step from evidence scoped to the selected lesson."""
    if intent not in {"planning", "stalled", "teaching"} or not brief.get("section_id"):
        return None, None
    metrics = brief.get("metrics") or {}
    missed = metrics.get("section_consecutive_misses_24h") or 0
    if missed >= 2:
        reason = f"The last {missed} checks in this section were missed. Try a fresh example after the worked step."
        if brief["course_id"] in CODING_COURSES and "open_worksheet" in available:
            return "worksheet", reason
        if "start_quiz" in available:
            return "quiz", reason
    if intent != "planning":
        return None, None
    due = brief.get("due_flashcards") or 0
    if due > 0 and "review_flashcards" in available:
        return "recall", f"{due} previously studied card{'s are' if due != 1 else ' is'} due in this section."
    title = brief.get("section_title") or ""
    if "copy_gemini_prompt" in available and re.search(
            r"speaking|spoken|pronunciation|conversation|oral|mündlich|diskussion|vortrag|aussprache|expresión oral", title, re.I):
        return "voice", "This objective calls for speaking. An oral response can provide evidence that writing alone cannot."
    if "open_project_studio" in available and "portfolio" in (brief.get("available_tools") or {}).get("assessment", []):
        return "project", "This course assesses work you produce. Develop one part of the current objective and check it against its rubric."
    evidence = metrics.get("evidence") or {}
    assisted = (evidence.get("confirmed_protocol") or {}).get("assisted_attempts") or {}
    independent = (evidence.get("confirmed_protocol") or {}).get("independent_attempts") or {}
    if assisted.get("attempts") and not independent.get("correct") and "start_quiz" in available:
        return "quiz", "You practised this objective with support. A new question can show what you can do independently."
    if "open_guided_study" in available and not metrics.get("section_attempts"):
        return "guided", "You have not tested this section yet. Guided study walks through warm-up, reading, discussion, and a quick check."
    return None, None


def choose_handoff(brief, intent, *, auto=False):
    """Offer one validated activity. Every workspace handoff requires acceptance."""
    tools = brief.get("available_tools") or {}
    section_id = brief.get("section_id")
    choices = {
        "worksheet": ("open_worksheet", "Worksheet", "Compare your prediction or draft against the specified result."),
        "project": ("open_project_studio", "Project Studio", "State one observable acceptance criterion for your project."),
        "voice": ("copy_gemini_prompt", "Gemini Live speaking practice", "Give an original response aloud and return the Gemini chat link with feedback on it."),
        "quiz": ("start_quiz", "Practice quiz", "Solve a fresh item independently and explain your reasoning."),
        "mock": ("start_mock_exam", "Timed practice exam", "Submit a complete paper within its stated time limit."),
        "recall": ("review_flashcards", "Flashcard review", "Recall each answer before revealing it and record your review."),
        "guided": ("open_guided_study", "Guided study", "Work through warm-up, reading, tutor deep dive, quiz, and summary for this section."),
    }
    reason = "You requested this activity for your current learning goal."
    source = "requested"
    if intent not in choices:
        if not auto:
            return None
        intent, reason = _suggest_activity(brief, intent, tools.get("allowlisted_actions", ()))
        if intent is None:
            return None
        source = "recommended"
    kind, label, success = choices[intent]
    if intent == "worksheet" and brief.get("course_id") == "communication-business":
        success = "Name the audience and purpose, then draft a message that makes the reader's next action clear."
    if kind not in tools.get("allowlisted_actions", []):
        return None
    params = {"section_id": section_id} if section_id else {}
    if kind == "review_flashcards":
        params = {"scope": f"section:{section_id}" if section_id else "course"}
    elif kind == "open_worksheet":
        params["language"] = tools["worksheet_language"]
    elif kind == "open_project_studio":
        params = {}
    elif kind == "start_mock_exam":
        params = {"timed": True}
    action = tutor_modes.validate_action_item({"kind": kind, "label": label, "params": params})
    if not action:
        return None
    return {"activity": label, "objective": brief.get("section_title") or brief["course_title"],
            "reason": reason, "source": source, "success_criterion": success,
            "action": action}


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
            "3. Practice MCQ & 80% PZ" if "timed-exam" in ASSESSMENT_FORMATS.get(course_id, ())
            else "3. Apply the lesson to a new task",
            "4. Scheduled Review (SRS)",
        ],
        "onboarding_trigger": (
            int(metrics.get("check_attempts_total") or 0) == 0
            and float(metrics.get("focus_minutes_7d") or 0.0) <= 0.0
            and len(completed_sections) == 0
        ),
    }


def _read_evidence(name, reader, unavailable, errors):
    try:
        return reader()
    except _EVIDENCE_ERRORS:
        errors.append(name)
        _LOGGER.warning("Tutor evidence source unavailable: %s", name, exc_info=True)
        return unavailable


def _serialized_length(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))


def bound_brief(brief, max_chars=6000):
    """Apply the prompt's character budget to the final serialized evidence object."""
    if type(max_chars) is not int or max_chars < 2:
        raise ValueError("Brief character budget must be at least 2")
    brief = dict(brief)
    omitted = []
    for key in ("course_roadmap", "voice_signals", "weak_topics", "timed_steps", "pz_summary",
                "metrics", "available_tools", "flashcards", "exam_date", "coaching_settings",
                "evidence_state", "due_flashcards", "course_title", "section_title",
                "recommended_mode", "section_id", "course_id"):
        candidate = {**brief, "omitted_context": omitted} if omitted else brief
        if _serialized_length(candidate) <= max_chars:
            if omitted:
                _LOGGER.info("Omitted tutor brief fields at %d characters: %s", max_chars, ", ".join(omitted))
            return candidate
        if key in brief:
            del brief[key]
            omitted.append(key)
    _LOGGER.info("Tutor brief budget of %d characters omitted %s", max_chars, ", ".join(omitted))
    return {}


def _protocol_attempts(progress, course_id, topic_id, section_id=None, session_id=None):
    moment = practice.as_datetime()
    start = (moment - timedelta(days=30)).timestamp()
    stop = moment.timestamp()
    eligible = []
    section_by_session = {row.get("id"): (row.get("guide_location") or {}).get("section")
                          for row in progress.get("sessions") or [] if isinstance(row, dict)
                          and isinstance(row.get("guide_location"), dict)}
    groups = {key: {"correct": 0, "attempts": 0} for key in
              ("graded_attempts", "assisted_attempts", "independent_attempts", "transfer", "delayed_retention")}
    groups["unknown_assistance"] = 0
    for row in progress.get("attempts") or []:
        if not isinstance(row, dict) or row.get("confirmed") is not True or row.get("course_id", course_id) != course_id:
            continue
        if row.get("topic_id") != topic_id or (session_id and row.get("session_id") != session_id):
            continue
        if section_id and (row.get("section_id") or section_by_session.get(row.get("session_id")) or row.get("topic_id")) != section_id:
            continue
        identifier, result = row.get("id"), row.get("result")
        created = practice.study_timer.parse_iso(row.get("created_at"))
        if not isinstance(identifier, str) or not identifier.strip() or result not in tutor_engine.SCORED or created is None or created > stop:
            continue
        eligible.append((created, identifier.strip(), row))
    eligible.sort(key=lambda item: (item[0], item[1]))
    retention_ids = tutor_engine.delayed_retention_ids(eligible)
    seen = set()
    for created, identifier, row in eligible:
        if identifier in seen:
            continue
        seen.add(identifier)
        if created < start:
            continue
        result = row["result"]
        support, stage = row.get("support_used"), row.get("stage")
        keys = ["graded_attempts"]
        if isinstance(support, list):
            if any(tutor_engine.concrete_support(label) for label in support):
                keys.append("assisted_attempts")
            elif support:
                groups["unknown_assistance"] += 1
            elif stage in ("independent-execution", "transfer", "delayed-retention"):
                keys.append("independent_attempts")
                if result == "pass" and row.get("session_id") and stage in ("independent-execution", "transfer"):
                    days = tutor_engine.retention_interval_days(row)
                    attempted_at = practice.as_datetime(row["created_at"])
                    eligible_at = attempted_at + timedelta(days=days)
                    groups["latest_independent_practice"] = {
                        "attempted_at": practice.iso(attempted_at),
                        "elapsed_seconds": int(stop - created),
                        "interval_days": days,
                        "eligible_for_later_check_at": practice.iso(eligible_at),
                    }
                if stage == "transfer":
                    keys.append("transfer")
                elif identifier in retention_ids:
                    keys.append("delayed_retention")
        else:
            groups["unknown_assistance"] += 1
        for key in keys:
            groups[key]["attempts"] += 1
            groups[key]["correct"] += int(result == "pass")
    return {"window_days": 30, **groups}



def confirmed_review_topics(evidence, topic_id, section_id, title):
    """Identify repeated non-passing results without importing broader diagnostic scores."""
    protocol = (evidence or {}).get("confirmed_protocol") or {}
    graded = protocol.get("graded_attempts") or {}
    independent = protocol.get("independent_attempts") or {}
    if (not section_id or independent.get("correct")
            or graded.get("attempts", 0) - graded.get("correct", 0) < 2):
        return []
    return [{"topic_id": topic_id, "practice_scope": f"section:{section_id}", "title": title,
             "label": "weak", "why": "Multiple confirmed attempts on this section need review."}]


def build_course_brief(
    hub,
    course_id: str,
    *,
    section_id: str | None = None,
    topic_id: str | None = None,
    slot_key: str | None = None,
    session_id: str | None = None,
    history: bool = True,
    current_mode: str = tutor_modes.DEFAULT,
    mode_state: dict[str, Any] | None = None,
    user_message: str = "",
    voice_online: bool = False,
    tool_grants=None,
    outline=None,
    record=None,
    max_chars: int = 6000,
) -> dict[str, Any]:
    """Collect only evidence allowed by the bound learner session."""
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    errors = []
    if outline is None:
        outline = _read_evidence("guide", lambda: service.course_outline(course_id, include_progress=history), {}, errors)
    unit, section = next(((u, s) for u in outline.get("units", []) for s in u.get("sections", [])
                          if s.get("id") == section_id), (None, None))
    section_id = section["id"] if section else None
    section_title = section.get("title", "") if section else ""
    metrics = {}
    if history or slot_key:
        metrics = _read_evidence("metrics", lambda: metrics_store.get_course_metrics(
            course_id, section_id=section_id, topic_id=topic_id, slot_key=None if history else slot_key), {}, errors)
    flash = {"due_state": "history-disabled", "due_count": None}
    weak = {"topics": []}
    voice = {}
    pz, exam_date, progress = {}, None, {}
    if history:
        flash = _read_evidence("flashcards", lambda: practice.flashcard_due(
            course_id, f"section:{section_id}" if section_id else None), {"due_state": "unavailable", "due_count": None}, errors)
        if flash.get("due_state") == "unavailable" and "flashcards" not in errors:
            errors.append("flashcards")
        if hub is not None:
            if not session_id:
                weak = _read_evidence("weak_topics", lambda: tutor_engine.assess_course(
                    hub, course_id, tutor_engine.load_config()[0], practice.as_datetime()), {"topics": []}, errors)
            if record is None:
                record = _read_evidence("progress", lambda: hub.resume(course_id), {}, errors)
        voice_topics = {section_id, section_title} if section_id else {topic_id} if topic_id else None
        voice = _read_evidence("voice", lambda: voice_sessions.recent_for_tutor(
            course_id, max_sessions=2, topics=voice_topics), {}, errors)
        if "timed-exam" in ASSESSMENT_FORMATS.get(course_id, ()):
            pz = _read_evidence("exam_readiness", lambda: pz_readiness.unit_readiness(course_id), {}, errors)
            exam_date = _read_evidence("exam_date", lambda: plan.exam_date(course_id), None, errors)
        progress = (record or {}).get("progress") or {}
    if topic_id and (history or session_id):
        raw_progress = (record or {}).get("progress")
        if (isinstance(raw_progress, dict) and (record or {}).get("course_id", course_id) == course_id
                and raw_progress.get("course_id", course_id) == course_id
                and isinstance(raw_progress.get("attempts"), list)):
            evidence = metrics.setdefault("evidence", {})
            evidence.setdefault("window_days", 30)
            evidence.setdefault("scope", {"course_id": course_id, "section_id": section_id,
                                          "topic_id": topic_id, "slot_key": None if history else slot_key})
            evidence["confirmed_protocol"] = _protocol_attempts(
                raw_progress, course_id, topic_id, section_id, None if history else session_id)
        elif "progress" not in errors:
            errors.append("progress")
    if session_id:
        weak = {"topics": confirmed_review_topics(metrics.get("evidence"), topic_id, section_id, section_title)}
    completed = progress.get("completed_sections")
    completed = {value for value in completed if isinstance(value, str)} if isinstance(completed, (list, set, tuple)) else set()
    roadmap = _build_course_roadmap(course_id, outline, metrics, pz, completed)
    if not history or "progress" in errors:
        roadmap["completed_sections"] = None
        roadmap["onboarding_trigger"] = None

    if section_id or topic_id:
        weak = {**weak, "topics": [row for row in weak.get("topics", []) if _objective_matches(row, section_id, topic_id)]}
    intent = turn_intent(user_message)
    tools = _course_features(course_id, outline=outline, section=section, unit=unit, history=history,
                             due=flash["due_count"], voice_online=voice_online, tool_grants=tool_grants,
                             hub=hub, intent=intent)
    mode = recommend_mode(metrics, weak_areas=weak, section_ctx={"course_id": course_id,
        "section_id": section_id, "topic_id": topic_id, "section_title": section_title,
        "intent": intent, "quick_lookup": intent == "lookup",
        "practice_in_chat": intent == "in_chat" and bool(_PRACTICE_REQUEST.search(user_message)),
    }, current_mode=current_mode, mode_state=mode_state)
    steps = generate_timed_steps(course_id, metrics, section_id=section_id, section_title=section_title,
                                 due_cards=flash["due_count"], weak_areas=weak, capabilities=tools)
    brief = {
        "course_id": course_id, "course_title": COURSE_TITLES[course_id],
        "section_id": section_id, "section_title": section_title,
        "coaching_settings": read_coaching_settings(),
        "evidence_state": {"history": "included" if history else "session-only", "unavailable": errors},
        "metrics": metrics, "due_flashcards": flash["due_count"], "flashcards": flash,
        "exam_date": exam_date, "pz_summary": _normalized_pz_summary(pz),
        "weak_topics": [{k: t.get(k) for k in ("topic_id", "title", "label", "score", "why")}
                        for t in weak["topics"][:4]],
        "voice_signals": {"count": voice.get("count"), "unresolved_doubts": (voice.get("unresolved_doubts") or [])[:4],
                          "misconceptions": (voice.get("misconceptions") or [])[:4],
                          "formulas_struggled": (voice.get("formulas_struggled") or [])[:4]},
        "recommended_mode": mode, "timed_steps": steps, "course_roadmap": roadmap, "available_tools": tools,
    }
    return bound_brief(brief, max_chars)


def build_cross_course_brief(hub=None, *, max_chars: int = 6000) -> dict[str, Any]:
    """Cross-course summary for learning-hub-conductor and learning-hub-study-coach."""
    overview = metrics_store.get_overview_metrics()
    ranked: list[dict[str, Any]] = []
    for cid in COURSES:
        cm = overview["courses"].get(cid, {})
        flash = practice.flashcard_due(cid)
        due = flash["due_count"]
        voice = voice_sessions.recent_for_tutor(cid, max_sessions=1)
        errors = []
        weak = _read_evidence("weak_topics", lambda: tutor_engine.assess_course(
            hub, cid, tutor_engine.load_config()[0], practice.as_datetime()), {"topics": []}, errors) if hub is not None else {"topics": []}
        weak_count = sum(1 for t in (weak.get("topics") or []) if isinstance(t, dict) and str(t.get("label") or "").lower() == "weak")
        edate = plan.exam_date(cid)
        urgency = (due or 0) * 2 + weak_count * 5 + len(voice.get("unresolved_doubts") or []) * 3 + (10 if edate else 0)
        ranked.append({
            "course_id": cid,
            "title": COURSE_TITLES.get(cid, cid),
            "focus_minutes_7d": cm.get("focus_minutes_7d", 0.0),
            "due_flashcards": due,
            "due_flashcards_state": flash["due_state"],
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
