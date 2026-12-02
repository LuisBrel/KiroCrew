"""R15 G4 tutor chat in Chromium: model picker, rich safe rendering, streaming, history, actions.

The page is built per test in a temp folder. It mounts the real app (ui/app/main.mjs) with an
in-page transport that answers from the shell, reader and practice harness fixtures (imported
read-only) plus this file's tutor fixture. POST /render goes to the REAL backend/render_bridge.py
through Playwright's expose_function, so replies show exactly what the app's renderer emits.
The transport records every call's method, path, body and any extra argument, so tests can
prove the app attaches no header, token or credential and calls only the routes it should.
"""
import json
import pathlib
import re
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
FIX = LH / 'tests' / 'ui' / 'harness' / 'fixtures'
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / 'backend'))
import render_bridge as rb  # noqa: E402

SLOT1 = 'learning-math-analysis-session-1'
HASH = '#/math-analysis/unit-1/sec-1-3/tutor'
FLOW = {'kind': 'flow', 'title': 'The ratio test', 'alt_text': 'Form the ratio, take the limit, compare with one.',
        'nodes': ['Form |a(n+1) / a(n)|', 'Take the limit L', 'Compare L with 1']}
REPLY = ('Here is the method as a picture:\n\n```visual\n' + json.dumps(FLOW) + '\n```\n\n'
         'The quantity to compute is\n\n\\[L = \\lim_{n\\to\\infty} \\left|\\frac{a_{n+1}}{a_n}\\right|\\]\n\n'
         '| L | Verdict |\n|---|---|\n| below 1 | converges |\n| above 1 | diverges |\n| equal to 1 | no verdict |\n\n'
         'In Python:\n\n```python\ndef ratio(a, n):\n    return abs(a(n + 1) / a(n))\n```\n\nSo for $a_n = \\frac{1}{2^n}$ the ratio is $\\frac{1}{2}$.')
CODE = 'def ratio(a, n):\n    return abs(a(n + 1) / a(n))'
CREDENTIAL = re.compile(r'Bearer\s|[?&](?:token|access_token)=|mc_token|[Aa]uthorization|eyJ[A-Za-z0-9_-]{8,}\.|SENTINEL-CRED')

