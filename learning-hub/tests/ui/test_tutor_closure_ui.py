"""Exercise the full Tutor activity before the current chat receives an assistant reply."""
from playwright.sync_api import expect

from backend.tutor_closure import select
from test_chat_tutor import assert_clean, boot, calls


QUESTION = "Build a stepper for def create(): followed by indented readers = []; for token in ('ivy', 8, None): readers.append(lambda: token); return readers."
CAPTURE = 'Change just the lambda to lambda token=token: token. Trace the same steps and show what Call all produces.'


def user(question, seq, previous=(), **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubClosure': select('python', question, 'default', 'default', previous), **meta}}


def reply(seq, reason='stop', **meta):
    return {'role': 'assistant', 'seq': seq, 'content': 'There is a closure example.',
            'meta': {'turn_stats': {'stop_reason': reason}, **meta}}


def test_creation_trace_and_both_capture_modes_at_phone_width(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    opening = user(QUESTION, 1)
    revision = user(CAPTURE, 3, [opening])
    ctx, page = boot(touch, tmp_path, {'initialRows': [opening, reply(2, 'length'), revision]}, viewport=(390, 844))
    widgets = page.get_by_role('region', name='Closure stepper')
    expect(widgets).to_have_count(2)
    late, captured = widgets.all()
    assert captured.evaluate('node => !node.parentElement.nextElementSibling')
    assert late.locator('pre code').text_content() == ("def create():\n    readers = []\n    for token in ('ivy', 8, None):\n"
                                                     "        readers.append(lambda: token)\n    return readers")
    expect(captured.locator('pre code')).to_contain_text('lambda token=token: token')
    for index, (widget, wanted) in enumerate([(late, '[None, None, None]'), (captured, "['ivy', 8, None]")]):
        step = widget.get_by_role('button', name='Step')
        call = widget.get_by_role('button', name='Call all')
        status = widget.get_by_role('status').first
        output = widget.get_by_role('status').last
        expect(call).to_be_disabled()
        expect(status).to_have_text('token is unbound. Functions created: 0 of 3.')
        step.focus()
        page.keyboard.press('Enter')
        expect(status).to_have_text("token = 'ivy'. Functions created: 1 of 3.")
        expect(output).to_be_empty()
        assert step.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
        step.tap()
        expect(status).to_have_text('token = 8. Functions created: 2 of 3.')
        expect(call).to_be_disabled()
        step.tap()
        expect(status).to_have_text('token = None. Functions created: 3 of 3.')
        expect(call).to_be_enabled()
        expect(output).to_be_empty()
        widget.screenshot(path=shots_dir/f'closure-phone-staged-{index}.png')
        call.focus()
        page.keyboard.press('Space')
        expect(output.locator('code')).to_have_text(wanted)
        widget.screenshot(path=shots_dir/f'closure-phone-called-{index}.png')
        widget.get_by_role('button', name='Reset').tap()
        expect(status).to_have_text('token is unbound. Functions created: 0 of 3.')
        expect(output).to_be_empty()
        expect(call).to_be_disabled()
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_stale_delta_and_model_metadata_cannot_mount_ui(harness, tmp_path):
    opening = user(QUESTION, 1)
    stale = user(CAPTURE, 5, [opening])
    rows = [user(QUESTION, 1, learningHubClosure=None), reply(2, learningHubClosure=opening['meta']['learningHubClosure']),
            user('Irrelevant next question.', 3), reply(4), stale, reply(6)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    expect(page.get_by_role('region', name='Closure stepper')).to_have_count(0)
    assert_clean(ctx)


def test_working_native_activity_keeps_the_companion_reply_free_of_a_duplicate_simulator_error(harness, tmp_path):
    answer = 'Try Step to inspect the binding.\n\n```lh-sim\n{"sim_id":"unknown"}\n```'
    rows = [user(QUESTION, 1), {**reply(2), 'content': answer},
            user('Please show me a different simulation.', 3), {**reply(4), 'content': answer}]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    expect(page.get_by_role('region', name='Closure stepper')).to_have_count(1)
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    expect(replies.first).to_contain_text('Try Step to inspect the binding.')
    expect(replies.first.locator('.lh-sim-error')).to_have_count(0)
    expect(replies.nth(1).locator('.lh-sim-error')).to_be_visible()
    assert_clean(ctx)
