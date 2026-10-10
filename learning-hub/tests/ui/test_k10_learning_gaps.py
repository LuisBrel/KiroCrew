"""R17 K10 in Chromium: typed numeric answers (G7) and the Mixed practice button (G3).

Both drive the REAL Practice view (ui/app/views/practice.mjs) against the REAL backend dispatch through
the H4 harness bridge (tests/ui/harness/h4-pack.html): no server, no network.

* G7: an open question whose model answer is a number gets an answer field; the typed value is checked
  with the model answer's rounding tolerance (1/3 matches 0.333, 0.4 does not) and the matching grade
  is pre-selected. A text answer keeps the self-grade it had.
* G3: "Mixed practice" opens a quiz dialog titled "Mixed practice", interleaved across topics, and
  every answer is filed under that mixed set.
"""
import json
import pathlib
from datetime import datetime, timedelta, timezone

from test_h4_pack_ui import COURSE, backend, data, open_pack  # noqa: F401  (fixtures)
import practice  # noqa: E402  (test_h4_pack_ui put backend/ on sys.path)

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui' / 'app'
REVIEW = r"/\/practice\/cards\/[^/]+\/review$/"

NUMERIC_QUIZ = [
    {'prompt': 'Write 1/3 as a decimal, to three places.', 'answer': '0.333'},
    {'prompt': 'Add 1/4 and 1/12. Give the result to three decimal places.',
     'answer': r'$\tfrac{1}{4}+\tfrac{1}{12}=\tfrac{1}{3}\approx0.333$'},
    {'prompt': 'When does an infinite series converge?', 'answer': 'When its sequence of partial sums converges.'},
]


def url(rel):
    return (UI / rel).resolve().as_uri()


def reviews_posted(page):
    return page.evaluate(f"() => window.__h4.calls.filter(c => {REVIEW}.test(c.path)).length")


def wait_reviews(page, n):
    page.wait_for_function(f"() => window.__h4.calls.filter(c => {REVIEW}.test(c.path)).length >= {n}", timeout=10000)


def test_g7_number_parser_reads_model_answers_and_learner_input(run_node):
    cases = {'parse': ['1/3', '0,333', ' -2.5 ', '33.3%', r'\tfrac{1}{3}', '1e-3', '2+2', '1/0', 'about a third', ''],
             'model': ['0.333', r'$\binom{9}{3}=84$.', '$5!=120$', r'$10^{4}=10{,}000$', r'$\dfrac{0.0098}{0.2078}\approx4.72\%$.',
                       "$y=K$, because then $y'=0$.", 'Because x = 3', 'r=2', 'When its partial sums converge.'],
             'match': [['0.333', '1/3'], ['0.333', '0.4'], ['0.333', '0'], ['4/3', '1.33'], ['4/3', '1.3'], ['120', '121'],
                       ['120', '120.0'], [r'$\tfrac{2}{6}=\tfrac{1}{3}$', '2/6'], [r'$\dfrac{0.0098}{0.2078}\approx4.72\%$', '4.72%']]}
    out = run_node(f"import * as q from {json.dumps(url('quiz.mjs'))};\nconst c = {json.dumps(cases)};\n"
                   "const v = n => (n ? Number(n.value.toPrecision(6)) : null);\n"
                   "console.log(JSON.stringify({parse: c.parse.map(s => v(q.parseNumber(s))), model: c.model.map(s => v(q.modelNumber(s))),\n"
                   "  match: c.match.map(([m, t]) => q.numbersMatch(q.modelNumber(m), q.parseNumber(t)))}));")
    assert out['parse'] == [0.333333, 0.333, -2.5, 0.333, 0.333333, 0.001, None, None, None, None], out
    assert out['model'] == [0.333, 84, 120, 10000, 0.0472, None, None, 2, None], out
    assert out['match'] == [True, False, False, True, False, False, True, True, True], out


def start_saved_quiz(open_pack, items):
    practice.save_set(COURSE, 'section:s-1-1', 'quiz', items=items, source='tutor')
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    row = page.locator('#practice-root [data-part="sets"] > li').first
    row.wait_for(timeout=15000)
    row.get_by_role('button').first.click()
    dlg = page.locator('dialog.lh-quiz-dialog[open]')
    dlg.wait_for()
    return h, page, dlg


def suggested(dlg):
    return dlg.locator('[data-part="self-grade"] button[aria-pressed="true"]')


