"""Browser checks for the first-run tour, the tooltips and a new user's whole first project.

Same declared bridge as the other browser tests: the real ESM UI in Chromium, requests
bridged to the real authenticated loopback controller. No model, search or other network
service is used; the sampling experiment is the fixed local worker.
"""
import io
import json
import zipfile
from playwright.sync_api import expect
from tests.test_browser import ROOT, page, browser, live_server, create, save_attempt, mount_page

TIPS = json.loads((ROOT / 'ui/presentation.mjs').read_text(encoding='utf-8').split('/* TUTORIAL-JSON-BEGIN */')[1].split('/* TUTORIAL-JSON-END */')[0])['tips']


def test_first_run_tour_is_skippable_resumable_and_reopens_from_help(page):
    banner = page.locator('.rs-tour-banner')
    expect(banner).to_contain_text('New here? Take the six-step guided tour.')
    page.get_by_role('button', name='Take the guided tour', exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 1 of 6')
    page.get_by_role('button', name='Next', exact=True).click()
    page.get_by_role('button', name='Next', exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 3 of 6')
    page.get_by_role('button', name='Close', exact=True).click()
    expect(page.locator('dialog')).to_have_count(0)
    expect(banner).to_contain_text('Guided tour paused at step 3 of 6.')
    expect(page.get_by_role('button', name='Resume the tour', exact=True)).to_be_focused()
    page.locator('[data-view=evidence]').click()  # navigating keeps the place
    page.get_by_role('button', name='Resume the tour', exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 3 of 6')
    page.get_by_role('button', name='Skip tour', exact=True).click()
    expect(page.locator('dialog')).to_have_count(0)
    expect(page.locator('.rs-tour-banner')).to_have_count(0)
    expect(page.locator('.rs-toast')).to_contain_text('Start it again at any time from How it works.')
    page.get_by_role('button', name='How it works', exact=True).click()
    page.get_by_role('button', name='Start guided walkthrough', exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 1 of 6')


def test_tour_survives_storage_denial_without_errors(page):
    # This bridge page has an opaque origin, so localStorage throws: the tour must
    # fall back to an in-memory first run rather than break the app.
    denied = page.evaluate("(() => {try {localStorage.getItem('x'); return false;} catch {return true;}})()")
    assert denied
    mount_page(page)
    expect(page.locator('.rs-tour-banner')).to_contain_text('New here?')


def test_help_offers_resume_while_a_tour_is_paused(page):
    page.get_by_role('button', name='Take the guided tour', exact=True).click()
    page.get_by_role('button', name='Next', exact=True).click()
    page.keyboard.press('Escape')
    page.get_by_role('button', name='How it works', exact=True).click()
    page.get_by_role('button', name='Resume the tour at step 2 of 6', exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 2 of 6')
    for _ in range(4):
        page.get_by_role('button', name='Next', exact=True).click()
    page.get_by_role('button', name='Finish walkthrough', exact=True).click()
    expect(page.locator('.rs-tour-banner')).to_have_count(0)
    expect(page.locator('.rs-toast')).to_contain_text('Tour finished.')


def test_tooltips_work_with_keyboard_hover_and_escape(page):
    create(page, 'Tooltip acceptance')
    jump = page.get_by_role('button', name='Jump to a view or project', exact=True)
    assert 'rs-tip-jump' in jump.get_attribute('aria-describedby').split()
    expect(page.locator('#rs-tip-jump')).to_have_text(TIPS['jump']['text'])
    page.get_by_role('button', name='How it works', exact=True).focus()
    page.keyboard.press('Tab')
    expect(jump).to_be_focused()
    tip = page.locator('.rs-tooltip')
    expect(tip).to_have_text(TIPS['jump']['text'])
    expect(tip).to_have_attribute('aria-hidden', 'true')
    page.keyboard.press('Escape')
    expect(tip).to_have_count(0)
    expect(jump).to_be_focused()
    page.get_by_role('button', name='Enter focus mode', exact=True).hover()
    expect(tip).to_have_text(TIPS['focus']['text'])
    page.mouse.move(700, 900)
    expect(tip).to_have_count(0)
    # Inside a modal: Escape first hides the tip, a second Escape closes the dialog.
    page.get_by_role('button', name='How it works', exact=True).click()
    page.get_by_role('button', name='Start guided walkthrough', exact=True).click()
    page.get_by_role('button', name='Skip tour', exact=True).focus()
    page.keyboard.press('Shift+Tab'); page.keyboard.press('Tab')
    expect(page.locator('dialog .rs-tooltip')).to_have_text(TIPS['tour-skip']['text'])
    page.keyboard.press('Escape')
    expect(page.locator('.rs-tooltip')).to_have_count(0)
    expect(page.locator('dialog')).to_have_count(1)
    page.keyboard.press('Escape')
    expect(page.locator('dialog')).to_have_count(0)
    # The visible label is the accessible name of the working-mode control.
    expect(page.get_by_label('Working mode', exact=True)).to_have_value('guided')


def test_new_user_first_project_reaches_an_exported_bundle(page, tmp_path):
    page.get_by_role('button', name='Skip tour', exact=True).click()
    create(page, 'First reproducibility study')
    # 2. Own attempt, structural review, explicit advance.
    save_attempt(page)
    page.get_by_role('button', name='Run structural check', exact=True).click()
    expect(page.get_by_role('heading', name='Review and iterate')).to_be_visible()
    page.locator('form[data-form=advance] [name=reflection]').fill('I narrowed the question to two sample sizes and one outcome.')
    page.locator('form[data-form=advance] [name=acknowledge]').check()
    page.get_by_role('button', name='Accept review and advance', exact=True).click()
    expect(page.get_by_text('1/12 checkpoints', exact=True)).to_be_visible()
    # 3. An inspected source.
    page.locator('[data-view=evidence]').click()
    f = page.locator('form[data-form=source]')
    f.locator('[name=title]').fill('Standard error of the mean (teaching note)')
    f.locator('[name=url]').fill('https://example.org/standard-error')
    f.locator('[name=access]').select_option('provided_material')
    f.locator('[name=passage]').fill('For independent draws, the variance of the mean is the variance divided by n.')
    f.locator('[name=location]').fill('Section 2')
    f.locator('[name=limitations]').fill('A teaching note, not a primary study.')
    f.locator('button[type=submit]').click()
    expect(page.locator('.rs-record').filter(has_text='Standard error of the mean')).to_be_visible()
    # 4. Protocol before the experiment.
    page.locator('[data-view=methods]').click()
    f = page.locator('form[data-form=protocol]')
    f.locator('[name=content]').fill('Draw 500 samples of each size with seed 2026 and compare the standard deviations of the sample means.')
    f.locator('[name=primary_outcome]').fill('Ratio of the two standard deviations')
    f.locator('[name=stopping_rule]').fill('One fixed run')
    page.get_by_role('button', name='Save protocol revision', exact=True).click()
    expect(page.locator('.rs-toast')).to_contain_text('Saved to the research record.')
    # 5. Review the exact plan, approve, and let the fixed worker run.
    page.locator('[data-view=experiments]').click()
    page.get_by_role('button', name='Review experiment plan', exact=True).click()
    plan = page.get_by_role('dialog', name='Approve this exact run?')
    expect(plan).to_be_visible()
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(page.locator('dialog')).to_have_count(0)
    expect(page.locator('[data-view=runs]')).to_have_attribute('aria-current', 'page')
    expect(page.locator('.rs-card').filter(has_text='sampling').first).to_contain_text('completed', timeout=30000)
    page.locator('[data-view=experiments]').click()
    expect(page.get_by_text('Observed ratio', exact=True)).to_be_visible()
    # 6. A claim linked to the source and the run.
    page.locator('[data-view=evidence]').click()
    page.get_by_role('button', name='Link a claim to evidence', exact=True).click()
    d = page.locator('dialog')
    d.locator('[name=statement]').fill('In this seeded simulation, means of samples of 100 varied about half as much as means of samples of 25.')
    d.locator('[data-record-pick=source_ids]').first.check()
    d.locator('[data-record-pick=run_ids]').first.check()
    d.locator('[name=limitations]').fill('Synthetic standard-normal draws and one seed.')
    d.locator('[name=relation]').select_option('supported_by_operator_review')
    d.locator('button[type=submit]').click()
    expect(page.locator('dialog')).to_have_count(0)
    # 7. Methods and Results, linked, then the provenance check.
    page.locator('[data-view=manuscript]').click()
    m = page.locator('form[data-form=manuscript]')
    m.locator('[name=content]').fill('We drew 500 samples of 25 and of 100 values from a standard normal distribution and compared the spread of their means.')
    m.locator('[data-record-pick=run_ids]').first.check()
    page.get_by_role('button', name='Save section revision', exact=True).click()
    expect(page.locator('.rs-toast')).to_contain_text('Saved to the research record.')
    page.locator('#manuscript-section').select_option('results')
    m = page.locator('form[data-form=manuscript]')
    m.locator('[name=content]').fill('The observed ratio of standard deviations was close to the predicted 0.5.')
    m.locator('[data-record-pick=claim_ids]').first.check()
    m.locator('[data-record-pick=run_ids]').first.check()
    page.get_by_role('button', name='Save section revision', exact=True).click()
    expect(page.locator('.rs-toast')).to_contain_text('Saved to the research record.')
    page.get_by_role('button', name='Check provenance links', exact=True).click()
    expect(page.get_by_role('dialog', name='Manuscript checks')).to_be_visible()
    page.get_by_role('button', name='Close', exact=True).click()
    # 8. The first finished research output.
    with page.expect_download() as info:
        page.get_by_role('button', name='Export research bundle', exact=True).click()
    path = tmp_path / 'bundle.zip'
    info.value.save_as(path)
    with zipfile.ZipFile(path) as z:
        manuscript = z.read('manuscript/manuscript.md').decode('utf-8')
        assert 'We drew 500 samples' in manuscript and 'observed ratio' in manuscript
        assert 'export-manifest.json' in z.namelist()