CHAT_FIXTURE = r"""
const API = '/apps/learning-hub/api', GW = '/api/apps/learning-hub';
function fail(status, text) { const e = new Error(`HTTP ${status}: ${text}`); e.status = status; throw e; }
const dec = s => decodeURIComponent(s);
const AGENT = 'learning-hub--math-analysis';
export function makeChat(practice) {
  const cfg = window.__chatCfg || {};
  const S = {
    noModel: !!cfg.noModel, defaultModel: cfg.defaultModel || 'model-default',
    hostFail: cfg.hostFail || 0, gwFail: cfg.gwFail || 0,
    models: [{model_name: 'auto', display_name: 'Auto'}, {model_name: 'auto:jev', display_name: 'Auto (Jev)'},
      {model_name: 'model-default', display_name: 'Default model', description: 'Configured default'},
      {model_name: 'model-fast', display_name: 'Fast model'}, {model_name: 'model-deep', display_name: 'Deep model'},
      {model_name: 'provider::other', display_name: 'Qualified'}, {model_name: '<b>x</b>', display_name: 'Bad'},
      ...(cfg.hostModels || [])],
    localModels: cfg.localModels || [], localAliases: cfg.localAliases || {},
    unavailableLocalModels: cfg.unavailableLocalModels || [], supervisorOnlyIds: cfg.supervisorOnlyIds || [],
    sessions: [
      {id: 'session-1', topic_id: 'sec-1-3', title: 'Continue learning', started_at: '2026-10-01T17:00:00Z', slot_key: 'learning-math-analysis-session-1', agent: AGENT},
      {id: 'session-0', topic_id: 'sec-1-1', title: 'Continue learning', started_at: '2026-09-28T17:00:00Z', slot_key: 'learning-math-analysis-session-0', agent: AGENT},
      {id: 'session-x', topic_id: 'sec-1-2', title: 'Never opened', started_at: '2026-09-20T17:00:00Z'}],
    slots: {
      'learning-math-analysis-session-1': {messages: cfg.initialRows || [{role: 'user', content: 'What is the ratio test?', seq: 1},
        {role: 'assistant', content: cfg.firstReply || 'The **ratio test** compares $|a_{n+1}/a_n|$ with 1.', seq: 2}], running: false, turn: null},
      'learning-math-analysis-session-0': {messages: [{role: 'user', content: 'Older question about sequences', seq: 1},
        {role: 'assistant', content: 'An older answer about $a_n \\to 0$.', seq: 2}], running: false, turn: null}},
    slotModels: {}, slotModes: {}, picks: {}, antigravityEffort: {}, reply: cfg.reply || 'Plain answer.', hostileRender: cfg.hostileRender || null,
    approval: cfg.approval || null, approvalCalls: [],
  };
  const slot = k => S.slots[k] || (S.slots[k] = {messages: [], running: false, turn: null});
  function effortFields(key, model) {
    const row = S.localModels.find(x => x.model_name === model && x.transport === 'antigravity-cli');
    return row ? {effort_supported: true, effort_levels: row.effort_levels,
      reasoning_effort: S.antigravityEffort[key] || '', default_reasoning_effort: row.default_reasoning_effort}
      : (cfg.nativeEffort || {});
  }
  function advance(st) {
    if (!st.turn) return;
    st.turn.reads += 1;
    const r = st.turn.reply;
    if (st.turn.reads === 1) { st.running = true; return; }
    const last = st.messages[st.messages.length - 1];
    if (st.turn.reads <= 3) {
      const part = r.slice(0, Math.max(10, Math.floor(r.length * (st.turn.reads - 1) / 4)));
      if (last.role === 'streaming') last.content = part; else st.messages.push({role: 'streaming', content: part, seq: st.messages.length + 1});
      return;
    }
    last.role = 'assistant'; last.content = r; st.running = false; st.turn = null;
  }
  const detail = () => ({...practice.mathDetail(), sessions: S.sessions, artifacts: [],
    progress: {...practice.mathDetail().progress, current_topic: 'Convergence tests'}});
  const routes = [
    {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis$`), handle: detail},
    {method: 'POST', pattern: new RegExp(`^${API}/courses/math-analysis/resume$`), handle: (m, b) => {
      if (b.session_id && !S.sessions.some(x => x.id === b.session_id)) fail(400, 'Session does not belong to this course');
      const match = b.topic_id && S.sessions.find(x => x.topic_id === b.topic_id && x.slot_key);
      return {session_id: b.session_id || match?.id || 'session-1', checkpoint: {}}; }},
    {method: 'POST', pattern: new RegExp(`^${API}/courses/math-analysis/sessions$`), handle: (m, b) => {
      const session = {id: 'session-new', topic_id: b.topic_id, title: b.title, guide_location: b.guide_location, carry_context: b.carry_context, started_at: '2026-10-02T09:00:00Z'};
      S.sessions.unshift(session); return {session}; }},
    {method: 'POST', pattern: new RegExp(`^${API}/courses/math-analysis/sessions/(session-[a-z0-9]+)/title$`), handle: (m, b) => {
      const s = S.sessions.find(x => x.id === m[1]); if (!s) fail(400, 'Session does not belong to this course');
      s.title = b.title; s.tutor_title_edited = true; return {session: s}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/resume$`), handle: (m, b) => {
      const s = S.sessions.find(x => x.id === b.session_id); if (!s) fail(409, 'Session does not belong to this course');
      s.slot_key = `learning-math-analysis-${s.id}`; s.agent = AGENT; slot(s.slot_key);
      const out = {slot_key: s.slot_key, session_id: s.id, agent: AGENT, status: cfg.readOnly ? 'history' : 'ready', carry_context: s.carry_context,
        mode: S.slotModes[s.slot_key] || 'auto'};
      const model = S.picks[s.slot_key] || S.slotModels[s.slot_key] || S.defaultModel;
      if (!S.noModel) Object.assign(out, {model,
        default_model: S.defaultModel, host_model: S.slotModels[s.slot_key] || S.defaultModel,
        local_models: S.localModels, local_model_aliases: S.localAliases, supervisor_only_model_ids: S.supervisorOnlyIds,
        ...effortFields(s.slot_key, model)});
      return out; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/mode$`), handle: (m, b) => {
      S.slotModes[b.slot_key] = b.mode; return {mode: b.mode}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/send$`), handle: (m, b) => {
      const st = slot(b.slot_key); if (st.turn || st.running) fail(409, 'Tutor is responding');
      st.messages.push({role: 'user', content: b.message, seq: st.messages.length + 1});
      st.turn = {reads: 0, reply: S.reply}; return {status: 'started', slot_key: b.slot_key}; }},
    {method: 'GET', pattern: /^\/api\/chat\/slots$/, handle: () => Object.keys(S.slots).map(key => ({
      key, pending_approval: !!S.approval, pending_approval_info: S.approval}))},
    {method: 'GET', pattern: /^\/api\/chat\/slots\/([^/?]+)\?limit=200$/, handle: m => {
      const st = slot(dec(m[1]));
      if (!cfg.manualStream) advance(st);
      return {messages: st.messages.map(x => ({...x})), running: st.running, has_more: false, next_before: 0,
        reasoning_effort: cfg.nativeEffort?.reasoning_effort}; }},
    {method: 'POST', pattern: /^\/api\/chat\/slots\/([^/?]+)\/approve$/, handle: (m, b) => {
      if (!S.approval) fail(409, 'no pending approval');
      S.approvalCalls.push({slot: dec(m[1]), body: b});
      if (b.origin !== 'native' || b.request_id !== S.approval.request_id || b.request_mid !== S.approval.request_mid) fail(400, 'invalid approval target');
      S.approval = null; return {ok: true}; }},
    {method: 'GET', pattern: /^\/api\/models$/, handle: () => S.models},
    {method: 'GET', pattern: new RegExp(`^${GW}/tutor/math-analysis/models$`), handle: () => ({
      local_models: S.localModels, local_model_aliases: S.localAliases,
      unavailable_local_models: S.unavailableLocalModels, supervisor_only_model_ids: S.supervisorOnlyIds})},
    {method: 'POST', pattern: /^\/api\/chat\/slots\/([^/?]+)\/model$/, handle: (m, b) => {
      if (S.hostFail) { const s = S.hostFail; S.hostFail = 0; fail(s, 'Host refused'); }
      if (!S.models.some(x => x.model_name === b.model)) fail(400, 'not a listed model');
      S.slotModels[dec(m[1])] = b.model; return {model: b.model}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/model$`), handle: (m, b) => {
      if (S.gwFail) fail(S.gwFail, 'blocked');
      const target = b.model || S.defaultModel;
      if (target.startsWith('localmlx/') || target.startsWith('antigravity-cli::')) {
        if (!S.localModels.some(m => m.model_name === target && !m.disabled)) fail(409, 'absent local model');
      } else if ((S.slotModels[b.slot_key] || S.defaultModel) !== target) fail(409, 'switch first');
      S.picks[b.slot_key] = b.model; return {status: 'ready', model: target, default_model: S.defaultModel,
        ...effortFields(b.slot_key, target)}; }},
    {method: 'POST', pattern: new RegExp(`^${GW}/tutor/math-analysis/effort$`), handle: (m, b) => {
      const model = S.picks[b.slot_key];
      const fields = effortFields(b.slot_key, model);
      if (!model?.startsWith('antigravity-cli::') || (b.reasoning_effort && !fields.effort_levels.includes(b.reasoning_effort))) fail(409, 'invalid effort');
      S.antigravityEffort[b.slot_key] = b.reasoning_effort;
      return {status: 'ready', ...effortFields(b.slot_key, model)}; }},
    {method: 'POST', pattern: new RegExp(`^${API}/render$`), handle: async (m, b) => (S.hostileRender
      ? {items: b.items.map(i => ({id: i.id, html: S.hostileRender, engine: 'markdown', truncated: false}))} : window.lhRender(b))},
  ];
  return {S, routes, advanceTurn: key => advance(slot(key))};
}
"""

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">
<title>G4 tutor chat</title><link rel="stylesheet" href="{css}"></head>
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
    if (m) return JSON.parse(JSON.stringify(await r.handle(m, body === undefined ? undefined : JSON.parse(JSON.stringify(body)), {{}}) ?? null));
  }}
  const e = new Error('HTTP 404: Unknown route'); e.status = 404; throw e;
}}
const transport = {{get: (path, ...extra) => answer('GET', path, undefined, extra), post: (path, body, ...extra) => answer('POST', path, body, extra)}};
window.__g4 = {{calls, S: chat.S, advanceTurn: chat.advanceTurn}};
const {{mountLearningHub}} = await import('{main}');
window.__lhHandle = mountLearningHub(document.getElementById('app'), {{api: transport, host: false}});
window.__lhReady = true;
</script></body></html>
"""


def boot(harness, tmp_path, cfg=None, hash_=HASH, viewport=(1440, 1000), color_scheme='light', init='', *,
         wait_for_reply=True, chat_fixture=CHAT_FIXTURE):
    (tmp_path / 'chat-fixture.mjs').write_text(chat_fixture, encoding='utf-8')
    page_file = tmp_path / 'chat.html'
    page_file.write_text(PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(),
                                     main=(LH / 'ui' / 'app' / 'main.mjs').as_uri()), encoding='utf-8')
    h = harness(viewport=viewport, color_scheme=color_scheme)
    page = h.page
    h.console = []
    page.on('console', lambda msg: h.console.append(msg.text))
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    # A host-held credential the app must never forward (it only ever uses the host transport).
    page.add_init_script("window.__hostCredential = 'SENTINEL-CRED-41c2'; window.__chatCfg = " + json.dumps(cfg or {}) + ';' + init)
    page.goto(page_file.as_uri() + hash_, timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    if wait_for_reply:
        page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble[data-render]', timeout=15000)
    return h, page


def calls(page, method=None, path_re=None):
    rows = page.evaluate('window.__g4.calls')
    return [c for c in rows if (method is None or c['method'] == method) and (path_re is None or re.search(path_re, c['path']))]


def assert_clean(h):
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_study_unit0_alias_focus_and_refreshed_readiness(harness, tmp_path):
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    overrides = r"""
window.__u0 = {reads: 0, confirmed: false};
const u0 = [
  {method: 'GET', pattern: /\/courses\/math-analysis\/outline$/, handle: () => ({course_id: 'math-analysis', units: [
    {id: 'unit-0-foundations', title: 'Foundations', sections: [{id: 'P0.1', title: 'Numbers'}, {id: 'P0.2', title: 'Fractions'}]}]})},
  {method: 'GET', pattern: /\/courses\/math-analysis\/study\/([^/?]+)$/, handle: m => {
    const id = decodeURIComponent(m[1]); window.__u0.reads++;
    if (!['P0.1', 'P0.1.place-value', 'old-place', 'P0.2'].includes(id)) { const e = new Error('missing'); e.status = 404; throw e; }
    const parent = id === 'P0.2' ? 'P0.2' : 'P0.1';
    return {state: 'ready', source: 'contract', section: {id: parent, unit_id: 'unit-0-foundations',
      readiness: {stage: 'recall', status: 'learning', independent_accuracy: window.__u0.confirmed ? 0.9 : null, target_accuracy: 0.8}},
      anchor: ['P0.1.place-value', 'old-place'].includes(id) ? 'P0.1.place-value' : null,
      html: `<p id="section-${parent}">Section ${parent}</p><p><a href="#local-target">Jump locally</a></p><h2 id="P0.1.place-value">Place value</h2><p id="local-target" tabindex="0">Local target</p>`, glossary: {}};
  }}
];
"""
    source = PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(),
                         main=(LH / 'ui' / 'app' / 'main.mjs').as_uri())
    source = source.replace('const table = [...chat.routes', overrides + '\nconst table = [...u0, ...chat.routes')
    page_file = tmp_path / 'unit0.html'
    page_file.write_text(source, encoding='utf-8')
    h = harness()
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.goto(page_file.as_uri() + '#/math-analysis/unit-0-foundations/P0.1.place-value/study')
    page.wait_for_function("document.activeElement.id === 'P0.1.place-value'")
    assert page.evaluate('location.hash').endswith('/P0.1/study')
    assert page.locator('[id="P0.1.place-value"]').get_attribute('tabindex') == '-1'
    assert 'Independent check pending' in page.locator('.u0-readiness-badge').inner_text()
    page.get_by_text('Jump locally').click()
    assert page.evaluate('document.activeElement.id') == 'local-target'
    assert page.locator('#local-target').get_attribute('tabindex') == '0'
    page.evaluate("window.__u0.confirmed = true; location.hash = '#/math-analysis/unit-0-foundations/P0.2/study'")
    page.wait_for_function("location.hash.endsWith('/P0.2/study') && document.getElementById('section-P0.2')")
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/old-place/study'")
    page.wait_for_function("location.hash.endsWith('/P0.1/study') && document.activeElement.id === 'P0.1.place-value'")
    assert 'Independent accuracy 90%' in page.locator('.u0-readiness-badge').inner_text()
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/P0.2/study'")
    page.wait_for_function("location.hash.endsWith('/P0.2/study') && document.getElementById('section-P0.2')")
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/old-place/study'")
    page.wait_for_function("location.hash.endsWith('/P0.1/study') && document.activeElement.id === 'P0.1.place-value'")
    assert 'Independent accuracy 90%' in page.locator('.u0-readiness-badge').inner_text()
    reads = page.evaluate('window.__u0.reads')
    page.evaluate("window.__u0.confirmed = false; location.hash = '#/math-analysis/unit-0-foundations/P0.1/home'")
    page.wait_for_function("location.hash.endsWith('/home')")
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/P0.1/study'")
    page.wait_for_function("n => window.__u0.reads > n && document.querySelector('.u0-readiness-badge')?.textContent.includes('Independent check pending')", arg=reads)
    assert_clean(h)


def test_study_refreshes_ordinary_html_metadata_and_discards_failed_anchor(harness, tmp_path):
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    overrides = r"""
window.__refresh = {version: 1, fail: true};
const fresh = [
  {method: 'GET', pattern: /\/courses\/math-analysis\/outline$/, handle: () => ({course_id: 'math-analysis', units: [
    {id: 'unit-1', title: 'Unit', sections: [{id: 'sec-1-1', title: 'One'}, {id: 'sec-1-2', title: 'Two'}]}]})},
  {method: 'GET', pattern: /\/courses\/math-analysis\/study\/([^/?]+)$/, handle: m => {
    const id = decodeURIComponent(m[1]);
    if (id === 'sec-1-2' && window.__refresh.fail) { const e = new Error('failed'); e.status = 500; throw e; }
    return {state: 'ready', section: {id, readiness: {stage: 'recall', status: 'in_progress',
      independent_accuracy: window.__refresh.version / 10, target_accuracy: 0.9}},
      html: window.__refresh.version === 3 && id === 'sec-1-1' ? '' : `<p id="version">Version ${window.__refresh.version}</p>${id === "sec-1-1" ? '<a href="#sec-1-2">Go to 1.2</a>' : '<p id="sec-1-2" tabindex="0">Target</p>'}`, glossary: {}};
  }}
];
"""
    source = PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(), main=(LH / 'ui' / 'app' / 'main.mjs').as_uri())
    source = source.replace('const table = [...chat.routes', overrides + '\nconst table = [...fresh, ...chat.routes')
    page_file = tmp_path / 'refresh.html'
    page_file.write_text(source, encoding='utf-8')
    h = harness()
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.goto(page_file.as_uri() + '#/math-analysis/unit-1/sec-1-1/study')
    page.wait_for_selector('#version')
    assert '10%' in page.locator('.u0-readiness-badge').inner_text()
    page.evaluate("window.__refresh.version = 2")
    page.get_by_text("Go to 1.2").click()
    page.get_by_text('This section could not open').wait_for()
    page.evaluate("window.__refresh.fail = false; location.hash = '#/math-analysis/unit-1/sec-1-1/study'")
    page.wait_for_function("document.querySelector('#version')?.textContent === 'Version 2'")
    assert '20%' in page.locator('.u0-readiness-badge').inner_text()
    page.evaluate("location.hash = '#/math-analysis/unit-1/sec-1-2/study'")
    page.wait_for_selector('#sec-1-2')
    assert page.locator('#sec-1-2').get_attribute('tabindex') == '0'
    assert page.evaluate("document.activeElement.id") != 'sec-1-2'
    page.evaluate("window.__refresh.version = 3; location.hash = '#/math-analysis/unit-1/sec-1-1/study'")
    page.wait_for_function("document.querySelector('.u0-readiness-badge')?.textContent.includes('30%')")
    assert page.locator('#version').count() == 0
    assert_clean(h)


@pytest.mark.parametrize('missing', ['null', 'omitted'])
def test_study_does_not_reuse_html_when_response_has_no_html(harness, tmp_path, missing):
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    overrides = r"""
window.__missing = false;
const fresh = [
  {method: 'GET', pattern: /\/courses\/math-analysis\/outline$/, handle: () => ({course_id: 'math-analysis', units: [
    {id: 'unit-1', title: 'Unit', sections: [{id: 'sec-1-1', title: 'One'}, {id: 'sec-1-2', title: 'Two'}]}]})},
  {method: 'GET', pattern: /\/courses\/math-analysis\/study\/([^/?]+)$/, handle: m => {
    const id = decodeURIComponent(m[1]);
    const result = {state: 'ready', section: {id}, glossary: {}};
    if (!window.__missing || id !== 'sec-1-1') result.html = `<p id="lesson-${id}">Lesson</p>`;
    else if (window.__missing === 'null') result.html = null;
    return result;
  }}
];
"""
    source = PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(), main=(LH / 'ui' / 'app' / 'main.mjs').as_uri())
    source = source.replace('const table = [...chat.routes', overrides + '\nconst table = [...fresh, ...chat.routes')
    page_file = tmp_path / 'missing.html'
    page_file.write_text(source, encoding='utf-8')
    h = harness()
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.goto(page_file.as_uri() + '#/math-analysis/unit-1/sec-1-1/study')
    page.wait_for_selector('#lesson-sec-1-1')
    page.evaluate("location.hash = '#/math-analysis/unit-1/sec-1-2/study'")
    page.wait_for_selector('#lesson-sec-1-2')
    page.evaluate("missing => { window.__missing = missing; location.hash = '#/math-analysis/unit-1/sec-1-1/study'; }", missing)
    page.get_by_text('This section is not ready to read yet').wait_for()
    assert page.locator('#lesson-sec-1-1').count() == 0
    assert_clean(h)


def test_study_hidden_anchor_falls_back_to_section_navigation(harness, tmp_path):
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    overrides = r"""
const fresh = [
  {method: 'GET', pattern: /\/courses\/math-analysis\/outline$/, handle: () => ({course_id: 'math-analysis', units: [
    {id: 'unit-1', title: 'Unit', sections: [{id: 'sec-1-1', title: 'One'}, {id: 'sec-1-2', title: 'Two'}]}]})},
  {method: 'GET', pattern: /\/courses\/math-analysis\/study\/([^/?]+)$/, handle: m => ({state: 'ready',
    section: {id: decodeURIComponent(m[1])}, glossary: {}, html: decodeURIComponent(m[1]) === 'sec-1-1'
      ? '<a href="#sec-1-2">Go to section</a><p id="sec-1-2">Hidden target</p>' : '<p id="second-lesson">Second lesson</p>'})}
];
"""
    source = PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(), main=(LH / 'ui' / 'app' / 'main.mjs').as_uri())
    source = source.replace('const table = [...chat.routes', overrides + '\nconst table = [...fresh, ...chat.routes')
    page_file = tmp_path / 'hidden.html'
    page_file.write_text(source, encoding='utf-8')
    h = harness()
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.goto(page_file.as_uri() + '#/math-analysis/unit-1/sec-1-1/study')
    page.locator('#sec-1-2').evaluate("el => { el.style.display = 'none'; }")
    page.get_by_text('Go to section').click()
    page.wait_for_selector('#second-lesson')
    assert page.evaluate('location.hash').endswith('/sec-1-2/study')
    assert_clean(h)


def test_study_readiness_from_real_confirmed_protocol(harness, tmp_path):
    import service
    config = tmp_path / 'config.json'
    config.write_text(json.dumps({'protocol_root': str(LH / 'learning-protocol'), 'state_root': str(tmp_path / 'state')}))
    hub, _ = service.load_hub(config)
    course, topic = 'math-analysis', 'P0.1'
    hub.initialize(course, 'learner')
    session = service.call(hub, course, 'start_session', {'topic_id': topic, 'title': 'Foundation'})['session']['id']
    ids = [service.call(hub, course, 'record_attempt', {'session_id': session, 'topic_id': topic,
           'learner_output': 'Answer', 'result': 'pass', 'support_used': []})['attempt']['id'] for _ in range(2)]
    def study():
        return rb.dispatch_render(hub, 'GET', ['courses', course, 'study', topic], {}, '')
    assert study()['section']['readiness']['status'] == 'needs_independent_check'
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_FIXTURE, encoding='utf-8')
    overrides = r"""
