"""Exercise local Find through the shipped Study view and its real keyboard handlers."""
from pytest import importorskip

expect = importorskip('playwright.sync_api').expect


LESSON_ROUTE = '#/math-analysis/unit-1/sec-1-2/study'
PANE = '.lh-study-pane[data-pane="lesson"]'
BAR = '.lh-lesson-find'


def open_study(harness, **kwargs):
    h = harness(**kwargs)
    page = h.open({'fixtures': ['shell', 'reader']}, LESSON_ROUTE)
    expect(page.locator(PANE)).to_be_visible()
    return page


def current_match(page):
    return page.evaluate("[...CSS.highlights.get('lh-lesson-find-current')][0].toString()")


def test_lesson_find_navigates_visible_literal_matches_without_course_search(harness):
    page = open_study(harness)
    page.evaluate('''(pane) => {
      document.querySelector(pane).insertAdjacentHTML('afterbegin', `
        <p>Test <strong>phrase</strong>; C++</p>
        <p>TEST phrase; C++</p>
        <details id="find-details"><summary>More</summary><p>test phrase; C++</p></details>
        <p hidden>Test phrase; C++</p><p style="display: none">Test phrase; C++</p>
        <p>Different trailing test</p><p>phrase at a new paragraph.</p>`);
      document.querySelector('.lh-study-side').insertAdjacentHTML('afterbegin', '<p>Test phrase; C++</p>');
    }''', PANE)
    trigger = page.get_by_role('button', name='Find in lesson')
    global_search = page.locator('.lh-search input')
    reader = page.locator('#lh-panel-study .lh-reader')
    reader.evaluate('el => el.focus({preventScroll: true})')
    page.evaluate('window.scrollTo(0, 0)')
    before = reader.bounding_box()
    expect(page.locator(BAR)).to_be_hidden()
    assert trigger.inner_text() == ''
    page.keyboard.press('Meta+f')
    bar = page.locator(BAR)
    field = bar.get_by_role('searchbox')
    status = bar.get_by_role('status')
    expect(field).to_be_focused()
    assert reader.bounding_box() == before
    toolbar = page.locator('.lh-topbar').bounding_box()
    assert bar.bounding_box()['y'] >= toolbar['y'] + toolbar['height']
    field.fill('  test   phrase  ')
    expect(status).to_have_text('1 of 2')
    assert current_match(page) == 'Test phrase'
    assert page.evaluate("CSS.highlights.get('lh-lesson-find').size") == 1
    assert page.locator(f'{PANE} strong').first.inner_text() == 'phrase'
    field.press('Enter')
    expect(status).to_have_text('2 of 2')
    assert current_match(page) == 'TEST phrase'
    field.press('Enter')
    expect(status).to_have_text('1 of 2')
    field.press('Shift+Enter')
    expect(status).to_have_text('2 of 2')
    bar.get_by_role('button', name='Previous match').click()
    expect(status).to_have_text('1 of 2')

    field.fill('C++')
    expect(status).to_have_text('1 of 2')
    page.locator('#find-details summary').click()
    expect(status).to_have_text('1 of 3')
    field.fill('[missing.*]')
    expect(status).to_have_text('No matches')
    expect(bar.get_by_role('button', name='Next match')).to_be_disabled()
    field.press('Escape')
    expect(bar).to_be_hidden()
    expect(reader).to_be_focused()
    expect(global_search).to_have_value('')
    assert page.evaluate('location.hash') == LESSON_ROUTE
    assert page.evaluate("window.__lhApi.calls.every(call => !call.path.includes('/search-guide?'))")
    assert page.evaluate("!CSS.highlights.has('lh-lesson-find-current') && !CSS.highlights.has('lh-lesson-find')")


