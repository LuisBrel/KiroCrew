"""Chromium E2E verification for Guided mode, lh-check, lh-sim, clickable chips, Unit 0 Study UI, and PZ readiness."""
import json
import pathlib
import sys

import pytest
from playwright.sync_api import expect

LH = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LH / 'tests' / 'ui'))
sys.path.insert(0, str(LH / 'backend'))

import render_bridge as rb  # noqa: E402
from test_chat_tutor import assert_clean, boot, calls  # noqa: E402


def test_guided_mode_pill_show_full_answer_and_clickable_chips(harness, tmp_path):
    reply_with_options = (
        "Let's anchor this with a 1,000-person test.\n\n"
        "**Quick check:** Out of 1,000 people with 1% prevalence, how many actually have the condition?\n\n"
        "```lh-options\n"
        '["Here is my answer", "Walk me through Step 1", "Give me a harder quick check"]\n'
        "```"
    )
    h, page = boot(harness, tmp_path, cfg={'firstReply': reply_with_options})
    assert_clean(h)

    # Show full answer button starts hidden in Normal mode
    show_full = page.locator('#lh-panel-tutor [data-part="show-full-answer"]')
    assert show_full.is_hidden()

    # Clickable lh-options chips render inside the tutor bubble
    chips = page.locator('#lh-panel-tutor .lh-quick-chips .lh-chip')
    assert chips.count() >= 2
    assert chips.nth(0).text_content() == 'Walk me through Step 1'

    # Switch mode to Guided via the mode menu
    mode_btn = page.locator('#lh-panel-tutor button.lh-model-btn[data-part="mode"]')
    mode_btn.click()
    guided_item = page.locator('#lh-panel-tutor [data-part="mode-list"] [role="option"]', has_text='Guided')
    assert guided_item.count() == 1
    guided_item.click()
    assert not show_full.is_hidden()

    # Clicking Show full answer sends the opt-out prompt cleanly
    show_full.click()
    page.wait_for_function(
        "window.__g4.calls.some(c => c.method === 'POST' && c.path.includes('/send') && c.body.message.includes('full explanation'))",
        timeout=10000,
    )

    # A recorded send can precede the end of the Tutor turn.
    expect(mode_btn).to_be_enabled(timeout=10000)
    chips.nth(0).click()
    page.wait_for_function(
        """label => document.querySelector('#lh-panel-tutor textarea').value.startsWith(label)
            || window.__g4.calls.some(c => c.method === 'POST' && c.path.includes('/send') && c.body.message === label)""",
        arg='Walk me through Step 1',
        timeout=10000,
    )
    assert_clean(h)


def test_lh_check_mcq_cloze_xss_and_opt_in_logging(harness, tmp_path):
    xss_mcq = json.dumps({
        'version': 1,
        'id': 'xss-mcq-1',
        'kind': 'mcq',
        'prompt': 'Base rate check <script>window.__xss=1</script><img src=x onerror=window.__xss=2>',
        'mcq': {'options': ['8.3%', '90%'], 'correct_index': 0},
        'feedback': {
            'correct': 'Exact match!',
            'incorrect': 'Careful with prevalence.',
            'misconception_label': 'Base rate fallacy',
        },
    })
    cloze_spec = json.dumps({
        'version': 1,
        'id': 'de-cloze-1',
        'kind': 'cloze',
        'prompt': 'Complete Konjunktiv II:',
        'cloze': {'template': 'Wenn ich Zeit {{blank}}.', 'blanks': [{'accepted': ['hätte', 'haette']}]},
        'feedback': {'correct': 'Prima!', 'incorrect': 'Use hätte.'},
    })
    first_reply = f"```lh-check\n{xss_mcq}\n```\n\n```lh-check\n{cloze_spec}\n```"
    h, page = boot(harness, tmp_path, cfg={'firstReply': first_reply})
    assert_clean(h)
    assert page.evaluate('window.__xss === undefined')

    checks = page.locator('#lh-panel-tutor .lh-check-host[data-hydrated="true"]')
    assert checks.count() == 2

    # Wrong MCQ selection displays misconception label, never auto-records attempt
    mcq = checks.nth(0)
    mcq.locator('button.lh-check-opt', has_text='90%').click()
    mcq.get_by_role('button', name='Check answer').click()
    fb = mcq.locator('.lh-check-feedback')
    assert 'Base rate fallacy' in fb.text_content()
    assert calls(page, 'POST', r'/attempts') == []

    # Correct MCQ selection reveals Save to practice log button
    mcq.locator('button.lh-check-opt', has_text='8.3%').click()
    mcq.get_by_role('button', name='Check answer').click()
    assert 'Exact match!' in fb.text_content()
    save_btn = mcq.get_by_role('button', name='Save to practice log')
    assert not save_btn.is_hidden()
    save_btn.click()
    page.wait_for_function("window.__g4.calls.some(c => c.path.includes('/attempts'))", timeout=10000)
    attempt_calls = calls(page, 'POST', r'/attempts$')
    assert len(attempt_calls) == 1
    assert attempt_calls[0]['body']['support_used'] == ['inline-check']
    assert attempt_calls[0]['body']['result'] == 'pass'

    # Cloze interaction works and never leaks literal "null" or "undefined"
    assert 'null' not in (mcq.text_content() or '').lower().split()
    clz = checks.nth(1)
    assert 'null' not in (clz.text_content() or '').lower().split()
    clz.locator('input.lh-check-blank').fill('hätte')
    clz.get_by_role('button', name='Check answer').click()
    assert 'Prima!' in clz.locator('.lh-check-feedback').text_content()
    assert_clean(h)


