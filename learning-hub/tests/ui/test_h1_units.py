"""R16 H1 pure-module checks under node: the composer's key and height rules, the chat model's Stop
(host stop card -> a stopped turn, the partial reply kept), and the render client keeping the whole
server render object (offers included) for ctx.onReply.

LH_H1_UI_ROOT may point at another ui/ tree (the pre-H1 copy for the red-before run)."""
import json
import os
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
UI = pathlib.Path(os.environ.get('LH_H1_UI_ROOT') or (LH / 'ui'))


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps((UI / rel).resolve().as_uri())};" for name, rel in pairs)


def test_enter_sends_shift_enter_and_ime_never_do_and_height_caps(run_node):
    out = run_node(imports(('c', 'app/composer.mjs')) + r"""
const k = (o, composing = false) => c.isSendKey({key: 'Enter', shiftKey: false, isComposing: false, keyCode: 13, ...o}, composing);
console.log(JSON.stringify({
  enter: k({}), shift: k({shiftKey: true}), composing: k({isComposing: true}), ime229: k({keyCode: 229}),
  flag: k({}, true), other: c.isSendKey({key: 'a'}), none: c.isSendKey(null),
  small: c.fitHeight(20, 39, 196), mid: c.fitHeight(120.4, 39, 196), big: c.fitHeight(900, 39, 196), lines: c.MAX_LINES,
}));
""")
    assert out['enter'] is True
    assert [out['shift'], out['composing'], out['ime229'], out['flag'], out['other'], out['none']] == [False] * 6
    assert out['small'] == {'height': 39, 'scroll': False}
    assert out['mid'] == {'height': 121, 'scroll': False}
    assert out['big'] == {'height': 196, 'scroll': True}
    assert out['lines'] == 8


STOP_SIM = r"""
const card = {kind: 'stop_event', id: 'stop-1', state: 'stopped', outcome: 'soft'};
const out = {};
const rows = m.normalizeRows({messages: [
  {role: 'user', content: 'Q1', seq: 1}, {role: 'assistant', content: 'A1', seq: 2},
  {role: 'user', content: 'Q2', seq: 3}, {role: 'streaming', content: 'Half an ans', seq: 4},
  {role: 'system', content: JSON.stringify(card), cls: JSON.stringify(card), meta: card, seq: 5}]});
out.rows = rows.map(r => [r.role, r.content, !!r.stopped]);
out.finished = [m.turnFinished(rows, false), m.turnFinished(rows, true)];
out.stoppedTurn = m.turnStopped(rows);
out.settled = m.settleStopped(rows, false).map(r => r.role);
out.stillRunning = m.settleStopped(rows, true).map(r => r.role);
out.contentOnly = m.normalizeRows({messages: [{role: 'user', content: 'Q', seq: 1},
  {role: 'system', content: JSON.stringify(card), seq: 2}]}).map(r => [r.role, r.content]);
out.foreign = m.normalizeRows({messages: [{role: 'system', content: '{"kind":"compaction"}', meta: {kind: 'compaction'}, seq: 1},
  {role: 'system', content: 'plain system note', seq: 2}]}).map(r => r.role);

// The session: Stop posts the host stop route for THIS slot once, only while the turn runs.
const calls = [];
let st = {messages: [{role: 'user', content: 'Q1', seq: 1}, {role: 'assistant', content: 'A1', seq: 2}], running: false};
let ignoreStop = false;
const api = {
  get: async path => { calls.push(['GET', path]); return JSON.parse(JSON.stringify(st)); },
  post: async (path, body) => {
    calls.push(['POST', path, body]);
    if (path.endsWith('/tutor/x/resume')) return {slot_key: 'learning-x-session-1', session_id: 'session-1'};
    if (path.endsWith('/tutor/x/send')) { st.messages.push({role: 'user', content: body.message, seq: 3}); st.running = true; return {status: 'started'}; }
    if (path.endsWith('/stop')) {
      if (!ignoreStop && st.running) { st.messages.push({role: 'streaming', content: 'partial', seq: 4}, {role: 'system', content: JSON.stringify(card), meta: card, seq: 5}); st.running = false; }
      return {ok: true};
    }
    return {session_id: 'session-1'};
  },
  course: async () => ({}),
};
const win = {setTimeout: (f, ms) => setTimeout(f, ms), clearTimeout: id => clearTimeout(id)};
const wait = ms => new Promise(r => setTimeout(r, ms));
const s = m.createChatSession({api, courseId: 'x', win});
s.setActive(true); await wait(80);
out.idle = {canStop: s.canStop(), stop: await s.stop()};
await s.send('Q2'); await wait(20);
out.running = {canStop: s.canStop(), canSend: s.canSend()};
const stopped = s.stop();
out.whileStopping = {stopping: s.state().stopping, canStop: s.canStop(), again: await s.stop()};
out.stopResult = await stopped;
await wait(120);
const t = s.state();
out.after = {awaiting: t.awaiting, stopping: t.stopping, stoppedTurn: t.stoppedTurn, notice: t.notice, canSend: s.canSend(),
  rows: t.rows.map(r => [r.role, r.content, !!r.stopped])};
out.stopCalls = calls.filter(c => c[0] === 'POST' && c[1].endsWith('/stop')).map(c => [c[1], c[2]]);
// A stop the host has not honoured yet: Stop is offered again after STOP_RETRY_MS.
ignoreStop = true;
await s.send('Q3'); await wait(20);
await s.stop();
out.retry = {early: s.canStop()};
await wait(m.STOP_RETRY_MS + 400);
out.retry.late = s.canStop();
out.retry.notice = s.state().notice;
out.retryMs = m.STOP_RETRY_MS;
s.dispose();
console.log(JSON.stringify(out));
"""


