"""C2 acceptance: practice, progress, library, content studio and owner tools.

Node runs the pure helpers; Chromium (Python Playwright, file://, no network) drives the
real views against tests/ui/harness with the shell + practice fixtures. Bug ids in test
names are the plan's acceptance cases: a3 U27-U49 (timer, targets, history), U23 (one
target model), U50 (generated items appear without a reload), U61/U62/U64 (sharing),
M1/M2 (content-maker states), plus the C2 cells (native dialogs, scopes, weak spots,
library tracks and transcripts, candidate labels, the 7 explanation styles).
"""
import json
import pathlib
import re
import subprocess

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
APP = LH / 'ui' / 'app'
C2_MODULES = [APP / n for n in ('quiz.mjs', 'flashcards.mjs', 'timer.mjs', 'content-studio.mjs')] + \
    [APP / 'views' / f'{n}.mjs' for n in ('practice', 'progress', 'library', 'owner')] + \
    [LH / 'tests' / 'ui' / 'harness' / 'fixtures' / 'practice.mjs']


def url(rel):
    return (LH / rel).resolve().as_uri()


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps(url(rel))};" for name, rel in pairs)


# Pure modules import dom.mjs, which touches `document` only when called; give node a tiny one.
DOM_SHIM = "globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};\n"