@pytest.mark.parametrize('spec', [
    {'version': 1, 'sim_id': 'bayes-explorer', 'title': 'Bayes Explorer',
     'params': {'prior': 0.01, 'sensitivity': 0.9, 'false_positive_rate': 0.1, 'population': 1000}},
    {'version': 1, 'sim_id': 'conv2d-stepper', 'title': 'Conv2D Stepper',
     'params': {'input': [[1, 0, 2, 1], [0, 1, 1, 0], [2, 1, 0, 1], [1, 0, 1, 2]],
                'kernel': [[1, 0], [0, -1]], 'stride': 1, 'padding': 0}},
    {'version': 1, 'sim_id': 'series-ratio-plot', 'title': 'Series Ratio Plot',
     'params': {'preset': 'geometric', 'r': 0.5, 'p': 2.0, 'n_terms': 10}},
    {'version': 1, 'sim_id': 'sql-join-explorer', 'title': 'SQL Join Explorer',
     'params': {'join_type': 'LEFT', 'left_key': 'id', 'right_key': 'id',
                'left_rows': [{'id': 1, 'name': 'Ada'}, {'id': 2, 'name': 'Lin'}],
                'right_rows': [{'id': 1, 'score': 95}]}},
    {'version': 1, 'sim_id': 'function-shift-explorer', 'title': 'Function Shift Explorer',
     'params': {'preset': 'quadratic', 'a': 1.0, 'h': 1.5}},
    {'version': 1, 'sim_id': 'scope-frame-stepper', 'title': 'Scope Frame Stepper',
     'params': {'code': 'def make(x):\n    return lambda y: x + y',
                'frames': [
                    {'label': 'make(10)', 'scope': 'enclosing', 'vars': {'x': 10, 'meta': {'cell': 1}}, 'note': 'Captures x=10 in closure cell.'},
                    {'label': 'fn(5)', 'scope': 'local', 'vars': {'y': 5, 'return': 15}, 'note': 'Reads y from local, x from enclosing.'},
                ]}},
])
def test_lh_sim_all_five_widgets_hydrate_and_interact(harness, tmp_path, spec):
    sim_md = f"Interactive test:\n\n```lh-sim\n{json.dumps(spec)}\n```"
    h, page = boot(harness, tmp_path, cfg={'firstReply': sim_md})
    assert_clean(h)

    card = page.locator('#lh-panel-tutor .lh-sim-host[data-hydrated="true"]')
    assert card.count() == 1
    assert spec['title'] in card.text_content()
    sim_id = spec['sim_id']
    if sim_id != 'sql-join-explorer':
        assert 'null' not in (card.text_content() or '').lower().split()
    if sim_id in ('bayes-explorer', 'series-ratio-plot', 'function-shift-explorer'):
        assert card.locator('svg.lh-sim-svg').count() >= 1
        slider = card.locator('input[type="range"]').first
        slider.fill('0.5' if sim_id != 'bayes-explorer' else '0.05')
        slider.dispatch_event('input')
    elif sim_id == 'conv2d-stepper':
        assert card.locator('table.lh-sim-matrix').count() >= 3
        card.get_by_role('button', name='Next step').click()
        assert 'Out 3×3 =' in card.locator('.lh-sim-readout').text_content()
        assert 'step 2/' in card.locator('.lh-sim-readout').text_content()
    elif sim_id == 'sql-join-explorer':
        assert card.locator('table.lh-sim-matrix').count() >= 1
        card.get_by_role('button', name='INNER', exact=True).click()
        assert 'INNER JOIN result' in card.text_content()
        card.get_by_role('button', name='Open in Worksheet').click()
        page.wait_for_selector('dialog.lh-worksheet-dialog[open] textarea, dialog[open] textarea', timeout=10000)
        assert 'CREATE TEMP TABLE' in (page.locator('dialog[open] textarea').first.input_value() or '')
    elif sim_id == 'scope-frame-stepper':
        assert card.locator('table.lh-sim-matrix').count() == 1
        assert '[object Object]' not in (card.text_content() or '')
        assert 'undefined' not in (card.text_content() or '').lower().split()
        card.get_by_role('button', name='Next step').click()
        assert 'Frame 2/2' in card.locator('.lh-sim-readout').text_content()
        card.get_by_role('button', name='Open in Worksheet').click()
        page.wait_for_selector('dialog.lh-worksheet-dialog[open] textarea, dialog[open] textarea', timeout=10000)
        assert 'def make(x):' in (page.locator('dialog[open] textarea').first.input_value() or '')

    assert_clean(h)


