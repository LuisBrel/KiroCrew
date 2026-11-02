"""G3 reading layout in the app: the reading width (comfortable / wide / full) in the store, on the
page and saved, the sidebar index (numbers, collapse with aria-expanded, current section kept in
view, search by number, priority helper), contrast and focus in both themes, print, and the
shipped method-cards stylesheet that ui/index.mjs links after lh.css."""
import json
import pathlib

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
HARNESS_DIR = LH / 'tests' / 'ui' / 'harness'
STUDY = '#/math-analysis/unit-1/sec-1-2/study'
FIXTURES = ['shell', 'reader']


def url(rel):
    return (LH / rel).resolve().as_uri()


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps(url(rel))};" for name, rel in pairs)


# ---------- pure modules ----------

def test_reading_width_lives_in_the_store_and_beside_the_appearance(run_node):
    out = run_node(imports(('s', 'ui/app/store.mjs'), ('t', 'ui/app/theme.mjs')) + r"""
const mem = {}; const storage = {getItem: k => mem[k] ?? null, setItem: (k, v) => { mem[k] = v; }};
const res = {widths: s.READING_WIDTHS, def: s.DEFAULT_READING_WIDTH, empty: s.readReadingWidth(storage)};
t.writePref(storage, 'dark');
res.wrote = s.writeReadingWidth(storage, 'full');
res.saved = s.readReadingWidth(storage); res.raw = JSON.parse(mem[t.STORAGE_KEY]);
t.writePref(storage, 'light'); res.afterTheme = JSON.parse(mem[t.STORAGE_KEY]);
res.bad = s.writeReadingWidth(storage, 'huge');
mem[t.STORAGE_KEY] = '{oops'; res.corrupt = s.readReadingWidth(storage);
res.denied = s.readReadingWidth({getItem() { throw new Error('denied'); }});
const st = s.createStore({});
res.set = [s.setReadingWidth(st, 'comfortable'), s.setReadingWidth(st, 'comfortable'), s.setReadingWidth(st, 'nope')];
res.state = st.get().reading;
console.log(JSON.stringify(res));
""")
    assert out['widths'] == ['comfortable', 'wide', 'full'] and out['def'] == 'wide' and out['empty'] == 'wide'
    assert out['wrote'] is True and out['saved'] == 'full'
    assert out['raw'] == {'appearance': 'dark', 'readingWidth': 'full'}
    assert out['afterTheme'] == {'appearance': 'light', 'readingWidth': 'full'}, 'the theme keeps the width'
    assert out['bad'] is False and out['corrupt'] == 'wide' and out['denied'] == 'wide'
    assert out['set'] == [True, False, False] and out['state'] == {'width': 'comfortable'}


def test_section_numbers_and_priorities(run_node):
    out = run_node(imports(('sh', 'ui/app/shell.mjs')) + r"""
const u = {id: 'u', title: 'X'};
console.log(JSON.stringify({
  n: [sh.sectionNumber(u, 0, {title: 'A'}, 0), sh.sectionNumber(u, 2, {title: 'A'}, 3), sh.sectionNumber({number: '7'}, 0, {title: 'A'}, 1),
      sh.sectionNumber(u, 0, {title: 'A', number: '4.9'}, 0), sh.sectionNumber(u, 0, {title: '2.1 Already numbered'}, 0)],
  p: [sh.priorityOf('HIGH'), sh.priorityOf('Medium'), sh.priorityOf('low'), sh.priorityOf(''), sh.priorityOf('urgent?')]}));
""")
    assert out['n'] == ['1.1', '3.4', '7.2', '4.9', '']
    assert out['p'] == [{'key': 'high', 'label': 'High'}, {'key': 'medium', 'label': 'Medium'},
                        {'key': 'low', 'label': 'Low'}, None, None]


# ---------- Chromium over file:// ----------

def boot(harness, hash_=STUDY, viewport=(1440, 1000), color_scheme='light'):
    h = harness(viewport=viewport, color_scheme=color_scheme)
    page = h.open({'fixtures': FIXTURES}, hash_)
    if hash_.endswith('/study'):
        page.wait_for_selector('#lh-panel-study .lh-reader article.lesson, #lh-panel-study [data-state]', timeout=10000)
    return h, page


def assert_clean(h):
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def reader_box(page):
    return page.evaluate("""(() => { const r = document.querySelector('#lh-panel-study .lh-reader').getBoundingClientRect();
      const s = document.querySelector('#lh-panel-study .lh-study-side').getBoundingClientRect();
      return {width: Math.round(r.width), sideBelow: s.top >= r.bottom - 1, sideRight: s.left >= r.right - 1}; })()""")