@pytest.mark.parametrize('path', C2_MODULES, ids=lambda p: p.relative_to(LH).as_posix())
def test_node_check(node_bin, path):
    r = subprocess.run([node_bin, '--check', str(path)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr


def test_c2_files_are_utf8_lf_without_bom_and_never_use_inner_html():
    for p in C2_MODULES + [pathlib.Path(__file__)]:
        raw = p.read_bytes()
        assert not raw.startswith(b'\xef\xbb\xbf'), p
        assert b'\r\n' not in raw, p
        text = raw.decode('utf-8')
        if p.suffix == '.mjs' and 'fixtures' not in p.parts:
            assert 'innerHTML' not in text and 'insertAdjacentHTML' not in text and 'eval(' not in text, p


def test_c2_css_is_scoped_to_the_app(run_node):
    css = run_node(DOM_SHIM + imports(('q', 'ui/app/quiz.mjs')) + '\nconsole.log(JSON.stringify(q.C2_CSS));')
    body = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    assert ':root' not in body and '@media (prefers-reduced-motion: reduce)' in body and '@media (forced-colors: active)' in body
    for rule in re.findall(r'([^{}@]+)\{[^{}]*\}', body):
        depth, parts, cur = 0, [], ''
        for ch in rule:  # split on top-level commas only, not inside :is(...)
            depth += (ch == '(') - (ch == ')')
            if ch == ',' and depth == 0:
                parts.append(cur); cur = ''
            else:
                cur += ch
        for sel in parts + [cur]:
            sel = sel.strip()
            if sel and not re.fullmatch(r'\d+%|from|to', sel):
                assert sel.startswith('.lh-app'), sel


def test_quiz_helpers_scope_matching_titles_and_items(run_node):
    out = run_node(DOM_SHIM + imports(('q', 'ui/app/quiz.mjs')) + r"""
const shell = {units: [{id: 'unit-1', title: 'Sequences and series', sections: [{id: 'sec-1-3', title: 'Convergence tests'}]},
  {id: 'unit-9', title: 'Not in the guide', sections: [{id: 'sec-9-1', title: 'Ghost'}]}]};
const guide = q.guideOutline({guide: {outline: [{id: 'u1', title: 'Unit 1: Sequences and series', scope: 'unit:u1', quiz: 8, flashcards: 3,
  sections: [{id: 's-1-3', title: '1.3 Convergence tests', scope: 'section:s-1-3', quiz: 3, flashcards: 4}, {id: 'x', title: 'bad', scope: 'section:bad id'}]}]}});
const hit = q.scopesFor({unit: 'unit-1', section: 'sec-1-3'}, shell, guide);
const miss = q.scopesFor({unit: 'unit-9', section: 'sec-9-1'}, shell, guide);
const none = q.scopesFor({unit: null, section: null}, shell, guide);
const item = q.normalizeItem({card_id: 'c-' + 'a'.repeat(20), prompt: ' Q ', answer: 'A', choices: ['x', 'y'], correct: 5, schedule: {due: false}});
const bad = [q.normalizeItem({card_id: 'nope', prompt: 'Q'}), q.normalizeItem({card_id: 'c-' + 'b'.repeat(20), prompt: ''})];
const sets = q.normalizeSets({sets: [{set_id: 'ps-' + '1'.repeat(20), scope: 'section:s-1-3', kind: 'quiz', title: 'Quiz - section:s-1-3',
  items: [{card_id: 'c-' + 'c'.repeat(20), prompt: 'P', answer: 'A'}]}, {set_id: 'ps-x', scope: 'course', items: []}]}, () => 'Convergence tests');
const round = q.roundOf([{due: false, n: 1}, {due: true, n: 2}, {due: true, n: 3}], 2).map(i => i.n);
console.log(JSON.stringify({sec: hit.section && [hit.section.scope, hit.section.title, hit.section.quiz], unit: hit.unit && hit.unit.scope,
  miss: [miss.section, miss.unit], none: [none.section, none.unit, none.course.scope, none.course.quiz],
  norm: [q.normTitle('1.2 Series: Definition'), q.normTitle('Unit 3: Integration')], item, bad, sets: sets.sets.map(s => [s.title, s.count, s.due]),
  clean: [q.cleanTitle('1.3 Convergence tests'), q.cleanTitle('Unit 1: Sequences'), q.cleanTitle('2nd order'), q.cleanTitle('42'),
    q.plainSetTitle('Quiz - 1.1 Sequences: Convergence', 'quiz', 'x'), q.plainSetTitle('', 'flashcards', 'x')],
  round, next: [q.nextReviewText({interval_days: 0}), q.nextReviewText({interval_days: 1}), q.nextReviewText({interval_days: 6}), q.nextReviewText(null)],
  scopes: ['course', 'unit:u12', 'section:s-1-3', 'section:', 'unit:1'].map(q.isScope)}));
""")
    assert out['sec'] == ['section:s-1-3', 'Convergence tests', 3] and out['unit'] == 'unit:u1'
    assert out['miss'] == [None, None] and out['none'][:2] == [None, None] and out['none'][2:] == ['course', 8]
    assert out['norm'] == ['series definition', 'integration']
    assert out['clean'] == ['Convergence tests', 'Sequences', '2nd order', '42', 'Quiz · Sequences: Convergence', 'Flashcards']
    assert out['item']['prompt'] == 'Q' and out['item']['correct'] is None and out['item']['due'] is False
    assert out['bad'] == [None, None]
    assert out['sets'] == [['Quiz · Convergence tests', 1, 1]]
    assert out['round'] == [2, 3]
    assert out['next'] == ['You will see this card again later today.', 'Next review: tomorrow.', 'Next review: in 6 days.', '']
    assert out['scopes'] == [True, True, True, False, False]


def test_proposals_and_weak_areas_read_b1_shapes(run_node):
    out = run_node(DOM_SHIM + imports(('q', 'ui/app/quiz.mjs')) + r"""
const p = {proposal_id: 'tp-0123456789abcdef', type: 'retrieval-drill', course_id: 'math-analysis', topic_id: 't1', topic_title: 'Convergence tests',
  status: 'open', why: 'score 0.34 (watch). Score 0.34, label watch. miss rate 0.50 (x)', why_terms: {miss_rate: 0.5, staleness: 0.43, mystery: 0.9},
  action: {practice_scope: 'section:s-1-3', questions: 3}};
const mis = {...p, proposal_id: 'tp-1111111111111111', type: 'misconception-fix', why: 'open misconception: Mixes up a and b. Score 0.61, label weak. x', why_terms: {open_items: 1}};
const list = q.normalizeProposals({proposals: [p, mis, {...p, proposal_id: 'tp-2', status: 'dismissed'}, {...p, proposal_id: 'tp-3', type: 'unknown'},
  {...p, proposal_id: 'tp-4', course_id: 'german'}]}, 'math-analysis');
const weak = q.normalizeWeak({courses: [{course_id: 'german', topics: [{topic_id: 'g', label: 'weak', score: 0.9}]},
  {course_id: 'math-analysis', topics: [{topic_id: 'a', title: 'A', label: 'watch', score: 0.3, terms: {miss_rate: {value: 0.5, weight: 0.25, detail: 'd'}}},
    {topic_id: 'b', title: 'B', label: 'weak', score: 0.6}, {topic_id: 'c', label: 'insufficient evidence', score: 0}]}]}, 'math-analysis');
console.log(JSON.stringify({ids: list.map(x => x.id), scope: list[0].scope, terms: list[0].terms.map(t => [t.name, t.value]),
  why: list.map(q.plainWhy), weak: weak.rows.map(r => [r.topicId, r.level, r.terms.length]), insufficient: weak.insufficient,
  flat: q.normalizeWeak({topics: [{topic_id: 'z', label: 'weak', score: 0.5}]}).rows.length}));
""")
    assert out['ids'] == ['tp-0123456789abcdef', 'tp-1111111111111111']
    assert out['scope'] == 'section:s-1-3'
    assert out['terms'] == [['Missed answers', 0.5], ['Time since you practised', 0.43]]
    assert out['why'] == ['Missed answers: 50% · Time since you practised: 43%', 'You noted a mix-up: Mixes up a and b. Open reviews and mix-ups: 100%']
    # Only B1's {courses: [{topics}]} shape is read (conductor ruling: no dual-shape fallback).
    assert out['weak'] == [['b', 'weak', 0], ['a', 'watch', 1]] and out['insufficient'] == 1 and out['flat'] == 0


def test_timer_helpers_fix_u43_u44_u49(run_node):
    out = run_node(DOM_SHIM + imports(('t', 'ui/app/timer.mjs')) + r"""
const view = {status: 'running', phase: 'focus', counted_focus_seconds: 100, phase_elapsed_seconds: 40, server_now: '2030-01-01T00:00:00Z'};
const received = 1000000;
const e409 = {status: 409}, e400 = {status: 400};
console.log(JSON.stringify({
  // U49: anchored on receive time, so a server_now far in the past/future changes nothing.
  live: [t.liveFocusSeconds(view, received, received + 65000), t.liveFocusSeconds({...view, status: 'paused'}, received, received + 65000),
         t.liveFocusSeconds({...view, phase: 'break'}, received, received + 65000), t.liveFocusSeconds(view, received, received - 5000)],
  phase: t.livePhaseSeconds(view, received, received + 20000),
  clock: [t.formatClock(0), t.formatClock(65), t.formatClock(3725), t.formatClock(null), t.formatClock(-1)],
  mins: [t.secondsToMinutes(119), t.secondsToMinutes(null)],
  // U44: a 409 is explained per action.
  errors: [t.timerError('start', e409), t.timerError('pause', e409), t.timerError('start', e400)],
  // U43: the first server preset, never a guessed id.
  preset: [t.defaultPreset([{id: 'focus50'}, {id: 'focus25'}]), t.defaultPreset([]), t.defaultPreset(null)],
  label: t.presetLabel({id: 'focus25', label: '25 / 5', focus_minutes: 25, break_minutes: 5}),
  custom: [t.parseCustom('40', '8'), t.parseCustom('0', '8').error, t.parseCustom('40', '121').error, t.parseCustom('4.5', '8').error],
  topics: t.timerTopics({course: {topics: [{id: 'a', title: 'Alpha'}, {id: 'b', label: 'Beta'}, {id: 'c'}]}}),
  op: /^stop-\d+-[a-z0-9]+$/.test(t.opId('stop')),
}));
""")
    assert out['live'] == [165, 100, 100, 100]
    assert out['phase'] == 60
    assert out['clock'] == ['0:00', '1:05', '1:02:05', '--:--', '--:--']
    assert out['mins'] == [1, None]
    assert out['errors'][0].startswith('Another focus timer is already running')
    assert out['errors'][1].startswith('The timer changed somewhere else') and 'already running' not in out['errors'][1]
    assert out['errors'][2].startswith('The timer did not accept that')
    assert out['preset'] == ['focus50', 'custom', 'custom']
    assert out['label'] == '25 min focus · 5 min break'
    assert out['custom'][0] == {'focus': 40, 'brk': 8, 'error': ''} and all(out['custom'][1:])
    assert out['topics'] == [{'id': 'a', 'title': 'Alpha'}, {'id': 'b', 'title': 'Beta'}, {'id': 'c', 'title': 'Topic 3'}]
    assert out['op'] is True


def test_progress_helpers_fix_u27_u35_u36_u41(run_node):
    out = run_node(DOM_SHIM + imports(('p', 'ui/app/views/progress.mjs')) + r"""
const lim = p.LIMITS.weekly_goal_minutes;
console.log(JSON.stringify({
  parse: ['90', '1h30', '1 h 30 min', '1:30', '2 h', '1.5 h', '45 min', '', 'abc', '20', '200 h'].map(v => p.parseMinutes(v, lim)),
  minutes: [p.minutes(0), p.minutes(null), p.minutes(59.6), p.minutes(142)], count: [p.count(0), p.count(undefined)],
  goal: [p.goalLine({target_minutes: 180, progress_minutes: 142, remaining_minutes: 38, progress_ratio: 0.789}),
         p.goalLine({target_minutes: 180, progress_minutes: 200, remaining_minutes: 0}),
         p.goalLine({target_minutes: 180, progress_minutes: 10, remaining_minutes: null}), p.goalLine({target_minutes: null})],
  evidence: p.evidenceLines({course_id: 'math-analysis', cancelled: 3, short: 2, secret: 'x', nested: {a: 1}}, id => (id === 'math-analysis' ? 'Mathematics: Analysis' : '')),
  reminder: p.reminderOf({reminder: {enabled: true, time_of_day: '07:30', days: ['mon', 'xyz', 'fri']}}),
}));
""")
    vals = [r['value'] for r in out['parse']]
    assert vals == [90, 90, 90, 90, 120, 90, 45, None, None, None, None]
    errs = [bool(r['error']) for r in out['parse']]
    assert errs == [False] * 8 + [True, True, True]
    assert out['minutes'] == ['0 min', '—', '1 h', '2 h 22 min'] and out['count'] == ['0', '—']
    assert out['goal'][0] == {'text': '2 h 22 min of 3 h · 38 min to go', 'pct': 79}
    assert out['goal'][1]['text'].endswith('· reached')
    assert out['goal'][2]['text'] == '10 min of 3 h'  # U35: unknown remaining is not "reached"
    assert out['goal'][3] is None
    assert out['evidence'] == ['Course: Mathematics: Analysis', 'Sessions discarded: 3', 'Very short sessions: 2']
    assert out['reminder'] == {'enabled': True, 'time': '07:30', 'days': ['mon', 'fri']}


def test_studio_helpers_states_styles_and_b2_parity(run_node):
    out = run_node(DOM_SHIM + imports(('s', 'ui/app/content-studio.mjs')) + r"""
const rows = s.normalizeBackends([{backend: 'variant', state: 'ready'}, {backend: 'image', state: 'weird', detail: ' x '},
  {backend: 'narration', state: 'ready'}, {backend: 'narration', state: 'error'}, {backend: 'nonsense', state: 'ready'}]);
const job = {job_id: 'cg-' + 'a'.repeat(24), backend: 'podcast'};
console.log(JSON.stringify({rows: rows.map(r => [r.backend, r.state, r.detail]), styles: s.STYLES.map(x => x.id), labels: s.STYLES.map(x => x.label),
  url: [s.contentFileUrl(job, 'audio'), s.contentFileUrl({...job, files: {audio: {url: 'given.wav'}}}, 'audio')],
  jobs: [s.normalizeJob(job).status, s.normalizeJob({job_id: 'bad', backend: 'podcast'}), s.normalizeJob({...job, status: 'completed', review: 'reviewed'}).reviewed],
  states: Object.keys(s.STATE_WORDS)}));
""")
    assert out['rows'] == [['narration', 'ready', ''], ['image', 'error', 'x'], ['variant', 'ready', '']]
    assert out['url'] == ['/apps/learning-hub/api/content/jobs/cg-' + 'a' * 24 + '/files/audio', 'given.wav']
    assert out['jobs'] == ['failed', None, True]
    assert len(out['styles']) == 7 and len(set(out['labels'])) == 7
    # The seven styles live in ONE table now (backend/content/styles.py), and both the variants
    # module and the tutor engine take them from it rather than writing the ids out again. This
    # used to grep a `STYLES = (...)` literal, which silently stopped matching when the table moved.
    table = (LH / 'backend' / 'content' / 'styles.py').read_text(encoding='utf-8')
    # Count the table's own entries, not the docstring sentence that names the marker.
    assert len(re.findall(r'^\s+"variants": True,', table, re.M)) == len(out['styles']) == 7
    for style in out['styles']:
        assert f'"{style}":' in table, style
    for py in (LH / 'backend' / 'content' / 'variants.py', LH / 'backend' / 'tutor_engine.py'):
        source = py.read_text(encoding='utf-8')
        assert re.search(r'STYLES\s*=\s*styles\.VARIANT_KEYS', source), py
        assert not re.search(r'STYLES\s*=\s*\(', source), f'{py} writes the ids out again'
    # The five states are exactly B2's (backend/content/base.py STATES).
    base = (LH / 'backend' / 'content' / 'base.py').read_text(encoding='utf-8')
    for state in out['states']:
        assert f'"{state}"' in base, state


def test_owner_helpers_build_the_exact_publication_shape(run_node):
    out = run_node(DOM_SHIM + imports(('o', 'ui/app/views/owner.mjs')) + r"""
const draft = {title: ' Series ', concepts: [{name: 'Series', definition: 'Sum of terms', references: 'Book A p.3\n\n Book B p.9 '},
  {name: 'Partial sum', definition: 'S_n', references: 'Book A p.4'}], relations: [{source: 1, target: 0, type: 'defines', explanation: ''}, {source: 0, target: 0, type: 'self', explanation: ''}]};
const body = o.proposalBody(draft);
const back = o.draftFrom(body);
console.log(JSON.stringify({body, back, problems: [o.draftProblem({title: '', concepts: [o.emptyConcept()], relations: []}),
  o.draftProblem({title: 'T', concepts: [{name: 'n', definition: 'd', references: ' '}], relations: []}), o.draftProblem(draft)],
  preview: o.artifactPreview({question: 'Why?', answer: 'Because.', steps: [1, 2], nodes: [{label: 'a'}, {label: 'b'}]})}));
""")
    assert out['body'] == {'title': 'Series', 'concepts': [
        {'id': 'concept-1', 'name': 'Series', 'definition': 'Sum of terms', 'references': ['Book A p.3', 'Book B p.9']},
        {'id': 'concept-2', 'name': 'Partial sum', 'definition': 'S_n', 'references': ['Book A p.4']}],
        'relations': [{'source': 'concept-2', 'target': 'concept-1', 'type': 'defines', 'explanation': 'defines'}]}
    assert out['back']['title'] == 'Series' and out['back']['concepts'][0]['references'] == 'Book A p.3\nBook B p.9'
    assert out['back']['relations'] == [{'source': 1, 'target': 0, 'type': 'defines', 'explanation': 'defines'}]
    assert out['problems'][0] == 'Give the publication a title.'
    assert out['problems'][1] == 'Concept 1 needs at least one source reference.' and out['problems'][2] == ''
    assert out['preview'] == ['Question: Why?', 'Answer: Because.', '2 steps', '2 ideas: a, b']


def test_f9_registry_loads_every_c2_view(run_node):
    out = run_node(DOM_SHIM + imports(('v', 'ui/app/views/index.mjs')) + r"""
const res = {};
for (const id of ['practice', 'progress', 'library', 'studio', 'owner']) { const mod = await v.loadView(id); res[id] = typeof (mod && mod.mount); }
console.log(JSON.stringify(res));
""")
    assert out == {k: 'function' for k in ('practice', 'progress', 'library', 'studio', 'owner')}


# ---------- Chromium over file:// ----------

FIXTURES = {'fixtures': ['shell', 'practice']}
TUTOR_DRAFT = """(() => {
  const exact = localStorage.getItem('learning-hub:tutor-draft:v1:math-analysis');
  if (exact !== null) return exact;
  const scoped = Object.keys(localStorage).find(k => k.startsWith('learning-hub:tutor-draft:v1:math-analysis:'));
  return scoped ? (localStorage.getItem(scoped) || '') : '';
})()"""


def boot(harness, hash_, practice=None, **context):
    h = harness(**context)
    h.page.add_init_script('window.__lhPractice = ' + json.dumps(practice or {}) + ';')
    page = h.open(FIXTURES, hash_)
    return h, page


def open_view(harness, view, where='unit-1/sec-1-3', practice=None, **context):
    h, page = boot(harness, f'#/math-analysis/{where}/{view}', practice, **context)
    page.wait_for_selector(f'#lh-panel-{view}[data-state="ready"]')
    return h, page


def posts(page, path=None):
    rows = page.evaluate('window.__lhPracticeState.posts')
    return [r for r in rows if path is None or r['path'] == path]


def reviews(page):
    return page.evaluate('window.__lhPracticeState.reviews')


def assert_clean(h, allow_missing=()):
    assert h.non_file_requests() == []
    assert h.app_errors(allow_missing) == []


def test_quiz_popup_from_the_guide_records_every_answer(harness):
    h, page = open_view(harness, 'practice')
    assert page.locator('[data-part="scope"] strong').inner_text() == 'Convergence tests'
    opener = page.locator('[data-part="quiz-scopes"] button[data-scope="section"]')
    assert opener.is_enabled()
    opener.click()
    dlg = page.wait_for_selector('dialog[open].lh-quiz-dialog')
    assert dlg.get_attribute('aria-modal') == 'true' and dlg.get_attribute('aria-labelledby')
    assert posts(page, 'practice') == [{'path': 'practice', 'body': {'scope': 'section:s-1-3', 'kind': 'quiz', 'source': 'guide'}}]
    assert 'Convergence tests' in dlg.inner_text() and '3 questions' in dlg.inner_text()
    assert page.evaluate('document.activeElement.type') == 'radio'
    assert page.locator('[data-part="quiz-count"]').inner_text() == 'Question 1 of 3'
    page.locator('dialog .lh-opt label', has_text='Ratio test').click()
    page.get_by_role('button', name='Check answer').click()
    assert page.locator('[data-part="quiz-feedback"]').inner_text() == 'Correct.'
    page.wait_for_function('window.__lhPracticeState.reviews.length === 1')
    assert reviews(page)[0]['grade'] == 4
    page.get_by_role('button', name='Next question').click()
    assert page.evaluate("document.activeElement.tagName") == 'TEXTAREA'
    page.locator('dialog .lh-hint summary').click()
    page.get_by_role('button', name='Show the answer').click()
    assert 'converges absolutely' in page.locator('[data-part="answer"]').inner_text()
    page.locator('[data-part="self-grade"] button', has_text='Partly').click()
    page.wait_for_function('window.__lhPracticeState.reviews.length === 2')
    page.get_by_role('button', name='Next question').click()
    page.locator('dialog .lh-opt label', has_text='No').click()
    page.get_by_role('button', name='Check answer').click()
    assert page.locator('[data-part="quiz-feedback"]').inner_text() == 'Not quite. The answer is: Yes'
    assert page.locator('dialog .lh-opt.right').count() == 1 and page.locator('dialog .lh-opt.wrong').count() == 1
    page.wait_for_function('window.__lhPracticeState.reviews.length === 3')
    assert [r['grade'] for r in reviews(page)] == [4, 2, 1]
    page.get_by_role('button', name='See my result').click()
    assert page.locator('[data-part="quiz-result"]').inner_text() == 'You knew 1 of 3'
    assert page.get_by_role('button', name='Practice the missed ones').is_visible()
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog', state='detached')
    assert page.evaluate("document.activeElement.dataset.scope") == 'section'  # focus returns to the opener
    page.wait_for_selector('[data-part="sets"] li')
    assert page.locator('[data-part="sets"] li strong').all_inner_texts() == ['Quiz · Convergence tests']
    assert '3 questions' in page.locator('[data-part="sets"] li').inner_text()
    assert_clean(h)


def test_flashcards_popup_flips_rates_and_reuses_the_saved_deck(harness):
    h, page = open_view(harness, 'practice')
    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open].lh-cards-dialog')
    assert page.evaluate('document.activeElement.textContent') == 'Show answer'
    assert page.locator('[data-part="card-back"]').get_attribute('aria-hidden') == 'true'
    assert page.locator('[data-part="card-count"]').inner_text() == 'Card 1 of 4'
    metrics = page.evaluate("""() => {
      const dialog = document.querySelector('dialog.lh-cards-dialog[open]');
      const face = dialog.querySelector('[data-part="card-front"]');
      return {wide: dialog.getBoundingClientRect().width >= 900,
        dialogFits: dialog.scrollWidth <= dialog.clientWidth + 1,
        faceFits: face.scrollWidth <= face.clientWidth + 1 && face.scrollHeight <= face.clientHeight + 1};
    }""")
    assert metrics == {'wide': True, 'dialogFits': True, 'faceFits': True}
    page.get_by_role('button', name='Show answer').click()
    assert page.locator('[data-part="card-back"]').get_attribute('aria-hidden') is None
    assert page.locator('[data-part="card-front"]').get_attribute('aria-hidden') == 'true'
    assert page.evaluate('document.activeElement.textContent') == 'Good'
    assert page.locator('[data-part="card-back"]').evaluate(
        'el => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1'
    )
    page.keyboard.press('Enter')
    page.wait_for_function('window.__lhPracticeState.reviews.length === 1')
    assert page.locator('[data-part="card-count"]').inner_text() == 'Card 2 of 4'
    page.get_by_role('button', name='Show answer').click()
    page.locator('[data-part="rate"] button', has_text='Again').click()
    page.wait_for_function('window.__lhPracticeState.reviews.length === 2')
    assert [r['grade'] for r in reviews(page)] == [4, 1]
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog', state='detached')
    page.wait_for_selector('[data-part="sets"] li')
    page.locator('[data-part="sets"] li button').click()
    page.wait_for_selector('dialog[open].lh-cards-dialog')
    assert len(posts(page, 'practice')) == 1  # the second round reuses the saved deck
    page.keyboard.press('Escape')
    assert_clean(h)


def test_flashcards_card_click_and_keyboard_shortcuts(harness):
    h, page = open_view(harness, 'practice')
    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').click()
    dialog = page.locator('dialog[open].lh-cards-dialog')
    card = dialog.locator('.lh-flip')
    card.wait_for()
    assert dialog.get_by_text('Tap card or press Space to flip · 1–4 to rate').is_visible()

    page.keyboard.press('3')
    assert reviews(page) == []
    assert dialog.locator('[data-part="card-count"]').inner_text() == 'Card 1 of 4'
    assert dialog.locator('[data-part="rate"]').is_hidden()

    dialog.locator('h2').focus()
    page.keyboard.press('Space')
    assert dialog.locator('.lh-flip.flipped').is_visible()
    page.keyboard.press('3')
    dialog.get_by_text('Card 2 of 4', exact=True).wait_for()
    assert [r['grade'] for r in reviews(page)] == [4]

    card.click()
    assert dialog.locator('.lh-flip.flipped').is_visible()
    assert [r['grade'] for r in reviews(page)] == [4]
    assert_clean(h)


def test_flashcards_mobile_tap_and_edge_safe_swipes(harness):
    h, page = open_view(harness, 'practice', viewport=(390, 844), is_mobile=True, has_touch=True)
    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').tap()
    dialog = page.locator('dialog[open].lh-cards-dialog')
    card = dialog.locator('.lh-flip')

    def swipe(x, dx, dy=0):
        card.evaluate("""(card, {x, dx, dy}) => {
          const touchAt = (clientX, clientY) => new Touch({identifier: 0, target: card, clientX, clientY});
          const start = touchAt(x, 300);
          const end = touchAt(x + dx, 300 + dy);
          card.dispatchEvent(new TouchEvent('touchstart', {touches: [start], bubbles: true}));
          card.dispatchEvent(new TouchEvent('touchend', {changedTouches: [end], bubbles: true, cancelable: true}));
        }""", {'x': x, 'dx': dx, 'dy': dy})

    swipe(180, -60)
    assert dialog.locator('[data-part="rate"]').is_hidden()
    card.tap()
    assert dialog.locator('.lh-flip.flipped').is_visible()
    swipe(23, 80)
    swipe(page.evaluate('window.innerWidth') - 23, -80)
    swipe(180, -59)
    swipe(180, -60, 40)
    assert reviews(page) == []

    swipe(180, -60)
    dialog.get_by_text('Card 2 of 4', exact=True).wait_for()
    card.tap()
    swipe(180, 60)
    dialog.get_by_text('Card 3 of 4', exact=True).wait_for()
    assert [r['grade'] for r in reviews(page)] == [1, 4]
    assert_clean(h)


def test_scope_buttons_explain_why_they_are_disabled(harness):
    h, page = open_view(harness, 'practice', where='unit-2/sec-2-1')
    sec = page.locator('[data-part="quiz-scopes"] button[data-scope="section"]')
    unit = page.locator('[data-part="quiz-scopes"] button[data-scope="unit"]')
    course = page.locator('[data-part="quiz-scopes"] button[data-scope="course"]')
    assert sec.is_disabled() and unit.is_disabled() and course.is_enabled()
    reasons = page.locator('[data-part="quiz-reasons"]').inner_text()
    assert 'This section: the study guide has no quiz here.' in reasons and 'This unit: the study guide has no quiz here.' in reasons
    h2, page2 = open_view(harness, 'practice', where='-/-')
    assert page2.locator('[data-part="quiz-scopes"] button[data-scope="section"]').is_disabled()
    assert 'open a section in the sidebar first' in page2.locator('[data-part="quiz-reasons"]').inner_text()
    assert 'the whole course' in page2.locator('[data-part="scope"]').inner_text()
    assert_clean(h)
    assert_clean(h2)


def test_without_a_guide_the_tutor_writes_the_set(harness):
    h, page = open_view(harness, 'practice', practice={'guide': 'not-available'})
    assert page.locator('[data-part="guide-missing"]').is_visible()
    assert page.locator('[data-part="quiz-scopes"] button:enabled').count() == 0
    assert 'the study guide is not published yet' in page.locator('[data-part="quiz-reasons"]').inner_text()
    page.get_by_role('button', name='Ask the tutor to write a quiz').click()
    page.wait_for_function("location.hash.endsWith('/tutor')")
    draft = page.evaluate(TUTOR_DRAFT)
    assert 'six-question mixed assessment' in draft and '"Convergence tests"' in draft and 'this section' in draft
    assert_clean(h, allow_missing=('tutor.mjs',))


def test_weak_spot_proposals_show_why_and_run_or_dismiss(harness):
    h, page = open_view(harness, 'practice')
    rows = page.locator('[data-part="proposals"] > li')
    assert rows.count() == 2
    first = rows.nth(0)
    assert first.locator('strong').inner_text() == 'Series: Definition and Convergence'
    assert first.locator('.lh-why').inner_text().startswith('You noted a mix-up: Mixes up a_n -> 0 with convergence of the series.')
    assert 'Not yet done on your own: 100%' in first.locator('.lh-why').inner_text()
    first.locator('summary').click()
    assert 'Missed answers: 83%' in first.locator('details').inner_text()
    first.get_by_role('button', name='Not now').click()
    page.wait_for_function("document.querySelectorAll('[data-part=\"proposals\"] > li').length === 1")
    assert posts(page, 'proposal/dismiss')
    page.locator('[data-part="proposals"] > li').get_by_role('button', name='Practice now').click()
    page.wait_for_selector('dialog[open].lh-quiz-dialog')
    assert posts(page, 'proposal/accept')
    assert posts(page, 'practice')[-1]['body'] == {'scope': 'section:s-1-3', 'kind': 'quiz', 'source': 'guide'}
    page.keyboard.press('Escape')
    assert_clean(h)


def test_practice_load_failure_offers_retry(harness):
    h, page = boot(harness, '#/math-analysis/unit-1/sec-1-3/practice', {'fail': ['practice']})
    alert = page.wait_for_selector('[data-state="practice-error"][role="alert"]')
    assert 'Practice could not load' in alert.inner_text()
    calls = lambda: page.evaluate("window.__lhApi.calls.filter(c => c.path.endsWith('/practice')).length")
    before = calls()
    page.get_by_role('button', name='Try again').click()
    page.wait_for_function(f"window.__lhApi.calls.filter(c => c.path.endsWith('/practice')).length > {before}")
    assert_clean(h)


def test_progress_labels_and_one_server_target_model_u23_u27_u29_u33_u39_u41(harness):
    h, page = open_view(harness, 'progress')
    page.wait_for_selector('[data-part="stats"]')
    assert page.locator('[data-part="stat-week"] .lh-kicker').inner_text().lower() == 'this week (since monday)'
    assert page.locator('[data-part="stat-today"] .lh-stat-num').inner_text() == '0 min'
    assert 'Goal: 2 h 22 min of 3 h · 38 min to go' in page.locator('[data-part="stat-week"]').inner_text()
    assert page.locator('[data-part="targets"]').count() == 1  # U23: one target model, nothing in localStorage
    month = page.locator('[data-target="monthly_goal_minutes"] input')
    month.click()
    page.keyboard.type('1h30')
    assert month.input_value() == '1h30' and page.evaluate('document.activeElement.id') == month.get_attribute('id')
    page.get_by_role('button', name='Save targets').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'prefs')")
    assert posts(page, 'prefs')[-1]['body'] == {'weekly_goal_minutes': 180, 'monthly_goal_minutes': 90, 'plan_minutes_per_topic': None}
    plan = page.locator('[data-target="plan_minutes_per_topic"] input')
    plan.fill('3')
    assert plan.get_attribute('aria-invalid') == 'true'
    assert 'Choose between 5 min and 10 h' in page.locator('[data-target="plan_minutes_per_topic"]').inner_text()
    assert page.get_by_role('button', name='Save targets').is_disabled()
    plan.fill('')
    page.get_by_role('button', name='Clear weekly target').click()
    page.wait_for_function("window.__lhPracticeState.posts.filter(p => p.path === 'prefs').length === 2")
    assert posts(page, 'prefs')[-1]['body'] == {'weekly_goal_minutes': None}
    assert page.evaluate("Object.keys(localStorage).filter(k => k.includes('target'))") == []
    assert_clean(h)


