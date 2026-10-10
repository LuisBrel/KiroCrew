"""R17 K5: fixes found by the end-to-end audit of the learning features (real UI, real server.py,
fake makers, local Chrome). Each test was red against the code the audit drove, then green.

* an offer passes no learner focus (it showed an instruction as "Focus:" and as the picture caption)
* End session honours a stored Auto even when it is pressed before the settings read lands
* the idle "pack is ready" card stops offering "Check the cards" once that pack is saved
* "already in your deck" is not headed "Nothing to pack yet"
* a review round puts overdue reviews first, then due ones, then new cards
* the Flashcards card does not count never-seen cards as reviews due today
* Home's weak spots leave out on-track topics with nothing to act on
* a quiz answer is filed under the quiz it was given in, not under a flashcard deck saved first
* the tutor chat's send() reports a refused send, so Create does not claim the tutor is writing
"""
import json
import pathlib
from datetime import datetime, timedelta, timezone

import pytest

from test_h3_offers_ui import BAYES, CARDS, TEXT, live_reply, open_page, page_file, t  # noqa: F401  (fixtures)
from test_h4_pack_ui import COURSE, backend, data, open_pack  # noqa: F401  (fixtures)
import practice  # noqa: E402  (test_h4_pack_ui put backend/ on sys.path)

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui' / 'app'


def url(rel):
    return (UI / rel).resolve().as_uri()


# ------------------------------------------------------------------ offers (H3 x H2)

def test_k5_an_offer_passes_no_learner_focus(open_page):
    """The offer's topic is the subject; a sentence like '... for this learner, following what the tutor
    just explained' reached create_resources as the learner's focus, so every offer card read
    'Focus: <that sentence>', an offered picture used it as its caption, and an offered deck skipped the
    study guide and asked the tutor to write one 'focusing on Flashcards on ...'."""
    h = open_page()
    page = h.page
    live_reply(page, TEXT, [BAYES, CARDS])
    for offer in (BAYES, CARDS):
        page.get_by_role('button', name=offer['label'], exact=True).click()
    page.wait_for_function('window.__t.cards === 2')
    calls = t(page, 'calls')
    assert [(c['kind'], c['topic']) for c in calls] == [('diagram', "Bayes' rule"), ('flashcards', 'conditional probability')]
    assert [c['prompt'] for c in calls] == [None, None], calls


# ------------------------------------------------------------------ the session pack (H4)

PACK_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>K5 pack</title>
<link rel="stylesheet" href="__CSS__"></head><body><div class="lh-app" id="app"><div id="header"></div>
<div id="settings"></div><ol id="log"></ol></div>
<script type="module">
import {mountSessionPack} from '__PACK__';
const cfg = window.__k5cfg || {};
const k = window.__k5 = {posts: [], gets: [], release: null};
const card = n => 'c-' + String(n).repeat(20);
const PREVIEW = {state: 'ready', course_id: 'math-analysis', session_id: 'session-k5', slot: 'learning-math-analysis-k5', section_id: 's-1-2',
  cards: [{item_id: 'i1', prompt: 'Partial sum', answer: 'The sum of the first n terms.', origin: 'covered', card_id: card(1)}],
  questions: [{item_id: 'q1', prompt: 'When does a series converge?', answer: 'When its partial sums converge.', origin: 'covered', card_id: card(2)}]};
const set = (kind, n) => ({set_id: 'ps-' + String(n).repeat(20), kind, scope: 'section:s-1-2', source: 'tutor', title: kind,
  items: [{card_id: card(n), prompt: 'Saved ' + kind, answer: 'x', origin: 'tutor'}]});
const SAVED = {status: 'saved', course_id: 'math-analysis', sets: [set('flashcards', 3), set('quiz', 4)], skipped: 0};
const api = {
  get(path) {
    k.gets.push(path);
    if (!path.endsWith('/tutor/settings')) return Promise.reject(Object.assign(new Error('404'), {status: 404}));
    const value = {offers: 'ask', pack: 'ask', pack_on_idle: false, idle_minutes: 20, ...(cfg.settings || {})};
    if (cfg.holdSettings) return new Promise(r => { k.release = () => r(value); });
    return Promise.resolve(value);
  },
  post(path, body) {
    k.posts.push({path, body: JSON.parse(JSON.stringify(body))});
    if (path.endsWith('/practice/pack')) return Promise.resolve(cfg.pack || PREVIEW);
    if (path.endsWith('/practice/pack/save')) return Promise.resolve(cfg.save || SAVED);
    return Promise.reject(Object.assign(new Error('404'), {status: 404}));
  },
};
const s = {phase: 'ready', everRead: true, slot: 'learning-math-analysis-k5', sessionId: 'session-k5', pending: [],
  rows: [{role: 'user', content: 'When does a series converge?', seq: 1}, {role: 'assistant', content: 'When its partial sums converge.', seq: 2}],
  awaiting: false, sending: false, running: false, lock: null, modelBusy: false};
