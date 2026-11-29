"""Tutor Find and saved decisions through the real UI with a paginated host fixture."""
import re

import pytest
from playwright.sync_api import expect

import test_h1_composer as h1


def transcript():
    return [
        {'seq': 1, 'role': 'assistant', 'content': 'Render only marker [STEERING hidden-key]'},
        *[{'seq': i, 'role': 'user', 'content': f'Previous message {i}'} for i in range(2, 405)],
        {'seq': 405, 'role': 'assistant', 'content': 'Shared phrase in the current page.'},
    ]


def open_find(page):
    page.get_by_role('button', name='Find in conversation').click()
    panel = page.get_by_role('search', name='Find in this conversation')
    return panel, panel.get_by_role('searchbox')


def match(page):
    return page.evaluate("""() => {
      const range = [...CSS.highlights.get('lh-lesson-find-current')][0];
      return [range.startContainer.parentElement.closest('li').dataset.key, range.toString()];
    }""")


def test_find_uses_host_cursors_and_preserves_current_match_when_earlier_rows_arrive(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {
        'transcript': transcript(), 'olderDelay': 160,
        'rendered': {'Render only marker': '<p>Older <em>shared phrase</em> found here.</p><p hidden>hidden-key</p>'},
    })
    box = page.locator(h1.BOX)
    box.focus()
    page.keyboard.press('Control+f')
    panel = page.get_by_role('search', name='Find in this conversation')
    field = panel.get_by_role('searchbox')
    field.fill('shared phrase')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('2 of 2')
    assert match(page) == ['s-405', 'Shared phrase']
    assert [row['path'].split('before=')[1] for row in h1.calls(page, 'GET', r'&before=')] == ['205', '5']
    field.press('Enter')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('1 of 2')
    assert match(page) == ['s-1', 'shared phrase']
    field.fill('hidden-key')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('No matches')
    field.press('Escape')
    expect(panel).to_be_hidden()
    expect(box).to_be_focused()
    expect(page.get_by_role('searchbox', name='Search this course')).to_have_value('')
    assert h1.calls(page, 'GET', r'/search-guide\?') == []
    assert not h.app_errors()


def test_find_reports_stalled_cursor_and_retries_in_read_only_chat(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'transcript': transcript(), 'olderFault': 'stalled', 'readOnly': True})
    panel, field = open_find(page)
    field.fill('Previous message 2')
    expect(panel.locator('.lh-find-coverage')).to_contain_text('Partial coverage')
    assert len(h1.calls(page, 'GET', r'&before=')) == 1
    page.evaluate("window.__h1.S.olderFault = ''")
    panel.get_by_role('button', name='Retry').click()
    expect(panel.locator('.lh-find-coverage')).to_be_hidden()
    expect(panel.locator('.lh-lesson-find-status')).to_have_text(re.compile(r'\d+ of \d+'))
    assert page.locator(h1.BOX).get_attribute('readonly') is not None
    assert not h.app_errors()


def test_empty_conversation_find_reports_complete_coverage(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'transcript': []}, wait_reply=False)
    expect(page.locator(h1.P + ' .lh-log')).to_contain_text('No messages yet')
    panel, field = open_find(page)
    field.fill('anything')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('No matches')
    expect(panel.locator('.lh-find-coverage')).to_be_hidden()
    expect(panel.get_by_role('button', name='Next match')).to_be_disabled()
    assert h1.calls(page, 'GET', r'&before=') == []
    assert not h.app_errors()


def test_find_reveals_first_match_in_focused_phone_conversation(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, viewport=(390, 844), color_scheme='dark')
    page.get_by_role('button', name='Study full screen').click()
    panel, field = open_find(page)
    field.fill('ratio test')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('1 of 2')
    assert page.evaluate("""() => {
      const active = [...CSS.highlights.get('lh-lesson-find-current')][0].getBoundingClientRect();
      const bar = document.querySelector('[role="search"][aria-label="Find in this conversation"]').getBoundingClientRect();
      return active.top >= bar.bottom && active.bottom <= innerHeight;
    }""")
    field.press('Escape')
    expect(page.get_by_role('button', name='Find in conversation')).to_be_focused()
    assert not h.app_errors()


