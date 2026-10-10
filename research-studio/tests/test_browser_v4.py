"""0.4 GUI acceptance against the real controller via the declared HTTP bridge.
The bridge does not establish native KiroCrew integration or browser navigation.
"""
import json
import pytest
from playwright.sync_api import expect
from tests.test_browser import ROOT, page, browser, live_server, create, save_attempt, mount_page


def mount_host_models(page, rows):
    """Use the isolated controller bridge plus a simulated host model response."""
    page.evaluate("""rows => {
      window.__studioDispose();
      window.__hostModels = rows;
      const api = {
        async get(path) { if (path === '/api/models') {
          if (window.__hostModels === 'error') throw new Error('Model service unavailable');
          return window.__hostModels;
        } return this.request('GET', path); },
        async post(path, data) { return this.request('POST', path, data); },
        async request(method, path, data) {
          const r = await window.__studioHTTP({method, path, data});
          if (r.status >= 400) throw new Error(r.body.error || 'Request failed');
          return r.body;
        },
        async download(path) { throw new Error('Not used by this fixture'); }
      };
      window.__studioDispose = window.__mountStudio(document.querySelector('#studio'), {api, host:true});
    }""", rows)
    expect(page.get_by_role('button',name='＋ New project',exact=True)).to_be_visible()


def test_workspace_counts_and_navigation(page):
    create(page,'Workspace acceptance')
    page.locator('[data-view=overview]').click()
    expect(page.get_by_role('heading',name='Good questions. Visible progress.')).to_be_visible()
    expect(page.locator('.rs-metric strong')).to_have_text(['0','0','0','0'])
    page.get_by_role('button',name='Continue learning',exact=True).click()
    expect(page.get_by_role('heading',name='Your attempt')).to_be_visible()


def test_navigation_has_groups_and_current_page(page):
    create(page,'Navigation acceptance')
    expect(page.locator('.rs-nav-group')).to_have_count(3)
    page.locator('[data-view=methods]').click()
    expect(page.locator('[data-view=methods]')).to_have_attribute('aria-current','page')
    expect(page.locator('[data-view=guide]')).not_to_have_attribute('aria-current','page')
    assert page.evaluate('document.activeElement.tagName')=='H1'


def test_focus_mode_keeps_the_attempt_and_has_exit(page):
    create(page,'Focus acceptance')
    page.locator('form[data-form=attempt] textarea').fill('Focus should preserve this draft.')
    page.get_by_role('button',name='Enter focus mode',exact=True).click()
    expect(page.locator('.rs-sidebar')).not_to_be_visible()
    expect(page.locator('.rs-aside')).not_to_be_visible()
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('Focus should preserve this draft.')
    page.get_by_role('button',name='Exit focus mode',exact=True).click()
    expect(page.locator('.rs-sidebar')).to_be_visible()


def test_jump_shortcut_and_back_preserve_draft(page):
    create(page,'Jump acceptance')
    page.locator('form[data-form=attempt] textarea').fill('A hypothesis I have not saved yet.')
    page.keyboard.press('Alt+/')
    expect(page.get_by_role('dialog',name='Find your next place.')).to_be_visible()
    page.locator('#rs-jump-query').fill('Experiments')
    page.locator('dialog [data-jump=experiments]').click()
    expect(page.locator('dialog')).to_have_count(0)
    expect(page.locator('[data-view=experiments]')).to_have_attribute('aria-current','page')
    page.locator('[data-view=guide]').click()
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('A hypothesis I have not saved yet.')


def test_jump_no_match_does_not_invent_a_result(page):
    create(page,'Search empty acceptance')
    page.get_by_role('button',name='Jump to a view or project',exact=True).click()
    page.locator('#rs-jump-query').fill('NO-SUCH-CAPABILITY-7788')
    expect(page.locator('#rs-jump-results')).to_contain_text('No matching views or projects.')
    expect(page.locator('#rs-jump-results button')).to_have_count(0)


def test_modal_escape_restores_invoking_control(page):
    create(page,'Modal acceptance')
    opener=page.get_by_role('button',name='＋ New project',exact=True)
    opener.click()
    expect(page.get_by_role('dialog',name='Create a research project')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('dialog')).to_have_count(0)
    expect(opener).to_be_focused()


