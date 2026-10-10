"""R16 H5: rendering audit of Learning Hub's surfaces, light and dark, with the real renderer.

One page per test, built in a temp folder: the real app (ui/app/main.mjs) with G4's in-page transport
(shell, reader and practice fixtures, read-only) plus H5's routes, which come first:

* ``GET .../courses/math-analysis/study/<id>`` -> the REAL ``render_bridge.study_section`` over the
  edited Statistics contract (section 1.4, the "Key points" card of Luis's screenshot);
* ``POST .../render`` -> the REAL ``render_bridge.render_request`` (or a compromised renderer that
  returns hostile HTML, to prove the client filter is applied everywhere).

Every surface is checked the same way (``AUDIT``): no raw markup in the visible text, nothing wider
than its card unless it scrolls inside the card, no clipped text, text contrast >= 4.5:1 (3:1 for
large text) over the real composited background, and a background that matches the theme. A
screenshot of every surface in each theme goes to ``LH_UI_SHOTS``.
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
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render_bridge as rb  # noqa: E402
from test_chat_tutor import CHAT_FIXTURE  # noqa: E402  (G4's tutor transport, imported read-only)

LP = LH / 'learning-protocol'
SLOT1 = 'learning-math-analysis-session-1'
THEMES = ['light', 'dark']

# The stopped reply (H1): the host's stop card follows a partial answer.
STOPPED = [{'role': 'user', 'content': 'Explain the comparison test with an example.', 'seq': 3},
           {'role': 'assistant', 'content': 'Compare each term $a_n$ with a known series $b_n$: if $0 \\le a_n \\le b_n$', 'seq': 4},
           {'role': 'system', 'content': '{"kind": "stop_event"}', 'meta': {'kind': 'stop_event'}, 'seq': 5}]
LONG_WORD = 'Pneumonoultramicroscopicsilicovolcanoconiosis' * 3
FLOW = {'kind': 'flow', 'title': 'Bayes in three steps', 'alt_text': 'Prior, likelihood, posterior.',
        'nodes': ['Prior P(A)', 'Likelihood P(B|A)', 'Posterior P(A|B)']}
EDGE = ('Math edge cases, inline and display.\n\n```visual\n' + json.dumps(FLOW) + '\n```\n\n'
        'Fraction $\\frac{a_{n+1}}{a_n}$, sum $\\sum_{i=1}^{n} P(B\\mid A_i)P(A_i)$, set $\\{A, A^c\\}$, '
        'complement $A^c$, conditional $P(B|A)$ and $P(B\\mid A)$, absolute value $|r| < 1$ and $|a_n|$, '
        'superscript $e^{-kt}$.\n\n'
        '\\[P(A\\mid B)=\\frac{P(B\\mid A)\\,P(A)}{P(B\\mid A)\\,P(A)+P(B\\mid A^{c})\\,P(A^{c})}\\]\n\n'
        '$$S_n = a_1 + a_2 + a_3 + a_4 + a_5 + a_6 + a_7 + a_8 + a_9 + a_{10} + a_{11} + a_{12} + a_{13} + a_{14} + a_{15} '
        '+ a_{16} + a_{17} + a_{18} + a_{19} + a_{20} + a_{21} + a_{22} + a_{23} + a_{24} + a_{25} + a_{26}$$\n\n'
        f'A long unbroken word: {LONG_WORD} and a long link https://example.com/{"a" * 160}\n\n'
        '| n | a_n | S_n | ratio | root | limit | verdict | note |\n|---|---|---|---|---|---|---|---|\n'
        '| 1 | 1/2 | 0.5 | 0.5 | 0.5 | 0 | converges | geometric with ratio one half, so the sum is one |\n'
        '| 2 | 1/4 | 0.75 | 0.5 | 0.5 | 0 | converges | partial sums climb towards one but never pass it |\n\n'
        '```python\nterms = [1 / 2 ** k for k in range(1, 60)]; partial = sum(terms); print(partial, 1 - partial, abs(1 - partial) < 1e-12)  # a long line\n```\n')
HOSTILE = ('<p>Hostile <img src="h5-missing.png" onerror="window.__pwned=1"> <script>window.__pwned=2</script>'
           '<a href="javascript:window.__pwned=3">x</a><b onclick="window.__pwned=4">y</b>'
           '<div style="position:fixed;inset:0;background:red">cover</div><math><mi>x</mi></math></p>')

H5_ROUTES = r"""
const API = '/apps/learning-hub/api';
export const routes = [
  {method: 'GET', pattern: new RegExp(`^${API}/courses/math-analysis/study/([^/?]+)$`), handle: () => window.lhStudy()},
  {method: 'POST', pattern: new RegExp(`^${API}/render$`), handle: (m, b) => (window.__h5Hostile
    ? (b.items ? {items: b.items.map(i => ({id: i.id, html: window.__h5Hostile, engine: 'markdown', truncated: false}))}
               : {html: window.__h5Hostile, engine: 'markdown', truncated: false})
    : window.lhRender(b))},
];
"""

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">
<title>H5 rendering audit</title><link rel="stylesheet" href="{css}"></head>
<body style="margin:0"><div id="app"></div>
<script type="module">
import * as shell from '{fix}/shell.mjs';
import * as reader from '{fix}/reader.mjs';
import * as practice from '{fix}/practice.mjs';
import {{makeChat}} from './chat-fixture.mjs';
import * as h5 from './h5-routes.mjs';
const chat = makeChat(practice);
const table = [...h5.routes, ...chat.routes, ...practice.routes, ...reader.routes, ...shell.routes];
async function answer(method, path, body) {{
  for (const r of table) {{
    if (r.method !== method) continue;
    const m = path.match(r.pattern);
    if (m) return JSON.parse(JSON.stringify(await r.handle(m, body === undefined ? undefined : JSON.parse(JSON.stringify(body)), {{}}) ?? null));
  }}
  const e = new Error('HTTP 404: Unknown route'); e.status = 404; throw e;
}}
const transport = {{get: path => answer('GET', path), post: (path, body) => answer('POST', path, body)}};
const {{mountLearningHub}} = await import('{main}');
window.__lhHandle = mountLearningHub(document.getElementById('app'), {{api: transport, host: false}});
window.__lhReady = true;
</script></body></html>
"""

