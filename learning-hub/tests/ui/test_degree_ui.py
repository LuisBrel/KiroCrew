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
import {{DEGREE}} from {json.dumps(fixture_url)};
const pulse = degree.degreePulse(DEGREE);
const intro = DEGREE.modules.passed.find(m => m.code === 'DLBCSIAW');
console.log(JSON.stringify({{
  pulse,
  prestart: degree.prestart(intro, DEGREE.program),
  current: degree.prestart(DEGREE.modules.passed.find(m => m.code === 'DLBDSEAIS1'), DEGREE.program),
  formatted: [degree.pct(pulse.creditRatio), degree.rate(pulse.requiredMonth)],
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
    assert out['delay'] == '2,676 days later · about 7.3 years'
    assert out['groups']['5'] == 13 and out['groups']['6'] == 21
    assert out['refresh'] == [False, True, False]


def test_home_shows_the_immediate_degree_position(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    card = page.wait_for_selector('[data-part="career-status"][data-state="behind"]', timeout=15000)
    text = card.inner_text()
    assert 'Behind pace' in text
    assert '25 of 180 credits' in text and '13.9%' in text
    assert '50.2%' in text and '155 credits remain' in text
    assert '2.13 credits/week' in text and '9.12 per 30 days' in text
    drift = card.locator('[data-part="career-drift"]').inner_text()
    assert 'Scheduled target: 17 Mar 2028' in drift
    assert 'old pace projects 15 Jul 2035' in drift
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_degree_tab_separates_time_credit_rate_modules_and_projection(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    panel = page.wait_for_selector('#lh-panel-degree[data-state="ready"]', timeout=15000)
    page.wait_for_selector('[data-part="degree-hero"][data-state="behind"]')
    hero = panel.locator('[data-part="degree-hero"]')
    assert 'Credits completed' in hero.locator('[data-part="credit-pct"]').inner_text()
    assert '13.9%' in hero.locator('[data-part="credit-pct"]').inner_text()
    assert 'Calendar elapsed' in hero.locator('[data-part="time-pct"]').inner_text()
    assert '50.2%' in hero.locator('[data-part="time-pct"]').inner_text()
    assert '1.459' in panel.locator('[data-part="rate-table"]').inner_text()
    assert '9.118' in panel.locator('[data-part="rate-table"]').inner_text()
    assert 'one 5-credit module every 16.5 days' in hero.inner_text()
    assert '6.25×' in hero.inner_text()
    scenarios = panel.locator('[data-part="plan-scenarios"]').inner_text()
    assert '17 Mar 2028' in scenarios and '15 Jul 2035' in scenarios
    assert '2,676 days later' in scenarios and 'old pace is a deterrent, not the plan' in scenarios
    assert 'No further credit: no graduation date can be projected.' in scenarios
    assert '3,875 hours' in panel.locator('[data-part="degree-workload"]').inner_text()
    assert '4,650 hours' in panel.locator('[data-part="degree-workload"]').inner_text()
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
    mix = page.wait_for_selector('[data-part="credit-mix"]').inner_text()
    assert '25 credits' in mix and '20 credits' in mix and '75 credits' in mix and '60 credits' in mix
    assert 'selection not archived' in mix

    handbook = page.wait_for_selector('[data-part="handbook-route"]').inner_text()
    assert '24 modules' in handbook and '120 credits' in handbook
    assert '13 entries' in handbook and '21 entries' in handbook
    assert 'does not show which semester-5/6 options were selected' in handbook

    rec = page.wait_for_selector('[data-part="recognition-equivalents"]').inner_text()
    assert 'DLBIAWITT' in rec and 'DLBCSIAW' in rec
    assert '0 additional credits' in rec
    assert h.app_errors() == []


def test_degree_failure_is_explicit_and_retryable(harness):
    h = harness()
    page = h.open({**FIXTURES, 'degreeFail': True}, '#/math-analysis')
    home = page.wait_for_selector('[data-part="career-status"][data-state="unavailable"]')
    assert 'could not load' in home.inner_text()
    home.get_by_role('button', name='Open Degree').click()
    card = page.wait_for_selector('#lh-panel-degree [data-part="degree"][data-state="error"]')
    assert card.get_attribute('role') == 'alert'
    assert 'Degree position unavailable' in card.inner_text()
    assert card.get_by_role('button', name='Try again').is_enabled()
    assert h.app_errors() == []


def test_accountability_uses_only_measured_time_and_saves_the_daily_minimum(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    card = page.wait_for_selector('[data-part="accountability"][data-state="ready"]')
    text = card.inner_text()
    assert 'Today: 45 min' in text and '45 min remain' in text
    assert '4 h' in text and '18' in text and '50 h' in text
    assert '6 days' in text and 'current study streak' in text
    page.locator('[data-part="daily-goal"] input').fill('75')
    page.get_by_role('button', name='Save daily minimum').click()
    page.wait_for_function("document.querySelector('[data-part=\"daily-goal\"] [role=status]')?.textContent.includes('75 min')")
    assert '15 min remain' in page.locator('[data-part="accountability"]').inner_text()
    assert h.app_errors() == []


def test_an_unset_daily_goal_is_recommended_not_reported_as_completed(harness):
    h = harness()
    page = h.open({**FIXTURES, 'summaryNoGoal': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    card = page.wait_for_selector('[data-part="daily-goal"]')
    assert 'No daily minimum is set' in card.inner_text()
    assert card.locator('input').get_attribute('placeholder') == '60'
    assert 'no goal set' in page.locator('[data-part="accountability"]').inner_text()


def test_summary_failure_keeps_the_degree_position_and_does_not_show_zero_time(harness):
    h = harness()
    page = h.open({**FIXTURES, 'summaryFail': True}, '#/math-analysis')
    page.locator('#lh-tab-degree').click()
    page.wait_for_selector('[data-part="degree-hero"][data-state="behind"]')
    card = page.wait_for_selector('[data-part="accountability"][data-state="unavailable"]')
    assert 'No zero has been substituted' in card.inner_text()
    assert 'Today: 0' not in page.locator('#lh-panel-degree').inner_text()
    assert h.app_errors() == []
