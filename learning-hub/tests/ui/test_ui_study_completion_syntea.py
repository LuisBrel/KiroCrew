"""Playwright UI regression tests for completed degree status, unit/section tick persistence, and Syntea tab loading."""


def test_ui_completed_course_unit_persistence_and_syntea_tab(harness):
    h = harness()
    page = h.open({"fixtures": ["shell", "reader", "syntea-fixes"]}, "#/math-analysis")
    page.wait_for_selector('[data-part="progress-line"]', timeout=10000)

    # 1. Computer Vision with degree_status='passed' displays Completed / Passed instead of 0% In progress
    page.get_by_role("button", name="Change course").click()
    page.wait_for_selector("dialog[open]")
    cv_card = page.locator("dialog[open] button", has_text="Computer Vision")
    cv_text = cv_card.inner_text()
    assert "100%" in cv_text and "Passed" in cv_text and "Grade 3,7" in cv_text
    assert "0% · In progress" not in cv_text
    page.keyboard.press("Escape")

    # 2. Study section + unit completion persists across reload (even when localStorage ticks are cleared)
    page.locator('a.lh-sec', has_text="Convergence tests").click()
    page.wait_for_selector("#lh-panel-study[data-state='ready']")
    actions = page.locator(".lh-topbar .lh-search + .lh-study-top-actions")
    section_button = actions.get_by_role("button", name="Mark section as done", exact=True)
    unit_button = actions.get_by_role("button", name="Complete unit", exact=True)
    assert section_button.evaluate("el => getComputedStyle(el).color") != unit_button.evaluate("el => getComputedStyle(el).color")
    assert actions.locator("button").count() == 2
    trailing = page.locator(".lh-top-trailing").get_by_role("button")
    assert [button.get_attribute("aria-label") for button in trailing.all()] == [
        "Report a bug", "Focus mode", "Find in lesson",
    ]
    section_button.click()
    actions.get_by_role("button", name="Done", exact=True).wait_for()

    unit_button.click()
    actions.get_by_role("button", name="Unit completed", exact=True).wait_for()

    # Clear localStorage done key to prove server persistence rehydrates on reload
    page.evaluate("localStorage.removeItem('learning-hub:study-done:v1:math-analysis')")
    page.reload()
    page.wait_for_selector("#lh-panel-study[data-state='ready']", timeout=10000)
    assert actions.get_by_role("button", name="Done", exact=True).is_visible()
    assert actions.get_by_role("button", name="Unit completed", exact=True).is_visible()

    # 3. Syntea & Exam Qs tab finishes loading and renders questions
    syntea_tab = page.locator('#lh-panel-study [role="tab"]', has_text="Syntea & Exam Qs")
    syntea_tab.wait_for(state="visible", timeout=10000)
    syntea_tab.click()
    syntea_pane = page.locator('#lh-panel-study .lh-study-pane[data-pane="syntea"]')
    syntea_pane.wait_for(state="visible", timeout=10000)
    page.wait_for_function(
        "() => document.querySelector('#lh-panel-study .lh-study-pane[data-pane=\"syntea\"]')?.dataset?.state === 'ready'",
        timeout=10000,
    )
    pane_text = syntea_pane.inner_text()
    assert "Loading Syntea & Exam questions" not in pane_text
    assert "Syntea Exam & Quiz Bank" in pane_text
    assert "Ratio Test" in pane_text

    # Switch scope to All Course and verify both Unit 1 and Unit 2 questions appear (in Deck or page 2)
    syntea_pane.locator("button", has_text="All Course").click()
    syntea_pane.locator("input.lh-syntea-search").fill("left-hand")
    assert "left-hand and right-hand limits" in syntea_pane.inner_text()
    assert not h.app_errors() and not h.non_file_requests()