def test_g7_a_numeric_answer_is_checked_with_tolerance(open_pack, data):
    h, page, dlg = start_saved_quiz(open_pack, NUMERIC_QUIZ)
    feedback = dlg.locator('[data-part="quiz-feedback"]')
    # 1. A numeric model answer gets an answer field (no free-text box); 1/3 matches 0.333.
    box = dlg.locator('input[data-part="number-answer"]')
    assert box.count() == 1 and dlg.locator('textarea').count() == 0
    box.fill('1/3')
    dlg.get_by_role('button', name='Check answer').click()
    assert 'ok' in feedback.get_attribute('class').split() and feedback.inner_text().startswith('Correct'), feedback.inner_text()
    assert suggested(dlg).count() == 1 and suggested(dlg).inner_text() == 'I knew it'
    assert page.evaluate('document.activeElement.getAttribute("aria-pressed")') == 'true'      # Enter confirms it
    suggested(dlg).click()
    wait_reviews(page, 1)
    dlg.get_by_role('button', name='Next question').click()
    # 2. A worked chain ending in "≈ 0.333": 0.4 is outside the rounding tolerance; Enter checks.
    box = dlg.locator('input[data-part="number-answer"]')
    box.fill('0.4')
    box.press('Enter')
    assert 'no' in feedback.get_attribute('class').split(), feedback.inner_text()
    assert suggested(dlg).count() == 1 and suggested(dlg).inner_text() == 'Not yet'
    assert dlg.locator('[data-part="answer"]').count() == 1                                      # the model answer is shown
    suggested(dlg).click()
    wait_reviews(page, 2)
    dlg.get_by_role('button', name='Next question').click()
    # 3. A text answer keeps self-grading: the free-text box, no answer field, nothing pre-selected.
    assert dlg.locator('textarea').count() == 1 and dlg.locator('input[data-part="number-answer"]').count() == 0
    dlg.locator('textarea').fill('When the partial sums converge.')
    dlg.get_by_role('button', name='Show the answer').click()
    assert suggested(dlg).count() == 0
    dlg.locator('[data-part="self-grade"] button', has_text='Partly').click()
    wait_reviews(page, 3)
    page.wait_for_timeout(200)
    assert [e['grade'] for e in practice.card_events(COURSE)] == [4, 1, 2]
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()


def test_g7_a_number_field_that_gets_words_falls_back_to_self_grading(open_pack, data):
    h, page, dlg = start_saved_quiz(open_pack, NUMERIC_QUIZ[:1])
    dlg.locator('input[data-part="number-answer"]').fill('about a third')
    dlg.get_by_role('button', name='Check answer').click()
    assert dlg.locator('[data-part="answer"]').count() == 1 and suggested(dlg).count() == 0
    dlg.locator('[data-part="self-grade"] button', has_text='Partly').click()
    wait_reviews(page, 1)
    assert not h.app_errors(), h.errors


def test_g3_mixed_practice_opens_an_interleaved_quiz_titled_mixed_practice(open_pack, data):
    now = datetime.now(timezone.utc)
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    start = page.locator('#practice-root').get_by_role('button', name='Mixed practice', exact=True)
    start.wait_for(timeout=15000)
    # The harness hub holds one attempt on section 1.1 only: one topic practised, so no round yet.
    start.click()
    page.wait_for_function("() => /two topics/.test(document.querySelector('#practice-root .lh-toast')?.textContent || '')", timeout=8000)
    assert page.locator('dialog.lh-quiz-dialog[open]').count() == 0
    # Blocked practice in three sections; section 1.2 is missed.
    for scope, grade in (('section:s-1-1', 4), ('section:s-1-2', 1), ('section:s-1-3', 4)):
        quiz = practice.save_set(COURSE, scope, 'quiz', now=now - timedelta(days=3))['set']
        practice.review(quiz['items'][0]['card_id'], grade, set_id=quiz['set_id'], now=now - timedelta(days=2))
    start.click()
    dlg = page.locator('dialog.lh-quiz-dialog[open]')
    dlg.wait_for(timeout=10000)
    assert page.locator(f"#{dlg.get_attribute('aria-labelledby')}").inner_text() == 'Mixed practice'
    mixes = [s for s in practice.list_sets(COURSE)['sets'] if s['scope'] == 'mix']
    assert len(mixes) == 1
    topics = [i['topic_id'] for i in mixes[0]['items']]
    assert len(set(topics)) >= 3 and all(a != b for a, b in zip(topics, topics[1:])), topics
    # Answer the first question; the topic is named only after answering (the learner identifies it first).
    assert dlg.locator('[data-part="quiz-topic"]').count() == 0
    if dlg.locator('textarea').count():
        dlg.locator('textarea').fill('My answer.')
        dlg.get_by_role('button', name='Show the answer').click()
        dlg.locator('[data-part="self-grade"] button', has_text='Not yet').click()
    else:
        dlg.locator('.lh-opt').first.click()
        dlg.get_by_role('button', name='Check answer').click()
    assert dlg.locator('[data-part="quiz-topic"]').count() == 1
    wait_reviews(page, 1)
    page.wait_for_timeout(300)
    review = [c for c in page.evaluate('window.__h4.calls') if c['path'].endswith('/review')][-1]
    assert review['body'].get('set_id') == mixes[0]['set_id'], review
    last = practice.card_events(COURSE)[-1]
    assert (last['set_id'], last['scope'], last['topic_id']) == (mixes[0]['set_id'], 'mix', topics[0])
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()
