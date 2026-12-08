"""A2 acceptance: the zero-build GUI shell and design system.

Node runs the pure modules; Chromium (Python Playwright, file://, no network) runs the
shell against tests/ui/harness. Bug ids in test names are the plan's §4 acceptance
cases: U1 (failed load -> retry, never a permanent skeleton), U8 (URL state), U11
(WAI-ARIA tabs), U15 (views stay mounted), U25 (dialog focus), C20/C21 (tokens and
contrast in both themes).
"""
import json
import pathlib
import re
import subprocess

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
APP = LH / 'ui' / 'app'
MODULES = [LH / 'ui' / 'index.mjs'] + sorted(APP.rglob('*.mjs'))
CSS = (APP / 'lh.css').read_text(encoding='utf-8')
NOT_BUILT = {}  # every F9 view module now exists (B4 and C2 built them)
BUILT_B4 = {'study': 'Study', 'tutor': 'Tutor', 'notes': 'Notes', 'sources': 'Sources'}
BUILT_C2 = {'practice': 'Practice', 'progress': 'Progress', 'library': 'Library', 'studio': 'Content studio', 'owner': 'Owner tools'}
BUILT_DEGREE = {'degree': 'Degree'}
BUILT_MODULES = {'modules': 'Modules'}


def url(rel):
    return (LH / rel).resolve().as_uri()


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps(url(rel))};" for name, rel in pairs)


# ---------- syntax and layout ----------