# Shared checks, run in the page over one surface root.
AUDIT = r"""(root) => {
  const R = root.getBoundingClientRect();
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const g = cv.getContext('2d', {willReadFrequently: true});
  const rgba = css => { g.clearRect(0, 0, 1, 1); g.fillStyle = 'rgba(0,0,0,0)'; g.fillStyle = css; g.fillRect(0, 0, 1, 1);
    const d = g.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (top, bottom) => { const a = top[3]; return [0, 1, 2].map(i => top[i] * a + bottom[i] * (1 - a)).concat(1); };
  function background(el) {
    const layers = [];
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const c = rgba(getComputedStyle(n).backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] >= 1) break;
    }
    let base = [255, 255, 255, 1];
    if (!layers.length || layers[layers.length - 1][3] < 1) base = rgba(getComputedStyle(document.body).backgroundColor)[3] ? rgba(getComputedStyle(document.body).backgroundColor) : base;
    return layers.reverse().reduce((acc, c) => (c[3] >= 1 ? c : over(c, acc)), base);
  }
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const visible = el => { const s = getComputedStyle(el); return s.visibility !== 'hidden' && s.display !== 'none' && el.getClientRects().length > 0 && parseFloat(s.opacity) > 0.05; };
  const name = el => el.localName + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '') + (el.dataset.part ? `[${el.dataset.part}]` : '');
  const out = {raw: [], overflow: [], clipped: [], low: [], checked: 0, bg: 0, mathCount: root.querySelectorAll('math').length};
  // 1. raw markup in what a reader sees (math, its TeX annotation and code are excluded)
  const clone = root.cloneNode(true);
  clone.querySelectorAll('math, annotation, pre, code, svg, .lh-vh, textarea').forEach(n => n.remove());
  const text = clone.textContent;
  for (const [label, rx] of [['dollar', /\$[^\s$]/], ['tex-command', /\\(?:frac|sum|mid|left|right|operatorname|text|cdot|mathrm|sqrt|alpha|sigma|Omega|lim)\b/],
                              ['brace-script', /[\^_]\{/], ['fence', /```/], ['table-rule', /\|\s*:?-{3,}/], ['tag', /<\/?(?:p|div|span|math|mi|mo|b|em)\b[^>]*>/]]) {
    const m = text.match(rx);
    if (m) out.raw.push(`${label}: …${text.slice(Math.max(0, m.index - 30), m.index + 40).replace(/\s+/g, ' ')}…`);
  }
  // 2. width: the surface itself never scrolls sideways, and anything wider than it scrolls (or clips)
  //    inside a container of its own (a code block, a display formula, a table)
  if (root.scrollWidth > root.clientWidth + 2) out.overflow.push(`${name(root)} scrolls sideways: ${root.scrollWidth} > ${root.clientWidth}`);
  const all = [root, ...root.querySelectorAll('*')].filter(e => !e.closest('svg') || e.localName === 'svg');
  for (const e of all) {
    if (!visible(e)) continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.right > R.right + 1.5 || r.left < R.left - 1.5) {
      let held = false;
      for (let a = e.parentElement; a && root.contains(a); a = a.parentElement) {
        const s = getComputedStyle(a);
        if (/(auto|scroll|hidden|clip)/.test(s.overflowX) && a.getBoundingClientRect().right <= R.right + 1.5) { held = true; break; }
      }
      if (!held) out.overflow.push(`${name(e)} right=${Math.round(r.right)} > ${Math.round(R.right)}`);
    }
    const s = getComputedStyle(e);
    if (/hidden|clip/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 2 && s.textOverflow !== 'ellipsis' && e.textContent.trim()
        && !['svg', 'textarea', 'input', 'button'].includes(e.localName) && !e.closest('.lh-vh'))
      out.clipped.push(`${name(e)} scroll=${e.scrollWidth} client=${e.clientWidth}`);
  }
  // 3. contrast of every element that holds text directly (disabled controls are exempt)
  for (const e of all) {
    if (e.localName === 'svg' || !visible(e) || e.closest('[disabled], [aria-disabled="true"], .lh-vh, svg')) continue;
    const own = Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const s = getComputedStyle(e);
    const fg = rgba(s.color), bg = background(e);
    const shown = fg[3] < 1 ? over(fg, bg) : fg;
    const px = parseFloat(s.fontSize), bold = parseInt(s.fontWeight, 10) >= 700;
    const need = px >= 24 || (px >= 18.66 && bold) ? 3 : 4.5;
    const cr = ratio(shown, bg);
    out.checked += 1;
    if (cr < need) out.low.push(`${name(e)} "${e.textContent.trim().slice(0, 30)}" ${cr.toFixed(2)} < ${need}`);
  }
  out.bg = lum(background(root));
  return out;
}"""