def content_max(page):
    return page.evaluate("getComputedStyle(document.querySelector('.lh-content')).maxWidth")


def test_reading_width_defaults_to_wide_switches_and_persists(harness):
    h, page = boot(harness)
    app = page.locator('.lh-app')
    seg = page.locator('#lh-panel-study [data-part="width"]')
    assert app.get_attribute('data-reading-width') == 'wide' and seg.locator('input[value="wide"]').is_checked()
    assert seg.locator('legend').inner_text() == 'Reading width'
    wide = reader_box(page)
    assert content_max(page) == '1600px' and wide['width'] >= 900 and wide['sideBelow']
    seg.locator('label', has_text='Comfortable').click()
    assert app.get_attribute('data-reading-width') == 'comfortable'
    comfortable = reader_box(page)
    assert comfortable['width'] <= 640 and comfortable['sideRight'] and content_max(page) == '1240px'
    saved = json.loads(page.evaluate("localStorage.getItem('learning-hub:ui:v1')"))
    assert saved['readingWidth'] == 'comfortable'
    page.reload()
    page.wait_for_function('window.__lhReady === true')
    page.wait_for_selector('#lh-panel-study .lh-reader article.lesson')
    assert app.get_attribute('data-reading-width') == 'comfortable' and seg.locator('input[value="comfortable"]').is_checked()
    assert reader_box(page)['width'] == comfortable['width']
    seg.locator('input[value="comfortable"]').focus()
    page.keyboard.press('ArrowRight')
    assert app.get_attribute('data-reading-width') == 'wide'
    page.keyboard.press('ArrowRight')
    assert app.get_attribute('data-reading-width') == 'full'
    full = reader_box(page)
    # At this pane width the 'wide' cap (120ch) does not bind -- the pane itself does -- so full
    # cannot be *wider* here, only never narrower. The strict relation is asserted at 1920 px, where
    # the cap does bind (see test_wide_keeps_the_side_column_on_a_very_wide_pane).
    assert full['width'] >= wide['width'] and full['sideBelow'] and content_max(page) == 'none'
    page.locator('#lh-tab-home').click()
    assert content_max(page) == '1240px', 'only the study view changes width'
    assert_clean(h)


def test_wide_keeps_the_side_column_on_a_very_wide_pane(harness):
    h, page = boot(harness, viewport=(1920, 1000))
    box = reader_box(page)
    assert box['sideRight'] and box['width'] >= 900
    # In a pane this wide the reader cap DOES bind, so 'full' must measurably widen it.
    page.locator('#lh-panel-study [data-part="width"] label', has_text='Full').click()
    assert page.locator('.lh-app').get_attribute('data-reading-width') == 'full'
    full = reader_box(page)
    assert full['width'] > box['width'], (full['width'], box['width'])
    assert content_max(page) == 'none'
    assert_clean(h)


def test_study_workspace_is_centered_in_a_wide_pane(harness):
    h, page = boot(harness, viewport=(1920, 1000))
    gaps = page.evaluate("""(() => {
      const panel = document.querySelector('#lh-panel-study').getBoundingClientRect();
      const study = document.querySelector('#lh-panel-study .lh-study').getBoundingClientRect();
      return {left: study.left - panel.left, right: panel.right - study.right, width: study.width, panel: panel.width};
    })()""")
    assert gaps["width"] <= 1320
    assert abs(gaps["left"] - gaps["right"]) <= 2, gaps
    assert_clean(h)


def test_sidebar_numbers_collapse_search_and_current(harness):
    h, page = boot(harness)
    nums = page.evaluate("[...document.querySelectorAll('.lh-tree a.lh-sec')].map(a => a.dataset.num)")
    assert nums == ['1.1', '1.2', '1.3', '1.4', '2.1', '2.2', '2.3', '3.1', '3.2', '4.1', '4.2']
    assert page.evaluate("getComputedStyle(document.querySelector('.lh-tree a.lh-sec'), '::before').content") == '"1.1"'
    current = page.locator('.lh-tree a.lh-sec[aria-current="page"]')
    assert current.count() == 1 and current.locator('.lh-sec-title').inner_text() == page.locator('h1.lh-title').inner_text()
    one = page.locator('.lh-tree details[data-unit="unit-1"] > summary')
    two = page.locator('.lh-tree details[data-unit="unit-2"] > summary')
    assert one.get_attribute('aria-expanded') == 'true' and two.get_attribute('aria-expanded') == 'false'
    two.focus()
    page.keyboard.press('Enter')
    page.wait_for_function("document.querySelector('.lh-tree details[data-unit=\"unit-2\"] > summary').getAttribute('aria-expanded') === 'true'")
    assert page.locator('.lh-tree details[data-unit="unit-2"]').get_attribute('open') is not None
    page.keyboard.press('Space')
    page.wait_for_function("document.querySelector('.lh-tree details[data-unit=\"unit-2\"] > summary').getAttribute('aria-expanded') === 'false'")
    page.locator('.lh-search input').fill('2.3')
    visible = page.evaluate("[...document.querySelectorAll('.lh-tree a.lh-sec')].filter(a => a.getClientRects().length).map(a => a.dataset.num)")
    assert visible == ['2.3']
    page.locator('.lh-search input').fill('')
    assert_clean(h)


