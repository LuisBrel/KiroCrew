"""Replay signed learner cards through real app rendering, history and local feedback."""
from copy import deepcopy

from playwright.sync_api import expect

from backend.tutor_chronology import select
from test_chat_tutor import assert_clean, boot, calls


QUESTION = ('Help me sort these three cards chronologically from earliest to latest.\n'
            '2019-10-12: The first council minutes note records a late delivery.\n'
            '2019-10-03: A warehouse log reports the shelves still empty.\n'
            '2019-10-16: A courier note says a parcel was signed for.\n'
            'Let me move the cards and check my order. Keep their reliability open.')
CARD_META = select('interdisciplinary-knowledge', QUESTION)
GOOD = {'role': 'assistant', 'content': 'Arrange the cards, then check your order.', 'meta': {'stop_reason': 'stop'}}


def user_with(meta, seq=1):
    return {'role': 'user', 'seq': seq, 'content': QUESTION, 'meta': {'learningHubChronology': meta}}


def test_touch_and_keyboard_move_exact_cards_and_check_without_a_write(harness, tmp_path):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [user_with(CARD_META), {**GOOD, 'seq': 2}]}, viewport=(390, 844))
    exercise = page.get_by_role('region', name='Order the dated cards')
    expect(exercise).to_be_visible()
    status = exercise.get_by_role('status')
    assert status.get_attribute('aria-live') == 'polite'
    check = exercise.get_by_role('button', name='Check order')
    check.tap()
    expect(status).to_have_text('The order needs another try. Move the cards and check again.')
    assert exercise.locator('li > p').all_text_contents() == [item['text'] for item in CARD_META['cards']]
    up = exercise.get_by_role('button', name='Move 2019-10-03 up')
    assert up.bounding_box()['height'] >= 44
    up.focus()
    up.press('Enter')
    expect(up).to_be_focused()
    expect(up).to_have_attribute('aria-disabled', 'true')
    expect(status).to_have_text('2019-10-03 moved to position 1 of 3.')
    expect(exercise.locator('li').first).to_have_attribute('data-date', '2019-10-03')
    check.tap()
    expect(status).to_have_text('Correct chronological order.')
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_raw_history_and_bad_metadata_cannot_mount_a_card(harness, tmp_path):
    invalid = deepcopy(CARD_META)
    invalid['cards'][0]['text'] += ' Fabricated wording.'
    impossible_date = deepcopy(CARD_META)
    impossible_date['cards'][0] = {'date': '2019-02-30', 'text': CARD_META['cards'][0]['text'].replace('2019-10-12', '2019-02-30')}
    ambiguous_text = QUESTION.replace('2019-10-12', '2019-02-30')
    raw = '```lh-chronology\n{"text":"invented 1848 document"}\n```'
    rows = [
        {'role': 'user', 'seq': 1, 'content': QUESTION},
        {**GOOD, 'seq': 2, 'content': raw, 'meta': {**GOOD['meta'], 'learningHubChronology': CARD_META}},
        user_with(invalid, 3), {**GOOD, 'seq': 4},
        {**user_with(impossible_date, 5), 'content': ambiguous_text}, {**GOOD, 'seq': 6},
        user_with(CARD_META, 7), {**GOOD, 'seq': 8, 'meta': {'stop_reason': 'length'}},
    ]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    expect(page.get_by_text('invented 1848 document', exact=False)).to_be_visible()
    expect(page.locator('[data-part="chronology"]')).to_have_count(0)
    assert_clean(ctx)
