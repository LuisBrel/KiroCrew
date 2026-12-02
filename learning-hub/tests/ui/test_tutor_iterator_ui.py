"""Operate the native Tutor stepper independently of the provider reply."""
from playwright.sync_api import expect

from backend.tutor_iterator import select
from test_chat_tutor import assert_clean, boot, calls


QUESTION = "Can we step through a list cursor? Use items = ['pear', -4, 'pear']; one = iter(items); two = one. Add controls."
OTHER = "Make this interactive: `values = [\"hello, there\", None, True,]; x = iter(values); y = x`."


def user(question=QUESTION, seq=1, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubIterator': select('python', question, 'default', 'default'), **meta}}


def reply(seq=2, reason='stop', **meta):
    return {'role': 'assistant', 'seq': seq, 'content': 'One iterator can be reached through either name.',
            'meta': {'turn_stats': {'stop_reason': reason}, **meta}}


def test_shared_cursor_supports_keyboard_tap_reset_and_exhaustion_on_phone(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [reply(1), user(seq=2)]}, viewport=(390, 844))
    widget = page.get_by_role('region', name='Shared iterator')
    expect(widget).to_be_visible()
    assert widget.evaluate("node => node.parentElement.previousElementSibling.dataset.role === 'user'")
    assert widget.evaluate('node => !node.parentElement.nextElementSibling')
    status = widget.get_by_role('status')
    results = widget.locator('ol li')
    expect(status).to_have_text('Shared cursor: 0 of 3.')
    expect(results).to_have_count(0)
    expect(widget).not_to_contain_text('pear')
    widget.screenshot(path=shots_dir/'shared-iterator-phone-initial.png')
    one = widget.get_by_role('button', name='Next one')
    two = widget.get_by_role('button', name='Next two')
    reset = widget.get_by_role('button', name='Reset')
    assert one.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
    one.focus()
    page.keyboard.press('Enter')
    expect(one).to_be_focused()
    expect(results).to_have_text(["next(one) → 'pear'"])
    page.keyboard.press('Tab')
    expect(two).to_be_focused()
    page.keyboard.press('Space')
    expect(status).to_have_text('next(two) → -4. Shared cursor: 2 of 3.')
    two.tap()
    one.tap()
    two.tap()
    expect(results).to_have_text(["next(one) → 'pear'", 'next(two) → -4', "next(two) → 'pear'",
                                  'next(one) → StopIteration', 'next(two) → StopIteration'])
    widget.screenshot(path=shots_dir/'shared-iterator-phone-exhausted.png')
    reset.focus()
    page.keyboard.press('Enter')
    expect(reset).to_be_focused()
    expect(results).to_have_count(0)
    expect(status).to_have_text('Reset. Shared cursor: 0 of 3.')
    two.tap()
    expect(results).to_have_text(["next(two) → 'pear'"])
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_visuals_are_turn_local_and_survive_provider_failure(harness, tmp_path):
    proof = select('python', QUESTION, 'default', 'default')
    rows = [user(QUESTION, 1, learningHubIterator=None), reply(2, learningHubIterator=proof),
            user(OTHER, 3, learningHubIterator=proof), reply(4), user(QUESTION, 5), reply(6, 'length'),
            user(QUESTION, 7), reply(8), {'role': 'system', 'seq': 9, 'meta': {'kind': 'stop_event'}},
            user(QUESTION, 10), reply(11), user(OTHER, 12), reply(13), user('Now two = iter(items).', 14), reply(15)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    widgets = page.get_by_role('region', name='Shared iterator')
    expect(widgets).to_have_count(4)
    first, _, _, second = widgets.all()
    second.get_by_role('button', name='Next y').click()
    expect(second.get_by_role('status')).to_have_text('next(y) → "hello, there". Shared cursor: 1 of 3.')
    expect(first.get_by_role('status')).to_have_text('Shared cursor: 0 of 3.')
    assert_clean(ctx)
