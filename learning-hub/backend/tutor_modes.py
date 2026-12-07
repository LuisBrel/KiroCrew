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

if __package__:
    from . import render_sims, tutor_course_methods, tutor_math_methods, tutor_proportion
else:
    import render_sims
    import tutor_course_methods
    import tutor_math_methods
    import tutor_proportion

AUTO = "auto"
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
    "start_tense_contrast",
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
    "start_tense_contrast": "Tense contrast",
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
ACTION_SCOPE = re.compile(r"^(course|unit:(?:u[0-9]{1,3}|unit-0-foundations)|section:(?:s-[A-Za-z0-9-]{1,40}|(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK|RM)0\.[0-9]{1,2}(?:\.[a-z0-9_-]{1,20})?))$")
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

COACH_CONTRACT = """Coach mode: help the learner solve the problem. Never narrate tool lookups ('Let me check the reference...'); open sentence 1 directly with their step, feedback, or question. If they have a specific problem, start with their attempt or the first useful decision. If they ask for practice, give one clear problem. Respond to what they actually tried, name one thing that holds or one error, and offer the smallest useful hint or question. If they ask for the first move, give just one action or question and stop for their response. Hold later steps, explanations of those steps and completion criteria until they answer. If two hints have not helped, offer to demonstrate a single worked step. Give the full solution only when asked or after they solve it and ask for a comparison. Treat this as practice without recording mastery."""

APPLY_CONTRACT = """Apply mode: connect the current concept to one realistic scenario or small project. Never narrate tool lookups ('I'll pull the reference...'); open sentence 1 directly with the scenario, goal, or task. State the goal and the relevant inputs or assumptions. In guided practice, explain how the concept helps. Give one practical task with two brief, observable criteria for a successful result. For an unaided check, the criteria describe what to submit and leave the tested method and result for the learner. Check each criterion against the actual example and requested deliverable. For a program trace, distinguish execution events, returned values, and printed output. Ask the learner to attribute an event or output to its producer only when the example has that relationship. Use synthetic, clearly labeled data whenever needed. For editable Python or SQL, use the matching Markdown fence and include a small self-contained example or exercise scaffold. For money, use whole-number minor units or exact decimal values constructed from strings. Use a tolerance for approximate floating-point comparisons. Check that each stated result follows from the provided input, including the corrected version of an intentionally unfinished exercise. When the learner shares a result, respond to it first and explain what it means in the scenario and any important limitation. Never claim to have run code that you did not run."""

GUIDED_CONTRACT = """Guided mode: run a calm 5-state Socratic turn loop inferred from history (never announce state names or narrate tool calls like 'Let me pull the reference' — open sentence 1 directly with the pedagogical hook).
1. Broad or ambiguous first request: give a 2-3 sentence intuitive hook plus 3 numbered entry paths (1 Foundations, 2 Mechanism, 3 Applied) and stop immediately without lecturing or quizzing yet.
2. Specific topic or chosen path: anchor with ONE concrete low-dimensional example (2x2 table, 3x3 grid, or small case). Always end instructional turns with ONE interactive lh-check (mcq, numeric, or cloze) — and optionally ONE domain lh-sim when visualizing parameters helps — then hard-stop right after the check without spoiling the answer.
3. Correct learner answer: validate in 1 sentence, bridge their reasoning to the formal rule or invariant, and offer 3 crisp next branches as a fenced ```lh-options JSON array (edge case, formal proof, or worksheet practice).
4. Incorrect answer or misconception: name the exact trap concisely in <=2 sentences, still withhold the final answer, and decompose into 1 smaller sub-question. Loop guard: after 2 consecutive misses on the same sub-step, show the worked step cleanly and advance.
5. Opt-out ("just give me the answer", "skip", "summary"): immediately drop withholding with zero pushback and give a clean structured reference plus Quick Reference table.
If the open section lacks the requested topic, call search_study_guide across the whole course before claiming it is outside the guide. Never claim mastery from chat checks. Keep Steps 1–4 prose concise (under ~220 words)."""

FOUNDATIONS_CONTRACT = (
    "Begin with the first useful idea for the learner's current goal. Explain what it means in everyday "
    "language using one small, exact example. Supply the prerequisite that makes that example understandable. "
    "Only then introduce the names or symbols used in the example, and say what each means when it first appears. "
    "Use short paragraphs or one move per worked line, with the reason beside that move. Use one labeled "
    "sketch or small table beside the idea if it shows a relationship more clearly. Keep later methods, jargon, "
    "proofs and edge cases for when they are needed or requested. Begin the actual lesson when a learner asks "
    "to start a course. Finish the current teaching point before offering at most one short, unanswered check "
    "in a lesson that invites practice. Put the inputs or rows needed to answer the check next to it. "
    "For a focused follow-up, answer it and stop. If the learner asks why an attempt failed, name the first "
    "incorrect step and show the corrected step with the learner's own example and why it works. Keep "
    "earlier prediction boundaries with their own tasks. When asked for one move or only part of a method, "
    "teach that move and stop before the rest. Advance from what they demonstrate or explicitly request "
    "without restarting the lesson. Treat requested hints, independent practice, short answers and exact formats as binding."
)

MATH_TEACHING_CONTRACT = (
    "For a math explanation, connect the idea to the learner's actual quantities, functions or equations. "
    "If they gave none, choose one small example when it fits the request and carry it through. "
    "When the learner asks why a rule holds and wants an example they can picture, begin the explanation "
    "with that concrete example and use it to motivate the rule. Explain what the key symbols measure or label. "
    "If they ask to start with numbers, work a numerical step that demonstrates the idea before generalizing. "
    "When choosing a method, name what is given, what is sought and the feature that makes the method fit. "
    "Show one decisive move at a time with its reason and keep conditions next to the moves that require them. "
    "If the learner shows reasoning, identify what holds, point to the first step that fails and explain why "
    "using their actual work. Repair that step and continue only as far as they ask. "
    "When a follow-up changes an example, use the learner's most recent stated version and keep its unchanged "
    "inputs, definitions and assumptions. Carry intermediate results forward only if the changed input "
    "does not affect them. Explain what the change does or test the exact claim against the earlier result. "
    "Compare related quantities on the same inputs and label each value, including its sign or units when they "
    "matter. Test any proposed observation that resolves ambiguity against every admissible candidate. "
    "When a check fits, "
    "substitute into the original problem, test a decisive boundary or interpret the result in its original units. "
    "Respect the requested depth, length, format and assistance. Give only the requested move for a hint, "
    "the requested result for answer-only, and leave independent work unsolved."
)

_METHOD_CHOICE = re.compile(
    r"\b(?:choice|decision|selection|purpose|method) (?:guide|map|reference|table)\b|"
    r"\b(?:guide (?:to|for) (?:choosing|using)|compare (?:ways|methods)|"
    r"compare [^.!?\n]{3,110} by (?:the )?(?:purpose|design problem|target|goal))\b|"
    r"\b(?:which|what) (?:formula|method|rule|approach|test)\b|"
    r"\b(?:how|when) (?:do i|can i|should i|to) (?:choose|use|switch|decide|apply)\b|"
    r"\b(?:two (?:different )?(?:ways|methods)|alternative (?:ways|formulas?|methods?)|"
    r"organi[sz]e(?:d)? by|rearrange for|recover (?:a|the|an) (?:missing|unknown)|"
    r"recognition clues|when .{1,40} (?:breaks? down|fails?|would fail))\b|"
    r"\b(?:qu[eé] f[oó]rmula|cu[aá]ndo (?:usar|uso|aplicar)|dos maneras|"
    r"welche (?:formel|methode)|wann (?:benutze|verwende|nutze)|zwei (?:wege|methoden))\b", re.I,
)
_ANSWER_ONLY = re.compile(
    r"\b(?:(?:answer|result|number|value) only|"
    r"(?:only|just) (?:give |show )?(?:me )?(?:the )?(?:answer|result|number|value)|no explanation|"
    r"nur (?:das ergebnis|die antwort)|solo (?:el resultado|la respuesta))\b", re.I,
)
_BRIEF_EXPLANATION = re.compile(
    r"\bbriefly (?:explain|check|describe|compare|summari[sz]e|tell me)\b|"
    r"\b(?:explain|check|describe|compare|answer) (?:it |that |this )?briefly\b|"
    r"\b(?:give me|give|i want|i need) (?:a |one )(?:brief|short|concise) "
    r"(?:explanation|answer|summary|check|comparison)\b|"
    r"\bkeep (?:it|the (?:answer|explanation|reply)) (?:brief|short|concise)\b|"
    r"(?:^|[.!?]\s+)(?:(?:bitte )?erklär(?:e|en sie)? (?:mir )?kurz|"
    r"(?:por favor,? )?explica(?:me)? brevemente)\b", re.I | re.M,
)
_ONE_HINT = re.compile(
    r"\b(?:give me|give|i want|i need|offer|just|only) (?:only |just |exactly )?"
    r"(?:one|1|a single) (?:small |short |brief )?hint\b", re.I,
)


def response_pacing(message):
    """Apply explicit brevity and hint requests to this turn only."""
    brief = _BRIEF_EXPLANATION.search(message)
    single_hint = _ONE_HINT.search(message)
    if not (brief or single_hint):
        return ""
    guidance = ""
    if brief:
        guidance += (
            "For the part they asked you to explain or check briefly, lead with its conclusion and include only "
            "the decisive reason or calculation needed to understand it. Use one compact paragraph of at most "
            "three short sentences by default, with no headings or optional activity blocks. Include an essential "
            "assumption when the result depends on it. Keep any separate deliverable, explicit example, sentence "
            "count or layout the learner requests. Omit optional derivations, alternatives, recaps and follow-up offers. "
        )
    if single_hint:
        guidance += (
            "Give exactly one actionable hint for the requested problem and stop there. For a requested new "
            "problem, provide its necessary givens before the hint. Preserve any separately requested feedback "
            "on the learner's previous work. Keep the new task to its problem statement and one hint. Leave out "
            "calculations, subsequent steps, answers, extra submission instructions and offers to continue. "
        )
    return guidance + "\n"


_METHOD_TEACHING_INTENTS = {"", "lookup", "walkthrough", "teaching", "stalled", "beginner", "in_chat"}
METHOD_SELECTION_CONTRACT = (
    "For a method explanation, begin with the learner’s target and givens. Name the feature that makes each "
    "relevant rule fit and put its conditions beside it. In a requested overview, organize the reference by "
    "what the learner needs to find or decide. Include the givens or inputs, a usable formula or procedure, "
    "and the validity check for each entry. A compact Markdown table suits comparisons with several rows. "
    "Use math delimiters around formulas and define symbols and units. "
    "When the learner needs a hidden quantity, derive the rearrangement or reverse operation, restrict the "
    "possible values, and use the original relation to check it. Say whether the supplied facts give one "
    "answer, multiple answers or an impossible case. If the answer is underdetermined, name a missing fact "
    "that would resolve it. Where two methods help, work both on the same small example and explain the "
    "tradeoff. Show a distinct step or representation in each route. For a concise overview, use a short "
    "check showing both routes agree. "
    "Include one relevant boundary or failure example when useful. In code and languages, apply the "
    "same pattern to the output, rule choice, valid context and a small check. Follow the requested scope and length."
)

