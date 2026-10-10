"""R17 K11 (gap G6) in Chromium: exam-sheet step practice, a faded worked example.

The REAL Practice view (ui/app/views/practice.mjs) and its step dialog (ui/app/quiz.mjs openSteps) run
against the REAL backend dispatch (server.dispatch -> tutor_routes -> practice.start_steps /
answer_step -> explainer.section_steps) through the H4 harness bridge (tests/ui/harness/h4-pack.html):
no server, no network. The worked example is the bundled math-analysis package's own (read only).

Each pass shows the first steps and asks for the rest, one written step at a time, counted from the
end: pass 1 asks the last step; a pass with every step right asks one more next time; a miss gives
one back.
"""
import json
import pathlib

from test_h4_pack_ui import COURSE, backend, data, open_pack  # noqa: F401  (fixtures)
import practice  # noqa: E402  (test_h4_pack_ui put backend/ on sys.path)

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui' / 'app'
SECTION_ID = 's-1-2'
DIALOG = 'dialog.lh-steps-dialog[open]'
ANSWER = r"/\/practice\/steps\/[^/]+\/answer$/"


def expected_example():
    """The worked example of guide section 1.2 the practice walks, read straight from study_package.json:
    the one with the most steps (the earliest on a tie). Returns (its JSON pointer, its step count)."""
    path = practice.package_path(COURSE, practice.protocol_root())
    contract = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    for ui, unit in enumerate(contract['units']):
        for si, section in enumerate(unit['sections']):
            if str(section.get('number')) == '1.2':
                rows = [(len(e.get('steps') or []), -i, i) for i, e in enumerate(section['worked_examples'])]
                _n, _o, best = max(rows)
                return f'/units/{ui}/sections/{si}/worked_examples/{best}', len(section['worked_examples'][best]['steps'])
    raise AssertionError('section 1.2 is missing from the package')


def answers_posted(page):
    return page.evaluate(f"() => window.__h4.calls.filter(c => {ANSWER}.test(c.path)).length")


def wait_answers(page, n):
    page.wait_for_function(f"() => window.__h4.calls.filter(c => {ANSWER}.test(c.path)).length >= {n}", timeout=10000)


def states(dlg):
    """[[step number, state]] of every step row: given | asked | waiting | done."""
    return dlg.evaluate("d => Array.from(d.querySelectorAll('[data-part=\"steps\"] > li')).map(li => [Number(li.dataset.step), li.dataset.state])")


def open_steps(page):
    root = page.locator('#practice-root')
    root.locator('select[data-part="steps-section"]').select_option(SECTION_ID)
    root.get_by_role('button', name='Practise step by step', exact=True).click()
    dlg = page.locator(DIALOG)
    dlg.wait_for(timeout=10000)
    return dlg


def write_and_grade(page, dlg, n, grade):
    """Write step n, show the model step, grade it; wait for the answer to be saved."""
    before = answers_posted(page)
    row = dlg.locator(f'[data-part="steps"] > li[data-step="{n}"]')
    assert row.get_attribute('data-state') == 'asked'
    assert row.locator('[data-part="step-model"]').count() == 0            # hidden until it is written
    row.locator('textarea[data-part="step-line"]').fill(f'My line for step {n}.')
    dlg.get_by_role('button', name='Show the step').click()
    assert row.locator('[data-part="step-model"]').count() == 1
    row.locator('[data-part="self-grade"] button', has_text=grade).click()
    wait_answers(page, before + 1)


