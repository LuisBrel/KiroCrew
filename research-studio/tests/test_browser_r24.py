"""R24 A6 in Chromium: RS2 (model picker in improve, write and triage, preselected to the agents'
configured model, auto) and N1 (one visible reason line beside each gated button group). Static checks of the same
picks are in tests/test_r24_ui_picks.py. The bridge does not establish native KiroCrew integration.
"""
from playwright.sync_api import expect
from tests.test_browser import ROOT, page, browser, live_server, create, save_attempt, mount_page  # noqa: F401
from tests.test_browser_v4 import mount_host_models

MODELS = [{'model_name': 'auto'}, {'model_name': 'deepseek::deepseek-flash', 'display_name': 'DeepSeek Flash'},
          {'model_name': 'provider::B'}]
SAVE_FIRST = 'Save your attempt first. Reviews read the saved attempt, not unsaved text.'
AUTONOMOUS_ONLY = 'Available in Autonomous research. Change Working mode at the top of the page to plan this run.'


def plan_dialog(page):
    plan = page.get_by_role('dialog', name='Approve this exact run?')
    expect(plan).to_be_visible()
    return plan


def test_improve_write_and_triage_offer_the_model_picker_preselected_to_the_agent_model(page):
    mount_host_models(page, MODELS)
    create(page, 'Model picks')
    # Write: preselected to the agents' configured model, sent unchanged.
    page.locator('[data-view=manuscript]').click()
    page.get_by_role('button', name='Request an evidence-linked draft', exact=True).click()
    d = page.get_by_role('dialog', name='Request a provisional section draft')
    expect(d.locator('[name=model]')).to_have_value('auto')
    d.get_by_role('button', name='Review drafting plan', exact=True).click()
    plan = plan_dialog(page)
    expect(plan).to_contain_text('"kind": "write"')
    expect(plan).to_contain_text('"model": "auto"')
    plan.get_by_role('button', name='Close', exact=True).click()
    # Triage: opens its own dialog for the claim; another advertised model is honoured.
    page.locator('[data-view=evidence]').click()
    source = page.locator('form[data-form=source]')
    source.locator('[name=title]').fill('Sampling notes')
    source.locator('[name=url]').fill('https://example.org/sampling-notes')
    source.locator('button[type=submit]').click()
    expect(page.locator('.rs-record', has_text='Sampling notes')).to_be_visible()
    page.get_by_role('button', name='Link a claim to evidence', exact=True).click()
    c = page.get_by_role('dialog', name='Link a claim to its evidence')
    c.locator('[name=statement]').fill('Larger samples give less variable means.')
    c.locator('[data-record-pick=source_ids]').first.check()
    c.locator('[name=limitations]').fill('Independent draws with a common finite variance.')
    c.locator('button[type=submit]').click()
    expect(page.locator('dialog')).to_have_count(0)
    page.get_by_role('button', name='Request evidence triage', exact=True).click()
    t = page.get_by_role('dialog', name='Request evidence triage')
    expect(t.locator('[name=model]')).to_have_value('auto')
    t.locator('[name=model]').select_option('provider::B')
    t.get_by_role('button', name='Review triage plan', exact=True).click()
    plan = plan_dialog(page)
    expect(plan).to_contain_text('"kind": "triage"')
    expect(plan).to_contain_text('"model": "provider::B"')
    plan.get_by_role('button', name='Close', exact=True).click()
    # Improve: needs a recorded note to cite; an explicitly chosen advertised model is sent.
    page.locator('[data-view=activity]').click()
    page.get_by_role('button', name='Add a note', exact=True).click()
    n = page.get_by_role('dialog', name='Record a research decision')
    n.locator('[name=content]').fill('The triage prompt missed an insufficient case.')
    n.locator('button[type=submit]').click()
    expect(page.locator('dialog')).to_have_count(0)
    page.locator('[data-view=improve]').click()
    page.get_by_role('button', name='Ask for a candidate', exact=True).click()
    i = page.get_by_role('dialog', name='Propose from recorded experience')
    expect(i.locator('[name=model]')).to_have_value('auto')
    i.locator('[name=model]').select_option('deepseek::deepseek-flash')
    i.locator('[data-record-pick=evidence_ids]').first.check()
    i.get_by_role('button', name='Review proposal-generation plan', exact=True).click()
    plan = plan_dialog(page)
    expect(plan).to_contain_text('"kind": "improve"')
    expect(plan).to_contain_text('"model": "deepseek::deepseek-flash"')
    plan.get_by_role('button', name='Close', exact=True).click()
    page.locator('[data-view=runs]').click()
    expect(page.get_by_text('No runs planned yet.')).to_be_visible()