def test_streaming_rerender_preserves_range_by_message_and_position(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'transcript': [
        {'seq': 1, 'role': 'user', 'content': 'Streaming practice'},
        {'seq': 2, 'role': 'streaming', 'content': 'First token and second token.'},
    ]})
    panel, field = open_find(page)
    field.fill('token')
    field.press('Enter')
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('2 of 2')
    initial = match(page)
    page.evaluate("""async slot => {
      const row = window.__h1.S.slots[slot].messages.at(-1);
      row.content += ' A third token appears.';
      row.seq += 1;
      await window.__lhHandle.ctx.chatSession('math-analysis').poll();
    }""", h1.SLOT1)
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('2 of 3')
    assert match(page) == ['s-3', 'token'] and initial == ['s-2', 'token']
    page.evaluate("""async slot => {
      const row = window.__h1.S.slots[slot].messages.at(-1);
      row.role = 'assistant'; row.meta = {mid: 'assistant-final'}; row.content += ' Fourth token.';
      await window.__lhHandle.ctx.chatSession('math-analysis').poll();
    }""", h1.SLOT1)
    expect(panel.locator('.lh-lesson-find-status')).to_have_text('2 of 4')
    assert match(page) == ['m-assistant-final', 'token']
    expect(field).to_be_focused()
    assert not h.app_errors()


def test_switching_conversations_aborts_outstanding_history_request(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'transcript': transcript(), 'olderDelay': 450})
    panel, field = open_find(page)
    field.fill('Previous message 2')
    expect(panel.locator('.lh-find-coverage')).to_contain_text('Searching earlier messages')
    page.locator('.lh-history-open:not([disabled])').click()
    expect(panel).to_be_hidden()
    expect(page.locator(h1.P + ' .lh-log')).to_contain_text('An older answer about sequences.')
    page.wait_for_function('window.__h1.S.olderAborted === true')
    assert len(h1.calls(page, 'GET', r'&before=')) == 1
    assert not h.app_errors()


def test_auto_and_pinned_mode_survive_replay_and_reload(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'renderMetadata': {
        'mode_suggestion': {'action': 'apply', 'mode': 'coach', 'reason': 'Old synthetic reply'},
        'actions': [
            {'kind': 'switch_mode', 'label': 'Switch to Coach', 'params': {'mode': 'coach'}},
            {'kind': 'open_worksheet', 'label': 'Historical worksheet', 'params': {'language': 'python'}},
        ],
    }})
    mode = page.locator(h1.P + ' [data-part="mode"]')
    expect(mode).to_have_attribute('data-value', 'auto')
    expect(page.get_by_role('button', name='Switch to Coach')).to_have_count(0)
    expect(page.get_by_role('button', name='Historical worksheet')).to_have_count(0)
    assert h1.calls(page, 'POST', r'/tutor/math-analysis/mode$') == []
    mode.click()
    page.locator(h1.P + ' [data-part="mode-list"] [data-value="debate"]').click()
    expect(mode).to_have_attribute('data-value', 'debate')
    page.reload()
    expect(mode).to_have_attribute('data-value', 'debate')
    mode.click()
    page.locator(h1.P + ' [data-part="mode-list"] [data-value="auto"]').click()
    expect(mode).to_have_attribute('data-value', 'auto')
    page.locator(h1.BOX).fill('What is a limit?')
    page.locator(h1.SEND).click()
    expect(page.locator('[data-part="tutor-approach"]')).to_contain_text('Direct explanation')
    expect(page.get_by_role('region', name='Tutor mode invitation')).to_have_count(0)
    expect(mode).to_have_attribute('data-value', 'auto')
    assert h1.calls(page, 'POST', r'/send$')[-1]['body'] == {'slot_key': h1.SLOT1, 'message': 'What is a limit?'}
    assert not h.app_errors()


