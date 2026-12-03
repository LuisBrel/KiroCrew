"""Operate the exact partial sums chart from a restored Tutor transcript."""
from fractions import Fraction

import pytest
from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot, calls
from test_tutor_telescoping import QUESTION, SERIES


@pytest.mark.parametrize('width', [390, 1440])
def test_telescoping_chart_separates_finite_sums_from_limit(harness, tmp_path, shots_dir, width):
    def device(**options):
        return harness(has_touch=width == 390, **options)

    rows = [
        {'role': 'user', 'seq': 1, 'content': QUESTION, 'meta': {'learningHubTelescoping': SERIES}},
        {'role': 'assistant', 'seq': 2, 'content': 'The exact partial sum is $S_n=n/(n+1)$.',
         'meta': {'turn_stats': {'stop_reason': 'stop'}}},
    ]
    ctx, page = boot(device, tmp_path, {'initialRows': rows}, viewport=(width, 844))
    card = page.get_by_role('region', name='Telescoping series partial sums', exact=True)
    chart = card.get_by_role('img', name='Telescoping series partial sums', exact=True)
    expect(chart).to_have_accessible_description(
        'The partial sums rise toward 1 and stay below it for every finite number of terms.')
    expect(chart.get_by_text('Limit 1', exact=True)).to_be_visible()
    expect(chart.get_by_text('Number of terms n', exact=True)).to_be_visible()
    expect(card.get_by_role('status')).to_have_text('n = 1. Partial sum 1/2 ≈ 0.500000. Limit 1.')
    card.screenshot(path=shots_dir / f'telescoping-{width}-before.png')
    for n in (20, 100):
        expected = sum((Fraction(1, k * (k + 1)) for k in range(1, n + 1)), Fraction())
        readout = f'n = {n}. Partial sum {expected} ≈ {float(expected):.6f}. Limit 1.'
        point = chart.locator(f'circle[data-index="{n}"]')
        expect(point.locator('title')).to_have_text(readout)
        if width == 1440:
            point.hover()
            expect(card.get_by_role('status')).to_have_text(readout)
        control = card.get_by_role('button', name=f'Read partial sum for n = {n}', exact=True)
        if width == 390:
            control.tap()
        else:
            control.focus()
            control.press('Enter')
            expect(control).to_be_focused()
        expect(control).to_have_attribute('aria-pressed', 'true')
        expect(card.get_by_role('status')).to_have_text(readout)
        card.screenshot(path=shots_dir / f'telescoping-{width}-n{n}.png')
    assert card.evaluate('node => node.scrollWidth <= node.clientWidth + 1')
    assert not calls(page, 'POST', r'/send$')
    assert_clean(ctx)