const live = [
 {method: 'GET', pattern: /\/courses\/math-analysis\/outline$/, handle: () => ({course_id:'math-analysis', units:[{id:'unit-0-foundations', title:'Foundations', sections:[{id:'P0.1', title:'Numbers'}]}]})},
 {method: 'GET', pattern: /\/courses\/math-analysis\/study\/P0\.1$/, handle: () => window.lhStudy()}
];
"""
    source = PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(), main=(LH / 'ui' / 'app' / 'main.mjs').as_uri())
    source = source.replace('const table = [...chat.routes', overrides + '\nconst table = [...live, ...chat.routes')
    page_file = tmp_path / 'live.html'
    page_file.write_text(source, encoding='utf-8')
    h = harness()
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.expose_function('lhStudy', study)
    page.goto(page_file.as_uri() + '#/math-analysis/unit-0-foundations/P0.1/study')
    page.get_by_text('Independent check pending', exact=False).wait_for()
    for identifier in ids:
        service.call(hub, course, 'confirm_attempt', {'attempt_id': identifier})
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/P0.1/home'")
    page.wait_for_function("location.hash.endsWith('/home')")
    page.evaluate("location.hash = '#/math-analysis/unit-0-foundations/P0.1/study'")
    page.wait_for_function("document.querySelector('.u0-readiness-badge')?.textContent.includes('Independent accuracy 100%')")
    assert study()['section']['readiness']['status'] == 'ready'
    assert_clean(h)


def assert_no_credential(h, page):
    """No call carries an extra argument (headers, options) or a credential; nothing stored."""
    state = page.evaluate("({calls: window.__g4.calls, local: Object.entries(localStorage), session: Object.entries(sessionStorage), cookie: document.cookie})")
    assert all(c['extra'] == 0 for c in state['calls']), 'the app passed options/headers to the host transport'
    blob = json.dumps(state) + '\n'.join(h.console)
    assert CREDENTIAL.search(blob) is None, CREDENTIAL.search(blob)
    assert state['cookie'] == ''


def send(page, text):
    page.locator('#lh-panel-tutor textarea').fill(text)
    page.locator('#lh-panel-tutor button[type="submit"]').click()


# R16 H1: the picker moved into the composer bar as a listbox button (button[data-part=model] opening
# [data-part=model-list] [role=option]); these helpers keep G4's assertions on the new control.
MODEL = '#lh-panel-tutor button[data-part="model"]'
OPTS = "#lh-panel-tutor [data-part=model-list] [role=option]"


def model_select(page):
    sel = page.locator(MODEL)
    sel.wait_for()
    return sel


def options(page):
    return page.evaluate(f"Array.from(document.querySelectorAll('{OPTS}')).map(o => [o.dataset.value, o.textContent])")


def choose(page, value):
    """Open the picker and pick one model (G4's select_option on the old native select)."""
    page.locator(MODEL).click()
    page.locator(f'#lh-panel-tutor [data-part="model-list"] [role="option"][data-value="{value}"]').click()


def chosen(page):
    return page.locator(MODEL).get_attribute('data-value')


# ---------- tutor workspaces ----------

def test_guided_study_lives_inside_tutor_instead_of_a_global_tab(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    global_tabs = page.get_by_role('tablist', name='Learning modes').get_by_role('tab')
    assert 'Guided study' not in global_tabs.all_inner_texts()
    button = page.locator('#lh-panel-tutor [data-part="guided-study-button"]')
    assert button.get_by_text('Guided study').is_visible()
    button.click()
    page.wait_for_selector('#lh-panel-tutor [data-part="guided-tutor"] [data-part="journey-stage"]', timeout=10000)
    page.wait_for_selector('#lh-panel-tutor [data-part="guided-artifact"][data-aligned="true"]')
    page.wait_for_timeout(2600)
    assert button.get_attribute('aria-expanded') == 'true'
    artifact = page.locator('#lh-panel-tutor .lh-log > [data-part="guided-artifact"]')
    assert artifact.count() == 1
    assert artifact.bounding_box()['height'] > 200
    position = page.evaluate("""() => {
      const log = document.querySelector('#lh-panel-tutor .lh-log');
      const card = log.querySelector('[data-part="guided-artifact"]');
      const a = card.getBoundingClientRect(), l = log.getBoundingClientRect();
      return {top: a.top, logTop: l.top, scrollTop: log.scrollTop, offsetTop: card.offsetTop};
    }""")
    assert position['top'] >= position['logTop'] - 20 and position['top'] < position['logTop'] + 90, (
        'opening the loop shows its heading and phase map, not its final summary', position)
    assert page.locator('#lh-panel-tutor textarea').is_visible()
    assert page.locator('#lh-panel-tutor textarea').bounding_box()['y'] + page.locator(
        '#lh-panel-tutor textarea').bounding_box()['height'] <= 1000
    assert_clean(h)


def test_switching_from_guided_study_back_to_tutor_keeps_the_chat_active(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    button = page.locator('#lh-panel-tutor [data-part="guided-study-button"]')
    button.click()
    page.wait_for_selector('#lh-panel-tutor [data-part="guided-tutor"] [data-part="journey-stage"]', timeout=10000)
    button.click()
    assert page.locator('#lh-panel-tutor [data-part="guided-artifact"]').count() == 0
    assert page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble[data-render]').count() == 1

    send(page, 'Can we keep going after the Study Loop?')
    page.wait_for_function("""Array.from(document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor .lh-bubble'))
      .some(node => node.textContent.includes('Plain answer.'))""", timeout=15000)
    assert 'Plain answer.' in page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble').last.inner_text()
    assert_clean(h)


def test_stale_stored_guided_flag_does_not_reopen_the_card_on_a_fresh_visit(harness, tmp_path):
    # Luis's bug: a finished/abandoned Study Loop left the stored flag 'true', and the card
    # re-opened itself inside the tutor conversation on every reload, pushing the chat down.
    # A chat must behave like a chat: a fresh visit/reload NEVER auto-opens the card; it opens
    # only on an explicit action. bindCourse now clears the stale flag instead of restoring it.
    h, page = boot(harness, tmp_path)
    page.evaluate("localStorage.setItem('learning-hub:tutor-guided:v1:math-analysis','true')")
    page.evaluate("localStorage.setItem('learning-hub:tutor-surface:v1:math-analysis','guided')")
    page.reload()
    # The tutor transcript renders (course bound) ...
    page.wait_for_selector('#lh-panel-tutor .lh-log')
    page.wait_for_timeout(600)
    # ... but the Study Loop card is not present and the layout is the normal chat, not full-width.
    assert page.locator('#lh-panel-tutor [data-part="guided-artifact"]').count() == 0
    assert page.locator('#lh-panel-tutor [data-part="guided-tutor"]').count() == 0
    assert page.evaluate("document.querySelector('#lh-panel-tutor .lh-tutor')?.dataset.guidedOpen") == 'false'
    # The stale flags were cleared on bind so they cannot resurrect the card again.
    assert page.evaluate("localStorage.getItem('learning-hub:tutor-guided:v1:math-analysis')") is None
    assert page.evaluate("localStorage.getItem('learning-hub:tutor-surface:v1:math-analysis')") is None
    assert page.locator('#lh-panel-tutor textarea').is_visible()
    assert_clean(h)

    # The card still opens on the explicit Guided study button, and when it does it aligns to the
    # phase map (not the summary bottom): the restore-position behaviour is preserved for a real open.
    page.locator('#lh-panel-tutor [data-part="guided-study-button"]').click()
    page.wait_for_selector('#lh-panel-tutor .lh-log > [data-part="guided-artifact"] [data-part="journey-stage"]')
    page.wait_for_selector('#lh-panel-tutor [data-part="guided-artifact"][data-aligned="true"]')
    page.wait_for_timeout(2600)
    position = page.evaluate("""() => {
      const log = document.querySelector('#lh-panel-tutor .lh-log');
      const card = log.querySelector('[data-part="guided-artifact"]');
      return {top: card.getBoundingClientRect().top, logTop: log.getBoundingClientRect().top};
    }""")
    assert position['top'] >= position['logTop'] - 20 and position['top'] < position['logTop'] + 90
    assert page.locator('#lh-panel-tutor textarea').is_visible()
    assert_clean(h)


# ---------- model picker (host GET /api/models + POST /api/chat/slots/{slot}/model) ----------

def test_model_picker_lists_only_host_models_and_switches_this_conversation_only(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    sel = model_select(page)
    page.wait_for_function("!document.querySelector('#lh-panel-tutor button[data-part=model]').disabled")
    # loadModels() runs eagerly on bind() so effort capabilities match the active model, then caches the list.
    assert len(calls(page, 'GET', r'^/api/models$')) <= 1
    sel.focus()
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    # Routed ids (provider::model) are offered too, and first: they are the routes that do not
    # spend the owner's Kiro allowance. 'auto', 'auto:jev' and markup ids stay out.
    assert options(page) == [['__course_default__', 'Course default (Default model)'],
                             ['provider::other', 'Qualified'], ['model-fast', 'Fast model'], ['model-deep', 'Deep model']]
    assert len(calls(page, 'GET', r'^/api/models$')) == 1
    choose(page, 'model-fast')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("now answers with Fast model")')
    posts = [(c['path'], c['body']) for c in calls(page, 'POST', r'/model$')]
    assert posts == [(f'/api/chat/slots/{SLOT1}/model', {'model': 'model-fast'}),
                     ('/api/apps/learning-hub/tutor/math-analysis/model', {'slot_key': SLOT1, 'model': 'model-fast'})]
    assert page.evaluate('window.__g4.S.slotModels') == {SLOT1: 'model-fast'}, 'only this conversation changed'
    assert calls(page, None, r'^/api/(agents|config|chat/slots/model)') == [], 'no agent, global or bulk change'
    # A routed pick is applied through the host and recorded for this conversation only.
    choose(page, 'provider::other')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("now answers with Qualified")')
    routed = [(c['path'], c['body']) for c in calls(page, 'POST', r'/model$')][-2:]
    assert routed == [(f'/api/chat/slots/{SLOT1}/model', {'model': 'provider::other'}),
                      ('/api/apps/learning-hub/tutor/math-analysis/model', {'slot_key': SLOT1, 'model': 'provider::other'})]
    assert page.evaluate('window.__g4.S.slotModels') == {SLOT1: 'provider::other'}
    choose(page, 'model-fast')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("now answers with Fast model")')
    choose(page, '__course_default__')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("now answers with Default model")')
    posts = [(c['path'], c['body']) for c in calls(page, 'POST', r'/model$')][-2:]
    assert posts == [(f'/api/chat/slots/{SLOT1}/model', {'model': 'model-default'}),
                     ('/api/apps/learning-hub/tutor/math-analysis/model', {'slot_key': SLOT1, 'model': None})]
    chat = (LH / 'ui' / 'app' / 'chat.mjs').as_uri()
    # A routed id the host lists is now a real choice; an unlisted id and "auto" are still refused
    # before anything reaches the host.
    refused = page.evaluate(f"""import({json.dumps(chat)}).then(async m => {{
      const s = window.__lhHandle.ctx.chatSession('math-analysis');
      return [await s.setModel('provider::other'), await s.setModel('model-unlisted'), await s.setModel('auto')];
    }})""")
    assert refused == [True, False, False], 'a routed pick is applied; unlisted and auto are not'
    assert len(calls(page, 'POST', r'/model$')) == 10, 'only offered models reach the host'
    assert 'SENTINEL-CRED-41c2' not in json.dumps(calls(page))
    assert_no_credential(h, page)
    assert_clean(h)


def test_antigravity_keeps_its_model_and_effort_in_learning_hub(harness, tmp_path):
    model = 'antigravity-cli::gemini-4-hydrogen'
    row = {'model_name': model, 'display_name': 'Antigravity · Gemini', 'transport': 'antigravity-cli',
           'capability': 'chat', 'supports_effort': True, 'effort_levels': ['low', 'medium', 'high', 'xhigh'],
           'default_reasoning_effort': 'medium'}
    h, page = boot(harness, tmp_path, {'localModels': [row], 'nativeEffort': {
        'effort_supported': True, 'effort_levels': ['max'], 'default_reasoning_effort': 'max', 'reasoning_effort': 'max',
    }}, viewport=(390, 844))
    page.locator('#lh-panel-tutor').get_by_role('button', name='Options', exact=True).click()
    dialog = page.get_by_role('dialog', name='Reply options')
    picker = dialog.get_by_role('button', name='Tutor model')
    picker.click()
    dialog.get_by_role('option', name='Antigravity · Gemini').click()
    page.wait_for_function("model => document.querySelector('dialog[open] [data-part=model]').dataset.value === model", arg=model)
    attach = page.locator('#lh-panel-tutor [data-part="attach"] + input[type="file"]')
    assert '.png' not in attach.get_attribute('accept')
    effort = dialog.get_by_role('button', name='Thinking effort')
    effort.click()
    menu = dialog.get_by_role('listbox', name='Thinking effort')
    assert menu.get_by_role('option', name='Model default (Medium)').is_visible()
    assert menu.get_by_role('option', name='Max').count() == 0
    menu.get_by_role('option', name='Extra high').hover()
    dialog.get_by_text('Deep reasoning for hard problems.', exact=True).wait_for()
    menu.get_by_role('option', name='High', exact=True).click()
    page.wait_for_function("document.querySelector('dialog[open] [data-part=effort]').dataset.value === 'high'")
    picker.click()
    dialog.get_by_role('option', name='Course default (Default model)').click()
    page.wait_for_function("document.querySelector('dialog[open] [data-part=effort]').dataset.value === 'max'")
    assert '.png' in attach.get_attribute('accept')
    picker.click()
    dialog.get_by_role('option', name='Antigravity · Gemini').click()
    page.wait_for_function("document.querySelector('dialog[open] [data-part=effort]').dataset.value === 'high'")
    assert calls(page, 'POST', r'^/api/chat/slots/.*/(model|reasoning-effort)$') == []
    assert [c['body'] for c in calls(page, 'POST', r'/tutor/math-analysis/effort$')] == [
        {'slot_key': SLOT1, 'reasoning_effort': 'high'},
    ]
    assert_no_credential(h, page)
    assert_clean(h)


def test_phone_picker_merges_live_local_models_with_one_routed_default(harness, tmp_path):
    occamy = 'localmlx/occamy-1.0-oq6e-mtp'
    inkling = 'localmlx/inkling-2-mini-oq4e-mtp'
    ocr = 'localmlx/glm-ocr-mlx-8bit'
    cfg = {'defaultModel': 'qwen::occamy',
           'hostModels': [{'model_name': value, 'display_name': value} for value in
                          ('qwen::occamy', 'occamy', 'inkling[1m]', 'qwen::inkling-2-mini-oq4e-mtp')],
           'localAliases': {'qwen::occamy': occamy, 'occamy': occamy, 'inkling[1m]': inkling,
                            'qwen::inkling-2-mini-oq4e-mtp': inkling},
           'localModels': [
               {'model_name': occamy, 'display_name': 'Occamy 1.0 · Local'},
               {'model_name': inkling, 'display_name': 'Inkling 2 Mini · Local'},
               {'model_name': ocr, 'display_name': 'GLM-OCR · Local document reading', 'disabled': True},
           ]}
    h, page = boot(harness, tmp_path, cfg, viewport=(390, 844))
    page.locator('#lh-panel-tutor').get_by_role('button', name='Options', exact=True).click()
    dialog = page.get_by_role('dialog', name='Reply options')
    model = dialog.get_by_role('button', name='Tutor model')
    model.click()
    menu = dialog.get_by_role('listbox', name='Tutor model')
    menu.get_by_role('option', name='Qualified', exact=True).wait_for()
    assert menu.get_by_role('option', name=re.compile('Occamy', re.I)).count() == 1
    assert menu.get_by_role('option', name=re.compile('Inkling', re.I)).count() == 1
    assert menu.get_by_role('option', name=re.compile('GLM-OCR')).get_attribute('aria-disabled') == 'true'
    menu.get_by_role('option', name='Inkling 2 Mini · Local', exact=True).click()
    page.wait_for_function("(id) => document.querySelector('dialog[open] button[data-part=model]').dataset.value === id", arg=inkling)
    model.click()
    menu.get_by_role('option', name='Course default (Occamy 1.0 · Local)', exact=True).click()
    page.wait_for_function("document.querySelector('dialog[open] button[data-part=model]').dataset.value === '__course_default__'")
    assert [c['body']['model'] for c in calls(page, 'POST', r'/tutor/math-analysis/model$')] == [inkling, None]
    assert calls(page, 'POST', r'^/api/chat/slots/.*/model$') == []
    page.evaluate("""id => {
      window.__g4.S.localModels = window.__g4.S.localModels.filter(m => m.model_name !== id);
      const before = Date.now;
      Date.now = () => before() + 6000;
    }""", inkling)
    model.click()
    page.wait_for_function("!Array.from(document.querySelectorAll('dialog[open] [role=option]')).some(x => /Inkling/i.test(x.textContent))")
    assert menu.get_by_role('option', name='Course default (Occamy 1.0 · Local)', exact=True).is_visible()
    assert_clean(h)


def test_model_picker_is_disabled_with_its_reason_when_the_gateway_reports_no_model(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'noModel': True})
    sel = model_select(page)
    assert sel.is_disabled()
    assert 'does not report which model' in sel.get_attribute('aria-description')
    assert options(page) == [['__course_default__', 'Course default']]
    page.evaluate("document.querySelector('#lh-panel-tutor button[data-part=model]').dispatchEvent(new Event('focus'))")
    page.evaluate("document.querySelector('#lh-panel-tutor button[data-part=model]').dispatchEvent(new Event('pointerdown'))")
    page.wait_for_timeout(300)
    assert calls(page, 'GET', r'^/api/models$') == [] and calls(page, 'POST', r'/model$') == []
    send(page, 'Still works?')
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor').length === 2", timeout=15000)
    assert_clean(h)


def test_phone_model_picker_discloses_unavailable_models_as_text_only(harness, tmp_path):
    inkling = 'localmlx/inkling-2-mini-oq4e-mtp'
    cfg = {'localAliases': {'inkling[1m]': inkling},
           'localModels': [{'model_name': inkling, 'display_name': 'Inkling 2 Mini · Local', 'capability': 'vision'}],
           'hostModels': [{'model_name': 'qwen::flint-oq6e', 'display_name': 'Old Flint route'},
                          {'model_name': 'openrouter::flint-oq6e', 'display_name': 'Hosted Flint'}],
           'supervisorOnlyIds': ['qwen::flint-oq6e'],
           'unavailableLocalModels': ['Flint 40B Q6', 'Solstice 27B Q4']}
    h, page = boot(harness, tmp_path, cfg, viewport=(320, 650))
    page.locator('#lh-panel-tutor').get_by_role('button', name='Options', exact=True).click()
    dialog = page.get_by_role('dialog', name='Reply options')
    model = dialog.get_by_role('button', name='Tutor model')
    model.click()
    menu = dialog.get_by_role('listbox', name='Tutor model')
    menu.get_by_role('option', name='Hosted Flint', exact=True).wait_for()
    pop = dialog.locator('[data-part=model-pop]')
    summary = pop.locator('summary', has_text='Unavailable local models')
    summary.wait_for()
    assert not pop.get_by_text('Flint 40B Q6', exact=True).is_visible()
    assert menu.get_by_role('option', name='Old Flint route').count() == 0
    menu.focus()
    page.keyboard.press('Tab')
    assert summary.evaluate('node => node === document.activeElement')
    page.keyboard.press('Enter')
    pop.get_by_text('Flint 40B Q6', exact=True).wait_for()
    assert pop.get_by_text('Solstice 27B Q4', exact=True).is_visible()
    assert pop.get_by_text('The local supervisor advertises', exact=False).is_visible()
    assert menu.get_by_role('option', name='Flint 40B Q6', exact=True).count() == 0
    assert dialog.evaluate('node => node.scrollWidth <= node.clientWidth')
    assert calls(page, 'POST', r'/model$') == []
    page.keyboard.press('Escape')
    assert pop.is_hidden()
    model.click()
    summary.click()
    assert pop.get_by_text('Flint 40B Q6', exact=True).is_visible()
    assert_clean(h)


def test_a_refused_switch_keeps_the_model_and_a_failed_save_switches_back(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'hostFail': 400})
    sel = model_select(page)
    page.wait_for_function("!document.querySelector('#lh-panel-tutor button[data-part=model]').disabled")
    sel.focus()
    page.wait_for_function(f"document.querySelectorAll('{OPTS}').length > 1")
    choose(page, 'model-deep')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("does not accept that model")')
    assert [c['path'] for c in calls(page, 'POST', r'/model$')] == [f'/api/chat/slots/{SLOT1}/model'], 'nothing recorded after a refusal'
    assert chosen(page) == '__course_default__'
    page.evaluate("window.__g4.S.gwFail = 409")
    choose(page, 'model-fast')
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("could not be saved")')
    posts = [(c['path'], c['body']) for c in calls(page, 'POST', r'/model$')][1:]
    assert posts == [(f'/api/chat/slots/{SLOT1}/model', {'model': 'model-fast'}),
                     ('/api/apps/learning-hub/tutor/math-analysis/model', {'slot_key': SLOT1, 'model': 'model-fast'}),
                     (f'/api/chat/slots/{SLOT1}/model', {'model': 'model-default'})], 'the host switch is undone'
    assert chosen(page) == '__course_default__'
    assert_no_credential(h, page)
    assert_clean(h)


# ---------- rendering, streaming ----------

def test_a_reply_shows_math_a_table_highlighted_code_with_copy_and_a_diagram(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'reply': REPLY}, init="Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => { window.__copied = t; }}});")
    send(page, 'Show me the ratio test')
    page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble:not([data-streaming]) figure.lh-visual svg[role="img"]', timeout=20000)
    reply = page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble').last
    assert reply.get_attribute('data-render') == 'engine'
    assert reply.locator('math').count() >= 3 and reply.locator('math mfrac').count() >= 2
    assert reply.locator('table th').all_inner_texts() == ['L', 'Verdict'] and reply.locator('table tbody tr').count() == 3
    assert reply.locator('pre[data-lang="python"] .tok-kw').count() >= 2
    assert reply.locator('.lh-code-head span').all_inner_texts() == ['PYTHON']
    assert reply.locator('.lh-code > pre').evaluate("el => getComputedStyle(el, '::before').display") == 'none'
    assert reply.locator('figure.lh-visual figcaption').inner_text() == 'The ratio test'
    text = reply.inner_text()
    assert '```' not in text and '\\frac' not in text and '|---|' not in text and '"kind"' not in text
    copy = reply.locator('.lh-code button[aria-label="Copy this code"]')
    assert copy.count() == 1 and copy.get_attribute('type') == 'button'
    copy.click()
    page.wait_for_function("window.__copied !== undefined")
    assert page.evaluate('window.__copied') == CODE
    assert copy.inner_text() == 'Copied'
    assert_clean(h)


def test_tutor_can_remove_and_send_a_python_file_attachment(harness, tmp_path):
    snippet = tmp_path / 'ratio.py'
    snippet.write_text(CODE, encoding='utf-8')
    h, page = boot(harness, tmp_path)
    composer = page.get_by_role('form', name='Message composer')
    attach = composer.get_by_role('button', name='Attach file', exact=True)
    chip = composer.locator('[data-part="attachment"]')
    remove = chip.get_by_role('button', name='Remove attachment', exact=True)
    send_button = composer.get_by_role('button', name='Send message', exact=True)
    send_path = '/api/apps/learning-hub/tutor/math-analysis/send'

    def attach_snippet():
        with page.expect_file_chooser() as chooser:
            attach.click()
        chooser.value.set_files(str(snippet))
        chip.get_by_text(snippet.name, exact=True).wait_for(state='visible')
        remove.wait_for(state='visible')
        assert composer.get_by_role('textbox', name='Message your tutor').input_value() == ''

    attach_snippet()
    remove.click()
    chip.wait_for(state='hidden')
    assert attach.evaluate('el => el === document.activeElement')
    send_button.click()
    composer.get_by_text('Type a message or attach a file first.', exact=True).wait_for()
    assert calls(page, 'POST', send_path + '$') == []

    attach_snippet()
    send_button.click()
    chip.wait_for(state='hidden')
    page.wait_for_function("path => window.__g4.calls.some(c => c.method === 'POST' && c.path === path)",
                           arg=send_path)
    assert [call['body'] for call in calls(page, 'POST', send_path + '$')] == [
        {'slot_key': SLOT1, 'message': f'[Attached file: {snippet.name}]\n```py\n{CODE}\n```'},
    ]
    assert_clean(h)


def test_the_reply_streams_in_place_after_a_clear_thinking_state(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'reply': 'Step one. ' * 30 + 'Done: $x^2$.', 'manualStream': True})
    typing = page.locator('#lh-panel-tutor [data-part="typing"]')
    streaming = '#lh-panel-tutor .lh-bubble[data-streaming="true"][data-render]'

    def advance(event):
        # A status push or a poll can read the transcript at any time. Release each new
        # fixture state only after the previous phase has been observed in the app.
        page.evaluate('''({slot, type}) => {
          window.__g4.advanceTurn(slot);
          window.dispatchEvent(new CustomEvent('learning-hub:slot-activity', {detail: {slot, type}}));
        }''', {'slot': SLOT1, 'type': event})

    send(page, 'Stream please')
    typing.get_by_text('The tutor is working on your reply…', exact=True).wait_for()
    advance('chat_thinking')
    typing.get_by_text('The tutor is thinking…', exact=True).wait_for()
    assert page.locator('#lh-panel-tutor .lh-bubble[data-streaming]').count() == 0

    advance('chat_chunk')
    bubble = page.wait_for_selector(streaming)
    first = bubble.inner_text()
    assert first.startswith('Step one.') and 'Done' not in first
    typing.get_by_text('The tutor is writing…', exact=True).wait_for()

    advance('chat_chunk')
    page.wait_for_function('''({selector, previous}) =>
      document.querySelector(selector)?.innerText.length > previous''',
      arg={'selector': streaming, 'previous': len(first)})
    assert bubble.evaluate('(node, selector) => node === document.querySelector(selector)', streaming)

    advance('chat_done')
    completed = page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble').last
    completed.locator('math').wait_for()
    assert 'Done' in completed.inner_text()
    assert bubble.evaluate('node => node.isConnected && !node.hasAttribute("data-streaming")')
    typing.wait_for(state='hidden')
    assert page.locator('#lh-panel-tutor .lh-msg.tutor').count() == 2, 'the streamed row became the reply; no duplicate'
    page.wait_for_function("!document.querySelector('#lh-panel-tutor button[type=\"submit\"]').disabled", timeout=10000)
    assert_clean(h)


