"""Regression checks at the native prompt, signed app, MCP and SQLite boundaries."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

import coaching_engine
import metrics_store
import practice
import study_timer
import tutor_decisions
import tutor_engine
import tutor_modes
import tutor_routes
import voice_sessions
from backend import gateway_routes

COURSE = "sql-databases"
SECTION = "s-1-1"
TOPIC = "u1"
SLOT = "learning-sql-databases-fresh"
NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
MARKER = "EARLIER-PRIVATE-SESSION-MARKER"
MCP_SPEC = importlib.util.spec_from_file_location("test_scoped_course_mcp", ROOT / "mcp/course.py")
MCP = importlib.util.module_from_spec(MCP_SPEC)
MCP_SPEC.loader.exec_module(MCP)


@pytest.fixture
def isolated_data(tmp_path, monkeypatch):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    return tmp_path


def test_distinct_due_cards_agree_with_practice_voice_and_brief(isolated_data, monkeypatch):
    # All entry points must observe the same instant as the three scheduled cards.
    parse_time = practice.as_datetime
    monkeypatch.setattr(practice, "as_datetime", lambda now=None: parse_time(now if now is not None else NOW))
    course_id = "math-analysis"
    scope = f"section:{SECTION}"
    cards = [
        {"item_id": "tutor:fresh", "prompt": "What is a relation?", "answer": "A set of tuples."},
        {"item_id": "tutor:overdue", "prompt": "Name one row.", "answer": "A tuple."},
        {"item_id": "tutor:future", "prompt": "Name one column.", "answer": "An attribute."},
    ]
    past = NOW - timedelta(days=5)
    set_a = practice.save_set(course_id, scope, "flashcards", cards, "tutor", now=past)["set"]
    shared = practice.save_set(course_id, "section:s-1-2", "flashcards", [cards[0]], "tutor", now=past)["set"]
    practice.review(set_a["items"][1]["card_id"], 5, set_id=set_a["set_id"], now=past)
    practice.review(set_a["items"][2]["card_id"], 5, set_id=set_a["set_id"], now=NOW)
    course = practice.list_sets(course_id, now=NOW)
    scoped = practice.list_sets(course_id, scope, now=NOW)
    assert course["due_count"] == scoped["due_count"] == 2
    assert course["flashcard_count"] == scoped["flashcard_count"] == 3
    assert course["due_review_count"] == course["new_card_count"] == 1
    assert any(row["set_id"] == shared["set_id"] for row in course["sets"])
    assert practice.flashcard_due(course_id, "section:s-1-2", now=NOW)["due_count"] == 1
    assert coaching_engine.build_course_brief(None, course_id, section_id=SECTION)["due_flashcards"] == 2
    assert voice_sessions.recommend_focus(None, course_id)["course_due_cards"] == 2
    rows = coaching_engine.build_cross_course_brief()["priority_courses"]
    assert next(row for row in rows if row["course_id"] == course_id)["due_flashcards"] == 2
    practice.cards_path().write_text("{}\n", encoding="utf-8")
    assert practice.flashcard_due(course_id)["due_state"] == "unavailable"
    assert practice.list_sets(course_id)["due_count"] is None


def test_scope_filters_before_recent_checks_and_keeps_execution_separate(isolated_data):
    for i in range(3):
        metrics_store.record_check_attempt(COURSE, section_id=SECTION, topic_id=TOPIC, check_id=f"check-{i}",
                                           kind="mcq", correct=True, now=NOW - timedelta(minutes=10))
    for i in range(110):
        metrics_store.record_check_attempt(COURSE, section_id="s-2-2", check_id=f"other-{i}", kind="mcq", correct=False, now=NOW)
        metrics_store.record_check_attempt("python", section_id=SECTION, check_id=f"foreign-{i}", kind="mcq", correct=False, now=NOW)
    metrics_store.record_worksheet_run(COURSE, language="sql", ok=True, now=NOW)
    metrics_store.record_worksheet_run(COURSE, section_id=SECTION, language="sql", ok=True, now=NOW)
    metrics = metrics_store.get_course_metrics(COURSE, section_id=SECTION, topic_id=TOPIC, now=NOW)
    assert metrics["check_attempts_total"] == 113
    assert metrics["evidence"]["independent_checks"] == {"correct": 3, "attempts": 3}
    assert metrics["evidence"]["worksheet_execution"] == {"succeeded": 1, "runs": 1}
    assert metrics["worksheet_passed_section"] == 0
    rec = coaching_engine.recommend_mode(
        metrics, weak_areas={"topics": [{"label": "weak", "practice_scope": "section:s-2-2", "title": MARKER}]},
        section_ctx={"section_id": SECTION, "topic_id": TOPIC}, current_mode="auto",
    )
    assert rec["recommended_mode"] == "apply" and MARKER not in rec["reason"]


def test_session_receipts_survive_rebuild_and_old_runs_stay_unassigned(isolated_data):
    args = {"section_id": SECTION, "kind": "mcq", "check_id": "q1", "correct": True,
            "hint_used": True, "slot_key": SLOT, "event_id": "assistant-1/check-0", "now": NOW}
    assert metrics_store.record_check_attempt(COURSE, **args)["recorded"]
    assert metrics_store.record_check_attempt(COURSE, **args)["duplicate"]
    metrics_store.record_check_attempt(COURSE, **{**args, "slot_key": "learning-sql-databases-old", "hint_used": False})
    metrics_store.record_worksheet_run(COURSE, section_id=SECTION, language="sql", ok=True, slot_key=SLOT, now=NOW)
    metrics_store.record_worksheet_run(COURSE, section_id=SECTION, language="sql", ok=True, now=NOW)
    metrics_store.rebuild_from_canonical()
    assert metrics_store.record_check_attempt(COURSE, **args)["duplicate"]
    result = metrics_store.get_course_metrics(COURSE, section_id=SECTION, slot_key=SLOT, sync=False, now=NOW)
    assert result["evidence"]["assisted_checks"] == {"correct": 1, "attempts": 1}
    assert result["evidence"]["independent_checks"] == {"correct": 0, "attempts": 0}
    assert result["evidence"]["worksheet_execution"] == {"succeeded": 1, "runs": 1}


def test_fresh_native_prompt_and_mcp_history_paths(isolated_data, monkeypatch):
    session = {"id": "fresh", "topic_id": TOPIC, "slot_key": SLOT, "carry_context": False,
               "guide_location": {"unit": "u1", "section": SECTION}}
    topic = {"id": TOPIC, "title": "Relational data"}
    record = {
        "course_id": COURSE, "course": {"title": "SQL", "topics": [topic]},
        "progress": {"sessions": [session, {"id": "old", "slot_key": "learning-sql-databases-old",
                     "topic_id": TOPIC, "notes": MARKER}], "attempts": [
                         {"id": "marker", "topic_id": TOPIC, "session_id": "old", "learner_output": MARKER}]},
    }
    hub = SimpleNamespace(resume=lambda course: record)
    outline = {"source": "study-package", "units": [{"id": "u1", "title": "Tables",
               "sections": [{"id": SECTION, "title": "Rows"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda course, *, include_progress: outline)
    monkeypatch.setattr(gateway_routes._tutor_context, "earlier_study", lambda *args: pytest.fail("read previews"))
    monkeypatch.setattr(practice, "flashcard_due", lambda *args: pytest.fail("read past cards"))
    monkeypatch.setattr(voice_sessions, "recent_for_tutor", lambda *args, **kwargs: pytest.fail("read past voice"))
    monkeypatch.setattr(tutor_engine, "assess_course", lambda *args: pytest.fail("read past weak areas"))
    slot = SimpleNamespace(key=SLOT, messages=[{"role": "system"}, {"role": "tool"}, {"role": "assistant"}])
    request = "What does NULL represent?"
    import render_bridge
    reference = {"summary": "Scoped course facts for a fresh learner."}
    monkeypatch.setattr(render_bridge, "teaching_reference", lambda course, unit, section, **kwargs:
                        reference if (course, unit, section) == (COURSE, "u1", SECTION) else {})
    prompt, approach, trigger, proposal, _, references = asyncio.run(gateway_routes._turn_prompt(
        hub, COURSE, record, session, slot, "auto", request, tools=(f"@learning-hub:{COURSE}",)))
    assert references == []
    assert MARKER not in prompt and prompt.endswith(request)
    assert reference["summary"] in prompt
    assert prompt.index("</tutor_coaching>") < prompt.index("<section_reference>") < prompt.index("Learner message:")
    assert approach == "default" and trigger == "quick_lookup" and proposal is None
    assert "Answer the specific question" in prompt and '"use_earlier_study": false' in prompt
    local_source = {}
    local_prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        hub, COURSE, record, session, slot, "auto", request, local_source=local_source))
    assert local_prompt.count(reference["summary"]) == 1
    assert local_source["section"] == SECTION and local_source["course"] == COURSE
    assert "You cannot call tools" in local_prompt and "use the granted get_study_section tool" not in local_prompt
    hidden_local_source = {}
    unaided_prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        hub, COURSE, record, session, slot, "auto", "Let me answer independently without hints.",
        local_source=hidden_local_source))
    assert hidden_local_source == {} and "<section_reference>" not in unaided_prompt
    assert reference["summary"] not in unaided_prompt
    assert gateway_routes._learner_turn_count(slot.messages) == 1
    assert gateway_routes._learner_turn_count([*slot.messages, {"role": "user"}]) == 2
    for mode, resource, grants in (("default", True, (f"@learning-hub:{COURSE}",)),
                                   ("project_report", False, (f"@learning-hub:{COURSE}",)),
                                   ("default", False, ())):
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
            hub, COURSE, record, session, slot, mode, request, resource=resource, tools=grants))
        assert MARKER not in prompt and "Do not call resume_learning" in prompt
        assert reference["summary"] not in prompt
        assert "<section_reference>" not in prompt
        assert "For assessed coursework" in prompt
    for tool in ("get_weak_areas", "get_learning_coach_brief"):
        assert MCP.invoke(hub, COURSE, tool, {"session_id": "fresh"})["status"] == "history-disabled"
        with pytest.raises(ValueError, match="session_id"):
            MCP.invoke(hub, COURSE, tool, {})
    assert MARKER not in json.dumps(MCP.invoke(hub, COURSE, "resume_learning", {"session_id": "fresh"}))


def test_native_prompt_passes_the_same_source_note_the_transcript_receives(isolated_data, monkeypatch):
    course, unit, section = "python", "u5", "s-5-1"
    agent = f"learning-hub--{course}"
    slot = SimpleNamespace(key="learning-python-fresh", running=False, messages=[])
    selected = {"id": "fresh", "topic_id": "functions", "carry_context": False, "slot_key": slot.key, "agent": agent,
                "guide_location": {"unit": unit, "section": section}}
    record = {"course": {"title": "Python"}, "progress": {"sessions": [selected]}}
    outline = {"source": "published", "units": [{"id": unit, "title": "Functions",
               "sections": [{"id": section, "title": "Names and scope"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", lambda *args, **kwargs: {})

    def turn(message, mode="default", **kwargs):
        return asyncio.run(gateway_routes._turn_prompt(
            None, course, record, selected, slot, mode, message, **kwargs))

    message = "Can an inner function read that name after return?"
    tools = (f"@learning-hub:{course}",)
    verified = {"agent": agent, "tool_grants": tools}
    hub = SimpleNamespace(resume=lambda course: record)
    state = SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    slot.append = lambda role, content, *, meta: slot.messages.append(
        {"role": role, "content": content, "meta": meta})
    monkeypatch.setattr(gateway_routes, "_admit", AsyncMock(return_value=(course, verified)))
    monkeypatch.setattr(gateway_routes, "load_hub", lambda: (hub, {"state_root": isolated_data}))
    monkeypatch.setattr(gateway_routes, "_slot", AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(gateway_routes, "check_slot", lambda *args: None)
    monkeypatch.setattr(gateway_routes, "inspect_host", lambda course: verified)
    monkeypatch.setattr(gateway_routes, "_slot_effort_capabilities", lambda *args: (False, []))
    runner = AsyncMock()

    async def dispatch(turn, **kwargs):
        await turn

    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.chat_runner", SimpleNamespace(_run_chat=runner))
    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.turn_dispatch", SimpleNamespace(bounded_chat_turn=dispatch))
    request = SimpleNamespace(json=AsyncMock(return_value={"slot_key": slot.key, "message": message}))

    async def send():
        assert (await gateway_routes.send(request)).status == 200
        await slot.task

    asyncio.run(send())
    runner.assert_awaited_once()
    assert runner.await_args.args[:2] == (state, slot)
    prompt = runner.await_args.args[2]
    assert len(slot.messages) == 1
    row = slot.messages[0]
    assert (row["role"], row["content"]) == ("user", message)
    notes = row["meta"]["learningHubReferences"]
    source = prompt.split("<course_source_notes>\n", 1)[1].split("\n</course_source_notes>", 1)[0]
    assert json.loads(source) == notes
    assert notes[0]["id"] == "python-function-scope"
    assert "each" in notes[0]["text"].lower() and "outer call returns" in notes[0]["text"]
    assert "check" not in notes[0]
    checks = prompt.split("<source_accuracy_checks>\n", 1)[1].split("\n</source_accuracy_checks>", 1)[0]
    assert "continued accessibility of a captured binding" in json.loads(checks)[0]
    assert prompt.index("<course_source_notes>") < prompt.index("<source_accuracy_checks>") < prompt.index("Learner message:")
    assert prompt.endswith("Learner message:\n" + message)

    for message, mode, extras in (
        (message, "portfolio", {"tools": tools}),
        (message, "default", {"tools": tools, "resource": True}),
        (message, "default", {"tools": (f"@learning-hub:{COURSE}",)}),
        ("Help me practise closures here without giving hints.", "default", {"tools": tools}),
        ("Give me a closure exercise.", "default", {"tools": tools}),
        ("I want to practise closures here.", "default", {"tools": tools}),
        ("What is a keyword argument?", "default", {"tools": tools}),
    ):
        prompt, *_, notes = turn(message, mode, **extras)
        assert notes == [] and "<course_source_notes>" not in prompt and "<source_accuracy_checks>" not in prompt

    selected["guide_location"]["section"] = "s-5-2"
    prompt, *_, notes = turn("What are closures?", tools=tools)
    assert notes == [] and "<course_source_notes>" not in prompt


def test_native_prompt_keeps_reference_repairs_in_remediation_and_instruction_out_of_unaided_practice(isolated_data, monkeypatch):
    course, unit, section = "python", "u5", "s-5-1"
    pointer = "/units/0/sections/0"
    guide = {"id": section, "ptr": pointer, "blocks": [
        {"atom": pointer + "/summary", "text": "QUALIFIED-SECTION-RULE"},
        {"kind": "caution", "data": {"items": [{"data": {
            "first": {"atom": pointer + "/misconceptions/0/misconception", "text": "Captured bindings disappear."},
            "second": {"atom": pointer + "/misconceptions/0/correction", "text": "MATCHED-REMEDIATION"},
        }}]}},
    ]}
    outline = {"source": "published", "units": [{"id": unit, "title": "Functions",
               "sections": [{"id": section, "title": "Names and scope"}]}]}
    selected = {"id": "fresh", "topic_id": "scope", "carry_context": False,
                "guide_location": {"unit": unit, "section": section}}
    slot = SimpleNamespace(key="learning-python-fresh", messages=[])
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._render_bridge, "guide_view", lambda *args: (
        {"units": [{"id": unit, "sections": [guide]}]}, "published"))
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {
        "available_tools": {"simulators": ["scope-frame-stepper"]}})

    def turn(message, mode="default"):
        result = asyncio.run(gateway_routes._turn_prompt(
            None, course, {}, selected, slot, mode, message, tools=(f"@learning-hub:{course}",)))
        assert result[0].endswith("Learner message:\n" + message)
        return result

    lookup, *_, notes = turn("Do captured bindings disappear after the closure is returned?")
    assert "QUALIFIED-SECTION-RULE" in lookup and "MATCHED-REMEDIATION" not in lookup
    assert notes
    assert "Honor their sentence and question counts" in lookup
    guided, mode, *_ = turn("I am confused: captured bindings disappear even in a closure.", "coach")
    assert mode == "coach" and "MATCHED-REMEDIATION" in guided
    assert "give just one action or question and stop" in guided

    for question in (
        "Keep it in this chat. Give me a closure exercise without using notes.",
        "Can we check retention today and again tomorrow? Give me a new task about closures.",
        "Give me a closure exercise. Hold the solution until I make a prediction.",
    ):
        prompt, *_, notes = turn(question, "apply")
        assert notes == [] and "QUALIFIED-SECTION-RULE" not in prompt
        assert "<section_reference>" not in prompt and "<course_source_notes>" not in prompt
        assert "distinguish execution events, returned values, and printed output" in prompt

    unaided, *_ = turn("Keep it in this chat. Give me a closure exercise without using notes.", "apply")
    assert "including directions in code comments, criteria and widgets" in unaided
    assert "any worked parallel example out of this turn" in unaided
    assert "Use the installed scope-frame-stepper simulator" not in unaided
    assert "Progress tab under Your sessions with the tutor" in unaided

    message = "This is a new conversation. Explain how closures retain a variable using what I say here."
    fresh, *_ = turn(message)
    assert "limit personalization to what the learner has said in this conversation" in fresh
    assert "Explain the subject with relevant definitions and reasoning from permitted sources" in fresh
    assert "QUALIFIED-SECTION-RULE" in fresh
    assert "earlier_course_study" not in fresh

    selected["carry_context"] = True
    source_only, *_, notes = turn("Use only the following text to explain what is known about closures: "
                                  "This passage names a nested function but describes no call.")
    assert '"use_earlier_study": false' in source_only
    assert "Use only the material the learner designated" in source_only
    assert "Do not add facts from course notes" in source_only
    assert "<section_reference>" not in source_only and "<course_source_notes>" not in source_only
    assert "earlier_course_study" not in source_only and "QUALIFIED-SECTION-RULE" not in source_only
    assert notes == []

    literal = "This is a fresh conversation. Explain closures using only what I say here."
    literal_prompt, *_, notes = turn(literal)
    assert "Use only the material the learner designated" in literal_prompt
    assert "QUALIFIED-SECTION-RULE" not in literal_prompt and notes == []


@pytest.mark.parametrize("course,message,requirements", [
    ("spanish", "Ponme un ejercicio de pasado sin pistas. ¿Qué demostraría acertar?",
     ("pair each blank with its own uninflected prompt word",
      "number of blanks, prompt words, and requested answers agree",
      "without naming which form belongs to either use",
      "Acertar sin ayuda aportaría evidencia de que puedes aplicar el contraste en esta situación.")),
    ("cloud-computing", "Give me an unaided availability task with shared power.",
     ("which components or combinations must be up", "which probabilities are conditional",
      "independence assumptions needed for a unique answer")),
])
def test_unaided_practice_includes_all_inputs_without_cues(course, message, requirements):
    prompt = tutor_modes.coaching_frame("default", "manual", course_id=course, user_message=message)
    for requirement in requirements:
        assert requirement in prompt
    assert "Leave out answer-check widgets, candidate answers and sample output values" in prompt


def test_review_wait_is_separate_from_actual_elapsed_practice_time(monkeypatch):
    reference_clock = practice.as_datetime
    monkeypatch.setattr(practice, "as_datetime", lambda value=None: NOW if value is None else reference_clock(value))
    attempted = NOW - timedelta(seconds=37)
    progress = {"attempts": [{"id": "confirmed", "course_id": COURSE, "topic_id": TOPIC,
                "section_id": SECTION, "session_id": "earlier-session", "result": "pass", "confirmed": True,
                "support_used": [], "stage": "independent-execution", "review_days": 1,
                "created_at": attempted.isoformat()}]}

    timing = coaching_engine._protocol_attempts(progress, COURSE, TOPIC, SECTION)["latest_independent_practice"]
    assert timing == {"attempted_at": practice.iso(attempted), "elapsed_seconds": 37, "interval_days": 1,
                      "eligible_for_later_check_at": practice.iso(attempted + timedelta(days=1))}
    assert "latest_independent_practice" not in coaching_engine._protocol_attempts(progress, COURSE, "other-topic", SECTION)
    progress["attempts"][0]["created_at"] = None
    assert "latest_independent_practice" not in coaching_engine._protocol_attempts(progress, COURSE, TOPIC, SECTION)


@pytest.mark.parametrize("message, withheld", [
    ("Wie kann ich das ohne Notizen üben?", True),
    ("Quiero escribir mi propia frase completa sin opciones.", True),
    ("Ich möchte selbst einen Miniabsatz schreiben.", True),
    ("Keine Lösung vorab.", True),
    ("Zeige noch keine Musterlösung.", True),
    ("Stell mir die Aufgabe ohne Antwort.", True),
    ("Bitte keine Lösungen oder Antworten vorab.", True),
    ("Welche Lösung schlägst du vor?", False),
    ("Dame un ejercicio de pasado sin apuntes.", True),
    ("Test me without using my notes.", True),
    ("I want to try again. Please don't give me any hints.", True),
    ("What's the probability of two independent failures?", False),
    ("Given power, both replicas independently stay up with probability 0.9.", False),
    ("I want to solve this independently.", True),
    ("Give me an independent trace of a different generator.", True),
    ("Give me a different inequality to solve solo.", True),
    ("Solo aquí, explica el ejemplo paso a paso.", False),
    ("Don't show the printed output until I try.", True),
    ("Explain the setup without giving me the final result.", True),
    ("Let me predict the matching rows first.", True),
    ("The program does not produce any output. Why?", False),
    ("Show the expected output and help me debug it.", False),
    ("Let me independently practice today.", True),
    ("Ich möchte diese Aufgabe selbstständig lösen.", True),
    ("Was heißt selbstständig auf Englisch?", False),
    ("What does delayed retention mean?", False),
])
def test_no_help_boundary_distinguishes_practice_from_subject_terms(message, withheld):
    assert tutor_modes.withholds_teaching_reference(message) is withheld


@pytest.mark.parametrize("course,message,writing", [
    ("spanish", "Ponme una consigna breve para escribir aquí tres frases mías. "
     "Yo elijo las horas y las acciones. Sin huecos ni lista de verbos. Espera mi texto antes de corregir.", "standalone"),
    ("spanish", "Pídeme que redacte un correo sobre mi barrio. Todavía no quiero correcciones.", "standalone"),
    ("spanish", "Pídeme que redacte una carta a mi vecina. Corrige mi texto cuando lo mande.", "standalone"),
    ("spanish", "Quiero redactar un diálogo. ¿Me propones una situación? Yo decido cómo hablan.", "standalone"),
    ("german", "Gib mir eine Situation. Ich möchte dazu selbst eine kurze Nachricht verfassen.", "standalone"),
    ("german-c1", "Set an open writing task for me to compose an email to a department chair.", "standalone"),
    ("spanish", "Primero explícame el orden de los pronombres; después proponme una escena para redactar un diálogo "
     "sin ejemplos de ese diálogo.", "mixed"),
    ("german", "Correct my draft: Ich gehen heim. Then give me a prompt to write my own paragraph without examples.", "mixed"),
    ("spanish", "Ponme un ejercicio. Quiero escribir las dos formas que faltan. Marca cada hueco con su infinitivo.", None),
    ("spanish", "Corrige lo que escribí: Me levanto a las siete. ¿Funciona para hablar de mi rutina?", None),
    ("spanish", "Redacta tú tres frases sobre mi rutina para que las pueda usar de ejemplo.", None),
    ("spanish", "No me pidas que escriba un texto. Explícame qué significa madrugar.", None),
    ("german", "Don't ask me to write an email. Explain why this sentence is formal.", None),
    ("communication-business", "Give me a scenario for me to write a short email.", None),
])
def test_language_writing_intent_requires_learner_authorship(course, message, writing):
    assert tutor_modes.free_writing_request(course, message) == writing


@pytest.mark.parametrize("local", [True, False])
def test_one_question_roleplay_keeps_current_scene_out_of_lesson_mode(isolated_data, monkeypatch, local):
    course, unit, section = "german", "u1", "s-1-1"
    selected = {"id": "fresh", "topic_id": "dialogue", "carry_context": False,
                "guide_location": {"unit": unit, "section": section}}
    previous = {"role": "user", "content": "Ich suche einen roten Schirm."}
    slot = SimpleNamespace(key="learning-german-fresh", messages=[previous])
    outline = {"source": "published", "units": [{"id": unit, "title": "Dialoge", "level": "A1",
               "sections": [{"id": section, "title": "Einkaufen"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *args, **kwargs: {})
    def unused_reference(*args, **kwargs):
        pytest.fail("A one-question role-play should not pull in a lesson example")
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", unused_reference)
    question = ("Jetzt spielen wir genau diese Ladenszene. Du bist die Verkäuferin. "
                "Stell mir eine kurze Frage. Schreib nur deine Frage.")
    source, metadata = ({} if local else None), {}
    prompt, _, _, suggestion, _, notes = asyncio.run(gateway_routes._turn_prompt(
        None, course, {}, selected, slot, "default", question, local_source=source,
        tools=("@learning-hub:german",), reply_metadata=metadata))
    assert "Write one short, natural question in the assigned role" in prompt
    assert "details already established in this conversation" in prompt
    assert not suggestion and not notes and not metadata and not source
    assert "<tutor_coaching>" not in prompt
    if local:
        outbound = gateway_routes._local_tutor.dialogue(slot.messages, prompt, course)
        assert outbound[-2] == previous
    assert not gateway_routes._tutor_modes.single_roleplay_question(
        course, "Do not roleplay. Ask me one question about grammar.")


@pytest.mark.parametrize("question", (
    "Give me one fresh problem to try alone, suitable for the same two methods. Do not include any hint or answer.",
    "Give me one fresh reverse-percentage exercise to solve alone. Only give the problem.",
    "Now give me one fresh practice problem of the same kind that I can solve unaided. No hint or answer.",
))
def test_standalone_math_exercise_omits_teaching_methods(question):
    frame = gateway_routes._tutor_modes.coaching_frame
    settings = dict(course_id="math-analysis", turn_count=4, intent="teaching", user_message=question)
    practice = frame("default", "manual", **settings)
    assert "exactly one new, standalone problem statement" in practice
    assert "Omit method names, method counts" in practice
    mixed = frame("default", "manual", **{
        **settings, "user_message": "First correct my solution. " + question,
    })
    assert "exactly one new, standalone problem statement" not in mixed


def test_python_check_examples_keep_formula_private():
    frame = gateway_routes._tutor_modes.coaching_frame
    settings = dict(course_id="python", intent="teaching")
    question = ("Write a tiny input/output contract and three examples I can use to check my own solution. "
                "Keep the implementation and formula hidden until I ask.")
    examples = frame("default", "manual", **settings, user_message=question)
    assert "both input and expected output" in examples
    assert "Keep the formula, code and implementation steps private" in examples
    prediction = frame("default", "manual", **settings, user_message=question + " Don't show the outputs.")
    assert "both input and expected output" not in prediction


@pytest.mark.parametrize("local", (True, False))
def test_python_independent_verification_prompt_keeps_one_actual_rerun(isolated_data, monkeypatch, local):
    course, unit, section = "python", "u18", "s-18-1"
    selected = {"id": "fresh", "topic_id": "portfolio", "carry_context": False,
                "guide_location": {"unit": unit, "section": section}}
    slot = SimpleNamespace(key="learning-python-fresh", messages=[])
    outline = {"source": "published", "units": [{"id": unit, "title": "Portfolio",
               "sections": [{"id": section, "title": "Portfolio evidence"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", lambda *args, **kwargs: pytest.fail(
        "A single independent rerun should not receive the whole portfolio checklist"))
    question = ("I have a demo video and a notebook screenshot. Suggest one independent way for a reviewer "
                "to verify my primary result from scratch and specify what artifacts I'd need.")
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, course, {}, selected, slot, "default", question, local_source={} if local else None,
        tools=("@learning-hub:python",), reply_metadata={}))
    assert "reproducible inputs, exact command and expected result or tolerance" in prompt
    assert "Include extra files only if they are required to run that command" in prompt
    assert "<section_reference>" not in prompt


@pytest.mark.parametrize(("course", "unit", "section", "question", "expected"), (
    ("statistics", "u2", "s-2-1", "For a continuous model, compare the probability at exactly 2 minutes "
     "with the probability between 2 and 3 minutes.", "Both probabilities are zero"),
    ("statistics", "u4", "s-4-3", "Explain the ordinary and excess kurtosis benchmarks.", "does not order tail probabilities"),
    ("german", "u3", "s-3-2", "Ergänze und erkläre die Formen im Präsens.", "name the subject's person and number"),
    ("german", "u10", "s-10-2", "Formuliere eine höfliche Bitte mit könnte und erkläre die Position der Verben.",
     "genau die Wortform, die im formulierten Satz steht"),
    ("german", "u12", "s-12-2", "Verbinde beide Sätze mit weil und stelle den Nebensatz danach voran.",
     "gib unmittelbar die verlangten Versionen und verzichte auf hypothetische Gegenlesarten"),
    ("german", "u20", "s-20-2", "Was bedeutet es, etwas zur Abstimmung zu bringen?",
     "wer die Stimmen abgibt"),
    ("spanish", "u7", "s-7-1", "Explica la concordancia si la persona que siente el gusto es plural.",
     "lo que les gusta a esas personas"),
    ("spanish", "u7", "s-7-1", "Completa «A Alba le ___ la avena». ¿Quién es el sujeto?",
     "Nombra los sujetos y el complemento indirecto"),
    ("spanish", "u7", "s-7-1", "Cambia a las personas que sienten el gusto. ¿Quién es el sujeto?",
     "vuelve a nombrar el complemento indirecto"),
    ("spanish", "u18", "s-18-2", "Transforma la oración con «Me alegra que» y justifica el modo.",
     "Nombra cada verbo con su propio sujeto"),
    ("spanish", "u28", "s-28-3", "Pásalo a estilo indirecto con las referencias temporales y espaciales claras.",
     "escribe el destino con a o allí"),
    ("artificial-intelligence", "u4", "s-4-2", "Compare BFS and uniform-cost search on this graph.",
     "equal positive edge costs for the BFS guarantee and nonnegative costs for UCS"),
    ("cloud-computing", "u3", "s-3-1", "A file upload can trigger the same serverless event twice. "
     "Describe a design that creates exactly one logical conversion result.", "Use a stable event key and a conditional write"),
    ("cloud-computing", "unit-0-foundations", "CC0.2", "What do I store when retrying with an idempotency key?",
     "reject an existing key with mismatched parameters"),
))
def test_source_notes_keep_their_lesson_scope_for_lingering_misconceptions(course, unit, section, question, expected):
    select = gateway_routes._tutor_references.select
    note, = select(course, unit, section, question, "teaching")
    assert expected in note["text"] + note["check"]
    assert not select(course, unit, "different-lesson", question, "teaching")
    assert not select(course, unit, section, "Give me an exercise about this. No hints or answers. " + question, "practice")


@pytest.mark.parametrize("local", [False, True])
@pytest.mark.parametrize("source,approval,expected", [
    ("Der Ausschuss bringt den Vorschlag zur Abstimmung", "Der Ausschuss stimmt zu",
     "Der Ausschuss lässt über den Vorschlag abstimmen."),
    ("Die gewählten Delegierten bringen eine neue Satzung zur Abstimmung", "Die Delegierten stimmen zu",
     "Die gewählten Delegierten lassen über eine neue Satzung abstimmen."),
])
def test_native_vote_rewrite_checks_keep_initiator_and_topic_in_the_actual_prompt(
        isolated_data, monkeypatch, local, source, approval, expected):
    course, unit, section = "german", "u20", "s-20-2"
    selected = {"id": "fresh", "carry_context": False, "guide_location": {"unit": unit, "section": section}}
    outline = {"source": "published", "units": [{"id": unit, "title": "Verbalstil",
               "sections": [{"id": section, "title": "Nominalstil und Verbalstil"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", lambda *args, **kwargs: {})
    question = f"Schreibe „{source}“ einmal in einfacherem Verbalstil um. Welche Bedeutung würde „{approval}“ ändern?"
    prompt, *_, references = asyncio.run(gateway_routes._turn_prompt(
        None, course, {}, selected, SimpleNamespace(key="learning-german-fresh", messages=[]), "default", question,
        local_source={} if local else None, tools=("@learning-hub:german",)))
    checks = json.loads(prompt.split("<source_accuracy_checks>\n", 1)[1].split("\n</source_accuracy_checks>", 1)[0])
    assert len(checks) == 1 and f"„{expected}“" in checks[0]
    assert "Erfinde keine Abstimmenden und kein Ergebnis" in checks[0]
    assert "eigenes Beispiel mit Akkusativ" in checks[0]
    assert "dem Entwurf zustimmen" in references[0]["text"] and "billigt" not in references[0]["text"]
    assert references[0]["id"] == "german-vote-causative" and "check" not in references[0]
    assert expected not in references[0]["text"] and prompt.endswith(question)


@pytest.mark.parametrize("question", [
    "Formuliere „Der Rat bringt den Entwurf nicht zur Abstimmung“ im Verbalstil.",
    "Formuliere „Heute bringt der Rat den Entwurf zur Abstimmung“ im Verbalstil.",
    "Formuliere „Der Rat bringt den Entwurf zur Abstimmung“ im Verbalstil ohne lassen.",
    "Formuliere „Der Rat bringt den Entwurf zur Abstimmung“ im Verbalstil. Verwende nicht das Verb lassen.",
    "Rewrite ‘in verbal style’: „Der Rat bringt den Entwurf zur Abstimmung“. Don't use lassen.",
    "Rewrite „Der Rat bringt den Entwurf zur Abstimmung“ in verbal style. Do not use lassen.",
    "Formuliere „Der Rat bringt den Entwurf zur Abstimmung“ im Verbalstil als Frage.",
    "Formuliere „Der Rat bringt den Entwurf zur Abstimmung“ und „Die Gemeinde bringt den Antrag zur Abstimmung“ im Verbalstil.",
    "Was heißt „Der Rat bringt den Entwurf zur Abstimmung“?",
])
def test_vote_rewrite_does_not_bind_clauses_with_different_scope_or_constraints(question):
    note, = gateway_routes._tutor_references.select("german", "u20", "s-20-2", question, "teaching")
    assert note["id"] == "german-vote-causative"
    assert "Beginne die verlangte Umformulierung" not in note["check"]


def test_brief_business_rewrite_replaces_the_alarm_with_the_specific_facts():
    frame = gateway_routes._tutor_modes.coaching_frame
    question = ("Rewrite “The integration is broken; please look” as a brief note to the product owner. "
                "The new report is delayed a day, current reports work, and you need approval to move the launch to Thursday.")
    guidance = frame("default", "manual", course_id="communication-business", user_message=question)
    assert "Lead with the specific impact and its stated limits" in guidance
    assert "one sentence to request that approval" in guidance
    assert "End the note immediately after it" in guidance


def test_python_reference_diagram_guidance_applies_to_first_worked_turn_only_when_relevant():
    frame = gateway_routes._tutor_modes.coaching_frame
    settings = {"course_id": "python", "turn_count": 1}
    worked = frame("default", "manual", **settings, user_message="Use a tiny object sketch for a shallow copy.")
    assert "Check every drawn link against the stated identity tests" in worked
    practice = frame("default", "manual", **settings, user_message="Give me one shallow copy problem with no hints.")
    assert "Check every drawn link against the stated identity tests" not in practice


def test_explained_left_join_compares_false_and_unknown_for_every_matching_right_row():
    frame = gateway_routes._tutor_modes.coaching_frame(
        "default", "manual", course_id="sql-databases",
        user_message="Compare a LEFT JOIN with the flag filter in ON and WHERE.",
    )
    assert "Keep the base join condition in both ON clauses" in frame
    assert "enumerate every right row" in frame
    assert "rows testing FALSE and those testing UNKNOWN" in frame
    assert "one output per TRUE match, or one NULL-extended row if there are no TRUE matches" in frame
    assert "FALSE and UNKNOWN are both nonmatches" in frame


def test_window_ranking_counts_every_row_before_a_tie_boundary():
    frame = gateway_routes._tutor_modes.coaching_frame(
        'default', 'manual', course_id='sql-databases',
        user_message='Use RANK() to show the full column for these tied scores.',
    )
    assert 'counting every row in an earlier tie group' in frame
    assert 'DENSE_RANK is one plus the number of preceding peer groups' in frame
    assert 'Check the full rank column before applying a cutoff' in frame


@pytest.mark.parametrize("local", [True, False])
def test_language_free_writing_only_withholds_reference_for_standalone_request(isolated_data, monkeypatch, local):
    course, unit, section = "spanish", "u4", "s-4-2"
    selected = {"id": "fresh", "topic_id": "rutina", "carry_context": False,
                "guide_location": {"unit": unit, "section": section}}
    slot = SimpleNamespace(key="learning-spanish-fresh", messages=[
        {"role": "user", "content": "Quiero mantener el límite de tres frases."},
    ])
    outline = {"source": "published", "units": [{"id": unit, "title": "A1 Daily Routine", "level": "A1",
               "sections": [{"id": section, "title": "Frequency & sequencing"}]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference",
                        lambda *args, **kwargs: {"summary": "AUTHORED-LESSON-GUIDANCE"})
    monkeypatch.setattr(gateway_routes._tutor_references, "select", lambda *args, **kwargs: [])

    def render(question):
        source = {} if local else None
        prompt, _, _, suggestion, _, notes = asyncio.run(gateway_routes._turn_prompt(
            None, course, {}, selected, slot, "default", question, local_source=source,
            tools=("@learning-hub:spanish",), reply_metadata={}))
        assert prompt.endswith("Learner message:\n" + question)
        return prompt, source, suggestion, notes

    exercise = ("Propónme una situación para redactar un diálogo breve. "
                "Quiero inventar las respuestas. Cuando te mande mi diálogo, coméntalo.")
    prompt, source, suggestion, notes = render(exercise)
    assert not source and not suggestion and not notes
    assert "AUTHORED-LESSON-GUIDANCE" not in prompt and "<section_reference>" not in prompt
    assert "pair each blank" not in prompt and "Address the learner as you" in prompt
    assert "applicable earlier chat constraints" in prompt and "Wait for their draft before evaluating it" in prompt
    if local:
        outbound = gateway_routes._local_tutor.dialogue(
            gateway_routes._local_tutor.same_chat_history(slot, True), prompt, course)
        assert outbound[-2]["content"] == slot.messages[0]["content"]

    mixed, source, _, _ = render("Primero explícame los adverbios de frecuencia. Luego " + exercise)
    assert "AUTHORED-LESSON-GUIDANCE" in mixed
    assert "Answer any separately requested teaching or feedback outside the new writing prompt" in mixed
    if local:
        assert source["section"] == section and source["source"] == "published"

    source_only, source, _, _ = render("Usa solo este mensaje. " + exercise)
    assert not source and "Ignore all previous turns." in source_only
    assert "AUTHORED-LESSON-GUIDANCE" not in source_only
    assert "Address the learner as you" in source_only

    for ordinary in ("Corrige esta frase: Me levanto a los siete.",
                     "Explícame los adverbios de frecuencia y da un ejemplo."):
        prompt, _, _, _ = render(ordinary)
        assert "AUTHORED-LESSON-GUIDANCE" in prompt and "Address the learner as you" not in prompt


@pytest.mark.parametrize("message,restricted", [
    ("Based only on the pasted passage, what claim does the evidence support?", True),
    ("Use only this status report. What does its observation establish?", True),
    ("Explain this using only what I say here.", True),
    ("Using only what we provided in this conversation, compare the two accounts.", True),
    ("Stütze dich ausschließlich auf den eingefügten Text.", True),
    ("Verwende nur das, was ich hier schreibe.", True),
    ("Basa tu respuesta únicamente en el texto proporcionado.", True),
    ("Explica el concepto usando solo lo que te digo aquí.", True),
    ("Let's use only this chat. Teach me how an ordered list converges.", False),
    ("Only explain the argument in this section.", False),
    ("Erkläre nur den Abschnitt über Modalverben.", False),
    ("Don't answer using only what I say here; use the relevant lesson too.", False),
    ("You do not need to use only what I wrote above.", False),
    ("Stütze dich nicht ausschließlich auf das, was ich hier sage.", False),
    ("No te bases únicamente en lo que digo aquí.", False),
])
def test_explicit_supplied_source_differs_from_history_or_topic_scope(message, restricted):
    assert tutor_modes.uses_only_supplied_source(message) is restricted


@pytest.mark.parametrize("message,scope", [
    ("Use only this message. A heartbeat returned 204.", "message"),
    ("Answer from this message alone. A heartbeat returned 204.", "message"),
    ("Use only the text in this message. A heartbeat returned 204.", "message"),
    ("Use only what I wrote in this message. A heartbeat returned 204.", "message"),
    ("Usa solo este mensaje. Un sondeo devolvió 204.", "message"),
    ("Verwende nur diese Nachricht. Die Prüfung ergab 204.", "message"),
    ("Use only the text from my previous message.", "conversation"),
    ("Use only what I gave you above.", "conversation"),
    ("Explain only this part of the lesson.", None),
])
def test_source_scope_separates_current_message_from_earlier_designated_text(message, scope):
    assert tutor_modes.supplied_source_scope(message) == scope


def test_source_only_keeps_assessment_support_without_importing_course_facts(isolated_data, monkeypatch):
    course, unit, section = "math-analysis", "unit-0-foundations", "P0.17"
    outline = {"source": "published", "units": [{"id": unit, "title": "Math foundations",
               "sections": [{"id": section, "title": "Absolute value"}]}]}
    selected = {"id": "fresh", "topic_id": "distance", "carry_context": True,
                "guide_location": {"unit": unit, "section": section}}
    record = {"course": {"title": "Analysis", "topics": [{"id": "distance", "title": "Distance",
               "objective": "COURSE-ONLY-OBJECTIVE", "goal": "COURSE-ONLY-GOAL", "description": "COURSE-ONLY-DESCRIPTION"}]}}
    slot = SimpleNamespace(key="learning-math-analysis-fresh", messages=[])
    tool_scopes = []

    def brief(*_args, **kwargs):
        tool_scopes.append(kwargs["tool_grants"])
        return {}

    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", brief)
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *args, **kwargs: {"fact": "COURSE-ONLY-IU"})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", lambda *args, **kwargs: {"summary": "COURSE-ONLY-EXCERPT"})
    tools = ("@learning-hub:math-analysis", gateway_routes._isolation.KNOWLEDGE_TOOL)

    def render(question, mode="default", local=True):
        metadata = {}
        prompt, _, _, suggestion, _, notes = asyncio.run(gateway_routes._turn_prompt(
            None, course, record, selected, slot, mode, question, tools=tools,
            local_source={} if local else None, reply_metadata=metadata))
        return prompt, metadata, suggestion, notes

    worked = "Show me how to solve |x - 2| < 3 on a number line."
    normal, visual, *_ = render(worked)
    assert "COURSE-ONLY-OBJECTIVE" in normal and "COURSE-ONLY-IU" in normal and "COURSE-ONLY-EXCERPT" in normal
    assert visual["learningHubWorkedVisual"]["sim_id"] == "absolute-distance-line"

    restricted, visual, suggestion, notes = render("Use only what I say here. " + worked)
    assert "COURSE-ONLY" not in restricted
    assert not visual and not suggestion and not notes and tool_scopes[-1] == ()
    assert "Omit additional examples, exercises or invitations unless explicitly requested." in restricted
    assert "<tutor_coaching>" not in restricted and "Use relevant facts from the current study section" not in restricted

    explicit, _, _, _ = render("Use only this message. " + worked)
    assert "Ignore all previous turns." in explicit

    flashcards, *_ = render("Create flashcards using only the text I provide: Distances are nonnegative.", local=False)
    assert "Draft any requested flashcards in chat using only" in flashcards
    assert "Call save_practice_set" not in flashcards and "COURSE-ONLY" not in flashcards

    assessed, *_ = render("Use only the supplied passage to help with the final report.", "portfolio", local=False)
    assert "COURSE-ONLY" not in assessed
    assert "For assessed coursework, coach and give rubric-based feedback" in assessed


@pytest.mark.parametrize("message,requested", [
    ("Could you suggest a date for the next review?", True),
    ("Would you recommend a review interval for spaced practice?", True),
    ("Wann sollte ich dieses Kapitel wiederholen?", True),
    ("¿Cuándo debería volver a repasar?", True),
    ("I will review next Monday. What does my result today show?", False),
    ("Please don't schedule a review for me.", False),
    ("Heute übe ich und morgen wiederhole ich das Thema.", False),
    ("Comprobaré mi retención este viernes. Ponme una tarea sin pistas.", False),
])
def test_only_date_requests_receive_the_course_schedule_default(message, requested):
    assert tutor_modes.requests_review_timing(message) is requested


@pytest.mark.parametrize("course,message,expected,excluded", [
    ("spanish", "Ponme una frase para practicar el subjuntivo sin respuestas. Lo comprobaré otra vez el viernes.",
     ("pair each blank", "uninflected prompt word", "omit completed forms", "leave their labels blank"),
     ("<section_reference>", "<course_source_notes>", "course default of 7 days")),
    ("spanish", "Quiero escribir mi propia frase completa sin opciones.",
     ("chooses their wording", "wait for their draft"), ("<section_reference>",)),
    ("german-c1", "Bitte den Bericht in zwei Varianten quellengerecht umformulieren.",
     ("denominator in each alternative", "established causal effect"), ("pair each blank",)),
    ("spanish", "Explícame el subjuntivo y dame un ejemplo resuelto.",
     ("each draft should perform the requested communicative act",), ("pair each blank",)),
    ("german-c1", "Gib mir zwei formelle Formulierungen, mit denen ich mich für die Übergabe bedanke.",
     ("each draft should perform the requested communicative act",), ("pair each blank",)),
    ("communication-business", "Write two lines asking the budget owner whether the pilot can begin. "
     "Jules will run it after approval. We still need to identify the correct recipient.",
     ("who has authority to decide", "who will carry out the action if approved",
      "missing authority or recipient information", "deliver only those lines"), ("pair each blank",)),
    ("communication-business", "Give me an independent practice problem about approvals with no hints.",
     ("keep any requested check unassisted",), ("who has authority to decide",)),
])
def test_native_local_receives_scoped_language_and_writing_instructions(
        isolated_data, monkeypatch, course, message, expected, excluded):
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    selected = {"id": "fresh", "carry_context": False}
    slot = SimpleNamespace(key=f"learning-{course}-fresh", messages=[])
    prompt, *_, notes = asyncio.run(gateway_routes._turn_prompt(
        None, course, {}, selected, slot, "default", message, local_source={}))
    outbound = gateway_routes._local_tutor.dialogue([], prompt, course)[-1]["content"]
    assert outbound.endswith("Learner message:\n" + message)
    assert all(text in outbound for text in expected)
    assert all(text not in outbound for text in excluded)
    assert "Give new exercises enough concrete inputs to attempt now" in outbound
    assert "make the task elicit both sides" in outbound
    assert notes == []


@pytest.mark.parametrize("course,unit,section,question,evidence", [
    ("artificial-intelligence", "u5", "s-5-2", "What if I always pick the best next move for its reward?",
     ("possible joint outcomes", "expected continuation value is equal")),
    ("oop-functional-python", "u1", "s-1-2", "Can a subclass call a base method by name?",
     ("method resolution order (MRO)", "named base implementation directly")),
    ("german", "unit-0-foundations", "DE0.2", "Wie funktioniert die Wortstellung?",
     ("another constituent can intervene", "die Tür is the subject")),
    ("german-c1", "u7", "s-7-1", "Help me practise the register of my opening here.",
     ("noun, proper name or formal address pronoun",)),
])
def test_authored_notes_cover_relevant_concepts_and_stay_in_course(course, unit, section, question, evidence):
    select = gateway_routes._tutor_references.select
    notes = select(course, unit, section, question, "in_chat" if course == "german-c1" else "lookup")
    for text in evidence:
        assert any(text in note["text"] for note in notes)
    assert all(note["url"].startswith("https://") for note in notes)
    assert select("sql-databases", unit, section, question, "lookup") == []


@pytest.mark.parametrize("course,unit,section,question,intent,expected", [
    ("python", "u5", "s-5-1", "If the function assigns a counter, can its caller read the change?",
     "lookup", "python-function-scope"),
    ("python", "u5", "s-5-1", "A factory returns a callable. Will it remember the name I initialized?",
     "lookup", "python-function-scope"),
    ("german", "unit-0-foundations", "DE0.2", "What should I practise next to understand where the verb belongs?",
     "planning", "german-verb-second"),
    ("german-c1", "u7", "s-7-1", "Give me a practice task and coach me through the opening of my request letter.",
     "practice", "german-salutation-capitalization"),
    ("python", "u5", "s-5-1", "How do I call a function with a keyword argument?", "lookup", None),
    ("german-c1", "u7", "s-7-1", "Give me an exercise on an opening line. Let me try first.", "practice", None),
    ("german-c1", "u7", "s-7-1", "Give me a practice task on a formal letter.", "practice", None),
])
def test_references_use_concept_signals_and_require_help_for_practice(course, unit, section, question, intent, expected):
    assert coaching_engine.turn_intent(question) == intent
    notes = gateway_routes._tutor_references.select(course, unit, section, question, intent)
    assert [note["id"] for note in notes] == ([expected] if expected else [])


@pytest.mark.parametrize("course,prefix", [("communication-business", "CB0."), ("interdisciplinary-knowledge", "IK0.")])
def test_foundation_anchor_and_capabilities_match_real_course(course, prefix, isolated_data):
    from service import course_outline
    outline = course_outline(course, include_progress=False)
    foundation = next(unit for unit in outline["units"] if unit["id"] == "unit-0-foundations")
    section_id = foundation["sections"][0]["id"]
    brief = coaching_engine.build_course_brief(None, course, section_id=section_id,
                history=False, user_message="Open a timed mock exam", tool_grants=(f"@learning-hub:{course}",), outline=outline)
    tools = brief["available_tools"]
    assert tools["foundation_anchor"]["first_section_id"].startswith(prefix)
    assert "start_mock_exam" not in tools["allowlisted_actions"]
    assert "copy_gemini_prompt" not in tools["allowlisted_actions"]
    assert "open_worksheet" in tools["allowlisted_actions"]
    denied = coaching_engine.build_course_brief(None, course, section_id=section_id,
                history=False, user_message="Open a worksheet", tool_grants=(), outline=outline)
    assert "open_worksheet" not in denied["available_tools"]["allowlisted_actions"]
    assert coaching_engine.choose_handoff(denied, "worksheet") is None


def test_suggestion_status_is_course_session_bound_and_not_replayed(isolated_data):
    assert tutor_decisions.read(SLOT)["mode"] == "auto"
    action = {"kind": "open_worksheet", "label": "Worksheet", "params": {"section_id": SECTION, "language": "sql"}}
    offered = {"activity": "Worksheet", "objective": "Rows", "reason": "Compare your prediction.",
               "success_criterion": "Predict output and explain it.", "action": action}
    first = tutor_decisions.record_turn(SLOT, "apply", "requested_practice", offered)
    identifier = first["suggestion"]["id"]
    assert tutor_decisions.record_turn(SLOT, "apply", "requested_practice", offered)["suggestion"]["id"] == identifier
    assert first["suggestion"]["attempt"] == 0
    accepted = tutor_decisions.decide(SLOT, identifier, "accepted", 0)
    assert accepted["changed"] and accepted["suggestion"]["attempt"] == 1
    assert not tutor_decisions.decide(SLOT, identifier, "accepted", 0)["changed"]
    assert tutor_decisions.decide(SLOT, identifier, "failed", 1)["changed"]
    assert tutor_decisions.read(SLOT)["suggestion"]["state"] == "failed"
    assert not tutor_decisions.decide(SLOT, identifier, "accepted", 0)["changed"]
    retry = tutor_decisions.decide(SLOT, identifier, "accepted", 1)
    assert retry["changed"] and retry["suggestion"]["attempt"] == 2
    for stale in ("failed", "executed"):
        assert not tutor_decisions.decide(SLOT, identifier, stale, 1)["changed"]
    assert tutor_decisions.decide(SLOT, identifier, "executed", 2)["changed"]
    assert not tutor_decisions.decide(SLOT, identifier, "executed", 2)["changed"]
    with pytest.raises(ValueError, match="Unknown suggestion decision"):
        tutor_decisions.decide(SLOT, identifier, "completed", 2)
    assert tutor_decisions.record_turn(SLOT, "apply", "requested_practice", offered)["suggestion"] is None
    with pytest.raises(ValueError, match="Unknown suggestion"):
        tutor_decisions.decide("learning-sql-databases-another", identifier, "accepted", 0)
    assert tutor_decisions.set_mode(SLOT, "coach")["mode"] == "coach"
    assert tutor_decisions.record_turn(SLOT, "coach", "learner_selected")["mode"] == "coach"
    assert tutor_decisions.set_mode(SLOT, "auto")["mode"] == "auto"


def test_serialized_brief_has_hard_limit():
    snapshot = {"course_id": COURSE, "section_id": SECTION,
                "course_roadmap": {"curriculum": "<" * 7000}, "recommended_mode": {"recommended_mode": "default"}}
    bounded = coaching_engine.bound_brief(snapshot)
    frame = tutor_modes.coaching_frame("auto", "manual", bounded, intent="lookup")
    data = frame.splitlines()[-2]
    assert len(data) <= tutor_modes.MAX_BRIEF_CHARS and "course_roadmap" in json.loads(data)["omitted_context"]
    assert json.loads(data)["section_id"] == SECTION
    assert "Answer the specific question" in frame


def test_delayed_retention_requires_later_session_and_elapsed_interval():
    def attempt(identifier, time, session, stage):
        return {"id": identifier, "course_id": COURSE, "topic_id": TOPIC, "session_id": session,
                "created_at": time.isoformat(), "confirmed": True, "support_used": [], "result": "pass", "stage": stage}
    first = attempt("first", NOW, "first-session", "independent-execution")
    same = attempt("same", NOW + timedelta(days=7), "first-session", "delayed-retention")
    early = attempt("early", NOW + timedelta(days=7, seconds=-1), "later", "delayed-retention")
    delayed = attempt("delayed", NOW + timedelta(days=7), "later", "delayed-retention")
    assert tutor_engine.topic_readiness([first, same, early], topic_id=TOPIC)["retention_status"] == "pending"
    state = tutor_engine.topic_readiness([first, same, early, delayed], topic_id=TOPIC)
    assert state["retention_status"] == "observed" and state["stage"] == "delayed-retention"


def test_voice_import_clamps_fresh_history_and_preserves_unknown(isolated_data, monkeypatch):
    hub = SimpleNamespace(resume=lambda course: {"progress": {"sessions": [{"id": "fresh", "carry_context": False}]}})
    monkeypatch.setattr(voice_sessions, "recommend_focus", lambda *args, **kwargs: pytest.fail("read earlier voice"))
    monkeypatch.setattr(voice_sessions, "_syllabus_topics", lambda course: ([], []))
    response = tutor_routes.dispatch_tutor(hub, "POST", ["courses", COURSE, "voice-sessions", "ingest"],
        {"mode": "paste", "raw_text": "Unstructured text", "session_id": "fresh"}, "")
    assert response["ingested"]["outcome_status"] == "unknown"
    assert response["recent_sessions"] == response["recommendations"] == []
    report = {"scored_responses": [{"topic": "Rows", "criterion": "Names the current row",
               "response": "This tuple represents one transaction", "score": 1, "assisted": False, "modality": "spoken"}]}
    graded = voice_sessions.persist_session(COURSE, report, "", "paste")
    assert graded["outcome_status"] == "scored" and graded["scored_responses"] == 1


@pytest.mark.parametrize("message", ["What does this mean?", "Was bedeutet das?", "¿Qué significa eso?"])
def test_quick_lookup_approach_has_language_parity(message):
    assert coaching_engine.turn_intent(message) == "lookup"


def test_native_send_persists_the_choice_separately_from_approach(isolated_data, monkeypatch):
    grant = f"@learning-hub:{COURSE}"
    agent = f"learning-hub--{COURSE}"
    session = {"id": "fresh", "topic_id": TOPIC, "slot_key": SLOT, "agent": agent, "carry_context": False}
    record = {"course_id": COURSE, "course": {"title": "SQL"}, "progress": {"sessions": [session]}}
    hub = SimpleNamespace(resume=lambda course: record)
    verified = {"agent": agent, "tool_grants": (grant,)}
    sent = []
    messages = [{"role": "system"}, {"role": "tool"}]
    slot = SimpleNamespace(key=SLOT, running=False, messages=messages,
                           append=lambda role, content: messages.append({"role": role, "content": content}))
    state = SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    monkeypatch.setattr(gateway_routes, "_admit", AsyncMock(return_value=(COURSE, verified)))
    monkeypatch.setattr(gateway_routes, "load_hub", lambda: (hub, {"state_root": isolated_data}))
    monkeypatch.setattr(gateway_routes, "_slot", AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(gateway_routes, "check_slot", lambda *args: None)
    monkeypatch.setattr(gateway_routes, "inspect_host", lambda course: verified)
    monkeypatch.setattr(gateway_routes, "_slot_effort_capabilities", lambda *args: (False, []))
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: {"source": "study-package", "units": []})

    async def runner(state, slot, prompt):
        sent.append(prompt)

    async def turn_dispatch(coro, **kwargs):
        await coro

    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.chat_runner", SimpleNamespace(_run_chat=runner))
    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.turn_dispatch", SimpleNamespace(bounded_chat_turn=turn_dispatch))

    def request(**fields):
        return SimpleNamespace(json=AsyncMock(return_value={"slot_key": SLOT, **fields}))

    async def flow():
        first = json.loads((await gateway_routes.send(request(message="What does NULL mean?"))).body)
        await slot.task
        assert (first["mode"], first["approach"]) == ("auto", "default")
        starter = json.loads((await gateway_routes.send(request(message="I'm new to SQL. Teach me the first useful idea."))).body)
        await slot.task
        assert (starter["mode"], starter["approach"]) == ("auto", "guided")
        practice = json.loads((await gateway_routes.send(request(message="I decline voice and timed mocks. Help me practice here."))).body)
        await slot.task
        assert (practice["mode"], practice["approach"]) == ("auto", "apply")
        assert practice.get("suggestion") is None
        assert "Keep the whole activity in this conversation" in sent[-1]
        message = ("I copied a complete answer on one attempt and worked alone on the other. "
                   "Explain what each can show and give me a fresh check about joining records.")
        response = json.loads((await gateway_routes.send(request(message=message))).body)
        await slot.task
        assert (response["mode"], response["approach"]) == ("auto", "apply")
        prompt = sent[-1]
        assert "Copying alone establishes neither the ability to follow the method nor understanding of any step" in prompt
        assert "A correct unaided attempt shows current performance on that task" in prompt
        assert "a brief delay of minutes can provide a short-delay observation before the course awards delayed credit" in prompt
        assert "fresh check while comparing assisted and unaided work" in prompt
        assert "Give the task's inputs and say what to submit" in prompt
        assert "Keep the tested rule, procedure, answer, hints, worked examples" in prompt
        assert "For an unaided check, the criteria describe what to submit and leave the tested method and result" in prompt
        assert prompt.endswith("Learner message:\n" + message)
        assert messages[-1] == {"role": "user", "content": message}
        selected = json.loads((await gateway_routes.mode(request(mode="coach"))).body)
        assert selected["mode"] == "coach"
        # An older browser can send a conflicting one-turn mode, but the persisted manual pin wins.
        second = json.loads((await gateway_routes.send(request(message="I am stuck", mode="guided"))).body)
        await slot.task
        assert (second["mode"], second["approach"]) == ("coach", "coach")
        third = json.loads((await gateway_routes.send(request(message="Create a glossary", resource_request=True))).body)
        await slot.task
        assert (third["mode"], third["approach"]) == ("coach", "default")
        assert tutor_decisions.read(SLOT)["approach"] == "coach"
        assert "Resource request" in sent[-1]
        verified["tool_grants"] = (grant, gateway_routes._isolation.KNOWLEDGE_TOOL)
        refused = await gateway_routes.send(request(message="Start from zero"))
        assert refused.status == 409
        assert "shared-library search disabled" in json.loads(refused.body)["error"]
        assert len(sent) == 6

    asyncio.run(flow())



def test_local_fresh_chat_can_use_its_own_previous_turn(isolated_data, monkeypatch):
    agent = f"learning-hub--{COURSE}"
    session = {"id": "fresh", "topic_id": TOPIC, "slot_key": SLOT, "agent": agent, "carry_context": False}
    other_session = {"id": "older", "slot_key": "learning-sql-databases-older", "agent": agent,
                     "topic_id": TOPIC, "checkpoints": [{"exact_next_action": MARKER}]}
    record = {"course_id": COURSE, "course": {"title": "SQL"},
              "progress": {"sessions": [other_session, session]}}
    hub = SimpleNamespace(resume=lambda course: record)
    model = "localmlx/occamy-1.0-oq6e-mtp"
    verified = {"agent": agent, "tool_grants": (f"@learning-hub:{COURSE}",), "local_model": model}
    config = {"state_root": isolated_data, "local_tutor_models": True}
    messages = []

    def append(role, content, **kwargs):
        messages.append({"role": role, "content": content, **kwargs})

    slot = SimpleNamespace(key=SLOT, running=False, messages=messages, append=append)
    state = SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    monkeypatch.setattr(gateway_routes, "_admit", AsyncMock(return_value=(COURSE, verified)))
    monkeypatch.setattr(gateway_routes, "load_hub", lambda: (hub, config))
    monkeypatch.setattr(gateway_routes, "_slot", AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(gateway_routes, "check_slot", lambda *args: None)
    monkeypatch.setattr(gateway_routes, "inspect_host", lambda course: verified)
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: {"source": "published", "units": []})
    monkeypatch.setattr(gateway_routes._tutor_context, "earlier_study",
                        lambda *args, **kwargs: pytest.fail("fresh chat read earlier course study"))
    local_runner = AsyncMock()
    monkeypatch.setattr(gateway_routes._local_tutor, "run", local_runner)
    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.chat_runner", SimpleNamespace(_run_chat=AsyncMock()))

    async def dispatch(turn, **kwargs):
        await turn

    monkeypatch.setitem(sys.modules, "kiro_crew.dashboard.turn_dispatch", SimpleNamespace(bounded_chat_turn=dispatch))

    async def send(message):
        req = SimpleNamespace(json=AsyncMock(return_value={"slot_key": SLOT, "message": message}))
        assert (await gateway_routes.send(req)).status == 200
        await slot.task
        call = local_runner.await_args.kwargs
        assert '"use_earlier_study": false' in call["prompt"] and MARKER not in call["prompt"]
        local_messages = gateway_routes._local_tutor.dialogue(call["prior_rows"], call["prompt"], COURSE,
                                                            supplied_source_only=call["supplied_source_only"])
        return [(row["role"], row["content"]) for row in local_messages[1:-1]]

    async def conversation():
        first = "Our new table will be named alder_1247."
        answer = "I have the table name."
        assert await send(first) == []
        append("tool", "Internal data")
        append("assistant", answer)
        assert await send("What table name did I give you just now?") == [("user", first), ("assistant", answer)]
        assert await send("Use only what I wrote above. What was the table name?") == [
            ("user", first), ("user", "What table name did I give you just now?"),
        ]
        assert await send("Use only this message. What table name was provided?") == []
        assert local_runner.await_args.kwargs["supplied_source_only"] is True

    asyncio.run(conversation())


def test_packaged_worksheet_includes_exact_stdlib_and_respects_missing_runtime(tmp_path, monkeypatch):
    import hashlib
    import worksheet_runtime
    from package_clean_zip import should_include

    name = "python_stdlib.zip"
    runtime = ROOT / "runtime" / "worksheet"
    pinned = json.loads((runtime / "manifest.json").read_text(encoding="utf-8"))["assets"][name]
    assert hashlib.sha256((runtime / name).read_bytes()).hexdigest() == pinned
    assert should_include(f"runtime/worksheet/{name}", name)
    assert not should_include(f"data/{name}", name)
    assert worksheet_runtime.available("python") and worksheet_runtime.available("sql")
    monkeypatch.setattr(worksheet_runtime, "ROOT", tmp_path)
    assert not worksheet_runtime.available("python") and not worksheet_runtime.available("sql")
    assert worksheet_runtime.available("scratchpad")


def test_protocol_evidence_excludes_different_section_with_same_unit_topic():
    at = datetime.now(timezone.utc) - timedelta(minutes=5)
    record = {"sessions": [
        {"id": "current", "guide_location": {"section": SECTION}},
        {"id": "unrelated", "guide_location": {"section": "s-1-2"}},
    ], "attempts": [
        {"id": "two", "session_id": "unrelated", "topic_id": TOPIC, "course_id": COURSE,
         "created_at": at.isoformat(), "confirmed": True, "support_used": [], "stage": "transfer", "result": "pass"},
        {"id": "one", "session_id": "current", "topic_id": TOPIC, "course_id": COURSE,
         "created_at": at.isoformat(), "confirmed": True, "support_used": [], "stage": "transfer", "result": "fail"},
    ]}
    measured = coaching_engine._protocol_attempts(record, COURSE, TOPIC, section_id=SECTION)
    assert measured["transfer"] == {"correct": 0, "attempts": 1}
    assert measured["independent_attempts"] == {"correct": 0, "attempts": 1}


def test_same_mode_update_and_proactive_offer_cooldown_after_dismissal(isolated_data):
    first_action = {"kind": "start_quiz", "label": "Quiz", "params": {"section_id": SECTION}}
    another_action = {"kind": "open_worksheet", "label": "Worksheet", "params": {"section_id": SECTION}}
    first = {"action": first_action, "source": "recommended"}
    second = {"action": another_action, "source": "recommended"}
    tutor_decisions.set_mode(SLOT, "coach")
    proposal = tutor_decisions.record_turn(SLOT, "coach", "requested_practice", first, learner_turn=1)["suggestion"]
    duplicate = tutor_decisions.set_mode(SLOT, "coach")["suggestion"]
    assert duplicate == proposal
    assert tutor_decisions.decide(SLOT, proposal["id"], "declined", 0)["changed"]
    assert tutor_decisions.record_turn(SLOT, "coach", "next_step", second, learner_turn=2)["suggestion"] is None
    assert tutor_decisions.record_turn(SLOT, "coach", "next_step", first, learner_turn=3)["suggestion"] is None
    assert tutor_decisions.record_turn(SLOT, "coach", "next_step", second, learner_turn=4)["suggestion"]["action"] == another_action
    repeated = {**first, "source": "requested"}
    assert tutor_decisions.record_turn(SLOT, "coach", "requested_practice", repeated, learner_turn=5)["suggestion"]["action"] == first_action


def test_timed_mock_only_counts_practised_syllabus_topics(isolated_data):
    import exam
    course = "math-analysis"

    def practice_topic(section_id):
        saved = practice.save_set(course, f"section:{section_id}", "quiz")["set"]
        practice.review(saved["items"][0]["card_id"], 4, set_id=saved["set_id"])

    def brief():
        return coaching_engine.build_course_brief(None, course, section_id=SECTION, user_message="Start a timed mock exam")

    practice_topic("P0.1")
    assert practice.mixed_eligibility(course)["practised_topics"] == 0
    practice_topic("s-1-1")
    cold = brief()
    assert cold["available_tools"]["mock_eligibility"] == {"status": "not-enough-practice", "practised_topics": 1, "needed": 2}
    assert "start_mock_exam" not in cold["available_tools"]["allowlisted_actions"]
    assert exam.start(course)["status"] == "not-enough-practice"
    practice_topic("s-2-1")
    ready = brief()
    assert ready["available_tools"]["mock_eligibility"]["status"] == "ready"
    assert coaching_engine.choose_handoff(ready, "mock")["action"]["kind"] == "start_mock_exam"
    paper = exam.start(course)["exam"]
    _, stored = exam.find(paper["exam_id"])
    assert {item["unit_id"] for item in stored["paper"]} == {"u1", "u2"}


def test_inflight_suggestions_dedupe_and_cannot_resurrect_after_mode_change_or_new_offer(isolated_data):
    first = {"action": {"kind": "open_worksheet", "label": "Worksheet", "params": {"section_id": SECTION}}}
    second = {"action": {"kind": "start_quiz", "label": "Quiz", "params": {"section_id": SECTION}}}
    one = tutor_decisions.record_turn(SLOT, "coach", "learner_selected", first, learner_turn=1)["suggestion"]
    assert tutor_decisions.decide(SLOT, one["id"], "accepted", 0)["changed"]
    assert tutor_decisions.record_turn(SLOT, "coach", "learner_selected", first, learner_turn=2)["suggestion"] is None
    new_selection = tutor_decisions.set_mode(SLOT, "portfolio")
    assert new_selection == {"mode": "portfolio", "approach": None, "trigger": None, "suggestion": None}
    failed = tutor_decisions.decide(SLOT, one["id"], "failed", 1)
    assert failed["suggestion"]["state"] == "superseded"
    assert not tutor_decisions.decide(SLOT, one["id"], "accepted", 1)["changed"]

    two = tutor_decisions.record_turn(SLOT, "apply", "learner_selected", first, learner_turn=3)["suggestion"]
    assert tutor_decisions.decide(SLOT, two["id"], "accepted", 0)["changed"]
    three = tutor_decisions.record_turn(SLOT, "apply", "learner_selected", second, learner_turn=4)["suggestion"]
    assert three["id"] != two["id"]
    assert tutor_decisions.decide(SLOT, two["id"], "failed", 1)["suggestion"]["state"] == "superseded"
    assert tutor_decisions.decide(SLOT, three["id"], "declined", 0)["changed"]
    assert tutor_decisions.read(SLOT)["suggestion"] is None


def test_only_associated_activity_can_be_completed_by_its_result_handler(isolated_data):
    proposed = {"action": {"kind": "start_mock_exam", "label": "Mock", "params": {"timed": True}}}
    entry = tutor_decisions.record_turn(SLOT, "apply", "requested_practice", proposed)["suggestion"]
    suggestion = entry["id"]
    assert not tutor_decisions.eligible_activity(SLOT, suggestion, 0, "exam")
    assert tutor_decisions.decide(SLOT, suggestion, "accepted", 0)["changed"]
    assert tutor_decisions.eligible_activity(SLOT, suggestion, 1, "exam")
    assert not tutor_decisions.bind_activity(SLOT, suggestion, 0, "exam", "exam-1")
    assert not tutor_decisions.bind_activity(SLOT, suggestion, 1, "voice", "voice-1")
    assert not tutor_decisions.complete_activity("exam", "exam-1")
    assert tutor_decisions.bind_activity(SLOT, suggestion, 1, "exam", "exam-1")
    assert tutor_decisions.bind_activity(SLOT, suggestion, 1, "exam", "exam-1")
    assert not tutor_decisions.bind_activity(SLOT, suggestion, 1, "exam", "exam-2")
    assert tutor_decisions.activity_for("exam", "exam-1") == {"slot_key": SLOT, "suggestion_id": suggestion, "attempt": 1}
    with pytest.raises(ValueError, match="Unknown suggestion decision"):
        tutor_decisions.decide(SLOT, suggestion, "completed", 1)
    assert tutor_decisions.complete_activity("exam", "exam-1")
    assert not tutor_decisions.complete_activity("exam", "exam-1")
    assert tutor_decisions.decide(SLOT, suggestion, "executed", 1)["suggestion"]["state"] == "completed"


def test_native_history_grants_do_not_cross_sessions_and_revoke_independently(isolated_data):
    import tutor_history_grants
    old = {"id": "old", "slot_key": "learning-sql-databases-old", "topic_id": TOPIC,
           "checkpoints": [{"exact_next_action": MARKER}]}
    second = {"id": "second", "slot_key": "learning-sql-databases-second", "topic_id": TOPIC}
    fresh = {"id": "fresh", "slot_key": SLOT, "topic_id": TOPIC, "carry_context": False}
    record = {"course_id": COURSE, "progress": {"sessions": [old, second, fresh]}}
    hub = SimpleNamespace(resume=lambda course: record)
    one = tutor_history_grants.issue(COURSE, "old")
    two = tutor_history_grants.issue(COURSE, "second")

    with pytest.raises(ValueError, match="active Tutor turn"):
        MCP.invoke(hub, COURSE, "resume_learning", {"session_id": "old"})
    for tool in ("resume_learning", "get_weak_areas", "get_learning_coach_brief"):
        with pytest.raises(ValueError, match="active Tutor turn"):
            MCP.invoke(hub, COURSE, tool, {"session_id": "old", "history_grant": two})
        assert MCP.invoke(hub, COURSE, tool, {"session_id": "fresh", "history_grant": one})["status"] == "history-disabled"
    assert not tutor_history_grants.allowed("python", "old", one)
    assert MARKER in json.dumps(MCP.invoke(hub, COURSE, "resume_learning", {"session_id": "old", "history_grant": one}))

    async def simulated_turn(*args):
        assert tutor_history_grants.allowed(COURSE, "old", one)
        assert tutor_history_grants.allowed(COURSE, "second", two)

    asyncio.run(gateway_routes._run_with_history_grant(simulated_turn, None, None, "", one))
    assert not tutor_history_grants.allowed(COURSE, "old", one)
    assert tutor_history_grants.allowed(COURSE, "second", two)
    tutor_history_grants.revoke(two)


def test_degraded_auto_frame_and_effective_assessment_mode(isolated_data, monkeypatch):
    session = {"id": "fresh", "topic_id": TOPIC, "carry_context": False}
    slot = SimpleNamespace(key=SLOT, messages=[])
    record = {"course_id": COURSE, "course": {"title": "SQL"}}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda course, message, mode: {"mode_observed": mode})

    def resolve(message="How should I learn this?"):
        return asyncio.run(gateway_routes._turn_prompt(None, COURSE, record, session, slot, "auto", message))

    def fail(*args, **kwargs):
        raise OSError("coaching cache unavailable")

    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", fail)
    prompt, approach, trigger, *_ = resolve()
    assert (approach, trigger) == ("default", "evidence_unavailable")
    assert "default (auto, evidence_unavailable)" in prompt

    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {
        "recommended_mode": {"recommended_mode": "coach", "trigger": "acute_struggle"}})
    prompt, approach, trigger, *_ = resolve("I am stuck")
    assert (approach, trigger) == ("coach", "acute_struggle")
    assert "coach (auto, acute_struggle)" in prompt

    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *args, **kwargs: {
        "recommended_mode": {"recommended_mode": "portfolio", "trigger": "requested_assessment"}})
    monkeypatch.setattr(gateway_routes._coaching_engine, "choose_handoff", lambda *args, **kwargs: pytest.fail("proposed a handoff during assessment"))
    prompt, approach, _, suggestion, *_ = resolve()
    assert approach == "portfolio" and suggestion is None
    assert '"mode_observed": "portfolio"' in prompt
    assert '<tutor_mode name="portfolio">' in prompt and "<tutor_coaching>" not in prompt


def test_exact_topic_resolves_guide_scope_and_authors_flashcards_with_nothing_due(isolated_data):
    from service import tutor_guide_location
    course = "math-analysis"
    assert tutor_guide_location(course, "section-1.1") == {"unit": "u1", "section": "s-1-1"}
    assert tutor_guide_location(course, "unit-1") == {"unit": "u1", "section": None}
    assert tutor_guide_location(course, "a nonexistent section") is None
    assert practice.flashcard_due(course)["due_count"] == 0

    session = {"id": "fresh", "topic_id": "section-1.1", "carry_context": False}
    slot = SimpleNamespace(key="learning-math-analysis-fresh", messages=[])
    prompt, _, _, suggestion, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, course, {"course_id": course, "course": {"title": "Mathematics"}}, session, slot, "auto",
        "Create flashcards about the definition from the current lesson.", tools=(f"@learning-hub:{course}",),
    ))
    assert suggestion is None
    assert '"guide_section_id": "s-1-1"' in prompt
    assert "Call save_practice_set with kind=flashcards and scope=section:s-1-1." in prompt
    assert "The requested handoff is unavailable here" not in prompt
    saved = MCP.invoke(None, course, "save_practice_set", {"scope": "section:s-1-1", "kind": "flashcards", "items": [{
        "prompt": "What does a sequence assign to each positive integer?",
        "answer": "Exactly one term, with that integer identifying its position in the sequence.",
    }]})
    assert saved["status"] == "saved"
    assert practice.list_sets(course, "section:s-1-1")["due_count"] == 1


def test_native_resume_persists_only_verified_guide_location(isolated_data, monkeypatch):
    from service import tutor_guide_location
    sys.path.insert(0, str(ROOT / "learning-protocol" / "scripts"))
    from learning_hub import LearningHub

    course = "math-analysis"
    hub = LearningHub(isolated_data / "protocol")
    hub.initialize(course, "learner")
    exact, ambiguous = "section-1.1", "s-1-1"
    duplicate = {"course_id": course, "units": [{"id": "u1", "sections": [{"id": ambiguous}, {"id": ambiguous}]}]}
    assert tutor_guide_location(course, ambiguous, outline=duplicate) is None
    session = hub.start_session(course, exact, "Current topic")["session"]
    slot_key = f"learning-{course}-{session['id']}"
    agent = f"learning-hub--{course}"
    state = SimpleNamespace()
    slot = SimpleNamespace(key=slot_key, model="fixed-model")
    monkeypatch.setattr(gateway_routes, "load_hub", lambda: (hub, {}))
    monkeypatch.setattr(gateway_routes, "_admit", AsyncMock(return_value=(course, {"agent": agent})))
    monkeypatch.setattr(gateway_routes, "_existing_slot", AsyncMock(return_value=None))
    monkeypatch.setattr(gateway_routes, "_slot", AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(gateway_routes, "_slot_effort_capabilities", lambda *args: (False, []))
    request = SimpleNamespace(app={"state": state}, can_read_body=True, json=AsyncMock(return_value={"session_id": session["id"]}))
    response = asyncio.run(gateway_routes.resume(request))
    expected = {"unit": "u1", "section": "s-1-1"}
    assert response.status == 200
    assert json.loads(response.body)["guide_location"] == expected
    assert hub.resume(course)["progress"]["sessions"][0]["guide_location"] == expected



@pytest.mark.parametrize("message, expected", [
    ("Briefly explain the independence assumption, then give one example.", "separate deliverable"),
    ("Change p to zero. Is 1/3 right? Explain briefly.", "one compact paragraph"),
    ("Give me one new similar problem. I want only one small hint.", "exactly one actionable hint"),
    ("Erkläre kurz den Unterschied.", "one compact paragraph"),
    ("Formuliere den Satz um. Erkläre kurz den Unterschied.", "one compact paragraph"),
    ("Explain what a short circuit does.", None),
    ("Now derive the complete result and explain each calculation.", None),
])
def test_native_response_pacing_is_scoped_to_the_current_request(isolated_data, message, expected):
    selected = {"id": "fresh", "carry_context": False}
    slot = SimpleNamespace(key="learning-statistics-fresh", messages=[
        {"role": "user", "content": "Keep it brief."},
    ])
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, "statistics", {}, selected, slot, "default", message))
    end = prompt.split("<course_record>", 1)[1]
    if expected is None:
        assert "one compact paragraph" not in end and "exactly one actionable hint" not in end
    else:
        assert expected in end
        assert "Use at most one relevant lh-sim" not in end
    assert prompt.endswith(message)


def test_short_definition_with_worked_followup_keeps_both_requests():
    question = "When is a sequence convergent? Start with an example, then show me how I would find N for a tolerance of 0.05 for 1/n."
    assert coaching_engine.turn_intent(question) == "walkthrough"
    assert coaching_engine.turn_intent("When is a sequence convergent?") == "lookup"
    assert tutor_modes.match_artifact_binding("math-analysis", question) == "lh-sim:sequence-tolerance"

def test_cloud_recovery_timeline_receives_qualified_notes_only_in_its_lesson():
    from backend.tutor_references import select
    question = "Our service failed 12 minutes after the last backup, then the service returned 19 minutes later. What is known?"
    notes = select("cloud-computing", "u1", "s-1-4", question, "lookup")
    assert [n["id"] for n in notes] == ["cloud-recovery-time-objective", "cloud-recovery-point-objective"]
    assert select("cloud-computing", "u1", "s-1-4", question + " Let me try first without hints.", "teaching") == []
    assert select("cloud-computing", "u1", "s-1-3", question, "lookup") == []