def test_exam_readiness_card_and_unit0_sanitized_fragment(harness):
    eng = rb.load_engines()
    sec_div = rb.study_section('math-analysis', 'P0.5.division', engines=eng)

    h = harness()
    page = h.open()
    html = page.evaluate("""async ([cardUrl, renderClientUrl, divHtml]) => {
      const {renderExamReadinessCard} = await import(cardUrl);
      const {sanitize} = await import(renderClientUrl);
      const host = document.createElement('div');
      document.body.appendChild(host);
      host.appendChild(renderExamReadinessCard({
        pass_threshold_percent: 80,
        min_questions_per_unit: 6,
        ready_units: 1,
        total_units: 3,
        eligible_for_exam: false,
        units: [
          {unit_id: 'unit-0', title: 'Foundations', answered_count: 6, min_questions: 6, unit_avg_pct: 91.7, status: 'READY_FOR_PZ'},
          {unit_id: 'unit-1', title: 'Sequences', answered_count: 6, min_questions: 6, unit_avg_pct: 66.7, status: 'BELOW_THRESHOLD'},
          {unit_id: 'unit-2', title: 'Continuity', answered_count: 2, min_questions: 6, unit_avg_pct: 100.0, status: 'IN_PROGRESS'},
        ],
      }));
      const u0 = document.createElement('div');
      u0.appendChild(sanitize(divHtml));
      document.body.appendChild(u0);
      return {
        pzHtml: host.innerHTML,
        svgCount: u0.querySelectorAll('.role-diagrams svg').length,
        foldCount: u0.querySelectorAll('details.u0-fold').length,
      };
    }""", [
        (LH / 'ui' / 'app' / 'views' / 'exam-readiness-card.mjs').as_uri(),
        (LH / 'ui' / 'app' / 'render-client.mjs').as_uri(),
        sec_div['html'],
    ])
    assert 'pz-readiness' in html['pzHtml']
    assert 'PZ Ready' in html['pzHtml']
    assert '92%' in html['pzHtml']
    assert '67%' in html['pzHtml']
    assert 'Continuity' in html['pzHtml']
    assert html['svgCount'] >= 1
    assert html['foldCount'] >= 2
    assert h.app_errors() == []