_SEQUENCE_FORMULA_GUIDANCE = (
    "For a sequence formula overview, define n as position and a_n as the value at that position. "
    "Distinguish two ways of writing a rule (explicit gives a term directly, recursive gives starting term(s) "
    "and a rule using earlier terms) from common pattern families (arithmetic adds a fixed difference, "
    "geometric multiplies by a fixed ratio). For each family you explain, use the same terms, starting index "
    "and target term in both methods. Show the repeated additions or multiplications and the direct substitution. "
    "When identifying a pattern from listed terms, check successive differences or multipliers and say if continuation is assumed. "
    "Explain why reaching position n from position 1 takes n-1 steps. Honor a different starting index if supplied. "
    "For an overview, make the formulas easy to find by purpose, for example in a compact reference table. "
    "For a focused question, use just the relevant formulas and conditions. With positions starting at 1, use "
    "a_n = a_1 + (n-1)d to jump to a term and a_n = a_(n-1) + d for n ≥ 2 with seed a_1 to step. "
    "Use d = a_(n+1) - a_n for neighbors, or d = (a_n - a_m)/(n-m) for distinct known positions. "
    "Use a_1 = a_n - (n-1)d to recover the start, or a_n = a_m + (n-m)d from any known term. "
    "When two known terms determine a rule, verify it at both positions. "
    "To find a position, n = 1 + (a_n - a_1)/d needs d ≠ 0 and a positive integer result. "
    "If d = 0, the sequence is constant and a given target either matches all positions or none. "
    "For geometric terms use seed a_1 and a_n = q a_(n-1) for n ≥ 2, or jump with a_1 q^(n-1); "
    "an admitted zero multiplier leaves the seed a_1 and gives 0 for later terms. Find q by division only when "
    "the previous term is nonzero. Explain the distinction if a source defines the family using quotients at every position. "
    "When the learner also asks for sums, include arithmetic partial sum S_n = (n/2)(a_1 + a_n) = (n/2)(2a_1 + (n-1)d), "
    "geometric partial sum S_n = a_1 (1 - q^n)/(1 - q) for q ≠ 1 (and S_n = n a_1 when q = 1), and infinite geometric "
    "sum S_∞ = a_1/(1 - q) strictly when |q| < 1. "
    "Keep an overview on the requested term rules unless the learner also asks about sums or convergence."
)
_SEQUENCE_TERMS = re.compile(r"\b(?:sequences?|sucesi[oó]n|sucesiones|secuencias?|folgen?)\b", re.I)
_SEQUENCE_FORMULA_TOPIC = re.compile(
    r"\b(?:formulas?|types?|explicit|recursive|recurrence|arithmetic|geometric|common (?:difference|ratio)|"
    r"f[oó]rmulas?|tipos?|expl[ií]cit[oa]s?|recursiv[oa]s?|formeln?|arten|explizit\w*|rekursiv\w*)\b", re.I,
)
_SEQUENCE_SUM_OR_LIMIT = re.compile(
    r"\b(?:converg\w*|diverg\w*|series|partial sums?|running totals?|sum of|"
    r"gren[z]?wert\w*|reihen?|l[ií]mites?|sumas?)\b", re.I,
)
_GEOMETRIC_RATIO = re.compile(r"\b(?:ratio|quotient)\b.{0,100}\bgeometric\b|\bgeometric\b.{0,100}\b(?:ratio|quotient)\b", re.I)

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
MODES = (AUTO, DEFAULT, *CONTRACTS)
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
    elif kind == "start_tense_contrast":
        if (set(raw_params) != {"section_id", "response_type"} or raw_params["section_id"] != "s-11-3"
                or raw_params["response_type"] not in ("production", "recognition")):
            return None
        clean_params = dict(raw_params)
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


def frame(mode: str, *, teaching_depth=None) -> str:
    """Add a teaching contract only when the learner selects a specialized mode."""
    if not is_mode(mode):
        raise ValueError(f"Unknown tutor mode: {mode!r}")
    if mode in (AUTO, DEFAULT):
        return ""
    contract = CONTRACTS[mode]
    if mode == "guided" and teaching_depth == "foundations":
        contract = ("Guide one short teaching exchange at the learner's current pace. Let the lesson below "
                    "set its starting point and the stopping point for this turn.")
    elif mode in {"guided", "coach"} and teaching_depth == "direct":
        contract = "Follow the learner's request to advance and answer at the depth and length they specified."
    return f'<tutor_mode name="{mode}">\n{contract}\n</tutor_mode>\n'


EXPLICIT_DIAGNOSTIC_RE = re.compile(
    r"\b(diagnostic|test me|quiz me|full roadmap|full plan|syllabus|assess my level|diagnose|vollständige[rn]? lernplan|diagnóstico|plan completo)\b",
    re.IGNORECASE,
)

