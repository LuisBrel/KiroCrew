"""Modules: all handbook groups, evaluation types and current transcript state."""

from __future__ import annotations

import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT / "setup" / "baai-handbook-catalog.json").read_text(encoding="utf-8"))
FIXTURES = {"fixtures": ["shell", "modules"], "catalog": CATALOG}


def test_catalog_helpers_count_shared_options_and_separate_status(run_node, tmp_path):
    modules_url = (ROOT / "ui/app/views/modules.mjs").as_uri()
    fixture_url = (ROOT / "tests/ui/harness/fixtures/modules.mjs").as_uri()
    catalog_url = (ROOT / "setup/baai-handbook-catalog.json").as_uri()
    out = run_node(f"""
import fs from 'node:fs';
import * as modules from {json.dumps(modules_url)};
import {{DEGREE}} from {json.dumps(fixture_url)};
const catalog = JSON.parse(fs.readFileSync(new URL({json.dumps(catalog_url)}), 'utf8'));
const data = {{...DEGREE, handbook: {{...DEGREE.handbook, catalog}}}};
const byCode = Object.fromEntries(catalog.modules.map(row => [row.code, row]));
const deferredRow = data.modules.enrolled.find(item => item.code === 'DLBDSMFC');
const deferredData = {{
  ...data,
  modules: {{
    ...data.modules,
    enrolled: data.modules.enrolled.filter(item => item.code !== 'DLBDSMFC'),
    pending: [...data.modules.pending, {{...deferredRow, status: 'deferred'}}],
  }}
}};
console.log(JSON.stringify({{
  groups: modules.semesterCatalog(data).map(row => [row.semester, row.rows.length]),
  stats: modules.catalogueStats(data),
  counts: modules.recordedModuleCounts(data),
  statuses: ['DLBDSEAIS1', 'DLBDSMFC', 'DLBDSOOFPP', 'DLBDSEAD'].map(code => {{
    const status = modules.moduleStatus(data, byCode[code]);
    return [code, status.key, status.label];
  }}),
  deferred: modules.moduleStatus(deferredData, byCode.DLBDSMFC),
  deferredCounts: modules.recordedModuleCounts(deferredData),
  unavailable: modules.catalogReadiness({{...data, handbook: {{...data.handbook, state: 'unavailable', catalog: null}}}}),
  prerequisite: modules.prerequisiteText(byCode.DLBDSDSSE),
  recognition: modules.recognitionFor(data, 'DLBCSIAW'),
  refresh: [modules.shouldRefresh('degree', 'home'), modules.shouldRefresh('modules', 'degree')],
}}));
""")

    assert out["groups"] == [[1, 6], [2, 6], [3, 6], [4, 6], [5, 13], [6, 21]]
    assert out["stats"] == {
        "unique": 50,
        "placements": 58,
        "shared": 8,
        "coreModules": 24,
        "coreCredits": 120,
        "laterCredits": 60,
    }
    assert out["counts"] == {
        "passed": 5, "enrolled": 4, "awaitingCorrection": 0,
        "pending": 15, "deferred": 0, "unknown": 0,
    }
    assert out["statuses"] == [
        ["DLBDSEAIS1", "passed", "Passed"],
        ["DLBDSMFC", "enrolled", "Enrolled / current"],
        ["DLBDSOOFPP", "pending", "Pending"],
        ["DLBDSEAD", "catalog", "Catalogue option — not selected"],
    ]
    assert out["deferred"]["key"] == "deferred"
    assert out["deferred"]["label"] == "Deferred"
    assert out["deferredCounts"]["pending"] == 15
    assert out["deferredCounts"]["enrolled"] == 3
    assert out["deferredCounts"]["deferred"] == 1
    assert out["unavailable"]["ready"] is False
    assert out["prerequisite"] == "DLBDSIPWP01 + DLBDSIPWP01_D or DLBDSOOFPP01 + IOBP01"
    assert out["recognition"]["code"] == "DLBIAWITT"
    assert out["recognition"]["satisfies"] == ["DLBCSIAW"]
    assert out["refresh"] == [False, True]