@pytest.mark.parametrize('choose', ['Keep using Coach for this chat', 'Stay in Auto'])
def test_grounded_auto_invitation_does_not_replay_and_can_pin_or_dismiss(harness, tmp_path, choose):
    h, page = h1.boot(harness, tmp_path, {
        'approach': 'coach', 'trigger': 'acute_struggle',
        'modeInvitation': {'objective': 'Convergence tests', 'reason': 'You asked for help with the step that stalled.'},
    })
    invite = page.get_by_role('region', name='Tutor mode invitation')
    mode = page.locator(h1.P + ' [data-part="mode"]')
    expect(invite).to_have_count(0)
    page.locator(h1.BOX).fill('I am stuck on convergence.')
    page.locator(h1.SEND).click()
    expect(invite).to_contain_text('Convergence tests')
    expect(invite).to_contain_text('You asked for help with the step that stalled.')
    expect(mode).to_have_attribute('data-value', 'auto')
    invite.get_by_role('button', name=choose).click()
    expect(invite).to_be_hidden()
    pin = choose.startswith('Keep')
    expect(mode).to_have_attribute('data-value', 'coach' if pin else 'auto')
    assert len(h1.calls(page, 'POST', r'/mode$')) == int(pin)
    page.reload()
    expect(mode).to_have_attribute('data-value', 'coach' if pin else 'auto')
    expect(invite).to_have_count(0)
    page.locator(h1.BOX).fill('I am still stuck on this objective.')
    page.locator(h1.SEND).click()
    expect(page.locator(h1.STOP)).to_be_visible()
    expect(page.locator(h1.STOP)).to_be_hidden()
    expect(invite).to_have_count(0)
    assert not h.app_errors()


def worksheet_suggestion():
    return {
        'id': 'sg-test-worksheet',
        'activity': 'Worksheet',
        'objective': 'Convergence tests',
        'reason': 'You asked to compare a prediction and a result.',
        'success_criterion': 'Explain why the result matches your prediction.',
        'action': {'kind': 'open_worksheet', 'label': 'Open worksheet', 'params': {'language': 'python', 'section_id': 'sec-1-3'}},
    }


def test_activity_opens_only_after_acceptance_and_records_execution_without_completion(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'suggestion': worksheet_suggestion()})
    page.locator(h1.BOX).fill('Open a worksheet.')
    page.locator(h1.SEND).click()
    card = page.get_by_role('region', name='Suggested activity')
    expect(card).to_contain_text('Convergence tests')
    expect(card).to_contain_text('Explain why the result matches your prediction.')
    expect(page.get_by_role('dialog', name='Practice worksheet')).to_have_count(0)
    card.get_by_role('button', name='Start activity').click()
    expect(page.get_by_role('dialog', name='Practice worksheet')).to_be_visible()
    expect(card).to_be_hidden()
    assert [(c['body']['decision'], c['body']['attempt']) for c in h1.calls(page, 'POST', r'/suggestion$')] == [
        ('accepted', 0), ('executed', 1),
    ]
    assert not h.app_errors()


def test_declining_activity_keeps_focus_in_chat(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'suggestion': worksheet_suggestion()})
    box = page.locator(h1.BOX)
    box.fill('Open a worksheet.')
    page.locator(h1.SEND).click()
    card = page.get_by_role('region', name='Suggested activity')
    card.get_by_role('button', name='Stay in chat').click()
    expect(card).to_be_hidden()
    expect(box).to_be_focused()
    expect(page.get_by_role('dialog', name='Practice worksheet')).to_have_count(0)
    assert [c['body']['decision'] for c in h1.calls(page, 'POST', r'/suggestion$')] == ['declined']
    assert not h.app_errors()


def test_handoff_retries_receipt_without_reopening_activity(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'suggestion': worksheet_suggestion(), 'failReceipt': True})
    page.locator(h1.BOX).fill('Open a worksheet.')
    page.locator(h1.SEND).click()
    card = page.get_by_role('region', name='Suggested activity')
    card.get_by_role('button', name='Start activity').click()
    worksheet = page.get_by_role('dialog', name='Practice worksheet')
    expect(worksheet).to_be_visible()
    page.keyboard.press('Escape')
    card.get_by_role('button', name='Retry saving').click()
    expect(worksheet).to_have_count(0)
    expect(card).to_be_hidden()
    assert [(c['body']['decision'], c['body']['attempt']) for c in h1.calls(page, 'POST', r'/suggestion$')] == [
        ('accepted', 0), ('executed', 1), ('executed', 1),
    ]
    assert not h.app_errors()


