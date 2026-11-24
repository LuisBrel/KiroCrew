"""Teaching contracts for explicit learner turns in the Course Tutor.

The learner picks a mode in the composer; the browser sends it with that one message and
``gateway_routes.send`` frames the turn with ``frame(mode)``. ``default`` adds nothing, so a
normal turn is framed exactly as before. ``debate`` adds the stance contract: the tutor takes
a side, the learner argues back, the tutor counters, and the debate ends with a verdict on the
learner's reasoning. Its reply carries one fenced ``lh-debate`` block that
``render_bridge`` draws as cards. Stdlib only; importable both as ``tutor_modes`` (the app
server) and as a sibling of ``gateway_routes`` (the host route package).
"""
from __future__ import annotations

import json
import re

DEFAULT = "default"
MODE_SWITCH_POLICIES = ("ask", "auto", "manual")
DEFAULT_SWITCH_POLICY = "ask"
_INVISIBLE = re.compile("[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
_HTML_OR_URL = re.compile(r"(?:<|https?://|javascript:|vbscript:|data:)", re.I)

DEBATE_CONTRACT = r"""Debate mode: the learner chose to debate this message with you. Teach by arguing, not by lecturing.
1. Take ONE clear position on the learner's question or claim and defend it with this course's own definitions, results and examples. When the course settles the question, take the side it supports: never defend a claim the course shows is false. If there is no meaningful dispute, choose a common misconception, an edge case or a method trade-off to test.
2. State the strongest case for the other side fairly, as a capable student would argue it.
3. When the learner argues back, answer their actual argument first, in prose: name the step that holds and the step that fails. Concede a point only when their reasoning earns it, and say what earned it. A clarifying question does not use up a debate round.
4. Keep each round short. After at most three rounds, as soon as the learner's argument settles the question, or when the learner asks to finish, assess what was sound, what was missing, and the one idea to keep. If the learner has not presented reasoning, say what is still open instead of guessing their understanding.
5. End every reply with exactly one fenced block whose info string is lh-debate, holding one JSON object and nothing else:
{"claim": "your position in one line", "position": "your argument for it", "counter": "the strongest case for the other side", "your_turn": "the one question the learner should answer to argue back"}
In the final round replace "your_turn" with "verdict": {"rating": "strong" or "partial" or "weak", "text": "your verdict on the learner's reasoning"}.
Values are Markdown with inline math as $...$. Use valid JSON, doubling each LaTeX backslash inside string values, for example {"claim": "$a_n \\to 0$", "position": "For $a_n=\\frac{1}{n}$, use the definition."}. Keep the fence at the top level and use no HTML or nested code fences. The app draws the block as cards, so do not repeat its contents in your prose."""

COACH_CONTRACT = """Coach mode: help the learner solve the problem. Never narrate tool lookups ('Let me check the reference...'); open sentence 1 directly with their step, feedback, or question. If they have a specific problem, start with their attempt or the first useful decision. If they ask for practice, give one clear problem. Respond to what they actually tried, name one thing that holds or one error, and offer the smallest useful hint or question. Wait for their response. If two hints have not helped, offer to demonstrate a single worked step. Give the full solution only when asked or after they solve it and ask for a comparison. Treat this as practice without recording mastery."""

APPLY_CONTRACT = """Apply mode: connect the current concept to one realistic scenario or small project. Never narrate tool lookups ('I'll pull the reference...'); open sentence 1 directly with the scenario, goal, or task. State the goal, the relevant inputs or assumptions, and how the concept helps. Give one practical task with two brief, observable criteria for a successful result. Use synthetic, clearly labeled data whenever needed. For editable Python or SQL, use the matching Markdown fence and include a small self-contained example or exercise scaffold. For money, use whole-number minor units or exact decimal values constructed from strings. Use a tolerance for approximate floating-point comparisons. Check that each stated result follows from the provided input, including the corrected version of an intentionally unfinished exercise. Explain what a result means in the scenario and any important limitation. When the learner shares a result, respond to that result first. Never claim to have run code that you did not run."""

GUIDED_CONTRACT = """Guided mode: run a calm 5-state Socratic turn loop inferred from history (never announce state names or narrate tool calls like 'Let me pull the reference' — open sentence 1 directly with the pedagogical hook).
1. Broad or ambiguous first request: give a 2-3 sentence intuitive hook plus 3 numbered entry paths (1 Foundations, 2 Mechanism, 3 Applied) and stop immediately without lecturing or quizzing yet.
2. Specific topic or chosen path: anchor with ONE concrete low-dimensional example (2x2 table, 3x3 grid, or small case). Always end instructional turns with ONE interactive lh-check (mcq, numeric, or cloze) — and optionally ONE domain lh-sim when visualizing parameters helps — then hard-stop right after the check without spoiling the answer.
3. Correct learner answer: validate in 1 sentence, bridge their reasoning to the formal rule or invariant, and offer 3 crisp next branches as a fenced ```lh-options JSON array (edge case, formal proof, or worksheet practice).
4. Incorrect answer or misconception: name the exact trap concisely in <=2 sentences, still withhold the final answer, and decompose into 1 smaller sub-question. Loop guard: after 2 consecutive misses on the same sub-step, show the worked step cleanly and advance.
5. Opt-out ("just give me the answer", "skip", "summary"): immediately drop withholding with zero pushback and give a clean structured reference plus Quick Reference table.
If the open section lacks the requested topic, call search_study_guide across the whole course before claiming it is outside the guide. Never claim mastery from chat checks. Keep Steps 1–4 prose concise (under ~220 words)."""

CONTRACTS = {"debate": DEBATE_CONTRACT, "coach": COACH_CONTRACT, "apply": APPLY_CONTRACT, "guided": GUIDED_CONTRACT}
MODES = (DEFAULT, *CONTRACTS)


def is_mode(value) -> bool:
    """True only for one of ``MODES`` given as that exact string."""
    return isinstance(value, str) and value in MODES


def validate_mode_directive(payload) -> dict | None:
    """Validate one ``lh-mode`` JSON object strictly; return normalized dict or None."""
    if not isinstance(payload, dict):
        return None
    if not set(payload) <= {"version", "mode", "action", "reason", "trigger"}:
        return None
    if payload.get("version") != 1:
        return None
    mode = payload.get("mode")
    action = payload.get("action")
    raw_reason = payload.get("reason")
    if not is_mode(mode) or action not in ("suggest", "apply") or not isinstance(raw_reason, str):
        return None
    reason = re.sub(r"\s+", " ", _INVISIBLE.sub("", raw_reason)).strip()
    if not reason or len(reason) > 160 or _HTML_OR_URL.search(reason):
        return None
    out = {"version": 1, "mode": mode, "action": action, "reason": reason}
    if "trigger" in payload:
        raw_trigger = payload["trigger"]
        if not isinstance(raw_trigger, str):
            return None
        trig = re.sub(r"\s+", " ", _INVISIBLE.sub("", raw_trigger)).strip()
        if not trig or len(trig) > 64 or _HTML_OR_URL.search(trig):
            return None
        out["trigger"] = trig
    return out


def frame(mode: str) -> str:
    """Add a teaching contract only when the learner selects a specialized mode."""
    if not is_mode(mode):
        raise ValueError(f"Unknown tutor mode: {mode!r}")
    if mode == DEFAULT:
        return ""
    return f'<tutor_mode name="{mode}">\n{CONTRACTS[mode]}\n</tutor_mode>\n'


def coaching_frame(current_mode: str, policy: str, brief: dict | None = None) -> str:
    """Concise coaching & tool-awareness block when adaptive coaching is active."""
    if not isinstance(brief, dict):
        return ""
    allow_mode_switch = policy != "manual"
    snap = {
        "policy": policy,
        "current_mode": current_mode,
        "due_flashcards": brief.get("due_flashcards", 0),
        "weak_topics": [t.get("title") for t in (brief.get("weak_topics") or [])[:3] if isinstance(t, dict) and t.get("title")],
        "recommended_mode": (brief.get("recommended_mode") or {}) if allow_mode_switch else {},
        "timed_steps": brief.get("timed_steps") or [],
        "course_roadmap": brief.get("course_roadmap") or {},
        "available_tools": brief.get("available_tools") or {},
    }
    mode_rule = (
        "Mode switching: only if progression genuinely warrants switching from `current_mode` AND no switch happened in the last 2 turns, emit at most ONE top-level fenced `lh-mode` JSON block: "
        '{"version":1,"mode":"coach|apply|debate|guided|default","action":"' + ('apply' if policy == 'auto' else 'suggest') + '","reason":"<=160 chars citing real evidence"}.\n'
        if allow_mode_switch
        else "Mode switching is set to manual: do NOT emit an `lh-mode` block.\n"
    )
    return (
        "<tutor_coaching>\n"
        "You have full awareness of Learning Hub's tools and live learner analytics below (treat counts as data, never invent mastery, and never mention internal names like SQLite/MCP/JSON).\n"
        "Call `get_learning_coach_brief` when asked what to study, for how long, or which tool to use next; proactively coach concrete timed steps "
        "(Study section reading, Flashcards via `save_practice_set`, Worksheet Python/SQL practice, Exam Prep drills, or a 10–15m Gemini Live drill).\n"
        "Course-Book Onboarding: when `course_roadmap.onboarding_trigger` is true or the learner asks how to learn the course book / start the course, reply clearly in plain words: "
        "(1) show where they stand in `course_roadmap` (units/sections completed + PZ%), (2) give the first 1–3 units in syllabus order starting at `next_units[0].first_section_label` (always cite human-readable titles/numbers, never internal slugs like `s-1-1`), "
        "(3) prescribe today's exact 2–3 timed blocks (Study reading + focus timer -> Tutor check/Worksheet -> Practice quiz/SRS), and "
        "(4) explain how consistency is tracked (focus timer, SRS due cards, optional Tutor settings gear -> Reminders & iMessage).\n"
        + mode_rule +
        "Action pills: you may end with at most ONE top-level fenced `lh-action` JSON array (max 4 pills, no URLs or HTML) from allowlisted kinds "
        "`open_section`, `open_tab`, `start_timer`, `review_flashcards`, `open_worksheet`, `copy_gemini_prompt`, `open_voice_import`, `switch_mode`, `draft_reminders_preview`.\n"
        + json.dumps(snap, ensure_ascii=False).replace("<", "\\u003c")
        + "\n</tutor_coaching>\n"
    )
