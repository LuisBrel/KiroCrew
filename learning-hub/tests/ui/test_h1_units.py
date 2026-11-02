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


def test_thinking_effort_model_capabilities_and_slot_sync(run_node):
    out = run_node(imports(('m', 'app/chat.mjs')) + r"""
const calls = [];
const api = {
  get: async path => {
    calls.push(['GET', path]);
    if (path === '/api/models') {
      return {models: [
        {model_name: 'claude-opus-4.6', display_name: 'Claude Opus 4.6'},
        {model_name: 'claude-sonnet-4.5', display_name: 'Claude Sonnet 4.5'},
        {model_name: 'claude-haiku-4.5', display_name: 'Claude Haiku 4.5'},
        {model_name: 'deepseek::deepseek-flash', display_name: 'DeepSeek Flash'},
        {model_name: 'codex::gpt-5', display_name: 'GPT-5'},
      ]};
    }
    return {messages: [], running: false, reasoning_effort: 'high'};
  },
  post: async (path, body) => {
    calls.push(['POST', path, body]);
    if (path.endsWith('/tutor/x/resume')) {
      return {
        slot_key: 'learning-x-session-1',
        session_id: 'session-1',
        model: 'claude-opus-4.6',
        default_model: 'claude-opus-4.6',
        reasoning_effort: '',
        default_reasoning_effort: 'xhigh',
        effort_levels: ['low', 'medium', 'high', 'xhigh', 'max'],
      };
    }
    if (path.endsWith('/reasoning-effort')) return {ok: true, reasoning_effort: body.reasoning_effort};
    if (path.endsWith('/tutor/x/effort')) return {status: 'ready', reasoning_effort: body.reasoning_effort || ''};
    if (path.endsWith('/model')) return {ok: true, status: 'ready', model: body.model || 'claude-opus-4.6'};
    return {session_id: 'session-1'};
  },
  course: async () => ({}),
};
const win = {setTimeout: () => 0, clearTimeout: () => {}};
const s = m.createChatSession({api, courseId: 'x', win});
await s.bind();
await s.loadModels();
const okSet = await s.setEffort('max');
const afterMax = s.state().reasoningEffort;
const okClear = await s.setEffort('');
const afterClear = s.state().reasoningEffort;
await s.setEffort('high');
await s.setModel('claude-haiku-4.5');
const afterHaiku = s.state().reasoningEffort;
const haikuRefused = await s.setEffort('low');
console.log(JSON.stringify({
  supports: {
    opus: m.modelSupportsEffort('claude-opus-4.6'),
    sonnet: m.modelSupportsEffort('claude-sonnet-4.5'),
    gpt: m.modelSupportsEffort('codex::gpt-5'),
    haiku: m.modelSupportsEffort('claude-haiku-4.5'),
    flash: m.modelSupportsEffort('deepseek::deepseek-flash'),
  },
  defaults: {
    opus: m.defaultEffortForModel('claude-opus-4.6'),
    sonnet: m.defaultEffortForModel('claude-sonnet-4.5'),
    gpt: m.defaultEffortForModel('codex::gpt-5'),
  },
  okSet,
  afterMax,
  okClear,
  afterClear,
  afterHaiku,
  haikuRefused,
  effortCalls: calls.filter(c => c[0] === 'POST' && (c[1].endsWith('/reasoning-effort') || c[1].endsWith('/effort'))),
}));
""")
    assert out['supports'] == {'opus': True, 'sonnet': True, 'gpt': True, 'haiku': False, 'flash': False}
    assert out['defaults'] == {'opus': 'xhigh', 'sonnet': 'high', 'gpt': 'high'}
    assert out['okSet'] is True and out['afterMax'] == 'max'
    assert out['okClear'] is True and out['afterClear'] == ''
    assert out['afterHaiku'] == '', 'switching to a model without thinking effort clears any effort override'
    assert out['haikuRefused'] is False
    assert out['effortCalls'][0] == ['POST', '/api/chat/slots/learning-x-session-1/reasoning-effort', {'reasoning_effort': 'max'}]
    assert out['effortCalls'][1] == ['POST', '/api/apps/learning-hub/tutor/x/effort', {'slot_key': 'learning-x-session-1', 'reasoning_effort': 'max'}]


def test_study_guide_section_sync_and_scroll(run_node):
    out = run_node(imports(('g', 'app/guide.mjs')) + r"""
const spec1 = g.normalizeSectionSpec({id: 'sec-1-3', title: 'Image Sensors'});
const spec2 = g.normalizeSectionSpec('s-2-1');
let scrolledTo = null;
const tocLink = {
  attrs: {'data-sid': 's-1-3', href: '#s-1-3'},
  getAttribute(k) { return this.attrs[k] || null; },
  setAttribute(k, v) { this.attrs[k] = v; },
  removeAttribute(k) { delete this.attrs[k]; },
  closest(sel) { return sel === 'li.tu' ? tu : null; },
};
const tu = {
  classes: new Set(),
  classList: { add: c => tu.classes.add(c) },
  querySelector: () => ({ setAttribute: () => {} }),
};
const detailsParent = { tagName: 'DETAILS', open: false, parentElement: null };
const lessonEl = {
  id: 's-1-3',
  dataset: {},
  parentElement: detailsParent,
  getBoundingClientRect: () => ({top: 420, width: 600, height: 300}),
  closest: () => lessonEl,
};
const doc = {
  body: {},
  documentElement: {scrollTop: 0},
  getElementById: id => (id === 's-1-3' ? lessonEl : null),
  querySelectorAll: sel => {
    if (sel === '#toc a.tl') return [tocLink];
    return [];
  },
  querySelector: sel => (sel === '.bar' ? {getBoundingClientRect: () => ({height: 50})} : null),
};
detailsParent.parentElement = doc.body;
const frame = {
  dataset: {},
  contentDocument: doc,
  contentWindow: {
    scrollY: 100,
    scrollTo: opts => { scrolledTo = opts; },
  },
};
const ok = g.scrollFrameToSection(frame, spec1);
console.log(JSON.stringify({
  spec1,
  spec2,
  ok,
  activeSection: frame.dataset.activeSection,
  lessonActive: lessonEl.dataset.lhActiveSection,
  detailsOpened: detailsParent.open,
  tocCurrent: tocLink.attrs['aria-current'],
  tuOpened: tu.classes.has('open'),
  scrolledTo,
}));
""")
    assert out['spec1']['id'] == 'sec-1-3' and out['spec1']['number'] == '1.3'
    assert out['spec2']['id'] == 's-2-1' and out['spec2']['number'] == '2.1'
    assert out['ok'] is True
    assert out['activeSection'] == 's-1-3'
    assert out['lessonActive'] == 'true'
    assert out['detailsOpened'] is True
    assert out['tocCurrent'] == 'location'
    assert out['tuOpened'] is True
    assert out['scrolledTo'] == {'top': 458, 'behavior': 'auto'}