def test_progress_history_table_scrolls_inside_its_card_on_a_phone(harness):
    h, page = open_view(harness, 'progress', viewport=(390, 844))
    table = page.locator('[data-part="per-course"]')
    table.wait_for()
    wrapper = page.locator('.lh-table-wrap', has=table)
    assert wrapper.evaluate("el => getComputedStyle(el).overflowX") == 'auto'
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    assert table.get_by_role('button', name='Open').first.count() == 1
    assert_clean(h)


def test_timer_starts_pauses_finishes_and_discards_u43_u45_u46(harness):
    h, page = open_view(harness, 'progress')
    timer = page.locator('[data-part="timer"]')
    timer.locator('[data-part="timer-start"]').wait_for()
    selects = timer.locator('select')
    assert selects.nth(0).input_value() == 'focus25'  # U43: the server's first preset
    assert selects.nth(1).input_value() == 'sec-1-3'  # the open section
    timer.get_by_role('button', name='Start focus timer').click()
    timer.locator('[data-part="clock"]').wait_for()
    start = posts(page, 'timer/start')[-1]['body']
    assert {k: v for k, v in start.items() if k != 'op_id'} == {'course_id': 'math-analysis', 'preset_id': 'focus25', 'topic_id': 'sec-1-3'}
    assert re.fullmatch(r'start-\d+-[a-z0-9]+', start['op_id'])
    assert timer.locator('[data-part="clock"]').get_attribute('role') == 'timer'
    assert timer.locator('[data-part="timer-badge"]').inner_text() == 'Focus running'
    timer.get_by_role('button', name='Finish and save…').click()
    timer.locator('[data-part="timer-finish"]').wait_for()
    assert posts(page, 'timer/stop') == []  # U45: opening the panel neither stops nor saves
    timer.get_by_role('button', name='Pause').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'timer/pause')")
    timer.locator('[data-part="timer-badge"]', has_text='Paused').wait_for()
    timer.get_by_role('button', name='Discard…').click()
    disc = timer.locator('[data-part="timer-discard"]')
    disc.locator('select').select_option('other')
    disc.locator('input').fill('the phone rang')
    disc.locator('select').select_option('')
    disc.get_by_role('button', name='Discard without counting').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'timer/cancel')")
    assert 'reason' not in posts(page, 'timer/cancel')[-1]['body']  # U46
    timer.locator('[data-part="timer-start"]').wait_for()
    assert_clean(h)


