"""Playwright UI verification for v0.26.26:
- Mode/Thinking/Model dropdowns open upward (`data-placement="above"`) with 5 Mode SVG glyphs and preserved option textContent
- Thinking effort enabled for `claude-haiku-5.5` and custom local model when live `selection-capabilities` supports it; disabled (`Fixed`) for `occamy` (`effort_supported: false`)
- Mounted tutor: zero native `<select>`, 3-button mode switching policy group, active mode pill highlight, and non-blocking Gemini Live URL paste confirmation bar
"""
from __future__ import annotations

import json
import pathlib
import sys

UI_TESTS = pathlib.Path(__file__).resolve().parent
if str(UI_TESTS) not in sys.path:
    sys.path.insert(0, str(UI_TESTS))

import test_h1_composer as h1

LH = pathlib.Path(__file__).resolve().parents[2]
CHAT_JS = (LH / "ui" / "app" / "chat.mjs").resolve().as_uri()
COMPOSER_JS = (LH / "ui" / "app" / "composer.mjs").resolve().as_uri()
CSS = (LH / "ui" / "app" / "lh.css").resolve().as_uri()


def test_composer_upward_mode_icons_and_haiku_effort_unit(harness, tmp_path):
    page_file = tmp_path / "coaching_unit.html"
    page_file.write_text(
        f"<!doctype html><html><head><meta charset='utf-8'><link rel='stylesheet' href='{CSS}'></head>"
        "<body><div class='lh-app' style='padding: 360px 40px 40px;'></div></body></html>",
        encoding="utf-8",
    )
    h = harness(viewport=(1280, 900))
    h.page.goto(page_file.as_uri())
    out = h.page.evaluate(f"""async () => {{
      const chat = await import({json.dumps(CHAT_JS)});
      const comp = await import({json.dumps(COMPOSER_JS)});

      const app = document.querySelector('.lh-app');
      const menu = comp.createModelMenu({{label: 'Tutor mode', kicker: 'Mode', part: 'mode', preferAbove: true, inlineNote: true, onPick: () => {{}}}});
      menu.update({{items: chat.TUTOR_MODE_ITEMS, value: 'default'}});
      app.appendChild(menu.el);
      menu.open();

      const placement = menu.pop.dataset.placement;
      const optRows = Array.from(menu.list.querySelectorAll('[role="option"]')).map(o => ({{
        val: o.dataset.value,
        txt: o.textContent,
        hasSvg: !!o.querySelector('svg.lh-model-opt-icon'),
      }}));
      const statusTxt = menu.pop.querySelector('.lh-model-status')?.textContent || '';

      return {{
        placement,
        optRows,
        statusTxt,
        haiku55: chat.haikuSupportsEffort('claude-haiku-5.5'),
        haiku45: chat.haikuSupportsEffort('claude-haiku-4.5'),
        occamyCapFalse: chat.modelSupportsEffort('occamy', null, {{effort_supported: false}}),
        localCapTrue: chat.modelSupportsEffort('local-mlx', null, {{effort_supported: true, effort_levels: ['low', 'high']}}),
        ownCoach: chat.isOwnCourseTool('get_learning_coach_brief'),
        ownExam: chat.isOwnCourseTool('get_exam_prep_overview'),
        ownBash: chat.isOwnCourseTool('bash'),
      }};
    }}""")
    assert out["placement"] == "above"
    assert [r["val"] for r in out["optRows"]] == ["default", "debate", "coach", "apply", "guided"]
    assert [r["txt"] for r in out["optRows"]] == ["Normal", "Debate", "Coach", "Apply", "Guided"]
    assert all(r["hasSvg"] for r in out["optRows"])
    assert "direct explanation" in out["statusTxt"].lower()
    assert out["haiku55"] is True
    assert out["haiku45"] is False
    assert out["occamyCapFalse"] is False
    assert out["localCapTrue"] is True
    assert out["ownCoach"] is True
    assert out["ownExam"] is True
    assert out["ownBash"] is False


