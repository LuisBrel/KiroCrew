import pytest


@pytest.mark.parametrize("viewport", [(1440, 1000), (390, 844)])
def test_learning_paths_open_the_same_completed_study_lesson(harness, viewport):
    browser = harness(viewport=viewport)
    page = browser.open(
        {"fixtures": ["shell", "reader", "syntea-fixes", "degree", "learning-paths"]},
        "#/math-analysis/-/-/degree",
    )
    paths = page.locator('[data-part="learning-paths"]')
    paths.locator(":scope > summary").click()
    paths.get_by_label("Learning path", exact=True).select_option("roadmaps/analysis")
    paths.get_by_label("Filter topics").fill("series")
    paths.get_by_text("1 of 2 topics").wait_for()
    paths.get_by_text("Infinite series", exact=False).click()
    paths.get_by_text("Limits · prerequisite", exact=True).wait_for()
    paths.get_by_text("To study", exact=True).wait_for()
    paths.get_by_role("button", name="Convergence tests", exact=True).click()
    page.wait_for_function("location.hash === '#/math-analysis/unit-1/sec-1-3/study'")
    page.wait_for_selector("#lh-panel-study[data-state='ready']")
    actions = page.locator(".lh-topbar .lh-study-top-actions")
    actions.get_by_role("button", name="Mark section as done", exact=True).click()
    actions.get_by_role("button", name="Done", exact=True).wait_for()

    page.locator("#lh-tab-degree").click()
    paths.get_by_text("Infinite series · skill · Study complete", exact=True).wait_for()
    paths.get_by_label("Learning path", exact=True).select_option("careers/data-science")
    paths.get_by_text("Foundations", exact=True).click()
    paths.get_by_text("Apply convergence tests", exact=True).click()
    paths.get_by_text("Build a convergence reference", exact=False).wait_for()
    paths.get_by_text("Study complete", exact=True).wait_for()
    paths.get_by_role("button", name="Convergence tests", exact=True).click()
    page.wait_for_function("location.hash === '#/math-analysis/unit-1/sec-1-3/study'")
    assert not browser.app_errors() and not browser.non_file_requests()