const log = document.getElementById('log');
const ctx = {root: document.getElementById('app'), win: window, api, courseId: 'math-analysis', sectionId: 's-1-2', sectionTitle: 'Series',
  session: {state: () => s, canSend: () => true, fill() {}, send: async () => false, get slot() { return s.slot; }},
  headerSlot: document.getElementById('header'), settingsSlot: document.getElementById('settings'), composerSlot: null,
  appendCard: el => { const li = document.createElement('li'); li.appendChild(el); log.appendChild(li); return li; },
  onReply: () => () => {}};
k.handle = mountSessionPack(ctx);
window.__lhReady = true;
</script></body></html>"""


@pytest.fixture
def pack_page(harness, tmp_path):
    path = tmp_path / 'k5-pack.html'
    path.write_text(PACK_PAGE.replace('__CSS__', url('lh.css')).replace('__PACK__', url('views/tutor-pack.mjs')), encoding='utf-8')

    def go(cfg=None, clock=None):
        h = harness(viewport=(1100, 800))
        if clock:
            h.page.clock.install(time=clock)
        h.page.add_init_script('window.__k5cfg = ' + json.dumps(cfg or {}) + ';')
        h.page.goto(path.as_uri(), timeout=20000)
        h.page.wait_for_function('window.__lhReady === true', timeout=15000)
        return h
    return go


def posts(page, suffix):
    return page.evaluate('s => window.__k5.posts.filter(p => p.path.endsWith(s))', suffix)


def test_k5_end_session_waits_for_the_stored_auto_setting(pack_page):
    """A host slow to answer GET tutor/settings: End session pressed first must still follow the
    learner's stored Auto (save at once), not open the Ask preview from the default."""
    h = pack_page({'settings': {'pack': 'auto'}, 'holdSettings': True})
    page = h.page
    page.click('[data-part="end-session"]')
    page.wait_for_function("window.__k5.posts.some(p => p.path.endsWith('/practice/pack'))")
    page.wait_for_timeout(400)
    assert page.locator('dialog.lh-pack-dialog[open]').count() == 0      # no Ask preview from the default
    page.evaluate('window.__k5.release()')
    page.locator('[data-part="pack-card"][data-state="saved"]').wait_for(timeout=8000)
    assert page.locator('dialog.lh-pack-dialog[open]').count() == 0
    assert len(posts(page, '/practice/pack/save')) == 1
    assert not h.app_errors() and not h.non_file_requests()


def test_k5_the_idle_ready_card_stops_offering_the_pack_once_it_is_saved(pack_page):
    h = pack_page({'settings': {'pack': 'ask', 'pack_on_idle': True, 'idle_minutes': 5}}, clock='2026-10-04T08:00:00Z')
    page = h.page
    page.wait_for_function("window.__k5.gets.length === 1")
    page.wait_for_timeout(300)
    page.clock.fast_forward('05:05')
    ready = page.locator('[data-part="pack-card"][data-state="ready"]')
    ready.wait_for(timeout=8000)
    ready.locator('[data-part="pack-review"]').click()
    page.locator('dialog.lh-pack-dialog[open] [data-part="pack-save"]').click()
    page.locator('[data-part="pack-card"][data-state="saved"]').wait_for(timeout=8000)
    live = ready.locator('[data-part="pack-review"]')
    assert live.count() == 0 or not live.is_enabled(), 'the saved pack can still be opened and saved again'
    assert len(posts(page, '/practice/pack/save')) == 1
    assert not h.app_errors() and not h.non_file_requests()


@pytest.mark.parametrize('route', ['build', 'save'])
def test_k5_already_in_the_deck_is_not_headed_nothing_to_pack_yet(pack_page, route):
    already = 'Everything from this session is already in your practice deck.'
    cfg = ({'pack': {'state': 'empty', 'reason': 'already-in-deck', 'message': already, 'cards': [], 'questions': []}}
           if route == 'build' else {'settings': {'pack': 'auto'}, 'save': {'status': 'nothing-new', 'sets': [], 'skipped': 2}})
    h = pack_page(cfg)
    page = h.page
    page.wait_for_function("window.__k5.gets.length === 1")
    page.wait_for_timeout(200)
    page.click('[data-part="end-session"]')
    card = page.locator('[data-part="pack-card"]').last
    card.wait_for(timeout=8000)
    assert already in card.inner_text()
    head = card.locator('h3').inner_text()
    assert head != 'Nothing to pack yet' and 'already' in head.lower(), head
    assert not h.app_errors()


