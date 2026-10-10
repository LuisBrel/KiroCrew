"""New views: real backend over the declared HTTP bridge; no live model is claimed."""
import re
from playwright.sync_api import expect
from tests.test_browser import browser, live_server, page, create, mount_page


def test_practice_teach_attempt_check_and_preserve(page):
    create(page,'Foundations interaction')
    page.locator('[data-view=practice]').click()
    expect(page.get_by_role('heading',name='Build the next capability.')).to_be_visible()
    page.get_by_role('button',name='Start a new task',exact=True).click()
    expect(page.get_by_role('heading',name='Your current practice')).to_be_visible()
    text=page.locator('.rs-reading').inner_text()
    a,b,c=map(int,re.findall(r'\d+',text))
    page.locator('form[data-form=practice-answer] [name=answer]').fill(str(a+b*c))
    page.locator('[name=reasoning]').fill(f'I multiply {b} by {c} first, then add {a}. I verify by expanding the multiplication.')
    page.get_by_role('button',name='Submit my attempt',exact=True).click()
    expect(page.get_by_text('Limited check passed',exact=True)).to_be_visible()
    expect(page.get_by_text('No assistance declared',exact=True)).to_be_visible()
    mount_page(page);page.locator('[data-view=practice]').click()
    expect(page.get_by_text('Limited check passed',exact=True)).to_be_visible()


def test_practice_solution_retains_assistance(page):
    create(page,'Assisted practice')
    page.locator('[data-view=practice]').click()
    page.get_by_role('button',name='Start a new task',exact=True).click()
    page.get_by_role('button',name='Show solution; record assistance',exact=True).click()
    expect(page.get_by_text('Assistance on this task:',exact=False)).to_contain_text('solution')
    page.get_by_role('button',name='Read the worked example',exact=True).click()
    expect(page.locator('main')).to_contain_text('worked_example')


def test_quote_offsets_are_code_points_not_utf16_units(page):
    """An exactly-copied passage must record on a page holding a non-BMP character.

    Observed: the UI located the passage with String.indexOf/length (UTF-16 code
    units) while the controller validates Unicode code points, so on a page with an
    emoji -- or a mathematical alphanumeric such as the italic n used in
    statistical writing -- every later offset was shifted and the exact quotation
    was refused with quote_mismatch. The explicit-offset fallback had the same
    defect, so there was no workaround.
    """
    create(page,'Non-BMP page')
    page.locator('[data-view=evidence]').click()
    page.locator('[name=title]').fill('Page with an emoji')
    page.locator('[name=url]').fill('https://example.org/emoji')
    page.locator('form[data-form=source] button[type=submit]').click()
    page.locator('[data-view=documents]').click()
    page.locator('#docfile').set_input_files({'name':'emoji-page.txt','mimeType':'text/plain',
        'buffer':'\U0001F600 The measured mean is 4.0. The scope is narrow.\n'.encode()})
    page.locator('[name=rights]').fill('Operator-authored synthetic page created for this test.')
    page.get_by_role('button',name='Import locally',exact=True).click()
    expect(page.get_by_text('emoji-page.txt',exact=True)).to_be_visible()
    page.get_by_role('button',name='Read and select a passage',exact=True).click()
    expect(page.locator('.rs-document-text')).to_contain_text('measured mean')
    page.locator('[name=quote]').fill('The measured mean is 4.0.')
    page.locator('[name=interpretation]').fill('Synthetic reproduction of the offset-domain defect.')
    page.locator('form[data-form=document-quote] button[type=submit]').click()
    expect(page.get_by_role('alert')).to_have_count(0)
    expect(page.locator('main')).to_contain_text('characters 2\u201327')
    mount_page(page);page.locator('[data-view=documents]').click()
    expect(page.locator('main')).to_contain_text('The measured mean is 4.0.')


