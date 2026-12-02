"""Operate native distributions through the real reply renderer and saved Tutor rows."""
from fractions import Fraction
from math import comb

import pytest
from playwright.sync_api import expect

from backend.tutor_distributions import select
from test_chat_tutor import CHAT_FIXTURE, HASH, assert_clean, boot, calls
from test_tutor_distributions import BINOMIAL, BINOMIAL_JOURNEY, CONVERGENCE_PRACTICE, GEOMETRIC, MEAN_PRACTICE, SERIES_JOURNEY


STATS_FIXTURE = CHAT_FIXTURE.replace('math-analysis', 'statistics').replace('sec-1-3', 's-2-3').replace(
    'const routes = [', '''const routes = [
    {method: 'GET', pattern: new RegExp(`^${API}/courses$`),
      handle: () => ({courses: [{id: 'statistics', title: 'Statistics', status: 'learning'}]})},
    {method: 'GET', pattern: new RegExp(`^${API}/courses/statistics/outline$`),
      handle: () => ({course_id: 'statistics', units: [{id: 'u2', title: 'Discrete distributions',
        sections: [{id: 's-2-3', title: 'Binomial distribution'}]}]})},''').replace(
    'const detail = () => ({...practice.mathDetail(),', '''const detail = () => ({...practice.mathDetail(),
    course: {id: 'statistics', title: 'Statistics'},''')


def rows(course, questions, answers=None):
    result = []
    for index, question in enumerate(questions):
        spec = select(course, question, 'default', 'default', result)
        content = answers[index] if answers else 'A separate tutor explanation uses these givens.'
        result.extend([
            {'role': 'user', 'seq': 2 * index + 1, 'content': question, 'meta': {'learningHubDistribution': spec}},
            {'role': 'assistant', 'seq': 2 * index + 2, 'content': content, 'meta': {'turn_stats': {'stop_reason': 'stop'}}},
        ])
    return result


def open_course(harness, tmp_path, course, initial_rows, width=390, **cfg):
    def device(**options):
        return harness(has_touch=width == 390, **options)

    stats = course == 'statistics'
    return boot(device, tmp_path, {'initialRows': initial_rows, **cfg},
                hash_='#/statistics/u2/s-2-3/tutor' if stats else HASH,
                viewport=(width, 844 if width == 390 else 1000), chat_fixture=STATS_FIXTURE if stats else CHAT_FIXTURE)


def assert_layout(page, card, width):
    assert page.evaluate('(width) => innerWidth === width && document.documentElement.scrollWidth === width', width)
    assert card.evaluate('node => node.scrollWidth <= node.clientWidth + 1')
    assert card.locator('math').first.evaluate('node => node.namespaceURI') == 'http://www.w3.org/1998/Math/MathML'
    for field in card.locator('input').all():
        assert field.evaluate('node => node.labels?.[0]?.innerText.length > 0 && node.getBoundingClientRect().height >= 44')


def use(button, width):
    if width == 390:
        button.tap()
    else:
        button.focus()
        button.press('Enter')
        expect(button).to_be_focused()


@pytest.mark.parametrize('width', [390, 1440])
def test_geometric_frozen_journey_holds_target_and_compares_signs_and_boundaries(harness, tmp_path, shots_dir, width):
    initial = rows('math-analysis', SERIES_JOURNEY, ['MODEL LEAK. The limits are 16 and 16/3.',
        'A saved reply compares $r=1/2$ and $r=-1/2$.', 'The boundary ratios both diverge.', 'Observe the sign of the second term.'])
    ctx, page = open_course(harness, tmp_path, 'math-analysis', initial, width)
    cards = page.get_by_role('region', name='Geometric series explorer')
    expect(cards).to_have_count(3)
    attempt, compare, bounds = cards.all()
    ratio = attempt.get_by_label('Common ratio r')
    expect(ratio).to_have_value('')
    expect(attempt.get_by_role('table')).to_have_count(0)
    expect(page.get_by_text('MODEL LEAK.', exact=False)).to_have_count(0)
    expect(attempt.get_by_role('button', name='Reveal results')).to_have_count(0)
    attempt.screenshot(path=shots_dir / f'geometric-before-entry-{width}.png')
    ratio.fill('−1/2')
    expect(attempt.get_by_role('row', name='4 −1 5', exact=True)).to_be_visible()
    expect(attempt.get_by_text('Converges to', exact=False)).not_to_be_visible()
    expect(attempt.get_by_text('Both r = 0.5 and r = −0.5 fit the givens.', exact=True)).not_to_be_visible()
    attempt.screenshot(path=shots_dir / f'geometric-preview-negative-{width}.png')
    expect(compare.get_by_role('status')).to_contain_text('Converges to 16/3.')
    expect(compare.get_by_role('table', name='Partial sums for both ratios').get_by_role('row', name='4 15 5')).to_be_visible()
    use(compare.get_by_role('button', name='Use r = 0.5'), width)
    expect(compare.get_by_role('status')).to_contain_text('Converges to 16.')
    compare.screenshot(path=shots_dir / f'geometric-compatible-ratios-{width}.png')
    expect(bounds.get_by_role('status')).to_contain_text('alternate between 8 and 0')
    expect(bounds.get_by_role('table', name='Partial sums for both ratios').get_by_role('row', name='4 0 32')).to_be_visible()
    bounds.screenshot(path=shots_dir / f'geometric-boundary-minus-one-{width}.png')
    use(bounds.get_by_role('button', name='Try r = 1'), width)
    expect(bounds.get_by_role('status')).to_contain_text('Diverges. Each partial sum adds the same nonzero term.')
    expect(bounds.get_by_role('table', name='Terms and partial sums').get_by_role('row', name='4 8 32')).to_be_visible()
    bounds.screenshot(path=shots_dir / f'geometric-boundary-plus-one-{width}.png')
    expect(page.get_by_text('Observe the sign of the second term.')).to_be_visible()
    assert_layout(page, compare, width)
    assert not calls(page, 'POST', r'/send$')
    assert_clean(ctx)