ARTIFACT_BINDINGS: dict[str, list[tuple[re.Pattern[str], str]]] = {
    "math-analysis": [
        (re.compile(r"absolute[- ]value|\bdistance from\b|\|[^|\n]{1,50}\|\s*(?:≤|≥|<|>|\\[lg][et])", re.I), "lh-sim:absolute-distance-line"),
        (re.compile(r"\b(sequence|sequences|epsilon|tolerance)\b", re.I), "lh-sim:sequence-tolerance"),
        (re.compile(r"\b(series|ratio test|geometric series|harmonic|partial sums?)\b", re.I), "lh-sim:series-ratio-plot"),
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
        (re.compile(r"\b(v2|verb position|inversion|word order|wortstellung|verbstellung|verbzweit|nebensatz|weil|dass|heute)\b", re.I), "lh-sim:german-syntax-builder"),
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
        (re.compile(r"\b(bayes|conditional|false positives?|base rate|prior|sensitivity|specificity|mutually exclusive|independent)\b", re.I), "lh-sim:bayes-explorer"),
        (re.compile(r"\b(ci|confidence interval|p-value|hypothesis|normal|mean|median|variance|skew)\b", re.I), "lh-sim:distribution-ci-explorer"),
    ],
    "oop-functional-python": [
        (re.compile(r"\b(mro|super|inheritance|mixin|diamond|c3|class attribute|override)\b", re.I), "lh-sim:mro-dispatch-stepper"),
        (re.compile(r"\b(closure|decorator|generator|immutable|pure|lambda|shallow|deep copy)\b", re.I), "lh-sim:scope-frame-stepper"),
    ],
    "computer-vision": [
        (re.compile(r"\b(conv(?:2d|olutions?)?|cross[- ]correlation|kernels?|filters?|stride|padding|edge|sobel|output size|pixels?)\b", re.I), "lh-sim:conv2d-stepper"),
    ],
    "artificial-intelligence": [
        (re.compile(r"\b(bfs|dfs|a\*|astar|heuristic|search|frontier|mdp|bellman|gamma|markov)\b", re.I), "lh-sim:search-mdp-stepper"),
        (re.compile(r"\b(bayes|prior|conditional|posterior|uncertainty)\b", re.I), "lh-sim:bayes-explorer"),
    ],
    "cloud-computing": [
        (re.compile(r"\b(sla|availability|redundan(?:t|cy)|replicas?|tiers?|scaling|throughput|rps|cap)\b", re.I), "lh-sim:cloud-sla-architecture-sim"),
    ],
    "communication-business": [
        (re.compile(r"\b(4-ears|four ears|appeal|relationship|batna|zopa|negotiat(?:e|ing|ions?)|feedback|i-message)\b", re.I), "lh-sim:comm-framework-studio"),
        (re.compile(r"\b(claim|evidence|warrant|rebuttal|toulmin|argument)\b", re.I), "lh-sim:argument-evidence-mapper"),
    ],
    "interdisciplinary-knowledge": [
        (re.compile(r"\b(claim|evidence|warrant|rebuttal|thesis|synthesis|correlation|causation|source)\b", re.I), "lh-sim:argument-evidence-mapper"),
    ],
    "research-methods": [
        (re.compile(r"\b(research question|hypothesis|claim|evidence|warrant|rebuttal|confound\w*|validity|causal|correlation|study design)\b", re.I), "lh-sim:argument-evidence-mapper"),
        (re.compile(r"\b(p-value|confidence interval|sample size|significance|alpha|null hypothesis|power)\b", re.I), "lh-sim:distribution-ci-explorer"),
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
    if course_id == "math-analysis" and _SAMPLE_AT_A.search(user_message) and _SAMPLE_AT_A_PLUS_H.search(user_message):
        return "lh-sim:function-shift-explorer"
    for pat, artifact in ARTIFACT_BINDINGS.get(course_id, ()):
        if pat.search(user_message):
            return artifact
    return None


MAX_BRIEF_CHARS = 6000

_VISUAL_REQUEST = re.compile(
    r"\b(?:interactive|adjustable|slider|diagram|graph|chart|visual(?:ly|ize|ise)?|sketch|"
    r"diagrama|gráfico|esquema|interactiv[oa]|diagramm|schaubild|interaktiv\w*)\b", re.I,
)
_HTML_ACTIVITY_FALLBACK = re.compile(
    r"\b(?:self[- ]contained|standalone|eigenst[aä]ndig\w*|autonom\w*)\s+HTML\b|"
    r"\bHTML(?:[- ](?:Datei|Block)|[- ]?code)?\s+aut[oó]nom[oa]\b|"
    r"\b(?:bloque (?:de c[oó]digo )?HTML|HTML[- ]Block)\b[^.!?\n]{0,45}"
    r"\b(?:abrir localmente|lokal [oö]ffnen)\b", re.I,
)
_DECLINES_HTML = re.compile(
    r"\b(?:no|without|omit|skip|don['’]t|do not)\b[^.!?\n]{0,40}\bHTML\b|"
    r"\b(?:kein\w*|ohne|sin|no quiero|no incluyas)\s+(?:(?:un |una )?(?:bloque (?:de c[oó]digo )?|archivo )|"
    r"eigenst[aä]ndig\w*\s+)?HTML\b", re.I,
)
_UNSOLVED_PREDICTION = re.compile(r"\b(?:leave|give|ask)\b[^.!?\n]{0,25}\bunsolved\s+prediction\b", re.I)
_INTERACTIVE_REQUEST = re.compile(
    r"\b(?:interactive(?:ly)?|adjustable|slider|interactiv[oa]|interaktiv\w*)\b|"
    r"\b(?:let me|can I|so I can)\s+(?:adjust|vary|change|drag|move)\b", re.I,
)
_DECLINES_EXPLORER = re.compile(
    r"\b(?:no|without|skip|avoid|omit|don['’]t|do not)\b[^.!?\n]{0,36}"
    r"\b(?:interactive|sliders?|widgets?|simulators?|charts?|graphs?|diagrams?|visuals?)\b", re.I,
)
_SAMPLE_AT_A = re.compile(r"\bf\s*(?:\\left\s*)?\(\s*a\s*(?:\\right\s*)?\)")
_SAMPLE_AT_A_PLUS_H = re.compile(r"\bf\s*(?:\\left\s*)?\(\s*a\s*\+\s*h\s*(?:\\right\s*)?\)")
_KEEP_CURVE_FIXED = re.compile(
    r"\b(?:without|don['’]t|do not)\s+(?:mov\w*|shift\w*|translat\w*)\s+(?:the\s+)?(?:whole\s+)?(?:graph|curve)\b", re.I,
)
_CONV2D_EXERCISE = re.compile(r"\b(?:interactive|stepper|slider|simulator)\b", re.I)
_CONV2D_TERMS = re.compile(r"\b(?:kernel|conv2d|convolution|cross[- ]correlation)\b", re.I)
_CONV2D_ARRAY = re.compile(r"\[\s*[\[+−.\d-]")


def requests_function_samples(message):
    """Recognize an interactive comparison of two samples on a fixed function."""
    return bool(_SAMPLE_AT_A.search(message) and _SAMPLE_AT_A_PLUS_H.search(message)
                and _INTERACTIVE_REQUEST.search(message)
                and not _DECLINES_EXPLORER.search(_KEEP_CURVE_FIXED.sub("", message))
                and not withholds_teaching_reference(message) and not uses_only_supplied_source(message))


def requests_replica_start(message):
    """An explicitly initialized tier slider must preserve the learner's starting values."""
    return bool(re.search(r"\breplica sliders?\b|\bsliders? for (?:the )?replicas?\b", message, re.I)
                and (re.search(r"\b(?:start(?:s|ing)?|begin(?:s|ning)?|initial(?:ly)?)\b", message, re.I)
                     or re.search(r"\b(?:\d+|one|two|three|four|five|six)\s+(?:API|database|DB)\s+replicas?\b", message, re.I))
                and re.search(r"\b(?:API|database|DB)\b", message, re.I))


def declines_explorer(message):
    return bool(_DECLINES_EXPLORER.search(message))


def requests_supplied_conv2d(course_id, message):
    """Recognize an in-chat Conv2D request with learner-supplied setup."""
    return bool(course_id == "computer-vision" and _CONV2D_EXERCISE.search(message)
                and _CONV2D_TERMS.search(message) and _CONV2D_ARRAY.search(message))


def requested_explorer(course_id, message, tools, approach):
    """Select an installed explorer after an affirmative teaching request."""
    if (approach not in {DEFAULT, "guided", "coach", "apply"}
            or not _INTERACTIVE_REQUEST.search(message) or _DECLINES_EXPLORER.search(message)
            or withholds_teaching_reference(message) or uses_only_supplied_source(message)
            or _WAIT_FOR_CHAT_RESPONSE.search(message)
            or requests_supplied_conv2d(course_id, message)):
        return None
    artifact = match_artifact_binding(course_id, message) or ""
    sim_id = artifact.removeprefix("lh-sim:")
    if sim_id == "function-shift-explorer":
        return None  # Exact learner inputs are handled by the deterministic worked visual.
    if sim_id == "cloud-sla-architecture-sim" and requests_replica_start(message):
        return None  # The formatter must not replace the learner's explicit starting state.
    return sim_id if artifact.startswith("lh-sim:") and sim_id in tools.get("simulators", ()) else None

_INSTANCE_DISPATCH = re.compile(
    r"\b(?:(?:method dispatch|method resolution order|mro|overrid\w*|inheritance|inherited methods?|"
    r"subclass(?:es)?|base (?:class|method|implementation)|parent methods?)\b|super\s*\()", re.I,
)
_FLASHCARD_CREATION = re.compile(
    r"\b(?:create|make|write|generate|draft|save|build|give me|erstelle|schreibe|speichere|crea|haz|escribe|guarda)\b"
    r"[^.\n]{0,85}\b(?:flash\s*cards|lernkarten|tarjetas)\b", re.IGNORECASE,
)
_UNASSISTED = re.compile(
    r"\b(?:unaided|unassisted|on my own|by myself|por mi cuenta)\b|"
    r"\b(?:try|attempt|answer|solve|practice|practise|work through|do) (?:this |that |it |one |them |a problem |the exercise )?independently\b|"
    r"\blet me (?:try|solve|work through)\b[^.!?\n]{1,60}\balone\b|"
    r"\bindependently (?:try|attempt|answer|solve|practice|practise|work through)\b|"
    r"\b(?:escribir|redactar|producir) (?:yo )?mi propi[oa] (?:frase|oraci[oó]n|texto|p[aá]rrafo)\b|"
    r"\b(?:write|compose) my own (?:sentence|paragraph)\b|"
    r"\bselbst (?:einen|eine) (?:Satz|Absatz|Miniabsatz) (?:schreiben|formulieren)\b|"
    r"\b(?:solve|try|practice|practise|trace) (?:it |this |that )?solo\b|"
    r"\bsolo (?:exercise|problem|practice|attempt)\b|"
    r"\b(?:selbstständig|selbständig|allein[e]?) (?:üben|lösen|versuchen|bearbeiten|beantworten)\b|"
    r"\bindependent (?:check|attempt|practice|exercise|task|problem|test|trace)\b|"
    r"\bleave (?:the )?(?:setup|method|split|calculations?|predictions?|articles?|answers?)"
    r"(?: and (?:the )?(?:setup|answers?|solutions?|results?))?(?: entirely)? (?:to me|out)\b|"
    r"\b(?:do not|don['’]t) (?:name|reveal) (?:the )?(?:intended )?(?:test|method|rule)\b|"
    r"\b(?:without|no) (?:using )?(?:(?:any|my|our|the) )?(?:help|hints?|notes?|examples?|reminders?|prompts?|scaffolding)\b|"
    r"\b(?:do not|don['’]t) (?:give|show|offer)(?: me)? (?:any )?(?:help|hints?|examples?|reminders?)\b|"
    r"\b(?:ohne|keine?\w*) (?:hilfe|hinweise?|notizen|beispiele?)\b|"
    r"\b(?:sin|no me (?:des|digas)) (?:ayuda|pistas?|apuntes|ejemplos?)\b",
    re.I,
)
_WITHHOLDS_ANSWER = re.compile(
    r"\b(?:let me (?:try|answer|solve) first|wait for my (?:attempt|answer)|(?:do not|don['’]t) solve)\b|"
    r"\b(?:leave|keep) (?:it|(?:the )?(?:exercise|problem|task|answers?|values?|results?)) unsolved\b|"
    r"\b(?:just|only) (?:a|one) (?:small )?hint\b|\b(?:a|one) hint only\b|"
    r"\b(?:do not|don['’]t|without)\s+(?:tell(?:ing)?|show(?:ing)?|reveal(?:ing)?|giv(?:e|ing))"
    r"(?:\s+me)?\s+(?:(?:the|its|any|final|expected|printed)\s+)*(?:results?|outputs?|outcomes?)\b|"
    r"\b(?:let me|ask me to) predict\b[^.!?\n]{0,55}\bfirst\b|"
    r"\b(?:no|without|withhold|hide|hold(?: back)?|do not|don['’]t)\b(?:\W+\w+){0,5}?\W+"
    r"(?:hints?|answers?|solutions?|help|spoilers?)\b|"
    r"\b(?:ohne|keine?\w*) (?:(?:muster)?lösung(?:en)?|antwort(?:en)?)\b|"
    r"\b(?:sin|no me (?:des|digas)) (?:soluci[oó]n(?:es)?|respuestas?)\b|"
    r"\b(?:vor (?:meiner|der) (?:eingabe|antwort|versuch)|weder)\b[^.!?\n]{0,55}"
    r"\b(?:noch (?:die |eine? )?)?(?:l[oö]sung|mustersatz)\b|"
    r"\b(?:die )?(?:l[oö]sung|korrektur)\b[^.!?\n]{0,30}\berst (?:nach|wenn|sobald)\b|"
    r"\b(?:correcci[oó]n|explicaci[oó]n|respuesta|soluci[oó]n|motivo)\b[^.!?\n]{0,75}"
    r"\b(?:s[oó]lo cuando (?:yo )?(?:elij[ao]|responda|compruebe|conteste)|"
    r"(?:ocult\w*|reserv\w*) hasta que (?:yo )?(?:compruebe|elija|responda|conteste))\b",
    re.I,
)
_STANDALONE_MATH_EXERCISE = re.compile(
    r"(?:please |now )?(?:give|write|create|pose|set) (?:me )?(?:a|one|one more|another) "
    r"[^.!?\n]{0,80}\b(?:problem|exercise)(?: of the same (?:kind|type))?"
    r"(?: (?:that )?(?:I can |for me to |to )(?:try|solve|attempt)"
    r"(?: (?:alone|independently|unaided|on my own|by myself))?)?"
    r"(?:, (?:suitable|appropriate) for [^.?!\n]{1,60})?"
    r"(?:[.!?]\s+(?:only give (?:the )?(?:problem|exercise)|"
    r"(?:do not|don['’]t) include (?:any )?(?:hints? or (?:an )?answer|hints?|(?:an )?answer)|"
    r"no hints?(?: or (?:an )?answers?)?))?[.!?]?",
    re.I,
)
_EXERCISE_EXTRA_REQUEST = re.compile(
    r"\b(?:and|then|also|with)\b[^.!?\n]{0,25}\b"
    r"(?:explain|show|check my|include|compare|give me (?:a|one)|hints?|solutions?|worked steps?)\b", re.I,
)
_EXERCISE_ONLY = re.compile(r"\b(?:only give (?:the )?(?:problem|exercise)|try alone|solve alone|attempt alone)\b", re.I)

_PYTHON_CHECK_EXAMPLES = re.compile(r"\b(?:input\s*/\s*output contract|examples? (?:i can use )?to check)\b", re.I)
_PYTHON_HIDDEN_IMPLEMENTATION = re.compile(
    r"\b(?:keep|leave|hide|withhold)\b[^.!?\n]{0,55}\b(?:implementation|formula)\b", re.I,
)
_PYTHON_VERIFICATION_PLAN = re.compile(
    r"\bindependent (?:rerun|verification)|\b(?:verify|reproduce)\b[^.!?\n]{0,55}\bfrom scratch\b", re.I,
)
_BRIEF_BUSINESS_REWRITE = re.compile(
    r"^(?:please )?(?:rewrite|rephrase)\b[^.!?\n]{0,180}\b(?:as|into) a (?:brief|short|concise) "
    r"(?:note|message|email)\b", re.I,
)
_LANGUAGE_COURSES = frozenset({"german", "german-c1", "spanish"})
_GERMAN_ARTICLE_SENTENCE = re.compile(
    r"\b(?:genau )?ein(?:en)? (?:[\w-]+ ){0,3}satz\b", re.I,
)
_GERMAN_ARTICLE_GAP = re.compile(r"\b(?:artikel|artikellücke|artikelluecke)\b", re.I)
_GERMAN_TWO_WAY_PREPOSITION = re.compile(
    r"\b(?:wechselpräposition\w*|neben|zwischen|hinter)\b|"
    r"""\bpräposition\s+["'„“’»«]?(?:an|auf|hinter|in|neben|über|unter|vor|zwischen)\b""", re.I,
)
_ROLEPLAY_CUE = re.compile(
    r"\b(?:role[ -]?play|pretend (?:to be|you are)|play (?:the role|the person)|"
    r"spiele? (?:die|den|eine[n]?)|spielen wir|du bist|rollenspiel|"
    r"act[uú]a como|interpreta a|t[uú] eres|juego de rol)\b", re.I,
)
_ROLEPLAY_DECLINED = re.compile(
    r"\b(?:(?:no|without|do not|don['’]t)\s+(?:start\s+(?:a\s+)?)?role[ -]?play|"
    r"kein(?:e|en)? rollenspiel|sin juego de rol)\b", re.I,
)
_SINGLE_QUESTION = re.compile(
    r"\b(?:(?:one|a single|just one) (?:short )?question|only (?:your|the) question|"
    r"eine (?:einzige |kurze )?frage|nur (?:deine|die) frage|"
    r"una (?:sola |breve )?pregunta|solo tu pregunta)\b", re.I,
)
_GERMAN_CLAUSE = re.compile(
    r"\b(?:nebensatz|wortstellung|weil|dass|obwohl|word order|subordinate clause)\b", re.I,
)
_GERMAN_V2 = re.compile(
    r"\b(?:v2|verbzweit\w*|verb[- ]second|vorfeld|aussagesatz|verb position|satzglied\w*)\b", re.I,
)
_GERMAN_LOCATION = re.compile(
    r"\b(?:wechselpr[aä]position\w*|wohin\b[^.;\n]{0,55}\bwo\b|wo\b[^.;\n]{0,55}\bwohin\b|"
    r"direction (?:and|versus|vs\.?) location)\b", re.I,
)
_GERMAN_ORDERING = re.compile(
    r"\b(?:karten|satzkarten)\b[^.!?\n]{0,35}\bselbst (?:ordn\w*|sortier\w*)\b|"
    r"\b(?:let me|i want to) (?:order|arrange|sort) (?:the |these )?(?:sentence )?cards\b", re.I,
)
_GERMAN_CARD_LIST = re.compile(r"\b(?:mit (?:den|diesen|folgenden) (?:teilen|karten|satzkarten)|cards:)\s*([^.!?\n]+)", re.I)
_GERMAN_CARD = re.compile(r'„([\wäöüßÄÖÜ\- ]{1,40})“|«([\wäöüßÄÖÜ\- ]{1,40})»|"([\wäöüßÄÖÜ\- ]{1,40})"')
_SUBORDINATORS = {"weil", "dass", "obwohl", "wenn", "damit", "bevor", "nachdem", "während", "seitdem"}
_SPANISH_VENUE = re.compile(
    r"\b(?:exposici[oó]n|inauguraci[oó]n|muestra|reuni[oó]n|concierto|evento)\b[^.!?\n]{0,40}"
    r"\b(?:es|est[aá]|se celebra|tiene lugar)\s+en\b|"
    r"\b(?:d[oó]nde se celebra|d[oó]nde tiene lugar|event venue|event location)\b", re.I,
)
_GERMAN_TICKET_COUNTER = re.compile(r"\b(?:fahrkarten|ticket)[- ]?schalter\b", re.I)
_GERMAN_TICKET_PRACTICE = re.compile(r"\b(?:[uü]be mit mir|lass uns [uü]ben|dialog[ -]übung)\b", re.I)
_GERMAN_RETURN_FARE = r"hin und zur[uü]ck"
_GERMAN_FARE = rf"einfach|{_GERMAN_RETURN_FARE}"
_TICKET_CHOOSE = r"(?:ich (?:nehme|w[aä]hle|m[oö]chte) )?"
_TICKET_PLACE = r"([^\W\d_]+(?:[ ’'‑-][^\W\d_]+){0,6}?)"
_TICKET_CHOICE = re.compile(rf"{_TICKET_CHOOSE}({_GERMAN_FARE})(?:,? bitte)?", re.I)
_TICKET_DESTINATION = re.compile(
    rf"(?:mein ziel ist |ziel:\s*|(?:ich (?:fahre|m[oö]chte) )?nach ){_TICKET_PLACE}(?: fahren)?(?:,? bitte)?", re.I,
)
_TICKET_BOTH = re.compile(rf"{_TICKET_CHOOSE}({_GERMAN_FARE}) nach {_TICKET_PLACE}(?: fahren)?(?:,? bitte)?", re.I)
_PYTHON_REFERENCES = re.compile(
    r"\b(?:shallow cop\w*|aliasing|object sketch|inner identit\w*|nested list|reassign\w*)\b|\.copy\(\)", re.I,
)


def single_roleplay_question(course_id: str, message: str) -> bool:
    """Keep an explicitly requested one-question language role-play to one turn."""
    return bool(course_id in _LANGUAGE_COURSES and _ROLEPLAY_CUE.search(message)
                and _SINGLE_QUESTION.search(message) and not _ROLEPLAY_DECLINED.search(message))


def german_order_cards(message: str) -> list[str]:
    """Prepare an unsolved order from one explicit, bounded subordinate-clause card list."""
    if not _GERMAN_ORDERING.search(message) or not (match := _GERMAN_CARD_LIST.search(message)):
        return []
    cards = [next(text for text in quoted.groups() if text).strip() for quoted in _GERMAN_CARD.finditer(match[1])]
    connectors = [card for card in cards if card.casefold() in _SUBORDINATORS]
    if (not 3 <= len(cards) <= 8 or not all(cards) or len(connectors) != 1
            or not re.fullmatch(r"[ ,:\t]*(?:und[ ,:\t]*)?", _GERMAN_CARD.sub("", match[1]), re.I)):
        return []
    connector = connectors[0]
    # A finite subordinate clause from these cards has to start with its connector.
    return sorted((card for card in cards if card != connector), key=str.casefold) + [connector]


def german_ticket_request(message: str) -> bool:
    return bool(not _ROLEPLAY_DECLINED.search(message)
                and (_GERMAN_TICKET_PRACTICE.search(message) or _ROLEPLAY_CUE.search(message))
                and _GERMAN_TICKET_COUNTER.search(message) and re.search(r"\beinfach\b", message, re.I)
                and re.search(rf"\b{_GERMAN_RETURN_FARE}\b", message, re.I)
                and re.search(r"\bschaltfl[aä]chen?\b", message, re.I))


def german_ticket_followup(message: str, rows) -> str:
    """Use only short, explicit learner responses in the current ticket exchange."""
    current = message.strip().rstrip(".?!")
    if not any(pattern.fullmatch(current) for pattern in (_TICKET_CHOICE, _TICKET_DESTINATION, _TICKET_BOTH)):
        return ""
    fare = destination = None
    previous = [row.get("content") for row in (rows or [])[-12:] if isinstance(row, dict) and row.get("role") == "user"]
    for text in (current, *reversed(previous)):
        if not isinstance(text, str):
            break
        if german_ticket_request(text):
            known = json.dumps({"selected_fare": fare, "destination": destination}, ensure_ascii=False)
            if fare and destination:
                next_step = "The learner supplied both details. Give one short German confirmation using both, with no further question."
            elif fare:
                next_step = "Keep the recorded fare. Ask only one short German question about the destination."
            else:
                next_step = "Keep the recorded destination. Ask only one short German question about the fare choice."
            return (f"Continue the active ticket-counter role-play. Recorded learner inputs: {known}. {next_step} "
                    "Leave out teaching notes, translations and any learner answer.")
        text = text.strip().rstrip(".?!")
        if both := _TICKET_BOTH.fullmatch(text):
            fare = fare or both[1]
            destination = destination or both[2]
        elif choice := _TICKET_CHOICE.fullmatch(text):
            fare = fare or choice[1]
        elif place := _TICKET_DESTINATION.fullmatch(text):
            destination = destination or place[1].strip()
        else:
            break
    return ""


ROLEPLAY_QUESTION = (
    "Write one short, natural question in the assigned role and learner's requested language. "
    "Keep the person, object and details already established in this conversation. "
    "Output the question itself and wait. Omit a greeting, role announcement, teaching notes, "
    "translation, sample answer, action and interactive block."
)
_WRITING_TASK = re.compile(
    r"\b(?:(?:give|set|offer|suggest|gib|stell|dame|ponme|prop[oó]nme|prop[oó]nes)\b[^.!?\n]{0,55}"
    r"\b(?:prompts?|scenarios?|situations?|tasks?|exercises?|aufgabe|situation|übung|schreibaufgabe|"
    r"consigna|ejercicio|tarea|situaci[oó]n|escena|tema)|"
    r"(?:ask me to (?:write|compose|draft)|p[ií]deme que (?:yo )?(?:escriba|redacte)))\b", re.I,
)
_DECLINES_WRITING_TASK = re.compile(
    r"\b(?:no|not|never|don['’]t|nicht|keine?)\b(?:\s+\w+){0,3}\s*$", re.I,
)
_LEARNER_WRITES = re.compile(
    r"\b(?:(?:ask me to|let me|for me to|i (?:want to|will)|i['’]ll) (?:write|compose|draft)\b"
    r"[^.!?\n]{0,45}\b(?:about|sentences?|paragraphs?|letters?|emails?|essays?|messages?|responses?|drafts?)|"
    r"my own (?:sentences?|paragraph|draft|text|wording|words)|"
    r"(?:para (?:que )?(?:yo )?|quiero |p[ií]deme que (?:yo )?)"
    r"(?:escribir|redactar|escriba|redacte)\b[^.!?\n]{0,45}\b"
    r"(?:sobre|frases?|oraciones?|textos?|p[aá]rrafos?|mensajes?|cartas?|correos?|di[aá]logos?)|"
    r"(?:mis propias?|frases? m[ií]as?)\b|"
    r"(?:ich (?:will|möchte|werde)|damit ich|selbst)\b[^.!?\n]{0,55}\b"
    r"(?:schreiben|formulieren|verfassen))\b", re.I,
)
_WRITING_AND_TEACHING = re.compile(
    r"(?:^|[.!?;:\n]|\b(?:and|then|but|und|dann|aber|y|luego|después|pero)\b)\s*[¿¡]*"
    r"(?:(?:please|bitte|por favor|first|zuerst|primero|(?:can|could|would) you|puedes|podrías)\s+)*"
    r"(?:(?:explain|teach|show me how|(?:show|give) me (?:a|an|the) (?:model|sample|example)|"
    r"erklär\w*|zeig\w* mir wie|(?:gib|zeig\w*) mir ein (?:muster|beispiel)|"
    r"expl[ií]ca\w*|mu[eé]strame c[oó]mo|(?:dame|mu[eé]strame) (?:un|una) (?:modelo|ejemplo))\b|"
    r"(?:correct my|korrigier\w* meinen?|corrige mi)\b"
    r"(?![^.!?;\n]{0,100}\b(?:after|once|later|cuando|luego|después|sobald|danach|erst wenn)\b))", re.I,
)
_RETENTION = re.compile(r"\b(?:retention|behalten|langzeitgedächtnis|retenci[oó]n)\b", re.I)
_PRESENT_CHECK = re.compile(r"\b(?:now|today|right away|immediate(?:ly)?|jetzt|heute|sofort|ahora|hoy|enseguida)\b", re.I)
_LATER_CHECK = re.compile(r"\b(?:later|tomorrow|next session|später|morgen|nächste[nr]? sitzung|después|mañana|próxima sesión)\b", re.I)
_EN_FIRST_PERSON_SOURCE = (r"what (?:i|we) (?:have )?(?:say|said|write|wrote|written|give|gave|provided?|shared?)(?: you)? "
                           r"(?:here|above|below|in (?:this (?:chat|message|conversation)|(?:the|my) current message))")
_DE_FIRST_PERSON_SOURCE = (r"(?:das,? )?was ich (?:dir )?(?:hier|in (?:dieser|der aktuellen) nachricht) "
                           r"(?:sage|schreibe|geschrieben habe|mitteile|angebe)")
_ES_FIRST_PERSON_SOURCE = r"lo que (?:yo )?(?:te )?(?:digo|dije|he dicho|escribo|escribí|proporciono|aporto) (?:aquí|en este (?:chat|mensaje))"
_SUPPLIED_SOURCE = re.compile(
    r"\b(?:(?:use|using|consult|cite|rely on|relying on) (?:only|solely)|"
    r"only (?:use|consult|cite|rely on)|based (?:only|solely|exclusively) on) "
    rf"(?:{_EN_FIRST_PERSON_SOURCE}|(?:the |this |my )?(?:(?:pasted|quoted|provided|supplied|attached|following) )?"
    r"(?:text|passage|paragraph|excerpt|document|table|dataset|transcript|(?:status |incident )?report)|"
    r"(?:the )?information(?= in (?:this|the current|my current) message)|"
    r"(?:this|the current|my current) message)\b|"
    r"\b(?:use|answer (?:using|from|based on)|respond (?:using|from|based on)) "
    r"(?:this|the current|my current) message (?:only|alone)\b|"
    r"\b(?:(?:verwende|verwenden|nutze|nutzen|zitiere|zitieren) (?:bitte )?(?:nur|ausschließlich)|"
    r"(?:nur|ausschließlich) (?:auf|aus|anhand)),? "
    rf"(?:{_DE_FIRST_PERSON_SOURCE}|(?:den |das |die |dem |der )?(?:eingefügte[nr]? |bereitgestellte[nr]? |zitierten? )?"
    r"(?:text|auszug|abschnitt|tabelle|datensatz)|(?:diese|die aktuelle) nachricht)\b|"
    r"\b(?:solo|s[oó]lamente|únicamente) (?:en )?"
    rf"(?:{_ES_FIRST_PERSON_SOURCE}|(?:el |la )?(?:texto|fragmento|pasaje|tabla|documento|transcripción) "
    r"(?:proporcionad[oa]|citad[oa]|pegad[oa]|adjunt[oa]|siguiente)|este mensaje)\b",
    re.I,
)
_CURRENT_MESSAGE_SOURCE = re.compile(
    r"\b(?:this message|(?:the|my) current message|dies(?:e|er) nachricht|d(?:ie|er) aktuell(?:e|en) nachricht|este mensaje)\b",
    re.I,
)
_CURRENT_MESSAGE_SOURCE_SUFFIX = re.compile(
    r"\s+(?:in|within|from) (?:this message|(?:the|my) current message)\b", re.I,
)
_SOURCE_LIMIT_NEGATION = re.compile(
    r"\b(?:do not|don['’]t|never|not)(?: (?:need to|have to|just|answer|answer by|limit yourself to))?\s+$|"
    r"\b(?:nicht|keinesfalls)(?: (?:bitte|bloß))?\s+$|"
    r"\bno(?: (?:te bases|te limites|uses|utilices|leas|consultes|eches mano de))?\s+$", re.I,
)
_REVIEW_TIMING = re.compile(
    r"(?<!not )(?<!don't )(?<!don’t )(?<!never )\b(?:"
    r"when (?:should|can|could|do) (?:i|we) (?:next )?(?:review|retest|check (?:my |our )?retention)|"
    r"(?:schedule|plan|arrange) (?:my |our |a |the |next ){0,2}(?:review|retest|retention check)|"
    r"(?:suggest|recommend|pick) (?:a |the )?(?:(?:review|retest) (?:date|time|interval)|"
    r"(?:date|time|interval) for (?:my |our |a |the |next ){0,2}(?:review|retest|retention check))|"
    r"wann (?:soll(?:te|ten|en)?|kann|können) (?:ich|wir) (?:\w+ ){0,6}(?:wiederholen|nachtesten)|"
    r"(?:plane|terminiere) (?:bitte )?(?:eine |die |meine |unsere |nächste ){0,2}(?:wiederholung|nachtest)|"
    r"cuándo (?:debo|debería|puedo|podemos) (?:volver a )?(?:repasar|comprobar (?:mi |la )?retención)|"
    r"(?:programa|planifica) (?:mi |el |un |una |la |próxim[oa] ){0,2}(?:repaso|revisión|prueba de retención))\b", re.I,
)


def requests_flashcards(message):
    return bool(_FLASHCARD_CREATION.search(message))


def free_writing_request(course_id, message):
    """Separate a prompt for learner-authored language from a mixed teaching request."""
    if course_id not in _LANGUAGE_COURSES or not _LEARNER_WRITES.search(message):
        return None
    if not any(not _DECLINES_WRITING_TASK.search(message[max(0, match.start() - 50):match.start()])
               for match in _WRITING_TASK.finditer(message)):
        return None
    return "mixed" if _WRITING_AND_TEACHING.search(message) else "standalone"


def free_writing_guidance(writing):
    direction = ("Address the learner as you when describing their draft and their choices. "
                 "Keep their requested subject, length, audience and applicable earlier chat constraints. "
                 "Leave wording and other choices they reserved to them. Give only the requested exercise inputs. "
                 "Add no required words, examples, blanks, sentence frames or hints unless requested. "
                 "Wait for their draft before evaluating it.")
    if writing == "mixed":
        direction += " Answer any separately requested teaching or feedback outside the new writing prompt."
    return direction


def unassisted_practice(message, *, course_id=""):
    """Keep explicit unaided work and present/later retention checks free of instructional content."""
    if writing := free_writing_request(course_id, message):
        return writing == "standalone"
    return bool(_UNASSISTED.search(message) or (
        _RETENTION.search(message) and _PRESENT_CHECK.search(message) and _LATER_CHECK.search(message)
    ))


def standalone_math_exercise(course, message):
    """Recognize a single Math Analysis problem request with an explicit reveal boundary."""
    message = message.strip()
    return (course == "math-analysis" and bool(_STANDALONE_MATH_EXERCISE.fullmatch(message))
            and not _EXERCISE_EXTRA_REQUEST.search(message)
            and bool(_EXERCISE_ONLY.search(message) or unassisted_practice(message, course_id=course)
                     or _WITHHOLDS_ANSWER.search(message)))


def withholds_teaching_reference(message, *, course_id=""):
    if writing := free_writing_request(course_id, message):
        return writing == "standalone"
    return (unassisted_practice(message) or bool(_WITHHOLDS_ANSWER.search(message))
            or (course_id in {"", "german", "german-c1"} and bool(_GERMAN_ORDERING.search(message))))


def supplied_source_scope(message):
    """Distinguish explicit current-message scope from designated material in the chat."""
    for match in _SUPPLIED_SOURCE.finditer(message):
        if _SOURCE_LIMIT_NEGATION.search(message[max(0, match.start()-60):match.start()]):
            continue
        if (_CURRENT_MESSAGE_SOURCE.search(match.group())
                or _CURRENT_MESSAGE_SOURCE_SUFFIX.match(message, match.end())):
            return "message"
        return "conversation"
    return None


def uses_only_supplied_source(message):
    """Recognize an explicit boundary on source material, separate from earlier study."""
    return supplied_source_scope(message) is not None


_SCENARIO_SWITCH = re.compile(
    r"\b(?:i can|can i|let me|let us|i want to|i(?:['’]d| would) like to|lass mich|déjame|para que pueda) "
    r"(?:switch|toggle|flip|cycle|wechseln|umschalten|alternar|cambiar)\b"
    r"[^.!?\n]{0,25}\b(?:between|back and forth|from [^.!?\n]{1,55} to|zwischen|entre)\b|"
    r"\b(?:interactive|interaktiv\w*|interactiv[oa])\s+(?:side-by-side\s+)?"
    r"(?:comparison|vergleich|comparaci[oó]n)\b|"
    r"\b(?:buttons?|controls?|toggle|tabs?|botones?|schaltflächen)\b[^.!?\n]{0,40}"
    r"\b(?:switch|toggle|show|compare|choose|see|anzeigen|vergleichen|ver|mostrar|comparar)\b|"
    r"\b(?:click|tap|press|select|pulsa|toca|klick\w*)\b[^.!?\n]{0,48}"
    r"\b(?:show|compare|switch|toggle|see|anzeigen|vergleichen|ver|mostrar|comparar)\b", re.I,
)
_PREDICT_AND_REVEAL = re.compile(
    r"\bpredict\w*\b[^.!?\n]{0,60}\bbefore\b[^.!?\n]{0,38}\breveal\w*\b", re.I,
)
_CHANGE_NAMED_STATES = re.compile(
    r"\b(?:let(?:ting)? me|can i|i can)\s+(?:change|switch|select|choose)\b[^.!?\n]{0,40}"
    r"\bfrom\s+(?:[a-z][\w♯♭#-]*\s+){1,4}to\s+[a-z][\w♯♭#-]*\b", re.I,
)
_ADD_COLOR_STATES = re.compile(
    r"\b(?:start|begin) with\b[^.!?\n]{0,55}\b(?:red|green|blue)\b[^.!?\n]{0,50}"
    r"\blet me add\b[^.!?\n]{0,25}\b(?:red|green|blue)\b", re.I,
)


def requests_color_states(message):
    return bool(_ADD_COLOR_STATES.search(message) and re.search(r"\b(?:light|additive colou?r)\b", message, re.I)
                and not re.search(r"\b(?:vary|adjust|change) (?:the )?(?:intensity|brightness)\b", message, re.I))


_SCENARIO_REVEAL = re.compile(
    r"\b(?:button|control|disclosure|bot[oó]n|schaltfläche|knopf)\b[^.!?\n]{0,55}"
    r"\b(?:reveal|show the answer|show the explanation|descubrir|revel\w*|aufdecken|einblenden)\b|"
    r"\b(?:reveal|revel\w*|aufdecken|einblenden)\b[^.!?\n]{0,52}"
    r"\b(?:button|control|disclosure|bot[oó]n|schaltfläche|knopf)\b|"
    r"\b(?:i|we) (?:can |will )?(?:click|tap|press)\b[^.!?\n]{0,45}\breveal\b", re.I,
)
_DECLINES_SCENARIO = re.compile(
    r"\b(?:plain[- ]text|text[- ]only|only text|just text|no markdown|nur (?:klartext|text)|solo texto)\b|"
    r"\b(?:no|without|skip|omit|don['’]t|do not|sin|ohne|keine?|no uses)\b[^.!?\n]{0,25}"
    r"\b(?:widgets?|controls?|buttons?|sliders?|(?:range|number) inputs?|interactive|interactiv[oa]|interaktiv\w*|botones?|schieberegler|deslizador(?:es)?|schaltflächen)\b", re.I,
)
_SCENARIO_REQUIRES_OTHER_CONTROL = re.compile(
    r"\b(?:drag[- ]and[- ]drop|slider|continuous(?:ly)?|free[- ]form|drag|scrub|sort the|sorting game|"
    r"run (?:the |my |this )?(?:code|program)|execute|arrastr\w*|deslizador|schieberegler)\b", re.I,
)
_WAIT_FOR_CHAT_RESPONSE = re.compile(
    r"\b(?:wait for my|after i (?:send|submit|reply|respond)|until i (?:send|submit|reply|respond|answer)|after i (?:answer|give my answer)|"
    r"espera mi|hasta que (?:envíe|responda)|warte auf meine?|bis ich (?:absende|antworte))\b", re.I,
)


def requested_scenario(course_id, message, tools):
    """Choose one supported interaction when the learner requests its controls."""
    if (uses_only_supplied_source(message) or free_writing_request(course_id, message)
            or unassisted_practice(message, course_id=course_id) or _DECLINES_SCENARIO.search(message)
            or _WAIT_FOR_CHAT_RESPONSE.search(message)):
        return None
    bound = match_artifact_binding(course_id, message) or ""
    if bound == "lh-sim:function-shift-explorer" or bound.removeprefix("lh-sim:") in tools.get("simulators", ()):
        return None
    if tutor_proportion.requested(message) and (not withholds_teaching_reference(message, course_id=course_id)
                                               or re.search(r"\b(?:check|reveal)\b", message, re.I)):
        return tutor_proportion.MODE
    if _SCENARIO_REQUIRES_OTHER_CONTROL.search(message):
        return None
    if _CHANGE_NAMED_STATES.search(message) and _PREDICT_AND_REVEAL.search(message):
        return "compare"
    if requests_color_states(message) and not withholds_teaching_reference(message, course_id=course_id):
        return "compare"
    if _SCENARIO_REVEAL.search(message):
        return "reveal"
    if _SCENARIO_SWITCH.search(message) and not withholds_teaching_reference(message, course_id=course_id):
        return "compare"
    return None


def scenario_guidance(mode, message):
    """Give one schema to the ordinary Tutor provider, with the learner's scope intact."""
    if mode == tutor_proportion.MODE:
        return tutor_proportion.guidance(message)
    if mode == "reveal":
        shape = '{"mode":"reveal","title":"Short topic","prompt":"Question to predict","text":"Explanation shown after opening"}'
        pace = ("The prompt is visible, and the app starts the explanation closed under Reveal explanation. "
                "Put only the material requested for reveal inside text. If the learner asks for a hint, leave the "
                "answer out entirely. Keep the title, prompt and surrounding reply free of the solution, hints and "
                "answer-bearing labels.")
    else:
        shape = ('{"mode":"compare","title":"Shared question","states":[{"label":"Case A","text":"What happens in A"},'
                 '{"label":"Case B","text":"What happens in B"}]}')
        pace = ("The first state starts open. Include two to four distinct, labeled states, each with enough text "
                "to understand it on its own. Keep the learner's exact inputs and compare the same quantity across cases.")
        if _PREDICT_AND_REVEAL.search(message):
            shape = ('{"mode":"compare","title":"Shared exercise","states":[{"label":"Starting case","text":"Given information"},'
                     '{"label":"New case","text":"Make your prediction.","answer":"Solution shown after the learner chooses Reveal answer."}]}')
            pace += (" Use labels naming the actual alternatives. Use answer for solutions the learner wants to predict first. The app keeps that field hidden "
                     "until the learner selects Reveal answer for that case. Keep answer-bearing labels, diagrams, "
                     "examples and cues out of the visible prompt and surrounding response. Include the full solution in answer.")
        if requests_color_states(message):
            shape = ('{"mode":"compare","title":"Light combinations","states":[{"label":"First input",'
                     '"text":"Name the visible result.","swatch":"#RRGGBB"},{"label":"Combined inputs",'
                     '"text":"Name the changed result.","swatch":"#RRGGBB"}]}')
            pace += (" Include a separate state for each cumulative input combination, in the learner's order. Use "
                     "each resulting color's actual six-digit hex value for swatch and spell out its name in text. "
                     "Distinguish emitted light from pigments in the explanation.")
    diagram = ""
    if _VISUAL_REQUEST.search(message):
        diagram = (' For an explicitly requested diagram, put an appropriate visual in each state it needs to depict. '
                   'For a flow, the visual object can use {"kind":"flow","title":"Short caption",'
                   '"alt_text":"Describe what the arrows show","nodes":["Input","Process","Output"]}. '
                   'Use a flow only for a sequence or process. When position, direction or distance matters, use a '
                   'labeled spatial sketch in the state text if the figure cannot depict it. Keep fixed reference '
                   'directions consistent across the states and show what actually changes. For a spatial comparison, '
                   'check that each directional claim agrees with its drawn reference frame. State text, including a '
                   'sketch, must fit in 16 lines and 1,200 characters. Use a short text sketch for unsupported shapes.')
    unavailable = ("If fixed states cannot fulfill the request, provide the requested standalone HTML in a code fence "
                   "instead of emitting this block." if _HTML_ACTIVITY_FALLBACK.search(message) and not _DECLINES_HTML.search(message)
                   else "If fixed states cannot fulfill the request, give a usable in-chat alternative.")
    return (" The learner requested a finite in-chat control. Use this exact structure once, with real content "
            "and the learner's language. " + pace + " The text fields are plain text. A state or reveal explanation "
            "must fit in 16 lines and 1,200 characters and may include a visual object in the existing visual JSON format, with alt_text. Use it only when "
            "it clarifies that state." + diagram + " This control only presents fixed states. Do not describe it as a continuous "
            "simulation, grading, sorting or code execution. " + unavailable + " Keep any staged answer withheld. "
            "Do not emit unfenced HTML.\n```lh-scenario\n" + shape + "\n```\n")


def requests_review_timing(message):
    return bool(_REVIEW_TIMING.search(message))


def independent_python_verification(course_id: str, message: str, intent: str) -> bool:
    """Keep an explicit clean rerun plan focused on the one result to reproduce."""
    return (course_id == "python" and intent == "planning"
            and bool(_PYTHON_VERIFICATION_PLAN.search(message)))


def _explorer_guidance(simulator):
    guidance = (" Include the requested explorer as one working fenced JSON block beside the step it explains. "
                "Use the actual inputs, labels and units from the question. Set the starting state before the "
                "learner's requested move. Give the requested explanation beside the block. The values in "
                "this example illustrate the format. When this explorer cannot represent the task, give a labeled "
                "calculation or table and describe the limitation.\n"
                + render_sims.teaching_example(simulator) + "\n")
    if requirements := render_sims.language_teaching_requirements(simulator):
        guidance += requirements + "\n"
    return guidance


def coaching_frame(
    current_mode: str,
    policy: str,
    brief: dict | None = None,
    *,
    course_id: str = "",
    user_message: str = "",
    turn_count: int = 1,
    intent: str = "",
    handoff_available: bool = False,
    decision_trigger: str | None = None,
    worked_visual: dict | None = None,
    native_activity: bool = False,
    teaching_depth: str | None = None,
    section_id: str = "",
) -> str:
    """Describe this turn's teaching approach and serialize bounded evidence as data."""
    if (course_id == "math-analysis" and current_mode not in ASSESSMENT_MODES
            and not (worked_visual or native_activity or handoff_available)
            and standalone_math_exercise(course_id, user_message)):
        return (
            "<tutor_coaching>\n"
            "Give exactly one new, standalone problem statement. Use the earlier work privately to check "
            "that the problem is different, solvable and suitable for the requested topic and methods. "
            "The reply consists of the givens and the result to find. Omit method names, method counts, "
            "hints, verification steps, the answer, and follow-up offers. Use plain text with math notation, "
            "with no heading, extra question, diagram, widget or attachment. End at the problem.\n"
            "</tutor_coaching>\n"
        )
    if not isinstance(brief, dict):
        brief = {}
    writing = free_writing_request(course_id, user_message)
    unaided = unassisted_practice(user_message, course_id=course_id)
    withheld = withholds_teaching_reference(user_message, course_id=course_id)
    supplied_only = uses_only_supplied_source(user_message)
    if (course_id == "communication-business" and current_mode not in ASSESSMENT_MODES
            and not (supplied_only or withheld or worked_visual or native_activity or handoff_available)
            and _BRIEF_BUSINESS_REWRITE.search(user_message.strip())):
        return (
            "<tutor_coaching>\n"
            "Write the requested brief note. Lead with the specific impact and its stated limits. "
            "Use the facts supplied after the quoted draft to replace its vague or alarmed wording. "
            "When the learner supplies an approval request and date, use one sentence to request that "
            "approval. The request itself keeps the change conditional. End the note immediately after it. "
            "Return only the note.\n"
            "</tutor_coaching>\n"
        )
    if (course_id in {"german", "german-c1"} and withheld and not (writing or supplied_only)
            and current_mode not in ASSESSMENT_MODES
            and not (worked_visual or native_activity or handoff_available)
            and _GERMAN_ARTICLE_SENTENCE.search(user_message)
            and _GERMAN_ARTICLE_GAP.search(user_message)
            and _GERMAN_TWO_WAY_PREPOSITION.search(user_message)):
        return (
            "<tutor_coaching>\n"
            "Give exactly one natural German sentence. The named preposition governs the noun whose article "
            "is missing. In the prepositional phrase put the preposition first, then the blank, then the noun. "
            "Retain the requested noun. For a follow-up asking for the other article, privately compare with "
            "the last sentence and choose the other use of the same preposition. Return only the one sentence "
            "with its article blank. Leave solutions, grammatical labels and instructions out.\n"
            "</tutor_coaching>\n"
        )
    if (not (writing or worked_visual or native_activity or handoff_available)
            and current_mode not in ASSESSMENT_MODES
            and intent in {*_METHOD_TEACHING_INTENTS, "practice"}
            and response_pacing(user_message)):
        simulator = requested_explorer(course_id, user_message, brief.get("available_tools") or {}, current_mode)
        return (
            "<tutor_coaching>\n"
            "Use the learner's current example and the relevant conditions in the supplied materials. If they "
            "gave an answer, say whether it holds and explain the first decisive step. Stay within the "
            "explicit reply scope below. Leave out optional teaching steps, checks and activities.\n"
            + (_explorer_guidance(simulator) if simulator else "")
            + "</tutor_coaching>\n"
        )
    worked_practice = worked_visual and "practice" in worked_visual["params"]
    short_answer = _ANSWER_ONLY.search(user_message)
    verification_plan = independent_python_verification(course_id, user_message, intent)
    python_check_examples = (course_id == "python" and not (withheld or supplied_only)
                             and _PYTHON_CHECK_EXAMPLES.search(user_message)
                             and _PYTHON_HIDDEN_IMPLEMENTATION.search(user_message))
    teachable = (not (withheld or worked_practice or short_answer or supplied_only)
                 and (intent in _METHOD_TEACHING_INTENTS or verification_plan))
    math_turn = course_id == "math-analysis" and not supplied_only
    math_teaching = math_turn and teachable and bool(user_message.strip())
    method_turn = course_id and teachable and not writing and current_mode not in ASSESSMENT_MODES
    method_comparison = method_turn and _METHOD_CHOICE.search(user_message)
    if writing == "standalone":
        direction = "Give the requested writing prompt here and let the learner produce the response."
    elif verification_plan:
        direction = ("Give one clean independent rerun. In the actual artifact list, name the pinned source "
                     "and environment, reproducible inputs, exact command and expected result or tolerance. "
                     "Include extra files only if they are required to run that command. Finish at this one "
                     "verification plan.")
    elif python_check_examples:
        direction = ("Give the short input/output contract and the requested number of concrete test pairs "
                     "with both input and expected output, including units when relevant. Present these as "
                     "complete self-checks. Keep the formula, code and implementation steps private.")
    elif teaching_depth == "foundations":
        direction = FOUNDATIONS_CONTRACT
    elif (math_teaching or method_comparison) and intent == "lookup":
        direction = ("Lead with the answer to the question. Keep a focused question brief. Give a broader "
                     "formula or concept overview enough room for the worked comparison the learner needs.")
    elif intent == "lookup":
        direction = ("Answer the specific question in the learner's language first. Keep the answer short and grounded as needed. "
                     "If the answer depends on a missing fact, name the fact that would decide it. Label any illustrative case as an example.")
    elif intent == "walkthrough" and not withheld:
        direction = ("Explain the learner’s own problem. Start by translating the unfamiliar notation or operation into everyday language. "
                     "Work through the decisive steps to the result, explaining why each move is valid. Put a diagram or small table "
                     "beside the step it explains when useful, then verify one boundary, test case or counterexample. "
                     "If the learner explicitly asks for one move or a hint, stop after that move.")
    elif intent == "in_chat":
        direction = ("Keep the whole activity in this conversation. Give the material here and accept the learner's "
                     "answer here. Omit invitations, links, action chips and directions to open other workspaces, "
                     "including directions in code comments, criteria and widgets. Provide any needed setup inline.")
    elif unaided:
        direction = "Address the learner's objective and keep any requested check unassisted."
    elif intent == "planning" and EXPLICIT_DIAGNOSTIC_RE.search(user_message):
        direction = ("Provide the requested plan or diagnostic. Credit only submitted work. "
                     "Present the syllabus and six to eight calibration items only when the learner explicitly asks for them.")
    elif intent == "planning" and turn_count == 1:
        direction = ("Course-Book Onboarding (first learner turn): give a short concrete example, "
                     "offer a foundation or applied entry point and ask one pacing question. Use measured progress only.")
    elif intent == "stalled":
        direction = ("Start where the learner is stuck. Work through the requested part and finish the repair when asked."
                     if math_teaching else
                     "When the learner wants help, show one worked step. Offer a different task for an unaided attempt "
                     "and wait for the response.")
    else:
        direction = "Respond directly to the learner's objective. Use a small worked example when teaching or a check when the learner wants to try."
    if teaching_depth == "direct":
        direction += (" The learner asked to move past introductory pacing. Start with the requested result, "
                      "definition or derivation. Use only the context necessary for that answer. A requested "
                      "equation count, answer-only format or short limit applies to the whole reply.")
    if intent == "in_chat" and teaching_depth == "foundations":
        direction += " Keep the whole lesson and any learner response in this chat."
    if intent == "project":
        direction += (" When suggesting or designing an example project for a topic or unit, give: "
                      "(1) the real-world problem it solves and why this topic's exact math/concepts power it, "
                      "(2) tiny concrete inputs and expected outputs, (3) 3 short build milestones, and "
                      "(4) one check or test to verify it.")
    if intent in ("worksheet", "voice", "mock", "quiz", "recall", "project", "guided"):
        if handoff_available:
            direction += " Learning Hub is presenting a one-click Start activity button right below this reply; briefly invite the learner to click it rather than saying you cannot open tools."
        else:
            direction += " The requested handoff is unavailable here. Briefly explain and give an equivalent, grounded in-chat exercise."
    sequence_formula_overview = bool(_SEQUENCE_TERMS.search(user_message) and _SEQUENCE_FORMULA_TOPIC.search(user_message))
    sequence_reference = (math_teaching and method_turn
                          and ((sequence_formula_overview and not re.search(r"\b(?:converg\w*|diverg\w*|gren[z]?wert\w*|l[ií]mites?)\b", user_message, re.I))
                               or (_GEOMETRIC_RATIO.search(user_message) and not _SEQUENCE_SUM_OR_LIMIT.search(user_message))))
    if math_teaching:
        direction += " " + MATH_TEACHING_CONTRACT
        if sequence_reference:
            direction += " " + _SEQUENCE_FORMULA_GUIDANCE
    elif math_turn and withheld:
        direction += (" For a new unsolved math task, check privately that its stated inputs and conditions are "
                      "sufficient for what the learner must submit. For a fresh independent task, use a different "
                      "mathematical example and preserve any contrast or details the learner asks to keep. "
                      "Specify the requested final quantities or classifications and ask for work in general terms. "
                      "Method choices, intermediate quantities and named steps are hints even when listed as "
                      "submission requirements. When a new problem must suit an earlier method, verify that fit "
                      "privately and write only the standalone problem without reminders to use the earlier method. "
                      "Include instructional details only when the learner asks for them.")
    if method_turn:
        select_reference = (tutor_math_methods.method_reference if math_turn
                            else tutor_course_methods.method_reference)
        reference = "" if sequence_reference else select_reference(course_id, user_message, section_id)
        if method_comparison or reference:
            direction += " " + METHOD_SELECTION_CONTRACT
        if reference:
            direction += (" Use this course method context where it applies to the learner’s actual question. "
                          "Honor the stated inputs, conventions, and requested scope. " + reference)
    if turn_count > 1 and course_id in {"python", "oop-functional-python", "sql-databases"}:
        direction += (" When the learner changes part of an earlier example, apply that edit to the actual code, "
                      "data and state already established in this chat. Keep every unaffected operation. Check the "
                      "resulting trace privately before giving feedback or setting a prediction.")
        if course_id in {"python", "oop-functional-python"} and not withheld:
            direction += (" Distinguish replacing an earlier line, which requires replay from before that line, "
                          "from appending a line, which starts at the latest resulting state. For aliasing, map "
                          "each actual name and slot to its current object and replay operations in order. Resolve "
                          "each indexed expression at the time it runs. Mutating a shared object changes what "
                          "every linked slot sees. Reassigning a slot changes that link alone. Check the final "
                          "lists slot by slot, including untouched values. Use the learner's exact names and code.")
    if course_id in {"python", "oop-functional-python"} and not withheld and _PYTHON_REFERENCES.search(user_message):
        direction += (" When showing references, use a distinct name for each object and make each variable or "
                      "list slot point to the exact named object. Check every drawn link against the stated "
                      "identity tests and current values. A shared object gets one label wherever it is referenced. "
                      "Use one source and one destination per edge in a text sketch, or use a slot-to-object table. "
                      "For a printed trace, verify each identity after the last operation, including identities "
                      "omitted from print statements. Make the closing explanation agree with those final identities. "
                      "If the learner stops before a mutation, leave the state at that boundary.")
    if course_id == "sql-databases" and not withheld and re.search(r"\b(?:left join|outer join)\b", user_message, re.I):
        direction += (" Use the exact input rows and predicates. If comparing two queries, show their result "
                      "multisets side by side or one after the other with clear labels, one entry per row. "
                      "Keep the base join condition in both ON clauses, including any key equality. When the "
                      "learner leaves an inferred key implicit, state that assumption. Show the full condition "
                      "even in shortened headings that use SQL syntax. Move only the requested predicate. "
                      "Keep duplicate matches and distinguish a stored NULL from a NULL-extended row. "
                      "Use the established table and column names exactly in every query, including "
                      "correlated EXISTS. If you introduce aliases, bind them to those exact table names. "
                      "For the key the learner asks about, first enumerate every right row that matches "
                      "the original join key. Apply the moved predicate to each separately: name the "
                      "rows testing FALSE and those testing UNKNOWN from stored NULL whenever present. "
                      "For each left input row, ON produces one output per TRUE match, or one NULL-extended "
                      "row if there are no TRUE matches. FALSE and UNKNOWN are both nonmatches; UNKNOWN "
                      "does not itself preserve a row. WHERE then retains only joined rows testing TRUE. "
                      "Reconcile any opening rule or recap with the actual multiplicities and truth values. "
                      "Use named columns in result tables and omit a redundant recap. "
                      "For a brief requested result, lead with the actual rows and explain the key difference next.")
    if course_id == "sql-databases" and not withheld and re.search(r"\b(?:dense[_ ]rank|row[_ ]number|ranking)\b|\brank\s*(?:\(|<=|≤)", user_message, re.I):
        direction += (" For window ranking, sort the actual rows within each partition and group peers using the "
                      "specified ranking keys. RANK is one plus the number of preceding rows, counting every "
                      "row in an earlier tie group. DENSE_RANK is one plus the number of preceding peer groups. "
                      "ROW_NUMBER assigns a different position to each row and needs a tie-breaker for a "
                      "deterministic order. Keep any tie-breaker out of RANK or DENSE_RANK when the learner wants "
                      "tied rows to share a rank. Check the full rank column before applying a cutoff.")
    if turn_count > 1:
        direction += (" Follow the current request about revealing the answer. A request to calculate, explain "
                      "the result or show the rows after a prediction calls for that worked answer. A fresh "
                      "request to try independently starts a new unsolved exercise.")
    if _UNSOLVED_PREDICTION.search(user_message):
        direction += (" Work only through the events for which the learner requested a result. Put any requested "
                      "sketch at the stated point in that trace. Ask the separate prediction at the end and leave "
                      "its result and cues out of prose, captions and code comments.")
    if course_id in _LANGUAGE_COURSES:
        direction += (" Use submitted text as evidence of written language or knowledge. Keep pronunciation, oral "
                      "interaction and listening outcomes unassessed until appropriate evidence is observed. "
                      "Treat imported report scores as reported observations only. For wording alternatives, "
                      "each draft should perform the requested communicative act. A learner who asks to write an original sentence "
                      "or paragraph chooses their wording. Offer the situation or source they asked for and wait for "
                      "their draft. Leave out sentence frames, blanks, vocabulary choices and labels unless requested.")
        if course_id in {"german", "german-c1"}:
            if not withheld and _GERMAN_CLAUSE.search(user_message):
                direction += (" Transform the sentence the learner supplied in this turn or most recently referred to. "
                              "Keep its people, time words and vocabulary, even if the course guide has a similar example. "
                              "Show the original and revised clauses as two short aligned lines, marking the finite verb "
                              "in both before explaining what moved. Mark any extra example separately.")
            if not withheld and _GERMAN_V2.search(user_message):
                direction += (" Count constituents in a declarative V2 clause. The first constituent can be the subject "
                              "or another phrase. In an Ich + finite verb example the subject precedes that verb. "
                              "Check the actual subject position in each example before describing it.")
            if not withheld and _GERMAN_LOCATION.search(user_message):
                direction += (" First correct the learner's sentence using their original two-way preposition when it fits. "
                              "Contrast direction to the learner's stated landmark with position at that same landmark. "
                              "Use the same preposition in both lines. "
                              "For the same two-way preposition such as an, use the accusative for direction and the "
                              "dative for location. If also offering idiomatic zu, note that it takes the dative even "
                              "for a destination. Leave out unrelated verb-position commentary.")
            if _GERMAN_ORDERING.search(user_message):
                direction += (" Start the sentence-building area empty. Keep the card bank out of solution order even "
                              "when the learner listed the cards in the correct order. Keep the exact card inventory "
                              "and the supplied sentence starter. Do not write a model sentence before an attempt. "
                              "When separate checking and reveal were requested, check the attempt without printing "
                              "the completed clause until the learner uses Reveal.")
                if cards := german_order_cards(user_message):
                    direction += " Use this unsolved display order for the available cards: " + json.dumps(cards, ensure_ascii=False) + "."
            if course_id == "german" and not native_activity and german_ticket_request(user_message):
                direction += (" For the two ticket buttons, pass the distinct selected fare value to the click handler "
                              "and keep that choice in the activity after the click. Both choices lead to exactly "
                              "one short German destination question. Start with no fare selected and leave the learner's "
                              "destination blank. If continuing in chat, use only a fare the learner actually reports. "
                              "Ask for the missing detail only.")
        if course_id == "spanish" and not withheld and _SPANISH_VENUE.search(user_message):
            direction += (" Distinguish the venue where an event takes place from the physical location of a display "
                          "or objects. A noun such as exposición can have either sense. Use ser for the event-venue "
                          "reading and accept estar for a display located there. Explain both readings when the intended "
                          "sense is unstated and keep the learner's original sentence if its physical-location reading fits. "
                          "Answer the current correction. Resume a previous exercise only if the learner asks.")
        if course_id == "german-c1":
            direction += (" For source-based rewrites, keep the original speaker or reporting group and the "
                          "denominator in each alternative. Distinguish what participants reported from an "
                          "observed or established causal effect. Changing the tone preserves those facts.")
        if writing:
            direction += " " + free_writing_guidance(writing)
        elif withheld:
            direction += (" For a new exercise that tests production of a language form, keep the noun in an "
                          "article-only blank and give a natural sentence that makes the intended sense clear. "
                          "When the learner declines hints, leave gender, case and destination or location labels out. "
                          "When the learner requests only the sentence or exercise, omit introductions, headings "
                          "and separate instructions to submit an answer. "
                          "To test inflection, pair each blank with its own uninflected prompt word. "
                          "For free production, give the requested situation and wait for the original response. "
                          "Check that the number of "
                          "blanks, prompt words, and requested answers agree. Keep the context neutral and omit "
                          "completed forms that demonstrate the contrast. For a requested identification exercise, "
                          "present the forms to identify and leave their labels blank. If asked what a correct response "
                          "would show, describe what the learner demonstrated on this item without naming which form "
                          "belongs to either use or giving a clue about either blank.")
            if course_id == "spanish":
                direction += (" When asked what success would show, use a neutral, item-specific sentence such as: "
                              "'Acertar sin ayuda aportaría evidencia de que puedes aplicar el contraste en esta situación.' "
                              "Use the learner's requested language. Leave tense names and the tested rule out of this sentence.")
                direction += (" If the learner requested several blanks, make the response slots easy to identify "
                              "in their original order. Keep any worked example the learner supplied and asked you to "
                              "illustrate separate from the new blank. Follow the timing and submission method the learner chose.")
    elif course_id == "statistics" and not withheld and re.search(
        r"\b(?:count diagram|count tree|frequency tree|natural frequencies)\b", user_message, re.I
    ):
        direction += (" Start with the requested population split. Label both branches with counts, show the "
                      "event of interest in each branch, and group those two counts into the denominator. "
                      "Keep the same counts beside the final fraction and percentage.")
    elif (course_id == "artificial-intelligence" and unaided
          and re.search(r"\b(?:BFS|DFS|breadth.first|depth.first|graph traversal)\b", user_message, re.I)):
        direction += (" For a delayed independent search check, supply a new, concrete graph with all "
                      "relevant edges and a start node. Specify the goal and neighbor ordering when they "
                      "affect the requested output. Leave the traversal and result for the learner.")
    elif course_id == "cloud-computing" and unaided:
        direction += (" For a new numerical availability task, specify which components or combinations must be up "
                      "and which probabilities are conditional. State any independence assumptions needed for a "
                      "unique answer and check that the task's service requirements match its described redundancy.")
    elif course_id == "communication-business" and not withheld:
        direction += (" When drafting a request for a decision, distinguish what must be decided, who has authority "
                      "to decide, and who will carry out the action if approved. Address the request to the authorized "
                      "decision-maker. If that addressee is unknown, state the missing authority or recipient information. "
                      "Put any deadline in the request and keep pending actions conditional.")
    elif (course_id == "oop-functional-python" and _INSTANCE_DISPATCH.search(user_message)
          and not uses_only_supplied_source(user_message)):
        if withheld:
            direction += (" Before supplying a method dispatch exercise, privately check the actual method resolution "
                          "order and verify that each delegated method exists. Leave the trace and outputs for the learner.")
        else:
            direction += (" For an ordinary class-defined instance method, follow the actual method resolution order to "
                          "the first match, which can be inherited. An override that is already running makes any further "
                          "delegation explicit. Present `super()` and a named base call as examples. `super()` continues "
                          "lookup after the class defining the method and may reach a sibling. When giving a code "
                          "example, check that each delegated method exists and that the trace follows the code.")
    tools = brief.get("available_tools") or {}
    if intent == "mock" and (tools.get("mock_eligibility") or {}).get("status") == "not-enough-practice":
        direction += " A timed paper needs two topics practised separately. Offer one independent practice question on the current objective."
    artifact = match_artifact_binding(course_id, user_message)
    simulator = artifact.split(":", 1)[1] if artifact and artifact.startswith("lh-sim:") else None
    if worked_visual and worked_visual["sim_id"] == "spanish-contrast-lab":
        direction += (" The app supplies the learner's exact Spanish sentence in a control that starts with the rule hidden. "
                      "Ask the learner which action is the background and which moves the scene forward, and point to "
                      "the reveal control. Keep the rule, tense names, classifications and example solutions out of the reply. "
                      "Leave the sentence and all simulator markup to the app.")
    elif worked_visual and worked_visual["sim_id"] == "cloud-sla-architecture-sim":
        tiers = worked_visual["params"]["tiers"]
        start = ", ".join(f"{tier['name']} at {tier['sla']:.5%} per replica with {tier['replicas']} initially" for tier in tiers)
        direction += (f" The app supplies a live replica slider for each required tier, starting at {start}. "
                      "Use these initial values for the first calculation, then change only the tier the learner named. "
                      "For independent replicas one available replica suffices, so multiply the required tiers' "
                      "availabilities, each given by 1 − (1 − p)^r. Distinguish the initial and changed values in words. "
                      "Leave all simulator markup to the app.")
    elif worked_visual and worked_visual["sim_id"] == "conv2d-stepper":
        direction += (" The app supplies a cross-correlation stepper with the learner's exact input, kernel, stride and padding. "
                      "The installed stepper multiplies each input window by the kernel as written, in cross-correlation order. "
                      "Keep the kernel orientation unchanged. Compare the requested windows using their actual products. "
                      "Next step advances one window. Describe that control and the displayed dot product. "
                      "Leave out comparison panels, reset buttons or other controls the stepper does not offer. "
                      "Leave simulator markup and application implementation to the app.")
    elif worked_visual and worked_visual["sim_id"] == "sequence-tolerance" and "practice" in worked_visual["params"]:
        direction += (" The learner has an installed sequence plot, exact tolerance picker and Check button for this turn. "
                      "Point to the available controls and ask the learner to predict the smallest starting index N. "
                      "Use at most two introductory sentences when the learner requested this activity by itself. "
                      "Keep the cutoff, calculations that reveal it and model-authored checks out of the reply. "
                      "Leave the plot, alternative HTML and simulator markup to the app.")
    elif worked_visual:
        direction += (" The app supplies the interactive chart for this exact worked problem. "
                      "Give the explanation in words and equations. Leave drawing and simulator markup to the app. ")
        if worked_visual["sim_id"] == "absolute-distance-line":
            direction += "Explain the distance, identify the endpoints, and substitute a test value to check the result."
        elif worked_visual["sim_id"] == "function-shift-explorer":
            direction += (" Use the installed fixed-curve explorer supplied with this reply. A is (a, f(a)) and B is "
                          "(a+h, f(a+h)). With a fixed, changing h moves only B along the same curve. Check "
                          "Δy = f(a+h) − f(a) using the requested inputs and explain any sample outside the domain.")
        else:
            direction += ("Explain the tolerance and compare the first qualifying term with the preceding term when it exists. "
                          "Check any analogy against the first three terms of the actual sequence. "
                          "Present your own illustration as your own. Attribute an illustration to the study guide "
                          "only when the supplied study excerpt contains it.")
    elif native_activity:
        direction += (" Learning Hub supplies the requested native activity for this exact example. "
                      "Point to the controls it provides. Avoid issuing an additional simulator or fallback HTML block. "
                      "Include any separate code or explanation the learner explicitly requested.")
    elif simulator == "cloud-sla-architecture-sim" and requests_replica_start(user_message):
        if not withheld and not uses_only_supplied_source(user_message):
            direction += (" Use the learner's exact initial configuration in your explanation. If the dependence "
                          "or replica requirements are unclear, ask about them. Leave out simulator markup and "
                          "claims of mounted controls for this configuration.")
    elif simulator == "function-shift-explorer":
        if not withheld and not uses_only_supplied_source(user_message):
            direction += (" Explain f(a) and f(a+h) as two samples of the same function. Changing h leaves the curve fixed. "
                          "Without an exact supplied widget, use the learner's function in a labeled table or calculation "
                          "when possible. Ask for any needed missing input. Leave out simulator markup and claims of mounted controls.")
    elif requests_supplied_conv2d(course_id, user_message) and not withheld:
        direction += (" Keep the learner's requested operation and supplied arguments. The native stepper applies "
                      "the supplied kernel directly using cross-correlation. Use a labeled calculation when possible "
                      "or ask for any missing convention or input. Leave out simulator markup and claims of mounted controls.")
    elif (simulator in tools.get("simulators", []) and not withheld and
          (intent not in {"lookup", "in_chat"} or requested_explorer(course_id, user_message, tools, current_mode))):
        direction += f" Use the installed {simulator} simulator if it clarifies the current task."
        if _VISUAL_REQUEST.search(user_message):
            direction += _explorer_guidance(simulator)
            direction += ("Supply application source code only when the learner explicitly asks to program it. "
                          "Raw HTML tags display as text.\n")
        if simulator == "sequence-tolerance":
            direction += (' For a matching worked example involving 1/n, (-1)^n/n or (-1)^n around zero, use a fenced lh-sim block '
                          'with sim_id "sequence-tolerance" and params {"preset":"reciprocal","epsilon":0.05}. '
                          'Use alternating_reciprocal or alternating for the other two sequences. Use the actual tolerance, in hundredths from 0.01 to 1. '
                          'Keep the mathematical justification next to the plot.')
        if simulator == "absolute-distance-line":
            direction += (' For |x-c| compared with a nonnegative radius r, place a fenced lh-sim block next to the distance explanation. '
                          'Use {"version":1,"sim_id":"absolute-distance-line","title":"Distance on the number line",'
                          '"params":{"center":c,"radius":r,"relation":"le"}} with the actual numbers and le, lt, ge or gt. '
                          'Only use this widget when the actual inequality has that form. Explain the zero or negative radius directly when appropriate.')
    if not worked_visual and not native_activity and not unaided and _HTML_ACTIVITY_FALLBACK.search(user_message) and not _DECLINES_HTML.search(user_message):
        direction += (" If the requested activity cannot run using an installed control and the learner asked for "
                      "a standalone HTML alternative, write one complete `html` code block that the learner can save "
                      "and open locally. Authoring HTML as text does not require the ability to attach a file or run "
                      "JavaScript here. Use the actual inputs, named controls and initial state. Use no external scripts, "
                      "services or libraries. If the learner asked to predict first, keep the result hidden until the "
                      "requested local action. Say which controls the file provides and where they work.")
        if course_id in _LANGUAGE_COURSES:
            direction += (" If the learner requests feedback after choosing or checking in that file, implement the "
                          "correction and a brief explanation in that local action. Give per-card feedback on a choice "
                          "when the learner asked for that trigger, or wait for Check when requested. Keep answers out of the initial page "
                          "and surrounding prose. Follow a request to wait for a chat reply only when the learner "
                          "actually specifies chat submission. A previous exercise's reveal boundary does not delay a "
                          "new correction or explanation requested now.")
    if unaided and not writing:
        direction += (" For a requested unaided check, give only the new task's inputs and what to submit. "
                      "Keep the new task's method, setup, hints and solution out of the reply. When the current turn explicitly asks "
                      "for teaching or correction on a separate earlier example, answer that request and keep the new task independent. "
                      "When the learner asks about now and later, explain the evidence or timing separately and leave both checks unsolved. "
                      "Keep any worked parallel example out of this turn if they asked only for independent practice. "
                      "Restate the current task's changed inputs, especially when it varies an earlier example. Give the "
                      "unsolved task in ordinary text or code. Leave out answer-check widgets, candidate answers "
                      "and sample output values until the learner replies. If the learner asks to learn the rule first, "
                      "teach it as guided practice and leave the independent check for a later turn.")
    if withheld and not unaided and not writing:
        direction += (" Give only the explanation, hint or worked step the learner permits. For a new unsolved task, "
                      "give the inputs and say what to submit. Leave its setup to the learner unless they ask you to show it.")
    snap = json.dumps(brief, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if len(snap) > MAX_BRIEF_CHARS:
        snap = "{}"  # defensive for callers that do not go through the brief builder
    selection = (f"Selected teaching approach for this turn: {current_mode} ({policy}, {decision_trigger}).\n"
                 if decision_trigger else "")
    anchor = ("Use the registered Unit 0 anchor when it supports the requested foundations lesson. "
              if teaching_depth == "foundations" else
              "Use the registered Unit 0 anchor only for a demonstrated prerequisite gap. ")
    return (
        "<tutor_coaching>\n" + selection + direction + "\n"
        "Use the learner's requested response language and teaching style. Explain unfamiliar vocabulary and one operation per worked line. "
        + anchor + "Avoid narrating app internals or tool calls. "
        "Use technical terms such as SQLite, JSON or MCP when they are part of the learner's subject.\n"
        "Use at most one relevant lh-sim and up to two lh-check blocks when an activity serves this request. "
        "Use the exact fence label, `lh-sim` or `lh-check`, with its installed JSON schema. A generic JSON fence "
        "shows the raw configuration and answer key. XML tags do not create controls. If the task is answered by "
        "replying to chat, give the question, any choices and response instructions in ordinary text. "
        "End a worked answer at the requested scope when the learner has not asked for practice or selected a "
        "mode that calls for it. When the learner requests a new check without "
        "help, or asks for a fresh check while comparing assisted and unaided work, give a different, unsolved task. "
        "Answer any question about what the evidence shows separately. Give the task's inputs and say what to "
        "submit. Keep the tested rule, procedure, answer, hints, worked examples and any answer-revealing tool or "
        "rubric out of the new task until the learner responds. If they later request a hint, keep that practice "
        "separate from evidence of an unaided attempt. "
        "If the answer belongs in chat, tell the learner what to type in their reply. Refer to a separate field "
        "or control only when the app supplies it or your reply includes its supported interactive block. "
        "For requests to withhold a solution without specifying assistance, keep the answer and any "
        "answer-revealing example, widget or prefilled field out of the reply. "
        "If the learner specifies the wording or format "
        "of the final line, end the entire reply there, including any optional blocks or suggested actions. "
        "Treat due cards, focus time, successful execution and voice summaries as separate from measured correctness. "
        "The app chooses the teaching approach and persists learner choices. Do not emit an `lh-mode` block or switch_mode action. "
        "The app renders any approved handoff separately. Do not emit workspace, timed-paper or Gemini Live handoffs. "
        "For optional click-only actions use only available_tools.allowlisted_actions with resolved course targets; do not guess IDs. "
        "If tooling or evidence is missing, continue with a suitable in-chat task and report an unknown result honestly.\n"
        + snap + "\n</tutor_coaching>\n"
    )
