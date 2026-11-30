from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from backend import gateway_routes
import spanish_practice
import tutor_routes


@pytest.mark.parametrize("course,section", [("spanish", "s-11-2"), ("german", "s-11-3")])
def test_tense_bank_rejects_sibling_sections_and_other_courses(course, section):
    with pytest.raises(KeyError):
        tutor_routes.dispatch_tutor(None, "GET", ["courses", course, "practice", "tense-contrast"], None, {"section_id": section})


def test_tense_practice_has_distinct_answerless_tasks_and_two_check_types():
    path = ["courses", "spanish", "practice", "tense-contrast"]
    public = tutor_routes.dispatch_tutor(None, "GET", path, None, "section_id=s-11-3")
    assert len(public["activities"]) == len({task["id"] for task in public["activities"]}) == 4
    assert all(len(task["prompts"]) == 2 and all(set(prompt) == {"text", "infinitive"} and "___" in prompt["text"]
               for prompt in task["prompts"]) for task in public["activities"])
    public_text = json.dumps(public, ensure_ascii=False)
    assert all(form not in public_text and alternative not in public_text for _, targets in spanish_practice.TASKS.values()
               for _, _, form, alternative, _, _ in targets)
    answer = {"section_id": "s-11-3", "activity_id": "library", "response_type": "production", "answers": ["Estaba", "se  apago\u0301"]}
    result = tutor_routes.dispatch_tutor(None, "POST", path, answer, None)
    assert set(result) == {"feedback"}
    assert [(row["matches"], row["form"]) for row in result["feedback"]] == [(True, "estaba"), (True, "se apagó")]
    alternative = tutor_routes.dispatch_tutor(None, "POST", path, dict(answer, answers=["estuvo", "se apago"]), None)
    assert [(row["matches"], row["alternative_reading"]) for row in alternative["feedback"]] == [(False, True), (False, False)]
    recognition = dict(answer, activity_id="garden", response_type="recognition", answers=["indefinido", "indefinido"])
    result = tutor_routes.dispatch_tutor(None, "POST", path, recognition, None)
    assert [(row["matches"], row["tense"]) for row in result["feedback"]] == [(True, "indefinido"), (False, "imperfecto")]
    for invalid in (dict(answer, answers=["estaba", ""]), dict(answer, answers=["estaba"]),
                    dict(recognition, answers=["indefinido", "saltó"]), dict(answer, credit=True)):
        with pytest.raises(ValueError):
            tutor_routes.dispatch_tutor(None, "POST", path, invalid, None)


def test_tense_offer_only_for_matching_unaided_request_in_current_section(monkeypatch):
    fake_engine = gateway_routes._coaching_engine
    monkeypatch.setattr(fake_engine, "build_course_brief", lambda *a, **kw: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *a, **kw: {})
    monkeypatch.setattr(gateway_routes._render_bridge, "teaching_reference", lambda *a, **kw: {})
    outline = {"source": "published", "units": [{"id": "u11", "title": "Past aspect", "sections": [
        {"id": section, "title": "Past aspect"} for section in ("s-11-3", "s-11-2")]}]}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *a, **kw: outline)
    production = "Ponme un ejercicio para conjugar verbos en indefinido e imperfecto sin ayuda."
    recognition = "Dame una actividad para identificar el tiempo en imperfecto e indefinido. Quiero hacerlo por mi cuenta."

    def turn(message, section="s-11-3", mode="default", course="spanish", supplied=True, resource=False):
        selected = {"id": "test", "topic_id": "past", "guide_location": {"unit": "u11", "section": section}, "carry_context": False}
        return asyncio.run(gateway_routes._turn_prompt(None, course, {"course": {"title": course}}, selected,
            SimpleNamespace(key=f"learning-{course}-test", messages=[]), mode, message, local_source={},
            reply_metadata={} if supplied else None, resource=resource))

    for message, response_type in ((production, "production"), (recognition, "recognition")):
        prompt, approach, _, suggestion, _, references = turn(message, mode="coach")
        assert approach == "coach"
        assert suggestion["action"]["params"] == {"section_id": "s-11-3", "response_type": response_type}
        assert suggestion["action"]["kind"] == "start_tense_contrast" and suggestion["source"] == "requested"
        assert "optional Learning Hub tense contrast activity" in prompt and prompt.endswith(message)
        assert "one situation with two sentences and one blank in each sentence" in prompt
        control = "chooses a tense for each blank" if response_type == "recognition" else "types a verb form in each blank"
        assert control in prompt
        assert "<section_reference>" not in prompt and not references
    for message, opts in [
        ("Explica la diferencia entre indefinido e imperfecto.", {}),
        ("Dame un ejercicio para practicar ser y estar sin ayuda.", {}),
        (production + " No abras ninguna actividad.", {}),
        (production + " Solo en este chat.", {}), (production, {"section": "s-11-2"}),
        (production, {"course": "german"}), (production, {"mode": "project_report"}),
        (production, {"supplied": False}), (production, {"resource": True}),
    ]:
        prompt, _, _, suggestion, *_ = turn(message, **opts)
        assert not suggestion and "optional Learning Hub tense contrast activity" not in prompt, (message, opts)