# ------------------------------------------------------------------ spaced repetition order (C2)

def test_k5_a_review_round_takes_overdue_then_due_then_new_cards(run_node):
    now = datetime.now(timezone.utc)
    iso = lambda d: (now + d).strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
    card = lambda n: 'c-' + str(n) * 20  # noqa: E731
    raw = [{'card_id': card(1), 'prompt': 'new one', 'schedule': {'status': 'new', 'due': True, 'due_at': None}},
           {'card_id': card(2), 'prompt': 'not yet', 'schedule': {'status': 'learning', 'due': False, 'due_at': iso(timedelta(days=1))}},
           {'card_id': card(3), 'prompt': 'due an hour ago', 'schedule': {'status': 'learning', 'due': True, 'due_at': iso(-timedelta(hours=1))}},
           {'card_id': card(4), 'prompt': 'new two', 'schedule': {'status': 'new', 'due': True, 'due_at': None}},
           {'card_id': card(5), 'prompt': 'nine days overdue', 'schedule': {'status': 'review', 'due': True, 'due_at': iso(-timedelta(days=9))}}]
    out = run_node(f"import * as q from {json.dumps(url('quiz.mjs'))};\n"
                   f"const items = {json.dumps(raw)}.map(q.normalizeItem);\n"
                   "console.log(JSON.stringify({all: q.roundOf(items).map(i => i.prompt), two: q.roundOf(items, 2).map(i => i.prompt)}));")
    assert out['all'] == ['nine days overdue', 'due an hour ago', 'new one', 'new two', 'not yet']
    assert out['two'] == ['nine days overdue', 'due an hour ago']          # a capped round keeps the reviews


def seed_flashcards(now):
    deck = practice.save_set(COURSE, 'section:s-1-1', 'flashcards', now=now - timedelta(days=20))['set']
    ids = [i['card_id'] for i in deck['items']]
    practice.review(ids[0], 'good', now=now - timedelta(days=1, hours=1))   # due again an hour ago
    practice.review(ids[1], 'good', now=now - timedelta(hours=1))           # due tomorrow
    return ids


def test_k5_the_flashcards_card_counts_due_reviews_apart_from_new_cards(open_pack, data):
    ids = seed_flashcards(datetime.now(timezone.utc))
    new = len(ids) - 2
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    line = page.locator('[data-part="cards-card"] p.lh-small').first
    line.wait_for(timeout=15000)
    text = line.inner_text()
    assert text.startswith('1 card is due for review today'), text
    assert f'{new} new' in text, text
    assert not h.app_errors()


def test_k5_the_flashcards_dialog_counts_due_reviews_apart_from_new_cards(open_pack, data):
    ids = seed_flashcards(datetime.now(timezone.utc))
    new = len(ids) - 2
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    row = page.locator('#practice-root [data-part="sets"] > li').first
    row.wait_for(timeout=15000)
    row.get_by_role('button').first.click()
    dlg = page.locator('dialog.lh-cards-dialog[open]')
    dlg.wait_for()
    desc = page.locator(f"#{dlg.get_attribute('aria-describedby')}").inner_text()
    assert f'{len(ids)} cards, 1 due today, {new} new' in desc, desc
    assert not h.app_errors()


# ------------------------------------------------------------------ Home weak spots (B1 x A2)