def test_a_timer_in_another_course_is_named_not_shown_as_an_id(harness):
    h, page = open_view(harness, 'progress', practice={'timer': 'foreign'})
    banner = page.wait_for_selector('[data-part="timer-foreign"]')
    assert 'German A1–B2' in banner.inner_text()
    assert page.locator('[data-part="timer"]').get_by_role('button', name='Open that course').is_visible()
    assert 'german' not in page.locator('[data-part="timer"]').inner_text()
    assert_clean(h)


def test_patterns_ask_for_the_course_and_record_a_reason_u30_u37(harness):
    h, page = open_view(harness, 'progress')
    sig = page.locator('[data-signal="repeated-short-cancelled"]')
    sig.locator('summary').click()
    assert sig.locator('details').inner_text().splitlines()[1:] == ['Sessions discarded: 3', 'Very short sessions: 2']
    sig.get_by_role('button', name='Add a reason (optional)').click()
    form = sig.locator('[data-part="reason-form"]')
    assert form.locator('select').nth(0).input_value() == 'math-analysis'  # U30: asks which course
    record = form.get_by_role('button', name='Record this reason')
    assert record.is_disabled()  # U37: never a dead "Record"
    form.locator('select').nth(1).select_option('interrupted')
    assert record.is_enabled()
    record.click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'reflection')")
    assert posts(page, 'reflection')[-1]['body'] == {'course_id': 'math-analysis', 'signal_id': 'repeated-short-cancelled', 'reason': 'interrupted'}
    assert page.locator('[data-signal="overdue-review-math-analysis"] button').count() == 0
    assert '{' not in page.locator('[data-part="patterns"]').inner_text()
    assert_clean(h)