def test_the_open_section_stays_in_view_inside_the_sidebar(harness):
    h, page = boot(harness, viewport=(1440, 460))
    page.evaluate("document.querySelectorAll('.lh-tree details').forEach(d => { d.open = true; })")
    page.evaluate("document.querySelector('.lh-sidebar').scrollTop = 0")
    page.evaluate("location.hash = '#/math-analysis/unit-4/sec-4-2/study'")
    page.wait_for_function("document.querySelector('.lh-tree a.lh-sec[aria-current=\"page\"]')?.dataset.num === '4.2'")
    inside = page.evaluate("""(() => { const s = document.querySelector('.lh-sidebar'), a = s.querySelector('a.lh-sec[aria-current="page"]');
      const b = s.getBoundingClientRect(), r = a.getBoundingClientRect();
      return {scrollable: s.scrollHeight > s.clientHeight, top: r.top >= b.top, bottom: r.bottom <= b.bottom, page: window.scrollY}; })()""")
    assert inside['scrollable'] and inside['top'] and inside['bottom'], inside
    assert_clean(h)


CONTRAST_JS = r"""(sels) => {
  const parse = c => {
    let m = c.match(/^rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; }
    m = c.match(/^color\(srgb\s+([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s\/]+/).filter(Boolean).map(Number); return {r: p[0] * 255, g: p[1] * 255, b: p[2] * 255, a: p.length > 3 ? p[3] : 1}; }
    return null;
  };
  const bg = el => { for (let n = el; n; n = n.parentElement) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0.5) return c; } return {r: 255, g: 255, b: 255, a: 1}; };
  const lum = c => [c.r, c.g, c.b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); })
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  return sels.map(([sel, pseudo]) => { const el = document.querySelector(sel);
    return [sel + (pseudo || ''), el ? Math.round(ratio(parse(getComputedStyle(el, pseudo || null).color), bg(el)) * 100) / 100 : null]; });
}"""
APP_PAIRS = [['.lh-tree a.lh-sec:not([aria-current]) .lh-sec-title', ''], ['.lh-tree a.lh-sec:not([aria-current])', '::before'],
             ['.lh-tree a.lh-sec[aria-current="page"] .lh-sec-title', ''], ['.lh-tree a.lh-sec[aria-current="page"]', '::before'],
             ['.lh-unit-title', ''], ['.lh-unit-pct', ''],
             ['#lh-panel-study [data-part="width"] input:checked + label', ''],
             ['#lh-panel-study [data-part="width"] input:not(:checked) + label', ''],
             ['#lh-panel-study .lh-reader p', ''], ['#lh-panel-study .lh-toolbar .lh-btn', '']]


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_both_themes_keep_contrast_and_visible_focus(harness, theme, shots_dir):
    h, page = boot(harness, color_scheme=theme)
    page.locator('.lh-topbar .lh-seg label', has_text=theme.capitalize()).click()
    assert page.locator('.lh-app').get_attribute('data-theme') == theme
    pairs = dict(page.evaluate(CONTRAST_JS, APP_PAIRS))
    assert all(v is not None for v in pairs.values()), pairs
    low = {k: v for k, v in pairs.items() if v < 4.5}
    assert not low, low
    page.locator('#lh-panel-study [data-part="width"] input[value="wide"]').focus()
    page.keyboard.press('ArrowLeft')
    label = page.evaluate("(() => { const i = document.activeElement; const l = i.nextElementSibling; const s = getComputedStyle(l);"
                          " return [i.value, i.matches(':focus-visible'), s.outlineStyle]; })()")
    assert label == ['comfortable', True, 'solid']
    page.screenshot(path=str(shots_dir / f'g3-app-study-{theme}.png'))
    assert_clean(h)


