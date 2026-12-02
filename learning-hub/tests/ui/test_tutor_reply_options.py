"""Exercise Tutor quick replies through the real Markdown renderer and fixture chat."""
import json

import pytest

from test_chat_tutor import SLOT1, assert_clean, boot, calls, send

ANSWER = '# Arithmetic sequences\n\nThe difference between consecutive terms is constant.'
REPLIES = '#lh-panel-tutor .lh-msg.tutor .lh-bubble[data-render]'
BRANCHES = ['Work a full example side by side', 'Give me practice problems']


@pytest.mark.parametrize('kind', ['bracket-inline', 'bracket-multiline', 'fence'])
def test_options_are_safe_actions_and_preserve_the_host_reply(harness, tmp_path, kind):
    hostile = 'Show <img src=x onerror=window.__optionXss=1>'
    labels = [123, {'label': 'A nested value'}, ' ', 'An injected\nline', 'X' * 97,
              'Give me the answers', BRANCHES[0], BRANCHES[0], hostile, BRANCHES[1]]
    payload = json.dumps(labels)
    if kind == 'bracket-inline':
        block = f'[lh-options] {payload} [/lh-options]'
    elif kind == 'bracket-multiline':
        block = f'[lh-options]\n{json.dumps(labels, indent=2)}\n[/lh-options]'
    else:
        block = f'```lh-options\n{payload}\n```'
    raw = f'{ANSWER}\n\n{block}\n\nKeep this explanation.'
    h, page = boot(harness, tmp_path, {'firstReply': raw})
    reply = page.locator(REPLIES).first
    chips = reply.get_by_role('group', name='Suggested replies').get_by_role('button')
    assert chips.all_text_contents() == [BRANCHES[0], hostile, BRANCHES[1]]
    assert 'Keep this explanation.' in reply.inner_text()
    assert 'lh-options' not in reply.inner_text()
    assert reply.locator('img, pre').count() == 0
    assert page.evaluate('window.__optionXss') is None

    chips.get_by_text(BRANCHES[0], exact=True).click()
    page.wait_for_function("window.__g4.calls.some(call => call.method === 'POST' && call.path.endsWith('/send'))")
    assert [call['body']['message'] for call in calls(page, 'POST', r'/send$')] == [BRANCHES[0]]
    assert page.evaluate('slot => window.__g4.S.slots[slot].messages[1].content', SLOT1) == raw
    assert_clean(h)


def test_option_examples_and_malformed_blocks_keep_surrounding_prose(harness, tmp_path):
    bracket = f'[lh-options] {json.dumps(BRANCHES)} [/lh-options]'
    fenced = f'```lh-options\n{json.dumps(BRANCHES)}\n```'
    examples = [
        ('Show me the literal Markdown source.', f'{bracket}\n\n{fenced}'),
        ('How would I represent a string?', f'````text\n{bracket}\n{fenced}\n````'),
        ('What did the guide quote?', '> ' + bracket),
        ('What does this example represent?', '[lh-options] is the opening tag.'),
        ('Try another example.', f'{ANSWER}\n\n[lh-options] ["missing quote] [/lh-options]\n\nNext paragraph.'),
        ('Give me a second example.', f'{ANSWER}\n\n[lh-options] ["Unfinished"\n\nKeep this paragraph.'),
    ]
    rows = []
    for question, answer in examples:
        rows.extend([{'role': 'user', 'content': question, 'seq': len(rows) + 1},
                     {'role': 'assistant', 'content': answer, 'seq': len(rows) + 2}])
    h, page = boot(harness, tmp_path, {'initialRows': rows})
    page.wait_for_function('(args) => document.querySelectorAll(args.selector).length === args.count',
                           arg={'selector': REPLIES, 'count': len(examples)})
    replies = page.locator(REPLIES)
    for index in range(4):
        assert '[lh-options]' in replies.nth(index).inner_text()
    assert replies.nth(0).locator('pre[data-lang="lh-options"]').count() == 1
    assert replies.nth(1).locator('pre[data-lang="text"]').count() == 1
    assert replies.nth(2).locator('blockquote').count() == 1
    for index, visible in [(4, 'Next paragraph.'), (5, 'Keep this paragraph.')]:
        assert visible in replies.nth(index).inner_text()
        assert 'lh-options' not in replies.nth(index).inner_text()
    assert replies.get_by_role('group', name='Suggested replies').count() == 0
    assert_clean(h)


def test_options_wait_for_final_reply_and_stay_hidden_in_read_only_history(harness, tmp_path):
    raw = f'{ANSWER}\n\n[lh-options]\n{json.dumps(BRANCHES)}\n[/lh-options]'
    h, page = boot(harness, tmp_path, {'manualStream': True, 'reply': raw})
    send(page, 'Give me next steps')
    page.wait_for_function('slot => window.__g4.S.slots[slot].turn !== null', arg=SLOT1)
    stream = f'{REPLIES}[data-streaming="true"]'

    def update(content, done=False):
        page.evaluate('''({slot, content, done}) => {
          const state = window.__g4.S.slots[slot];
          const last = state.messages.at(-1);
          const role = done ? 'assistant' : 'streaming';
          if (last.role === 'streaming') Object.assign(last, {role, content});
          else state.messages.push({role, content, seq: last.seq + 1});
          state.running = !done;
          if (done) state.turn = null;
          window.dispatchEvent(new CustomEvent('learning-hub:slot-activity', {
            detail: {slot, type: done ? 'chat_done' : 'chat_chunk'},
          }));
        }''', {'slot': SLOT1, 'content': content, 'done': done})

    update(f'{ANSWER}\n\n[lh-op')
    bubble = page.wait_for_selector(stream)
    assert 'constant.' in bubble.inner_text()
    assert '[lh-op' not in bubble.inner_text()
    update(raw)
    page.wait_for_function('''text => window.__g4.calls.some(call =>
      call.body?.items?.some(item => item.text === text))
    ''', arg=f'{ANSWER}\n\n')
    assert 'lh-options' not in bubble.inner_text()
    assert bubble.query_selector('.lh-quick-chips') is None

    update(raw, done=True)
    group = page.locator(REPLIES).last.get_by_role('group', name='Suggested replies')
    group.wait_for()
    assert group.get_by_role('button').all_text_contents() == BRANCHES
    assert bubble.evaluate('node => node.isConnected && !node.hasAttribute("data-streaming")')
    assert_clean(h)

    history_dir = tmp_path / 'history'
    history_dir.mkdir()
    history, history_page = boot(harness, history_dir, {'firstReply': raw, 'readOnly': True})
    reply = history_page.locator(REPLIES).first
    assert 'constant.' in reply.inner_text()
    assert 'lh-options' not in reply.inner_text()
    assert reply.get_by_role('group', name='Suggested replies').count() == 0
    assert_clean(history)