def test_g6_a_faded_example_hides_one_more_step_each_pass(open_pack, data):
    pointer, n = expected_example()
    assert n >= 3, n                                                         # 4 in the bundled package today
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    page.locator('#practice-root [data-part="steps-card"] select[data-part="steps-section"]').wait_for(timeout=15000)

    # Pass 1: steps 1..n-1 are shown, the learner writes step n.
    dlg = open_steps(page)
    assert states(dlg) == [[k, 'given'] for k in range(1, n)] + [[n, 'asked']]
    assert page.locator(f"#{dlg.get_attribute('aria-describedby')}").inner_text().endswith(f'you write the last step of {n}')
    write_and_grade(page, dlg, n, 'I knew it')
    dlg.get_by_role('button', name='See how it went').click()
    assert 'Next time you write the last 2 steps' in dlg.locator('[data-part="steps-result"]').inner_text()
    dlg.get_by_role('button', name='Practise again').click()

    # Pass 2, after Good: steps 1..n-2 are shown, the learner writes n-1 and then n, one at a time.
    page.wait_for_function(f"() => document.querySelector('{DIALOG} [data-part=\"steps\"] > li[data-step=\"{n - 1}\"]')?.dataset.state === 'asked'",
                           timeout=10000)
    dlg = page.locator(DIALOG)
    assert states(dlg) == [[k, 'given'] for k in range(1, n - 1)] + [[n - 1, 'asked'], [n, 'waiting']]
    write_and_grade(page, dlg, n - 1, 'Not yet')                                 # a miss
    dlg.get_by_role('button', name='Next step').click()
    assert states(dlg)[-2:] == [[n - 1, 'done'], [n, 'asked']]
    write_and_grade(page, dlg, n, 'I knew it')
    dlg.get_by_role('button', name='See how it went').click()
    result = dlg.locator('[data-part="steps-result"]').inner_text()
    assert 'Next time you write the last step.' in result, result
    dlg.get_by_role('button', name='Practise again').click()

    # Pass 3, after the miss: back to asking for one step.
    page.wait_for_function(f"() => document.querySelectorAll('{DIALOG} [data-part=\"steps\"] > li[data-state=\"given\"]').length === {n - 1}",
                           timeout=10000)
    dlg = page.locator(DIALOG)
    assert states(dlg) == [[k, 'given'] for k in range(1, n)] + [[n, 'asked']]
    dlg.get_by_role('button', name='Close').click()

    # Graded per step: each answer is one review of that step's card, filed under the steps set (B8 rule).
    events = practice.card_events(COURSE)
    assert [(e['kind'], e['grade']) for e in events] == [('steps', 4), ('steps', 1), ('steps', 4)]
    assert [e['item_id'] for e in events] == [f'{pointer}/steps/{n - 1}', f'{pointer}/steps/{n - 2}', f'{pointer}/steps/{n - 1}']
    steps_sets = [s for s in practice.list_sets(COURSE)['sets'] if s['scope'] == 'steps']
    assert len(steps_sets) == 1 and {e['set_id'] for e in events} == {steps_sets[0]['set_id']}
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()


def test_g6_the_steps_card_needs_a_section_with_a_worked_example(open_pack, data, monkeypatch):
    import explainer
    monkeypatch.setattr(explainer, 'section_steps', lambda *a, **k: None)
    h = open_pack()
    page = h.page
    page.evaluate('window.__h4.mountPractice()')
    page.locator('#practice-root select[data-part="steps-section"]').wait_for(timeout=15000)
    page.locator('#practice-root').get_by_role('button', name='Practise step by step', exact=True).click()
    page.wait_for_function("() => /no worked example/.test(document.querySelector('#practice-root .lh-toast')?.textContent || '')", timeout=8000)
    assert page.locator(DIALOG).count() == 0
    assert not h.app_errors(), h.errors


def test_g6_a_step_that_ends_on_a_number_is_checked_with_the_g7_parser(run_node):
    steps = [{'work': r'\frac1{1-1/4}=\frac43', 'format': 'math'},
             {'work': r'\lim_{n\to\infty}\frac1n=0', 'format': 'math'},
             {'work': r'S=\frac3{1-(-1/2)}=2', 'format': 'math'},
             {'work': r"f(-1)=7,\quad f(2)=-20", 'format': 'math'},         # two results: written out, self-graded
             {'work': r'x=-1,\ 2', 'format': 'math'},
             {'work': r'\lim_{b\to\infty}\ln b=\infty', 'format': 'math'},
             {'work': 'Therefore the harmonic series diverges.', 'format': 'text'}]
    out = run_node(f"import * as q from {json.dumps((UI / 'quiz.mjs').resolve().as_uri())};\n"
                   f"const steps = {json.dumps(steps)};\n"
                   "const v = n => (n ? Number(n.value.toPrecision(6)) : null);\n"
                   "console.log(JSON.stringify({values: steps.map(s => v(q.stepNumber(s))),\n"
                   "  match: [q.numbersMatch(q.stepNumber(steps[0]), q.parseNumber('1.33')), q.numbersMatch(q.stepNumber(steps[0]), q.parseNumber('1.3'))]}));")
    assert out == {'values': [1.33333, 0, 2, None, None, None, None], 'match': [True, False]}, out