@pytest.mark.parametrize('path', MODULES, ids=lambda p: p.relative_to(LH).as_posix())
def test_node_check(node_bin, path):
    r = subprocess.run([node_bin, '--check', str(path)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr


def test_ui_app_has_no_names_the_installer_drops():
    banned = {'data', 'output', 'preview'}
    hits = [p for p in APP.rglob('*') if set(p.relative_to(APP).parts) & banned or p.stem in banned]
    assert hits == []


def test_files_are_utf8_lf_without_bom():
    for p in MODULES + [APP / 'lh.css']:
        raw = p.read_bytes()
        assert not raw.startswith(b'\xef\xbb\xbf'), p
        assert b'\r\n' not in raw, p
        raw.decode('utf-8')


def test_css_is_scoped_and_has_motion_and_contrast_modes():
    body = re.sub(r'/\*.*?\*/', '', CSS, flags=re.S)
    assert ':root' not in body
    assert '@media (prefers-reduced-motion: reduce)' in body
    assert '@media (forced-colors: active)' in body
    for selector in re.findall(r'(?:^|[{};])\s*([^{}@;\s][^{}]*?)\{', body):
        depth, parts, cur = 0, [], ''
        for ch in selector:  # split on top-level commas only, not inside :is(...)
            depth += (ch == '(') - (ch == ')')
            if ch == ',' and depth == 0:
                parts.append(cur); cur = ''
            else:
                cur += ch
        for part in parts + [cur]:
            part = part.strip()
            if not part or part.startswith(('from', 'to', '50%')) or re.fullmatch(r'\d+%', part):
                continue
            assert part.startswith('.lh-'), f'unscoped selector: {part}'


def test_adapter_imports_only_the_host_map_and_the_app():
    text = (LH / 'ui' / 'index.mjs').read_text(encoding='utf-8')
    specs = re.findall(r"^import .* from '([^']+)';", text, flags=re.M)
    assert specs == ['react', '@kirocrew/app-sdk', './app/main.mjs']
    assert 'export default function' in text
    assert "new URL('./app/lh.css', import.meta.url)" in text


# ---------- tokens and contrast (C20, C21), read from lh.css itself ----------

def _block(selector):
    m = re.search(re.escape(selector) + r'\s*\{([^}]*)\}', CSS)
    assert m, selector
    return dict(re.findall(r'--lh-([a-z-]+):\s*(#[0-9a-fA-F]{6})', m.group(1)))


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix(a, b, pct):
    return [round(x * pct / 100 + y * (100 - pct) / 100) for x, y in zip(a, b)]


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_explicit_palettes_pass_aa(theme):
    t = {k: _rgb(v) for k, v in _block(f'.lh-app[data-appearance="{theme}"]').items()}
    soft = mix(t['accent'], t['card'], 7)
    pairs = {
        'text/bg': (t['text'], t['bg']), 'text/card': (t['text'], t['card']),
        'muted/bg': (t['muted'], t['bg']), 'muted/card': (t['muted'], t['card']),
        'accent/card': (t['accent'], t['card']), 'accent/bg': (t['accent'], t['bg']), 'accent/soft': (t['accent'], soft),
        'on-accent/accent': (t['on-accent'], t['accent']), 'danger/card': (t['danger'], t['card']),
        'success/card': (t['success'], t['card']), 'warning/card': (t['warning'], t['card']),
        'card/danger (danger button)': (t['card'], t['danger']), 'warning/bg': (t['warning'], t['bg']),
    }
    low = {k: round(contrast(*v), 2) for k, v in pairs.items() if contrast(*v) < 4.5}
    assert low == {}
    assert contrast(t['focus'], t['bg']) >= 3 and contrast(t['focus'], t['card']) >= 3


def test_auto_tokens_read_host_names_with_fallbacks():
    auto = re.search(r'\.lh-app \{([^}]*)\}', CSS).group(1)
    for host in ('bg', 'card', 'text', 'muted', 'border', 'accent'):
        assert re.search(rf'--lh-{host}: var\(--{host}, #[0-9a-f]{{6}}\)', auto), host
    assert '--foreground' not in CSS and '--muted-foreground' not in CSS and '--background' not in CSS


# ---------- pure modules under node ----------

def test_router_parse_format_and_navigation(run_node):
    out = run_node(imports(('r', 'ui/app/router.mjs')) + r"""
const views = ['home', 'study', 'practice'];
const res = {};
res.full = r.parseHash('#/math-analysis/unit-1/sec-1-3/study', views);
res.short = r.parseHash('#/math-analysis', views);
res.dash = r.parseHash('#/math-analysis/-/-/practice', views);
res.unknownView = r.parseHash('#/math-analysis/unit-1/sec-1-3/bogus', views);
res.badSegment = r.parseHash('#/math-analysis/%3Cscript%3E/x/study', views);
res.notOurs = r.parseHash('#lh-main', views);
res.encoded = r.parseHash('#/P0.5', views);
res.fmtHome = r.formatHash({course: 'math-analysis', view: 'home'});
res.fmtFull = r.formatHash({course: 'math-analysis', unit: 'unit-1', section: 'sec-1-3', view: 'study'});
res.fmtView = r.formatHash({course: 'math-analysis', view: 'practice'});
res.round = r.parseHash(r.formatHash(res.full), views);
res.nextCourse = r.nextRoute(res.full, {course: 'german'});
res.nextUnit = r.nextRoute(res.full, {unit: 'unit-2'});
res.nextView = r.nextRoute(res.full, {view: 'practice'});
res.host = [r.hostOwnsHash('#/apps/learning-hub'), r.hostOwnsHash('#/math-analysis')];
const pushed = [], listeners = {};
const win = {location: {hash: '#/math-analysis', pathname: '/x/index.html', search: '?q=1'},
  history: {state: null, pushState: (s, t, u) => { pushed.push(['push', u]); win.location.hash = u.slice(u.indexOf('#')); },
            replaceState: (s, t, u) => { pushed.push(['replace', u]); win.location.hash = u.slice(u.indexOf('#')); }},
  addEventListener: (n, f) => { listeners[n] = f; }, removeEventListener: n => { delete listeners[n]; }};
const seen = [];
const router = r.createRouter({win, views, onChange: x => seen.push(r.formatHash(x))});
router.navigate({unit: 'unit-1', section: 'sec-1-2', view: 'study'});
router.navigate({view: 'practice'}, {replace: true});
router.navigate({view: 'practice'});
win.location.hash = '#/german'; listeners.hashchange();
res.pushed = pushed; res.seen = seen; res.current = router.current(); res.memory = router.memory;
const mem = r.createRouter({win: {...win, location: {...win.location, hash: '#/apps/learning-hub'}}, views});
res.memoryMode = [mem.memory, mem.href({course: 'x'})];
router.dispose(); res.disposed = Object.keys(listeners);
console.log(JSON.stringify(res));
""")
    assert out['full'] == {'course': 'math-analysis', 'unit': 'unit-1', 'section': 'sec-1-3', 'view': 'study'}
    assert out['short'] == {'course': 'math-analysis', 'unit': None, 'section': None, 'view': 'home'}
    assert out['dash'] == {'course': 'math-analysis', 'unit': None, 'section': None, 'view': 'practice'}
    assert out['unknownView']['view'] == 'home'
    assert out['badSegment'] == {'course': 'math-analysis', 'unit': None, 'section': None, 'view': 'study'}
    assert out['notOurs']['course'] is None and out['encoded']['course'] == 'P0.5'
    assert out['fmtHome'] == '#/math-analysis'
    assert out['fmtFull'] == '#/math-analysis/unit-1/sec-1-3/study'
    assert out['fmtView'] == '#/math-analysis/-/-/practice'
    assert out['round'] == out['full']
    assert out['nextCourse'] == {'course': 'german', 'unit': None, 'section': None, 'view': 'home'}
    assert out['nextUnit'] == {'course': 'math-analysis', 'unit': 'unit-2', 'section': None, 'view': 'study'}
    assert out['nextView']['section'] == 'sec-1-3' and out['nextView']['view'] == 'practice'
    assert out['host'] == [True, False]
    assert out['pushed'] == [['push', '/x/index.html?q=1#/math-analysis/unit-1/sec-1-2/study'],
                             ['replace', '/x/index.html?q=1#/math-analysis/unit-1/sec-1-2/practice']]
    assert out['seen'][-1] == '#/german' and len(out['seen']) == 3
    assert out['memoryMode'] == [True, '#'] and out['disposed'] == []


def test_theme_resolution_storage_and_on_accent(run_node):
    out = run_node(imports(('t', 'ui/app/theme.mjs')) + r"""
const res = {};
res.resolve = [t.resolveTheme('auto', '', true), t.resolveTheme('auto', 'kiro-dark', false), t.resolveTheme('auto', 'light', true),
               t.resolveTheme('dark', 'light', false), t.resolveTheme('light', 'dark', true)];
const mem = {}; const storage = {getItem: k => mem[k] ?? null, setItem: (k, v) => { mem[k] = v; }};
res.empty = t.readPref(storage);
t.writePref(storage, 'dark'); res.saved = t.readPref(storage); res.raw = mem[t.STORAGE_KEY];
mem[t.STORAGE_KEY] = '{oops'; res.corrupt = t.readPref(storage);
res.denied = t.readPref({getItem() { throw new Error('denied'); }});
res.parse = [t.parseColor('#abc'), t.parseColor(' #385c49 '), t.parseColor('rgb(10, 20, 30)'), t.parseColor('oklch(1 0 0)')];
res.pick = [t.pickOnAccent('#00d492'), t.pickOnAccent('#385c49'), t.pickOnAccent('#b1d2ba'), t.pickOnAccent('nonsense')];
res.contrast = Math.round(t.contrast([255, 255, 255], [0, 0, 0]));
console.log(JSON.stringify(res));
""")
    assert out['resolve'] == ['dark', 'dark', 'light', 'dark', 'light']
    assert out['empty'] == 'auto' and out['saved'] == 'dark' and json.loads(out['raw']) == {'appearance': 'dark'}
    assert out['corrupt'] == 'auto' and out['denied'] == 'auto'
    assert out['parse'] == [[170, 187, 204], [56, 92, 73], [10, 20, 30], None]
    assert out['pick'] == ['#16271b', '#ffffff', '#16271b', None]
    assert out['contrast'] == 21


def test_api_paths_errors_and_shaping(run_node):
    out = run_node(imports(('a', 'ui/app/api.mjs')) + r"""
const res = {};
const p = a.paths;
res.paths = [p.courses(), p.course('math-analysis'), p.outline('math-analysis'), p.studySection('math-analysis', 'sec-1-3'),
  p.weakAreas('german'), p.proposal('p1', 'accept'), p.cardReview('c-9'), p.contentJob('j1'), p.source('python', 'book', {page: 2}),
  p.search('python', 'for loops & more'), p.tutorSend('german'), p.render(), p.germanB2(), p.studyTimerAction('pause')];
const bad = [];
for (const fn of [() => p.course('../etc'), () => p.course(''), () => p.course('a/b'), () => p.proposal('p1', 'delete'), () => p.course(5)]) {
  try { fn(); bad.push('passed'); } catch (e) { bad.push(e.kind); }
}
res.bad = bad;
res.kinds = [a.classify(Object.assign(new Error('x'), {status: 404})).kind, a.classify(new Error('HTTP 403: no')).kind,
  a.classify(new TypeError('Failed to fetch')).kind, a.classify(new Error('HTTP 500 boom')).kind];
res.friendly = ['HTTP 500: Traceback (most recent call last)', 'HTTP 404: Course record or route not found']
  .map(m => a.friendlyError(new Error(m)));
res.titles = [a.plainTitle('math-analysis', 'X'), a.plainTitle('P0.5', 'Section 1'), a.plainTitle('  Series:   Definition ', 'X'), a.plainTitle('', 'Fallback'), a.plainTitle('A1', 'X')];
res.outline = a.normalizeOutline({outline: {units: [{id: 'u1', title: 'One', sections: [{id: 's1', title: 'A', done: true, priority: 'HIGH', number: '1.1'}, {id: 'bad id', title: 'B'}, {id: 's3', status: 'completed', priority: null, number: '  '}, {id: 's4', title: 'D', number: 4}]},
  {id: '../x', title: 'Bad', sections: [{id: 's9'}]}, {id: 'u2', title: 'Empty', sections: []}]}});
res.noOutline = a.normalizeOutline({units: []});
res.topics = a.outlineFromTopics({course: {topics: [{id: 'a1', kind: 'unit', title: 'Beginner'}, {id: 'a1-1', parent_id: 'a1', title: 'Hello'}, {id: 'lone', title: 'Lone topic'}]},
  topics: {'a1-1': {status: 'mastered'}}});
res.flat = a.outlineFromTopics({topics: {t1: {title: 'First'}, t2: {title: 't-2.1'}}});
res.weak = a.normalizeWeakAreas({topics: [{topic_id: 's1', score: 0.2, title: 'Low', why: ['a', 3]}, {topic_id: 's2', score: 0.9, label: 'weak', why: 'b'},
  {topic_id: 's3', score: 0.5, label: 'insufficient evidence'}, {topic_id: 's4', score: 0}]});
res.courses = a.normalizeCourses({courses: [{id: 'math-analysis', title: 'Maths', study: {this_week_minutes: 0}}, {id: 'german'}, {id: '../x', title: 'Bad'}]});
const api = a.createApi({get: () => new Promise(() => {}), post: () => Promise.resolve({ok: 1})}, {timeoutMs: 50});
try { await api.courses(); res.timeout = 'resolved'; } catch (e) { res.timeout = e.kind; }
res.post = await api.post(p.render(), {text: 'x'});
console.log(JSON.stringify(res));
""")
    base = '/apps/learning-hub/api'
    assert out['paths'] == [f'{base}/courses', f'{base}/courses/math-analysis', f'{base}/courses/math-analysis/outline',
                            f'{base}/courses/math-analysis/study/sec-1-3', f'{base}/courses/german/weak-areas',
                            f'{base}/tutor/proposals/p1/accept', f'{base}/practice/cards/c-9/review', f'{base}/content/jobs/j1',
                            f'{base}/courses/python/sources/book?page=2&offset=0&limit=4000',
                            f'{base}/courses/python/search?q=for+loops+%26+more', '/api/apps/learning-hub/tutor/german/send',
                            f'{base}/render', f'{base}/study/german-b2', f'{base}/study/timer/pause']
    assert out['bad'] == ['bad-id'] * 5
    assert out['kinds'] == ['not-found', 'denied', 'offline', 'server']
    for msg in out['friendly']:
        assert not re.search(r'\d|HTTP|Traceback|route', msg), msg
    assert out['titles'] == ['Math analysis', 'Section 1', 'Series: Definition', 'Fallback', 'A1']
    # G3: priority is always kept ('' when absent); number only when served (non-blank string or finite number)
    assert out['outline'] == {'units': [{'id': 'u1', 'title': 'One', 'sections': [
        {'id': 's1', 'title': 'A', 'done': True, 'priority': 'HIGH', 'number': '1.1'},
        {'id': 's3', 'title': 'Section 2', 'done': True, 'priority': ''},
        {'id': 's4', 'title': 'D', 'done': False, 'priority': '', 'number': '4'}]}],
                              'source': 'outline'}
    assert out['noOutline'] is None
    assert [u['title'] for u in out['topics']['units']] == ['Beginner', 'More topics']
    assert out['topics']['units'][0]['sections'] == [{'id': 'a1-1', 'title': 'Hello', 'done': True}]
    assert out['flat']['units'][0]['title'] == 'All topics' and out['flat']['units'][0]['sections'][1]['title'] == 'Section 2'
    assert [w['title'] for w in out['weak']['weak']] == ['Topic 1', 'Low'] and out['weak']['insufficient'] == 1
    assert out['weak']['weak'][1]['why'] == 'a' and out['weak']['weak'][0]['topicId'] == 's2'
    assert out['courses'] == [{'id': 'math-analysis', 'title': 'Maths', 'weekMinutes': 0}, {'id': 'german', 'title': 'German', 'weekMinutes': None}]
    assert out['timeout'] == 'timeout' and out['post'] == {'ok': 1}


def test_store_selectors_and_minutes(run_node):
    out = run_node(imports(('s', 'ui/app/store.mjs')) + r"""
const res = {};
const store = s.createStore({a: 1, b: {x: 1}});
const seen = [];
const off = store.subscribe((n, p) => seen.push([p.a, n.a]));
store.set({a: 2}); store.set(st => ({a: st.a + 1})); store.set(null); off(); store.set({a: 9});
res.seen = seen; res.state = store.get();
const outline = {units: [{id: 'u1', title: 'One', sections: [{id: 's1', done: true}, {id: 's2', done: false}]},
                         {id: 'u2', title: 'Two', sections: [{id: 's3', done: false}]}]};
res.stats = s.outlineStats(outline);
res.next = s.nextSection(outline).section.id;
res.allDone = s.nextSection({units: [{id: 'u', sections: [{id: 'z', done: true}]}]}).section.id;
res.none = s.nextSection({units: []});
res.find = [s.findSection(outline, 'u2', 's3').sectionIndex, s.findSection(outline, 'u1', null).sectionIndex, s.findSection(outline, 'nope', 's1')];
res.minutes = [s.formatMinutes(0), s.formatMinutes(59.4), s.formatMinutes(60), s.formatMinutes(135), s.formatMinutes(null), s.formatMinutes(-1)];
console.log(JSON.stringify(res));
""")
    assert out['seen'] == [[1, 2], [2, 3]] and out['state']['a'] == 9 and out['state']['b'] == {'x': 1}
    assert out['stats']['done'] == 1 and out['stats']['total'] == 3 and out['stats']['pct'] == 33
    assert [u['pct'] for u in out['stats']['units']] == [50, 0]
    assert out['next'] == 's2' and out['allDone'] == 'z' and out['none'] is None
    assert out['find'] == [0, -1, None]
    assert out['minutes'] == ['0 min', '59 min', '1 h', '2 h 15 min', None, None]


def test_view_registry_covers_f9_and_falls_back(run_node):
    out = run_node(imports(('v', 'ui/app/views/index.mjs'), ('home', 'ui/app/views/home.mjs')) + r"""
const res = {};
res.ids = v.VIEW_IDS;
res.labels = v.VIEWS.map(x => x.label);
res.tabs = v.VIEWS.filter(x => x.placement === 'tab').map(x => x.id);
res.studio = v.moduleUrl(v.viewById('studio'));
res.study = v.moduleUrl(v.viewById('study'));
res.missing = await v.loadView('study', async () => { throw new TypeError('Failed to fetch dynamically imported module'); });
res.noMount = await v.loadView('study', async () => ({}));
res.ok = typeof (await v.loadView('home')).mount;
res.unknown = await v.loadView('nonsense');
res.homeExports = Object.keys(home).sort();
const outline = {units: [{id: 'unit-1', title: 'Sequences', sections: [{id: 'sec-1-3', title: 'Convergence tests'}]}]};
res.notes = [home.plainNote('Work through sec-1-3 next.', outline), home.plainNote('Revisit P0.5 tomorrow.', outline),
             home.plainNote('Read the whole well-known proof.', outline), home.plainNote('', outline)];
console.log(JSON.stringify(res));
""")
    assert out['ids'] == ['home', 'degree', 'paths', 'modules', 'study', 'tutor', 'projects', 'practice', 'exam-prep', 'progress', 'library', 'studio', 'notes', 'sources', 'owner']
    assert out['tabs'] == ['home', 'degree', 'paths', 'modules', 'study', 'tutor', 'projects', 'practice', 'exam-prep', 'progress', 'library', 'studio']
    for label in out['labels']:
        assert re.fullmatch(r'[A-Z][a-z]+(?: [a-z]+)*', label), label
    assert out['studio'].endswith('/ui/app/content-studio.mjs') and out['study'].endswith('/ui/app/views/study.mjs')
    assert out['missing'] is None and out['noMount'] is None and out['ok'] == 'function' and out['unknown'] is None
    assert 'mount' in out['homeExports']
    assert out['notes'] == ['Work through Convergence tests next.', None, 'Read the whole well-known proof.', None]


# ---------- Chromium over file:// ----------

def boot(harness, config=None, hash_='', **context):
    h = harness(**context)
    page = h.open(config, hash_)
    return h, page


def wait_home(page, title='Mathematics: Analysis'):
    page.wait_for_selector('[data-part="progress-line"]', timeout=10000)
    assert page.locator('h1.lh-title').inner_text() == title


def test_home_guided_study_opens_the_guided_surface_inside_tutor(harness):
    h = harness()
    page = h.open({'fixtures': ['shell', 'practice', 'reader', 'exam-plan']}, '#/math-analysis')
    wait_home(page)
    page.get_by_role('button', name='Start Guided Study').click()
    page.wait_for_selector('.lh-panel[data-view="tutor"]:not([hidden])')
    assert page.locator('#lh-tab-tutor').get_attribute('aria-selected') == 'true'
    assert page.locator('#lh-panel-tutor [data-part="guided-study-button"]').get_attribute('aria-expanded') == 'true'
    assert page.locator('#lh-panel-tutor .lh-log > [data-part="guided-artifact"]').count() == 1
    assert page.locator('#lh-panel-tutor textarea').is_visible()
    assert page.locator('#lh-panel-tutor [data-part="guided-tutor"] [data-part="journey-stage"]').is_visible()
    assert not h.app_errors() and not h.non_file_requests()


def assert_clean(h, allow_missing=()):
    assert h.non_file_requests() == []
    assert h.app_errors(allow_missing) == []


def test_boot_shows_course_nav_and_home(harness):
    h, page = boot(harness)
    wait_home(page)
    assert page.evaluate('location.hash') == '#/math-analysis'
    assert page.locator('.lh-tree details').count() == 4
    assert page.locator('.lh-tree a.lh-sec').count() == 11
    assert page.locator('.lh-unit-title').first.inner_text() == 'Unit 1 · Sequences and series'
    assert page.locator('.lh-course-box .lh-small').first.inner_text() == '18% done · 4 units'
    assert page.locator('[data-part="progress-line"]').inner_text() == '2 of 11 sections done · 18%'
    assert page.locator('[data-part="next"] h2').inner_text() == 'Convergence tests'
    assert page.locator('[data-part="note"]').inner_text().endswith('Work through the ratio test example in Convergence tests, then try the three practice questions.')
    page.wait_for_selector('.lh-weak li')
    assert page.locator('.lh-weak li strong').all_inner_texts() == ['Geometric series with a negative ratio', 'Limits of functions']
    assert page.locator('[role="tablist"]').count() == 1 and page.locator('[role="tab"]').count() == 11
    assert page.locator('.lh-stat-num').nth(1).inner_text() == '2 h 22 min'
    assert_clean(h)


def test_no_raw_ids_or_machine_strings_are_visible(harness):
    h, page = boot(harness)
    wait_home(page)
    page.wait_for_selector('.lh-weak li')
    tokens = page.evaluate('window.__lhApi.hiddenTokens')
    assert tokens and 'math-analysis' in tokens
    texts = [page.locator('.lh-app').inner_text()]
    page.locator('.lh-course-box button').click()
    texts.append(page.locator('dialog').inner_text())
    page.keyboard.press('Escape')
    page.locator('.lh-tree details[data-unit="unit-2"] summary').click()
    page.locator('a.lh-sec', has_text='Limits of functions').click()
    texts.append(page.locator('.lh-app').inner_text())
    for text in texts:
        for token in tokens + ['undefined', 'null', 'NaN', '[object Object]']:
            assert token not in text, token
    assert_clean(h, allow_missing=('study.mjs',))


def test_u1_failed_course_load_shows_retry_not_a_skeleton(harness):
    h, page = boot(harness, {'scenario': 'detail-fails-once'})
    alert = page.wait_for_selector('[data-state="course-error"][role="alert"]')
    assert 'Mathematics: Analysis could not open' in alert.inner_text()
    assert 'Your progress is safe' in alert.inner_text()
    assert page.locator('[data-state="loading"]').count() == 0
    assert page.locator('.lh-workspace').is_hidden()
    page.get_by_role('button', name='Try again').click()
    wait_home(page)
    calls = page.evaluate("window.__lhApi.calls.filter(c => c.path.endsWith('/courses/math-analysis')).length")
    assert calls == 2
    assert_clean(h)


def test_u1_failed_course_list_offers_retry(harness):
    h, page = boot(harness, {'scenario': 'list-fails-once'})
    alert = page.wait_for_selector('[data-state="courses-error"][role="alert"]')
    assert 'Your courses could not load' in alert.inner_text()
    page.get_by_role('button', name='Try again').click()
    wait_home(page)
    assert_clean(h)


def test_u1_hung_request_times_out_into_retry(harness):
    h, page = boot(harness, {'scenario': 'detail-hangs-once', 'timeoutMs': 400})
    alert = page.wait_for_selector('[data-state="course-error"]', timeout=5000)
    assert 'taking longer than it should' in alert.inner_text()
    page.get_by_role('button', name='Try again').click()
    wait_home(page)
    assert_clean(h)


def test_empty_catalog_explains_what_to_do(harness):
    h, page = boot(harness, {'scenario': 'empty'})
    empty = page.wait_for_selector('[data-state="no-courses"]')
    assert 'No courses yet' in empty.inner_text() and 'conductor' in empty.inner_text()
    assert_clean(h)


def test_u8_hash_routing_reload_and_back(harness):
    h, page = boot(harness)
    wait_home(page)
    page.locator('a.lh-sec', has_text='Convergence tests').click()
    page.wait_for_function("location.hash === '#/math-analysis/unit-1/sec-1-3/study'")
    assert page.locator('h1.lh-title').inner_text() == 'Convergence tests'
    assert page.locator('.lh-header .lh-kicker').text_content() == 'Unit 1 · Section 3 of 4'
    assert page.locator('a.lh-sec[aria-current="page"]').inner_text().strip() == 'Convergence tests'
    assert page.locator('.lh-breadcrumb [aria-current="page"]').inner_text() == 'Convergence tests'
    assert page.locator('#lh-tab-study').get_attribute('aria-selected') == 'true'
    assert page.evaluate('document.activeElement.classList.contains("lh-title")')
    page.reload()
    page.wait_for_function('window.__lhReady === true')
    page.wait_for_selector('#lh-tab-study[aria-selected="true"]')
    assert page.locator('h1.lh-title').inner_text() == 'Convergence tests'
    page.go_back()
    page.wait_for_function("location.hash === '#/math-analysis'")
    page.wait_for_selector('#lh-tab-home[aria-selected="true"]')
    assert page.locator('h1.lh-title').inner_text() == 'Mathematics: Analysis'
    page.go_forward()
    page.wait_for_function("location.hash.endsWith('/sec-1-3/study')")
    assert_clean(h, allow_missing=('study.mjs',))


def test_u8_bad_deep_links_are_tidied(harness):
    h, page = boot(harness, None, '#/math-analysis/unit-2/sec-9-9/progress')
    page.wait_for_function("location.hash === '#/math-analysis/unit-2/-/progress'")
    assert page.locator('h1.lh-title').inner_text() == 'Continuity'
    assert page.locator('.lh-header .lh-kicker').text_content() == 'Unit 2'
    h2, page2 = boot(harness, None, '#/astronomy')
    page2.wait_for_function("location.hash === '#/math-analysis'")
    page2.wait_for_selector('.lh-toast.show')
    assert 'could not be found' in page2.locator('.lh-toast').inner_text()
    assert_clean(h, allow_missing=('progress.mjs',))
    assert_clean(h2)


def test_u11_tabs_follow_the_wai_aria_pattern(harness):
    h, page = boot(harness)
    wait_home(page)
    active = lambda: page.evaluate('document.activeElement.id')
    page.locator('#lh-tab-home').focus()
    page.keyboard.press('ArrowRight')
    assert active() == 'lh-tab-degree'
    assert page.locator('#lh-tab-home').get_attribute('aria-selected') == 'true'  # manual activation
    page.keyboard.press('ArrowLeft'); page.keyboard.press('ArrowLeft')
    assert active() == 'lh-tab-studio'
    page.keyboard.press('Home'); assert active() == 'lh-tab-home'
    page.keyboard.press('End'); assert active() == 'lh-tab-studio'
    page.keyboard.press('Home')
    for _ in range(6):
        page.keyboard.press('ArrowRight')
    assert active() == 'lh-tab-practice'
    page.keyboard.press('Enter')
    page.wait_for_function("location.hash === '#/math-analysis/-/-/practice'")
    tabs = page.evaluate("""() => [...document.querySelectorAll('[role=tab]')].map(t => [t.id, t.getAttribute('aria-selected'), t.tabIndex, t.getAttribute('aria-controls')])""")
    assert [t[0] for t in tabs if t[1] == 'true'] == ['lh-tab-practice']
    assert [t[0] for t in tabs if t[2] == 0] == ['lh-tab-practice']
    panel = page.locator('#lh-panel-practice')
    assert panel.get_attribute('role') == 'tabpanel' and panel.get_attribute('aria-labelledby') == 'lh-tab-practice'
    assert panel.is_visible() and page.locator('#lh-panel-home').is_hidden()
    assert_clean(h, allow_missing=('practice.mjs',))


def test_u15_views_stay_mounted_across_switches(harness):
    h, page = boot(harness)
    wait_home(page)
    page.locator('[data-part="howto"] summary').click()
    page.evaluate("document.querySelector('#lh-panel-home').__probe = 42")
    page.locator('#lh-tab-practice').click()
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    assert page.locator('#lh-panel-home').is_hidden()
    page.locator('#lh-tab-home').click()
    page.wait_for_selector('#lh-panel-home:not([hidden])')
    assert page.evaluate("document.querySelector('#lh-panel-home').__probe") == 42
    assert page.locator('[data-part="howto"]').get_attribute('open') is not None
    assert page.locator('.lh-panel').count() == 2
    assert_clean(h)


def test_f9_every_later_view_shows_a_plain_not_built_card(harness):
    h, page = boot(harness)
    wait_home(page)
    for view, label in NOT_BUILT.items():
        trigger = page.locator(f'#lh-tab-{view}') if page.locator(f'#lh-tab-{view}').count() else page.locator(f'.lh-side-links button[data-view="{view}"]')
        trigger.click()
        card = page.wait_for_selector(f'#lh-panel-{view} [data-state="not-built"]')
        assert card.query_selector('h2').inner_text() == f'{label} is not built yet'
        assert page.locator('[role="alert"]').count() == 0
    for view, label in {**BUILT_B4, **BUILT_C2, **BUILT_DEGREE, **BUILT_MODULES}.items():  # built: they mount, never the "not built" card
        trigger = page.locator(f'#lh-tab-{view}') if page.locator(f'#lh-tab-{view}').count() else page.locator(f'.lh-side-links button[data-view="{view}"]')
        trigger.click()
        page.wait_for_selector(f'#lh-panel-{view}[data-state="ready"]')
        assert page.locator(f'#lh-panel-{view} [data-state="not-built"]').count() == 0, label
    page.locator('.lh-side-links button[data-view="owner"]').click()
    assert page.locator('.lh-side-links button[data-view="owner"]').get_attribute('aria-current') == 'page'
    studio = [u for u in h.requests if u.endswith('content-studio.mjs')]
    assert studio and studio[0].endswith('/ui/app/content-studio.mjs')
    assert_clean(h, allow_missing=tuple(f'{v}.mjs' for v in NOT_BUILT if v != 'studio') + ('content-studio.mjs',))


def test_u25_dialog_focuses_the_first_field_traps_tab_and_restores_focus(harness):
    h, page = boot(harness)
    wait_home(page)
    opener = page.get_by_role('button', name='Change course')
    opener.click()
    page.wait_for_selector('dialog[open]')
    assert page.evaluate('document.activeElement.type') == 'search'
    assert page.evaluate("document.activeElement.labels[0].textContent") == 'Filter courses'
    for _ in range(8):
        page.keyboard.press('Tab')
        assert page.evaluate("document.querySelector('dialog').contains(document.activeElement)")
    page.locator('dialog input').focus()
    page.keyboard.press('Shift+Tab')
    assert page.evaluate('document.activeElement.textContent') == 'Cancel'
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog', state='detached')
    assert page.evaluate('document.activeElement.textContent') == 'Change course'
    opener.click()
    page.keyboard.type('germ')
    assert page.locator('dialog .lh-choice').count() == 1
    page.keyboard.press('Enter')
    page.wait_for_function("location.hash === '#/german'")
    page.wait_for_selector('[data-part="progress-line"]')
    assert page.locator('h1.lh-title').inner_text() == 'German A1–B2'
    assert page.evaluate('document.activeElement.classList.contains("lh-title")')
    assert page.locator('.lh-unit-title').all_inner_texts() == ['Unit 1 · Beginner (A1)', 'Unit 2 · Elementary (A2)']
    assert page.locator('a.lh-sec.done').count() == 1
    page.wait_for_selector('[data-part="weak"] [data-state="ready"]')
    assert 'Practice a few more questions first.' in page.locator('[data-part="weak"]').inner_text()
    assert_clean(h)


def test_weak_spots_slot_stays_calm_when_the_route_is_not_served(harness):
    h, page = boot(harness, None, '#/python')
    wait_home(page, 'Python Programming')
    page.wait_for_selector('[data-part="weak"] [data-state="unavailable"]')
    text = page.locator('[data-part="weak"]').inner_text()
    assert 'Weak spots appear here after a few practice rounds.' in text
    assert page.locator('[data-part="weak"] [role="alert"]').count() == 0
    assert_clean(h)


COLOURS = """() => {
  const cs = s => getComputedStyle(typeof s === 'string' ? document.querySelector(s) : s);
  return {text: cs('.lh-app').color, bg: cs('.lh-app').backgroundColor, sidebar: cs('.lh-sidebar').backgroundColor,
    small: cs('.lh-sidebar .lh-small').color, sec: cs('a.lh-sec:not([aria-current])').color, pct: cs('.lh-unit-pct').color,
    tab: cs('[role=tab][aria-selected=true]').color, idle: cs('[role=tab][aria-selected=false]').color,
    primary: cs('.lh-btn.primary').color, primaryBg: cs('.lh-btn.primary').backgroundColor,
    card: cs('[data-part=progress]').backgroundColor, cardSmall: cs('[data-part=progress] .lh-small').color,
    kicker: cs('.lh-header .lh-kicker').color, why: cs('.lh-why').color, weakBg: cs('.lh-weak li').backgroundColor};
}"""


def css_rgb(value):
    v = value.strip()
    m = re.match(r'rgba?\(([^)]*)\)', v)
    if m:
        return [round(float(x)) for x in re.split(r'[\s,/]+', m.group(1).strip())[:3]]
    m = re.match(r'color\(srgb ([^)]*)\)', v)
    if m:
        return [round(float(x) * 255) for x in m.group(1).split()[:3]]
    raise AssertionError(f'unparsed colour {value}')


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_c20_c21_themes_switch_persist_and_pass_contrast(harness, theme):
    h, page = boot(harness)
    wait_home(page)
    page.wait_for_selector('.lh-weak li')
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    assert page.locator('.lh-app').get_attribute('data-theme') == theme
    page.wait_for_timeout(450)  # let the .16 s background transitions settle before reading colours
    c = {k: css_rgb(v) for k, v in page.evaluate(COLOURS).items()}
    if theme == 'dark':
        assert c['text'] == [237, 242, 235] and c['bg'] == [23, 29, 26]  # C20: real dark tokens, not a pinned light ink
    pairs = [('text', 'bg'), ('small', 'sidebar'), ('sec', 'sidebar'), ('pct', 'sidebar'), ('tab', 'bg'), ('idle', 'bg'),
             ('primary', 'primaryBg'), ('cardSmall', 'card'), ('kicker', 'bg'), ('why', 'weakBg')]
    low = {f'{a}/{b}': round(contrast(c[a], c[b]), 2) for a, b in pairs if contrast(c[a], c[b]) < 4.5}
    assert low == {}
    page.reload()
    page.wait_for_function('window.__lhReady === true')
    assert page.locator('.lh-app').get_attribute('data-appearance') == theme
    assert page.locator(f'.lh-seg input[value="{theme}"]').is_checked()
    assert_clean(h)


def test_auto_follows_the_system_and_the_host_adapter(harness):
    h, page = boot(harness, color_scheme='dark')
    wait_home(page)
    assert page.locator('.lh-app').get_attribute('data-appearance') == 'auto'
    assert page.locator('.lh-app').get_attribute('data-theme') == 'dark'
    page.emulate_media(color_scheme='light')
    page.wait_for_function("document.querySelector('.lh-app').dataset.theme === 'light'")
    assert_clean(h)
    h2, host = boot(harness, {'mode': 'host', 'hostTheme': 'kiro-dark'})
    wait_home(host)
    app = host.locator('.lh-app')
    assert app.get_attribute('data-embedded') == 'true' and app.get_attribute('data-theme') == 'dark'
    assert host.locator('link[data-lh-styles="learning-hub"]').count() == 1
    assert host.evaluate('getComputedStyle(document.querySelector(".lh-app")).getPropertyValue("--lh-on-accent").trim()') == '#16271b'
    assert host.evaluate('window.__lhHost.options.every(o => o && o.redirect === "error")')
    host.evaluate("window.__lhHost.setTheme('light')")
    host.wait_for_function("document.querySelector('.lh-app').dataset.theme === 'light'")
    host.evaluate('window.__lhHost.unmount()')
    assert host.locator('.lh-app').count() == 0 and host.locator('link[data-lh-styles]').count() == 0
    assert_clean(h2)


def test_reduced_motion_and_forced_colors(harness):
    h, page = boot(harness, reduced_motion='reduce')
    wait_home(page)
    assert page.evaluate("getComputedStyle(document.querySelector('.lh-btn')).transitionDuration") == '0s'
    h2, page2 = boot(harness, forced_colors='active')
    wait_home(page2)
    assert page2.evaluate("matchMedia('(forced-colors: active)').matches")
    assert page2.evaluate("getComputedStyle(document.querySelector('[role=tab][aria-selected=true]')).outlineStyle") == 'solid'
    assert page2.evaluate("getComputedStyle(document.querySelector('.lh-card')).borderTopStyle") == 'solid'
    assert_clean(h)
    assert_clean(h2)


def test_skip_link_moves_focus_to_the_lesson(harness):
    h, page = boot(harness)
    wait_home(page)
    page.evaluate('document.activeElement.blur()')
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement.className") == 'lh-skip'
    box = page.locator('.lh-skip').bounding_box()
    assert box and box['y'] >= 0
    page.keyboard.press('Enter')
    assert page.evaluate('document.activeElement.id') == 'lh-main'
    assert page.evaluate('location.hash') == '#/math-analysis'
    assert_clean(h)


def test_narrow_pane_collapses_the_sidebar_behind_a_toggle(harness):
    h, page = boot(harness, viewport=(760, 900))
    wait_home(page)
    toggle = page.locator('.lh-mobile-toggle')
    assert toggle.is_visible() and toggle.get_attribute('aria-expanded') == 'false'
    assert page.locator('.lh-tree').is_hidden()
    toggle.click()
    assert toggle.get_attribute('aria-expanded') == 'true' and page.locator('.lh-tree').is_visible()
    page.locator('a.lh-sec', has_text='Power series').click()
    page.wait_for_function("location.hash.endsWith('/sec-1-4/study')")
    assert toggle.get_attribute('aria-expanded') == 'false'
    assert_clean(h, allow_missing=('study.mjs',))


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_screenshots(harness, shots_dir, theme):
    h, page = boot(harness, color_scheme=theme)
    wait_home(page)
    page.wait_for_selector('.lh-weak li')
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    page.mouse.move(0, 0)
    home = shots_dir / f'home-{theme}.png'
    page.screenshot(path=str(home), full_page=True)
    page.get_by_role('button', name='Change course').click()
    page.wait_for_selector('dialog[open]')
    dialog = shots_dir / f'course-dialog-{theme}.png'
    page.screenshot(path=str(dialog))
    page.keyboard.press('Escape')
    page.locator('#lh-tab-practice').click()
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    card = shots_dir / f'practice-panel-{theme}.png'
    page.screenshot(path=str(card))
    for p in (home, dialog, card):
        assert p.stat().st_size > 10000, p
    assert_clean(h)
