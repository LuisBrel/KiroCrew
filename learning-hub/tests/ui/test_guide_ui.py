"""The Study view's full-screen study-guide preview (ui/app/guide.mjs + the read-only
/guide route it calls).

Chromium over file://: the toolbar button opens a full-screen dialog whose frame renders the
served guide document, and the frame executes the guide's own inline script — that is exactly
what makes the preview interactive. Save is offered only once a guide has arrived, it downloads
the bytes the backend served, and closing the preview leaves the app clean.
"""
import pathlib

STUDY = '#/math-analysis/unit-1/sec-1-2/study'
FIXTURES = ['shell', 'reader']
HEADING = 'Fixture study guide'


def http_requests(h):
    """Every request that actually left the app (blob:/data: frames are not network)."""
    return [u for u in h.non_file_requests() if u.startswith('http')]


def open_study(harness, viewport=(1440, 1000)):
    h = harness(viewport=viewport)
    page = h.open({'fixtures': FIXTURES}, STUDY)
    page.wait_for_selector('#lh-panel-study [data-part="reader"]', timeout=10000)
    return h, page


def guide_button(page):
    return page.locator('.lh-topbar .lh-top-study-media .lh-btn', has_text='Study guide')


def save_button(page):
    return page.locator('dialog.lh-guide-dialog .lh-guide-actions .lh-btn', has_text='Save to device')


def open_preview(page):
    guide_button(page).click()
    dialog = page.wait_for_selector('dialog[open].lh-guide-dialog', timeout=10000)
    page.wait_for_selector('.lh-guide-frame[data-part="guide-frame-body"]', timeout=10000)
    return dialog


def test_the_study_toolbar_offers_the_guide(harness):
    h, page = open_study(harness)
    assert guide_button(page).count() == 1
    assert http_requests(h) == [] and h.app_errors() == []


def test_preview_is_full_screen_and_runs_the_guides_own_script(harness):
    h, page = open_study(harness, viewport=(402, 874))          # phone-width viewport
    dialog = open_preview(page)
    assert dialog.get_attribute('aria-modal') == 'true' and dialog.get_attribute('aria-labelledby')
    box = dialog.bounding_box()
    width, height = page.evaluate('[innerWidth, innerHeight]')
    assert box['width'] >= width - 1 and box['height'] >= height - 1
    frame = next(f for f in page.frames if f.url.startswith('blob:'))
    assert frame.locator('#guide-heading').inner_text() == HEADING
    # The guide's inline script ran: the preview is interactive, not a static dump.
    assert frame.evaluate('document.body.dataset.guideScript') == 'ran'
    assert save_button(page).is_enabled()
    assert http_requests(h) == [] and h.app_errors() == []


def test_save_downloads_the_bytes_the_backend_served(harness):
    h, page = open_study(harness)
    open_preview(page)
    with page.expect_download(timeout=10000) as caught:
        save_button(page).click()
    download = caught.value
    assert download.suggested_filename == 'Study_Guide.html'
    text = pathlib.Path(download.path()).read_text(encoding='utf-8')
    assert text.startswith('<!doctype html>') and HEADING in text
    assert http_requests(h) == [] and h.app_errors() == []


def test_closing_the_preview_leaves_the_app_clean(harness):
    h, page = open_study(harness)
    open_preview(page)
    page.locator('dialog.lh-guide-dialog .lh-guide-actions .lh-btn', has_text='Close').click()
    page.wait_for_selector('dialog.lh-guide-dialog', state='detached', timeout=10000)
    assert page.locator('.lh-guide-frame').count() == 0
    assert http_requests(h) == [] and h.app_errors() == []