def test_new_model_dialogs_wait_for_the_roster(page):
    mount_host_models(page, 'error')
    create(page, 'Roster wait')
    page.locator('[data-view=manuscript]').click()
    page.get_by_role('button', name='Request an evidence-linked draft', exact=True).click()
    d = page.get_by_role('dialog', name='Request a provisional section draft')
    expect(d).to_contain_text('Model service unavailable')
    expect(d.get_by_role('button', name='Review drafting plan')).to_be_disabled()
    page.evaluate("window.__hostModels = [{model_name:'deepseek::deepseek-flash'}]")
    d.get_by_role('button', name='Retry model list').click()
    expect(d.locator('[name=model]')).to_have_value('auto')
    expect(d.locator('[name=model] option')).to_have_text(['Auto — Kiro chooses per task', 'deepseek::deepseek-flash'])
    expect(d.get_by_role('button', name='Review drafting plan')).to_be_enabled()


def test_gated_groups_show_one_visible_reason_line(page):
    create(page, 'Gate reasons')
    review = page.locator('.rs-card', has_text='Your attempt')
    expect(review.locator('.rs-gate-reason')).to_have_count(1)
    expect(review.locator('.rs-gate-reason')).to_have_text(SAVE_FIRST)
    expect(review.locator('.rs-gate-reason')).to_be_visible()
    structural = review.get_by_role('button', name='Run structural check', exact=True)
    expect(structural).to_have_attribute('aria-disabled', 'true')
    expect(structural).to_have_accessible_description(SAVE_FIRST)
    structural.focus()
    expect(structural).to_be_focused()
    page.keyboard.press('Enter')
    assert structural.evaluate("(button) => !button.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}))")
    expect(page.locator('.rs-banner.rs-error')).to_have_count(0)
    steps = page.locator('.rs-journey-card')
    expect(steps.locator('.rs-gate-reason')).to_have_text('Complete the current checkpoint to unlock the later steps.')
    save_attempt(page)
    expect(structural).to_be_enabled()
    expect(page.locator('.rs-card', has_text='Your attempt').locator('.rs-gate-reason')).to_have_count(0)
    page.locator('[data-view=runs]').click()
    hero = page.locator('.rs-card.rs-hero', has_text='Keep every run inspectable.')
    expect(hero.locator('.rs-gate-reason')).to_have_text(AUTONOMOUS_ONLY)
    page.locator('[data-view=improve]').click()
    expect(page.locator('.rs-card.rs-hero', has_text='Improve a procedure.').locator('.rs-gate-reason')).to_have_text(
        'No candidate is active; the baseline prompt is already in use.')
    # A finished run: one line names every unavailable control.
    page.locator('[data-view=experiments]').click()
    page.get_by_role('button', name='Review experiment plan', exact=True).click()
    plan = plan_dialog(page)
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    card = page.locator('section.rs-card', has=page.locator('[data-control=pause]')).first
    expect(card.locator('.rs-badge').first).to_have_text('completed', timeout=30000)
    expect(card.locator('.rs-gate-reason')).to_have_text('Unavailable while this run is completed: Pause, Resume, Cancel.')
    # The tour's Back on its first step.
    page.get_by_role('button', name='How it works', exact=True).click()
    page.get_by_role('button', name='Start guided walkthrough', exact=True).click()
    expect(page.locator('dialog .rs-gate-reason')).to_have_text('You are on the first step.')
    page.get_by_role('button', name='Next', exact=True).click()
    expect(page.locator('dialog .rs-gate-reason')).to_have_count(0)
