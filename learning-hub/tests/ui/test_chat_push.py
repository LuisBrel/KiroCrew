"""R15 G7 push for the tutor chat (Option B, conductor ruling).

ui/index.mjs feature-detects the SDK's useAppEvents and turns chat_chunk / chat_done for the app's own slots
into a window event 'learning-hub:slot-activity' carrying ONLY the slot id. ui/app/chat.mjs then brings that
session's next slot read forward (one in flight, at least PUSH_MIN_GAP_MS apart). Reply text still comes only
from the browser-session slot read; with no useAppEvents the 1.5 s / 5 s polling is unchanged.
"""
import json
import pathlib
import re

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui'
HARNESS_DIR = pathlib.Path(__file__).resolve().parent / 'harness'
PUSH_PAGE = HARNESS_DIR / 'push.html'
HASH = '#/math-analysis/unit-1/sec-1-2/tutor'
SLOT = 'learning-math-analysis-session-1'
CREDENTIAL = re.compile(r'Bearer\s|[?&](?:token|access_token)=|mc_token|[Aa]uthorization|eyJ[A-Za-z0-9_-]{8,}\.|SENTINEL-CRED')
CFG = {'mode': 'host', 'fixtures': ['shell', 'reader']}


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps((LH / rel).resolve().as_uri())};" for name, rel in pairs)


# ---------- static: the adapter and the session agree, and nothing but a slot id travels ----------

def test_adapter_feature_detects_use_app_events_and_forwards_only_the_slot_id():
    text = (UI / 'index.mjs').read_text(encoding='utf-8')
    chat = (UI / 'app' / 'chat.mjs').read_text(encoding='utf-8')
    manifest = json.loads((LH / 'app.json').read_text(encoding='utf-8'))
    assert set(manifest['permissions']['events']) >= {'chat_chunk', 'chat_thinking', 'chat_done'}
    assert "import * as sdk from '@kirocrew/app-sdk';" in text
    assert "typeof sdk.useAppEvents === 'function' ? sdk.useAppEvents : null" in text
    assert "const PUSH_EVENTS = ['chat_chunk', 'chat_thinking', 'chat_done'];" in text
    name = re.search(r"const SLOT_ACTIVITY_EVENT = '([^']+)';", text).group(1)
    assert name == re.search(r"export const SLOT_ACTIVITY_EVENT = '([^']+)';", chat).group(1) == 'learning-hub:slot-activity'
    assert 'new CustomEvent(SLOT_ACTIVITY_EVENT, {detail: {slot, type}})' in text
    forward = re.search(r'function forwardSlotActivity\(type, data\) \{(.*?)\n\}', text, re.S).group(1)
    assert 'content' not in forward and 'text' not in forward, 'no reply text is read or forwarded'
    for src in (text, chat):
        assert not CREDENTIAL.search(src)
        assert 'fetch(' not in src and 'WebSocket' not in src and 'document.cookie' not in src


# ---------- the session under node: one throttled read, foreign ignored, polling unchanged ----------

SESSION = r"""
const sent = [];
const win = new EventTarget();
win.setTimeout = (f, ms) => setTimeout(f, ms); win.clearTimeout = id => clearTimeout(id);
let reads = 0;
const api = {
  get: async path => { if (path.startsWith('/api/chat/slots/')) reads += 1; return {messages: [{role: 'user', content: 'Q', seq: 1}, {role: 'assistant', content: 'A', seq: 2}], running: false}; },
  post: async (path, body) => { sent.push([path, body]); return path.endsWith('/resume') && path.includes('/tutor/') ? {slot_key: 'learning-x-session-1', session_id: 'session-1'} : {session_id: 'session-1'}; },
  course: async () => ({}),
};
const wait = ms => new Promise(r => setTimeout(r, ms));
const fire = (w, slot) => w.dispatchEvent(new CustomEvent(c.SLOT_ACTIVITY_EVENT, {detail: slot === undefined ? {} : {slot}}));
const out = {consts: [c.POLL_ACTIVE_MS, c.POLL_IDLE_MS, c.PUSH_MIN_GAP_MS]};
const s = c.createChatSession({api, courseId: 'x', win});
s.setActive(true);
await wait(60);
out.afterBind = reads;
fire(win, 'learning-x-session-1'); await wait(60); out.afterOne = reads;
for (let i = 0; i < 25; i += 1) fire(win, 'learning-x-session-1');
await wait(120); out.burstEarly = reads;
await wait(320); out.burstLate = reads;
fire(win, 'learning-y-session-9'); fire(win, undefined); fire(win, 42); await wait(400); out.foreign = reads;
s.dispose(); fire(win, 'learning-x-session-1'); await wait(400); out.afterDispose = reads;
// a window with no addEventListener (older host page): the session still binds and polls
const bare = {setTimeout: (f, ms) => setTimeout(f, ms), clearTimeout: id => clearTimeout(id)};
reads = 0;
const s2 = c.createChatSession({api, courseId: 'x', win: bare});
s2.setActive(true); await wait(60); out.bare = [reads, s2.state().phase]; s2.dispose();
console.log(JSON.stringify(out));
"""


def test_session_reads_once_per_push_for_its_own_slot_only(run_node):
    out = run_node(imports(('c', 'ui/app/chat.mjs')) + SESSION, timeout=60)
    assert out['consts'] == [1500, 5000, 250], 'polling rates unchanged'
    assert out['afterBind'] == 1
    assert out['afterOne'] == 2, 'a push for the own slot brings one read forward'
    assert out['burstEarly'] == 2 and out['burstLate'] == 3, '25 pushes inside the gap make exactly one more read, after 250 ms'
    assert out['foreign'] == 3, 'another slot, no slot or a non-string slot never triggers a read'
    assert out['afterDispose'] == 3, 'a disposed session stops listening'
    assert out['bare'] == [1, 'ready']



