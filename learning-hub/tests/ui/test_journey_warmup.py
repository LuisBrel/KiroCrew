"""Warm Up shows visible right/wrong feedback before a loop can enter Reading."""
import pathlib


LH = pathlib.Path(__file__).resolve().parents[2]
PAGE = LH / "tests/ui/harness/journey-preview.html"


def test_warmup_checks_each_pair_before_advancing(harness):
    h = harness()
    page = h.page
    page.goto(PAGE.as_uri(), timeout=20000)
    page.wait_for_selector(".lh-match-row")

    page.locator('select[data-left="l1"]').select_option("r1")
    page.locator('select[data-left="l2"]').select_option("r2")
    page.locator('select[data-left="l3"]').select_option("r2")
    page.get_by_role("button", name="Check my matches").click()
    page.wait_for_selector(".lh-warmup-result.is-wrong")
    assert page.locator(".lh-warmup-result.is-correct").count() == 2
    assert "Correct match: One component such as red, green or blue" in page.locator(".lh-warmup-result.is-wrong").inner_text()
    assert "2 of 3 matched correctly" in page.locator(".lh-warmup-summary").inner_text()
    assert "Warm up: match the ideas" in page.locator("[data-part=journey-stage]").inner_text()

    page.locator('select[data-left="l3"]').select_option("r3")
    page.get_by_role("button", name="Check my matches").click()
    page.wait_for_function("document.querySelector('.lh-warmup-summary')?.textContent.includes('3 of 3')")
    page.get_by_role("button", name="Continue to Reading").click()
    page.wait_for_selector("text=Read: Images as measurements")
    assert h.app_errors() == [] and h.non_file_requests() == []
