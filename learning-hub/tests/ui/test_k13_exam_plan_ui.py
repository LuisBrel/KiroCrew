"""R17 K13 G8 in Chromium: setting the exam date on Progress, Home's "Today's plan", the overload warning.

The page is the shell harness (tests/ui/harness/index.html) with the shell and practice fixtures. The plan
routes go through the exam-plan fixture to window.lhBackend, the H4 bridge: the REAL backend dispatch
(server.dispatch -> tutor_routes -> plan/practice) on a temp app data root, in this test process. No server,
no network.
"""
import json
from datetime import date, datetime, timedelta, timezone

from test_h4_pack_ui import backend, data  # noqa: F401  (fixture; puts backend/ on sys.path)
import plan  # noqa: E402
import practice  # noqa: E402
import study_timer  # noqa: E402

COURSE = 'math-analysis'
FIXTURES = {'fixtures': ['shell', 'practice', 'exam-plan']}
PROGRESS = '#/math-analysis/unit-1/sec-1-3/progress'


def boot(harness, hash_):
    h = harness()
    h.page.expose_function('lhBackend', backend)
    return h, h.open(FIXTURES, hash_)


def assert_clean(h):
    assert h.non_file_requests() == []
    assert h.app_errors() == [], h.errors


def overdue_card():
    """One section-1.1 answer ten days ago: due nine days ago, so it is today's overdue load."""
    quiz = practice.save_set(COURSE, 'section:s-1-1', 'quiz', now=datetime.now(timezone.utc) - timedelta(days=10))['set']
    practice.review(quiz['items'][0]['card_id'], 4, set_id=quiz['set_id'], now=datetime.now(timezone.utc) - timedelta(days=10))


def test_g8_progress_sets_the_exam_date_and_home_shows_todays_plan(harness, data):
    overdue_card()
    h, page = boot(harness, PROGRESS)
    card = page.locator('[data-part="exam-plan"]')
    page.wait_for_selector('[data-part="exam-plan"][data-state="no-exam-date"]', timeout=15000)
    box = card.locator('input[type="date"]')
    save = card.get_by_role('button', name='Save exam date')
    assert box.get_attribute('min') == date.today().isoformat()
    assert save.is_disabled()
    # A past date is refused in place: the message shows and Save stays off.
    box.fill((date.today() - timedelta(days=1)).isoformat())
    assert card.locator('[data-part="exam-date-error"]').inner_text() == 'Choose today or a later day.'
    assert save.is_disabled() and box.get_attribute('aria-invalid') == 'true'
    exam = (date.today() + timedelta(days=12)).isoformat()
    box.fill(exam)
    assert not card.locator('[data-part="exam-date-error"]').is_visible() and not save.is_disabled()
    save.click()
    page.wait_for_selector('[data-part="exam-plan"][data-state="ready"]', timeout=15000)
    assert plan.exam_date(COURSE) == exam
    assert card.locator('[data-part="plan-table"]').first.locator('tbody tr').count() == 13       # today .. exam day
    line = card.locator('[data-part="plan-line"]').inner_text()
    assert line.startswith('12 days to go') and 'units left' in line, line
    assert '1 overdue' in card.locator('[data-part="plan-overdue"]').inner_text()
    rows = card.locator('[data-part="plan-table"]').first.locator('tbody tr')
    assert rows.nth(12).locator('td').first.inner_text() == 'Exam day: review only'
    assert rows.nth(11).locator('td').first.inner_text() == 'Review only'
    # Home: today's slice of the plan.
    page.evaluate("location.hash = '#/math-analysis'")
    home = page.locator('[data-part="plan"]')
    home.wait_for(state='visible', timeout=15000)
    assert home.locator('h2').inner_text() == "Today's plan"
    assert home.locator('[data-part="plan-summary"]').inner_text().startswith('12 days to your exam on ')
    assert home.locator('[data-part="plan-new-unit"]').count() == 1
    assert home.locator('[data-part="plan-new-unit"] strong').inner_text().startswith('Unit 1 · ')
    assert home.get_by_role('button', name='Start ').count() == 1
    reviews = home.locator('[data-part="plan-reviews"]').inner_text()
    assert 'of them overdue' in reviews and '1 overdue' in reviews, reviews
    assert_clean(h)


def test_g8_home_warns_when_the_plan_overloads_a_day(harness, data):
    study_timer.write_prefs(payload={'weekly_goal_minutes': 210})                     # 30 minutes a day
    plan.set_exam_date(COURSE, (date.today() + timedelta(days=4)).isoformat())
    h, page = boot(harness, '#/math-analysis')
    home = page.locator('[data-part="plan"]')
    home.wait_for(state='visible', timeout=15000)
    note = home.locator('[data-part="plan-overload"]')
    assert note.count() == 1
    text = note.inner_text()
    assert text.startswith('Too much on ') and 'against your 30 min a day' in text, text
    assert 'more than one' in text                                                      # 5 units, 3 learning days
    assert home.locator('[data-part="plan-minutes"]').inner_text().endswith('Over your daily time')
    # Home mounts first here: the plan list still gets the C2 sheet (no stray bullets).
    assert page.evaluate("getComputedStyle(document.querySelector('[data-part=\"plan-today\"]')).listStyleType") == 'none'
    assert_clean(h)


def test_g8_an_older_plan_reply_never_undoes_a_clear(harness, data):
    # Found by the K13 Chrome run: a refresh GET that answers after "Clear the date" put the old plan back.
    plan.set_exam_date(COURSE, (date.today() + timedelta(days=9)).isoformat())
    h, page = boot(harness, PROGRESS)
    page.wait_for_selector('[data-part="exam-plan"][data-state="ready"]', timeout=15000)
    page.evaluate('window.__planHoldGetMs = 1500')
    page.evaluate("location.hash = '#/math-analysis'")                     # leaving and coming back re-reads the plan
    page.wait_for_selector('#lh-panel-home', state='visible')
    page.evaluate(f"location.hash = '{PROGRESS}'")
    page.wait_for_selector('[data-part="exam-plan"][data-state="ready"]', state='visible')
    page.locator('[data-part="exam-plan"]').get_by_role('button', name='Clear the date').click()
    page.wait_for_timeout(2500)                                             # the held GET has answered by now
    assert plan.exam_date(COURSE) is None
    assert page.locator('[data-part="exam-plan"]').get_attribute('data-state') == 'no-exam-date'
    assert_clean(h)


def test_g8_home_stays_calm_when_the_plan_route_is_not_served(harness):
    h = harness()                                     # no lhBackend: the fixture answers 404, like an older server
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]', timeout=10000)
    page.wait_for_selector('[data-part="plan"][data-state="unavailable"]', state='attached', timeout=10000)
    assert page.locator('[data-part="plan"]').is_hidden()
    assert_clean(h)
