"""Exercise Tutor scenario controls with the real transcript and renderer, offline."""
import json

from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot, calls


def turn(seq, data, *, allowed=True, finish='stop'):
    metadata = {'learningHubRequestedScenario': data['mode']} if allowed else {}
    return [
        {'role': 'user', 'seq': seq, 'content': 'Show this in the conversation.', 'meta': metadata},
        {'role': 'assistant', 'seq': seq + 1, 'content': f'Here is the setup.\n\n```lh-scenario\n{json.dumps(data)}\n```',
         'meta': {'turn_stats': {'stop_reason': finish}}},
    ]


def test_touch_switches_a_fixed_case_without_changing_other_turns_or_sending(harness, tmp_path):
    data = {'mode': 'compare', 'title': 'Airflow', 'states': [
        {'label': 'Vent fully open', 'text': 'Buoyant air can escape.'},
        {'label': 'Vent fully closed', 'text': 'The vent blocks that route.'},
    ]}
    rows = turn(1, data) + turn(3, data, allowed=False) + turn(5, data)
    def mobile(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(mobile, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    cards = page.locator('[data-part="scenario"]')
    expect(cards).to_have_count(2)
    first, second = cards.nth(0), cards.nth(1)
    open_state, closed_state = 'Buoyant air can escape.', 'The vent blocks that route.'
    expect(first.get_by_text(open_state)).to_be_visible()
    expect(first.get_by_text(closed_state)).to_be_hidden()
    target = first.get_by_text('Vent fully closed', exact=True)
    assert target.bounding_box()['height'] >= 44
    target.tap()
    expect(first.get_by_text(open_state)).to_be_hidden()
    expect(first.get_by_text(closed_state)).to_be_visible()
    expect(second.get_by_text(open_state)).to_be_visible()
    expect(second.get_by_text(closed_state)).to_be_hidden()
    assert first.locator('details').first.get_attribute('name') != second.locator('details').first.get_attribute('name')
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/render', '/resume'))]
    assert_clean(ctx)


def test_reveal_remains_hidden_from_find_until_open_and_never_shows_for_incomplete_turn(harness, tmp_path):
    data = {'mode': 'reveal', 'title': 'Spoon handles', 'prompt': 'Which handle warms sooner?',
            'text': 'Heat transfers faster through the metal handle.'}
    rows = turn(1, data) + turn(3, data, finish='length')
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    cards = page.locator('[data-part="scenario"]')
    expect(cards).to_have_count(1)
    expect(cards.get_by_text(data['prompt'])).to_be_visible()
    expect(page.get_by_text(data['text'], exact=True)).to_have_count(1)
    expect(cards.get_by_text(data['text'])).to_be_hidden()
    page.get_by_role('button', name='Find in conversation').click()
    page.get_by_role('searchbox', name='Find in conversation').fill('through the metal')
    expect(page.locator('.lh-lesson-find-status')).to_have_text('No matches')
    page.get_by_role('button', name='Close conversation find').click()
    reveal = cards.locator('summary')
    reveal.focus()
    reveal.press('Enter')
    expect(cards.get_by_text(data['text'])).to_be_visible()
    reveal.press('Space')
    expect(cards.get_by_text(data['text'])).to_be_hidden()
    assert_clean(ctx)


def test_keyboard_opens_new_case_then_reveals_its_hidden_result(harness, tmp_path):
    data = {"mode": "compare", "title": "Scale transposition", "states": [
        {"label": "D major", "text": "Start at D with F♯ and C♯."},
        {"label": "G major", "text": "Predict which sharp remains.", "answer": "F♯ remains, and C is natural."},
    ]}
    ctx, page = boot(harness, tmp_path, {"initialRows": turn(1, data)}, viewport=(320, 720))
    card = page.locator('[data-part="scenario"]')
    card.get_by_text("G major", exact=True).press("Enter")
    expect(card.get_by_text("Predict which sharp remains.")).to_be_visible()
    answer = card.get_by_text("F♯ remains, and C is natural.")
    expect(answer).to_be_hidden()
    reveal = card.get_by_text("Reveal answer", exact=True)
    reveal.press("Enter")
    expect(answer).to_be_visible()
    reveal.press("Space")
    expect(answer).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert_clean(ctx)