def test_document_exact_page_quote_and_reading_is_not_import(page):
    create(page,'Document browser')
    page.locator('[data-view=evidence]').click()
    page.locator('[name=title]').fill('Authorized test document')
    page.locator('[name=url]').fill('https://example.org/authorized')
    page.locator('form[data-form=source] button[type=submit]').click()
    page.locator('[data-view=documents]').click()
    expect(page.get_by_role('heading',name='Import authorized material')).to_be_visible()
    page.locator('#docfile').set_input_files({'name':'material.txt','mimeType':'text/plain','buffer':b'The test set was not used to estimate preprocessing parameters.\nThis is a testing fixture.'})
    page.locator('[name=rights]').fill('Original test fixture created by the test author; permitted for this test.')
    page.get_by_role('button',name='Import locally',exact=True).click()
    expect(page.get_by_text('material.txt',exact=True)).to_be_visible()
    page.get_by_role('button',name='Read and select a passage',exact=True).click()
    expect(page.locator('.rs-document-text')).to_contain_text('test set was not used')
    page.locator('[name=quote]').fill('The test set was not used to estimate preprocessing parameters.')
    page.locator('[name=interpretation]').fill('This records the protocol statement; it does not independently verify the implementation.')
    page.locator('form[data-form=document-quote] button[type=submit]').click()
    expect(page.get_by_role('alert')).to_have_count(0)
    page.locator('[data-view=evidence]').click()
    expect(page.locator('main')).to_contain_text('test set was not used')


def test_method_pack_is_visible(page):
    create(page,'Method browser');page.locator('[data-view=methods]').click()
    page.get_by_role('button',name='Read the complete method pack',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('preprocessing')


def test_iris_real_run_is_available(page):
    create(page,'Iris browser');page.locator('[data-view=experiments]').click()
    page.get_by_role('button',name='Plan the Iris study',exact=True).click()
    page.locator('form[data-form=iris] button[type=submit]').click()
    expect(page.get_by_role('heading',name='Approve this exact run?')).to_be_visible()
    page.locator('dialog [name=confirm]').check()
    page.get_by_role('button',name='Approve and start',exact=True).click()
    expect(page.get_by_text('completed',exact=True)).to_be_visible(timeout=15000)
    page.locator('[data-view=experiments]').click()
    page.get_by_role('button',name='Inspect complete execution',exact=True).click()
    expect(page.locator('dialog')).to_contain_text('dataset_provenance')


def test_archive_restore_and_explicit_erasure(page):
    create(page,'Erase browser project');page.locator('[data-view=data]').click()
    page.locator('[data-action=archive-project]').click()
    page.locator('dialog [name=reason]').fill('The project is a disposable interaction fixture.')
    page.locator('dialog button[type=submit]').click()
    expect(page.locator('[data-action=restore-project]')).to_be_visible()
    page.locator('[data-action=restore-project]').click()
    expect(page.locator('[data-action=archive-project]')).to_be_visible()
    page.locator('[data-action=archive-project]').click()
    page.locator('dialog [name=reason]').fill('Ready for a deliberately confirmed local erasure.')
    page.locator('dialog button[type=submit]').click()
    page.locator('[data-action=delete-preview]').click()
    page.locator('dialog [name=confirm_title]').fill('Erase browser project')
    page.locator('dialog [name=confirm]').check()
    page.locator('dialog button[type=submit]').click()
    expect(page.locator('#project-select option').filter(has_text='Erase browser project')).to_have_count(0)


def test_new_view_drafts_are_scoped_by_module(page):
    create(page,'Practice draft isolation');page.locator('[data-view=practice]').click()
    page.locator('[name=override_reason]').fill('DRAFT ONLY FOR ARITHMETIC')
    page.locator('#practice-module').select_option('fractions')
    expect(page.locator('[name=override_reason]')).to_have_value('')
    page.locator('#practice-module').select_option('arithmetic')
    expect(page.locator('[name=override_reason]')).to_have_value('DRAFT ONLY FOR ARITHMETIC')


def test_new_view_navigation_mobile_and_no_errors(page):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    create(page,'New navigation');page.set_viewport_size({'width':390,'height':844})
    for view in ['practice','documents','data','improve']:
        page.locator('[data-view='+view+']').click()
        expect(page.get_by_role('alert')).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert errors==[]