def test_reminder_edits_survive_a_refresh_and_copy_is_honest_u28_u34(harness):
    h, page = open_view(harness, 'progress')
    card = page.locator('[data-part="reminder"]')
    card.get_by_label('Remind me to study').check()
    card.get_by_label('Tue').check()
    page.get_by_role('button', name='Save targets').click()  # reloads the summary
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'prefs')")
    page.wait_for_timeout(150)
    assert card.get_by_label('Remind me to study').is_checked() and card.get_by_label('Tue').is_checked()
    card.get_by_role('button', name='Save reminder').click()
    page.wait_for_function("window.__lhPracticeState.posts.filter(p => p.path === 'prefs').length === 2")
    assert posts(page, 'prefs')[-1]['body'] == {'reminder': {'enabled': True, 'time_of_day': '19:00', 'days': ['tue']}}
    card.get_by_role('button', name='Show the reminder for KiroCrew').click()
    card.locator('[data-part="handoff"]').wait_for()
    card.get_by_role('button', name='Copy the reminder').click()
    note = card.locator('[data-part="handoff"] .lh-small')
    page.wait_for_function("document.querySelector('[data-part=\"handoff\"] .lh-small').textContent.length > 0")
    assert note.inner_text().startswith(('Copied.', 'Copy was blocked.'))
    assert_clean(h)