def test_find_resets_on_study_pane_and_lesson_changes_and_preserves_shortcuts_elsewhere(harness):
    page = open_study(harness)
    bar = page.locator(BAR)
    field = bar.get_by_role('searchbox')
    trigger = page.get_by_role('button', name='Find in lesson')
    trigger.focus()
    page.keyboard.press('Control+f')
    field.fill('series')
    expect(bar.get_by_role('status')).to_contain_text(' of ')

    worked = page.get_by_role('tab', name='Worked examples')
    worked.click()
    expect(bar).to_be_hidden()
    page.evaluate("document.querySelector('.lh-study-pane[data-pane=worked]').append('WorkedPaneOnly')")
    trigger.click()
    expect(field).to_have_value('')
    field.fill('WorkedPaneOnly')
    expect(bar.get_by_role('status')).to_have_text('1 of 1')

    page.evaluate("location.hash = '#/math-analysis/unit-1/sec-1-1/study'")
    expect(bar).to_be_hidden()
    expect(page.locator(PANE)).to_be_visible()
    trigger.click()
    expect(field).to_have_value('')
    field.fill('WorkedPaneOnly')
    expect(bar.get_by_role('status')).to_have_text('No matches')

    # Modal and host controls keep their own shortcuts even with Study open.
    assert page.evaluate('''() => {
      const dialog = document.createElement('dialog');
      dialog.append(document.createElement('button'));
      document.body.append(dialog);
      dialog.showModal();
      const allowed = dialog.firstChild.dispatchEvent(new KeyboardEvent('keydown', {key: 'f', metaKey: true, bubbles: true, cancelable: true}));
      dialog.close();
      dialog.remove();
      const host = document.createElement('button');
      document.body.append(host);
      host.focus();
      return allowed && host.dispatchEvent(new KeyboardEvent('keydown', {key: 'f', ctrlKey: true, bubbles: true, cancelable: true}));
    }''')
    page.get_by_role('tab', name='Home').click()
    expect(bar).to_be_hidden()
    assert page.get_by_role('tab', name='Home').evaluate('''tab => tab.dispatchEvent(
      new KeyboardEvent('keydown', {key: 'f', ctrlKey: true, bubbles: true, cancelable: true}))''')


def test_narrow_find_stays_visible_at_the_match_and_escape_respects_focus_mode(harness):
    page = open_study(harness, viewport=(320, 750), is_mobile=True, has_touch=True, color_scheme='dark')
    search = page.locator('.lh-search').bounding_box()
    study_actions = page.locator('.lh-study-top-actions').bounding_box()
    assert study_actions['y'] >= search['y'] + search['height']
    assert study_actions['x'] + study_actions['width'] <= 320
    page.evaluate('''(pane) => {
      const body = document.querySelector(pane);
      for (let i = 0; i < 20; i++) body.append(Object.assign(document.createElement('p'), {textContent: 'Sample text'}));
      body.append(Object.assign(document.createElement('p'), {textContent: 'A distant unique target'}));
    }''', PANE)
    page.locator('.lh-focus-toggle').click()
    page.keyboard.press('Meta+f')
    bar = page.locator(BAR)
    field = bar.get_by_role('searchbox')
    field.fill('distant unique target')
    expect(bar.get_by_role('status')).to_have_text('1 of 1')
    assert page.evaluate('''() => {
      const box = document.querySelector('.lh-lesson-find-box').getBoundingClientRect();
      const active = [...CSS.highlights.get('lh-lesson-find-current')][0].getBoundingClientRect();
      return box.top >= 0 && box.left >= 0 && box.right <= innerWidth && active.top >= box.bottom && active.bottom <= innerHeight;
    }''')
    for button in bar.get_by_role('button').all():
        assert button.bounding_box()['height'] >= 44
    field.press('Escape')
    expect(bar).to_be_hidden()
    expect(page.locator('.lh-shell')).to_have_attribute('data-focus', 'true')
    expect(page.locator('#lh-panel-study')).to_be_focused()
    page.keyboard.press('Escape')
    expect(page.locator('.lh-shell')).to_have_attribute('data-focus', 'false')


def test_embedded_reader_highlights_the_current_match_without_the_custom_highlight_api(harness):
    h = harness()
    h.page.add_init_script("Object.defineProperty(window, 'Highlight', {value: undefined})")
    page = h.open({'fixtures': ['shell', 'reader'], 'mode': 'host'}, LESSON_ROUTE)
    expect(page.locator(PANE)).to_be_visible()
    body_shortcut = '''() => document.body.dispatchEvent(new KeyboardEvent('keydown',
      {key: 'f', metaKey: true, bubbles: true, cancelable: true}))'''
    assert page.evaluate(body_shortcut)
    page.locator(f'{PANE} [data-atom="summary"]').click()
    assert not page.evaluate(body_shortcut)

    bar = page.locator(BAR)
    field = bar.get_by_role('searchbox')
    highlight = page.locator('.lh-lesson-find-fallback span').first
    field.fill('geometric series')
    expect(bar.get_by_role('status')).to_have_text('1 of 4')
    expect(field).to_be_focused()
    expect(highlight).to_be_visible()
    first = highlight.bounding_box()
    field.press('Enter')
    expect(bar.get_by_role('status')).to_have_text('2 of 4')
    expect(highlight).to_be_visible()
    assert highlight.bounding_box() != first
    bar.get_by_role('button', name='Close lesson find').click()
    expect(bar).to_be_hidden()
    expect(highlight).to_have_count(0)
