from playwright.sync_api import expect

from backend.tutor_sequence_foundations import select
from test_chat_tutor import assert_clean, boot
from test_tutor_sequence_foundations import EXACT


def test_first_limit_explanation_shows_exact_beginner_values_and_keeps_followup_visible(harness, tmp_path, shots_dir):
    rows = [
        {'role': 'user', 'seq': 1, 'content': EXACT, 'meta': {
            'learningHubSequenceFoundations': select('math-analysis', EXACT, 'auto', 'guided', 'foundations'),
        }},
        {'role': 'assistant', 'seq': 2, 'content': 'Untimely formal proof with arbitrary tolerance and cutoff.'},
        {'role': 'user', 'seq': 3, 'content': 'Is four enough for strictly less than one half?'},
        {'role': 'assistant', 'seq': 4, 'content': 'Four gives exactly one half, so five is the first that works.'},
    ]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Getting closer to zero')
    expect(activity).to_be_visible()
    for value, result in [(1, '2'), (2, '1'), (4, '1/2'), (10, '1/5')]:
        expect(activity.get_by_role('row', name=f'{value} {result}', exact=True)).to_be_visible()
    expect(page.get_by_text('Untimely formal proof', exact=False)).to_have_count(0)
    expect(page.get_by_text('Four gives exactly one half', exact=False)).to_be_visible()
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    activity.screenshot(path=shots_dir / 'foundation-limit-table-390.png')
    assert_clean(ctx)