def test_a_host_stop_card_ends_the_turn_and_keeps_the_partial_reply_marked_stopped(run_node):
    out = run_node(imports(('m', 'app/chat.mjs')) + STOP_SIM, timeout=60)
    assert out['rows'] == [['user', 'Q1', False], ['assistant', 'A1', False], ['user', 'Q2', False],
                           ['streaming', 'Half an ans', True], ['stopped', 'stopped-reply', False]]
    assert out['finished'] == [True, False] and out['stoppedTurn'] is True
    assert out['settled'] == ['user', 'assistant', 'user', 'assistant', 'stopped'], 'idle: the partial text is the final, stopped reply'
    assert out['stillRunning'][3] == 'streaming'
    assert out['contentOnly'] == [['user', 'Q'], ['stopped', 'stopped-early']], 'a card with no meta is read from its JSON content'
    assert out['foreign'] == ['system', 'system'], 'other system rows stay steps'
    assert out['idle'] == {'canStop': False, 'stop': False}, 'nothing to stop: no request'
    assert out['running'] == {'canStop': True, 'canSend': False}
    assert out['whileStopping'] == {'stopping': True, 'canStop': False, 'again': False}, 'one press, one request'
    assert out['stopResult'] is True
    assert out['after']['awaiting'] is False and out['after']['stopping'] is False and out['after']['stoppedTurn'] is True
    assert out['after']['notice'].startswith('You stopped the reply') and out['after']['canSend'] is True
    assert out['after']['rows'][-2:] == [['assistant', 'partial', True], ['stopped', 'stopped-reply', False]]
    assert out['stopCalls'] == [['/api/chat/slots/learning-x-session-1/stop', {}]], 'only this slot, only once'
    assert out['retryMs'] == 8000
    assert out['retry']['early'] is False and out['retry']['late'] is True
    assert 'Press Stop again' in out['retry']['notice']


def test_the_render_client_keeps_the_whole_render_object_with_offers(run_node):
    """N's ruling (H3 finding): render-client.mjs dropped every field but html/engine/truncated."""
    out = run_node(imports(('r', 'app/render-client.mjs')) + r"""
const offers = [{kind: 'flashcards', topic: 'Ratio test', label: 'Make flashcards on the ratio test'}];
const api = {render: async body => ({items: body.items.map(i => ({id: i.id, html: '<p>x</p>', engine: 'markdown', truncated: false,
  offers: i.text === 'with offers' ? offers : undefined, extra_field: 'kept'}))})};
const win = {setTimeout: (f, ms) => setTimeout(f, ms)};
const c = r.createRenderClient(api, {win});
const a = await c.html('with offers');
const b = await c.html('no offers');
console.log(JSON.stringify({a, b, hasIntoResult: typeof c.intoResult === 'function'}));
""")
    assert out['a']['offers'] == [{'kind': 'flashcards', 'topic': 'Ratio test', 'label': 'Make flashcards on the ratio test'}]
    assert out['a']['extra_field'] == 'kept' and out['a']['html'] == '<p>x</p>' and 'id' not in out['a']
    assert out['b']['offers'] == [], 'no offers -> an empty list, never undefined'
    assert out['hasIntoResult'] is True