def test_k5_home_weak_spots_leave_out_on_track_topics_with_nothing_to_act_on(run_node):
    none = {'overdue_reviews': [], 'misconceptions': [], 'due_cards': [], 'repeat_misses': []}   # the engine sends lists
    raw = {'courses': [{'course_id': 'math-analysis', 'topics': [
        {'topic_id': 'section-1.1', 'title': 'Stale but fine', 'label': 'on track', 'ranked': False, 'score': 0.19,
         'terms': {'staleness': {'value': 1.0}}, 'signals': none},
        {'topic_id': 'section-1.2', 'title': 'Weak one', 'label': 'weak', 'ranked': True, 'score': 0.6,
         'terms': {'miss_rate': {'value': 1.0}}, 'signals': none},
        {'topic_id': 'section-1.3', 'title': 'Review overdue', 'label': 'on track', 'ranked': False, 'score': 0.19,
         'terms': {'overdue': {'value': 1.0}},
         'signals': {**none, 'overdue_reviews': [{'id': 'review-1', 'due_at': '2026-10-03T08:00:00Z', 'reason': 'scheduled'}]}},
        {'topic_id': 'section-2.1', 'title': 'Cards due', 'label': 'on track', 'ranked': False, 'score': 0.08,
         'terms': {'low_confidence': {'value': 0.5}}, 'signals': {**none, 'due_cards': ['c-' + '1' * 20, 'c-' + '2' * 20]}},
        {'topic_id': 'section-2.2', 'title': 'Too little', 'label': 'insufficient evidence', 'ranked': False, 'score': 0.4, 'terms': {}}]}]}
    out = run_node(f"import * as home from {json.dumps(url('views/home.mjs'))};\nimport * as a from {json.dumps(url('api.mjs'))};\n"
                   f"const r = a.normalizeWeakAreas(home.weakRows({json.dumps(raw)}, 'math-analysis'));\n"
                   "console.log(JSON.stringify({titles: r.weak.map(w => w.title), why: r.weak.map(w => w.why), insufficient: r.insufficient}));")
    assert out['titles'] == ['Weak one', 'Review overdue', 'Cards due'], out
    assert out['insufficient'] == 1
    assert '2 flashcards are due' in out['why'][2], out


# ------------------------------------------------------------------ which deck a review belongs to (C2 x B1)

def test_k5_a_quiz_answer_is_filed_under_the_quiz_even_when_the_flashcards_came_first(open_pack, data):
    now = datetime.now(timezone.utc)
    # The learner opened the section's flashcards first: that deck holds the same recall items as the quiz.
    cards = practice.save_set(COURSE, 'section:s-1-1', 'flashcards', now=now - timedelta(days=1))['set']
    flash_ids = {i['card_id'] for i in cards['items']}
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    page.locator('#practice-root [data-part="quiz-scopes"] button[data-scope="course"]').click()
    dlg = page.locator('dialog.lh-quiz-dialog[open]')
    dlg.wait_for(timeout=15000)
    if dlg.locator('textarea').count():
        dlg.locator('textarea').fill('The terms go to zero.')
        dlg.get_by_role('button', name='Show the answer').click()
        dlg.locator('[data-part="self-grade"] button', has_text='Not yet').click()
    else:
        dlg.locator('.lh-opt').first.click()
        dlg.get_by_role('button', name='Check answer').click()
    page.wait_for_function("() => window.__h4.calls.some(c => /\\/practice\\/cards\\/[^/]+\\/review$/.test(c.path))", timeout=10000)
    page.wait_for_timeout(300)
    review = [c for c in page.evaluate('window.__h4.calls') if c['path'].endswith('/review')][0]
    assert review['path'].split('/')[-2] in flash_ids, 'the answered question must also be in the flashcards deck'
    quiz_ids = {s['set_id'] for s in practice.list_sets(COURSE)['sets'] if s['kind'] == 'quiz'}
    assert review['body'].get('set_id') in quiz_ids, review
    events = [e for e in practice.card_events(COURSE)]
    assert [e['kind'] for e in events] == ['quiz'], events
    assert not h.app_errors()


# ------------------------------------------------------------------ chat send outcome (H1 x H2)

SEND_SIM = r"""
const api = {
  get: async () => ({messages: [{role: 'user', content: 'Q1', seq: 1}, {role: 'assistant', content: 'A1', seq: 2}], running: false}),
  post: async (path, body) => {
    if (path.endsWith('/tutor/x/resume')) return {slot_key: 'learning-x-session-1', session_id: 'session-1'};
    if (path.endsWith('/tutor/x/send')) { const e = new Error('HTTP ' + STATUS); e.status = STATUS; throw e; }
    return {session_id: 'session-1'};
  },
  course: async () => ({}),
};
const win = {setTimeout: (f, ms) => setTimeout(f, ms), clearTimeout: id => clearTimeout(id)};
const s = m.createChatSession({api, courseId: 'x', win});
s.setActive(true); await new Promise(r => setTimeout(r, 80));
const before = s.canSend();
const result = await s.send('Please write a narration script.');
console.log(JSON.stringify({before, result, draft: s.state().draft}));
s.dispose?.(); setTimeout(() => process.exit(0), 10);
"""


@pytest.mark.parametrize('status', [409, 503])
def test_k5_a_refused_tutor_send_reports_false(run_node, status):
    out = run_node(f"import * as m from {json.dumps(url('chat.mjs'))};\nconst STATUS = {status};\n" + SEND_SIM)
    assert out['before'] is True
    assert out['result'] is False, out                      # Create then fills the box instead of claiming "writing"
    assert out['draft'] == 'Please write a narration script.'