def test_mounted_tutor_mode_controls_and_gemini_paste_bar(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path)
    assert page.locator("#lh-panel-tutor select").count() == 0

    mode_btn = page.locator('#lh-panel-tutor button[data-part="mode"]')
    page.wait_for_function("!document.querySelector('#lh-panel-tutor button[data-part=\"mode\"]').disabled")
    mode_btn.click()
    page.wait_for_selector('#lh-panel-tutor [data-part="mode-pop"]:not([hidden])')
    assert page.locator('#lh-panel-tutor [data-part="mode-pop"]').get_attribute("data-placement") == "above"
    assert page.locator('#lh-panel-tutor [data-part="mode-list"] [role="option"] svg.lh-model-opt-icon').count() == 5

    # Pick Coach mode and verify non-default highlight state via data-value + selected option
    page.locator('#lh-panel-tutor [data-part="mode-list"] [role="option"][data-value="coach"]').click()
    assert mode_btn.get_attribute("data-value") == "coach"
    assert "Coach" in mode_btn.inner_text()
    assert page.locator('#lh-panel-tutor [data-part="mode-list"] [role="option"][data-value="coach"]').get_attribute("aria-selected") == "true"

    # Paste a Gemini Live share URL -> shows non-blocking confirmation bar without auto-importing
    box = page.locator("#lh-panel-tutor textarea")
    box.fill("Check my voice chat https://gemini.google.com/share/abc12345 please")
    page.wait_for_selector('#lh-panel-tutor [data-part="gemini-confirm-bar"]:not([hidden])')
    assert "Gemini Live link detected" in page.locator('#lh-panel-tutor [data-part="gemini-confirm-bar"]').inner_text()
    assert len(h1.calls(page, "POST", r"/voice-sessions")) == 0
    box.fill("Normal question again")
    page.wait_for_selector('#lh-panel-tutor [data-part="gemini-confirm-bar"][hidden]', state="attached")

    # Tutor settings gear icon sits inside .lh-chat-head-actions immediately before expand button
    head_parts = page.evaluate("""() => Array.from(
      document.querySelectorAll('#lh-panel-tutor .lh-chat-head-actions button[data-part]')
    ).map(b => ({part: b.dataset.part, icon: b.querySelector('svg')?.dataset?.icon || null}))""")
    parts_order = [r["part"] for r in head_parts]
    assert "tutor-settings-button" in parts_order and "expand-chat-button" in parts_order
    assert parts_order.index("tutor-settings-button") < parts_order.index("expand-chat-button")
    assert dict((r["part"], r["icon"]) for r in head_parts)["tutor-settings-button"] == "gear"

    # Starter chip includes course-book onboarding prompt
    assert page.locator('#lh-panel-tutor [data-part="prompts"] button:has-text("How to study this course")').count() == 1

    # Tutor settings shows 3-button mode switching policy group (no native <select>)
    page.locator('#lh-panel-tutor button[data-part="tutor-settings-button"]').click()
    page.wait_for_selector('#lh-panel-tutor [data-part="mode-policy-group"]')
    assert page.locator('#lh-panel-tutor [data-part="mode-policy-group"] button').count() == 3
    page.keyboard.press("Escape")
    h1.assert_clean(h, page)


def test_open_quiz_renders_math_inline_in_prompt_and_choices(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path)
    quiz_js = (LH / "ui" / "app" / "quiz.mjs").resolve().as_uri()
    out = page.evaluate(f"""async () => {{
      const quiz = await import({json.dumps(quiz_js)});
      const renderFn = text => {{
        const frag = document.createDocumentFragment();
        const p = document.createElement('p');
        if (text.includes('a_(n+1)-a_n') || text.includes('$')) {{
          const m = document.createElementNS('http://www.w3.org/1998/Math/MathML', 'math');
          p.appendChild(m);
        }} else {{
          p.textContent = text;
        }}
        frag.appendChild(p);
        return frag;
      }};
      const ctx = {{
        render: renderFn,
        dialog: ({{title, description, body}}) => {{
          const host = document.createElement('dialog');
          host.open = true;
          host.className = 'lh-dialog lh-quiz-dialog';
          host.appendChild(body());
          document.body.appendChild(host);
          return {{el: host, done: Promise.resolve(), close: () => host.remove()}};
        }},
      }};
      const set = {{
        id: 'set-math-1',
        count: 1,
        items: [{{
          cardId: 'card:math-analysis:1',
          prompt: 'How can a_(n+1)-a_n establish monotony?',
          displayChoices: ['$a_{{n+1}} - a_n \\\\ge 0$ everywhere', 'Random choice'],
          displayOriginal: [0, 1],
          correct: 0,
          answer: 'By sign of $a_{{n+1}} - a_n$',
          hint: '',
          topic: '',
          assessment: {{type: 'single_choice'}},
          due: true,
          status: 'new',
          dueAt: '',
        }}],
      }};
      quiz.openQuiz(ctx, set);
      await new Promise(r => setTimeout(r, 60));
      const dlg = document.querySelector('dialog.lh-quiz-dialog');
      const promptMath = dlg.querySelectorAll('.lh-quiz-prompt math').length;
      const optMath = dlg.querySelectorAll('.lh-opt label math').length;
      const optHasP = dlg.querySelectorAll('.lh-opt label p').length;
      dlg.remove();
      return {{promptMath, optMath, optHasP}};
    }}""")
    assert out["promptMath"] >= 1
    assert out["optMath"] >= 1
    assert out["optHasP"] == 0
