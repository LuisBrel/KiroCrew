"""The real Tutor presents its first lesson before providers respond at phone width."""

from playwright.sync_api import expect

from backend.tutor_first_lesson import KEY, select
from test_chat_tutor import SLOT1, assert_clean, boot
from test_tutor_first_lesson import OPENERS, FOLLOWUPS


COURSE = 'math-analysis'
QUESTION = OPENERS[COURSE]
CHATTER = 'Provider chatter about a different guide section and a surprise answer of seven.'


def test_one_native_starter_at_phone_width_keeps_raw_response_and_normal_followup(harness, tmp_path, shots_dir):
    proof = select(COURSE, QUESTION, 'auto', (), {})
    row = {'role': 'user', 'seq': 1, 'content': QUESTION, 'meta': {KEY: proof}}
    streaming = {'role': 'streaming', 'seq': 2, 'content': CHATTER}
    ctx, page = boot(harness, tmp_path, {'initialRows': [row, streaming]}, viewport=(390, 844), wait_for_reply=False)
    log = page.get_by_role('log')
    lesson = log.get_by_role('region', name='Put two groups together')
    expect(lesson).to_be_in_viewport(ratio=0.95)
    expect(lesson.get_by_role('img')).to_have_accessible_name('3 buttons and 2 buttons make 5 buttons.')
    expect(lesson.locator('.lh-first-lesson-buttons span')).to_have_count(5)
    expect(lesson.get_by_text('Count both groups. There are five buttons altogether.', exact=True)).to_be_visible()
    expect(lesson.get_by_text('Put three buttons next to four more. How many are there altogether?', exact=True)).to_be_visible()
    expect(lesson.get_by_role('button')).to_have_count(0)
    assert lesson.inner_text().count('?') == 1 and 'seven' not in lesson.inner_text()
    expect(log).not_to_contain_text(CHATTER)
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    lesson.screenshot(path=shots_dir / 'first-lesson-math-390.png')

    next_rows = [
        row, {**streaming, 'role': 'assistant', 'meta': {'turn_stats': {'stop_reason': 'stop'}}},
        {'role': 'user', 'seq': 3, 'content': FOLLOWUPS[COURSE], 'meta': {KEY: proof}},
        {'role': 'assistant', 'seq': 4, 'content': 'Start with eight buttons and take three away. Five are left.'},
    ]
    raw_reply = page.evaluate('''async ({slot, rows}) => {
      const session = window.__lhHandle.ctx.chatSession('math-analysis');
      window.__g4.S.slots[slot].messages = rows;
      session.state().inline = [{anchor: 's-2', artifact: {id: 'extra', title: 'Unrelated artifact'}}];
      await session.poll();
      return session.state().rows.find(row => row.seq === 2)?.content;
    }''', {'slot': SLOT1, 'rows': next_rows})
    assert raw_reply == CHATTER
    expect(lesson).to_have_count(1)
    expect(log).not_to_contain_text(CHATTER)
    expect(log).not_to_contain_text('Unrelated artifact')
    expect(log).to_contain_text('Start with eight buttons and take three away. Five are left.')
    assert_clean(ctx)