def test_print_hides_the_width_switch_and_the_sidebar(harness):
    h, page = boot(harness)
    page.emulate_media(media='print')
    shown = page.evaluate("['.lh-sidebar', '#lh-panel-study [data-part=\"width\"]'].map(s => getComputedStyle(document.querySelector(s)).display)")
    assert shown[0] == 'none'
    assert page.evaluate("document.querySelector('#lh-panel-study [data-part=\"width\"]').getClientRects().length") == 0
    assert_clean(h)


def test_method_cards_css_ships_and_is_linked_after_lh_css_with_no_failed_request(browser):
    """M's ruling (12:19): G2's method-cards.css is part of the app, linked unconditionally after lh.css."""
    css = LH / 'ui' / 'app' / 'method-cards.css'
    assert css.is_file() and css.stat().st_size > 0, 'ui/app/method-cards.css ships with the app'
    text = css.read_text(encoding='utf-8')
    assert '@import' not in text and 'url(' not in text, 'the stylesheet loads nothing else'
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = ctx.new_page()
    errors, failed, requests = [], [], []
    page.on('console', lambda m: m.type == 'error' and errors.append(m.text))
    page.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.on('request', lambda r: requests.append(r.url))
    page.add_init_script("window.__lhHarness = {mode: 'host', hostTheme: 'light', fixtures: ['shell']};")
    page.goto((HARNESS_DIR / 'index.html').as_uri(), timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    page.wait_for_selector('[data-part="progress-line"]', timeout=10000)
    links = "[...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.dataset.lhStyles || l.id)"
    assert page.evaluate(links) == ['learning-hub', 'learning-hub-method-cards'], 'right after lh.css'
    page.wait_for_function("(() => { const l = document.querySelector('link[data-lh-styles=\"learning-hub-method-cards\"]');"
                           " try { return !!l.sheet && l.sheet.cssRules.length > 0; } catch { return false; } })()")
    assert any(u.endswith('/ui/app/method-cards.css') for u in requests)
    assert failed == [] and errors == []
    assert [u for u in requests if not u.startswith('file:')] == []
    page.evaluate('window.__lhHost.unmount()')
    assert page.evaluate(links) == []
    ctx.close()


def test_sidebar_priority_badges_and_served_numbers_end_to_end(harness):
    """With G4's normalizeOutline keeping `priority` (and a served `number`), the sidebar shows them."""
    h = harness(viewport=(1440, 1000))
    page = h.open({'fixtures': ['shell', 'reader', 'layout-prio']}, STUDY)
    page.wait_for_selector('.lh-tree a.lh-sec .lh-sec-prio')
    prio = page.evaluate(f"import({json.dumps(url('tests/ui/harness/fixtures/layout-prio.mjs'))}).then(m => m.PRIORITIES)")
    want = {'HIGH': 'High', 'MEDIUM': 'Medium', 'LOW': 'Low', '': None}
    rows = page.evaluate("""[...document.querySelectorAll('.lh-tree a.lh-sec')].map(a => {
      const b = a.querySelector('.lh-sec-prio');
      return {num: a.dataset.num, badge: b ? b.firstChild.textContent : null, cls: b ? b.className : null,
              name: b ? b.textContent : null, title: b ? b.getAttribute('title') : null}; })""")
    order = ['sec-1-1', 'sec-1-2', 'sec-1-3', 'sec-1-4', 'sec-2-1', 'sec-2-2', 'sec-2-3', 'sec-3-1', 'sec-3-2', 'sec-4-1', 'sec-4-2']
    assert [r['badge'] for r in rows] == [want[prio[sid]] for sid in order]
    for r in rows:
        if r['badge']:
            assert r['cls'] == f"lh-sec-prio lh-prio-{r['badge'].lower()}"
            assert r['name'] == f"{r['badge']} priority" and r['title'] == f"{r['badge']} priority"
    assert [r['num'] for r in rows] == ['1.1', '1.2', '1.3', '1.4', '2.1', '2.2', '2.3', '3.1', '3.2', '4.1', '4.5'], 'a served number wins'
    page.locator('.lh-tree details[data-unit="unit-2"] > summary').click()
    for theme in ('light', 'dark'):
        page.locator('.lh-topbar .lh-seg label', has_text=theme.capitalize()).click()
        pairs = dict(page.evaluate(CONTRAST_JS, [['.lh-tree .lh-prio-high', ''], ['.lh-tree .lh-prio-medium', ''],
                                                 ['.lh-tree .lh-prio-low', ''],
                                                 ['.lh-tree a.lh-sec[aria-current="page"] .lh-sec-prio', '']]))
        assert all(v is not None and v >= 4.5 for v in pairs.values()), (theme, pairs)
    assert_clean(h)
