"""Playwright UI verification for v0.26.26:
- Mode/Thinking/Model dropdowns open upward (`data-placement="above"`) with Mode SVG glyphs and preserved option textContent
- Thinking effort enabled for `claude-haiku-5.5` and custom local model when live `selection-capabilities` supports it; disabled (`Fixed`) for `occamy` (`effort_supported: false`)
- Mounted tutor: zero native `<select>`, a study evidence control and a pinned mode selection, and non-blocking Gemini Live URL paste confirmation bar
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
    assert [r["val"] for r in out["optRows"]] == ["auto", "default", "debate", "coach", "apply", "guided", "case_study", "portfolio", "project_report", "research_essay", "oral_defense"]
    assert [r["txt"] for r in out["optRows"]] == ["Auto", "Normal", "Debate", "Coach", "Apply", "Guided", "Case study", "Portfolio", "Project report", "Research essay", "Oral exam"]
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
    assert page.locator('#lh-panel-tutor [data-part="mode-list"] [role="option"] svg.lh-model-opt-icon').count() == 11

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

    # Tutor settings exposes study evidence. Mode remains a conversation choice.
    page.locator('#lh-panel-tutor button[data-part="tutor-settings-button"]').click()
    page.get_by_role("button", name="Study evidence").wait_for()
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


def test_frontier_13_simulators_pearl_and_night(harness, tmp_path):
    """Mount all 13 lh-sim engines under both light (Pearl) and dark (Night) themes."""
    sims_js = (LH / "ui" / "app" / "artifacts" / "sims" / "registry.mjs").resolve().as_uri()
    page_file = tmp_path / "sims_all13.html"
    page_file.write_text(
        f"<!doctype html><html><head><meta charset='utf-8'><link rel='stylesheet' href='{CSS}'></head>"
        "<body><div class='lh-app' data-theme='light' style='padding: 20px;'></div></body></html>",
        encoding="utf-8",
    )
    h = harness(viewport=(1280, 900))
    h.page.goto(page_file.as_uri())

    specs = [
        {"version": 1, "sim_id": "bayes-explorer", "title": "Bayes", "params": {"prior": 0.01, "sensitivity": 0.9, "false_positive_rate": 0.1, "population": 1000}},
        {"version": 1, "sim_id": "conv2d-stepper", "title": "Conv2D", "params": {"input": [[1, 0, 1], [0, 1, 0], [1, 0, 1]], "kernel": [[1, 0], [0, 1]], "stride": 1, "padding": 0}},
        {"version": 1, "sim_id": "series-ratio-plot", "title": "Series", "params": {"preset": "geometric", "r": 0.5, "p": 2.0, "n_terms": 12}},
        {"version": 1, "sim_id": "sql-join-explorer", "title": "SQL Join", "params": {"join_type": "LEFT", "left_rows": [{"id": 1, "name": "Ana"}], "right_rows": [{"id": 1, "cid": 1, "amt": 50}], "left_key": "id", "right_key": "cid"}},
        {"version": 1, "sim_id": "function-shift-explorer", "title": "Shift", "params": {"preset": "quadratic", "a": 1.0, "h": 1.5}},
        {"version": 1, "sim_id": "scope-frame-stepper", "title": "Scope", "params": {"code": "def f(x):\n  return x", "frames": [{"label": "f(1)", "scope": "local", "vars": {"x": 1}}]}},
        {"version": 1, "sim_id": "german-syntax-builder", "title": "Satzklammer", "params": {"sentence_mode": "hauptsatz", "connector": "weil", "case_focus": "dat", "slots": {"vorfeld": "Heute", "verb1": "lerne", "mittelfeld": ["ich", "Deutsch"], "verb2": "vorbereiten"}}},
        {"version": 1, "sim_id": "search-mdp-stepper", "title": "A* Search", "params": {"mode": "search", "algorithm": "astar", "grid": [[0, 0, 0], [0, 1, 0], [0, 0, 0]], "start": [0, 0], "goal": [2, 2]}},
        {"version": 1, "sim_id": "cloud-sla-architecture-sim", "title": "Cloud SLA", "params": {"preset": "availability", "tiers": [{"name": "API", "sla": 0.999, "replicas": 2}]}},
        {"version": 1, "sim_id": "argument-evidence-mapper", "title": "Toulmin", "params": {"claim": "Clear definitions matter.", "evidence": [{"id": "e1", "text": "Shared metrics align.", "strength": 4, "source_type": "study"}], "warrant": "Shared frames unite.", "rebuttal": "Unless scales differ.", "lenses": [{"name": "Data", "note": "Check units"}]}},
        {"version": 1, "sim_id": "comm-framework-studio", "title": "4-Ears", "params": {"preset": "four-ears", "utterance": "Missing KPI numbers.", "ears": {"factual": "KPI missing.", "self_revelation": "Tense.", "relationship": "Need alignment.", "appeal": "Add KPIs."}}},
        {"version": 1, "sim_id": "mro-dispatch-stepper", "title": "C3 MRO", "params": {"classes": [{"name": "Base", "bases": [], "methods": ["run"]}, {"name": "Child", "bases": ["Base"], "methods": []}], "target_class": "Child", "method_name": "run"}},
        {"version": 1, "sim_id": "distribution-ci-explorer", "title": "CI Explorer", "params": {"preset": "normal_ci", "mean": 100, "sd": 15, "n": 25, "alpha": 0.05, "tails": "two", "null_mean": 95}},
    ]
    out = h.page.evaluate(f"""async (specs) => {{
      const reg = await import({json.dumps(sims_js)});
      const app = document.querySelector('.lh-app');
      const results = [];
      for (const theme of ['light', 'dark']) {{
        document.documentElement.dataset.theme = theme;
        app.dataset.theme = theme;
        app.replaceChildren();
        for (const spec of specs) {{
          const host = document.createElement('section');
          host.className = 'lh-sim lh-sim-host';
          host.dataset.simSpec = JSON.stringify(spec);
          app.appendChild(host);
          reg.hydrateSimulators(app, {{onWorksheet: () => {{}}}});
          const firstBtn = host.querySelector('button');
          if (firstBtn) firstBtn.click();
          results.push({{theme, id: spec.sim_id, hydrated: host.dataset.hydrated}});
        }}
      }}
      return results;
    }}""", specs)
    assert len(out) == 26
    assert all(r["hydrated"] == "true" for r in out), [r for r in out if r["hydrated"] != "true"]


def test_replayed_language_simulators_keep_the_clauses_and_reveal_the_rule(harness, tmp_path):
    from backend import render_sims

    spanish_scene = "Mientras Rosa leía, sonó el timbre"
    specs = [
        {"sim_id": "german-syntax-builder", "params": {
            "sentence_mode": "nebensatz", "connector": "weil",
            "slots": {"vorfeld": "weil", "verb1": "", "mittelfeld": ["Niko", "am Dienstag", "länger", "arbeiten"],
                      "verb2": "muss"}}},
        {"sim_id": "spanish-contrast-lab", "caption": "Premature model cue",
         "predict_prompt": "Premature prediction cue",
         "params": {"focus": "imperfecto_indefinido", "scene": spanish_scene, "task": "classificar_fondo_cambio"}},
    ]
    sims_js = (LH / "ui" / "app" / "artifacts" / "sims" / "registry.mjs").resolve().as_uri()
    page_file = tmp_path / "language-sims.html"
    page_file.write_text(
        "<!doctype html><meta charset='utf-8'><main>"
        + "".join(render_sims.sim_html(json.dumps(spec)) for spec in specs)
        + "</main>", encoding="utf-8")
    page = harness(viewport=(1280, 900)).page
    page.goto(page_file.as_uri())
    page.evaluate(f"""async () => (await import({json.dumps(sims_js)})).hydrateSimulators(document)""")
    german, spanish = [page.locator(".lh-sim-host").nth(i) for i in range(2)]
    assert german.get_attribute("data-hydrated") == spanish.get_attribute("data-hydrated") == "true"

    main = german.get_by_role("button", name="Hauptsatz (V2)")
    subordinate = german.get_by_role("button", name="Nebensatz", exact=False)
    line = german.locator(".lh-sim-preview")
    assert main.get_attribute("aria-pressed") == "true"
    assert "Niko muss am Dienstag länger arbeiten." in line.inner_text()
    assert german.get_by_role("table").count() == 0
    subordinate.click()
    assert subordinate.get_attribute("aria-pressed") == "true"
    assert "weil Niko am Dienstag länger arbeiten muss." in line.inner_text()
    assert "weil weil" not in line.inner_text()
    main.click()
    assert "Niko muss am Dienstag länger arbeiten." in line.inner_text()

    reveal = spanish.get_by_role("button", name="Reveal invariant rule")
    assert spanish_scene in spanish.inner_text()
    assert "¿Qué acción sirve de fondo" in spanish.inner_text()
    assert "Premature" not in spanish.inner_text()
    assert spanish.locator(".lh-sim-preview").count() == 0
    assert reveal.get_attribute("aria-expanded") == "false"
    reveal.click()
    hide = spanish.get_by_role("button", name="Hide invariant rule")
    assert hide.get_attribute("aria-expanded") == "true"
    assert spanish_scene in spanish.inner_text()
    assert "El imperfecto presenta el fondo en curso." in spanish.locator(".lh-sim-preview").inner_text()
    assert "El indefinido presenta el suceso acotado" in spanish.locator(".lh-sim-preview").inner_text()
    hide.click()
    assert spanish.locator(".lh-sim-preview").count() == 0
    assert spanish_scene in spanish.inner_text()


def test_language_simulators_distinguish_initial_constituent_and_exhibition_senses(harness, tmp_path):
    from backend import render_sims

    specs = [
        {"sim_id": "german-syntax-builder", "params": {"sentence_mode": "hauptsatz", "connector": "weil",
         "slots": {"vorfeld": "Heute", "verb1": "lernt", "mittelfeld": ["Niko", "Deutsch"], "verb2": ""}}},
        {"sim_id": "spanish-contrast-lab", "params": {"focus": "ser_estar"}},
    ]
    sims = (LH / "ui" / "app" / "artifacts" / "sims" / "registry.mjs").resolve().as_uri()
    source = tmp_path / "location-contrast.html"
    source.write_text("<!doctype html><meta charset='utf-8'>" + "".join(render_sims.sim_html(json.dumps(s)) for s in specs),
                      encoding="utf-8")
    page = harness().page
    page.goto(source.as_uri())
    page.evaluate(f"async () => (await import({json.dumps(sims)})).hydrateSimulators(document)")
    german, spanish = page.locator(".lh-sim-host").all()
    assert "1. Vorfeld" in german.inner_text() and "Heute lernt Niko Deutsch." in german.inner_text()
    german.get_by_role("button", name="Nebensatz", exact=False).press("Enter")
    assert "Satzrest" in german.inner_text() and "Subject + Mittelfeld" not in german.inner_text()
    comparison = spanish.get_by_role("row").filter(has_text="La exposición es en el museo")
    assert "La exposición está en el museo" in comparison.inner_text()
    assert "as an event" in comparison.inner_text() and "on display" in comparison.inner_text()
    assert spanish.locator(".lh-sim-preview").count() == 0
    spanish.get_by_role("button", name="Reveal invariant rule").press("Enter")
    assert "An exhibition can be an event or a display." in spanish.locator(".lh-sim-preview").inner_text()


def test_frontier_18_actions_and_scratchpad_worksheet(harness, tmp_path, monkeypatch):
    """Exercise native action dispatch (non-hijack, non-focus, debounce) and scratchpad worksheet."""
    actions_payload = [
        {"kind": "run_worked_solution", "label": "Worked solution", "params": {"topic": "Convergence"}},
        {"kind": "open_guided_study", "label": "Guided study", "params": {}},
    ]
    patched_fixture = h1.CHAT_FIXTURE.replace(
        "...(S.offers ? {offers: S.offers, extra_field: 'kept'} : {})",
        f"...(S.offers ? {{offers: S.offers, extra_field: 'kept'}} : {{}}), actions: {json.dumps(actions_payload)}",
    )
    monkeypatch.setattr(h1, "CHAT_FIXTURE", patched_fixture)
    h, page = h1.boot(harness, tmp_path)
    ws_js = (LH / "ui" / "app" / "views" / "tutor-worksheet.mjs").resolve().as_uri()
    assert h.page.locator("#lh-panel-tutor").count() == 1

    # 1. Scratchpad worksheet behavior in German course (no Python Run button, live word count)
    ws_out = h.page.evaluate(f"""async () => {{
      const ws = await import({json.dumps(ws_js)});
      let asked = '';
      const root = document.querySelector('#lh-panel-tutor');
      ws.openWorksheet({{
        root,
        win: window,
        dialog: ({{body}}) => {{
          root.appendChild(body);
          return {{close: () => body.remove(), done: new Promise(() => {{}})}};
        }},
        render: null,
        api: {{post: async () => ({{}})}},
        course: 'german',
        sessionId: 'sess-de-1',
        sectionId: 'u1-s1',
        topic: 'Weil & Nebensatz',
        onAsk: (p) => {{ asked = p; }},
      }});
      const dlgDesc = document.body.querySelector('.lh-worksheet-scratchpad') ? null : null;
      const wsEl = document.body.querySelector('.lh-worksheet.lh-worksheet-scratchpad');
      const activeLang = wsEl?.querySelector('.lh-worksheet-languages button[aria-pressed="true"]')?.dataset.language;
      const runBtn = wsEl?.querySelector('.lh-worksheet-actions button');
      const runHidden = runBtn?.hidden;
      const ta = wsEl?.querySelector('textarea');
      const gutterDisplay = getComputedStyle(wsEl.querySelector('.lh-worksheet-gutter')).display;
      const taWidth = ta.getBoundingClientRect().width;
      ta.value = 'Heute lerne ich Deutsch, weil die Satzklammer wichtig ist.';
      ta.dispatchEvent(new Event('input', {{bubbles: true}}));
      const noteText = wsEl?.querySelector('p[role="status"]')?.textContent || '';
      const askBtn = Array.from(wsEl?.querySelectorAll('.lh-worksheet-actions button') || []).find(b => b.textContent.includes('Send draft'));
      askBtn?.click();
      return {{activeLang, runHidden, gutterDisplay, taWidth, noteText, asked}};
    }}""")
    assert ws_out["activeLang"] == "scratchpad"
    assert ws_out["runHidden"] is True
    assert ws_out["gutterDisplay"] == "none"
    assert ws_out["taWidth"] > 350
    assert "words" in ws_out["noteText"]
    assert "Heute lerne ich Deutsch" in ws_out["asked"]
    assert "```python" not in ws_out["asked"]

    # Check Scratchpad title + description update on real dialog wrapper too
    ws_dlg = h.page.evaluate(f"""async () => {{
      const ws = await import({json.dumps(ws_js)});
      const root = document.querySelector('#lh-panel-tutor');
      ws.openWorksheet({{
        root,
        win: window,
        dialog: ({{title, description, body}}) => {{
          const dlg = document.createElement('dialog');
          const inner = document.createElement('div');
          inner.className = 'lh-dlg-body';
          const h2 = document.createElement('h2'); h2.textContent = title;
          const p = document.createElement('p'); p.className = 'lh-small'; p.textContent = description;
          inner.append(h2, p, body);
          dlg.appendChild(inner);
          document.body.appendChild(dlg);
          return {{dialog: dlg, close: () => dlg.remove(), done: new Promise(() => {{}})}};
        }},
        render: null,
        api: {{post: async () => ({{}})}},
        course: 'german',
        sessionId: 'sess-de-2',
        sectionId: 'u1-s1',
        topic: 'Weil & Nebensatz',
        onAsk: () => {{}},
      }});
      const padTitle = document.querySelector('dialog:last-of-type h2')?.textContent || '';
      const padDesc = document.querySelector('dialog:last-of-type .lh-dlg-body > p.lh-small')?.textContent || '';
      document.querySelector('dialog:last-of-type [data-language="python"]')?.click();
      const pyTitle = document.querySelector('dialog:last-of-type h2')?.textContent || '';
      const pyDesc = document.querySelector('dialog:last-of-type .lh-dlg-body > p.lh-small')?.textContent || '';
      document.querySelector('dialog:last-of-type')?.remove();
      return {{padTitle, padDesc, pyTitle, pyDesc}};
    }}""")
    assert ws_dlg["padTitle"] == "Writing scratchpad"
    assert "Draft locally." in ws_dlg["padDesc"]
    assert ws_dlg["pyTitle"] == "Practice worksheet"
    assert "Run code locally." in ws_dlg["pyDesc"]

    # 2. Real mounted lh-action pills rendered by tutor.mjs + 400ms click debounce + non-hijack Worked solution
    page.wait_for_selector('#lh-panel-tutor button.lh-action-pill[data-action-kind="run_worked_solution"]')
    b1 = page.locator('#lh-panel-tutor button.lh-action-pill[data-action-kind="run_worked_solution"]').first
    b2 = page.locator('#lh-panel-tutor button.lh-action-pill[data-action-kind="open_guided_study"]').first
    sends_before = len(h1.calls(page, "POST", r"/send$"))
    b1.click()
    assert b1.get_attribute("data-busy") == "1"
    box_val = page.locator("#lh-panel-tutor textarea").input_value()
    assert "Convergence" in box_val or "worked solution" in box_val.lower()
    # fillWithoutHijack must NOT auto-submit to /send
    assert len(h1.calls(page, "POST", r"/send$")) == sends_before
    # Debounce blocks rapid double-click within 400ms; wait >450ms for next distinct action button
    page.wait_for_timeout(450)
    b2.click()
    assert page.locator(".lh-tutor").get_attribute("data-guided-open") == "true"



def test_math_visuals_verify_endpoints_and_strict_epsilon_on_a_phone(harness, tmp_path):
    registry = (LH / "ui/app/artifacts/sims/registry.mjs").as_uri()
    source = tmp_path / "math-explorers.html"
    source.write_text(f'<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="{CSS}"><main class="lh-app"></main>')
    page = harness(viewport=(390, 844)).page
    page.goto(source.as_uri())

    def show(name, params):
        page.evaluate("""async ([module, sim_id, params]) => {
          const {hydrateSimulators} = await import(module);
          const main = document.querySelector('main'), host = document.createElement('section');
          host.className = 'lh-sim-host';
          host.dataset.simSpec = JSON.stringify({version: 1, sim_id, title: 'Test the interval', params});
          main.replaceChildren(host); hydrateSimulators(main, {});
        }""", [registry, name, params])

    def move(value):
        page.locator('input[type=range]').evaluate("(el, value) => { el.value = value; el.dispatchEvent(new Event('input')); }", value)
        return page.locator('output').inner_text()

    for relation, expected in [("le", "true"), ("lt", "false"), ("ge", "true"), ("gt", "false")]:
        show("absolute-distance-line", {"center": 1, "radius": 2, "relation": relation})
        assert move(10).endswith(f"is {expected}.")
        assert move(30).startswith("x = 3 is 2 units")
    show("sequence-tolerance", {"preset": "reciprocal", "epsilon": 0.05})
    assert "N = 21" in page.locator('output').inner_text()
    assert "N = 11" in move(10)
    trial = page.get_by_role("spinbutton", name="Try a starting index N")
    trial.fill("25")
    assert "1/25 = 0.04" in move(4)
    assert "starting term fails" in page.locator('output').inner_text()
    chart = page.get_by_role("img", name="Boundary detail", exact=False)
    assert chart.get_attribute("aria-label") == "Boundary detail of the distance to zero. n = 25: on boundary. n = 26: first inside ε = 0.04."
    assert chart.get_by_text("n = 25", exact=True).is_visible() and chart.get_by_text("n = 26", exact=True).is_visible()
    points = chart.locator('circle[data-index="25"], circle[data-index="26"]').evaluate_all("(points) => points.map(p => +p.getAttribute('cy'))")
    assert points[1] - points[0] > 10
    page.get_by_role("button", name="Show whole sequence").press("Enter")
    assert page.get_by_role("img", name="Sequence terms and tolerance band around zero").is_visible()
    page.get_by_role("button", name="Show boundary detail").press("Enter")
    assert chart.is_visible()
    page.get_by_text("Compare nearby terms", exact=True).click()
    assert page.locator('tbody tr').all_inner_texts() == [
        "24\t1/24\tNo · outside", "25\t1/25\tNo · on boundary", "26\t1/26\tYes"]
    trial.press("ArrowUp")
    assert "1/26 < 0.04. The entire tail fits" in page.locator('output').inner_text()
    assert "1/26 > 0.03" in move(3)
    assert "n = 33: above band. n = 34: first inside" in chart.get_attribute("aria-label")
    trial.fill("")
    assert "Enter a whole starting index" in page.locator('output').inner_text()
    trial.fill("200")
    assert "1/200 < 0.03" in page.locator('output').inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("combobox", name="Sequence").select_option("alternating")
    assert "No N works" in page.locator('output').inner_text()
    assert page.get_by_role("button", name="Show boundary detail").count() == 0
    assert "on the boundary" in move(100)
    page.get_by_role("combobox", name="Sequence").select_option("alternating_reciprocal")
    assert "distance to zero. n = 1: on boundary. n = 2: first inside" in chart.get_attribute("aria-label")
