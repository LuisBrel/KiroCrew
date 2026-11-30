"""Only a requested, supported scene gets the native deferred rule.

The Rosa question is the natural phrasing that previously returned text alone.
"""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_worked_visual


ROSA_SCENE = "Mientras Rosa leía, sonó el timbre"
ROSA = (f"Quiero practicar cómo cambia una escena en pasado. Usa esta escena en un pequeño control para revelar la regla: «{ROSA_SCENE}». "
        "Antes de mostrar la regla, pídeme que decida qué acción era el fondo y cuál cambió la escena.")
HELENA_SCENE = "Mientras Helena ordenaba sus notas, se apagó la luz."
HELENA = (f'Para el pretérito, pon esta escena en un botón para mostrarme la regla: “{HELENA_SCENE}” '
          "Pídeme primero que separe el fondo del evento que interrumpió la escena. "
          "No muestres la regla en el chat antes de que pulse el botón.")
SIMULATOR = "spanish-contrast-lab"


@pytest.mark.parametrize("question,scene", [(ROSA, ROSA_SCENE), (HELENA, HELENA_SCENE)])
def test_turn_sets_exact_scene_and_holds_back_classification(monkeypatch, question, scene):
    metadata = {}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *_args, **_kwargs: {
        "available_tools": {"simulators": [SIMULATOR]},
    })
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *_args, **_kwargs: {})
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, "spanish", {}, {"id": "fresh", "carry_context": False},
        SimpleNamespace(key="learning-spanish-fresh", messages=[]), "default", question,
        tools=("@learning-hub:spanish",), local_source={}, reply_metadata=metadata,
    ))
    assert metadata["learningHubWorkedVisual"] == {
        "sim_id": SIMULATOR, "params": {"focus": "past_aspect", "scene": scene},
    }
    assert "learningHubRequestedExplorer" not in metadata
    assert "Keep the rule, tense names, classifications and example solutions out of the reply." in prompt
    assert "Leave the sentence and all simulator markup to the app." in prompt
    assert "```lh-sim" not in prompt
    assert prompt.endswith("Learner message:\n" + question)


@pytest.mark.parametrize("question", [
    ROSA.replace("Usa esta escena", "No uses esta escena"),
    ROSA.replace("Usa esta escena en un pequeño control para revelar la regla", "Usa solo texto con esta escena"),
    ROSA + " Solo en texto, sin botones.",
    "Describe cómo construir este ejercicio, no lo crees. " + ROSA,
    ROSA + " No reveles la regla hasta que responda.",
    ROSA.replace(ROSA_SCENE, "El timbre sonó"),
    ROSA.replace(ROSA_SCENE, "Mientras Rosa leía, <em>sonó</em> el timbre"),
    ROSA.replace("pasado", "presente"),
    ROSA + " Usa también «Mientras hablaba, llegó Clara».",
    ROSA.replace(f"«{ROSA_SCENE}»", ROSA_SCENE),
    "Usa solo este mensaje. " + ROSA,
])
def test_negated_unsupported_and_nonrender_requests_do_not_mount(question):
    assert tutor_worked_visual.select("spanish", question, "default", "default") is None


def test_reveal_stays_in_spanish_default_teaching():
    assert tutor_worked_visual.select("spanish", ROSA, "auto", "default") is not None
    assert tutor_worked_visual.select("spanish", ROSA, "default", "recall") is None
    assert tutor_worked_visual.select("spanish", ROSA, "coach", "default") is None
    assert tutor_worked_visual.select("german", ROSA, "default", "default") is None
