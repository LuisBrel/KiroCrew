"""Math teaching instructions follow the current turn through the normal prompt path."""

import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_modes


COURSE = "math-analysis"
SEQUENCE_OVERVIEW = "Hello, hello so explain me what are the formulas of the sequences and what types of sequences formulas we have?"


def coaching(question, *, course=COURSE, turn=1, **kwargs):
    return tutor_modes.coaching_frame(
        "default", "manual", course_id=course, turn_count=turn, user_message=question,
        intent=gateway_routes._coaching_engine.turn_intent(question), **kwargs,
    )


@pytest.mark.parametrize("local", [False, True])
def test_sequence_overview_reaches_both_tutor_prompt_paths(monkeypatch, local):
    route = gateway_routes
    monkeypatch.setattr(route, "course_outline", lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, "build_course_brief", lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, "choose_handoff", lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, "iu_guideline_context", lambda *args, **kwargs: None)
    metadata = {}
    prompt, *_ = asyncio.run(route._turn_prompt(
        None, COURSE, {"course": {"title": "Math Analysis"}}, {"id": "new", "carry_context": False},
        SimpleNamespace(key="offline-math-test", messages=[]), "auto", SEQUENCE_OVERVIEW,
        local_source={} if local else None, reply_metadata=metadata,
    ))

    assert "n as position and a_n as the value at that position" in prompt
    assert "the same terms, starting index and target term in both methods" in prompt
    assert "takes n-1 steps" in prompt
    assert "make the formulas easy to find by purpose" in prompt
    assert "for n ≥ 2 with seed a_1" in prompt
    assert "d ≠ 0 and a positive integer result" in prompt
    assert "for distinct known positions" in prompt
    assert "only when the previous term is nonzero" in prompt
    assert "learningHubWorkedVisual" not in metadata


@pytest.mark.parametrize("question", [
    "I got 2/3 + 1/4 = 3/7. Show where my reasoning breaks and finish the sum.",
    "I wrote 2 + 3n for 2, 5, 8, 11. Show why it fails at the first term.",
    "I wrote an inverse of ±√x for f(x)=x² on x≥0. Show which solution can be the inverse here.",
    "For x² sin(3x), why did multiplying the two derivatives fail?",
    "With the upper limit now x², I got the derivative x⁴+1. Show the missing step.",
    "I used y′(0)=3 when the problem stated y(0)=3. Repair my result in one short paragraph.",
])
def test_math_repairs_keep_actual_terms_and_treat_requested_scope_as_binding(question):
    prompt = coaching(question, turn=2)
    assert "what is given, what is sought and the feature that makes the method fit" in prompt
    assert "point to the first step that fails and explain why using their actual work" in prompt
    assert "keep its unchanged inputs, definitions and assumptions" in prompt
    assert "label each value, including its sign or units when they matter" in prompt
    assert "only as far as they ask" in prompt
    assert "Respect the requested depth, length, format and assistance" in prompt
    assert "For a sequence formula overview" not in prompt


@pytest.mark.parametrize("question", [
    "Give me an independent exercise on sequence formulas without a solution.",
    "Give a new sine function to classify. Leave values unsolved.",
    "Give me a new linear area problem. Leave the split and answers to me.",
    "Give me only a hint for choosing between explicit and recursive sequence formulas.",
])
def test_withheld_math_work_uses_task_guidance_without_the_teaching_reference(question):
    prompt = coaching(question)
    assert tutor_modes.withholds_teaching_reference(question, course_id=COURSE)
    assert "For a new unsolved math task, check privately" in prompt
    assert "use a different mathematical example" in prompt
    assert "For a math explanation" not in prompt
    assert "For a sequence formula overview" not in prompt


def test_sequence_reference_does_not_spill_outside_its_subject_or_source_scope():
    assert "For a sequence formula overview" not in coaching(SEQUENCE_OVERVIEW, course="statistics")
    assert "For a sequence formula overview" not in coaching("Use only the text in this message. " + SEQUENCE_OVERVIEW)
    assert "For a sequence formula overview" not in coaching("Why does the sequence 1/n converge?")
    assert "For a sequence formula overview" in coaching("¿Qué fórmulas se usan para las sucesiones?")


def test_geometric_pattern_and_zero_ratio_followup_get_the_applicable_conditions():
    question = "How can I recognize a geometric sequence? Teach me with the terms 3, −6, 12, −24."
    assert "check successive differences or multipliers" in coaching(question)
    followup = coaching("I can't divide 0 by 0 to check the ratio. Is 5, 0, 0, 0 still geometric?", turn=2)
    assert "zero multiplier leaves the seed a_1 and gives 0 for later terms" in followup
    assert "only when the previous term is nonzero" in followup


def test_picturable_math_explanation_starts_with_the_concrete_case():
    question = "I am brushing up on fractions. Why does 2/3 stay the same if I write 8/12? Give one example I can picture."
    prompt = coaching(question)
    assert "begin the explanation with that concrete example and use it to motivate the rule" in prompt
    assert "Respect the requested depth, length, format and assistance" in prompt


def test_independent_subtraction_does_not_get_setup_disguised_as_submission_fields():
    question = ("Now give me one subtraction to try on my own. Specify what I should submit and "
                "leave the setup and answer to me.")
    assert tutor_modes.unassisted_practice(question, course_id=COURSE)
    prompt = coaching(question, turn=3)
    assert "ask for work in general terms" in prompt
    assert "intermediate quantities and named steps are hints even when listed as submission requirements" in prompt
    assert "For a math explanation" not in prompt