def check_mass(card, n, p):
    table = card.get_by_role('table', name='Probability for each number of successes')
    observed = [float(value.replace('−', '-')) for value in table.locator('td').all_text_contents()]
    expected = [float(comb(n, k) * p ** k * (1 - p) ** (n - k)) for k in range(n + 1)]
    assert observed == pytest.approx(expected, abs=1e-9)
    assert sum(observed) == pytest.approx(1, abs=1e-9)


@pytest.mark.parametrize('width', [390, 1440])
def test_binomial_frozen_journey_holds_doubling_then_operates_both_endpoints(harness, tmp_path, shots_dir, width):
    initial = rows('statistics', BINOMIAL_JOURNEY, ['MODEL LEAK. After doubling variance is 8/3.',
        'A saved reply states both moments double.', 'The boundaries are point masses.'])
    ctx, page = open_course(harness, tmp_path, 'statistics', initial, width)
    cards = page.get_by_role('region', name='Binomial distribution explorer')
    expect(cards).to_have_count(3)
    attempt, doubled, ends = cards.all()
    expect(page.get_by_text('MODEL LEAK.', exact=False)).to_have_count(0)
    expect(attempt.get_by_role('status')).to_have_text('Mean 2. Variance 4/3.')
    reveal = attempt.get_by_role('button', name='Reveal results')
    expect(reveal).to_be_disabled()
    attempt.get_by_text('View probabilities', exact=True).click()
    check_mass(attempt, 6, Fraction(1, 3))
    attempt.get_by_label('Number of trials n').fill('12')
    expect(attempt.get_by_role('status')).to_have_text('Mean 2. Variance 4/3.')
    attempt.screenshot(path=shots_dir / f'binomial-before-doubling-{width}.png')
    attempt.get_by_label('Your prediction').fill('The mean doubles and the variance quadruples.')
    if width == 390:
        reveal.tap()
    else:
        reveal.focus()
        reveal.press('Enter')
        expect(attempt.get_by_role('button', name='Try p = 0')).to_be_focused()
    expect(attempt.get_by_role('status')).to_have_text('Mean 4. Variance 8/3.')
    check_mass(attempt, 12, Fraction(1, 3))
    attempt.screenshot(path=shots_dir / f'binomial-after-doubling-{width}.png')
    expect(doubled.get_by_label('Number of trials n')).to_have_value('12')
    expect(doubled.get_by_label('Success probability p')).to_have_value('1/3')
    expect(doubled.get_by_text('Problem givens · Trials n 6 · Success probability p 1/3', exact=True)).to_be_visible()
    expect(doubled.get_by_role('status')).to_have_text('Mean 4. Variance 8/3.')
    doubled.get_by_label('Success probability p').fill('1/2')
    expect(doubled.get_by_role('status')).to_have_text('Mean 6. Variance 3.')
    ends.get_by_text('View probabilities', exact=True).click()
    expect(ends.get_by_role('status')).to_contain_text('The count is always 0.')
    check_mass(ends, 12, Fraction(0))
    ends.screenshot(path=shots_dir / f'binomial-point-zero-{width}.png')
    use(ends.get_by_role('button', name='Try p = 1'), width)
    expect(ends.get_by_role('status')).to_contain_text('The count is always 12.')
    check_mass(ends, 12, Fraction(1))
    ends.screenshot(path=shots_dir / f'binomial-point-twelve-{width}.png')
    assert_layout(page, ends, width)
    assert not calls(page, 'POST', r'/send$')
    assert_clean(ctx)