def test_modules_tab_lists_every_semester_assessment_and_status(harness):
    h = harness()
    page = h.open(FIXTURES, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    page.wait_for_selector("#lh-panel-modules[data-state='ready']", timeout=15000)
    panel = page.locator("#lh-panel-modules")
    page.wait_for_selector('[data-part="catalog-summary"]')

    groups = panel.locator("details[data-semester]")
    assert groups.count() == 6
    assert [groups.nth(i).get_attribute("data-semester") for i in range(6)] == [
        "1", "2", "3", "4", "5", "6",
    ]
    cards = panel.locator("li[data-module]")
    assert cards.count() == 58
    assert page.evaluate(
        """() => new Set([...document.querySelectorAll('#lh-panel-modules li[data-module]')]
          .map(row => row.dataset.module)).size"""
    ) == 50
    page.evaluate("document.querySelectorAll('#lh-panel-modules details').forEach(row => { row.open = true; })")

    ai = panel.locator('details[data-semester="1"] li[data-module="DLBDSEAIS1"]')
    text = ai.inner_text()
    assert "Passed" in text
    assert "Exam, 90 minutes" in text
    assert "5 CP" in text and "150 workload h" in text

    inferred = panel.locator('details[data-semester="2"] li[data-module="DLBDSSIS"]')
    assert "DLBDSSPDS01-01" in inferred.inner_text()
    assert "Exam, 90 minutes" in inferred.inner_text()

    shared5 = panel.locator('details[data-semester="5"] li[data-module="DLBDSEAD"]')
    shared6 = panel.locator('details[data-semester="6"] li[data-module="DLBDSEAD"]')
    assert shared5.count() == 1 and shared6.count() == 1
    assert "Shared year option" in shared5.locator('[data-part="shared-module"]').inner_text()
    assert "Catalogue option — not selected" in shared5.inner_text()

    academic = panel.locator('details[data-semester="1"] li[data-module="DLBCSIAW"]')
    recognition = academic.locator('[data-part="recognition"]').inner_text()
    assert "DLBIAWITT satisfies this requirement" in recognition
    assert "no extra credits are added" in recognition
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_modules_layout_stays_within_a_phone_viewport(harness):
    h = harness(viewport=(390, 844))
    page = h.open(FIXTURES, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    page.wait_for_selector('#lh-panel-modules details[data-semester="1"]')
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    assert h.app_errors() == []


def test_a_submitted_assessment_is_awaiting_correction_not_pending(run_node):
    modules_url = (ROOT / "ui/app/views/modules.mjs").as_uri()
    fixture_url = (ROOT / "tests/ui/harness/fixtures/degree.mjs").as_uri()
    out = run_node(f"""
import * as modules from {json.dumps(modules_url)};
import {{assessmentDegree, DEGREE}} from {json.dumps(fixture_url)};
const data = assessmentDegree();
const module = data.modules.enrolled.find(row => row.code === 'DLBCSIDM');
console.log(JSON.stringify({{
  status: modules.moduleStatus(data, {{code: 'DLBCSIDM', scope: 'core'}}),
  counts: modules.recordedModuleCounts(data),
  defaults: modules.recordedModuleCounts(DEGREE),
  submitted: modules.displayMoment(module.assessment.submitted_at),
  marks: modules.displayMoment(module.assessment.marks_available_at),
  completed: modules.assessmentLabel({{assessment: {{state: 'completed'}}}}),
}}));
""")
    assert out["status"]["key"] == "enrolled"
    assert out["status"]["label"] == "Awaiting correction"
    assert out["status"]["tone"] == "warning"
    assert out["counts"]["awaitingCorrection"] == 1
    assert out["counts"]["pending"] == 15
    assert out["defaults"]["awaitingCorrection"] == 0
    assert out["submitted"] == "5 Nov 2026, 22:02"
    assert out["marks"] == "11 Jan 2027, 00:00"
    assert out["completed"] == "Completed for now"


def test_modules_tab_shows_submission_receipt_and_marks_date(harness):
    h = harness()
    page = h.open({**FIXTURES, "degreeAssessment": True}, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    page.wait_for_selector("#lh-panel-modules[data-state='ready']", timeout=15000)
    page.locator('details[data-semester="2"] summary').click()
    card = page.locator('details[data-semester="2"] li[data-module="DLBCSIDM"]')
    text = card.inner_text()
    assert "Awaiting correction" in text
    assert "Submitted" in text and "5 Nov 2026, 22:02" in text
    assert "Assessment due" in text and "30 Nov 2026, 23:59" in text
    assert "Marks available" in text and "11 Jan 2027, 00:00" in text
    assert "3081242849" in text
    assert "1 submitted assessment is awaiting correction" in page.locator(
        '[data-part="catalog-summary"]').inner_text()
    assert h.app_errors() == []


def test_modules_refresh_preserves_open_semesters(harness):
    h = harness()
    page = h.open(FIXTURES, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    group = page.locator('#lh-panel-modules details[data-semester="2"]')
    group.locator("summary").click()
    assert group.evaluate("row => row.open") is True
    page.get_by_role("button", name="Refresh catalogue").click()
    group = page.locator('#lh-panel-modules details[data-semester="2"]')
    assert group.evaluate("row => row.open") is True
    assert h.app_errors() == []


def test_a_missing_handbook_catalog_is_unavailable_not_zero(harness):
    h = harness()
    page = h.open({**FIXTURES, "catalogUnavailable": True}, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    card = page.wait_for_selector('#lh-panel-modules [data-part="modules"][data-state="unavailable"]')
    text = card.inner_text()
    assert "Programme catalogue unavailable" in text
    assert "could not be read" in text
    assert "0 unique modules" not in page.locator("#lh-panel-modules").inner_text()
    assert page.locator('#lh-panel-modules [data-part="modules"]').get_by_role("button", name="Try again").is_enabled()
    assert h.app_errors() == []


def test_modules_failure_is_explicit_and_retryable(harness):
    h = harness()
    page = h.open({**FIXTURES, "degreeFail": True}, "#/math-analysis")
    page.locator("#lh-tab-modules").click()
    card = page.wait_for_selector('#lh-panel-modules [data-part="modules"][data-state="error"]')
    assert card.get_attribute("role") == "alert"
    assert "Programme catalogue unavailable" in card.inner_text()
    assert page.locator('#lh-panel-modules').get_by_role("button", name="Try again").is_enabled()
    assert h.app_errors() == []