def test_progress_summary_failure_is_an_alert_with_retry_u31(harness):
    h, page = boot(harness, '#/math-analysis/unit-1/sec-1-3/progress', {'fail': ['summary']})
    alert = page.wait_for_selector('[data-state="progress-error"][role="alert"]')
    assert 'Your study totals could not load' in alert.inner_text()
    assert page.locator('[data-part="timer"]').count() == 1 and page.locator('[data-part="history"]').count() == 0
    assert_clean(h)


def test_checkpoint_note_goes_to_the_newest_session_and_errors_stay_in_place_u2(harness):
    h, page = open_view(harness, 'progress', practice={'fail': ['checkpoint']})
    card = page.locator('[data-part="sessions"]')
    assert card.locator('[data-part="session-list"] li').first.inner_text().startswith('Continue learning')
    assert 'Next time: Revisit the divergence test.' in card.inner_text()
    save = card.get_by_role('button', name='Save the note')
    assert save.is_disabled()
    card.get_by_label('Next action').fill('Try the ratio test on question 3')
    assert save.is_enabled()
    save.click()
    card.locator('[data-part="cp-error"][role="alert"]').wait_for()
    assert posts(page, 'checkpoint') == []
    card.get_by_role('button', name='Save the note').click()
    card.locator('[data-part="cp-saved"]').wait_for()
    body = posts(page, 'checkpoint')[-1]['body']
    assert body['exact_next_action'] == 'Try the ratio test on question 3' and body['session_id'].startswith('session-')
    assert body['session_id'] == page.evaluate("window.__lhPracticeState.posts.find(p => p.path === 'checkpoint').body.session_id")
    assert_clean(h)


def test_attempts_can_be_confirmed_and_the_degree_plan_opens(harness):
    h, page = open_view(harness, 'progress')
    rec = page.locator('[data-part="attempts"] li')
    assert rec.count() == 1 and 'Partly right' in rec.inner_text() and 'Convergence tests' in rec.inner_text()
    rec.get_by_role('button', name='Confirm this attempt').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'attempt/confirm')")
    page.get_by_role('button', name='Show my degree plan').click()
    deg = page.locator('[data-part="degree"]')
    deg.get_by_role('button', name='Mathematics: Analysis').wait_for()
    assert 'Semester 1' in deg.inner_text() and 'Statistics' in deg.inner_text()
    assert_clean(h)


def test_library_plays_with_tracks_and_transcripts_and_loads_nothing_early(harness):
    h, page = open_view(harness, 'library')
    # The library groups what was made by the part of the course it came from, so an item is a
    # li[data-item] inside its group rather than a direct child of the items container.
    items = page.locator('[data-part="items"] li[data-item]')
    assert items.count() == 3
    pod = page.locator('[data-kind="audio"]')
    audio = pod.locator('audio')
    assert audio.get_attribute('preload') == 'none' and audio.get_attribute('controls') is not None
    track = audio.locator('track')
    assert track.get_attribute('kind') == 'captions' and track.get_attribute('srclang') == 'en'
    assert track.get_attribute('src').endswith('/files/subtitles')
    assert 'Not reviewed yet' in pod.inner_text() and 'Candidate: check it against your sources' in pod.inner_text()
    pod.locator('summary').click()
    pod.locator('[data-part="transcript"]', has_text='Each step closes half of the gap').wait_for()  # fetched from the job view
    img = page.locator('[data-kind="image"] img')
    assert img.get_attribute('alt').startswith('Partial sums shown as bars')
    assert page.locator('[data-kind="video"] video').get_attribute('preload') == 'none'
    page.locator('[data-part="filters"] button', has_text='Images').click()
    assert page.locator('[data-part="filters"] button[aria-pressed="true"]').inner_text() == 'Images'
    assert items.count() == 1
    assert not [u for u in h.requests if '/files/audio' in u or '/files/subtitles' in u or u.endswith('/video')]
    assert_clean(h)


def test_library_transcript_retries_a_transient_failure_by_itself(harness):
    """One failed read — a restarting backend is the usual cause — must not need the learner to
    close and reopen the panel: the app retries once and simply shows the transcript."""
    h, page = open_view(harness, 'library', practice={'failOnce': {'job': 1}})
    pod = page.locator('[data-kind="audio"]')
    pod.locator('summary').click()
    pod.locator('[data-part="transcript"]', has_text='Each step closes half of the gap').wait_for(timeout=10000)
    assert pod.locator('[data-part="transcript-retry"] button').is_hidden()
    assert_clean(h)


def test_library_transcript_offers_a_retry_button_when_it_keeps_failing(harness):
    """A read that fails twice gives a button, not a dead end that only says 'open this again'."""
    h, page = open_view(harness, 'library', practice={'fail': ['job']})
    pod = page.locator('[data-kind="audio"]')
    pod.locator('summary').click()
    box = pod.locator('[data-part="transcript"]')
    again = pod.locator('[data-part="transcript-retry"] button')
    for _ in range(40):
        if 'could not load' in box.inner_text():
            break
        page.wait_for_timeout(300)
    assert 'could not load' in box.inner_text()
    assert again.is_visible() and 'Try again' in again.inner_text()
    assert_clean(h)


def test_library_failure_is_an_alert_and_empty_points_to_the_studio(harness):
    h, page = boot(harness, '#/math-analysis/unit-1/sec-1-3/library', {'fail': ['content', 'media', 'library']})
    page.wait_for_selector('[data-state="library-error"][role="alert"]')
    h2, page2 = boot(harness, '#/python/-/-/library')
    empty = page2.wait_for_selector('#lh-panel-library [data-state="empty"]')
    assert 'Nothing here yet' in empty.inner_text()
    page2.get_by_role('button', name='Open the Content studio').click()
    page2.wait_for_function("location.hash.endsWith('/studio')")
    assert_clean(h)
    assert_clean(h2)


STATE_PILLS = {'ready': 'Ready', 'not-installed': 'Not installed', 'not-configured': 'Needs setup',
               'unsupported-platform': 'Not on this computer', 'error': 'Problem'}


def test_studio_rows_pills_reasons_fixes_and_generate_m1_m2_u50(harness):
    h, page = open_view(harness, 'studio')
    rows = page.locator('[data-part="backends"] > li')
    assert [rows.nth(i).get_attribute('data-backend') for i in range(rows.count())] == ['narration', 'podcast', 'image', 'narrated-slides', 'variant']
    pills = page.locator('[data-part="backends"] [data-part="pill"]').all_inner_texts()
    assert pills == ['Ready', 'Needs setup', 'Needs setup', 'Not installed', 'Ready']
    for backend, reason in [('podcast', 'Pick two different voices for the podcast'), ('image', 'No image model is set yet'), ('narrated-slides', 'ffmpeg is not on PATH')]:
        gen = page.locator(f'button[data-backend="{backend}"]')
        assert gen.is_disabled()
        assert page.locator('#' + gen.get_attribute('aria-describedby')).inner_text() == reason
    assert page.locator('[data-backend="narrated-slides"] [data-part="fix"] code').inner_text() == 'brew install ffmpeg'
    page.locator('[data-backend="narrated-slides"] [data-part="fix"] button').click()
    note = page.locator('[data-backend="narrated-slides"] [data-part="fix"] .lh-small[aria-live]')
    page.wait_for_function("document.querySelector('[data-backend=\"narrated-slides\"] [data-part=\"fix\"] [aria-live]').textContent.length > 0")
    assert note.inner_text().startswith(('Copied.', 'Copy was blocked.'))
    gen = page.locator('button[data-backend="narration"]')
    assert gen.is_enabled()
    gen.click()
    # One flow now: the dialog writes (or reuses) a script and nothing is queued before approval.
    page.wait_for_selector('[data-part="studio-script-dialog"]')
    assert page.locator('[data-part="studio-script-prompt"]').count() == 1
    assert not posts(page, 'content/jobs')
    page.locator('[data-part="studio-script-earlier"] button', has_text='Review it').click()
    page.wait_for_selector('[data-part="studio-script-text"]')
    assert 'partial sums' in page.locator('[data-part="studio-script-text"]').inner_text()
    page.locator('[data-part="studio-script-approve"]').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'content/jobs')")
    body = posts(page, 'content/jobs')[-1]['body']
    assert body['backend'] == 'narration' and re.fullmatch(r'cs-[0-9a-f]{24}', body['script_id'])
    first = page.locator('[data-part="job-list"] > li').first
    assert 'Waiting to start' in first.inner_text()
    # A live job carries a running clock, so a stalled job is distinguishable from a working one.
    clk = first.locator('[data-part="job-elapsed"]')
    clk.wait_for(timeout=5000)
    started_at = clk.inner_text()
    assert started_at.startswith('Waiting to start') and ':' in started_at
    for _ in range(40):
        if clk.inner_text() != started_at:
            break
        page.wait_for_timeout(300)
    assert clk.inner_text() != started_at, 'the elapsed clock ticks while the job runs'
    first.locator('.lh-badge', has_text='Made · not reviewed yet').wait_for(timeout=15000)  # U50: polled, no reload
    assert 'Candidate: check it against your sources' in page.locator('[data-part="job-list"] > li').first.inner_text()
    page.locator('#lh-tab-library').click()
    page.locator('[data-part="items"] li', has_text='Narration: Convergence tests read aloud').wait_for()
    assert_clean(h)


