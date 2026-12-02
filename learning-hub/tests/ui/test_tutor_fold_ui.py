"""Operate the typed fold activity at phone width, keyed to its signed learner row."""

from playwright.sync_api import expect

from backend.tutor_fold import select
from test_chat_tutor import assert_clean, boot, calls
from test_tutor_fold import ALTERNATE, EXACT


def user(question, seq, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubFold': select('oop-functional-python', question, 'default', 'default'), **meta}}


def reply(seq, **meta):
    return {'role': 'assistant', 'seq': seq, 'content': 'This was an earlier reply.',
            'meta': {'turn_stats': {'stop_reason': 'stop'}, **meta}}


def test_exact_trace_and_separate_reveals_at_phone_width(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [reply(1), user(EXACT, 2)]}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Subtraction fold stepper')
    expect(activity).to_be_visible()
    assert activity.evaluate('node => !node.parentElement.nextElementSibling')
    step = activity.get_by_role('button', name='Step', exact=True)
    reset = activity.get_by_role('button', name='Reset', exact=True)
    left = activity.get_by_role('region', name='Left fold')
    right = activity.get_by_role('region', name='Right fold')
    reveal_left = left.get_by_role('button', name='Reveal left fold total')
    reveal_right = right.get_by_role('button', name='Reveal right fold total')
    left_steps = left.get_by_role('listitem')
    right_steps = right.get_by_role('listitem')
    expect(activity.locator('.lh-fold-controls + p')).to_have_text('Steps shown: 0 of 3.')
    expect(left_steps).to_have_count(0)
    expect(right_steps).to_have_count(0)
    expect(reveal_left).to_be_disabled()
    expect(reveal_right).to_be_disabled()
    assert min(control.evaluate('el => parseFloat(getComputedStyle(el).minHeight)')
               for control in (step, reset, reveal_left, reveal_right)) >= 44
    step.focus()
    page.keyboard.press('Enter')
    expect(left_steps).to_have_text(['10 − 4 = 6'])
    expect(right_steps).to_have_text(['2 − 10 = −8'])
    expect(reveal_left).to_be_disabled()
    step.tap()
    expect(left_steps.last).to_have_text('6 − 1 = 5')
    expect(right_steps.last).to_have_text('1 − (−8) = 9')
    expect(reveal_right).to_be_disabled()
    step.focus()
    page.keyboard.press('Space')
    expect(step).to_have_attribute('aria-disabled', 'true')
    expect(left_steps.last).to_have_text('5 − 2 = ?')
    expect(right_steps.last).to_have_text('4 − 9 = ?')
    expect(activity.locator('.lh-fold-total')).to_have_text(['', ''])
    activity.screenshot(path=shots_dir/'fold-phone-before-reveal.png')
    reveal_left.focus()
    page.keyboard.press('Space')
    expect(left_steps.last).to_have_text('5 − 2 = 3')
    expect(left.get_by_role('status')).to_have_text('Total: 3.')
    expect(right_steps.last).to_have_text('4 − 9 = ?')
    expect(right.locator('.lh-fold-total')).to_be_empty()
    reveal_right.tap()
    expect(right_steps.last).to_have_text('4 − 9 = −5')
    expect(right.get_by_role('status')).to_have_text('Total: −5.')
    activity.screenshot(path=shots_dir/'fold-phone-after-reveal.png')
    reset.tap()
    expect(activity.locator('.lh-fold-total')).to_have_text(['', ''])
    expect(activity.get_by_role('listitem')).to_have_count(0)
    expect(reveal_left).to_be_disabled()
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_alternate_numbers_and_malformed_or_assistant_metadata(harness, tmp_path):
    exact = select('oop-functional-python', EXACT, 'default', 'default')
    rows = [user(ALTERNATE, 1), reply(2, learningHubFold=exact), user(ALTERNATE, 3, learningHubFold=exact),
            user(EXACT, 4, learningHubFold={'values': [4, '1', 2], 'start': 10}), reply(5)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    activity = page.get_by_role('region', name='Subtraction fold stepper')
    expect(activity).to_have_count(1)
    step = activity.get_by_role('button', name='Step', exact=True)
    for _ in range(3):
        step.click()
    left = activity.get_by_role('region', name='Left fold')
    right = activity.get_by_role('region', name='Right fold')
    expect(left.get_by_role('listitem')).to_have_text(['(−2) − (−3) = 1', '1 − 0 = 1', '1 − 7 = ?'])
    expect(right.get_by_role('listitem')).to_have_text(['7 − (−2) = 9', '0 − 9 = −9', '(−3) − (−9) = ?'])
    right.get_by_role('button', name='Reveal right fold total').click()
    expect(right.get_by_role('status')).to_have_text('Total: 6.')
    expect(left.locator('.lh-fold-total')).to_be_empty()
    left.get_by_role('button', name='Reveal left fold total').click()
    expect(left.get_by_role('status')).to_have_text('Total: −6.')
    assert_clean(ctx)
