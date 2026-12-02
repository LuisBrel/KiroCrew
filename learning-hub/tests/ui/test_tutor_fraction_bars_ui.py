"""Inspect and operate the signed native fraction panel at phone width."""
from playwright.sync_api import expect

from backend.tutor_fraction_bars import select
from test_chat_tutor import assert_clean, boot, calls
from test_tutor_fraction_bars import ALTERNATE, EXACT


def user(question, seq, **meta):
    proof = select('math-analysis', question, 'default', 'default')
    return {'role': 'user', 'seq': seq, 'content': question, 'meta': {'learningHubFractionBars': proof, **meta}}


def assert_bars(activity, fractions):
    images = activity.get_by_role('img')
    expect(images).to_have_count(2)
    for image, (n, d) in zip(images.all(), fractions):
        expect(image).to_have_accessible_name(f'{n}/{d}. {n} of {d} equal pieces shaded.')
        expect(image.locator('span')).to_have_count(d)
        expect(image.locator('span').first).to_have_class('is-shaded')
        expect(image.locator('.is-shaded')).to_have_count(n)
    first, second = [image.bounding_box() for image in images.all()]
    assert first['x'] == second['x'] and first['width'] == second['width']
    for image in images.all():
        assert image.evaluate('node => { const widths = [...node.children].map(piece => piece.getBoundingClientRect().width);'
                              'return Math.max(...widths) - Math.min(...widths) < 0.1; }')


def test_fraction_opener_renders_equal_wholes_with_no_denominator_hint(harness, tmp_path, shots_dir):
    ctx, page = boot(harness, tmp_path, {'initialRows': [user(EXACT, 1)]}, viewport=(390, 844), wait_for_reply=False)
    activity = page.get_by_role('region', name='Fraction bars')
    expect(activity).to_be_visible()
    assert activity.evaluate('node => node.parentElement.previousElementSibling.dataset.role === "user"')
    assert_bars(activity, [(1, 2), (1, 3)])
    expect(activity.get_by_text('Your turn: 1/2 + 1/3', exact=True)).to_be_visible()
    expect(activity.get_by_role('button')).to_have_count(0)
    assert '5/6' not in activity.inner_text() and 'sixths' not in activity.inner_text()
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    activity.screenshot(path=shots_dir / 'foundations-fraction-bars-390.png')
    assert_clean(ctx)


def test_fraction_partitions_toggle_by_keyboard_and_touch_without_computing_sum(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    original = user(ALTERNATE, 1)
    proof = original['meta']['learningHubFractionBars']
    rows = [original, user(EXACT, 2, learningHubFractionBars=proof),
            {'role': 'assistant', 'seq': 3, 'content': ALTERNATE, 'meta': {'learningHubFractionBars': proof}}]
    ctx, page = boot(touch, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Fraction bars')
    expect(activity).to_have_count(1)
    assert_bars(activity, [(2, 3), (1, 4)])
    toggle = activity.get_by_role('button', name='Show matching partitions')
    expect(toggle).to_have_attribute('aria-pressed', 'false')
    assert toggle.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
    toggle.focus()
    page.keyboard.press('Space')
    expect(toggle).to_have_attribute('aria-pressed', 'true')
    assert_bars(activity, [(8, 12), (3, 12)])
    expect(activity.get_by_text('Your turn: 2/3 + 1/4', exact=True)).to_be_visible()
    assert '11/12' not in activity.inner_text()
    activity.screenshot(path=shots_dir / 'foundations-matching-partitions-390.png')
    toggle.tap()
    expect(toggle).to_have_attribute('aria-pressed', 'false')
    assert_bars(activity, [(2, 3), (1, 4)])
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)