@pytest.mark.parametrize('state', list(STATE_PILLS))
def test_studio_every_state_has_its_pill_and_only_ready_generates(harness, state):
    over = {'image': {'state': state, 'detail': f'Image maker is {state}', 'fix': 'content.image.model_id' if state != 'ready' else None}}
    h, page = open_view(harness, 'studio', practice={'backends': over})
    row = page.locator('[data-backend="image"][data-state]')
    assert row.get_attribute('data-state') == state
    assert row.locator('[data-part="pill"]').inner_text() == STATE_PILLS[state]
    gen = page.locator('button[data-backend="image"]')
    # A ready maker writes its own brief in the dialog; a maker that is not ready keeps its reason.
    assert gen.is_disabled() == (state != 'ready')
    if state == 'ready':
        gen.click()
        page.wait_for_selector('[data-part="studio-script-dialog"]')
        assert page.locator('[data-part="studio-script-prompt"]').count() == 1
    else:
        reason = page.locator('#' + gen.get_attribute('aria-describedby')).inner_text()
        assert reason == f'Image maker is {state}'
    assert (row.locator('[data-part="fix"]').count() == 1) == (state != 'ready')
    assert_clean(h)


def test_studio_load_failure_offers_retry(harness):
    h, page = boot(harness, '#/math-analysis/unit-1/sec-1-3/studio', {'fail': ['backends']})
    page.wait_for_selector('[data-state="studio-error"][role="alert"]')
    assert_clean(h)


def test_explain_it_differently_offers_the_seven_styles(harness):
    h, page = open_view(harness, 'studio')
    buttons = page.locator('[data-part="style-buttons"] button')
    assert buttons.count() == 7
    assert [buttons.nth(i).get_attribute('data-style') for i in range(7)] == ['analogy', 'simpler', 'step-by-step', 'visual', 'story', 'socratic', 'exam-style']
    buttons.nth(0).click()
    page.wait_for_function("location.hash.endsWith('/tutor')")
    draft = page.evaluate(TUTOR_DRAFT)
    assert 'using an everyday analogy' in draft and '(style: analogy)' in draft and '"Convergence tests"' in draft
    assert_clean(h, allow_missing=('tutor.mjs',))


def test_owner_shares_a_concept_with_relations_and_reviews_material_u61_u62_u64(harness):
    h, page = open_view(harness, 'owner')
    share = page.locator('[data-part="share"]')
    share.get_by_role('button', name='Prepare the snapshot for review').click()
    assert share.locator('[role="alert"]').inner_text() == 'Give the publication a title.'
    share.get_by_label('Publication title').fill('Series basics')
    c1 = share.locator('[data-concept="1"]')
    c1.get_by_label('Name').fill('Series')
    c1.get_by_label('Definition').fill('The sum of the terms of a sequence.')
    c1.get_by_label('Source references, one per line').fill('Analysis I, unit 1, p. 12')
    share.get_by_role('button', name='Add another concept').click()
    c2 = share.locator('[data-concept="2"]')
    c2.get_by_label('Name').fill('Partial sum')
    c2.get_by_label('Definition').fill('The sum of the first n terms.')
    c2.get_by_label('Source references, one per line').fill('Analysis I, unit 1, p. 13')
    share.get_by_role('button', name='Add a link').click()
    share.get_by_label('Link 1: how they connect').fill('is built from')
    share.get_by_role('button', name='Prepare the snapshot for review').click()
    share.locator('[data-part="snapshot-status"]', has_text='Waiting for your approval').wait_for()
    body = posts(page, 'publication')[-1]['body']
    assert body['title'] == 'Series basics' and [c['id'] for c in body['concepts']] == ['concept-1', 'concept-2']
    assert body['relations'] == [{'source': 'concept-1', 'target': 'concept-2', 'type': 'is built from', 'explanation': 'is built from'}]
    share.get_by_role('button', name='Approve and publish').click()
    share.locator('[data-part="snapshot-status"]', has_text='Published').wait_for()
    assert '2 items in Knowledge' in share.locator('[data-part="receipt"]').inner_text()
    share.get_by_role('button', name='Edit this as a new draft').click()  # U64: prefilled from the snapshot
    assert share.get_by_label('Publication title').input_value() == 'Series basics'
    assert share.locator('[data-part="saved"] li').inner_text().startswith('Series basics')
    review = page.locator('[data-part="review"]')
    review.locator('[data-part="artifacts"] li').first.get_by_role('button', name='Mark as reviewed').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'artifact/review')")
    assert posts(page, 'artifact/review')[-1]['body'] == {'decision': 'reviewed'}
    review.locator('[data-part="media"] li').get_by_role('button', name='Delete…').click()
    page.wait_for_selector('dialog[open]')
    page.get_by_role('button', name='Delete video').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'media/delete')")
    review.locator('[data-part="content"] li').first.get_by_role('button', name='Mark as reviewed').click()
    page.wait_for_function("window.__lhPracticeState.posts.some(p => p.path === 'content/review')")
    assert posts(page, 'content/review')[-1]['body']['decision'] == 'accept'
    first = review.locator('[data-part="content"] li').first
    first.locator('[data-part="decision"]', has_text='Reviewed').wait_for()
    first.get_by_role('button', name='Mark as not usable').click()
    page.wait_for_function("window.__lhPracticeState.posts.filter(p => p.path === 'content/review').length === 2")
    assert posts(page, 'content/review')[-1]['body']['decision'] == 'reject'
    first.locator('[data-part="decision"]', has_text='Marked not usable').wait_for()
    page.locator('#lh-tab-library').click()
    page.wait_for_selector('#lh-panel-library [data-part="items"]')
    assert page.locator('#lh-panel-library [data-part="items"] li', has_text='Two-voice podcast').count() == 0  # not usable: kept out of the Library
    assert_clean(h)


def test_home_reads_b1_weak_areas_shape(harness):
    h, page = boot(harness, '#/math-analysis')
    page.wait_for_selector('.lh-weak li')
    assert page.locator('.lh-weak li strong').all_inner_texts() == ['Series: Definition and Convergence', 'Convergence tests']
    assert page.locator('.lh-weak li .lh-why').first.inner_text() == 'Not yet done on your own: 100%; Open reviews and mix-ups: 100%'
    assert_clean(h)