# ---------- Chromium: the real adapter in host mode, with and without useAppEvents ----------

def open_page(harness, page_path):
    h = harness()
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(CFG) + ';')
    h.page.goto(page_path.as_uri() + '#/math-analysis/unit-1/sec-1-2/study', timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    h.page.locator('#lh-tab-tutor').click()
    h.page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble[data-render]')
    return h, h.page


def emit(pg, kind, data):
    return pg.evaluate(f"(() => {{ window.__lhPush.emit({json.dumps(kind)}, {json.dumps(data)}); return performance.now(); }})()")


def reads(pg):
    return pg.evaluate('window.__slotReads.slice()')


def assert_no_credential_and_clean(h, pg, secret=None):
    calls = pg.evaluate('window.__lhApi.calls')
    assert calls and not any(CREDENTIAL.search(json.dumps(c)) for c in calls)
    assert all(o == {'redirect': 'error'} for o in pg.evaluate('window.__lhHost.options')), 'no header or option but redirect'
    if secret:
        assert secret not in pg.evaluate('document.body.innerText') and secret not in json.dumps(calls)
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_push_brings_one_throttled_read_forward_and_ignores_other_slots(harness):
    h, pg = open_page(harness, PUSH_PAGE)
    assert set(pg.evaluate('window.__lhPush.types()')) == {'chat_chunk', 'chat_thinking', 'chat_done'}
    start = reads(pg)
    assert len(start) >= 1
    t = emit(pg, 'chat_chunk', {'slot': SLOT, 'content': 'SECRET-CHUNK-TEXT'})
    pg.wait_for_function(f'window.__slotReads.length > {len(start)}', timeout=1500)
    now = reads(pg)
    assert now[len(start)] - t < 1000, 'the push read comes at once, not at the next 5 s idle poll'
    pg.wait_for_timeout(300)
    n1 = len(reads(pg))
    pg.evaluate(f"(() => {{ for (let i = 0; i < 30; i += 1) window.__lhPush.emit('chat_chunk', {{slot: {json.dumps(SLOT)}}}); }})()")
    pg.wait_for_timeout(700)
    assert len(reads(pg)) - n1 == 1, 'a burst of 30 chunks in one tick makes exactly one read'
    for _ in range(12):  # chunks spread over time: still at most one read per PUSH_MIN_GAP_MS
        emit(pg, 'chat_chunk', {'slot': SLOT})
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(400)
    spread = reads(pg)[n1:]
    assert len(spread) >= 2 and all(b - a >= 240 for a, b in zip(spread, spread[1:])), spread
    n2 = len(reads(pg))
    emit(pg, 'chat_chunk', {'slot': 'learning-other-course-session-9'})
    emit(pg, 'chat_done', {})
    emit(pg, 'chat_chunk', {'slot': '<img src=x onerror=alert(1)>'})
    emit(pg, 'chat_done', {'content': 'no slot here'})
    pg.wait_for_timeout(600)
    assert len(reads(pg)) == n2, 'another slot, no slot or a malformed slot never triggers a read'
    assert pg.evaluate('performance.now() - window.__slotReads[0]') < 4900, 'all counts were taken inside the poll-free window'
    keys = pg.evaluate('window.__activity')
    assert keys and all(k == ['slot', 'type'] for k in keys), 'the window event carries the slot id and event type'
    assert_no_credential_and_clean(h, pg, secret='SECRET-CHUNK-TEXT')


def test_push_lands_a_streaming_reply_sooner_through_the_same_slot_read(harness):
    h, pg = open_page(harness, PUSH_PAGE)
    pg.locator('#lh-panel-tutor textarea').fill('Why does the partial sum approach 2?')
    pg.locator('#lh-panel-tutor button[type="submit"]').click()
    pg.wait_for_selector('#lh-panel-tutor .lh-bubble[data-streaming]', timeout=5000)
    before = len(reads(pg))
    t = emit(pg, 'chat_done', {'slot': SLOT})
    pg.wait_for_function("document.querySelector('#lh-panel-tutor').innerText.includes('I also made you two exercises below')",
                         timeout=1400)
    after = reads(pg)
    assert len(after) == before + 1 and after[before] - t < 1000 and after[before] - after[before - 1] < 1400, \
        'the final reply came from the pushed read, before the 1.5 s active poll'
    assert pg.locator('#lh-panel-tutor .lh-bubble[data-streaming]').count() == 0
    assert_no_credential_and_clean(h, pg)


def test_without_use_app_events_polling_is_unchanged(harness):
    """The stock harness SDK has no useAppEvents: no window event, and the reply still arrives by polling."""
    h = harness()
    pg = h.open(CFG, '#/math-analysis/unit-1/sec-1-2/study')
    seen = pg.evaluate("(() => { window.__acts = 0; window.addEventListener('learning-hub:slot-activity', () => { window.__acts += 1; }); return true; })()")
    assert seen
    pg.locator('#lh-tab-tutor').click()
    pg.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble[data-render]')
    pg.locator('#lh-panel-tutor textarea').fill('Why does the partial sum approach 2?')
    pg.locator('#lh-panel-tutor button[type="submit"]').click()
    pg.wait_for_function("document.querySelector('#lh-panel-tutor').innerText.includes('I also made you two exercises below')",
                         timeout=6000)
    slot_reads = [c for c in pg.evaluate('window.__lhApi.calls') if c['path'].startswith('/api/chat/slots/')]
    assert len(slot_reads) >= 3, 'bind read, then the active 1.5 s polls carried the turn'
    assert pg.evaluate('window.__acts') == 0
    assert h.non_file_requests() == [] and h.app_errors() == []
