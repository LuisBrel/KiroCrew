"""R16 H1 tutor composer in Chromium: auto-grow, Enter vs Shift+Enter, IME, the draft across re-renders,
Stop while streaming (fake host), the model picker inside the composer bar, the keyboard path and ARIA,
the add-on hook contract (ctx, slots, appendCard, onReply with render.offers), and light/dark screenshots.

The page is built per test in a temp folder and mounts the real app (ui/app/main.mjs) with an in-page
transport. Nothing touches the network: the tutor gateway, the host slot read, GET /api/models, the
per-slot model switch and POST /api/chat/slots/{slot}/stop are fakes in CHAT_FIXTURE, and POST /render
is a small escaping fake (so a sibling's render_bridge edits cannot move these results). Add-on tests
remap views/tutor-create|offers|pack.mjs to recording fakes with an import map.

LH_H1_UI_ROOT may point at another ui/ tree (the pre-H1 copy for the red-before run)."""
import json
import os
import pathlib
import re

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
UI = pathlib.Path(os.environ.get('LH_H1_UI_ROOT') or (LH / 'ui'))
APP = UI / 'app'
FIX = LH / 'tests' / 'ui' / 'harness' / 'fixtures'
SLOT1 = 'learning-math-analysis-session-1'
SLOT0 = 'learning-math-analysis-session-0'
HASH = '#/math-analysis/unit-1/sec-1-3/tutor'
P = '#lh-panel-tutor'
BOX = f'{P} textarea'
SEND = f'{P} button[type="submit"]'
STOP = f'{P} [data-part="stop"]'
MODEL = f'{P} button[data-part="model"]'
OPTS = f"{P} [data-part=model-list] [role=option]"
CREDENTIAL = re.compile(r'Bearer\s|[?&](?:token|access_token)=|mc_token|[Aa]uthorization|eyJ[A-Za-z0-9_-]{8,}\.|SENTINEL-CRED')
LONG = ('The ratio test looks at how each term compares with the one before it. ' * 40).strip()
OFFERS = [{'kind': 'flashcards', 'topic': 'Ratio test', 'label': 'Make flashcards on the ratio test'},
          {'kind': 'diagram', 'topic': 'Ratio test', 'label': 'Draw the ratio test as a diagram'}]