def boot(harness, tmp_path, *, hash_, theme='light', cfg=None, hostile=None, extra_messages=None, viewport=(1440, 1100)):
    fixture = CHAT_FIXTURE
    if extra_messages:
        anchor = "content: cfg.firstReply || 'The **ratio test** compares $|a_{n+1}/a_n|$ with 1.', seq: 2}]"
        assert fixture.count(anchor) == 1
        fixture = fixture.replace(anchor, anchor[:-1] + ', ...(cfg.extra || [])]')
    (tmp_path / 'chat-fixture.mjs').write_text(fixture, encoding='utf-8')
    (tmp_path / 'h5-routes.mjs').write_text(H5_ROUTES, encoding='utf-8')
    page_file = tmp_path / 'h5.html'
    page_file.write_text(PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), fix=FIX.as_uri(),
                                     main=(LH / 'ui' / 'app' / 'main.mjs').as_uri()), encoding='utf-8')
    h = harness(viewport=viewport, color_scheme=theme)
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.expose_function('lhStudy', lambda: STUDY_RESULT())
    conf = dict(cfg or {})
    if extra_messages:
        conf['extra'] = extra_messages
    init = 'window.__chatCfg = ' + json.dumps(conf) + ';'
    if hostile:
        init += 'window.__h5Hostile = ' + json.dumps(hostile) + ';'
    page.add_init_script(init)
    page.goto(page_file.as_uri() + hash_, timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    page.locator('.lh-seg label', has_text=theme.capitalize()).first.click()
    return h, page


_STUDY = {}


def STUDY_RESULT():
    """Statistics 1.4 from the current contract, through the real bridge (cached per run)."""
    if 'r' not in _STUDY:
        import tempfile
        eng = rb.load_engines(LP)
        contract = json.loads((LP / 'input' / 'statistics' / 'study_package.json').read_text(encoding='utf-8'))
        data = pathlib.Path(tempfile.mkdtemp(prefix='h5-study-'))
        (data / 'guides' / 'statistics').mkdir(parents=True)
        (data / 'guides' / 'statistics' / 'learner_view.json').write_text(
            json.dumps(eng['learner_view'].learner_view(contract), ensure_ascii=False), encoding='utf-8')
        _STUDY['r'] = rb.study_section('statistics', 's-1-4', root=LP, data_root=data, engines=eng)
    return _STUDY['r']


def audit(page, selector):
    return page.evaluate(f'(() => ({AUDIT})(document.querySelector({json.dumps(selector)})))()')


def assert_audit(a, theme, *, raw=True, where=''):
    assert a['checked'] > 0, f'{where}: no text was checked'
    if raw:
        assert a['raw'] == [], f'{where}: raw markup {a["raw"]}'
    assert a['overflow'] == [], f'{where}: overflow {a["overflow"][:6]}'
    assert a['clipped'] == [], f'{where}: clipped {a["clipped"][:6]}'
    assert a['low'] == [], f'{where}: low contrast {a["low"][:8]}'
    assert (a['bg'] < 0.2) if theme == 'dark' else (a['bg'] > 0.6), f'{where}: background luminance {a["bg"]:.3f} for {theme}'


def shot(page, shots_dir, selector, name):
    path = shots_dir / f'h5-{name}.png'
    page.locator(selector).first.screenshot(path=str(path))
    assert path.stat().st_size > 3000
    return path


def no_errors(h):
    assert h.non_file_requests() == []
    assert h.app_errors() == [], h.app_errors()


# ---------- the Key points card (Luis's screenshot) ----------

@pytest.mark.parametrize('theme', THEMES)
def test_key_points_card_renders_math_and_is_readable(harness, tmp_path, shots_dir, theme):
    h, page = boot(harness, tmp_path, hash_='#/math-analysis/unit-1/sec-1-2/study', theme=theme)
    card = '#lh-panel-study .lh-reader aside.focus'
    page.wait_for_selector(card, timeout=15000)
    page.mouse.move(0, 0)
    kp = page.locator(f'{card} li[data-atom="key_points/1"] math')
    assert kp.count() >= 1 and kp.first.is_visible()
    assert page.locator(f'{card} mark').count() == 0, 'no stray highlight in the card'
    a = audit(page, card)
    assert a['mathCount'] >= 3, a
    assert_audit(a, theme, where=f'key points {theme}')
    shot(page, shots_dir, card, f'key-points-{theme}')
    lesson = audit(page, '#lh-panel-study .lh-reader')
    assert_audit(lesson, theme, raw=False, where=f'lesson {theme}')
    page.locator('#lh-panel-study .lh-reader').screenshot(path=str(shots_dir / f'h5-study-lesson-{theme}.png'))
    no_errors(h)


# ---------- the tutor chat: bubbles, streaming, stopped, math edge cases, long content ----------

@pytest.mark.parametrize('theme', THEMES)
def test_tutor_bubbles_math_and_long_content(harness, tmp_path, shots_dir, theme):
    h, page = boot(harness, tmp_path, hash_='#/math-analysis/unit-1/sec-1-3/tutor', theme=theme,
                   cfg={'reply': EDGE}, extra_messages=STOPPED, viewport=(1440, 1600))
    page.wait_for_selector('#lh-panel-tutor .lh-msg[data-stopped="true"] .lh-bubble', timeout=15000)
    page.locator('#lh-panel-tutor textarea').fill('Show me the edge cases: ' + 'a long question that wraps. ' * 6)
    page.locator('#lh-panel-tutor button[type="submit"]').click()
    page.wait_for_selector('#lh-panel-tutor .lh-bubble[data-streaming]', timeout=15000)
    page.mouse.move(0, 0)
    shot(page, shots_dir, '#lh-panel-tutor .lh-tutor', f'tutor-streaming-{theme}')
    streaming = audit(page, '#lh-panel-tutor .lh-bubble[data-streaming]')
    assert streaming['overflow'] == [] and streaming['low'] == [], streaming
    page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble:not([data-streaming]) table', timeout=20000)
    page.wait_for_timeout(300)
    log = '#lh-panel-tutor .lh-log'
    page.evaluate("(() => { const all = document.querySelectorAll('#lh-panel-tutor .lh-msg.tutor'); all[all.length - 1].dataset.h5 = 'edge'; })()")
    reply = '#lh-panel-tutor .lh-msg.tutor[data-h5="edge"] .lh-bubble'
    assert page.locator(f'{reply} math').count() >= 10
    assert page.locator(f'{reply} math[display="block"]').count() >= 2
    assert page.locator(f'{reply} figure.lh-visual svg[role="img"]').first.is_visible()
    a = audit(page, log)
    assert_audit(a, theme, where=f'tutor log {theme}')
    stopped = audit(page, '#lh-panel-tutor .lh-msg[data-stopped="true"]')
    assert_audit(stopped, theme, where=f'stopped {theme}')
    page.evaluate(f"document.querySelector({json.dumps(log)}).scrollTop = 0")
    shot(page, shots_dir, '#lh-panel-tutor .lh-tutor', f'tutor-top-{theme}')
    page.evaluate(f"(() => {{ const l = document.querySelector({json.dumps(log)}); l.scrollTop = l.scrollHeight; }})()")
    shot(page, shots_dir, reply, f'tutor-edge-reply-{theme}')
    no_errors(h)


# ---------- quiz and flashcard popups, through the real renderer ----------

@pytest.mark.parametrize('theme', THEMES)
def test_quiz_and_flashcard_popups_render_math(harness, tmp_path, shots_dir, theme):
    h, page = boot(harness, tmp_path, hash_='#/math-analysis/unit-1/sec-1-3/practice', theme=theme)
    page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open]')
    page.wait_for_function("document.querySelector('dialog[open] math') !== null", timeout=10000)
    page.locator('dialog .lh-opt label', has_text='Ratio test').click()
    page.get_by_role('button', name='Check answer').click()
    page.wait_for_function("document.querySelectorAll('dialog[open] math').length >= 2", timeout=10000)
    page.mouse.move(0, 0)
    a = audit(page, 'dialog[open]')
    assert_audit(a, theme, where=f'quiz {theme}')
    shot(page, shots_dir, 'dialog[open]', f'quiz-{theme}')
    page.keyboard.press('Escape')
    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open].lh-cards-dialog')
    page.wait_for_timeout(700)
    shot(page, shots_dir, 'dialog[open]', f'flashcard-front-{theme}')
    page.get_by_role('button', name='Show answer').click()
    page.wait_for_function("document.querySelector('dialog[open] math') !== null", timeout=10000)
    page.wait_for_timeout(700)
    a = audit(page, 'dialog[open]')
    assert_audit(a, theme, where=f'flashcards {theme}')
    shot(page, shots_dir, 'dialog[open]', f'flashcard-back-{theme}')
    no_errors(h)


