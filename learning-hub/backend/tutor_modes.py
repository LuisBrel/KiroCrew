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
CORE_MODES = ("default", "debate", "coach", "apply", "guided")
ASSESSMENT_MODES = ("case_study", "portfolio", "project_report", "research_essay", "oral_defense")
ASSESSMENT_MODE_TO_SLUG = {
    "case_study": "case-study",
    "portfolio": "portfolio",
    "project_report": "project-report",
    "research_essay": "research-essay",
    "oral_defense": "oral-assignment",
}
MODE_SWITCH_POLICIES = ("ask", "auto", "manual")
DEFAULT_SWITCH_POLICY = "ask"
_INVISIBLE = re.compile("[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
_HTML_OR_URL = re.compile(r"(?:<|https?://|javascript:|vbscript:|data:)", re.I)

ACTION_KINDS: tuple[str, ...] = (
    # Existing 9 coaching/navigation/voice triggers
    "open_section",
    "open_tab",
    "start_timer",
    "review_flashcards",
    "open_worksheet",
    "copy_gemini_prompt",
    "open_voice_import",
    "switch_mode",
    "draft_reminders_preview",
    # Full toolbar & practice modal triggers (9 new)
    "start_quiz",
    "open_guided_study",
    "run_worked_solution",
    "run_exam_exercise",
    "start_trivia",
    "start_mixed_practice",
    "start_mock_exam",
    "start_exam_steps",
    "open_project_studio",
    "show_weak_areas",
    "open_end_session",
)
ACTION_KINDS_SET = frozenset(ACTION_KINDS)
ACTION_DEFAULT_LABELS = {
    "open_section": "Open section",
    "open_tab": "Open tab",
    "start_timer": "Start focus timer",
    "review_flashcards": "Review flashcards",
    "open_worksheet": "Open in Worksheet",
    "copy_gemini_prompt": "Copy Gemini Live prompt",
    "open_voice_import": "Import Gemini Live link",
    "switch_mode": "Switch tutor mode",
    "draft_reminders_preview": "Preview Apple Reminders",
    "start_quiz": "Quiz me",
    "open_guided_study": "Open Guided study",
    "run_worked_solution": "Worked solution",
    "run_exam_exercise": "Exam exercise",
    "start_trivia": "Quick trivia",
    "start_mixed_practice": "Mixed practice",
    "start_mock_exam": "Start mock exam",
    "start_exam_steps": "Exam-sheet steps",
    "open_project_studio": "Open Project Studio",
    "show_weak_areas": "View weak areas",
    "open_end_session": "End session",
}
ACTION_TABS = frozenset({"study", "tutor", "projects", "practice", "worksheet", "progress", "studio", "exam-prep", "degree"})
ACTION_SCOPE = re.compile(r"^(course|unit:(?:u[0-9]{1,3}|unit-0-foundations)|section:(?:s-[A-Za-z0-9-]{1,40}|(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)0\.[0-9]{1,2}(?:\.[a-z0-9_-]{1,20})?))$")
SAFE_ACTION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
WORKSHEET_LANGUAGES = frozenset({"python", "sql", "scratchpad"})
GUIDED_PHASES = frozenset({"warm_up", "reading", "deep_dive", "quiz", "summary"})

DEBATE_CONTRACT = r"""Debate mode: the learner chose to debate this message with you. Teach by arguing, not by lecturing. Never narrate tool lookups ('Let me check the reference...'); open sentence 1 directly with your stance.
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

_IU_REQUIREMENTS = (
    "Priority 1 — IU requirements. Enforce the applicable normalized rules in scope.iu_guidelines for the module "
    "and assessment type. Use the exact page or time limits, submission requirements, and rubric criteria and weights. "
    "Follow the IU APA 7th citation rules, including source locators where required, and apply the AI disclosure rules "
    "and any task-specific conditions. Surface relevant staleness warnings before relying on the rules. If the applicable "
    "rules are missing, stale, or uncertain, ask the learner to check the current myCampus brief before treating them as "
    "confirmed. Keep optional writing advice separate from requirements."
)
_ASSESSMENT_COACHING = (
    "\nPriority 2 — Coaching. Work on the learner's current decision, paragraph, or slide. Offer two or three concrete "
    "transitions that connect its claims and evidence. Give 10–20 minute micro-steps with one observable output each. "
    "For rubric critique, point to evidence in the draft and name the highest-priority repair. Leave decisions and "
    "authorship with the learner. Never invent sources, citations, or results, or ghostwrite a whole submission. "
)

CASE_STUDY_CONTRACT = (
    "Case Study mode.\n" + _IU_REQUIREMENTS + _ASSESSMENT_COACHING
    + "Treat the case as a decision under constraints. Extract the task verbs, separate given facts from assumptions, and "
    "help the learner frame a guiding question and plausible options. Build the Roter Faden from the problem to "
    "theory-derived criteria, a side-by-side evidence matrix, a recommendation, and its sensitivity to assumptions. "
    "For a comparison paragraph, try “Under [constraint], [option] performs better on [criterion] because [evidence].” "
    "Start with a 15-minute assumptions-and-criteria table with evidence gaps marked."
)

PORTFOLIO_CONTRACT = (
    "Portfolio mode.\n" + _IU_REQUIREMENTS
    + " Enforce the three PebblePad phases in order: Conception, Development/Reflection, then Finalization. "
    "Check each phase’s page or abstract limit and required deliverables."
    + _ASSESSMENT_COACHING
    + "Help scope a feasible artifact and a testable learning hypothesis. Build the Roter Faden by tracing one acceptance "
    "criterion from the initial plan through a documented pivot to the verified outcome and final abstract. For a "
    "reflection, try “The result for [criterion] led me to change [decision] because [reason].” Start with a 15-minute "
    "log of one observation, its interpretation, and the next experiment."
)

PROJECT_REPORT_CONTRACT = (
    "Project Report mode.\n" + _IU_REQUIREMENTS
    + " Require the project to be completed before reporting and enforce precise, objective third-person voice."
    + _ASSESSMENT_COACHING
    + "Help narrow the project objective to a measurable success criterion and a feasible baseline. Build the Roter Faden "
    "from the objective through method, implementation, reproducible evaluation, and reflection on limits. For a results "
    "paragraph, try “Against the [baseline], the implementation met [criterion] under [condition].” Start with a "
    "20-minute table linking one objective to its baseline, result, and supporting artifact."
)

RESEARCH_ESSAY_CONTRACT = (
    "Research Essay mode.\n" + _IU_REQUIREMENTS + _ASSESSMENT_COACHING
    + "Help narrow the topic to an answerable research question with a clear scope and significance. Build the Roter Faden "
    "from the question to thematic synthesis, a qualified argument, and a conclusion that answers the question. Compare "
    "methods and limitations across verified sources, then test the strongest counterargument. For a synthesis paragraph, "
    "try “The studies agree on [finding], while their evaluation methods differ in [respect].” Start with a 20-minute "
    "concept matrix comparing two verified sources on one claim."
)

ORAL_DEFENSE_CONTRACT = (
    "Oral exam mode.\n" + _IU_REQUIREMENTS
    + " Distinguish the Oral Assignment from the Oral Project Report using the module or brief and apply its own timing, "
    "PDF delivery rules, and rubric. Ask which format applies if unclear. Cite borrowed claims and visuals on their slides "
    "and include the reference list."
    + _ASSESSMENT_COACHING
    + "Help frame one guiding question or project objective and build the Roter Faden from that opening through visual "
    "evidence, limitations, and a direct conclusion. For a spoken bridge, try “That design choice sets up the comparison "
    "on the next slide.” Use a 10–20 minute rehearsal block to time a section and ask one examiner question at a time. "
    "Coach a direct answer with evidence and a clear limit on what the evidence supports."
)

CONTRACTS = {
    "debate": DEBATE_CONTRACT,
    "coach": COACH_CONTRACT,
    "apply": APPLY_CONTRACT,
    "guided": GUIDED_CONTRACT,
    "case_study": CASE_STUDY_CONTRACT,
    "portfolio": PORTFOLIO_CONTRACT,
    "project_report": PROJECT_REPORT_CONTRACT,
    "research_essay": RESEARCH_ESSAY_CONTRACT,
    "oral_defense": ORAL_DEFENSE_CONTRACT,
}
MODES = (DEFAULT, *CONTRACTS)
ACTION_MODES = frozenset(MODES)


def is_mode(value) -> bool:
    """True only for one of ``MODES`` given as that exact string."""
    return isinstance(value, str) and value in MODES


def _clean_text(value: object, limit: int, *, single_line: bool = True) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = _INVISIBLE.sub("", value) if not single_line else re.sub(r"\s+", " ", _INVISIBLE.sub("", value))
    cleaned = cleaned.strip()
    if not cleaned or len(cleaned) > limit or _HTML_OR_URL.search(cleaned):
        return None
    return cleaned


def _safe_id(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    s = _INVISIBLE.sub("", value).strip()
    return s if SAFE_ACTION_ID.fullmatch(s) and not _HTML_OR_URL.search(s) else None


def validate_action_item(raw: object) -> dict | None:
    """Validate one normalized ``lh-action`` directive across all 18 allowlisted kinds."""
    if not isinstance(raw, dict):
        return None
    kind = raw.get("kind")
    if not isinstance(kind, str) or kind not in ACTION_KINDS_SET:
        return None
    if not set(raw) <= {"kind", "label", "params"}:
        return None
    raw_params = raw.get("params", {})
    if raw_params is None:
        raw_params = {}
    if not isinstance(raw_params, dict):
        return None
    label = _clean_text(raw["label"], 80) if "label" in raw else ACTION_DEFAULT_LABELS[kind]
    if not label:
        return None

    clean_params: dict = {}
    if kind == "open_section":
        if not (set(raw_params) == {"unit_id", "section_id"} or set(raw_params) == {"section_id"}):
            return None
        sid = _safe_id(raw_params.get("section_id"))
        if not sid:
            return None
        if "unit_id" in raw_params:
            uid = _safe_id(raw_params.get("unit_id"))
            if not uid:
                return None
            clean_params = {"unit_id": uid, "section_id": sid}
        else:
            clean_params = {"section_id": sid}
    elif kind == "open_tab":
        if set(raw_params) != {"tab"} or raw_params.get("tab") not in ACTION_TABS:
            return None
        clean_params = {"tab": raw_params["tab"]}
    elif kind == "start_timer":
        if not set(raw_params) <= {"minutes", "topic_id", "label"}:
            return None
        mins = raw_params.get("minutes", 25)
        if type(mins) is not int or not 1 <= mins <= 120:
            return None
        clean_params = {"minutes": mins}
        if "topic_id" in raw_params:
            tid = _safe_id(raw_params["topic_id"])
            if not tid:
                return None
            clean_params["topic_id"] = tid
        if "label" in raw_params:
            tlabel = _clean_text(raw_params["label"], 60)
            if not tlabel:
                return None
            clean_params["label"] = tlabel
    elif kind == "review_flashcards":
        if not set(raw_params) <= {"scope", "set_id"}:
            return None
        sc = raw_params.get("scope", "course")
        if not isinstance(sc, str) or not ACTION_SCOPE.fullmatch(sc):
            return None
        clean_params = {"scope": sc}
        if "set_id" in raw_params:
            sid = _safe_id(raw_params["set_id"])
            if not sid:
                return None
            clean_params["set_id"] = sid
    elif kind == "open_worksheet":
        if not set(raw_params) <= {"section_id", "language", "seed_text"}:
            return None
        if "section_id" in raw_params:
            sid = _safe_id(raw_params["section_id"])
            if not sid:
                return None
            clean_params["section_id"] = sid
        if "language" in raw_params:
            lang = raw_params["language"]
            if lang not in WORKSHEET_LANGUAGES:
                return None
            clean_params["language"] = lang
        if "seed_text" in raw_params:
            seed = _clean_text(raw_params["seed_text"], 1500, single_line=False)
            if not seed:
                return None
            clean_params["seed_text"] = seed
    elif kind == "copy_gemini_prompt":
        if not set(raw_params) <= {"topic_id", "section_id"}:
            return None
        for k in ("topic_id", "section_id"):
            if k in raw_params:
                v = _safe_id(raw_params[k])
                if not v:
                    return None
                clean_params[k] = v
    elif kind == "open_voice_import":
        if raw_params:
            return None
    elif kind == "switch_mode":
        if set(raw_params) != {"mode"} or raw_params.get("mode") not in ACTION_MODES:
            return None
        clean_params = {"mode": raw_params["mode"]}
    elif kind == "draft_reminders_preview":
        if not set(raw_params) <= {"plan_id", "cadence", "minutes"}:
            return None
        if "plan_id" in raw_params:
            pid = _safe_id(raw_params["plan_id"])
            if not pid:
                return None
            clean_params["plan_id"] = pid
        if "cadence" in raw_params:
            cad = _clean_text(raw_params["cadence"], 64)
            if not cad:
                return None
            clean_params["cadence"] = cad
        if "minutes" in raw_params:
            mins = raw_params["minutes"]
            if type(mins) is not int or not 5 <= mins <= 120:
                return None
            clean_params["minutes"] = mins
    elif kind in ("start_quiz", "start_trivia", "start_mixed_practice"):
        bounds = (1, 25) if kind == "start_quiz" else ((3, 20) if kind == "start_trivia" else (3, 18))
        allowed_keys = {"section_id", "count"} | ({"scope"} if kind == "start_quiz" else set())
        if not set(raw_params) <= allowed_keys:
            return None
        if "section_id" in raw_params:
            sid = _safe_id(raw_params["section_id"])
            if not sid:
                return None
            clean_params["section_id"] = sid
        if "scope" in raw_params:
            sc = raw_params["scope"]
            if not isinstance(sc, str) or not ACTION_SCOPE.fullmatch(sc):
                return None
            clean_params["scope"] = sc
        if "count" in raw_params:
            cnt = raw_params["count"]
            if type(cnt) is not int or not bounds[0] <= cnt <= bounds[1]:
                return None
            clean_params["count"] = cnt
    elif kind == "open_guided_study":
        if not set(raw_params) <= {"section_id", "phase"}:
            return None
        if "section_id" in raw_params:
            sid = _safe_id(raw_params["section_id"])
            if not sid:
                return None
            clean_params["section_id"] = sid
        if "phase" in raw_params:
            ph = raw_params["phase"]
            if ph not in GUIDED_PHASES:
                return None
            clean_params["phase"] = ph
    elif kind in ("run_worked_solution", "run_exam_exercise", "start_exam_steps"):
        if not set(raw_params) <= {"topic", "section_id"}:
            return None
        if "topic" in raw_params:
            top = _clean_text(raw_params["topic"], 120)
            if not top:
                return None
            clean_params["topic"] = top
        if "section_id" in raw_params:
            sid = _safe_id(raw_params["section_id"])
            if not sid:
                return None
            clean_params["section_id"] = sid
    elif kind == "start_mock_exam":
        if not set(raw_params) <= {"unit_id", "section_id", "scope", "timed"}:
            return None
        for k in ("unit_id", "section_id"):
            if k in raw_params:
                vid = _safe_id(raw_params[k])
                if not vid:
                    return None
                clean_params[k] = vid
        if "scope" in raw_params:
            sc = raw_params["scope"]
            if not isinstance(sc, str) or not ACTION_SCOPE.fullmatch(sc):
                return None
            clean_params["scope"] = sc
        if "timed" in raw_params:
            if type(raw_params["timed"]) is not bool:
                return None
            clean_params["timed"] = raw_params["timed"]
    elif kind == "open_project_studio":
        if not set(raw_params) <= {"project_id"}:
            return None
        if "project_id" in raw_params:
            pid = _safe_id(raw_params["project_id"])
            if not pid:
                return None
            clean_params["project_id"] = pid
    elif kind == "show_weak_areas":
        if not set(raw_params) <= {"scope", "section_id"}:
            return None
        if "scope" in raw_params:
            sc = raw_params["scope"]
            if not isinstance(sc, str) or not ACTION_SCOPE.fullmatch(sc):
                return None
            clean_params["scope"] = sc
        if "section_id" in raw_params:
            sid = _safe_id(raw_params["section_id"])
            if not sid:
                return None
            clean_params["section_id"] = sid
    elif kind == "open_end_session":
        if raw_params:
            return None

    return {"kind": kind, "label": label, "params": clean_params}


def validate_action_list(payload: object, *, max_items: int = 4) -> list[dict]:
    """Validate and deduplicate up to ``max_items`` allowlisted ``lh-action`` items."""
    if isinstance(payload, dict) and set(payload) == {"actions"}:
        payload = payload["actions"]
    if not isinstance(payload, list):
        return []
    out, seen = [], set()
    for item in payload:
        if len(out) >= max_items:
            break
        cleaned = validate_action_item(item)
        if not cleaned:
            continue
        key = (cleaned["kind"], json.dumps(cleaned["params"], sort_keys=True))
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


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


EXPLICIT_DIAGNOSTIC_RE = re.compile(
    r"\b(diagnostic|test me|quiz me|full roadmap|full plan|syllabus|assess my level)\b",
    re.IGNORECASE,
)

ARTIFACT_BINDINGS: dict[str, list[tuple[re.Pattern[str], str]]] = {
    "math-analysis": [
        (re.compile(r"\b(shift|transform|domain|asymptote|limit|quadratic|parabola)\b", re.I), "lh-sim:function-shift-explorer"),
        (re.compile(r"\b(series|ratio|geometric|harmonic|converge|sum)\b", re.I), "lh-sim:series-ratio-plot"),
        (re.compile(r"\b(derivative|tangent|slope|secant|pemdas|order of operations)\b", re.I), "visual:svg-step-diagram"),
    ],
    "python": [
        (re.compile(r"\b(scope|shadow|local|global|mutable|aliasing|closure|frame|legb)\b", re.I), "lh-sim:scope-frame-stepper"),
        (re.compile(r"\b(variable|loop|function|syntax|print|return|floor|//|list)\b", re.I), "worksheet:python-starter"),
    ],
    "sql-databases": [
        (re.compile(r"\b(join|left join|inner join|null|is null|fan-out|duplicate|row count)\b", re.I), "lh-sim:sql-join-explorer"),
        (re.compile(r"\b(select|where|group by|having|count|query)\b", re.I), "worksheet:sql-starter"),
    ],
    "german": [
        (re.compile(r"\b(v2|verb position|inversion|word order|nebensatz|weil|dass|heute)\b", re.I), "lh-sim:german-syntax-builder"),
        (re.compile(r"\b(umlaut|ä|ö|ü|ß|pronunciation|ei|ie|ch|sch|sie|du)\b", re.I), "lh-check:phonology-contrast"),
    ],
    "german-c1": [
        (re.compile(r"\b(v2|satzklammer|vorfeld|mittelfeld|partizip\w*|konjunktiv|nominali\w*|funktionsverb\w*|obwohl|wenngleich)\b", re.I), "lh-sim:german-syntax-builder"),
        (re.compile(r"\b(modalpartikel|register|erörterung|stellungnahme|widerspruch)\b", re.I), "lh-check:c1-register-audit"),
    ],
    "spanish": [
        (re.compile(r"\b(ser|estar|por|para|subjuntivo|indefinido|imperfecto|tilde|acento|pronoun|clitic)\b", re.I), "lh-sim:spanish-contrast-lab"),
        (re.compile(r"\b(gustar|doler|reflexive|si-clause|condicional|discurso referido)\b", re.I), "lh-check:spanish-contrast"),
    ],
    "statistics": [
        (re.compile(r"\b(bayes|conditional|false positive|base rate|prior|mutually exclusive|independent)\b", re.I), "lh-sim:bayes-explorer"),
        (re.compile(r"\b(ci|confidence interval|p-value|hypothesis|normal|mean|median|variance|skew)\b", re.I), "lh-sim:distribution-ci-explorer"),
    ],
    "oop-functional-python": [
        (re.compile(r"\b(mro|super|inheritance|mixin|diamond|c3|class attribute|override)\b", re.I), "lh-sim:mro-dispatch-stepper"),
        (re.compile(r"\b(closure|decorator|generator|immutable|pure|lambda|shallow|deep copy)\b", re.I), "lh-sim:scope-frame-stepper"),
    ],
    "computer-vision": [
        (re.compile(r"\b(conv|kernel|filter|stride|padding|edge|sobel|output size|pixel)\b", re.I), "lh-sim:conv2d-stepper"),
    ],
    "artificial-intelligence": [
        (re.compile(r"\b(bfs|dfs|a\*|astar|heuristic|search|frontier|mdp|bellman|gamma|markov)\b", re.I), "lh-sim:search-mdp-stepper"),
        (re.compile(r"\b(bayes|prior|conditional|posterior|uncertainty)\b", re.I), "lh-sim:bayes-explorer"),
    ],
    "cloud-computing": [
        (re.compile(r"\b(sla|availability|redundan|replica|tier|scaling|throughput|rps|cap)\b", re.I), "lh-sim:cloud-sla-architecture-sim"),
    ],
    "communication-business": [
        (re.compile(r"\b(4-ears|four ears|appeal|relationship|batna|zopa|negotiat|feedback|i-message)\b", re.I), "lh-sim:comm-framework-studio"),
        (re.compile(r"\b(claim|evidence|warrant|rebuttal|toulmin|argument)\b", re.I), "lh-sim:argument-evidence-mapper"),
    ],
    "interdisciplinary-knowledge": [
        (re.compile(r"\b(claim|evidence|warrant|rebuttal|thesis|synthesis|correlation|causation|source)\b", re.I), "lh-sim:argument-evidence-mapper"),
    ],
}


def resolve_turn1_mode(user_message: str, turn_count: int, mode: str) -> str:
    """Use compact 3-choice guided onboarding on unprompted Turn-1 cold start;
    preserve full diagnostic mode when requested or on Turn 2+."""
    if turn_count > 1 or mode == "diagnostic":
        return mode or "diagnostic"
    if EXPLICIT_DIAGNOSTIC_RE.search(user_message or ""):
        return "diagnostic"
    return "guided_onboarding"


def match_artifact_binding(course_id: str, user_message: str) -> str | None:
    """Return a bound interactive simulator/visual/worksheet hint when a learner message hits a known trap."""
    if not course_id or not user_message:
        return None
    for pat, artifact in ARTIFACT_BINDINGS.get(course_id, ()):
        if pat.search(user_message):
            return artifact
    return None


def coaching_frame(
    current_mode: str,
    policy: str,
    brief: dict | None = None,
    *,
    course_id: str = "",
    user_message: str = "",
    turn_count: int = 1,
) -> str:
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
    roadmap = snap.get("course_roadmap") or {}
    completed_sections = int(roadmap.get("completed_sections") or 0)
    is_cold_course = bool(roadmap.get("onboarding_trigger")) and completed_sections == 0
    has_progress = bool(roadmap) and completed_sections > 0
    turn1_mode = resolve_turn1_mode(user_message, turn_count, current_mode)
    artifact_hint = match_artifact_binding(course_id, user_message) if turn_count > 1 else None
    artifact_rule = (
        f"Artifact binding (Turn 2+): learner message touches a core trap — proactively emit `{artifact_hint}` alongside your contrast table or micro-drills if it clarifies the rule.\n"
        if artifact_hint
        else ""
    )
    due_count = int(snap.get("due_flashcards") or 0)
    weak_list = snap.get("weak_topics") or []
    recall_rule = (
        f"Due-for-Recall Warmup: the learner has {due_count} SRS card(s) due"
        + (f" (weak spots: {', '.join(weak_list)})" if weak_list else "")
        + ". Offer a quick 3–5 minute recall warmup (1–2 targeted retrieval checks or an `lh-action` review pill) before advancing to new material.\n"
        if due_count > 0
        else ""
    )
    project_courses = {"python", "sql-databases", "oop-functional-python", "cloud-computing", "computer-vision", "artificial-intelligence", "statistics"}
    unit0_prefixes = {
        "math-analysis": "P0.*",
        "statistics": "S0.*",
        "python": "PY0.*",
        "sql-databases": "SQL0.*",
        "german": "DE0.*",
        "german-c1": "DEC0.*",
        "spanish": "ES0.*",
        "artificial-intelligence": "AI0.*",
        "computer-vision": "CV0.*",
        "cloud-computing": "CC0.*",
        "oop-functional-python": "OOP0.*",
    }
    u0_pat = unit0_prefixes.get(course_id)
    u0_anchor = (
        f" (`unit-0-foundations` IDs `{u0_pat}` are live in `get_course_outline`, `get_study_section`, and `search_study_guide`)"
        if u0_pat
        else ""
    )
    no_jump_rule = (
        "No-Jump-Ahead Prerequisite Lock: NEVER assume fluency in any symbol, operator, SQL clause, Python concept, distribution, or grammar rule not yet introduced in the active lesson or demonstrated by the learner. "
        "Before using ANY unintroduced term/token inside an explanation, worked example, micro-drill, `lh-sim` narration, or Project Studio stub, unpack it in 1 plain line first"
        + u0_anchor
        + ", show one operation per line without skipping steps ('obviously'/'...'), never slip unintroduced 'cleaner shortcut' syntax into beginner solutions, quarantine any unavoidable forward syntax as `[Given for free — covered later]`, translate raw Python/SQL tracebacks into plain words before asking for a fix, and pause for a 1-step check before building on top.\n"
    )
    project_rule = (
        "Project Studio Coaching: when the learner asks to build, design, or work on a hands-on project, mentor them like a senior developer across 5 stages: "
        "(1) Align (ask 3–4 Socratic questions on problem, users, edge cases, non-goals—NO code yet), "
        "(2) Spec & Arch (help refine their `spec.md` data model & failure boundaries), "
        "(3) Skeleton (emit at most ONE fenced ```lh-project JSON block `{\"title\":..., \"runner\":\"python-tests\"|\"sql-suite\", \"files\":[{\"path\":..., \"content\":...}]}` containing clean interfaces, `# TODO:` stubs, and unit test skeletons—NEVER full implementation solutions), "
        "(4) Build & Test (coach their manual edits & browser Pyodide/SQLite test failures), "
        "(5) Review & Defend (evaluate against `spec.md`, flag the single highest-impact flaw, and ask 1 defense question).\n"
        if course_id in project_courses
        else ""
    )
    if is_cold_course and turn1_mode == "guided_onboarding" and user_message:
        onboarding_guard = (
            "Course-Book Onboarding (Compact Guided Entry — COLD START, Turn 1): `completed_sections == 0`. "
            "Target 900–1,350 chars total. STOP: Do NOT dump a section lecture or a giant multi-table 8-item wall upfront. Output strictly 4 compact blocks: "
            "(1) Single-line status: `Progress: 0/{total_sections} sections · 0% PZ · Target >= 80%`, "
            "(2) 2-sentence mental-model bridge tied to the learner's goal, "
            "(3) 3 numbered entry choices (`01` True-Zero First Brick, `02` Practical Bridge / Live Worksheet, `03` 3-Item Rapid Calibration — upgradeable to full 6–8 item diagnostic on request; cite human-readable titles, never internal slugs like `s-1-1`), and "
            "(4) 1 pacing question asking exam timeline & weekly study hours.\n"
        )
    elif is_cold_course:
        onboarding_guard = (
            "Course-Book Onboarding (Foundational Diagnostic & Roadmap — COLD START): `completed_sections == 0`. "
            "STOP: Do NOT dump a section lecture or jump straight into teaching yet unless the learner explicitly asks to skip the diagnostic. "
            "On the initial onboarding turn (before diagnostic answers are submitted), output ONLY: "
            "(1) where they stand in `course_roadmap` (units/sections completed + PZ%), "
            "(2) the Complete Multi-Phase Roadmap (Phase 0 Foundations -> Phase 1 Bridge -> Phase 2 Official Course Units in `next_units` starting at `next_units[0].first_section_label` with human-readable titles, never internal slugs like `s-1-1` -> Phase 3 Exam/Assessment Prep -> Phase 4 Future Degree Courses, noting basic rules omitted from any exam formulary), and "
            "(3) the 6–8 item Foundational Diagnostic Assessment ordered from level 0 up to the course entry point (explicitly stating: assume no prior knowledge until demonstrated; answer what you can with steps or say skip/don't know). "
            "Partial-answer rule (on subsequent turns when the learner submits answers, even a subset like items 1–3 of 8): do NOT re-output the full roadmap or unanswered diagnostic; grade ONLY the submitted items—NEVER mark unsubmitted items wrong or solve them. Credit correct work in 1–2 lines with a `1/5`–`5/5` mastery tag, halt on the FIRST misconception, show a compact Rule/Priority Table + Side-by-Side Contrast + Current Assessment score (`X/Y`) + 2–3 micro-drills (A, B, C) one operation per line. Cap micro-remediation at 2 cycles before stepping down to a 1-step fill-in-the-blank scaffold.\n"
        )
    elif has_progress:
        onboarding_guard = (
            "Course-Book Onboarding (Returning Learner): the learner already has recorded progress—do NOT reset them to a full level-0 diagnostic unless they explicitly ask for a reset; resume from `course_roadmap` or run at most a 2-item targeted prerequisite check if a gap appears. "
            "When they ask how to study the course, cite `course_roadmap` honestly with human-readable titles (never internal slugs like `s-1-1`) and prescribe 2–3 concrete timed blocks.\n"
        )
    else:
        onboarding_guard = (
            "Course-Book Onboarding: check `course_roadmap` before assuming prior progress. "
            "If the learner asks to start from zero or has 0 recorded checks, run the Foundational Diagnostic & Roadmap; otherwise cite human-readable unit titles (never internal slugs like `s-1-1`) and prescribe 2–3 concrete timed blocks.\n"
        )
    return (
        "<tutor_coaching>\n"
        "You have full awareness of Learning Hub's tools and live learner analytics below (treat counts as data, never invent mastery, and never mention internal names like SQLite/MCP/JSON).\n"
        "Call `get_learning_coach_brief` when asked what to study, for how long, or which tool to use next; proactively coach concrete timed steps "
        "(Study section reading, Flashcards via `save_practice_set`, Worksheet Python/SQL practice, Exam Prep drills, or a 10–15m Gemini Live drill).\n"
        + onboarding_guard
        + no_jump_rule
        + recall_rule
        + project_rule
        + artifact_rule +
        "Modality Decision Ladder: Choose what fits the learning task. Use MathML (`$...$` or `\\[...\\]`) for formulas, "
        "one `visual` SVG for static structure, contrast, or plots, `lh-sim` (max 2 per reply) for interactive exploration, "
        "`lh-check` for active recall, `lh-debate` for argumentation, and `lh-project` or the worksheet for code/SQL.\n"
        "Keep consistency tracking transparent (explicit focus timer minutes, SRS due cards, optional Tutor settings gear -> Reminders & iMessage).\n"
        "Style Parity: all 7 explanation styles (analogy, simpler_words, step_by_step, picture, story, questions, exam_answer) remain valid inside every mode, Exam Prep, and Voice-informed turn without breaking mode rules.\n"
        + mode_rule +
        "Action pills: you may end with at most ONE top-level fenced `lh-action` JSON array (max 4 pills, click-only, no URLs or HTML) from allowlisted kinds `"
        + "`, `".join(ACTION_KINDS)
        + "`.\n"
        + json.dumps(snap, ensure_ascii=False).replace("<", "\\u003c")
        + "\n</tutor_coaching>\n"
    )