def test_modal_tab_focus_does_not_escape(page):
    create(page,'Modal keyboard')
    page.get_by_role('button',name='＋ New project',exact=True).click()
    page.get_by_role('button',name='Close',exact=True).focus()
    page.keyboard.press('Tab')
    assert page.evaluate('!!document.activeElement.closest("dialog")')
    page.keyboard.press('Shift+Tab')
    assert page.evaluate('!!document.activeElement.closest("dialog")')


@pytest.mark.parametrize(('width','height'),[(1440,1050),(390,760)])
def test_dialog_is_centered_and_scrollable_in_viewport(page,width,height):
    page.set_viewport_size({'width':width,'height':height})
    page.get_by_role('button',name='How it works',exact=True).click()
    dialog=page.get_by_role('dialog',name='How Research Studio works')
    expect(dialog).to_be_visible()
    bounds=dialog.bounding_box()
    assert abs(bounds['x']+(bounds['width']/2)-(width/2))<=3
    assert abs(bounds['y']+(bounds['height']/2)-(height/2))<=3
    assert bounds['height']<=height
    expect(dialog).to_contain_text('Approve any run and inspect its result')


def test_unsubmitted_dialog_text_survives_close_and_reopen(page):
    create(page,'Dialog draft acceptance')
    page.locator('[data-view=activity]').click()
    page.get_by_role('button',name='Add a note',exact=True).click()
    page.locator('dialog [name=content]').fill('A decision that is not committed yet.')
    page.get_by_role('button',name='Close',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('kept in this tab')
    page.get_by_role('button',name='Add a note',exact=True).click()
    expect(page.locator('dialog [name=content]')).to_have_value('A decision that is not committed yet.')
    page.locator('dialog button[type=submit]').click()
    expect(page.locator('dialog')).to_have_count(0)
    page.get_by_role('button',name='Add a note',exact=True).click()
    expect(page.locator('dialog [name=content]')).to_have_value('')


def test_walkthrough_navigation_preserves_draft_without_writes(page):
    create(page,'Walkthrough practice')
    page.locator('form[data-form=attempt] textarea').fill('My private unsaved reasoning.')
    writes=[]
    page.expose_function('__recordTourWrite',lambda path: writes.append(path))
    page.evaluate("""() => {
      const original=window.__studioHTTP;
      window.__studioHTTP=async args => {
        if(args.method!=='GET') await window.__recordTourWrite(args.path);
        return original(args);
      };
    }""")
    opener=page.get_by_role('button',name='How it works',exact=True)
    opener.click()
    page.get_by_role('button',name='Start guided walkthrough',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 1 of 6')
    expect(page.get_by_role('button',name='Back',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Next',exact=True).click()
    page.get_by_role('button',name='Back',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Step 1 of 6')
    for _ in range(5):
        page.get_by_role('button',name='Next',exact=True).click()
    page.get_by_role('button',name='Finish walkthrough',exact=True).click()
    expect(opener).to_be_focused()
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('My private unsaved reasoning.')
    opener.click()
    page.get_by_role('button',name='Start guided walkthrough',exact=True).click()
    page.get_by_role('button',name='Next',exact=True).click()
    page.get_by_role('button',name='Next',exact=True).click()
    page.get_by_role('button',name='Open Evidence',exact=True).click()
    expect(page.locator('dialog')).to_have_count(0)
    expect(page.locator('[data-view=evidence]')).to_have_attribute('aria-current','page')
    page.locator('[data-view=guide]').click()
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('My private unsaved reasoning.')
    assert writes==[]


def test_project_field_help_is_keyboard_accessible_and_describes_control(page):
    page.get_by_role('button',name='＋ New project',exact=True).click()
    summary=page.locator('dialog summary').filter(has_text='Help: Research question')
    summary.focus()
    page.keyboard.press('Enter')
    help_text=page.locator('#rs-create-question-help')
    expect(help_text).to_be_visible()
    expect(help_text).to_contain_text('Changing it later makes affected reviews and approvals stale')
    expect(page.locator('dialog textarea[name=question]')).to_have_attribute('aria-describedby','rs-create-question-help')


def test_standalone_model_help_matches_auto_only_picker(page):
    create(page,'Standalone model help')
    save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    dialog=page.get_by_role('dialog',name='Choose a configured mentor model')
    expect(dialog.locator('[name=model] option')).to_have_count(1)
    expect(dialog.locator('[name=model]')).to_have_value('auto')
    dialog.locator('summary').filter(has_text='Help: Model for mentor feedback').click()
    expect(dialog.locator('#rs-feedback-model-model-help')).to_contain_text('standalone controller offers Auto only')
    expect(dialog.locator('#rs-feedback-model-model-help')).to_contain_text('cannot list KiroCrew models')


@pytest.mark.parametrize(('width','height'),[(1440,1050),(390,760)])
def test_walkthrough_fits_viewport_and_has_reachable_controls(page,tmp_path,width,height):
    page.set_viewport_size({'width':width,'height':height})
    page.get_by_role('button',name='How it works',exact=True).click()
    page.get_by_role('button',name='Start guided walkthrough',exact=True).click()
    dialog=page.get_by_role('dialog')
    bounds=dialog.bounding_box()
    assert bounds['x']>=0 and bounds['y']>=0
    assert bounds['width']<=width and bounds['height']<=height
    expect(page.get_by_role('button',name='Next',exact=True)).to_be_in_viewport()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.screenshot(path=str(tmp_path/'walkthrough.png'),full_page=True)
    page.get_by_role('button',name='Close',exact=True).click()
    if width<620:
        page.get_by_role('button',name='Open navigation',exact=True).click()
    page.get_by_role('button',name='＋ New project',exact=True).click()
    expect(page.get_by_role('dialog',name='Create a research project')).to_be_visible()
    page.locator('dialog summary').filter(has_text='Help: Research question').click()
    page.screenshot(path=str(tmp_path/'field-help.png'),full_page=True)


def test_success_notification_survives_render(page):
    create(page,'Save confirmation')
    save_attempt(page)
    expect(page.locator('.rs-toast')).to_contain_text('Saved to the research record.')
    page.get_by_role('button',name='Dismiss notification',exact=True).click()
    expect(page.locator('.rs-toast')).to_have_count(0)


def test_guided_mentor_plan_uses_selected_configured_model_without_dispatch(page):
    mount_host_models(page,[{'model_name':'auto'},{'model_name':'deepseek::flash','display_name':'<img src=x onerror="window.modelPwned=1">'},{'model_name':'','name':'legacy-model'}])
    create(page,'Mentor model choice')
    save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    dialog=page.get_by_role('dialog',name='Choose a configured mentor model')
    expect(dialog).to_be_visible()
    expect(dialog.locator('[name=model] option[value=auto]')).to_have_count(1)
    expect(dialog.locator('[name=model] option[value=legacy-model]')).to_have_count(1)
    assert page.evaluate('window.modelPwned') is None
    dialog.locator('[name=model]').select_option('deepseek::flash')
    dialog.locator('[name=tokens]').fill('8000')
    dialog.get_by_role('button',name='Review mentor plan',exact=True).click()
    plan=page.get_by_role('dialog',name='Approve this exact run?')
    expect(plan).to_contain_text('"model": "deepseek::flash"')
    expect(plan).to_contain_text('"tokens": 8000')
    plan.get_by_role('button',name='Close',exact=True).click()
    page.locator('[data-view=runs]').click()
    expect(page.get_by_text('No runs planned yet.')).to_be_visible()


def test_native_chat_entry_and_host_help_explain_privacy_limit(page):
    mount_host_models(page,[{'model_name':'auto'}])
    create(page,'Public chat guidance')
    notice=page.locator('.rs-native-chat-warning')
    expect(notice).to_have_count(1)
    expect(notice).to_be_visible()
    expect(notice).to_contain_text('may access local private files even after a simple greeting')
    expect(notice).to_contain_text('no verified per-agent file isolation')
    expect(notice).to_contain_text('Public or synthetic prompts do not isolate local files')
    expect(notice).to_contain_text('Use the Studio controls for private project work and approvals')
    warning_id=notice.get_attribute('id')
    assert warning_id
    expect(page.locator('[data-action=native]')).to_have_attribute('aria-describedby',warning_id)
    page.get_by_role('button',name='How it works',exact=True).click()
    help_notice=page.locator('dialog .rs-native-chat-warning')
    expect(help_notice).to_have_count(1)
    expect(help_notice).to_be_visible()
    expect(help_notice).to_contain_text('Public or synthetic prompts do not isolate local files')
    assert page.evaluate('''() => {
      const ids=[...document.querySelectorAll('[id]')].map(el=>el.id);
      return ids.length===new Set(ids).size;
    }''')
    page.get_by_role('button',name='Close',exact=True).click()
    expect(page.locator('.rs-native-chat-warning')).to_have_count(1)
    page.locator('[data-view=overview]').click()
    page.locator('[data-view=guide]').click()
    expect(page.locator('.rs-native-chat-warning')).to_have_attribute('id',warning_id)
    expect(page.locator('[data-action=native]')).to_have_attribute('aria-describedby',warning_id)


@pytest.mark.parametrize(('field','value'),[
    ('tokens','999'),
    ('tokens','16001'),
])
def test_guided_mentor_rejects_invalid_model_or_budget_before_plan(page,field,value):
    mount_host_models(page,[{'model_name':'deepseek-flash'}])
    create(page,'Invalid mentor plan')
    save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    dialog=page.get_by_role('dialog',name='Choose a configured mentor model')
    dialog.locator(f'[name={field}]').fill(value)
    dialog.get_by_role('button',name='Review mentor plan',exact=True).click()
    assert dialog.locator(f'[name={field}]').evaluate('(el) => !el.validity.valid')
    dialog.get_by_role('button',name='Close',exact=True).click()
    page.locator('[data-view=runs]').click()
    expect(page.get_by_text('No runs planned yet.')).to_be_visible()


@pytest.mark.parametrize(('models','message'),[([], 'no selectable models'),('error','Model service unavailable')])
def test_model_picker_refuses_empty_or_failed_roster_without_plan(page,models,message):
    mount_host_models(page,models)
    create(page,'Unavailable model roster')
    save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    dialog=page.get_by_role('dialog',name='Choose a configured mentor model')
    expect(dialog).to_contain_text(message)
    expect(dialog.get_by_role('button',name='Review mentor plan')).to_be_disabled()
    page.evaluate("window.__hostModels = [{model_name:'deepseek-flash'}]")
    dialog.get_by_role('button',name='Retry model list').click()
    expect(dialog.locator('[name=model]')).to_have_count(1)
    dialog.locator('[name=model]').select_option('deepseek-flash')
    expect(dialog.get_by_role('button',name='Review mentor plan')).to_be_enabled()


def test_model_refresh_preserves_choice_and_refuses_stale_id(page):
    mount_host_models(page,[{'model_name':'provider::A'}])
    create(page,'Model refresh')
    save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    dialog=page.get_by_role('dialog',name='Choose a configured mentor model')
    dialog.locator('[name=model]').select_option('provider::A')
    dialog.locator('[name=tokens]').fill('8000')
    page.evaluate("window.__hostModels = [{model_name:'provider::B'}]")
    dialog.get_by_role('button',name='Refresh model list').click()
    expect(dialog.get_by_role('alert')).to_contain_text('no longer advertised')
    expect(dialog.locator('[name=model]')).to_have_value('')
    expect(dialog.locator('[name=tokens]')).to_have_value('8000')
    expect(dialog.get_by_role('button',name='Review mentor plan')).to_be_disabled()
    dialog.locator('[name=tokens]').fill('9000')
    expect(dialog.get_by_role('button',name='Review mentor plan')).to_be_disabled()
    dialog.locator('[name=model]').select_option('provider::B')
    expect(dialog.get_by_role('button',name='Review mentor plan')).to_be_enabled()
    dialog.get_by_role('button',name='Review mentor plan').click()
    plan=page.get_by_role('dialog',name='Approve this exact run?')
    expect(plan).to_contain_text('"model": "provider::B"')
    expect(plan).to_contain_text('"tokens": 9000')


def test_section_drafts_do_not_cross_sections(page):
    create(page,'Section drafts')
    page.locator('[data-view=manuscript]').click()
    page.locator('form[data-form=manuscript] textarea').fill('METHODS DRAFT ONLY')
    page.locator('#manuscript-section').select_option('results')
    expect(page.locator('form[data-form=manuscript] textarea')).to_have_value('')
    page.locator('form[data-form=manuscript] textarea').fill('RESULTS DRAFT ONLY')
    page.locator('#manuscript-section').select_option('methods')
    expect(page.locator('#manuscript-section')).to_have_value('methods')
    expect(page.locator('form[data-form=manuscript] textarea')).to_have_value('METHODS DRAFT ONLY')
    page.locator('#manuscript-section').select_option('results')
    expect(page.locator('form[data-form=manuscript] textarea')).to_have_value('RESULTS DRAFT ONLY')


def test_unsaved_manuscript_preview_is_safe_and_nonmutating(page):
    create(page,'Draft preview')
    page.locator('[data-view=manuscript]').click()
    malicious='<img src=x onerror="window.previewPwned=1"> Not a published conclusion.'
    page.locator('form[data-form=manuscript] textarea').fill(malicious)
    page.get_by_role('button',name='Preview this draft',exact=True).click()
    expect(page.locator('.rs-writing-preview')).to_contain_text(malicious)
    expect(page.locator('.rs-writing-preview img')).to_have_count(0)
    assert page.evaluate('window.previewPwned') is None
    page.keyboard.press('Escape')
    page.locator('[data-view=overview]').click()
    expect(page.locator('.rs-metric strong').last).to_have_text('0')


def test_an_incomplete_form_is_named_inline_not_only_by_the_browser(page):
    """A required field left empty must be named in the page, not just by a bubble.

    The forms are ``novalidate`` and submit() focuses the first incomplete
    control and renders a persistent ``role="alert"`` message, so an invalid
    submit is visible and announced instead of relying on the browser's
    transient validation bubble (and no request is sent).
    """
    create(page,'Inline validation')
    page.locator('[data-view=evidence]').click()
    form=page.locator('form[data-form=source]')
    form.locator('button[type=submit]').click()
    message=form.locator('.rs-form-error')
    expect(message).to_be_visible()
    expect(message).to_contain_text('Not saved')
    expect(message).to_contain_text('Source title')
    expect(page.get_by_text('No sources recorded yet.')).to_be_visible()
    # typing clears the message so it does not go stale
    form.locator('[name=title]').fill('A real title')
    expect(message).to_be_hidden()


def test_record_picker_sends_real_source_links(page):
    create(page,'Record picker')
    page.locator('[data-view=evidence]').click()
    page.locator('form[data-form=source] [name=title]').fill('Inspected-source selection fixture')
    page.locator('form[data-form=source] [name=url]').fill('https://example.org/fixture')
    page.locator('form[data-form=source] button[type=submit]').click()
    page.get_by_role('button',name='Link a claim to evidence',exact=True).click()
    page.locator('dialog [name=statement]').fill('This is a provisional claim supported only by a fixture.')
    page.locator('dialog [name=limitations]').fill('This test checks link wiring, not scientific validity.')
    option=page.locator('dialog .rs-record-option').filter(has_text='Inspected-source selection fixture')
    option.locator('input').check()
    page.locator('dialog button[type=submit]').click()
    expect(page.get_by_text('1 source links · 0 execution links',exact=True)).to_be_visible()


def test_word_count_and_unsaved_recovery_export(page):
    create(page,'Draft recovery')
    page.locator('form[data-form=attempt] textarea').fill('Five words are written here')
    expect(page.locator('.rs-word-count')).to_have_text('5 words')
    # A view change makes the tab's complete draft inventory visible in the toolbar.
    page.locator('[data-view=overview]').click()
    page.get_by_role('button',name='Unsaved drafts',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('Five words are written here')
    with page.expect_download() as downloaded:
        page.get_by_role('button',name='Export private draft recovery',exact=True).click()
    assert downloaded.value.suggested_filename=='research-studio-private-drafts.json'
    payload=json.loads(downloaded.value.path().read_text())
    assert payload['private'] and payload['drafts'][0]['values']['content']=='Five words are written here'


def test_brief_revision_does_not_retarget_unsaved_attempt(page):
    create(page,'Scope-aware drafts')
    page.locator('form[data-form=attempt] textarea').fill('OLD QUESTION UNSUBMITTED DRAFT')
    page.get_by_role('button',name='Edit project details',exact=True).click()
    page.locator('dialog [name=question]').fill('A revised scientific question with different scope and outcome?')
    page.locator('dialog [name=confirm_scope]').check()
    page.locator('dialog button[type=submit]').click()
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('')
    page.get_by_role('button',name='Unsaved drafts',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('OLD QUESTION UNSUBMITTED DRAFT')


def test_library_empty_state_can_be_cleared(page):
    create(page,'Library filters')
    page.locator('[data-view=library]').click()
    page.locator('#library-query').fill('NotInTheCatalog-77777')
    expect(page.get_by_role('heading',name='No matching references')).to_be_visible()
    expect(page.locator('#library-count')).to_contain_text('0 of 30')
    page.get_by_role('button',name='Clear filters',exact=True).click()
    expect(page.locator('#library-list article')).to_have_count(30)


@pytest.mark.parametrize('width',[320,390,768,1024,1440])
def test_responsive_layout_at_supported_widths(page,width):
    create(page,'Responsive fieldwork')
    page.set_viewport_size({'width':width,'height':900})
    for view in ['overview','guide','documents','manuscript','improve','data']:
        page.locator('[data-view='+view+']').click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),view


def test_mobile_project_menu_is_explicit_and_usable(page):
    create(page,'Mobile project menu')
    page.set_viewport_size({'width':390,'height':844})
    expect(page.locator('.rs-project-box')).not_to_be_visible()
    page.get_by_role('button',name='Open navigation',exact=True).click()
    expect(page.locator('.rs-project-box')).to_be_visible()
    expect(page.locator('#project-select')).to_have_value(page.locator('#project-select').input_value())
    page.keyboard.press('Escape')
    expect(page.locator('.rs-project-box')).not_to_be_visible()


def test_reduced_motion_removes_pulsing_and_transitions(page):
    page.emulate_media(reduced_motion='reduce')
    create(page,'Reduced motion')
    duration=page.locator('.rs-btn.primary').first.evaluate('el=>getComputedStyle(el).transitionDuration')
    assert duration=='0s'


def test_important_controls_meet_minimum_size(page):
    create(page,'Target sizes')
    for selector in ['.rs-nav button','.rs-btn','.rs-icon-btn']:
        for box in page.locator(selector).evaluate_all('els=>els.filter(e=>e.checkVisibility()).map(e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}))'):
            assert box['w']>=24 and box['h']>=24,(selector,box)


def test_no_duplicate_ids_across_page_and_dialog(page):
    create(page,'Form labels')
    page.locator('[data-view=evidence]').click()
    page.get_by_role('button',name='＋ New project',exact=True).click()
    ids=page.locator('[id]').evaluate_all('els=>els.map(e=>e.id)')
    assert len(ids)==len(set(ids))
    assert page.get_by_label('Project name',exact=True).count()==1


def test_busy_submission_cannot_be_repeated(page):
    create(page,'Pending request')
    page.evaluate("""() => {const original=window.__studioHTTP;window.commandCount=0;window.__studioHTTP=async args=>{if(args.path.endsWith('/command')){window.commandCount++;await new Promise(r=>setTimeout(r,900));}return original(args);};}""")
    page.locator('form[data-form=attempt] textarea').fill('A sufficiently detailed attempt for this test.')
    page.get_by_role('button',name='Save my attempt',exact=True).click()
    expect(page.get_by_role('button',name='Save my attempt',exact=True)).to_be_disabled()
    expect(page.locator('.rs-busy')).to_contain_text('Working with the controller')
    expect(page.get_by_role('button',name='Save my attempt',exact=True)).to_be_enabled(timeout=5000)
    assert page.evaluate('window.commandCount')==1


def test_help_describes_real_limits_and_auto_theme(page):
    create(page,'Help and appearance')
    page.get_by_role('button',name='Open workspace help',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('No research drafts are put in browser storage.')
    page.get_by_role('button',name='Follow the system appearance',exact=True).click()
    expect(page.locator('#studio')).to_have_attribute('data-appearance','auto')


def test_appearance_toggle_publishes_the_explicit_choice(page):
    """The selected mode must stay published, not only resolved at boot.

    studio.css styles the host-independent explicit palettes from
    ``[data-appearance=light|dark]``; writing that attribute only at boot meant an
    explicit choice never applied, and returning to Auto kept the explicit palette.
    """
    create(page,'Appearance toggle')
    studio=page.locator('#studio')
    expect(studio).to_have_attribute('data-appearance','auto')
    page.get_by_role('button',name='Change appearance',exact=True).click()
    chosen=page.evaluate("document.querySelector('#studio').dataset.theme")
    assert chosen in ('light','dark')
    expect(studio).to_have_attribute('data-appearance',chosen)
    page.get_by_role('button',name='Open workspace help',exact=True).click()
    page.get_by_role('button',name='Follow the system appearance',exact=True).click()
    expect(studio).to_have_attribute('data-appearance','auto')


def test_boot_connection_error_is_retryable_not_a_fake_project(page):
    page.evaluate("""() => {
      window.__studioDispose(); window.failOpening=true;
      const api={get:async path=>{if(window.failOpening)throw new Error('Fixture connection is unavailable');const r=await window.__studioHTTP({method:'GET',path});return r.body;}};
      window.__studioDispose=window.__mountStudio(document.querySelector('#studio'),{api});
    }""")
    expect(page.get_by_role('heading',name='Connection needs attention')).to_be_visible()
    expect(page.locator('[data-form=attempt]')).to_have_count(0)
    page.evaluate('window.failOpening=false')
    page.get_by_role('button',name='Retry connection',exact=True).click()
    expect(page.get_by_role('heading',name='Connection needs attention')).to_have_count(0)


def test_focus_contrast_with_a_host_dark_accent(page):
    create(page,'Host token contrast')
    page.evaluate("document.querySelector('#studio').style.setProperty('--accent','#432278')")
    page.locator('[data-view=overview]').click()
    colors=page.locator('.rs-btn.primary').first.evaluate('el=>[getComputedStyle(el).color,getComputedStyle(el).backgroundColor]')
    import re
    def l(c):
        values=[float(v)/255 for v in re.findall(r'[\d.]+',c)[:3]]
        return sum(a*b for a,b in zip([v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values],[.2126,.7152,.0722]))
    low,high=sorted(map(l,colors));assert (high+.05)/(low+.05)>=4.5


def test_delayed_theme_css_recomputes_accent_without_losing_draft(page):
    create(page,'Late stylesheet')
    page.locator('form[data-form=attempt] textarea').fill('Keep this personal attempt through stylesheet readiness.')
    page.evaluate("""() => {const root=document.querySelector('#studio');root.style.setProperty('--accent','#f2df80');root.dispatchEvent(new Event('rs:presentation-ready'));}""")
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('Keep this personal attempt through stylesheet readiness.')
    assert page.locator('#studio').evaluate("e=>e.style.getPropertyValue('--rs-on-accent')")=='#000000'


def test_stylesheet_failure_is_visible_and_preserves_attempt(page):
    create(page,'Failed stylesheet')
    page.locator('form[data-form=attempt] textarea').fill('Keep the draft when presentation fails.')
    page.evaluate("document.querySelector('#studio').dispatchEvent(new Event('rs:presentation-failed'))")
    expect(page.locator('.rs-error')).to_contain_text('stylesheet could not load')
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('Keep the draft when presentation fails.')


def test_stylesheet_failure_during_boot_is_not_lost(page):
    page.evaluate("""() => {
      window.__studioDispose();
      const api={get:async path=>{await new Promise(r=>setTimeout(r,180));const r=await window.__studioHTTP({method:'GET',path});return r.body;}};
      window.__studioDispose=window.__mountStudio(document.querySelector('#studio'),{api});
      document.querySelector('#studio').dispatchEvent(new Event('rs:presentation-failed'));
    }""")
    expect(page.locator('.rs-loading-card')).to_have_count(0,timeout=8000)
    expect(page.locator('.rs-error')).to_contain_text('stylesheet could not load')
    page.evaluate("document.querySelector('#studio').dispatchEvent(new Event('rs:presentation-ready'))")
    expect(page.locator('.rs-error')).to_have_count(0)


def test_successful_project_erasure_clears_its_tab_drafts(page):
    title='Erase project and local drafts'
    create(page,title)
    page.locator('form[data-form=attempt] textarea').fill('PRIVATE DRAFT TO CLEAR WITH THIS PROJECT')
    page.locator('[data-view=data]').click()
    expect(page.get_by_role('button',name='Unsaved drafts',exact=True)).to_be_visible()
    page.locator('[data-action=archive-project]').click()
    page.locator('dialog [name=reason]').fill('Disposable project; ready for verified local erasure.')
    page.locator('dialog button[type=submit]').click()
    page.locator('[data-action=delete-preview]').click()
    page.locator('dialog [name=confirm_title]').fill(title)
    page.locator('dialog [name=confirm]').check()
    page.locator('dialog button[type=submit]').click()
    expect(page.locator('#project-select option').filter(has_text=title)).to_have_count(0)
    expect(page.get_by_role('button',name='Unsaved drafts',exact=True)).to_have_count(0)
    expect(page.locator('.rs-toast')).to_contain_text('related drafts were cleared')