def test_home_re_reads_weak_spots_each_time_it_is_shown_again(harness):
    # D1: Home stays mounted while hidden and read weak spots once per page, so a
    # quiz round changed nothing on Home until a reload.
    h, page = boot(harness, '#/math-analysis')
    page.wait_for_selector('#lh-panel-home .lh-weak li')
    assert page.locator('#lh-panel-home .lh-weak li strong').all_inner_texts() == ['Series: Definition and Convergence', 'Convergence tests']
    page.locator('#lh-tab-practice').click()
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    page.evaluate("""() => { const get = window.__lhApi.get; window.__lhApi.get = async path => {
      const v = await get(path);  // after a practice round only the second topic is still weak
      if (/\\/weak-areas$/.test(path)) for (const c of v.courses) c.topics = c.topics.filter(t => t.topic_id !== 'sec-1-2');
      return v; }; }""")
    page.locator('#lh-tab-home').click()
    page.wait_for_function("Array.from(document.querySelectorAll('#lh-panel-home .lh-weak li strong')).map(e => e.textContent).join('|') === 'Convergence tests'")
    assert_clean(h)


HOLD_PROPOSALS_UNTIL_WEAK_AREAS = """(() => {
  // As on the real server: a course's proposals exist only once weak-areas has been read.
  let api;
  Object.defineProperty(window, '__lhApi', {configurable: true, get: () => api, set: v => {
    api = v;
    const held = window.__lhPracticeState.proposals.splice(0), get = v.get;
    v.get = path => { if (/\\/weak-areas$/.test(path)) window.__lhPracticeState.proposals.push(...held.splice(0)); return get(path); };
  }});
})();"""


def test_first_practice_visit_lists_the_proposals_weak_areas_just_made(harness):
    # D1: the proposals list was fetched in parallel with the weak-areas read that
    # creates the proposals, so the first visit showed none until a reload.
    h = harness()
    h.page.add_init_script(HOLD_PROPOSALS_UNTIL_WEAK_AREAS)
    page = h.open(FIXTURES, '#/math-analysis/unit-1/sec-1-3/practice')
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    page.wait_for_function("document.querySelectorAll('[data-part=\"proposals\"] > li').length === 2")
    paths = page.evaluate('window.__lhApi.calls.map(c => c.path)')
    first = lambda pred: next(i for i, p in enumerate(paths) if pred(p))
    assert first(lambda p: p.endswith('/weak-areas')) < first(lambda p: '/tutor/proposals' in p)
    assert_clean(h)


def test_no_raw_ids_or_machine_strings_in_any_c2_view(harness):
    h, page = open_view(harness, 'practice')
    tokens = page.evaluate('window.__lhApi.hiddenTokens')
    assert 'section:s-' in tokens and 'math-analysis' in tokens
    texts = []
    for view, sel in [('practice', '#lh-tab-practice'), ('progress', '#lh-tab-progress'), ('library', '#lh-tab-library'), ('studio', '#lh-tab-studio'),
                      ('owner', '.lh-side-links button[data-view="owner"]')]:
        page.locator(sel).click()
        page.wait_for_selector(f'#lh-panel-{view}[data-state="ready"]')
        page.wait_for_timeout(400)
        texts.append(page.locator(f'#lh-panel-{view}').inner_text())
    for text in texts:
        for token in tokens + ['null', 'NaN', '[object Object]', 'insufficient evidence', 'label weak']:
            assert token not in text, token
    assert_clean(h)


def _rgb(value):
    v = value.strip()
    m = re.match(r'rgba?\(([^)]*)\)', v)
    if m:
        return [float(x) for x in re.split(r'[ ,/]+', m.group(1).strip())[:3]]
    m = re.match(r'color\(srgb ([^)]*)\)', v)
    assert m, v
    return [float(x) * 255 for x in m.group(1).split()[:3]]


def _contrast(a, b):
    def lum(c):
        def ch(x):
            x /= 255
            return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
        r, g, bl = (ch(x) for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


PAIRS_JS = """() => {
  const cs = el => getComputedStyle(el);
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = cs(e).backgroundColor; if (c && !/rgba\\(0, 0, 0, 0\\)|transparent/.test(c)) return c; } return 'rgb(255,255,255)'; };
  const pick = sel => Array.from(document.querySelectorAll(sel)).filter(e => e.getClientRects().length).slice(0, 4);
  const out = [];
  for (const sel of ['#lh-panel-studio .lh-pill', '#lh-panel-studio .lh-reason', '#lh-panel-studio .lh-fix code', '#lh-panel-studio .lh-small']) for (const e of pick(sel)) out.push([sel, cs(e).color, bgOf(e)]);
  return out;
}"""


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_c2_text_passes_contrast_in_both_themes(harness, theme):
    h, page = open_view(harness, 'studio')
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    page.wait_for_timeout(450)
    pairs = page.evaluate(PAIRS_JS)
    assert len(pairs) >= 8
    low = [(sel, round(_contrast(_rgb(fg), _rgb(bg)), 2)) for sel, fg, bg in pairs if _contrast(_rgb(fg), _rgb(bg)) < 4.5]
    assert low == []
    assert_clean(h)


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_screenshots(harness, shots_dir, theme):
    h, page = open_view(harness, 'practice', color_scheme=theme)
    page.locator('.lh-seg label', has_text=theme.capitalize()).click()
    page.mouse.move(0, 0)
    page.wait_for_timeout(300)
    shots = []
    def shot(name, full=True):
        p = shots_dir / f'c2-{name}-{theme}.png'
        page.screenshot(path=str(p), full_page=full)
        shots.append(p)
    shot('practice')
    page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open]')
    page.locator('dialog .lh-opt label', has_text='Ratio test').click()
    page.get_by_role('button', name='Check answer').click()
    page.wait_for_timeout(500)
    shot('quiz-dialog', full=False)
    page.keyboard.press('Escape')
    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').click()
    page.wait_for_selector('dialog[open].lh-cards-dialog')
    page.get_by_role('button', name='Show answer').click()
    page.wait_for_timeout(600)
    shot('flashcards-dialog', full=False)
    page.keyboard.press('Escape')
    for view in ('progress', 'library', 'studio'):
        page.locator(f'#lh-tab-{view}').click()
        page.wait_for_selector(f'#lh-panel-{view}[data-state="ready"]')
        page.wait_for_timeout(500)
        shot(view)
    page.locator('.lh-side-links button[data-view="owner"]').click()
    page.wait_for_selector('#lh-panel-owner[data-state="ready"]')
    page.wait_for_timeout(400)
    shot('owner')
    for p in shots:
        assert p.stat().st_size > 10000, p
    assert_clean(h)


def test_customize_summary_names_only_what_the_kind_can_use(run_node):
    """The Customize panel's "what will be asked" line, pulled out as a pure function *because*
    nothing could check it inside the DOM: a narration's own summary used to announce
    "Look: Pointed figure" -- a choice seeded from the remembered setting that reaches no narration
    brief at all. Each clause now appears only where the chosen kind can use it."""
    out = run_node(DOM_SHIM + imports(('s', 'ui/app/content-studio.mjs')) + r"""
const tables = {lengths: {medium: {sentences: {narration: 'Length: 5 to 6 scenes.'}}},
  styles: {analogy: {label: 'With an analogy'}},
  generator_presets: {image_styles: {'labeled-figure': {label: 'Pointed figure'}}},
  defaults: {order: ['analogy'], label_one: 'Style', label_many: 'Styles'}};
console.log(JSON.stringify({
  narration: s.customizeSummary({scriptKind: 'narration', length: 'medium', chosen: ['With an analogy'],
                                 look: 'labeled-figure', focus: '', tables}),
  image: s.customizeSummary({scriptKind: 'image-brief', length: 'medium', chosen: [], look: 'labeled-figure',
                             focus: 'the band', tables}),
  bare: s.customizeSummary({scriptKind: 'narration', tables}),
}));
""")
    assert 'Look:' not in out['narration'], out['narration']
    assert 'Style: With an analogy' in out['narration'] and 'Focus: the topic of this card' in out['narration']
    assert out['image'] == 'Look: Pointed figure Focus: the band', out['image']
    assert out['bare'] == 'Focus: the topic of this card'
