"""Focus mode keeps the open panel and removes only the surrounding navigation."""
from __future__ import annotations


def test_focus_mode_toggles_chrome_and_escape_exits(harness):
    h = harness()
    page = h.open({})
    page.wait_for_selector('.lh-panel:not([hidden])')
    toggle = page.locator('.lh-focus-toggle')
    toggle.click()
    assert page.locator('.lh-shell').get_attribute('data-focus') == 'true'
    assert toggle.get_attribute('aria-pressed') == 'true'
    assert page.locator('.lh-sidebar').is_hidden()
    assert page.locator('.lh-tabs').is_hidden()
    assert page.locator('.lh-panel:not([hidden])').is_visible()
    page.keyboard.press('Escape')
    assert page.locator('.lh-shell').get_attribute('data-focus') == 'false'
    assert page.locator('.lh-sidebar').is_visible()
    assert page.evaluate('document.activeElement === document.querySelector(".lh-focus-toggle")')
