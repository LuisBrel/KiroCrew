"""Degree dashboard: opening position, pace, passed/pending truth and honest failures."""

import json
import pathlib

FIXTURES = {'fixtures': ['shell', 'degree']}
ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_degree_projection_is_derived_only_from_explicit_passed_modules(run_node):
    degree_url = (ROOT / 'ui/app/views/degree.mjs').as_uri()
    fixture_url = (ROOT / 'tests/ui/harness/fixtures/degree.mjs').as_uri()
    out = run_node(f"""
import * as degree from {json.dumps(degree_url)};
import {{DEGREE, STUDY}} from {json.dumps(fixture_url)};
const pulse = degree.degreePulse(DEGREE);
const intro = DEGREE.modules.passed.find(m => m.code === 'DLBCSIAW');
console.log(JSON.stringify({{
  pulse,
  prestart: degree.prestart(intro, DEGREE.program),
  current: degree.prestart(DEGREE.modules.passed.find(m => m.code === 'DLBDSEAIS1'), DEGREE.program),
  formatted: [degree.pct(pulse.creditRatio), degree.rate(pulse.requiredMonth)],
  rates: degree.learningRatePeriods(DEGREE, STUDY),
  missingRates: degree.learningRatePeriods(DEGREE, null),
  requiredTimes: degree.learningRatePeriods(DEGREE, STUDY).map(degree.requiredStudyText),
  missingRequired: degree.requiredStudyText({{}}),
  recorded: [
    degree.minutesText(0),
    degree.recordedStudyDetail(0, 0),
    degree.recordedStudyDetail(240, 4),
    degree.recordedStudyDetail(null, null)
  ],
  delay: degree.noPlanDelay(DEGREE.scenarios.no_planned_change),
  groups: degree.catalogueGroups(DEGREE),
  refresh: [degree.shouldRefresh('home', 'degree'), degree.shouldRefresh('degree', 'home'), degree.shouldRefresh('degree', 'degree')]
}}));
""")
    assert out['pulse']['status']['key'] == 'behind'
    assert out['pulse']['passed'] == 25 and out['pulse']['remaining'] == 155
    assert out['pulse']['creditRatio'] == 0.138889 and out['pulse']['elapsedRatio'] == 0.501953
    assert out['pulse']['observedMonth'] == 1.459144 and out['pulse']['requiredMonth'] == 9.117647
    assert out['prestart'] is True and out['current'] is False
    assert out['formatted'] == ['13.9%', '9.12']
    assert [(row['studyMinutes'], row['studyDays']) for row in out['rates']] == [
        (45, 1), (240, 4), (900, 18), (3000, 120)]
    assert [row['observed'] for row in out['rates']] == [
        0.048638, 0.340467, 1.459144, 17.752918]
    assert [row['required'] for row in out['rates']] == [
        0.303922, 2.127451, 9.117647, 110.931373]
    assert all(row['studyMinutes'] is None for row in out['missingRates'])
    assert out['requiredTimes'] == [
        '7 h 36 min–9 h 7 min',
        '53 h 11 min–63 h 49 min',
        '227 h 56 min–273 h 32 min',
        '2,773 h 17 min–3,327 h 56 min',
    ]
    assert out['missingRequired'] == 'Unavailable'
    assert out['recorded'] == [
        '0 min', 'no focus time recorded',
        '4 study days · avg 1 h per study day', 'time unavailable']
    assert out['delay'] == '2,676 days later · about 7.3 years'
    assert out['groups']['5'] == 13 and out['groups']['6'] == 21
    assert out['refresh'] == [False, True, False]


