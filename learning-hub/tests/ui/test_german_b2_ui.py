"""Compact German A1-to-B2 planning metric on Home."""

import json
import pathlib

FIXTURES = {'fixtures': ['shell', 'degree', 'german-b2']}
ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_german_pulse_reads_the_backend_shape_and_keeps_cefr_unmeasured(run_node):
    home_url = (ROOT / 'ui/app/views/home.mjs').as_uri()
    fixture_url = (ROOT / 'tests/ui/harness/fixtures/german-b2.mjs').as_uri()
    out = run_node(f"""
import * as home from {json.dumps(home_url)};
import {{GERMAN_B2}} from {json.dumps(fixture_url)};
const pulse = home.germanB2Pulse(GERMAN_B2);
console.log(JSON.stringify({{
  pulse,
  total: home.durationRange(pulse.total),
  remaining: home.durationRange(pulse.remaining),
  currentEta: home.etaText(pulse.currentEta),
  goalEta: home.etaText(pulse.goalEta)
}}));
""")
    assert out['pulse']['title'] == 'German A1 to B2'
    assert out['pulse']['units'] == 25 and out['pulse']['sections'] == 48
    assert out['pulse']['recordedAll'] == 0 and out['pulse']['recorded30'] == 0
    assert out['pulse']['currentState'] == 'no-recent-study'
    assert out['pulse']['levelState'] == 'not-recorded'
    assert out['total'] == '450 h–600 h'
    assert out['remaining'] == '450 h–600 h'
    assert out['currentEta'] == 'Unavailable'
    assert out['goalEta'] == '450–600 days · about 15–20 months · Jan 18, 2028 – Jun 16, 2028'


def test_home_keeps_degree_metrics_and_adds_compact_german_plan_below(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    career = page.locator('[data-part="career-status"][data-state="behind"]')
    career.wait_for()
    assert '25 of 180 credits' in career.inner_text()

    german = page.locator('[data-part="german-b2"][data-state="ready"]')
    german.wait_for()
    assert german.evaluate("el => el.closest('.lh-home-cols')?.previousElementSibling?.dataset.part") == 'career-status'
    text = german.inner_text()
    assert 'Toward B2' in text and 'Planning estimate' in text
    assert text.count('450 h–600 h') == 2
    assert '0 min recorded' in text and '0 min in the last 7 days' in text
    assert '0 min in the last 30 days' in text
    assert '0 min/day' in text and 'no German timer time in the last 30 days' in text
    assert 'finish at the recorded rate' in text and 'Unavailable' in text
    assert 'If your full 1 h daily goal went to German: 450–600 days · about 15–20 months · Jan 18, 2028 – Jun 16, 2028.' in text
    assert '25 units · 48 sections' in text
    assert 'Guide coverage: A1 6u/12s · A2 6u/11s · B1 6u/11s · B2 6u/11s.' in text
    assert 'No evidence-backed CEFR level is recorded' in text
    assert 'Hours alone are not CEFR certification.' in text

    assert page.locator('[data-part="next"]').is_visible()
    assert page.locator('[data-part="progress-line"]').is_visible()
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_open_german_navigates_to_the_german_course(harness):
    h = harness()
    page = h.open(FIXTURES, '#/math-analysis')
    german = page.locator('[data-part="german-b2"][data-state="ready"]')
    german.wait_for()
    german.get_by_role('button', name='Open German').click()
    page.wait_for_function("location.hash === '#/german'")
    assert page.locator('h1.lh-title').inner_text() == 'German A1–B2'
    assert h.app_errors() == []


def test_german_failure_is_independent_and_retryable(harness):
    h = harness()
    page = h.open({**FIXTURES, 'germanFail': True}, '#/math-analysis')
    page.locator('[data-part="career-status"][data-state="behind"]').wait_for()
    german = page.locator('[data-part="german-b2"][data-state="unavailable"]')
    german.wait_for()
    assert 'could not load' in german.inner_text()
    assert german.get_by_role('button', name='Try again').is_enabled()
    assert page.locator('[data-part="next"]').is_visible()
    assert h.app_errors() == []


def test_german_loading_does_not_block_the_rest_of_home(harness):
    h = harness()
    page = h.open({**FIXTURES, 'germanHang': True}, '#/math-analysis')
    page.locator('[data-part="career-status"][data-state="behind"]').wait_for()
    german = page.locator('[data-part="german-b2"][data-state="loading"]')
    assert german.is_visible()
    assert german.get_by_role('status').is_visible()
    assert page.locator('[data-part="next"]').is_visible()
    assert page.locator('[data-part="progress-line"]').is_visible()
    assert h.app_errors() == []


def test_german_metric_reflows_without_horizontal_overflow_on_a_phone(harness):
    h = harness(viewport=(390, 844))
    page = h.open(FIXTURES, '#/math-analysis')
    german = page.locator('[data-part="german-b2"][data-state="ready"]')
    german.wait_for()
    grid = german.locator('.lh-german-grid')
    assert grid.evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 2
    assert german.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    assert page.locator('[data-part="next"]').is_visible()
    assert h.app_errors() == []


def test_unavailable_guide_is_not_rendered_as_measured_zero(harness):
    h = harness()
    page = h.open({**FIXTURES, 'germanGuideUnavailable': True}, '#/math-analysis')
    german = page.locator('[data-part="german-b2"][data-state="ready"]')
    german.wait_for()
    text = german.inner_text()
    assert 'Guide unavailable' in text
    assert '0 units' not in text and '0 sections' not in text
    assert h.app_errors() == []