CHAT_FIXTURE = r"""
const API = '/apps/learning-hub/api', GW = '/api/apps/learning-hub';
function fail(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; throw e; }
const dec = s => decodeURIComponent(s);
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const AGENT = 'learning-hub--math-analysis';
export function makeChat(practice) {
  const cfg = window.__chatCfg || {};
  const S = {
    defaultModel: 'model-default', longTurn: !!cfg.longTurn, stopLeaves: cfg.stopLeaves || 'streaming', stopIgnored: !!cfg.stopIgnored,
    offers: cfg.offers || null, stops: [], sends: [],
    models: [{model_name: 'auto', display_name: 'Auto'}, {model_name: 'model-default', display_name: 'Default model'},
      {model_name: 'model-fast', display_name: 'Fast model', description: 'Quick answers'}, {model_name: 'model-deep', display_name: 'Deep model'}],
    sessions: [
      {id: 'session-1', topic_id: 'sec-1-3', title: 'Continue learning', started_at: '2026-10-01T17:00:00Z', slot_key: 'learning-math-analysis-session-1', agent: AGENT},
      {id: 'session-0', topic_id: 'sec-1-1', title: 'Continue learning', started_at: '2026-09-28T17:00:00Z', slot_key: 'learning-math-analysis-session-0', agent: AGENT}],
    slots: {
      'learning-math-analysis-session-1': {messages: [{role: 'user', content: 'What is the ratio test?', seq: 1},
        {role: 'assistant', content: 'The ratio test compares the size of consecutive terms.', seq: 2}], running: false, turn: null},
      'learning-math-analysis-session-0': {messages: [{role: 'user', content: 'Older question about sequences', seq: 1},
        {role: 'assistant', content: 'An older answer about sequences.', seq: 2}], running: false, turn: null}},
    slotModels: {}, slotModes: JSON.parse(sessionStorage.getItem('test-slot-modes') || '{}'),
    reply: cfg.reply || 'Plain answer about the ratio test.',
    suggestion: cfg.suggestion ? {...cfg.suggestion, state: 'proposed', attempt: 0} : null, proposalIssued: false,
    failReceipt: !!cfg.failReceipt,
    olderFault: cfg.olderFault || '', olderDelay: cfg.olderDelay || 0,
  };
  const slot = k => S.slots[k] || (S.slots[k] = {messages: [], running: false, turn: null});
  if (cfg.transcript) slot('learning-math-analysis-session-1').messages = cfg.transcript;
  function advance(st) {
    if (!st.turn) return;
    st.turn.reads += 1;
    const r = st.turn.reply, n = st.turn.reads;
    if (n === 1) { st.running = true; return; }
    const last = st.messages[st.messages.length - 1];
    if (n <= (S.longTurn ? 100000 : 3)) {
      const part = r.slice(0, Math.min(r.length - 1, 40 * (n - 1)));
      if (last.role === 'streaming') last.content = part; else st.messages.push({role: 'streaming', content: part, seq: st.messages.length + 1});
      return;
    }
    if (last.role === 'streaming') { last.role = 'assistant'; last.content = r; } else st.messages.push({role: 'assistant', content: r, seq: st.messages.length + 1});
    st.running = false; st.turn = null;
  }
  const detail = () => ({...practice.mathDetail(), sessions: S.sessions, artifacts: [],
    progress: {...practice.mathDetail().progress, current_topic: 'Convergence tests'}});
  const routes = [
    {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis$`), handle: detail},
    {method: 'POST', pattern: new RegExp(`^${API}/courses/math-analysis/resume$`), handle: (m, b) => ({session_id: b.session_id || 'session-1', checkpoint: {}})},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/resume$`), handle: (m, b) => {
      const s = S.sessions.find(x => x.id === b.session_id); if (!s) fail(409, 'Session does not belong to this course');
      return {slot_key: s.slot_key, session_id: s.id, agent: AGENT, status: cfg.readOnly ? 'history' : 'ready', carry_context: cfg.carryContext !== false,
        mode: S.slotModes[s.slot_key] || 'auto', approach: cfg.approach, trigger: cfg.trigger,
        model: S.slotModels[s.slot_key] || S.defaultModel, default_model: S.defaultModel}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/mode$`), handle: (m, b) => {
      S.slotModes[b.slot_key] = b.mode;
      sessionStorage.setItem('test-slot-modes', JSON.stringify(S.slotModes));
      return {mode: b.mode}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/suggestion$`), handle: (m, b) => {
      if (S.suggestion?.id !== b.id) fail(404, 'No suggestion');
      const allowable = {accepted: ['proposed', 'failed'], declined: ['proposed', 'failed'],
        executed: ['accepted'], failed: ['accepted'], completed: ['executed']};
      const changed = S.suggestion.attempt === b.attempt && allowable[b.decision].includes(S.suggestion.state);
      if (changed) {
        S.suggestion.state = b.decision;
        if (b.decision === 'accepted') S.suggestion.attempt += 1;
      }
      if (S.failReceipt && b.decision === 'executed') { S.failReceipt = false; fail(503, 'Response lost after save'); }
      return {changed, suggestion: S.suggestion}; }},
    {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis/coaching-state\\?`),
      handle: () => cfg.coaching || {}},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/send$`), handle: (m, b) => {
      const st = slot(b.slot_key); if (st.turn || st.running) fail(409, 'Tutor is responding');
      S.sends.push(b.message);
      st.messages.push({role: 'user', content: b.message, seq: st.messages.length + 1});
      st.turn = {reads: 0, reply: S.longTurn ? window.__chatLong : S.reply};
      const mode = S.slotModes[b.slot_key] || 'auto';
      const suggestion = mode === 'auto' && !S.proposalIssued ? S.suggestion : null;
      if (suggestion) S.proposalIssued = true;
      return {status: 'started', slot_key: b.slot_key, mode, trigger: cfg.trigger,
        approach: mode === 'auto' ? cfg.approach || 'default' : mode,
        ...(cfg.modeInvitation ? {mode_invitation: cfg.modeInvitation} : {}), ...(suggestion ? {suggestion} : {})}; }},
    {method: 'GET', pattern: /^\/api\/chat\/slots\/([^/?]+)\?limit=200(?:&before=(\d+))?$/, handle: async (m, b, init) => {
      const st = slot(dec(m[1]));
      if (m[2] && S.olderDelay) await new Promise(resolve => setTimeout(resolve, S.olderDelay));
      if (m[2] && init?.signal?.aborted) { S.olderAborted = true; throw new DOMException('Aborted', 'AbortError'); }
      if (m[2] && S.olderFault === 'error') fail(503, 'Earlier messages unavailable');
      if (m[2] && S.olderFault === 'stalled') return {messages: [], has_more: true, next_before: Number(m[2])};
      if (!m[2]) advance(st);
      const end = m[2] ? Number(m[2]) : st.messages.length;
      const start = Math.max(0, end - 200);
      return {messages: st.messages.slice(start, end), running: st.running, has_more: start > 0, next_before: start}; }},
    {method: 'GET', pattern: /^\/api\/models$/, handle: () => S.models},
    {method: 'POST', pattern: /^\/api\/chat\/slots\/([^/?]+)\/model$/, handle: (m, b) => {
      if (!S.models.some(x => x.model_name === b.model)) fail(400, 'not a listed model');
      S.slotModels[dec(m[1])] = b.model; return {model: b.model}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/model$`), handle: (m, b) => ({status: 'ready', model: b.model || S.defaultModel, default_model: S.defaultModel})},
    {method: 'POST', pattern: /^\/api\/chat\/slots\/([^/?]+)\/stop$/, handle: m => {
      const key = dec(m[1]); S.stops.push(key);
      const st = slot(key);
      if (!st.running) return {ok: true, info: 'not running', already_stopping: false};
      if (S.stopIgnored) return {ok: true};
      const card = {kind: 'stop_event', id: 'stop-1', state: 'stopped', outcome: 'soft', ts_start: '2026-10-02T14:00:00Z'};
      const last = st.messages[st.messages.length - 1];
      if (S.stopLeaves === 'assistant' && last && last.role === 'streaming') last.role = 'assistant';
      st.messages.push({role: 'system', content: JSON.stringify(card), cls: JSON.stringify(card), meta: card, seq: st.messages.length + 1});
      st.running = false; st.turn = null;
      return {ok: true}; }},
    {method: 'POST', pattern: new RegExp(`^${API}/render$`), handle: (m, b) => ({items: b.items.map(i => ({id: i.id, engine: 'markdown', truncated: false,
      html: cfg.rendered?.[i.text] || String(i.text).split(/\n{2,}/).map(p => `<p>${esc(p)}</p>`).join(''),
      ...(S.offers ? {offers: S.offers, extra_field: 'kept'} : {}),
      ...(cfg.renderMetadata || {})}))})},
  ];
  return {S, routes};
}
"""