def test_home_shows_the_immediate_degree_position(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    card = page.locator('[data-part="career-status"][data-state="behind"]')
    card.wait_for(timeout=15000)
    text = card.inner_text()
    assert 'Behind pace' in text
    assert '25 of 180 credits' in text and '13.9%' in text
    assert '50.2%' in text and '155 credits remain' in text
    assert '2.13 credits/week' in text and '9.12 per 30 days' in text
    drift = card.locator('[data-part="career-drift"]').inner_text()
    assert '2028' in drift and '2035' in drift and 'old pace projects' in drift
    drift_node = card.locator('[data-part="career-drift"]')
    assert drift_node.get_attribute('data-scheduled') == '2028-03-17'
    assert drift_node.get_attribute('data-no-plan') == '2035-07-15'
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_degree_tab_separates_time_credit_rate_modules_and_projection(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    panel = page.locator('#lh-panel-degree[data-state="ready"]')
    panel.wait_for(timeout=15000)
    page.locator('[data-part="degree-hero"][data-state="behind"]').wait_for()
    hero = panel.locator('[data-part="degree-hero"]')
    assert 'credits completed' in hero.locator('[data-part="credit-pct"]').inner_text().lower()
    assert '13.9%' in hero.locator('[data-part="credit-pct"]').inner_text()
    assert 'calendar elapsed' in hero.locator('[data-part="time-pct"]').inner_text().lower()
    assert '50.2%' in hero.locator('[data-part="time-pct"]').inner_text()
    assert '1.459' in panel.locator('[data-part="rate-table"]').inner_text()
    assert '9.118' in panel.locator('[data-part="rate-table"]').inner_text()
    rate_table = panel.locator('[data-part="rate-table"]')
    assert rate_table.get_attribute('data-state') == 'ready'
    assert 'Recorded focus time' in rate_table.inner_text()
    assert 'Required study time' in rate_table.inner_text()
    assert 'Observed credit pace' in rate_table.inner_text()
    assert 'Required credit pace' in rate_table.inner_text()
    assert '7 h 36 min–9 h 7 min' in rate_table.inner_text()
    assert '53 h 11 min–63 h 49 min' in rate_table.inner_text()
    assert '227 h 56 min–273 h 32 min' in rate_table.inner_text()
    assert '2,773 h 17 min–3,327 h 56 min' in rate_table.inner_text()
    assert '45 min' in rate_table.inner_text()
    assert '4 h' in rate_table.inner_text()
    assert '15 h' in rate_table.inner_text()
    assert '50 h' in rate_table.inner_text()
    assert '120 study days' in rate_table.inner_text()
    assert 'one 5-credit module every 16.5 days' in hero.inner_text()
    assert '6.25×' in hero.inner_text()
    scenarios = panel.locator('[data-part="plan-scenarios"]').inner_text()
    assert '2028' in scenarios and '2035' in scenarios
    assert panel.locator('[data-part="scheduled-outcome"] strong').get_attribute('data-date') == '2028-03-17'
    assert panel.locator('[data-part="no-plan-outcome"] strong').get_attribute('data-date') == '2035-07-15'
    assert '2,676 days later' in scenarios and 'old pace is a deterrent, not the plan' in scenarios
    assert 'No further credit: no graduation date can be projected.' in scenarios
    assert '3875 hours' in panel.locator('[data-part="degree-workload"]').inner_text()
    assert '4650 hours' in panel.locator('[data-part="degree-workload"]').inner_text()
    passed = panel.locator('[data-part="passed-modules"]')
    assert passed.locator('li').count() == 5
    intro = passed.locator('li[data-module="DLBCSIAW"]')
    assert intro.locator('[data-part="pre-start"]').inner_text() == 'Before programme start'
    assert 'Artificial Intelligence' in passed.inner_text()
    assert 'Cloud Computing' in passed.inner_text()
    assert panel.locator('[data-part="enrolled-modules"] li').count() == 4
    assert panel.locator('[data-part="pending-modules"] li').count() == 15
    assert 'Secure Mathematics: Analysis next' in panel.locator('[data-part="next-actions"]').inner_text()
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_credit_mix_handbook_and_recognition_keep_catalog_truth_separate(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    mix_locator = page.locator('[data-part="credit-mix"]')
    mix_locator.wait_for()
    mix = mix_locator.inner_text()
    assert '25 credits' in mix and '20 credits' in mix and '75 credits' in mix and '60 credits' in mix
    assert 'selection not archived' in mix

    handbook_locator = page.locator('[data-part="handbook-route"]')
    handbook_locator.wait_for()
    handbook = handbook_locator.inner_text()
    assert '24 modules' in handbook and '120 credits' in handbook
    assert '13 entries' in handbook and '21 entries' in handbook
    assert 'does not show which semester-5/6 options were selected' in handbook

    rec_locator = page.locator('[data-part="recognition-equivalents"]')
    rec_locator.wait_for()
    rec = rec_locator.inner_text()
    assert 'DLBIAWITT' in rec and 'DLBCSIAW' in rec
    assert '0 additional credits' in rec
    assert h.app_errors() == []


def test_deferred_modules_have_their_own_degree_group_and_credit(harness):
    h = harness()
    page = h.open({**FIXTURES, 'degreeDeferred': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    page.wait_for_selector('#lh-panel-degree[data-state="ready"]')
    panel = page.locator('#lh-panel-degree')
    current = panel.locator('[data-part="degree-current"]')
    assert current.get_attribute('open') is None
    current.locator('summary').click()
    deferred = current.locator('[data-part="deferred-modules"]')
    deferred.wait_for()
    assert deferred.locator('li[data-module="DLBDSMFLA"]').count() == 1
    assert 'Mathematics: Linear Algebra' in deferred.inner_text()
    assert current.locator('[data-part="pending-modules"] li[data-module="DLBDSMFLA"]').count() == 0
    assert '5 credits' in panel.locator('[data-part="credit-mix"]').inner_text()
    assert 'Deferred' in panel.locator('[data-part="credit-mix"]').inner_text()
    assert h.app_errors() == []


def test_degree_marks_a_submitted_assessment_as_awaiting_correction(harness):
    h = harness()
    page = h.open({**FIXTURES, 'degreeAssessment': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    page.wait_for_selector('#lh-panel-degree[data-state="ready"]')
    panel = page.locator('#lh-panel-degree')
    current = panel.locator('[data-part="degree-current"]')
    current.locator('summary').click()
    row = current.locator('[data-part="enrolled-modules"] li[data-module="DLBCSIDM"]')
    assert 'Awaiting correction' in row.inner_text()
    assert 'submitted 5 Nov 2026, 22:02' in row.inner_text()
    assert 'marks available 11 Jan 2027, 00:00' in row.inner_text()
    actions = panel.locator('[data-part="next-actions"]')
    assert 'submitted and awaiting correction' in actions.inner_text()
    assert 'marks are expected by 2027-01-11' in actions.inner_text()
    assert h.app_errors() == []


def test_degree_failure_is_explicit_and_retryable(harness):
    h = harness()
    page = h.open({**FIXTURES, 'degreeFail': True}, '#/math-analysis')
    home = page.locator('[data-part="career-status"][data-state="unavailable"]')
    home.wait_for()
    assert 'could not load' in home.inner_text()
    home.get_by_role('button', name='Open Degree').click()
    card = page.locator('#lh-panel-degree [data-part="degree"][data-state="error"]')
    card.wait_for()
    assert card.get_attribute('role') == 'alert'
    assert 'Degree position unavailable' in card.inner_text()
    assert card.get_by_role('button', name='Try again').is_enabled()
    assert h.app_errors() == []


def test_accountability_uses_only_measured_time_and_saves_the_daily_minimum(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    card = page.locator('[data-part="accountability"][data-state="ready"]')
    card.wait_for()
    text = card.inner_text()
    assert 'Today: 45 min' in text and '45 min remain' in text
    assert '4 h' in text and '18' in text and '50 h' in text
    assert '6 days' in text and 'current study streak' in text
    page.locator('[data-part="daily-goal"] input').fill('75')
    page.get_by_role('button', name='Save daily minimum').click()
    saved = page.locator('[data-part="daily-goal"] [role="status"]')
    saved.wait_for()
    assert '1 h 15 min' in saved.inner_text()
    assert '30 min remain' in page.locator('[data-part="accountability"]').inner_text()
    assert h.app_errors() == []


def test_an_unset_daily_goal_is_recommended_not_reported_as_completed(harness):
    h = harness()
    page = h.open({**FIXTURES, 'summaryNoGoal': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    card = page.locator('[data-part="daily-goal"]')
    card.wait_for()
    assert 'No daily minimum is set' in card.inner_text()
    assert card.locator('input').get_attribute('placeholder') == '60'
    assert 'no goal set' in page.locator('[data-part="accountability"]').inner_text()


def test_summary_failure_keeps_the_degree_position_and_does_not_show_zero_time(harness):
    h = harness()
    page = h.open({**FIXTURES, 'summaryFail': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    page.locator('[data-part="degree-hero"][data-state="behind"]').wait_for()
    card = page.locator('[data-part="accountability"][data-state="unavailable"]')
    card.wait_for()
    assert 'No zero has been substituted' in card.inner_text()
    rate_table = page.locator('[data-part="rate-table"]')
    assert rate_table.get_attribute('data-state') == 'required-only'
    assert rate_table.locator('[data-part="study-time"] strong').all_inner_texts() == ['—', '—', '—', '—']
    assert rate_table.locator('[data-part="required-study-time"] strong').all_inner_texts()[0] == '7 h 36 min–9 h 7 min'
    assert 'No zero has been substituted' in page.locator('[data-part="rate-time-unavailable"]').inner_text()
    assert 'Today: 0' not in page.locator('#lh-panel-degree').inner_text()
    assert h.app_errors() == []


def test_learning_rate_renders_measured_zero_in_minutes(harness):
    h = harness()
    page = h.open({**FIXTURES, 'summaryZero': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    table = page.locator('[data-part="rate-table"][data-state="ready"]')
    table.wait_for()
    assert table.locator('[data-part="study-time"] strong').all_inner_texts() == ['0 min', '0 min', '0 min', '0 min']
    assert table.inner_text().count('no focus time recorded') == 4
    assert '0.049 credits/day' in table.inner_text()
    assert '0.304 credits/day' in table.inner_text()
    assert h.app_errors() == []


def test_learning_rate_reflows_without_horizontal_overflow_on_a_phone(harness):
    h = harness(viewport=(390, 844))
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    table = page.locator('[data-part="rate-table"][data-state="ready"]')
    table.wait_for()
    assert table.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    assert table.locator('tr[data-period="year"] td[data-label="Required credit pace"]').inner_text().endswith(
        '110.931 credits/year')
    assert table.locator('tr[data-period="year"] td[data-label="Required study time"]').inner_text().startswith(
        'Required study time')
    assert h.app_errors() == []


def test_degree_semester_table_scrolls_inside_its_details_on_a_phone(harness):
    h = harness(viewport=(390, 844))
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    details = page.locator('[data-part="degree-details"]')
    details.wait_for()
    details.locator('summary').click()
    table = details.locator('[data-part="semesters"]')
    table.wait_for()
    assert table.evaluate("el => el.parentElement.classList.contains('lh-degree-table-wrap')") is True
    wrapper = details.locator('.lh-degree-table-wrap')
    assert wrapper.evaluate("el => getComputedStyle(el).overflowX") == 'auto'
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    assert table.locator('th', has_text='Deferred').count() == 1
    assert table.locator('th', has_text='Unknown').count() == 1
    assert h.app_errors() == []