def test_stale_handoff_retry_cannot_open_a_new_attempt(harness, tmp_path):
    suggestion = worksheet_suggestion()
    suggestion['action']['params']['section_id'] = 'missing-section'
    h, page = h1.boot(harness, tmp_path, {'suggestion': suggestion})
    page.locator(h1.BOX).fill('Open a worksheet.')
    page.locator(h1.SEND).click()
    card = page.get_by_role('region', name='Suggested activity')
    card.get_by_role('button', name='Start activity').click()
    expect(card).to_contain_text('The activity could not open')
    page.evaluate("""() => {
      const offer = window.__h1.S.suggestion;
      offer.attempt = 2;
      offer.state = 'accepted';
      offer.action.params.section_id = 'sec-1-3';
    }""")
    card.get_by_role('button', name='Try again').click()
    expect(card).to_contain_text('This activity was already accepted')
    expect(page.get_by_role('dialog', name='Practice worksheet')).to_have_count(0)
    assert [(c['body']['decision'], c['body']['attempt']) for c in h1.calls(page, 'POST', r'/suggestion$')] == [
        ('accepted', 0), ('failed', 1), ('accepted', 1),
    ]
    assert not h.app_errors()


def test_evidence_names_execution_and_reports_unknown_values(harness, tmp_path):
    h, page = h1.boot(harness, tmp_path, {'carryContext': False, 'coaching': {
        'evidence_state': {'history': 'session-only'},
        'metrics': {'evidence': {'window_days': 30, 'graded_checks': {'correct': 0, 'attempts': 0},
                                 'worksheet_execution': {'succeeded': 1, 'runs': 1}}},
    }})
    page.get_by_role('button', name='Tutor settings').click()
    page.get_by_role('button', name='Study evidence').click()
    report = page.get_by_role('dialog', name='Study evidence')
    expect(report).to_contain_text('Past 30 days in this conversation')
    expect(report.locator('dt:has-text("Worksheet runs") + dd')).to_have_text('1 of 1')
    expect(report.locator('dt:text-is("Quick checks correct") + dd')).to_have_text('0 of 0')
    expect(report.locator('dt:has-text("Flashcards due now") + dd')).to_have_text('Unavailable')
    assert 'session_id=session-1' in h1.calls(page, 'GET', r'/coaching-state\?')[-1]['path']
    assert not h.app_errors()


def test_fresh_voice_prompt_excludes_progress_and_preserves_the_course_language(run_node):
    result = run_node("""
      import {buildGeminiLivePrompt, voiceOutcomeText} from './ui/app/voice-prompt.mjs';
      const state = {
        outline: {units: [{id:'u1', number:'1', title:'Unit 1', sections:[{id:'s1', title:'Current objective', done:true}]}]},
        route: {unit:'u1', section:'s1'},
        detail: {progress: {next_action:'HISTORICAL_CHECKPOINT'}},
        liveData: {
          recommended:[{title:'HISTORICAL_WEAKNESS'}],
          unresolved_doubts:[{question:'HISTORICAL_DOUBT'}]
        },
        german: {recorded: {last_7_days_minutes: 777}},
        includeHistory: false,
      };
      console.log(JSON.stringify({
        spanish: buildGeminiLivePrompt({...state, course:{id:'spanish', title:'Spanish'},
          activity:{id:'sg-0123456789abcdef01234567', attempt:2}}),
        german: buildGeminiLivePrompt({...state, course:{id:'german-c1', title:'German C1'}}),
        unknown: voiceOutcomeText({outcome_status:'unknown', scored_responses:0}),
        provisional: voiceOutcomeText({outcome_status:'provisional', scored_responses:0}),
        scored: voiceOutcomeText({outcome_status:'scored', scored_responses:2}),
      }));
    """)
    for language in ('spanish', 'german'):
        prompt = result[language]
        assert 'Current objective' in prompt and 'HISTORICAL_' not in prompt
        assert '777' not in prompt and 'reading progress' not in prompt
        assert '"modality":"spoken"' in prompt
    assert 'Use natural spoken Spanish' in result['spanish']
    assert 'target C1' in result['german'] and 'spoken mediation' in result['german']
    assert 'unknown' in result['unknown'] and 'provisional' in result['provisional']
    assert result['spanish'].startswith('Learning Hub activity reference: sg-0123456789abcdef01234567/2')
    assert result['scored'] == 'The imported report lists 2 scored spoken responses. Audio verification is unavailable.'
