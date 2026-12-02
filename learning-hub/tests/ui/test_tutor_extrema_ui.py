"""Operate the signed cubic practice at 390 CSS pixels before the provider responds."""
from playwright.sync_api import expect

from backend.tutor_extrema import select
from test_chat_tutor import assert_clean, boot, calls


EXACT = ('Make an interactive candidate table and small plot for f(x) = x³ − 12x. Let me toggle the domain between '
         '[−3, 5/2] and (−3, 5/2], and show the stationary points alongside both endpoint markers. I want to predict the '
         'absolute maximum and minimum on the closed interval. Hide those two answers until I click Reveal. '
         'If a live panel is unavailable, give me one self-contained HTML file or code block I can open locally.')


def user(question, seq, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubExtrema': select('math-analysis', question, 'default', 'default'), **meta}}


def reply(seq, **meta):
    return {'role': 'assistant', 'seq': seq, 'content': 'This was an earlier reply.',
            'meta': {'turn_stats': {'stop_reason': 'stop'}, **meta}}


def test_exact_cubic_toggle_retains_rational_values_and_hides_summary(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [reply(1), user(EXACT, 2)]}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Cubic extrema')
    expect(activity).to_be_visible()
    assert activity.evaluate('node => !node.parentElement.nextElementSibling')
    plot = activity.get_by_role('img')
    expect(plot).to_have_accessible_name('Plot of f(x) = x³ − 12x on [−3, 5/2]. Hollow endpoint markers show excluded values.')
    closed = activity.get_by_role('button', name='Use interval [−3, 5/2]', exact=True)
    open_left = activity.get_by_role('button', name='Use interval (−3, 5/2]', exact=True)
    reveal = activity.get_by_role('button', name='Reveal')
    expect(closed).to_have_attribute('aria-pressed', 'true')
    expect(activity.locator('tbody tr')).to_have_text(['Left endpoint−39Included', 'Stationary point−216Included',
                                                       'Stationary point2−16Included', 'Right endpoint5/2−115/8Included'])
    expect(activity.locator('.lh-extrema-results')).to_be_hidden()
    expect(activity.locator('.lh-extrema-results')).to_be_empty()
    assert open_left.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
    reveal.focus()
    page.keyboard.press('Enter')
    expect(activity.locator('.lh-extrema-results p')).to_have_text(['Absolute maximum = 16 at x = −2.', 'Absolute minimum = −16 at x = 2.'])
    open_left.tap()
    expect(open_left).to_have_attribute('aria-pressed', 'true')
    expect(plot).to_have_accessible_name('Plot of f(x) = x³ − 12x on (−3, 5/2]. Hollow endpoint markers show excluded values.')
    expect(plot.locator('circle[data-candidate=left]')).to_have_class('lh-extrema-marker is-open')
    expect(plot.locator('circle[data-candidate=right]')).to_have_class('lh-extrema-marker')
    expect(activity.locator('tbody tr').first).to_have_text('Left endpoint−39Excluded')
    expect(activity.locator('.lh-extrema-results')).to_be_empty()
    expect(reveal).to_be_in_viewport()
    activity.screenshot(path=shots_dir/'cubic-extrema-open-before-reveal.png')
    reveal.tap()
    expect(activity.locator('.lh-extrema-results p')).to_have_text(['Absolute maximum = 16 at x = −2.', 'Absolute minimum = −16 at x = 2.'])
    expect(activity.locator('.lh-extrema-results')).to_be_in_viewport(ratio=0.99)
    activity.screenshot(path=shots_dir/'cubic-extrema-open-after-reveal.png')
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_ties_open_bounds_and_untrusted_metadata(harness, tmp_path):
    tied = 'Draw cubic extrema for f(x)=x^3 + 3x^2. Switch between [-3, 1] and [-3, 1). Let me click Reveal.'
    nonattained = 'Plot extrema for f(x)=2x³ + 1. Toggle between [-1, 2] and (-1, 2). Hide maxima/minima until Reveal.'
    proof = select('math-analysis', EXACT, 'default', 'default')
    rows = [user(tied, 1), reply(2), user(nonattained, 3), reply(4),
            user(tied, 5, learningHubExtrema=proof), reply(6, learningHubExtrema=proof)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    widgets = page.get_by_role('region', name='Cubic extrema')
    expect(widgets).to_have_count(2)
    ties, limits = widgets.all()
    ties.get_by_role('button', name='Reveal').click()
    expect(ties.locator('.lh-extrema-results p')).to_have_text(['Absolute maximum = 4 at x = −2 and 1.', 'Absolute minimum = 0 at x = −3 and 0.'])
    ties.get_by_role('button', name='Use interval [−3, 1)', exact=True).click()
    ties.get_by_role('button', name='Reveal').click()
    expect(ties.locator('.lh-extrema-results p').first).to_have_text('Absolute maximum = 4 at x = −2.')
    limits.get_by_role('button', name='Use interval (−1, 2)', exact=True).click()
    limits.get_by_role('button', name='Reveal').click()
    expect(limits.locator('.lh-extrema-results p')).to_have_text(['No absolute maximum. Supremum = 17, approached near x = 2.',
                                                               'No absolute minimum. Infimum = −1, approached near x = −1.'])
    assert_clean(ctx)
