"""Replay signed mathematics through the actual model-reply renderer at phone width."""
from playwright.sync_api import expect

from backend.tutor_area import select
from test_chat_tutor import assert_clean, boot, calls


QUESTION = 'I keep mixing signed integral and area. Use f(x)=x on [-1,2] and start with a sketch or simple visual.'
FROZEN = ('For f(x) = x − 1 on [−1, 3], find the signed integral and geometric area. Use a small labeled sketch '
          'or two labeled triangle regions. Explain which value changes when I count the below-axis region as positive.')
ALTERNATE = 'Sketch the signed integral and geometric area of f(x)=3x−1 on [−1,2]. Let me toggle them.'
ABSOLUTE = 'Draw the signed integral and geometric area using f(x)=|x−1| on [-1,2].'
NEGATIVE = 'Draw the signed integral and area using f(x)=x on [-3,-1].'


def user(question, seq=1, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubArea': select('math-analysis', question), **meta}}


def reply(seq=2, reason='stop', content='Read the two parts of the graph from left to right.'):
    return {'role': 'assistant', 'seq': seq, 'content': content, 'meta': {'turn_stats': {'stop_reason': reason}}}


def test_original_exact_regions_at_phone_width_support_tap_and_keyboard(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [user(QUESTION), reply()]}, viewport=(390, 844))
    visual = page.get_by_role('region', name='Signed integral and geometric area')
    expect(visual).to_be_visible()
    expect(visual.locator('.lh-area-function')).to_have_text('f(x) = x on [−1, 2]')
    expect(visual.locator('li').first).to_have_text('ABelow the x-axis · [−1, 0]−0.5')
    expect(visual.locator('li').last).to_have_text('BAbove the x-axis · [0, 2]+2')
    expect(visual.get_by_role('img')).to_have_accessible_name('Shaded regions for f(x) = x on [−1, 2]. The horizontal axis is x and the vertical axis is y.')
    expect(visual.get_by_role('status')).to_have_text('Signed integral = 1.5. Below the x-axis counts negatively.')
    before = visual.locator('polyline').get_attribute('points')
    area = visual.get_by_role('button', name='Geometric area')
    assert area.evaluate("el => parseFloat(getComputedStyle(el).minBlockSize)") >= 44
    visual.screenshot(path=shots_dir/'signed-area-phone-integral.png')
    area.tap()
    expect(area).to_have_attribute('aria-pressed', 'true')
    expect(visual.get_by_role('status')).to_have_text('Geometric area = 2.5. Count every region positively.')
    expect(visual.locator('li').first).to_have_text('ABelow the x-axis · [−1, 0]+0.5')
    assert visual.locator('polyline').get_attribute('points') == before
    assert visual.locator('polygon[data-area-region="A"]').evaluate("p => !p.classList.contains('lh-area-negative')")
    visual.screenshot(path=shots_dir/'signed-area-phone-geometric.png')
    signed = visual.get_by_role('button', name='Signed integral')
    signed.focus()
    signed.press('Enter')
    expect(signed).to_be_focused()
    expect(signed).to_have_attribute('aria-pressed', 'true')
    expect(visual.get_by_role('status')).to_contain_text('1.5')
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert visual.evaluate("node => node === node.parentElement.firstElementChild")
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_fractional_split_absolute_curve_and_negative_only_case(harness, tmp_path):
    rows = [user(ALTERNATE), reply(), user(ABSOLUTE, 3), reply(4), user(NEGATIVE, 5), reply(6), user(FROZEN, 7), reply(8)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    visuals = page.locator('[data-part="signed-area"]')
    expect(visuals).to_have_count(4)
    rational, absolute, negative, frozen = visuals.all()
    expect(rational.locator('li').first).to_contain_text('[−1, 1/3]−8/3')
    expect(rational.locator('li').last).to_contain_text('[1/3, 2]+25/6')
    expect(rational.get_by_role('status')).to_contain_text('1.5')
    rational.get_by_role('button', name='Geometric area').click()
    expect(rational.get_by_role('status')).to_contain_text('41/6')
    expect(absolute.locator('li')).to_have_count(2)
    assert all('Above the x-axis' in line for line in absolute.locator('li').all_text_contents())
    expect(absolute.locator('li').first).to_contain_text('[−1, 1]+2')
    expect(absolute.get_by_role('status')).to_contain_text('2.5')
    expect(negative.locator('li')).to_have_count(1)
    expect(negative.get_by_role('status')).to_contain_text('−4')
    negative.get_by_role('button', name='Geometric area').click()
    expect(negative.get_by_role('status')).to_contain_text('Geometric area = 4.')
    expect(frozen.locator('li').first).to_contain_text('[−1, 1]−2')
    expect(frozen.locator('li').last).to_contain_text('[1, 3]+2')
    expect(frozen.get_by_role('status')).to_contain_text('Signed integral = 0.')
    frozen.get_by_role('button', name='Geometric area').click()
    expect(frozen.get_by_role('status')).to_contain_text('Geometric area = 4.')
    assert_clean(ctx)


def test_unbound_stale_assistant_supplied_unsupported_and_stopped_rows_do_not_get_graph(harness, tmp_path):
    known = select('math-analysis', QUESTION)
    rows = [user(QUESTION, learningHubArea=None), {**reply(), 'meta': {'stop_reason': 'stop', 'learningHubArea': known}},
            user(ALTERNATE, 3, learningHubArea=known), reply(4), user(QUESTION, 5), reply(6, 'length'),
            user(QUESTION + ' Let me work unaided.', 7), reply(8),
            user(QUESTION.replace('=x', '=x^2'), 9), reply(10),
            user(QUESTION, 11), reply(12), {'role': 'system', 'seq': 13, 'meta': {'kind': 'stop_event'}},
            user('Which one is 2.5?', 14), reply(15)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    expect(page.locator('[data-part="signed-area"]')).to_have_count(0)
    assert_clean(ctx)