FAKE_HOOK = {
    'create': r"""
const rec = () => (window.__hooks ||= {mounts: [], destroys: [], ctxs: [], replies: [], cards: 0});
export const CREATE_KINDS = Object.freeze(['image']);
export function mountCreate(ctx) {
  const r = rec(); r.mounts.push('create'); r.ctxs.push(ctx);
  const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Make a card'; b.dataset.fake = 'create';
  b.addEventListener('click', () => { const c = document.createElement('div'); c.className = 'fake-card'; c.textContent = `Card ${(r.cards += 1)}`; r.lastCard = ctx.appendCard(c); });
  ctx.composerSlot.appendChild(b);
  return {destroy() { r.destroys.push('create'); }};
}
export async function createResource() { return document.createElement('div'); }
""",
    'offers': r"""
export function mountOffers(ctx) {
  const r = window.__hooks; r.mounts.push('offers');
  const off = ctx.onReply(({text, render, el}) => r.replies.push({text, offers: render.offers, engine: render.engine, extra: render.extra_field,
    html: typeof render.html === 'string', isBubble: el.classList.contains('lh-bubble'), inLog: !!el.closest('.lh-log'), slot: ctx.session.slot}));
  return {destroy() { off(); r.destroys.push('offers'); }};
}
""",
    'pack': r"""
export function mountSessionPack(ctx) {
  const r = window.__hooks; r.mounts.push('pack');
  if ((window.__chatCfg || {}).packThrows) throw new Error('pack failed on purpose');
  const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Session pack'; b.dataset.fake = 'pack';
  ctx.headerSlot.appendChild(b);
  const label = document.createElement('label'); const box = document.createElement('input'); box.type = 'checkbox'; box.dataset.fake = 'pack-setting';
  label.append(box, ' Offer a pack when I stop'); ctx.settingsSlot.appendChild(label);
  return {destroy() { r.destroys.push('pack'); }};
}
""",
}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">
<title>H1 tutor composer</title>{importmap}<link rel="stylesheet" href="{css}"></head>
<body style="margin:0"><div id="app"></div>
<script type="module">
import * as shell from '{fix}/shell.mjs';
import * as reader from '{fix}/reader.mjs';
import * as practice from '{fix}/practice.mjs';
import {{makeChat}} from './chat-fixture.mjs';
const chat = makeChat(practice);
const table = [...chat.routes, ...practice.routes, ...reader.routes, ...shell.routes];
const calls = [];
async function answer(method, path, body, extra) {{
  calls.push({{method, path, body: body === undefined ? null : JSON.parse(JSON.stringify(body)), extra: extra.length}});
  for (const r of table) {{
    if (r.method !== method) continue;
    const m = path.match(r.pattern);
    if (m) return JSON.parse(JSON.stringify(await r.handle(m, body === undefined ? undefined : JSON.parse(JSON.stringify(body)), extra[0] || {{}}) ?? null));
  }}
  const e = new Error('HTTP 404: Unknown route'); e.status = 404; throw e;
}}
const transport = {{get: (path, ...extra) => answer('GET', path, undefined, extra), post: (path, body, ...extra) => answer('POST', path, body, extra)}};
window.__h1 = {{calls, S: chat.S}};
const {{mountLearningHub}} = await import('{main}');
window.__lhHandle = mountLearningHub(document.getElementById('app'), {{api: transport, host: false}});
window.__lhReady = true;
</script></body></html>
"""


def boot(harness, tmp_path, cfg=None, hooks=False, viewport=(1440, 1000), color_scheme='light', hash_=HASH, wait_reply=True):
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    importmap = ''
    if hooks:
        mapping = {}
        for name, src in FAKE_HOOK.items():
            fake = tmp_path / f'fake-{name}.mjs'
            fake.write_text(src, encoding='utf-8')
            mapping[(APP / 'views' / f'tutor-{name}.mjs').resolve().as_uri()] = fake.as_uri()
        importmap = '<script type="importmap">' + json.dumps({'imports': mapping}) + '</script>'
    page_file = tmp_path / 'h1.html'
    page_file.write_text(PAGE.format(importmap=importmap, css=(APP / 'lh.css').as_uri(), fix=FIX.as_uri(),
                                     main=(APP / 'main.mjs').as_uri()), encoding='utf-8')
    h = harness(viewport=viewport, color_scheme=color_scheme)
    page = h.page
    h.console = []
    page.on('console', lambda msg: h.console.append(f'{msg.type}: {msg.text}'))
    page.add_init_script("window.__hostCredential = 'SENTINEL-CRED-77ab'; window.__chatCfg = " + json.dumps(cfg or {})
                         + '; window.__chatLong = ' + json.dumps(LONG) + ';')
    page.goto(page_file.as_uri() + hash_, timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    if wait_reply:
        page.wait_for_selector(f'{P} .lh-msg.tutor .lh-bubble[data-render]', timeout=15000)
    return h, page


def calls(page, method=None, path_re=None):
    rows = page.evaluate('window.__h1.calls')
    return [c for c in rows if (method is None or c['method'] == method) and (path_re is None or re.search(path_re, c['path']))]


def assert_clean(h, page):
    assert h.non_file_requests() == []
    assert h.app_errors() == []
    state = page.evaluate("({calls: window.__h1.calls, local: Object.entries(localStorage), session: Object.entries(sessionStorage), cookie: document.cookie})")
    assert all(c['extra'] == 0 for c in state['calls']), 'options/headers passed to the host transport'
    blob = json.dumps(state) + '\n'.join(h.console)
    assert CREDENTIAL.search(blob) is None, CREDENTIAL.search(blob)


def height(page):
    return page.evaluate(f"document.querySelector('{BOX}').getBoundingClientRect().height")


def send_count(page):
    return len(calls(page, 'POST', r'/tutor/math-analysis/send$'))


# ---------- 1. the box grows with its text up to 8 lines, then scrolls ----------

def test_the_message_box_grows_to_eight_lines_then_scrolls_and_shrinks_back(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    box = page.locator(BOX)
    assert box.get_attribute('data-part') == 'message' and box.get_attribute('rows') == '1'
    h0 = height(page)
    box.fill('one\ntwo\nthree')
    h3 = height(page)
    line = page.evaluate(f"parseFloat(getComputedStyle(document.querySelector('{BOX}')).lineHeight)")
    assert abs((h3 - h0) - 2 * line) <= 2, (h0, h3, line)
    box.fill('\n'.join(f'line {i}' for i in range(8)))
    h8 = height(page)
    assert abs((h8 - h0) - 7 * line) <= 2
    assert page.evaluate(f"getComputedStyle(document.querySelector('{BOX}')).overflowY") == 'hidden'
    box.fill('\n'.join(f'line {i}' for i in range(20)))
    assert abs(height(page) - h8) <= 1, 'capped at 8 lines'
    assert page.evaluate(f"(() => {{ const b = document.querySelector('{BOX}'); return [getComputedStyle(b).overflowY, b.dataset.scroll, b.scrollHeight > b.clientHeight]; }})()") == ['auto', 'true', True]
    box.fill('')
    assert abs(height(page) - h0) <= 1, 'shrinks back to one line'
    assert page.evaluate(f"getComputedStyle(document.querySelector('{BOX}')).resize") == 'none'
    assert_clean(h, page)


# ---------- 2. Enter sends, Shift+Enter breaks the line, empty never sends ----------

def test_enter_sends_shift_enter_adds_a_line_and_empty_text_never_sends(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    box = page.locator(BOX)
    box.click()
    page.keyboard.type('First line')
    page.keyboard.press('Shift+Enter')
    page.keyboard.type('second line')
    assert box.input_value() == 'First line\nsecond line'
    assert send_count(page) == 0
    page.keyboard.press('Enter')
    page.wait_for_function("window.__h1.S.sends.length === 1")
    assert page.evaluate('window.__h1.S.sends') == ['First line\nsecond line']
    assert box.input_value() == '', 'the box is cleared once the message is taken'
    assert page.evaluate(f"document.activeElement === document.querySelector('{BOX}')"), 'focus stays in the box'
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor').length === 2", timeout=15000)
    page.wait_for_function(f"!document.querySelector('{SEND}').disabled", timeout=10000)
    for text in ['   ', '\n\n  \n', '\t']:
        box.fill(text)
        box.press('Enter')
        page.locator(SEND).click()
    assert page.locator(f'{P} [data-part="composer-status"]').inner_text() == 'Type a message or attach a text file first.'
    page.wait_for_timeout(300)
    assert send_count(page) == 1, 'whitespace never sends, by Enter or by the button'
    assert_clean(h, page)


# ---------- 3. an input method's Enter never sends ----------

def test_ime_composition_enter_does_not_send(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    page.locator(BOX).fill('かんじ')
    out = page.evaluate(f"""(async () => {{
      const b = document.querySelector('{BOX}'); b.focus();
      const key = (o = {{}}, code = 13) => {{ const e = new KeyboardEvent('keydown', {{key: 'Enter', bubbles: true, cancelable: true, ...o}});
        Object.defineProperty(e, 'keyCode', {{get: () => code}}); b.dispatchEvent(e); return e.defaultPrevented; }};
      const r = {{}};
      r.composing = key({{isComposing: true}});
      r.k229 = key({{}}, 229);
      b.dispatchEvent(new CompositionEvent('compositionstart', {{bubbles: true, data: ''}}));
      r.during = key();
      b.dispatchEvent(new CompositionEvent('compositionend', {{bubbles: true, data: 'かんじ'}}));
      r.sameTick = key();
      await new Promise(res => setTimeout(res, 30));
      r.sendsBefore = window.__h1.S.sends.length;
      r.after = key();
      return r;
    }})()""")
    assert [out['composing'], out['k229'], out['during'], out['sameTick']] == [False, False, False, False], out
    assert out['sendsBefore'] == 0
    assert out['after'] is True
    page.wait_for_function("window.__h1.S.sends.length === 1")
    assert page.evaluate('window.__h1.S.sends') == ['かんじ']
    assert_clean(h, page)


# ---------- 4. the draft survives re-renders and view switches ----------

def test_the_draft_and_its_height_survive_re_renders_and_view_switches(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    box = page.locator(BOX)
    text = 'A draft I am still writing\nwith a second line\nand a third'
    box.fill(text)
    tall = height(page)
    page.locator(MODEL).focus()  # loads the model list: the session re-renders the view
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    page.wait_for_timeout(1700)   # and at least one poll re-renders it again
    assert box.input_value() == text
    page.locator('#lh-tab-study').click()
    page.locator('#lh-tab-tutor').click()
    assert box.input_value() == text
    assert abs(height(page) - tall) <= 1
    assert_clean(h, page)


# ---------- 5. Send becomes Stop while the turn runs; Stop ends only this turn ----------

@pytest.mark.parametrize('leaves', ['streaming', 'assistant', 'early'])
def test_stop_ends_only_this_conversations_turn_and_keeps_the_partial_reply(harness, tmp_path, leaves):
    h, page = boot(harness, tmp_path, {'longTurn': True, 'stopLeaves': leaves})
    form = page.locator(f'{P} [data-part="composer"]')
    assert page.locator(STOP).is_hidden() and page.locator(SEND).is_visible()
    page.locator(BOX).fill('Explain the ratio test slowly')
    page.locator(SEND).click()
    page.wait_for_function(f"document.querySelector('{P} [data-part=composer]').dataset.mode === 'stop'", timeout=10000)
    assert page.locator(STOP).is_visible() and page.locator(SEND).is_hidden() and page.locator(SEND).is_disabled()
    assert page.locator(STOP).get_attribute('aria-label') == 'Stop the tutor’s reply'
    assert 'now Stop' in page.locator(f'{P} [data-part="send-state"]').inner_text()
    partial = ''
    if leaves == 'early':  # stop after the host started the turn, before any text
        page.wait_for_function(f"window.__h1.S.slots[{json.dumps(SLOT1)}].running === true", timeout=10000)
    else:
        page.wait_for_function(f"(() => {{ const b = document.querySelector('{P} .lh-bubble[data-streaming]'); return b && b.innerText.length > 60; }})()", timeout=15000)
        partial = page.locator(f'{P} .lh-bubble[data-streaming]').inner_text().strip()
    page.locator(STOP).click()
    if leaves == 'early':
        page.wait_for_selector(f'{P} .lh-stopped[data-marked="false"]:visible', timeout=10000)
        assert 'before the tutor wrote anything' in page.locator(f'{P} .lh-stopped').inner_text()
    else:
        page.wait_for_selector(f'{P} .lh-msg.tutor[data-stopped="true"]', timeout=10000)
        msg = page.locator(f'{P} .lh-msg.tutor[data-stopped="true"]')
        bubble_text = msg.locator('.lh-bubble').inner_text().strip()
        assert bubble_text.startswith(partial[:50]) and len(bubble_text) >= len(partial), 'the partial reply stays readable'
        assert msg.locator('.lh-bubble[data-streaming]').count() == 0
        assert msg.locator('.lh-state[data-state="stopped"]').inner_text().startswith('Stopped')
        assert page.locator(f'{P} .lh-stopped[data-marked="true"]').is_hidden(), 'the reply carries the mark; no second line'
    page.wait_for_function(f"document.querySelector('{P} [data-part=composer]').dataset.mode === 'send'", timeout=10000)
    assert page.locator(SEND).is_visible() and page.locator(STOP).is_hidden() and not page.locator(SEND).is_disabled()
    assert page.locator(f'{P} [data-part="composer-status"]').inner_text().startswith('You stopped the reply')
    assert page.evaluate('window.__h1.S.stops') == [SLOT1], 'one stop, for this conversation only'
    stops = calls(page, 'POST', r'/stop$')
    assert [(c['path'], c['body']) for c in stops] == [(f'/api/chat/slots/{SLOT1}/stop', {})]
    slot_paths = {c['path'] for c in calls(page, None, r'^/api/chat/slots/')}
    assert all(p.startswith(f'/api/chat/slots/{SLOT1}') for p in slot_paths), slot_paths
    assert calls(page, None, r'/interrupt|/end-wait|/api/agents|/api/config') == []
    assert form.get_attribute('data-mode') == 'send'
    # The conversation goes on normally after a stop.
    page.evaluate("window.__h1.S.longTurn = false")
    page.locator(BOX).fill('Now a short answer please')
    page.locator(SEND).click()
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor:not([data-stopped=true]) .lh-bubble:not([data-streaming])').length === 2", timeout=15000)
    assert page.locator(f'{P} .lh-msg.tutor[data-stopped="true"]').count() == (0 if leaves == 'early' else 1)
    assert_clean(h, page)


# ---------- 6. the model picker lives in the composer bar ----------

def test_the_model_picker_sits_in_the_composer_bar_and_keeps_g4s_guarantees(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    trigger = page.locator(MODEL)
    assert page.locator(f'{P} [data-part="composer"] .lh-composer-bar button[data-part="model"]').count() == 1
    assert page.locator(f'{P} .lh-chat-head [data-part="model"]').count() == 0, 'no longer in the header'
    assert page.locator(f'{P} select').count() == 0
    page.wait_for_function(f"!document.querySelector('{MODEL}').disabled")
    assert len(calls(page, 'GET', r'^/api/models$')) <= 1
    trigger.click()
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    assert page.locator(f'{P} [data-part="model-pop"]').is_visible()
    assert trigger.get_attribute('aria-expanded') == 'true'
    opts = page.evaluate(f"Array.from(document.querySelectorAll('{OPTS}')).map(o => [o.dataset.value, o.textContent, o.getAttribute('aria-selected')])")
    assert opts == [['__course_default__', 'Course default (Default model)', 'true'],
                    ['model-fast', 'Fast model', 'false'], ['model-deep', 'Deep model', 'false']]
    page.locator(f'{OPTS}[data-value="model-deep"]').click()
    page.wait_for_selector(f'{P} [data-part="composer-status"]:has-text("now answers with Deep model")')
    assert [(c['path'], c['body']) for c in calls(page, 'POST', r'/model$')] == [
        (f'/api/chat/slots/{SLOT1}/model', {'model': 'model-deep'}),
        ('/api/apps/learning-hub/tutor/math-analysis/model', {'slot_key': SLOT1, 'model': 'model-deep'})]
    assert trigger.get_attribute('aria-expanded') == 'false' and trigger.get_attribute('data-value') == 'model-deep'
    assert 'Deep model' in trigger.inner_text()
    assert len(calls(page, 'GET', r'^/api/models$')) == 1
    # Busy: the picker is off with its reason while the tutor answers.
    page.locator(BOX).fill('A question')
    page.locator(SEND).click()
    page.wait_for_function(f"document.querySelector('{MODEL}').disabled", timeout=10000)
    assert 'Wait for the tutor to finish' in trigger.get_attribute('aria-description')
    assert 'Wait for the tutor to finish' in page.locator(f'{P} [data-part="model-reason"]').inner_text()
    page.wait_for_function(f"!document.querySelector('{MODEL}').disabled", timeout=15000)
    assert_clean(h, page)


# ---------- 7. keyboard path and ARIA ----------

def test_keyboard_path_escape_and_aria_for_the_composer(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    box = page.locator(BOX)
    label = page.evaluate(f"(() => {{ const b = document.querySelector('{BOX}'); return [b.labels[0].textContent, document.getElementById(b.getAttribute('aria-describedby')).dataset.part]; }})()")
    assert label == ['Message your tutor', 'composer-status']
    assert page.locator(f'{P} .lh-log').get_attribute('role') == 'log' and page.locator(f'{P} .lh-log').get_attribute('aria-live') == 'polite'
    assert page.locator(f'{P} [data-part="composer-status"]').get_attribute('aria-live') == 'polite'
    assert page.locator(f'{P} [data-part="send-state"]').get_attribute('role') == 'status'
    assert page.locator(SEND).get_attribute('aria-label') == 'Send message'
    box.fill('Typed so that Send is enabled')
    box.focus()
    active = "(() => { const a = document.activeElement; return a.dataset.part || a.localName; })()"
    page.keyboard.press('Tab')
    assert page.evaluate(active) == 'model'
    assert page.evaluate(f"getComputedStyle(document.querySelector('{MODEL}')).outlineStyle") != 'none', 'visible focus'
    # R17 K9 + Thinking effort: the thinking and mode pickers sit beside the model picker before Send.
    in_slot = f"!!document.activeElement.closest('{P} [data-part=composer-slot]') || ['mode', 'effort', 'attach'].includes(document.activeElement.dataset.part)"
    hops = 0
    page.keyboard.press('Tab')
    while page.evaluate(active) != 'send' and hops < 8:  # add-on buttons in the composer slot come between
        assert page.evaluate(in_slot), page.evaluate(active)
        hops += 1
        page.keyboard.press('Tab')
    assert page.evaluate(active) == 'send'
    for _ in range(hops + 2):
        page.keyboard.press('Shift+Tab')
    assert page.evaluate(active) == 'message'
    assert page.evaluate(f"getComputedStyle(document.querySelector('{P} .lh-composer-box')).outlineStyle") != 'none', 'the box shows focus'
    page.keyboard.press('Tab')
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    page.keyboard.press('Enter')
    trigger = page.locator(MODEL)
    assert trigger.get_attribute('aria-expanded') == 'true'
    assert page.evaluate(active) == 'model-list'
    desc = page.evaluate(f"document.querySelector('{P} [data-part=model-list]').getAttribute('aria-activedescendant')")
    assert page.evaluate(f"document.getElementById({json.dumps(desc)}).dataset.value") == '__course_default__'
    page.keyboard.press('Escape')
    assert trigger.get_attribute('aria-expanded') == 'false' and page.locator(f'{P} [data-part="model-pop"]').is_hidden()
    assert page.evaluate(active) == 'model', 'Escape returns focus to the picker'
    assert page.locator(BOX).count() == 1 and box.input_value() == 'Typed so that Send is enabled', 'Escape closed only the list'
    page.keyboard.press('ArrowDown')
    page.keyboard.press('End')
    page.keyboard.press('ArrowUp')
    page.keyboard.press('Enter')
    page.wait_for_selector(f'{P} [data-part="composer-status"]:has-text("now answers with Fast model")')
    assert page.evaluate(active) == 'model'
    page.locator(BOX).focus()
    page.keyboard.press('Enter')
    page.wait_for_function(f"document.querySelector('{P} [data-part=composer]').dataset.mode === 'stop'", timeout=10000)
    assert 'now Stop' in page.locator(f'{P} [data-part="send-state"]').inner_text()
    page.wait_for_function(f"document.querySelector('{P} [data-part=composer]').dataset.mode === 'send'", timeout=15000)
    assert page.locator(f'{P} [data-part="send-state"]').inner_text() == 'Send is available again.'
    assert_clean(h, page)


# ---------- 8. the add-on hook contract ----------

def test_the_hook_contract_ctx_slots_append_card_and_on_reply_with_offers(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'offers': OFFERS}, hooks=True)
    page.wait_for_function("window.__hooks && window.__hooks.mounts.length === 3")
    assert page.evaluate('window.__hooks.mounts') == ['create', 'offers', 'pack']
    shape = page.evaluate("""(() => { const c = window.__hooks.ctxs[0];
      return {keys: Object.keys(c).sort(), session: Object.keys(c.session).sort(), root: !!c.root.querySelector('.lh-tutor'), win: c.win === window,
        api: typeof c.api.get === 'function' && typeof c.api.post === 'function', course: c.courseId, section: c.sectionId, title: c.sectionTitle,
        slot: c.session.slot, phase: c.session.state().phase, canSend: c.session.canSend(),
        composer: !!c.composerSlot.closest('[data-part=composer] .lh-composer-bar'), footer: !!c.headerSlot.closest('.lh-chat-controls'),
        settings: c.settingsSlot.closest('[role=dialog]').getAttribute('aria-label'), frozen: Object.isFrozen(c)}; })()""")
    assert shape == {'keys': sorted(['root', 'win', 'api', 'courseId', 'courseTitle', 'unitId', 'sectionId', 'sectionTitle', 'session', 'composerSlot', 'headerSlot',
                                     'settingsSlot', 'appendCard', 'onReply', 'dialog', 'toast']),
                     # The session the Create card is handed: the conversation controls, plus the whole
                     # model part (state, list, switch, subscription, busy) because that card shows the
                     # live model and lets the learner change it -- a session with only `state` rendered
                     # the row and made its switch do nothing (fixed 2026-10-13, and pinned by
                     # tests/ui/test_h2_create_ui.py::test_a_session_that_cannot_switch_the_model_hides_the_row).
                     'session': ['busy', 'canSend', 'fill', 'loadModels', 'send', 'setModel', 'slot',
                                 'state', 'subscribe'], 'root': True, 'win': True, 'api': True,
                     'course': 'math-analysis', 'section': 'sec-1-3', 'title': 'Convergence tests', 'slot': SLOT1, 'phase': 'ready',
                     'canSend': True, 'composer': True, 'footer': True, 'settings': 'Tutor settings', 'frozen': True}
    assert page.locator(f'{P} [data-part="composer-slot"] [data-fake="create"]').count() == 1
    assert page.locator(f'{P} [data-part="header-slot"] [data-fake="pack"]').count() == 1
    # settingsSlot is inside the popover the "Tutor settings" button opens; Escape closes it.
    settings = page.locator(f'{P} [data-part="tutor-settings-button"]')
    assert page.locator(f'{P} [data-part="tutor-settings"]').is_hidden()
    settings.click()
    assert settings.get_attribute('aria-expanded') == 'true' and page.locator(f'{P} [data-fake="pack-setting"]').is_visible()
    page.keyboard.press('Escape')
    assert settings.get_attribute('aria-expanded') == 'false' and page.locator(f'{P} [data-part="tutor-settings"]').is_hidden()
    assert page.evaluate("document.activeElement.dataset.part") == 'tutor-settings-button'
    assert page.evaluate('window.__hooks.replies') == [], 'the reply already there at open is not announced'
    # appendCard: after the newest row, and it stays there as the conversation goes on.
    page.locator(f'{P} [data-fake="create"]').click()
    assert page.evaluate("window.__hooks.lastCard && window.__hooks.lastCard.dataset.part") == 'tutor-card'
    page.locator(BOX).fill('Make it simpler')
    page.locator(SEND).click()
    page.wait_for_function("window.__hooks.replies.length === 1", timeout=15000)
    order = page.evaluate(f"Array.from(document.querySelectorAll('{P} .lh-log > li:not([hidden])')).map(li => li.dataset.role || li.className)")
    assert order == ['user', 'assistant', 'card', 'user', 'assistant'], order
    reply = page.evaluate('window.__hooks.replies[0]')
    assert reply == {'text': 'Plain answer about the ratio test.', 'offers': OFFERS, 'engine': 'markdown', 'extra': 'kept', 'html': True,
                     'isBubble': True, 'inLog': True, 'slot': SLOT1}, reply
    page.wait_for_timeout(1800)  # more polls and re-renders: still once
    assert len(page.evaluate('window.__hooks.replies')) == 1
    # session.fill and session.send
    page.evaluate("window.__hooks.ctxs[0].session.fill('Filled by an add-on')")
    assert page.locator(BOX).input_value() == 'Filled by an add-on'
    assert page.evaluate("window.__hooks.ctxs[0].session.send('Sent by an add-on')") is True
    page.wait_for_function("window.__h1.S.sends.includes('Sent by an add-on')")
    assert page.locator(BOX).input_value() == 'Filled by an add-on', 'send leaves the box alone'
    page.wait_for_function("window.__hooks.replies.length === 2", timeout=15000)
    # Another conversation: every add-on is destroyed, the slots emptied, and a new ctx mounted.
    page.locator(f'{P} [data-part="history"] .lh-history-open').nth(1).click()
    page.wait_for_selector(f'{P} .lh-msg.me:has-text("Older question about sequences")', timeout=10000)
    page.wait_for_function("window.__hooks.mounts.length === 6")
    assert page.evaluate('window.__hooks.destroys') == ['pack', 'offers', 'create']
    assert page.evaluate('window.__hooks.ctxs[1].session.slot') == SLOT0
    assert page.locator(f'{P} [data-fake="create"]').count() == 1 and page.locator(f'{P} [data-fake="pack"]').count() == 1
    assert page.locator(f'{P} .fake-card').count() == 0, 'cards belong to their conversation'
    stale = page.evaluate("(async () => [window.__hooks.ctxs[0].appendCard(document.createElement('div')), await window.__hooks.ctxs[0].session.send('late'), window.__hooks.ctxs[0].session.canSend()])()")
    assert stale == [None, False, False], 'a destroyed ctx cannot act'
    assert_clean(h, page)


def test_a_failing_add_on_is_left_out_and_the_tutor_still_works(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'packThrows': True}, hooks=True)
    page.wait_for_function("window.__hooks && window.__hooks.mounts.length === 3")
    assert page.evaluate("document.querySelector('.lh-app [data-hook-error], [data-hook-error]').dataset.hookError") == 'pack'
    assert page.locator(f'{P} [data-fake="create"]').count() == 1
    page.locator(BOX).fill('Still there?')
    page.locator(SEND).click()
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor').length === 2", timeout=15000)
    assert any('pack add-on failed' in line for line in h.console)
    assert_clean(h, page)


def test_a_stopped_reply_is_not_announced_to_on_reply(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'longTurn': True, 'offers': OFFERS}, hooks=True)
    page.wait_for_function("window.__hooks && window.__hooks.mounts.length === 3")
    page.locator(BOX).fill('Long one')
    page.locator(SEND).click()
    page.wait_for_selector(f'{P} .lh-bubble[data-streaming]', timeout=15000)
    page.locator(STOP).click()
    page.wait_for_selector(f'{P} .lh-msg.tutor[data-stopped="true"]', timeout=10000)
    page.wait_for_timeout(1800)
    assert page.evaluate('window.__hooks.replies') == []
    assert_clean(h, page)


# ---------- 9. screenshots, light and dark ----------

@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_h1_composer_screenshots(harness, tmp_path, shots_dir, theme):
    h, page = boot(harness, tmp_path, {'longTurn': True}, viewport=(1280, 1100), color_scheme=theme)
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    assert page.evaluate("document.querySelector('.lh-app').dataset.theme") == theme
    chat = page.locator(f'{P} .lh-chat')
    page.mouse.move(0, 0)
    shot = lambda name: (chat.screenshot(path=str(shots_dir / f'h1-{name}-{theme}.png')), shots_dir / f'h1-{name}-{theme}.png')[1]
    out = [shot('idle')]
    page.locator(BOX).fill('Why does the ratio test say nothing when L = 1?\nFor example the harmonic series and 1/n².\n'
                           'Both have L = 1, but one diverges and one converges.\nHow do I decide then?')
    page.locator(BOX).focus()
    out.append(shot('typing'))
    page.locator(MODEL).click()
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    page.keyboard.press('ArrowDown')
    out.append(shot('dropdown'))
    page.keyboard.press('Escape')
    page.locator(SEND).click()
    page.wait_for_function(f"(() => {{ const b = document.querySelector('{P} .lh-bubble[data-streaming]'); return b && b.innerText.length > 120; }})()", timeout=15000)
    page.evaluate(f"(() => {{ const l = document.querySelector('{P} .lh-log'); l.scrollTop = l.scrollHeight; }})()")
    assert page.locator(STOP).is_visible()
    out.append(shot('streaming'))
    for p in out:
        assert p.stat().st_size > 15000, p
    assert_clean(h, page)


def test_tutor_previews_and_sends_the_original_pasted_formula(harness, tmp_path):
    h, page = boot(harness, tmp_path, viewport=(390, 844))
    original = r"Explain \[\boxed{|x-1|\leq 2}\]"
    box = page.locator(BOX)
    box.fill(original)
    preview = page.locator(f'{P} [data-part="math-preview"]')
    preview.wait_for(state="visible")
    assert box.input_value() == original
    assert send_count(page) == 0
    box.press("Enter")
    page.wait_for_function("window.__h1.S.sends.length === 1")
    assert page.evaluate("window.__h1.S.sends") == [original]
    preview.wait_for(state="hidden")
    page.locator(f'{P} .lh-msg.me .lh-learner-formula').last.wait_for()
    box.fill(r"`\[literal code\]`")
    page.wait_for_timeout(230)
    assert preview.is_hidden()
    assert_clean(h, page)
