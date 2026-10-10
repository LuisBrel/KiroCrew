"""Regression checks for UI fixes made in R13 (same declared bridge as the other browser tests)."""
from playwright.sync_api import expect
from tests.test_browser import page, browser, live_server, create, mount_page


def test_boot_connection_error_survives_a_later_render(page):
    page.evaluate("""() => {
      window.__studioDispose();
      const api={get:async()=>{throw new Error('Fixture connection is unavailable');}};
      window.__studioDispose=window.__mountStudio(document.querySelector('#studio'),{api});
    }""")
    expect(page.get_by_role('heading', name='Connection needs attention')).to_be_visible()
    page.get_by_role('button', name='Change appearance', exact=True).click()
    expect(page.get_by_role('heading', name='Connection needs attention')).to_be_visible()
    expect(page.get_by_role('button', name='Retry connection', exact=True)).to_be_visible()


def test_checkbox_validation_names_the_visible_label(page):
    create(page, 'Checkbox validation')
    page.get_by_role('button', name='Edit project details', exact=True).click()
    page.get_by_role('button', name='Save the revised brief', exact=True).click()
    expect(page.locator('dialog .rs-form-error')).to_contain_text('I understand a changed question')
    expect(page.locator('dialog .rs-form-error')).not_to_contain_text('confirm_scope')


def test_page_error_is_not_repeated_inside_an_unrelated_dialog(page):
    create(page, 'Stale dialog error')
    page.get_by_role('button', name='Create native project link', exact=True).click()
    expect(page.locator('main .rs-banner.rs-error')).to_contain_text('require an authenticated KiroCrew')
    page.get_by_role('button', name='How it works', exact=True).click()
    expect(page.get_by_role('dialog', name='How Research Studio works')).to_be_visible()
    expect(page.locator('dialog [role=alert]')).to_have_count(0)


def test_plan_only_submit_does_not_claim_it_saved(page):
    create(page, 'Plan toast')
    page.locator('[data-view=experiments]').click()
    page.get_by_role('button', name='Plan the Iris study', exact=True).click()
    page.locator('dialog button[type=submit]').click()
    expect(page.get_by_role('dialog', name='Approve this exact run?')).to_be_visible()
    expect(page.locator('.rs-toast')).to_have_count(0)