def test_popup_text_goes_through_the_client_filter(harness, tmp_path):
    """A compromised renderer cannot run script, load anything or cover the page from a quiz popup."""
    h, page = boot(harness, tmp_path, hash_='#/math-analysis/unit-1/sec-1-3/practice', hostile=HOSTILE)
    page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open]')
    page.wait_for_function("document.querySelector('dialog[open]').textContent.includes('Hostile')", timeout=10000)
    page.wait_for_timeout(400)
    dom = page.evaluate("""(() => { const d = document.querySelector('dialog[open]');
      return {pwned: window.__pwned || 0, img: d.querySelectorAll('img, script').length,
              on: Array.from(d.querySelectorAll('*')).filter(e => Array.from(e.attributes).some(a => a.name.startsWith('on'))).length,
              js: d.querySelectorAll('a[href^="javascript"]').length,
              styled: Array.from(d.querySelectorAll('[style]')).filter(e => !e.closest('svg')).length}; })()""")
    assert dom == {'pwned': 0, 'img': 0, 'on': 0, 'js': 0, 'styled': 0}, dom
    assert h.non_file_requests() == []


# ---------- artifacts (the five learning widgets) ----------

ARTIFACTS = [
    {'id': 'artifact-h5-1', 'kind': 'retrieval', 'title': 'Recall: Bayes', 'topic_id': 'sec-1-3',
     'question': 'Write $P(A\\mid B)$ for the partition $\\{A, A^c\\}$.',
     'answer': '$P(A\\mid B)=\\frac{P(B\\mid A)P(A)}{P(B\\mid A)P(A)+P(B\\mid A^c)P(A^c)}$', 'explanation': 'The denominator is $P(B)$.'},
    {'id': 'artifact-h5-2', 'kind': 'worked-steps', 'title': 'Geometric sum', 'topic_id': 'sec-1-3',
     'given': '$a=3$, $r=\\frac{1}{4}$', 'required': 'the sum $S$',
     'steps': [{'formula': '$S=\\frac{a}{1-r}$', 'why': 'valid because $|r|<1$'}, {'formula': '$S=\\frac{3}{3/4}=4$'}], 'answer': '$4$', 'check': '$3+0.75+0.1875+\\dots\\to 4$'},
    {'id': 'artifact-h5-3', 'kind': 'concept-map', 'title': 'Convergence tests', 'topic_id': 'sec-1-3',
     'nodes': [{'label': 'Ratio test', 'explanation': 'Look at $\\lim |a_{n+1}/a_n|$.', 'example': '$\\sum 1/2^n$'},
               {'label': 'Root test', 'explanation': 'Look at $\\lim \\sqrt[n]{|a_n|}$.'}]},
    {'id': 'artifact-h5-4', 'kind': 'fraction-division', 'title': 'Divide two fractions', 'topic_id': 'sec-1-3', 'values': [3, 4, 2, 5]},
    {'id': 'artifact-h5-5', 'kind': 'visual-story', 'title': 'Partial sums', 'topic_id': 'sec-1-3', 'summary': 'Partial sums approach a limit.',
     'steps': [{'title': 'Add a term', 'narration': 'Each step adds one term.', 'alt': 'Two boxes joined.',
                'nodes': [{'id': 'a', 'shape': 'round', 'x': 40, 'y': 60, 'width': 220, 'height': 90, 'color': '#2f6b4f', 'label': 'S_1 = 1/2'},
                          {'id': 'b', 'shape': 'rect', 'x': 320, 'y': 60, 'width': 260, 'height': 90, 'label': 'S_2 = 3/4'}]}]},
]