def test_saved_regular_and_boundary_cases_accept_only_admissible_parameters(harness, tmp_path):
    questions = [BINOMIAL, 'Use an interactive binomial explorer with mean 12 and variance 12.',
        'Use an interactive binomial explorer for p=0 and the mean is 0.',
        'Use an interactive binomial explorer with mean 12 and variance 0.',
        'Use an interactive binomial explorer with mean 12 and variance 7.']
    ctx, page = open_course(harness, tmp_path, 'statistics', rows('statistics', questions), readOnly=True)
    fits = page.get_by_role('region', name='Binomial distribution explorer')
    expect(fits).to_have_count(5)
    regular, impossible, zero, certain, noninteger = fits.all()
    expect(regular.get_by_role('status')).to_have_text('Mean 12. Variance 9.')
    expect(regular.get_by_label('Number of trials n')).to_have_value('48')
    expect(regular.get_by_label('Success probability p')).to_have_value('0.25')
    expect(impossible.get_by_text('A variance equal to a positive mean', exact=False)).to_be_visible()
    expect(impossible.get_by_label('Number of trials n')).to_have_value('')
    expect(impossible.get_by_role('img')).to_have_count(0)
    expect(zero.get_by_text('The trial count cannot be identified.', exact=False)).to_be_visible()
    expect(zero.get_by_label('Number of trials n')).to_have_value('')
    expect(zero.get_by_role('status')).to_contain_text('The count is always 0.')
    expect(certain.get_by_role('status')).to_contain_text('The count is always 12.')
    expect(noninteger.get_by_text('The required trial count is 28.8.', exact=False)).to_be_visible()
    expect(noninteger.get_by_role('img')).to_have_count(0)
    assert_clean(ctx)


def test_saved_rows_reject_stale_unsigned_or_incomplete_and_keep_older_replies(harness, tmp_path):
    initial = rows('math-analysis', [GEOMETRIC, GEOMETRIC, GEOMETRIC, CONVERGENCE_PRACTICE])
    initial[0]['content'] = GEOMETRIC.replace('third term 1.5', 'third term 3')
    initial[1]['content'] = 'An older reply still renders its $a_n$ formula.'
    initial[3]['meta']['turn_stats']['stop_reason'] = 'length'
    initial[4].pop('meta')
    initial.append({'role': 'system', 'seq': 9, 'meta': {'kind': 'stop_event'}})
    ctx, page = open_course(harness, tmp_path, 'math-analysis', initial)
    expect(page.get_by_role('region', name='Geometric series explorer')).to_have_count(0)
    expect(page.get_by_text('An older reply still renders its', exact=False)).to_be_visible()
    expect(page.get_by_text('The prediction activity stopped.', exact=True)).to_be_visible()
    assert_clean(ctx)


def test_check_only_prediction_acknowledges_answer_without_reveal(harness, tmp_path):
    ctx, page = open_course(harness, tmp_path, 'statistics', rows('statistics', [MEAN_PRACTICE], ['The answer is two.']))
    card = page.get_by_role('region', name='Binomial distribution explorer')
    expect(page.get_by_text('The answer is two.', exact=True)).to_have_count(0)
    expect(card.get_by_role('button', name='Reveal results')).to_have_count(0)
    expect(card.get_by_role('img')).to_have_count(0)
    field = card.get_by_label('Predicted mean')
    field.fill('3')
    check = card.get_by_role('button', name='Check prediction')
    check.focus()
    check.press('Enter')
    expect(card.get_by_role('status')).to_contain_text('Try again')
    field.fill('2')
    check.press('Enter')
    expect(card.get_by_role('status')).to_have_text('Correct.')
    expect(card.get_by_role('img')).to_have_count(0)
    assert_clean(ctx)


def test_geometric_check_and_reveal_are_separate_actions(harness, tmp_path):
    initial = rows('math-analysis', [CONVERGENCE_PRACTICE], ['The answer is already converges.'])
    ctx, page = open_course(harness, tmp_path, 'math-analysis', initial)
    card = page.get_by_role('region', name='Geometric series explorer')
    reveal = card.get_by_role('button', name='Reveal results')
    expect(reveal).to_be_disabled()
    card.get_by_label('Will the series converge?').select_option('yes')
    expect(reveal).to_be_disabled()
    card.get_by_role('button', name='Check prediction').click()
    expect(card.get_by_role('status')).to_have_text('Correct.')
    expect(card.get_by_role('table')).to_have_count(0)
    reveal.click()
    expect(card.get_by_role('status')).to_contain_text('Converges to 2.')
    expect(card.get_by_role('table', name='Terms and partial sums')).to_be_visible()
    assert_clean(ctx)
