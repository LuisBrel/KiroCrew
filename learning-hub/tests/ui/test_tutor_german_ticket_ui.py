"""The signed activity alone owns the ticket question in the Tutor projection."""

import pytest
from playwright.sync_api import expect

from backend.tutor_german_ticket import select
from test_chat_tutor import SLOT1, assert_clean, boot, calls


EXACT = ('Deutsch A1. Übe mit mir am Fahrkartenschalter. Zeig zwei Schaltflächen, „einfach“ und „hin und zurück“. '
         'Egal welche ich wähle, stell danach genau eine kurze Frage auf Deutsch nach meinem Ziel. Schreib die Antwort '
         'des Lernenden nicht vor. Falls hier kein interaktives Fenster möglich ist, gib mir eine eigenständige '
         'HTML-Datei oder einen HTML-Block, den ich lokal öffnen kann.')
ASK = 'Wohin möchten Sie fahren?'
WRAPPER = f'{ASK} {ASK} Unrelated translation and an invented destination.'


def user(question, seq, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubGermanTicket': select('german', question, 'default', 'default'), **meta}}


def reply(text, seq, role='assistant', **meta):
    return {'role': role, 'seq': seq, 'content': text, 'meta': {'turn_stats': {'stop_reason': 'stop'}, **meta}}


@pytest.mark.parametrize(('fare', 'operation'), [('einfach', 'keyboard'), ('hin und zurück', 'touch')])
def test_fare_choice_precedes_exactly_one_question_and_persists_through_transcript_poll(harness, tmp_path, shots_dir, fare, operation):
    def touch(**options):
        return harness(has_touch=True, **options)

    rows = [reply('Frühere Antwort.', 1), user(EXACT, 2), reply(WRAPPER, 3, 'streaming')]
    ctx, page = boot(touch, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Am Fahrkartenschalter')
    expect(activity).to_be_visible()
    log = page.locator('#lh-panel-tutor .lh-log')
    expect(log).not_to_contain_text(ASK)
    expect(log).not_to_contain_text('Unrelated translation')
    expect(activity.get_by_role('status')).to_be_empty()
    choice = activity.get_by_role('button', name=fare, exact=True)
    other_label = 'einfach' if fare == 'hin und zurück' else 'hin und zurück'
    other = activity.get_by_role('button', name=other_label, exact=True)
    for control in (choice, other):
        expect(control).to_have_attribute('aria-pressed', 'false')
        assert control.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
    activity.screenshot(path=shots_dir/f'german-ticket-initial-{operation}-390.png')
    if operation == 'keyboard':
        choice.focus()
        page.keyboard.press('Enter')
        expect(choice).to_be_focused()
    else:
        choice.tap()
    expect(choice).to_have_attribute('aria-pressed', 'true')
    expect(other).to_have_attribute('aria-pressed', 'false')
    expect(log.get_by_text(ASK, exact=True)).to_have_count(1)
    activity.screenshot(path=shots_dir/f'german-ticket-selected-{operation}-390.png')

    new_rows = [rows[0], rows[1], reply(WRAPPER, 3), user('Mein Ziel ist Graz. Korrigiere meinen nächsten Satz.', 4),
                reply('Zu deiner Ortsangabe: Ich gehe zur Haltestelle.', 5)]
    raw = page.evaluate('''async ({slot, rows}) => {
      const session = window.__lhHandle.ctx.chatSession('math-analysis');
      session.state().inline = [{anchor: 's-3', artifact: {id: 'extra', title: 'Unrelated artifact'}}];
      window.__g4.S.slots[slot].messages = rows;
      await session.poll();
      return session.state().rows.find(row => row.seq === 3)?.content;
    }''', {'slot': SLOT1, 'rows': new_rows})
    assert raw == WRAPPER
    expect(choice).to_have_attribute('aria-pressed', 'true')
    expect(log.get_by_text(ASK, exact=True)).to_have_count(1)
    expect(log).not_to_contain_text('Unrelated translation')
    expect(log).not_to_contain_text('Unrelated artifact')
    expect(log).to_contain_text('Zu deiner Ortsangabe: Ich gehe zur Haltestelle.')
    other.tap()
    expect(other).to_have_attribute('aria-pressed', 'true')
    expect(choice).to_have_attribute('aria-pressed', 'false')
    expect(log.get_by_text(ASK, exact=True)).to_have_count(1)
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_unsigned_stale_assistant_and_plain_text_cases_keep_raw_reply_projection(harness, tmp_path):
    proof = select('german', EXACT, 'default', 'default')
    rows = [user(EXACT, 1, learningHubGermanTicket=None), reply('Gewöhnlicher Text 1.', 2, learningHubGermanTicket=proof),
            user(EXACT + ' Nur Text.', 3, learningHubGermanTicket=proof), reply('Gewöhnlicher Text 2.', 4),
            user('Ein gewöhnliches Gespräch am Bahnhof.', 5, learningHubGermanTicket=proof), reply('Gewöhnlicher Text 3.', 6)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    expect(page.get_by_role('region', name='Am Fahrkartenschalter')).to_have_count(0)
    for index in range(1, 4):
        expect(page.get_by_text(f'Gewöhnlicher Text {index}.', exact=True)).to_be_visible()
    assert_clean(ctx)