# ---------- history ----------

def test_history_lists_past_conversations_reopens_one_and_starts_a_new_one(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    hist = page.locator('#lh-panel-tutor [data-part="history"]')
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor [data-part=history] button.lh-history-open').length === 2")
    labels = hist.locator('.lh-history-open').all_inner_texts()
    assert 'Open now' in labels[0]
    assert hist.get_by_role('heading', name='Convergence tests').count() == 1
    assert hist.get_by_role('heading', name='Sequences and limits').count() == 1
    assert 'learning-' not in hist.inner_text()
    hist.locator('.lh-history-open').nth(1).click()
    page.wait_for_selector('#lh-panel-tutor .lh-msg.me:has-text("Older question about sequences")', timeout=10000)
    assert page.locator('#lh-panel-tutor .lh-msg.me', has_text='What is the ratio test?').count() == 0
    app = [c['body'] for c in calls(page, 'POST', r'/courses/math-analysis/resume$')]
    gw = [c['body'] for c in calls(page, 'POST', r'/tutor/math-analysis/resume$')]
    assert app[-1] == {'mode': 'learn', 'session_id': 'session-0'} and gw[-1] == {'session_id': 'session-0', 'history_only': True}
    assert page.url.endswith('/sec-1-1/tutor')
    page.get_by_role('tab', name='Study', exact=True).click()
    page.get_by_role('tab', name='Tutor', exact=True).click()
    page.wait_for_selector('#lh-panel-tutor .lh-msg.me:has-text("Older question about sequences")')
    page.reload()
    page.wait_for_selector('#lh-panel-tutor .lh-msg.me:has-text("Older question about sequences")')
    assert calls(page, 'POST', r'/tutor/math-analysis/resume$')[-1]['body'] == {'session_id': 'session-0', 'history_only': True}
    page.locator('#lh-panel-tutor [data-part="new-conversation"]').click()
    page.get_by_role('button', name='Start conversation', exact=True).click()
    page.wait_for_selector('#lh-panel-tutor [data-part="empty"]', timeout=10000)
    assert [c['body'] for c in calls(page, 'POST', r'/courses/math-analysis/sessions$')] == [{'topic_id': 'sec-1-1', 'title': 'Sequences and limits',
                                                                 'guide_location': {'unit': 'unit-1', 'section': 'sec-1-1'}}]
    assert calls(page, 'POST', r'/tutor/math-analysis/resume$')[-1]['body'] == {'session_id': 'session-new', 'history_only': True}
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor [data-part=history] button.lh-history-open').length === 3")
    assert 'Open now' in hist.locator('[aria-current="true"]').inner_text()
    send(page, 'Fresh start')
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor').length === 1", timeout=15000)
    assert calls(page, 'POST', r'/tutor/math-analysis/send$')[-1]['body']['slot_key'] == 'learning-math-analysis-session-new'
    assert_clean(h)


# ---------- quick actions ----------

def test_quick_actions_open_the_shared_dialogs_and_fill_requests_without_sending(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    actions = page.locator('#lh-panel-tutor [data-part="actions"]')
    box = page.locator('#lh-panel-tutor textarea')
    actions.get_by_role('button', name='Quiz me').click()
    page.wait_for_selector('dialog[open].lh-quiz-dialog', timeout=10000)
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog[open]', state='detached')
    actions.get_by_role('button', name='More', exact=True).click()
    actions.get_by_role('button', name='Flashcards').click()
    page.wait_for_selector('dialog[open].lh-cards-dialog', timeout=10000)
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog[open]', state='detached')
    actions.get_by_role('button', name='Worked solution').click()
    assert 'worked solution' in box.input_value() and '“Convergence tests”' in box.input_value()
    actions.get_by_role('button', name='More', exact=True).click()
    actions.get_by_role('button', name='Explain it differently').click()
    assert 'in a different way' in box.input_value()
    actions.get_by_role('button', name='More', exact=True).click()
    actions.get_by_role('button', name='My weak areas').click()
    dlg = page.wait_for_selector('dialog[open].lh-weak-dialog', timeout=10000)
    text = dlg.inner_text()
    assert 'Series: Definition and Convergence' in text and 'Convergence tests' in text and 'Sequences and limits' not in text
    page.locator('dialog[open] [data-part="weak-areas"] li').first.get_by_role('button', name='Work on this with the tutor').click()
    page.wait_for_selector('dialog[open]', state='detached')
    assert box.input_value().startswith('I keep struggling with “Series: Definition and Convergence”')
    assert calls(page, 'POST', r'/tutor/math-analysis/send$') == [], 'actions never send for the learner'
    posted = [c['body'] for c in calls(page, 'POST', r'/courses/math-analysis/practice$')]
    assert {b['kind'] for b in posted} == {'quiz', 'flashcards'} and all(b['scope'] == 'section:s-1-3' for b in posted)
    assert_clean(h)


def test_guided_study_is_an_inline_tutor_artifact_with_visible_feedback(harness, tmp_path, shots_dir):
    h, page = boot(harness, tmp_path)
    page.locator('[data-part="guided-study-button"]').click()
    shell = page.locator('.lh-guided-inline')
    shell.wait_for()
    assert shell.get_by_role("heading", name="Choose what this Study Loop covers").is_visible()
    assert page.locator('#lh-panel-tutor .lh-composer-input').is_visible()
    assert page.locator('.lh-tabs [role="tab"]', has_text="Guided study").count() == 0

    shell.get_by_role("button", name="Start Guided Study").click()
    shell.get_by_role("heading", name="Warm up: match the ideas").wait_for()
    selects = shell.locator("select[data-left]")
    selects.nth(0).select_option("r3")
    selects.nth(1).select_option("r1")
    selects.nth(2).select_option("r2")
    shell.get_by_role("button", name="Check my matches").click()
    shell.locator(".lh-warmup-result.is-wrong").first.wait_for()
    assert shell.locator(".lh-warmup-result.is-wrong").count() == 3
    assert "0 of 3 matched correctly" in shell.locator(".lh-warmup-summary").inner_text()
    shell.screenshot(path=str(shots_dir / "tutor-guided-inline-warmup.png"))
    assert page.locator('#lh-panel-tutor .lh-composer-input').is_visible()
    assert_clean(h)


# ---------- safety: nothing executable reaches the DOM ----------

HOSTILE_MD = '\n\n'.join([
    '<script>window.__pwned = 1</script>', '<img src=x onerror="window.__pwned = 2">', '<svg onload="window.__pwned = 3"><circle r="4"/></svg>',
    '<svg><foreignObject><div onclick="window.__pwned = 4">x</div></foreignObject></svg>', '<iframe src="https://example.com"></iframe>',
    '<div style="position:fixed;inset:0;background:red">cover</div>', '<style>body{display:none}</style>',
    '[js](javascript:window.__pwned=5)', '[data](data:text/html,<script>window.__pwned=6</script>)', '<a href="java&#115;cript:alert(1)">y</a>',
    '![pixel](https://example.com/track.png)', '$\\href{javascript:alert(1)}{x}$', '\\[\\style{background:url(https://e.com)}{x}\\]',
    '```visual\n' + json.dumps({'kind': 'flow', 'title': '</title><script>window.__pwned=7</script>', 'alt_text': '<img src=x onerror=1>',
                                 'nodes': ['<script>window.__pwned=8</script>', '</text><foreignObject>z</foreignObject>']}) + '\n```',
])
HOSTILE_HTML = ('<img src="https://example.com/x.png" onerror="window.__pwned=11"><script>window.__pwned=12</script>'
                '<a href="javascript:window.__pwned=13">x</a><a href="data:text/html,x">d</a>'
                '<svg><foreignObject><iframe src="https://example.com"></iframe></foreignObject><a xlink:href="javascript:alert(1)"><text>t</text></a>'
                '<animate attributeName="href" to="javascript:alert(1)"/><set attributeName="onmouseover" to="alert(1)"/></svg>'
                '<div onclick="window.__pwned=14" style="position:fixed;inset:0">cover</div><form action="https://example.com"><input type="text"><button>Go</button></form>'
                '<style>body{display:none}</style><base href="https://example.com/"><meta http-equiv="refresh" content="0;url=https://example.com">'
                '<details open ontoggle="window.__pwned=15"><summary>s</summary></details><math><maction actiontype="statusline" href="javascript:alert(1)">m</maction></math>')

DOM_AUDIT = """(() => {
  const log = document.querySelector('#lh-panel-tutor .lh-log');
  const all = Array.from(log.querySelectorAll('*'));
  const bad = new Set(['script','iframe','frame','object','embed','img','image','foreignobject','link','meta','base','form','animate','set','use','video','audio']);
  return {
    banned: all.filter(e => bad.has(e.localName.toLowerCase())).map(e => e.localName),
    on: all.filter(e => Array.from(e.attributes).some(a => a.name.toLowerCase().startsWith('on'))).map(e => e.localName),
    urls: all.flatMap(e => ['href','xlink:href','src','action','formaction'].map(n => e.getAttribute(n)).filter(v => v && !/^(#|https?:)/i.test(v.trim()))),
    styles: Array.from(log.querySelectorAll('style')).filter(s => !s.closest('svg')).length,
    inlineStyles: all.filter(e => e.hasAttribute('style') && !e.closest('svg')).map(e => e.getAttribute('style')),
    inputs: all.filter(e => e.localName === 'input' && e.type !== 'checkbox').length,
    submit: all.filter(e => e.localName === 'button' && e.type !== 'button').length,
    pwned: window.__pwned || 0,
  };
})()"""


@pytest.mark.parametrize('mode', ['real-renderer', 'compromised-renderer'])
def test_hostile_replies_never_put_anything_executable_in_the_dom(harness, tmp_path, mode):
    cfg = {'reply': HOSTILE_MD} if mode == 'real-renderer' else {'reply': 'anything', 'hostileRender': HOSTILE_HTML}
    h, page = boot(harness, tmp_path, cfg, init="window.alert = () => { window.__pwned = 99; };")
    send(page, HOSTILE_MD)
    page.wait_for_function("document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor .lh-bubble:not([data-streaming])[data-render]').length === 2", timeout=20000)
    page.wait_for_timeout(400)
    audit = page.evaluate(DOM_AUDIT)
    assert audit == {'banned': [], 'on': [], 'urls': [], 'styles': 0, 'inlineStyles': [], 'inputs': 0, 'submit': 0, 'pwned': 0}, audit
    mine = page.locator('#lh-panel-tutor .lh-msg.me .lh-bubble').last
    assert '<script>' in mine.inner_text(), 'the learner sees their own text as text'
    assert page.evaluate("getComputedStyle(document.body).display") != 'none'
    assert h.non_file_requests() == [], 'nothing was fetched from outside (img, iframe, css)'
    assert_clean(h)


# ---------- screenshots ----------

@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_g4_chat_screenshots(harness, tmp_path, shots_dir, theme):
    h, page = boot(harness, tmp_path, {'reply': REPLY}, viewport=(1440, 1500), color_scheme=theme)
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    send(page, 'Show me the ratio test with a picture, a table and code')
    page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble:not([data-streaming]) figure.lh-visual svg', timeout=20000)
    page.evaluate("(() => { const l = document.querySelector('#lh-panel-tutor .lh-log'); l.scrollTop = l.scrollHeight; })()")
    page.mouse.move(0, 0)
    reply = page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble').last
    for sel in ('math', 'pre code', 'table', 'figure.lh-visual svg'):
        node = reply.locator(sel).first
        assert node.is_visible(), sel
    shot = shots_dir / f'g4-chat-{theme}.png'
    page.locator('#lh-panel-tutor .lh-tutor').screenshot(path=str(shot))
    assert shot.stat().st_size > 20000
    assert page.evaluate("document.querySelector('.lh-app').dataset.theme") == theme
    assert_clean(h)


# ---------- waiting for the learner: the elapsed line and a tool approval ----------

ELAPSED = '#lh-panel-tutor [data-part="turn-elapsed"]'


def test_a_running_turn_shows_how_long_the_tutor_has_been_working(harness, tmp_path):
    # Keep the synthetic turn running until we have observed two different clock values.
    h, page = boot(harness, tmp_path, {'manualStream': True})
    send(page, 'Explain the ratio test')
    el = page.wait_for_selector(ELAPSED, state='visible', timeout=10000)
    first = el.inner_text()
    assert 'Tutor working' in first and ':' in first
    # It is a live clock, not a static label: the text changes while the turn runs.
    page.wait_for_function(
        """prev => {const e = document.querySelector('#lh-panel-tutor [data-part="turn-elapsed"]');
           return !!e && e.textContent !== prev;}""", arg=first, timeout=15000)
    assert page.locator(ELAPSED).count() == 1
    assert_clean(h)


def test_a_pending_approval_is_shown_in_the_tutor_and_can_be_answered(harness, tmp_path):
    approval = {'origin': 'native', 'tool': 'write_file', 'tool_input': 'notes.md',
                'tool_kind': 'edit', 'request_id': 'req-1', 'request_mid': 'mid-1'}
    h, page = boot(harness, tmp_path, {'approval': approval})
    card = page.wait_for_selector('#lh-panel-tutor [data-part="approval"]', timeout=10000)
    text = card.inner_text()
    assert 'waiting for your approval' in text and 'write_file' in text
    page.locator('#lh-panel-tutor [data-part="approval"] .lh-btn', has_text='Approve').click()
    page.wait_for_selector('#lh-panel-tutor [data-part="composer-status"]:has-text("Approved")', timeout=10000)
    assert page.evaluate('window.__g4.S.approvalCalls') == [
        {'slot': SLOT1, 'body': {'action': 'approved', 'origin': 'native',
                                 'request_id': 'req-1', 'request_mid': 'mid-1'}}], 'the host request is echoed back exactly'
    page.wait_for_selector('#lh-panel-tutor [data-part="approval"]', state='detached', timeout=10000)
    assert_clean(h)


def test_the_tutors_own_course_tool_is_answered_without_a_click(harness, tmp_path):
    """The course server's own tools are answered by the app; host tools still ask."""
    approval = {'origin': 'native', 'tool': 'save_content_script', 'tool_input': '{"kind":"narration"}',
                'tool_kind': 'other', 'request_id': 'req-auto', 'request_mid': 'mid-auto'}
    h, page = boot(harness, tmp_path, {'approval': approval})
    page.wait_for_function('window.__g4.S.approvalCalls.length === 1', timeout=15000)
    assert page.evaluate('window.__g4.S.approvalCalls[0].body') == {
        'action': 'approved', 'origin': 'native', 'request_id': 'req-auto', 'request_mid': 'mid-auto'}
    page.wait_for_selector('#lh-panel-tutor [data-part="approval"]', state='detached', timeout=10000)
    assert_clean(h)


@pytest.mark.parametrize("viewport,gutter", [((1440, 900), 218), ((390, 720), 0)])
def test_expanded_chat_stays_in_its_host_pane(harness, tmp_path, viewport, gutter):
    h, page = boot(harness, tmp_path, viewport=viewport)
    page.evaluate("""gutter => {
      document.body.style.padding = `48px 0 0 ${gutter}px`;
      document.querySelector('.lh-app').dataset.embedded = 'true';
    }""", gutter)
    panel = page.locator('#lh-panel-tutor')
    expand = panel.get_by_role('button', name='Study full screen')
    assert expand.locator('svg[data-icon=expand]').count() == 1
    assert panel.locator('.lh-chat-head-actions > button, .lh-chat-head-actions > .lh-pop-anchor > button').count() == 3
    assert panel.get_by_role('button', name='New conversation').locator('svg[data-icon=plus]').count() == 1
    settings_btn = panel.locator('.lh-chat-head-actions').get_by_role('button', name='Tutor settings')
    assert settings_btn.count() == 1
    assert settings_btn.locator('svg[data-icon=gear]').count() == 1
    assert panel.locator('.lh-chat-controls').get_by_role('button', name='Tutor settings').count() == 0
    panel.get_by_role('button', name='More', exact=True).click()
    assert panel.get_by_role('dialog', name='More tutor actions').get_by_role('button', name='End session').is_visible()
    page.keyboard.press('Escape')
    expand.click()
    chat = panel.locator('.lh-chat')
    bounds = chat.bounding_box()
    assert bounds['x'] >= gutter and bounds['x'] + bounds['width'] <= viewport[0]
    assert bounds['y'] >= 48 and bounds['y'] + bounds['height'] <= viewport[1]
    composer = chat.get_by_role('textbox', name='Message your tutor').bounding_box()
    assert composer['y'] + composer['height'] <= viewport[1]
    close = panel.get_by_role('button', name='Exit full screen')
    assert close.locator('svg[data-icon=collapse]').count() == 1
    page.keyboard.press('Escape')
    assert expand.evaluate('(el) => el === document.activeElement')
    assert_clean(h)


def test_provider_failure_is_visible_and_releases_the_composer(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    send(page, 'Please give me an exam exercise')
    page.evaluate("""slot => {
      const state = window.__g4.S.slots[slot];
      state.turn = null;
      state.running = false;
      state.messages.push({role: 'error', seq: 10,
        content: 'The model provider is throttling requests. Retry or choose another model.'});
      window.dispatchEvent(new CustomEvent('learning-hub:slot-activity', {detail: {slot, type: 'chat_done'}}));
    }""", SLOT1)
    panel = page.locator('#lh-panel-tutor')
    panel.locator('.lh-chat-event[data-role=error]').get_by_text('The model provider is throttling requests.', exact=False).wait_for()
    assert panel.get_by_role('button', name='Tutor model').is_enabled()
    panel.get_by_role('textbox', name='Message your tutor').fill('Two short exam questions')
    assert panel.get_by_role('button', name='Send message', exact=True).is_enabled()
    assert_clean(h)


@pytest.mark.parametrize("width", [390, 430])
def test_normal_phone_contains_composer_and_opens_chats_and_reply_options(harness, tmp_path, width):
    h, page = boot(harness, tmp_path, viewport=(width, 844))
    panel = page.locator('#lh-panel-tutor')
    card = panel.locator('.lh-chat').bounding_box()
    composer = panel.locator('.lh-composer').bounding_box()
    send_button = panel.get_by_role('button', name='Send message').bounding_box()
    assert composer['y'] + composer['height'] <= card['y'] + card['height']
    assert send_button['y'] + send_button['height'] <= 844
    assert panel.locator('.lh-log').bounding_box()['height'] >= 205
    panel.get_by_role('button', name='Chats', exact=True).click()
    chats = page.get_by_role('dialog', name='Your conversations')
    assert chats.get_by_role('heading', name='Convergence tests').is_visible()
    page.keyboard.press('Escape')
    assert panel.get_by_role('button', name='Chats', exact=True).evaluate('(el) => el === document.activeElement')
    panel.get_by_role('button', name='Options', exact=True).click()
    options = page.get_by_role('dialog', name='Reply options')
    model = options.get_by_role('button', name='Tutor model')
    model.click()
    popup = options.get_by_role('listbox', name='Tutor model').bounding_box()
    assert popup['x'] >= 0 and popup['x'] + popup['width'] <= width
    assert_clean(h)


def test_poll_keeps_existing_rows_and_reuses_the_detached_artifact_wrapper(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    result = page.evaluate("""async () => {
      const session = window.__lhHandle.ctx.chatSession('math-analysis');
      const log = document.querySelector('#lh-panel-tutor .lh-log');
      session.state().inline = [{anchor: null, artifact: {id: 'exercise-fixture', title: 'Test exercise'}}];
      await session.poll();
      const original = Array.from(log.children);
      const observer = new MutationObserver(() => {});
      observer.observe(log, {childList: true});
      await session.poll();
      await session.poll();
      return {stable: original.length === log.children.length && original.every((node, i) => node === log.children[i]),
        artifacts: log.querySelectorAll('li[data-role=artifact]').length};
    }""")
    assert result == {'stable': True, 'artifacts': 1}
    assert_clean(h)


def test_new_conversation_has_its_own_draft(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    panel = page.locator('#lh-panel-tutor')
    field = panel.get_by_role('textbox', name='Message your tutor')
    field.fill('Only for the original conversation')
    panel.get_by_role('button', name='New conversation').click()
    page.get_by_role('button', name='Start conversation', exact=True).click()
    panel.locator('[data-part="empty"]').wait_for()
    assert field.input_value() == ''
    page.evaluate("window.__lhHandle.ctx.chatSession('math-analysis').reopen('session-1')")
    assert field.input_value() == 'Only for the original conversation'
    assert_clean(h)


def test_decline_course_tool_follow_up_is_drafted_for_review(harness, tmp_path):
    approval = {'origin': 'native', 'tool': 'write_file', 'tool_input': 'fixture.txt',
                'tool_kind': 'edit', 'request_id': 'fixture', 'request_mid': 'fixture'}
    h, page = boot(harness, tmp_path, {'approval': approval})
    panel = page.locator('#lh-panel-tutor')
    panel.get_by_role('button', name='Decline & use course tools').click()
    page.wait_for_function("document.querySelector('#lh-panel-tutor textarea').value.startsWith('Use the course tools')")
    assert page.evaluate('window.__g4.S.approvalCalls[0].body.action') == 'rejected'
    assert not calls(page, 'POST', r'/tutor/math-analysis/send$')
    assert_clean(h)


def test_history_rename_and_fresh_context_choice(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    panel = page.locator('#lh-panel-tutor')
    history = panel.locator('[data-part="history"]')
    history.get_by_role('button', name='Rename Sequences and limits').click()
    page.get_by_role('textbox', name='Conversation title').fill('Sequence warm-up')
    page.get_by_role('button', name='Save title').click()
    history.get_by_text('Sequence warm-up', exact=True).wait_for()
    panel.get_by_role('button', name='New conversation').focus()
    page.locator('.lh-tutor-tooltip').get_by_text('Start a new chat for the current section').wait_for()
    page.keyboard.press('Enter')
    page.get_by_role('checkbox', name='Use earlier study from this course').uncheck()
    page.get_by_role('button', name='Start conversation', exact=True).click()
    panel.locator('[data-part="empty"]').wait_for()
    request = calls(page, 'POST', r'/courses/math-analysis/sessions$')[-1]['body']
    assert request['carry_context'] is False
    assert request['guide_location']['section'] == 'sec-1-3'
    assert_clean(h)


def test_worksheet_editor_reuses_tutor_highlighting_and_keeps_language_drafts(harness, tmp_path):
    h, page = boot(harness, tmp_path, viewport=(1280, 800))
    page.get_by_role('button', name='Worksheet', exact=True).click()
    dialog = page.get_by_role('dialog', name='Practice worksheet')
    group = dialog.get_by_role('group', name='Worksheet language')
    field = dialog.get_by_role('textbox', name='Worksheet code')
    layer = dialog.locator('.lh-worksheet-code-layer')
    group.get_by_role('button', name='Python', exact=True).click()
    field.fill('def triple(x):\n    return x * 3')
    layer.locator('.tok-kw', has_text='return').wait_for()
    assert dialog.locator('.lh-worksheet-gutter').inner_text().splitlines()[:2] == ['1', '2']
    assert field.bounding_box()['height'] >= 320
    group.get_by_role('button', name='SQL', exact=True).press('Enter')
    layer.locator('.tok-kw', has_text='SELECT').wait_for()
    assert group.get_by_role('button', name='SQL', exact=True).get_attribute('aria-pressed') == 'true'
    field.fill('SELECT 1 AS value')
    group.get_by_role('button', name='Python', exact=True).click()
    assert field.input_value() == 'def triple(x):\n    return x * 3'
    page.keyboard.press('Escape')
    assert dialog.is_hidden()
    assert_clean(h)


def test_exam_questions_hold_the_answer_and_worked_solutions_specify_the_method(harness, tmp_path):
    _, page = boot(harness, tmp_path)
    tutor = page.locator('#lh-panel-tutor')
    draft = tutor.get_by_role('textbox', name='Message your tutor')
    tutor.get_by_role('button', name='Exam exercise').click()
    assert 'wait for my attempt' in draft.input_value()
    assert 'mark allocation' in draft.input_value()
    tutor.get_by_role('button', name='Worked solution').click()
    assert all(phrase in draft.input_value() for phrase in ('before starting', 'numbered steps', 'exam-sheet', 'alternate method', 'independent check'))
    assert not calls(page, 'POST', r'/tutor/math-analysis/send$')


def test_requested_worked_visual_follows_only_its_completed_reply(harness, tmp_path):
    spec = {'sim_id': 'sequence-tolerance', 'params': {'preset': 'reciprocal', 'epsilon': 0.05}}
    first = ('Quick check: the term at $n=20$ is $0.05$, but $1/21 < 0.05$. '
             'The smallest qualifying integer is **21**.\n\n<lh-sim name="sequence-tolerance"></lh-sim>')
    second = ('This original reply already includes the requested chart.\n\n```lh-sim\n'
              'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":0.05}\n```')
    request = {'role': 'user', 'content': 'Please show a sequence tolerance chart.',
               'meta': {'learningHubWorkedVisual': spec}}
    complete = {'meta': {'turn_stats': {'stop_reason': 'stop'}}}
    rows = [
        {**request, 'seq': 1}, {'role':'assistant', 'seq':2, 'content':first, **complete},
        {**request, 'seq': 3}, {'role':'assistant', 'seq':4, 'content':second, **complete},
        {**request, 'seq': 5}, {'role':'assistant', 'seq':6, 'content':'Cut short.', **complete},
        {'role':'system', 'seq':7, 'content':'Stopped', 'meta': {'kind':'stop_event'}},
        {**request, 'seq': 8}, {'role':'assistant', 'seq':9, 'content':'Truncated.',
                              'meta': {'turn_stats': {'stop_reason':'length'}}},
        {'role':'done', 'seq':10},
        {**request, 'seq': 11}, {'role':'assistant', 'seq':12, 'content':'Finish not yet confirmed.'},
        {'role':'user', 'seq':13, 'content':'A different topic without request metadata.'},
        {'role':'assistant', 'seq':14, 'content':'An answer on the new topic.', **complete},
    ]
    h, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    assert replies.count() == 6
    fallback = replies.nth(0).locator('[data-part="worked-visual"]')
    fallback.locator('[data-sim-mounted="true"]').wait_for()
    assert 'The smallest qualifying integer is 21.' in replies.nth(0).inner_text()
    assert '<lh-sim' not in replies.nth(0).inner_text()
    assert fallback.get_by_text('Interactive visual from Learning Hub', exact=True).is_visible()
    assert fallback.get_by_text('Sequence tolerance chart', exact=True).is_visible()
    assert replies.nth(1).locator('[data-sim-mounted="true"]').count() == 1
    assert replies.nth(1).locator('[data-part="worked-visual"]').count() == 0
    assert replies.nth(1).locator('[data-part="sim-error"]').count() == 0
    assert replies.locator('[data-part="worked-visual"]').count() == 1
    assert_clean(h)


def test_local_formatted_chart_is_bound_to_its_completed_reply(harness, tmp_path):
    spec = {'sim_id': 'bayes-explorer', 'title': 'Flagged tokens',
            'params': {'prior': .2, 'sensitivity': .8, 'false_positive_rate': .1, 'population': 2000}}
    supplied = {'sim_id': spec['sim_id'], 'status': 'ready', 'spec': spec}
    missing = {'sim_id': spec['sim_id'], 'status': 'unavailable'}
    def reply(seq, content, result, finish='stop'):
        return {'seq': seq, 'role': 'assistant', 'content': content,
                'meta': {'turn_stats': {'stop_reason': finish}, 'learningHubFormattedExplorer': result}}
    rows = [{'seq': 1, 'role': 'user', 'content': 'Show an interactive flag-count diagram.'},
            reply(2, 'There are 320 blue and 160 other flagged tokens.\n\n<lh-sim>\n{"simulator":"bayes-explorer"}\n</lh-sim>', supplied),
            {'seq': 3, 'role': 'user', 'content': 'Try a different example.'},
            reply(4, 'The starting counts are 8 and 2.', missing),
            {'seq': 5, 'role': 'user', 'content': 'Continue.'}, reply(6, 'Partial.', supplied, 'length')]
    h, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    widget = replies.nth(0).locator('[data-sim-mounted=true]')
    widget.wait_for()
    assert '66.67%' in widget.locator('.lh-sim-readout').inner_text()
    assert '<lh-sim>' not in replies.nth(0).inner_text()
    widget.get_by_role('slider', name='Prior P(D)').fill('0.1')
    assert '47.06%' in widget.locator('.lh-sim-readout').inner_text()
    assert 'Interactive example unavailable for this reply.' in replies.nth(1).inner_text()
    assert replies.nth(2).locator('[data-sim-mounted=true]').count() == 0
    assert_clean(h)


@pytest.mark.parametrize("op, answer", [("<", "(-1,2)"), ("\\leq", "(-1,2]"),
                                        (">", "(2,inf) U (-inf,-1)"), ("\\geq", "(-∞,-1) ∪ [2,∞)")])
def test_interval_entry_checks_without_revealing_or_recording_a_solution(harness, tmp_path, op, answer):
    rows = [
        {"role": "user", "seq": 1, "content": "A rational inequality to solve solo. Let me enter my interval.",
         "meta": {"learningHubIntervalEntry": True}},
        {"role": "assistant", "seq": 2, "content": r"\[\frac{x-2}{x+1}" + op + r" 0\]",
         "meta": {"turn_stats": {"stop_reason": "stop"}}},
        {"role": "done", "seq": 3},
    ]
    h, page = boot(harness, tmp_path, {"initialRows": rows}, viewport=(390, 844))
    form = page.locator('[data-part="interval-practice"]')
    form.wait_for()
    field = form.get_by_role("textbox", name="Check your interval")
    assert not field.input_value() and not form.locator("svg").count()
    assert not form.get_by_role("status").text_content()
    field.fill("no interval yet")
    field.press("Enter")
    assert "interval notation" in form.get_by_role("status").inner_text()
    field.fill("[-1,2]")
    field.press("Enter")
    assert "denominator is zero" in form.get_by_role("status").inner_text()
    assert not form.locator("svg").count()
    field.fill(answer)
    form.get_by_role("button", name="Check interval").click()
    assert "Correct." in form.get_by_role("status").inner_text()
    assert form.get_by_role("img").is_visible()
    assert form.evaluate("el => el.scrollWidth <= el.clientWidth")
    assert_clean(h)


def test_interval_entry_omits_ambiguous_and_unsupported_rational_expressions(harness, tmp_path):
    rows = []
    for i, expression in enumerate([
        r"\[\frac{x^2+3}{x-4} < 0\]", r"\[\frac{x+3}{x-4} < 0\] and \[\frac{x+2}{x-4} < 0\]",
        r"\[\frac{x-4}{x-4} < 0\]", r"\[2\frac{x+3}{x-4} < 0\]",
        r"Exclude zero from the allowed values. \[\frac{x-2}{x+1} < 0\]",
        r"Solve for positive real x. \[\frac{x-2}{x+1} < 0\]",
        r"Consider x > 0. \[\frac{x-2}{x+1} < 0\]",
        r"\[\frac{x-2}{x+1} < 0\] and \[x^2 \leqslant 4\]",
        r"On the interval [0,4], solve: \[\frac{x-2}{x+1} < 0\]",
        r"\[\frac{x-2}{x+1} < 0\] and \[x^2 \leq 4\]",
    ]):
        rows.extend([{"role": "user", "seq": 2*i+1, "content": "Type my interval", "meta": {"learningHubIntervalEntry": True}},
                     {"role": "assistant", "seq": 2*i+2, "content": expression,
                      "meta": {"turn_stats": {"stop_reason": "stop"}}}])
    h,page=boot(harness,tmp_path,{"initialRows": rows})
    replies=page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    assert replies.count() == 10
    replies.last.locator("math").first.wait_for()
    assert replies.locator('[data-part="interval-practice"]').count() == 0
    assert_clean(h)

def test_solo_interval_stages_real_tutor_notes_until_a_valid_submission(harness, tmp_path):
    content = r"Try this. \[\frac{x-3}{x+2} \leq 0\]" + "\n\nThe answer is `(-2, 3]`. The denominator cannot be zero."
    learner = {"role": "user", "content": "Give me a new rational inequality to solve solo with interval entry.",
               "meta": {"learningHubIntervalEntry": "solo"}}
    rows = [{**learner, "seq": 1}, {"role": "assistant", "seq": 2, "content": content,
             "meta": {"turn_stats": {"stop_reason": "stop"}}}, {**learner, "seq": 3},
            {"role": "assistant", "seq": 4, "content": "The answer is in this unfinished stream."}]
    h, page = boot(harness, tmp_path, {"initialRows": rows})
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    widget = replies.first.locator('[data-part="interval-practice"]')
    field = widget.get_by_role("textbox", name="Solve the inequality")
    assert field.is_visible() and "The answer is" not in replies.first.inner_text()
    assert "unfinished stream" not in replies.last.inner_text()
    assert not replies.first.locator("details").count()
    field.fill("nonsense")
    field.press("Enter")
    assert not replies.first.locator("details").count()
    field.fill("(-2,3]")
    field.press("Enter")
    assert "Correct." in widget.get_by_role("status").inner_text()
    assert "The answer is" not in replies.first.inner_text()
    replies.first.get_by_text("Read the tutor’s original notes").click()
    assert "The answer is" in replies.first.inner_text()
    assert_clean(h)