ART_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">
<title>H5 artifacts</title><link rel="stylesheet" href="{css}"></head>
<body style="margin:0"><div id="app" class="lh-app" data-theme="{theme}" data-appearance="{theme}" style="padding:24px;max-width:760px">
<div class="lh-card"><div id="arts" class="lh-stack"></div></div></div>
<script type="module">
import {{artifactCard}} from '{arts}';
import {{createRenderClient, ensureStyles}} from '{rc}';
const root = document.getElementById('app');
ensureStyles(root);
const api = {{post: async (path, body) => (path.endsWith('/render') ? window.lhRender(body) : {{session_id: 'session-1'}}), get: async () => ({{}}),
  paths: {{render: () => '/apps/learning-hub/api/render'}}, render: body => window.lhRender(body)}};
const render = createRenderClient(api);
for (const a of {arts_json}) {{
  const card = artifactCard(a, {{api, courseId: 'math-analysis', render, sessionId: 'session-1'}});
  document.getElementById('arts').appendChild(card);
  card.open = true;
}}
window.__lhReady = true;
</script></body></html>
"""


@pytest.mark.parametrize('theme', THEMES)
def test_artifact_widgets_render_math_and_are_readable(harness, tmp_path, shots_dir, theme):
    page_file = tmp_path / 'arts.html'
    page_file.write_text(ART_PAGE.format(css=(LH / 'ui' / 'app' / 'lh.css').as_uri(), theme=theme,
                                         arts=(LH / 'ui' / 'app' / 'artifacts' / 'index.mjs').as_uri(),
                                         rc=(LH / 'ui' / 'app' / 'render-client.mjs').as_uri(),
                                         arts_json=json.dumps(ARTIFACTS)), encoding='utf-8')
    h = harness(viewport=(900, 1400), color_scheme=theme)
    page = h.page
    page.expose_function('lhRender', lambda body: rb.render_request(body))
    page.goto(page_file.as_uri(), timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    page.wait_for_function("document.querySelectorAll('#arts math').length >= 4", timeout=15000)
    for b in page.locator('#arts button', has_text='Show the next step').all():
        b.click()
        b.click() if b.is_visible() else None
    page.wait_for_timeout(600)
    kinds = page.evaluate("Array.from(document.querySelectorAll('#arts details.lh-artifact')).map(d => [d.dataset.kind, d.querySelector('.lh-widget') ? 1 : 0])")
    assert sorted(k for k, ok in kinds if ok) == sorted(a['kind'] for a in ARTIFACTS), kinds
    a = audit(page, '#app')
    assert_audit(a, theme, where=f'artifacts {theme}')
    page.locator('#app').screenshot(path=str(shots_dir / f'h5-artifacts-{theme}.png'))
    no_errors(h)


# ---------- H2 cards (image viewer, audio, video, deck, diagram), H3 chips, H4 preview ----------
# Each runs in that item's own harness page (imported read-only) with H5's audit on top.
from test_h2_create_ui import ALL as H2_ALL, FENCED as H2_FENCED, card as h2_card, choose as h2_choose, open_h2  # noqa: E402
from test_h3_offers_ui import BAYES, CARDS, QUIZ, live_reply, open_page, page_file  # noqa: E402,F401
from test_h4_pack_ui import data, open_pack  # noqa: E402,F401


@pytest.mark.parametrize('theme', THEMES)
def test_h2_cards_and_image_viewer_are_readable(harness, shots_dir, theme):
    h, page = open_h2(harness, {'theme': theme}, color_scheme=theme, viewport=(1000, 900))
    for kind, _ in H2_ALL:
        h2_choose(page, kind)
        if kind == 'diagram':
            h2_card(page, 'diagram', 'waiting')
            page.evaluate('t => window.__h2.reply(t)', H2_FENCED)
        h2_card(page, kind, 'done')
    page.locator('.lh-mc[data-kind="podcast"] [data-part="transcript-toggle"]').click()
    page.wait_for_function("Array.from(document.querySelectorAll('.lh-mc img')).every(i => i.complete)")
    a = audit(page, '#h2-log')
    assert_audit(a, theme, raw=True, where=f'h2 cards {theme}')
    page.locator('.lh-mc[data-kind="image"]').get_by_role('button', name=re.compile('larger', re.I)).click()
    page.wait_for_selector('dialog[open] img')
    page.wait_for_function("document.querySelector('dialog[open] img').complete")
    page.mouse.move(0, 0)
    d = audit(page, 'dialog[open]')
    assert_audit(d, theme, where=f'h2 image viewer {theme}')
    box = page.locator('dialog[open] img').bounding_box()
    assert box and box['width'] > 100 and box['x'] >= 0 and box['x'] + box['width'] <= 1000 and box['y'] + box['height'] <= 900, box
    page.locator('dialog[open]').screenshot(path=str(shots_dir / f'h5-image-viewer-{theme}.png'))


@pytest.mark.parametrize('theme', THEMES)
def test_h3_chips_and_settings_are_readable(open_page, shots_dir, theme):
    h = open_page({'mode': 'ask', 'autoDelayMs': 60000}, scheme=theme)
    page = h.page
    r1 = live_reply(page, 'Bayes turns a likelihood into a posterior. ' * 4, [BAYES, CARDS])
    page.locator(f'#{r1} .lh-offer').nth(1).wait_for()
    page.get_by_role('radio', name='Auto', exact=True).check()
    page.wait_for_function("document.querySelector('.lh-offer-status').textContent === 'Saved: Auto.'")
    r2 = live_reply(page, 'Try it yourself.', [QUIZ])
    page.locator(f'#{r2} .lh-offer-note[data-state=auto]').wait_for()
    a = audit(page, '#app .stage')
    assert_audit(a, theme, raw=False, where=f'h3 {theme}')
    page.screenshot(path=str(shots_dir / f'h5-h3-chips-{theme}.png'))


@pytest.mark.parametrize('theme', THEMES)
def test_h4_preview_and_saved_card_are_readable(open_pack, shots_dir, theme):
    h = open_pack(theme=theme)
    page = h.page
    page.locator('[data-part="end-session"]').click()
    page.locator('dialog.lh-pack-dialog').wait_for()
    page.mouse.move(0, 0)
    a = audit(page, 'dialog.lh-pack-dialog')
    assert_audit(a, theme, raw=False, where=f'h4 preview {theme}')
    page.locator('dialog.lh-pack-dialog').screenshot(path=str(shots_dir / f'h5-h4-preview-{theme}.png'))
    page.locator('dialog.lh-pack-dialog [data-part="pack-save"]').click()
    saved = page.locator('[data-part="pack-card"][data-state="saved"]')
    saved.wait_for()
    a = audit(page, '[data-part="pack-card"][data-state="saved"]')
    assert_audit(a, theme, raw=False, where=f'h4 saved {theme}')
    saved.screenshot(path=str(shots_dir / f'h5-h4-saved-{theme}.png'))
