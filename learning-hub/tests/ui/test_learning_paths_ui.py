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
    paths.get_by_role("button", name="Analysis", exact=False).click()
    paths.locator('[data-part="roadmap-diagram"]').wait_for()
    paths.locator('[data-part="roadmap-diagram"] [data-node-id="series"]').click()
    inspector = paths.locator('[data-part="roadmap-inspector"]')
    inspector.wait_for()
    inspector.get_by_role("button", name="Close", exact=True).click()
    paths.locator('.lh-paths-topic-card', has_text="Infinite series").wait_for()
    paths.get_by_label("Filter topics").fill("series")
    paths.get_by_text("1 of 2 topics").wait_for()
    paths.locator('.lh-paths-topic-card', has_text="Infinite series").locator("summary").click()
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
    paths.get_by_role("button", name="Data Science", exact=False).click()
    paths.locator('[data-part="career-diagram"]').wait_for()
    paths.locator('.lh-paths-stage > summary', has_text="Foundations").click()
    paths.get_by_text("Apply convergence tests", exact=True).click()
    paths.get_by_text("Build a convergence reference", exact=False).wait_for()
    paths.get_by_text("Study complete", exact=True).wait_for()
    paths.get_by_role("button", name="Convergence tests", exact=True).click()
    page.wait_for_function("location.hash === '#/math-analysis/unit-1/sec-1-3/study'")
    assert not browser.app_errors() and not browser.non_file_requests()


def test_career_paths_tab_after_degree_shows_skills_and_stages(harness):
    browser = harness(viewport=(1440, 1000))
    page = browser.open(
        {"fixtures": ["shell", "reader", "syntea-fixes", "degree", "learning-paths"]},
        "#/math-analysis/-/-/degree",
    )
    tabs = page.locator('[role="tab"]')
    ids = [tabs.nth(i).get_attribute("id") for i in range(tabs.count())]
    assert ids.index("lh-tab-paths") == ids.index("lh-tab-degree") + 1, ids

    page.locator("#lh-tab-paths").click()
    panel = page.locator("#lh-panel-paths")
    panel.get_by_text("Career paths & skill roadmaps", exact=True).wait_for()
    panel.get_by_role("heading", name="Calculus & series convergence").wait_for()
    panel.get_by_text("Apply convergence tests", exact=True).wait_for()
    panel.get_by_role("button", name="Analysis", exact=False).click()
    panel.get_by_text("Infinite series", exact=False).wait_for()
    assert not browser.app_errors() and not browser.non_file_requests()


def test_stage_progression_map_expands_and_collapses(harness):
    browser = harness(viewport=(1440, 1000))
    page = browser.open(
        {"fixtures": ["shell", "reader", "syntea-fixes", "degree", "learning-paths"]},
        "#/math-analysis/-/-/paths",
    )
    diagram = page.locator('#lh-panel-paths [data-part="career-diagram"]')
    diagram.wait_for()
    assert diagram.get_attribute("data-expanded") == "false"

    expand_btn = diagram.locator('[data-part="expand-diagram-button"]')
    assert expand_btn.get_attribute("aria-expanded") == "false"
    assert expand_btn.locator("svg").get_attribute("data-icon") == "expand"

    expand_btn.click()
    assert diagram.get_attribute("data-expanded") == "true"
    assert expand_btn.get_attribute("aria-expanded") == "true"
    assert expand_btn.locator("svg").get_attribute("data-icon") == "collapse"

    page.keyboard.press("Escape")
    assert diagram.get_attribute("data-expanded") == "false"
    assert expand_btn.get_attribute("aria-expanded") == "false"
    assert expand_btn.locator("svg").get_attribute("data-icon") == "expand"

    expand_btn.click()
    assert diagram.get_attribute("data-expanded") == "true"
    diagram.locator('.lh-diagram-node').first.click()
    assert diagram.get_attribute("data-expanded") == "false"
    assert not browser.app_errors() and not browser.non_file_requests()
