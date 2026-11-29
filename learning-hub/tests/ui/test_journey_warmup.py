"""Warm Up shows visible right/wrong feedback before a loop can enter Reading."""
import pathlib
import pytest


LH = pathlib.Path(__file__).resolve().parents[2]
PAGE = LH / "tests/ui/harness/journey-preview.html"


@pytest.mark.parametrize("scope", ["unit", "section"])
def test_generated_foundation_id_opens_inline(harness, scope):
    h = harness()
    page = h.page
    page.goto(PAGE.as_uri() + f'?phase=reading&foundation={scope}', timeout=20000)
    reader = page.locator('[data-part="foundation-reading"]')
    reader.get_by_text('Foundation lesson content').wait_for()
    page.get_by_role('button', name='Open the lesson again').click()
    assert reader.get_by_text('Foundation lesson content').is_visible()
    assert h.app_errors() == [] and h.non_file_requests() == []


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


def test_restored_loop_uses_its_saved_scope_for_reading_and_quiz(harness):
    h = harness()
    page = h.page
    page.goto(PAGE.as_uri() + '?phase=reading', timeout=20000)
    dock = page.locator('[data-part="guide-dock"]')
    dock.wait_for()
    assert dock.get_attribute('data-active-section') == 's-1-1'

    page.goto(PAGE.as_uri() + '?phase=quiz', timeout=20000)
    page.get_by_role('button', name='Start the quiz').click()
    page.get_by_role('dialog', name='Study Loop quiz').wait_for()
    assert page.evaluate('window.__journeyRequests[0].body.scope') == 'section:s-1-1'
    assert h.app_errors() == [] and h.non_file_requests() == []


def test_single_question_warmup_can_only_be_self_checked_after_reveal(harness):
    h = harness()
    page = h.page
    page.goto(PAGE.as_uri() + '?single=1', timeout=20000)
    page.get_by_role('heading', name='Warm up: recall one idea').wait_for()
    assert page.get_by_text('One sample in the image grid', exact=True).count() == 0
    page.get_by_role('button', name='Reveal guide answer').click()
    assert page.get_by_text('One sample in the image grid', exact=True).is_visible()
    page.get_by_role('button', name='I needed the answer').click()
    page.wait_for_selector('text=Read: Images as measurements')
    assert page.evaluate("window.__journeyRequests.some(row => row.body.event === 'warmup.recalled' && row.body.recalled === false)")
