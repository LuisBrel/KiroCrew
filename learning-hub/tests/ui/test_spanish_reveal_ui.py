"""Replay a completed Tutor turn through transcript binding and native controls."""
import json

from playwright.sync_api import expect

from backend.tutor_worked_visual import select
from test_chat_tutor import assert_clean, boot


def test_learner_scene_overrides_conflicting_reply_scene_and_starts_hidden(harness, tmp_path):
    scene = "Mientras Helena ordenaba sus notas, se apagó la luz."
    question = (f'Para el pretérito, pon esta escena en un botón para mostrarme la regla: “{scene}” '
                "Pídeme primero que separe el fondo del evento que interrumpió la escena.")
    wrong_scene = {"sim_id": "spanish-contrast-lab", "params": {"focus": "past_aspect", "scene": "Mientras cantaba, empezó a llover."}}
    rows = [
        {"role": "user", "seq": 1, "content": question,
         "meta": {"learningHubWorkedVisual": select("spanish", question, "default", "default")}},
        {"role": "assistant", "seq": 2, "meta": {"turn_stats": {"stop_reason": "stop"}},
         "content": "¿Cuál era el fondo y qué hizo avanzar la escena?\n\n```lh-sim\n" + json.dumps(wrong_scene) + "\n```"},
        {"role": "done", "seq": 3},
    ]
    context, page = boot(harness, tmp_path, {"initialRows": rows}, viewport=(390, 844))
    reply = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    expect(reply.locator('.lh-sim-host[data-sim-mounted="true"]')).to_have_count(1)
    card = reply.locator('[data-part="worked-visual"] .lh-sim-host')
    expect(card.locator(".lh-sim-scene")).to_have_text(scene)
    expect(reply).not_to_contain_text("empezó a llover")
    expect(card).to_contain_text("¿Qué acción sirve de fondo")
    expect(card.locator(".lh-sim-preview")).to_have_count(0)
    expect(card.locator('[data-part="sim-predict"]')).to_have_count(0)
    reveal = card.get_by_role("button", name="Reveal invariant rule")
    expect(reveal).to_have_attribute("aria-expanded", "false")
    reveal.press("Enter")
    expect(card.locator(".lh-sim-preview")).to_have_text(
        "El imperfecto presenta el fondo en curso. El indefinido presenta el suceso acotado que hace avanzar la escena.")
    expect(card.locator(".lh-sim-scene")).to_have_text(scene)
    hide = card.get_by_role("button", name="Hide invariant rule")
    expect(hide).to_have_attribute("aria-expanded", "true")
    hide.click()
    expect(card.locator(".lh-sim-preview")).to_have_count(0)
    assert_clean(context)
