"""Exercise accurate, accessible sampling through the mounted Tutor reply."""
import json

from playwright.sync_api import expect

from backend.tutor_worked_visual import select
from test_chat_tutor import assert_clean, boot


def widget(harness, tmp_path, question, answer):
    rows = [
        {'role': 'user', 'seq': 1, 'content': question,
         'meta': {'learningHubWorkedVisual': select('math-analysis', question, 'default', 'default')}},
        {'role': 'assistant', 'seq': 2, 'content': answer, 'meta': {'turn_stats': {'stop_reason': 'stop'}}},
        {'role': 'done', 'seq': 3},
    ]
    context, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    card = page.locator('#lh-panel-tutor .lh-sim-host[data-sim-mounted="true"]')
    expect(card).to_have_count(1)
    return context, card


def test_function_samples_stay_on_fixed_curve_at_validated_boundaries(harness, tmp_path):
    other = {'sim_id': 'function-shift-explorer', 'title': 'Incorrect substitute',
             'params': {'preset': 'linear', 'a': 1, 'h': 0.5}}
    context, card = widget(harness, tmp_path,
        'Interactive graph for f(x)=x²−2. Compare f(a) and f(a+h). Start with a=1 and h=0.5.',
        'The two points are on the same graph.\n\n```lh-sim\n' + json.dumps(other) + '\n```')
    chart = card.get_by_role('img', name='Fixed graph of f of x equals x squared minus 2')
    status = card.get_by_role('status')
    expect(status).to_contain_text('A at x = 1 with f(a) = -1. B at x = 1.5 with f(a+h) = 0.25.')
    expect(status).to_contain_text('Δy) = 1.25')
    assert chart.get_attribute('aria-describedby') == status.get_attribute('id')
    assert status.get_attribute('aria-live') == 'polite'
    assert 'vertex' not in card.inner_text().lower()
    curve = card.locator('[data-part="function-sample-curve"]')
    geometry = curve.get_attribute('points')
    first_point = card.locator('[data-part="function-sample-a"]')
    first_x = first_point.get_attribute('cx')
    step = card.get_by_role('slider', name='Input change h')
    step.press('End')
    expect(step).to_have_value('3')
    expect(status).to_contain_text('A at x = 1 with f(a) = -1. B at x = 4 with f(a+h) = 14.')
    assert first_point.get_attribute('cx') == first_x and curve.get_attribute('points') == geometry
    start = card.get_by_role('slider', name='First input a')
    start.press('End')
    expect(start).to_have_value('4')
    expect(status).to_contain_text('B at x = 7 with f(a+h) = 47. Change in y (Δy) = 33.')
    assert chart.evaluate('el => el.getBBox().width < el.viewBox.baseVal.width')
    assert card.evaluate('el => el.scrollWidth <= el.clientWidth')
    assert_clean(context)


def test_function_samples_preserve_off_step_values_and_mark_undefined(harness, tmp_path):
    context, card = widget(harness, tmp_path,
        r'Interactive f ( a ) and f ( a + h ) for f(x)=\sqrt{x+3}. Start at a=-3.125 and h=0.625.',
        'The root is undefined for inputs below −3.')
    expect(card.get_by_role('slider', name='First input a')).to_have_value('-3.125')
    expect(card.get_by_role('slider', name='Input change h')).to_have_value('0.625')
    status = card.get_by_role('status')
    expect(status).to_contain_text('A at x = -3.125 with f(a) = undefined.')
    expect(status).to_contain_text('B at x = -2.5 with f(a+h) = 0.707')
    expect(status).to_contain_text('Δy) = undefined')
    expect(card.locator('[data-part="function-sample-a"]')).to_have_count(0)
    expect(card.locator('[data-part="function-sample-b"]')).to_have_count(1)
    assert_clean(context)
