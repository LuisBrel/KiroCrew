"""Phone, tablet and embedded-pane layout contracts for Learning Hub."""

import pytest


FIXTURES = {'fixtures': ['shell', 'degree', 'german-b2', 'practice', 'reader', 'exam-plan']}
VIEWS = [
    ('home', 'Home'),
    ('degree', 'Degree'),
    ('paths', 'Career paths'),
    ('modules', 'Modules'),
    ('study', 'Study'),
    ('tutor', 'Tutor'),
    ('projects', 'Projects'),
    ('practice', 'Practice'),
    ('exam-prep', 'Exam prep'),
    ('progress', 'Progress'),
    ('library', 'Library'),
    ('studio', 'Content studio'),
    ('notes', 'Notes'),
    ('sources', 'Sources'),
    ('owner', 'Owner tools'),
]


def open_drawer(page):
    page.locator('.lh-mobile-toggle').click()
    page.wait_for_function(
        "getComputedStyle(document.querySelector('.lh-sidebar')).transform === 'matrix(1, 0, 0, 1, 0, 0)'"
    )


def test_phone_shell_is_compact_and_the_drawer_exposes_every_mode(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]')

    topbar = page.locator('.lh-topbar').bounding_box()
    title = page.locator('h1.lh-title').bounding_box()
    assert topbar and topbar['height'] <= 60
    assert title and title['y'] < 140
    assert page.locator('.lh-sidebar').get_attribute('inert') == ''
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')

    open_drawer(page)
    drawer = page.locator('.lh-sidebar')
    modes = page.locator('.lh-mobile-modes button')
    assert modes.count() == len(VIEWS)
    assert modes.all_inner_texts() == [label for _, label in VIEWS]
    assert drawer.get_attribute('inert') is None
    for button in modes.all():
        box = button.bounding_box()
        assert box and box['height'] >= 44

    drawer.get_by_role('button', name='Progress', exact=True).click()
    page.wait_for_selector('.lh-panel[data-view="progress"]:not([hidden])')
    assert page.locator('.lh-shell').get_attribute('data-nav-open') == 'false'
    assert page.locator('.lh-sidebar').get_attribute('inert') == ''
    assert page.locator('h1.lh-title').inner_text() == 'Mathematics: Analysis'
    assert page.evaluate('document.activeElement.className') == 'lh-title'
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    assert h.non_file_requests() == [] and h.app_errors() == []


def test_embedded_phone_drawer_clears_the_host_chrome(harness):
    h = harness(viewport=(402, 874), is_mobile=True, has_touch=True)
    page = h.open({'mode': 'host', **FIXTURES}, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]')
    assert page.locator('.lh-app').get_attribute('data-embedded') == 'true'
    page.locator('.lh-app').evaluate(
        "el => { el.parentElement.style.paddingLeft = '120px'; }"
    )
    page.wait_for_function(
        "getComputedStyle(document.querySelector('.lh-app')).getPropertyValue('--lh-host-left').trim() === '120px'"
    )

    open_drawer(page)
    drawer = page.locator('.lh-sidebar')
    drawer_box = drawer.bounding_box()
    close = drawer.get_by_role('button', name='Close course navigation')
    close_box = close.bounding_box()
    assert drawer_box and drawer_box['y'] >= 100
    assert drawer_box['x'] >= 120
    assert close_box and close_box['y'] >= 100

    close.click()
    page.wait_for_function(
        "document.querySelector('.lh-shell').getAttribute('data-nav-open') === 'false'"
    )
    assert page.locator('.lh-sidebar').get_attribute('inert') == ''
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('viewport', [(390, 844), (810, 1080)])
def test_every_learning_mode_opens_without_horizontal_overflow(harness, viewport):
    h = harness(viewport=viewport, is_mobile=viewport[0] < 600, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]')

    for view, label in VIEWS:
        open_drawer(page)
        page.locator('.lh-mobile-modes').get_by_role('button', name=label, exact=True).click()
        page.wait_for_selector(f'.lh-panel[data-view="{view}"]:not([hidden])')
        assert page.locator('.lh-shell').get_attribute('data-nav-open') == 'false'
        assert page.locator('.lh-sidebar').get_attribute('inert') == ''
        assert page.evaluate(
            'document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1'
        ), view
        assert page.locator(f'.lh-panel[data-view="{view}"]').evaluate(
            'el => el.scrollWidth <= el.clientWidth + 1'
        ), view
        if view == 'tutor':
            page.locator('#lh-panel-tutor [data-part="guided-study-button"]').click()
            page.wait_for_selector('#lh-panel-tutor [data-part="guided-tutor"] [data-part="journey-stage"]')
            assert page.locator(f'.lh-panel[data-view="{view}"]').evaluate(
                'el => el.scrollWidth <= el.clientWidth + 1'
            ), 'tutor guided study'
            body = page.locator('#lh-panel-tutor [data-part="guided-tutor"] .lh-journey-main').bounding_box()
            rail = page.locator('#lh-panel-tutor [data-part="guided-tutor"] .lh-journey-side').bounding_box()
            assert body and rail
            if abs(body['x'] - rail['x']) <= 1:
                assert rail['y'] < body['y'], 'single-column Guided Study keeps the phase map above the work'
            assert page.locator('#lh-panel-tutor textarea').is_visible()
    assert h.non_file_requests() == [] and h.app_errors(allow_missing=('/media/geometric-series-intro/video',)) == []


def test_home_uses_bento_columns_on_desktop_and_compact_metrics_on_a_phone(harness):
    desktop = harness(viewport=(1440, 1000))
    page = desktop.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="german-b2"][data-state="ready"]')
    career = page.locator('[data-part="career-status"]').bounding_box()
    next_step = page.locator('[data-part="next"]').bounding_box()
    german = page.locator('[data-part="german-b2"]').bounding_box()
    assert career and next_step and german
    assert career['width'] > next_step['width'] + german['width'] - 4
    assert abs(next_step['y'] - german['y']) <= 2
    assert next_step['x'] < german['x']

    phone = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = phone.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="german-b2"][data-state="ready"]')
    for sel in ('[data-part="progress"] .lh-stats > *', '.lh-german-grid > *'):
        boxes = page.locator(sel).evaluate_all(
            "els => els.slice(0, 2).map(e => { const r = e.getBoundingClientRect(); return {x: r.x, y: r.y}; })"
        )
        assert len(boxes) == 2 and abs(boxes[0]['y'] - boxes[1]['y']) <= 2 and boxes[0]['x'] < boxes[1]['x'], (sel, boxes)


def test_phone_dialog_is_a_bounded_bottom_sheet(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]')
    open_drawer(page)
    page.locator('.lh-sidebar').get_by_role('button', name='Change course').click()
    dialog = page.locator('dialog.lh-dialog[open]')
    dialog.wait_for()
    box = dialog.bounding_box()
    assert box
    assert 0 <= box['x'] and box['width'] <= 390
    assert box['y'] >= 844 * 0.3 and abs(box['y'] + box['height'] - 844) <= 1
    assert box['height'] <= 844
    cancel = dialog.get_by_role('button', name='Cancel')
    cancel_box = cancel.bounding_box()
    assert cancel_box and cancel_box['height'] >= 44 and cancel_box['width'] >= 330
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    assert h.non_file_requests() == [] and h.app_errors() == []


def test_tutor_settings_popover_stays_inside_the_phone_viewport(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis/-/-/tutor')
    page.get_by_role('button', name='Tutor settings').click()
    pop = page.locator('[data-part="tutor-settings"]')
    pop.wait_for()
    box = pop.bounding_box()
    assert box
    assert box['x'] >= 0 and box['x'] + box['width'] <= 390
    assert box['y'] >= 0 and box['y'] + box['height'] <= 844
    assert pop.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    page.keyboard.press('Escape')
    assert not pop.is_visible()
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('viewport', [(402, 874), (810, 1080)])
def test_touch_text_fields_use_sixteen_pixel_text(harness, viewport):
    h = harness(viewport=viewport, is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="progress-line"]')
    sizes = page.locator(
        '.lh-app input:not([type="radio"]):not([type="checkbox"]):not([type="range"]):not([type="color"]), '
        '.lh-app textarea, .lh-app select'
    ).evaluate_all(
        "els => els.filter(el => el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0 && "
        "getComputedStyle(el).display !== 'none').map(el => parseFloat(getComputedStyle(el).fontSize))"
    )
    assert sizes and min(sizes) >= 16
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('viewport', [(402, 874), (810, 1080)])
def test_touch_tutor_composer_keeps_field_and_control_floor(harness, viewport):
    h = harness(viewport=viewport, is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis/-/-/tutor')
    page.wait_for_selector('#lh-panel-tutor[data-state="ready"]')
    field = page.locator('.lh-composer-input')
    field.wait_for()
    assert field.evaluate('el => parseFloat(getComputedStyle(el).fontSize)') >= 16
    for name in ('Send message', 'Study full screen'):
        box = page.get_by_role('button', name=name).bounding_box()
        assert box and box['height'] >= 44, name
    options = page.get_by_role('button', name='Options', exact=True)
    controls = page
    if options.is_visible():
        assert options.bounding_box()['height'] >= 44
        options.click()
        controls = page.get_by_role('dialog', name='Reply options')
    for name in ('Tutor model: Course default', 'Tutor mode: Auto'):
        box = controls.get_by_role('button', name=name).bounding_box()
        assert box and box['height'] >= 44, name
    assert h.non_file_requests() == [] and h.app_errors() == []


def test_quiz_dialog_is_bounded_and_scrollable_on_a_phone(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.open({'fixtures': ['shell', 'practice']}, '#/math-analysis/unit-1/sec-1-3/practice')
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
    dialog = page.locator('dialog.lh-quiz-dialog[open]')
    dialog.wait_for()
    box = dialog.bounding_box()
    assert box
    assert box['x'] >= 0 and box['x'] + box['width'] <= 390
    assert box['y'] >= 0 and abs(box['y'] + box['height'] - 844) <= 1
    assert dialog.evaluate('el => el.scrollHeight >= el.clientHeight')
    assert dialog.get_by_role('button', name='Check answer').is_visible()
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('viewport,theme', [
    ((390, 844), 'light'), ((390, 844), 'dark'), ((1280, 800), 'light'),
])
def test_practice_dialog_close_order(harness, viewport, theme):
    mobile = viewport[0] == 390
    h = harness(viewport=viewport, color_scheme=theme, is_mobile=mobile, has_touch=mobile)
    page = h.open(FIXTURES, '#/math-analysis/unit-1/sec-1-3/practice')
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')

    def assert_action_order(dialog, action):
        close = dialog.get_by_role('button', name='Close', exact=True).bounding_box()
        primary = action.bounding_box()
        assert close and primary
        if mobile:
            assert close['y'] >= primary['y'] + primary['height'] - 1
            assert close['height'] >= 44
            assert close['width'] == pytest.approx(primary['width'], abs=1)
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        else:
            assert close['x'] + close['width'] <= primary['x'] + 1
            assert close['y'] == pytest.approx(primary['y'], abs=1)

    page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
    quiz = page.locator('dialog.lh-quiz-dialog[open]')
    quiz.wait_for()
    assert_action_order(quiz, quiz.get_by_role('button', name='Check answer'))
    page.keyboard.press('Escape')
    quiz.wait_for(state='detached')

    page.locator('[data-part="flashcards-scopes"] button[data-scope="section"]').click()
    cards = page.locator('dialog.lh-cards-dialog[open]')
    cards.get_by_role('button', name='Show answer').click()
    ratings = cards.locator('.lh-rate')
    assert_action_order(cards, ratings)
    buttons = [b.bounding_box() for b in ratings.get_by_role('button').all()]
    assert len(buttons) == 4 and all(buttons)
    if mobile:
        top_left, top_right, bottom_left, bottom_right = buttons
        assert top_left['y'] == top_right['y'] < bottom_left['y'] == bottom_right['y']
        assert top_left['x'] == bottom_left['x'] < top_right['x'] == bottom_right['x']
    else:
        assert all(b['y'] == buttons[0]['y'] for b in buttons)
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('viewport,theme', [
    ((390, 844), 'light'), ((390, 844), 'dark'), ((1280, 800), 'light'),
])
def test_sidebar_only_views_update_drawer_indicator(harness, viewport, theme):
    mobile = viewport[0] == 390
    h = harness(viewport=viewport, color_scheme=theme, is_mobile=mobile, has_touch=mobile)
    route = '#/math-analysis/unit-1/sec-1-1/'
    page = h.open(FIXTURES, route + 'owner')
    base = page.url.split('#')[0]
    toggle = page.locator('.lh-mobile-toggle')
    selected = page.locator('.lh-tabs button:is(.active, [aria-current="page"], [aria-selected="true"])')

    for view in ('owner', 'notes', 'sources'):
        if view != 'owner':
            page.goto(base + route + view)
        page.wait_for_selector(f'#lh-panel-{view}[data-state="ready"]')
        assert selected.count() == 0
        for nav in ('.lh-side-links', '.lh-mobile-modes'):
            assert page.locator(f'{nav} button[aria-current="page"]').get_attribute('data-view') == view
        if mobile:
            assert toggle.get_attribute('data-subview-active') == 'true'
            box = toggle.bounding_box()
            assert box and box['width'] == box['height'] == 44
            assert toggle.evaluate("""el => {
                const dot = getComputedStyle(el, '::after');
                return dot.content === '""' && dot.width === '6px' && dot.height === '6px'
                    && dot.backgroundColor === getComputedStyle(el).borderTopColor;
            }""")
        else:
            assert not toggle.is_visible()

    page.goto(base + route + 'practice')
    page.wait_for_selector('#lh-panel-practice[data-state="ready"]')
    assert selected.get_attribute('data-view') == 'practice'
    assert toggle.get_attribute('data-subview-active') is None
    assert page.locator('.lh-side-links [aria-current="page"]').count() == 0
    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize('view,selector', [
    ('practice', '.lh-practice-body'),
    ('progress', '.lh-progress-rest'),
    ('studio', '.lh-studio-view'),
])
def test_related_sections_use_two_columns_at_tablet_width(harness, view, selector):
    h = harness(viewport=(810, 1080), has_touch=True)
    page = h.open(FIXTURES, f'#/math-analysis/unit-1/sec-1-3/{view}')
    section = page.locator(selector)
    section.wait_for()
    columns = section.evaluate(
        "el => getComputedStyle(el).gridTemplateColumns.split(' ').filter(Boolean)"
    )
    assert len(columns) == 2


@pytest.mark.parametrize('viewport', [(320, 700), (390, 844), (402, 874), (430, 932),
                                      (810, 1080), (1080, 810)])
def test_supported_device_widths_have_no_page_overflow(harness, viewport):
    h = harness(viewport=viewport, is_mobile=viewport[0] < 600, has_touch=viewport[0] < 900)
    page = h.open(FIXTURES, '#/math-analysis')
    page.wait_for_selector('[data-part="german-b2"][data-state="ready"]')
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    topbar = page.locator('.lh-topbar').bounding_box()
    assert topbar and topbar['x'] + topbar['width'] <= viewport[0]


def test_iphone_17e_views_touch_targets_composer_and_search(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis/unit-1/sec-1-1/study')
    page.wait_for_selector('#lh-panel-study[data-state="ready"]')

    # Topbar search input must have enough width for "Search" without clipping
    search_box = page.locator('.lh-search input').bounding_box()
    assert search_box and search_box['width'] >= 60, search_box

    # Study next-section button should use full mobile width rather than premature 48% cap
    next_btn = page.locator('.lh-reader-nav .lh-next')
    if next_btn.count():
        next_box = next_btn.first.bounding_box()
        assert next_box and next_box['width'] >= 280 and next_box['height'] >= 44, next_box

    # Tutor: composer must fit in the initial 390x844 viewport and icon controls >= 44px
    page.goto(page.url.split('#')[0] + '#/math-analysis/unit-1/sec-1-1/tutor')
    page.wait_for_selector('#lh-panel-tutor[data-state="ready"]')
    composer = page.locator('#lh-panel-tutor .lh-composer-input').bounding_box()
    assert composer and composer['y'] + composer['height'] <= 844, composer
    for sel in ('#lh-panel-tutor .lh-chat-expand', '#lh-panel-tutor [data-part="tutor-settings-btn"]'):
        loc = page.locator(sel)
        if loc.count() and loc.first.is_visible():
            b = loc.first.bounding_box()
            assert b and b['width'] >= 44 and b['height'] >= 44, (sel, b)

    # Projects: studio buttons & switcher meet 44px touch floor with zero overflow
    page.goto(page.url.split('#')[0] + '#/math-analysis/unit-1/sec-1-1/projects')
    page.wait_for_selector('#lh-panel-projects[data-state="ready"]')
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    small_btns = page.locator('#lh-panel-projects .lh-btn-sm').evaluate_all(
        "els => els.filter(el => el.getBoundingClientRect().height > 0 && el.getBoundingClientRect().height < 44).length"
    )
    assert small_btns == 0

    # Practice, Exam prep, Progress, Degree, Modules, Studio, Owner: zero horizontal overflow
    for route in ('practice', 'exam-prep', 'progress', 'degree', 'modules', 'studio', 'owner'):
        page.goto(page.url.split('#')[0] + f'#/math-analysis/unit-1/sec-1-1/{route}')
        page.wait_for_selector(f'#lh-panel-{route}[data-state="ready"]')
        assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1'), route

    assert h.non_file_requests() == [] and h.app_errors() == []


@pytest.mark.parametrize("size,min_log_height", [((390, 844), 400), ((320, 650), 210), ((844, 390), 175), ((750, 280), 120)])
def test_phone_tutor_has_room_to_read_and_send(harness, size, min_log_height):
    h = harness(viewport=size, is_mobile=True, has_touch=True)
    page = h.open(FIXTURES, '#/math-analysis/unit-1/sec-1-1/tutor')
    page.wait_for_selector('#lh-panel-tutor[data-state="ready"]')
    log = page.locator('#lh-panel-tutor .lh-log')
    page.wait_for_function("(h) => document.querySelector('#lh-panel-tutor .lh-log').clientHeight >= h",
                           arg=min_log_height)
    send = page.locator('#lh-panel-tutor .lh-send')
    assert send.bounding_box()['y'] + send.bounding_box()['height'] <= size[1]
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
    if size[0] == 390:
        field = page.locator('#lh-panel-tutor .lh-composer-input')
        field.fill('Explain this step.')
        page.set_viewport_size({'width': 390, 'height': 415})
        page.wait_for_selector('.lh-app[data-compact-keyboard]')
        assert log.bounding_box()['height'] >= 105
        assert send.bounding_box()['y'] + send.bounding_box()['height'] <= 415
        field.blur()
        page.wait_for_function("!document.querySelector('.lh-app').hasAttribute('data-compact-keyboard')")
        assert field.input_value() == 'Explain this step.'


def test_short_landscape_dashboard_keeps_the_tutor_send_button_visible(harness):
    h = harness(viewport=(750, 280), is_mobile=True, has_touch=True)
    page = h.open({'mode': 'host', **FIXTURES}, '#/math-analysis/unit-1/sec-1-1/tutor')
    page.wait_for_selector('#lh-panel-tutor[data-state="ready"]')
    page.evaluate("""() => {
      const dashboard = document.createElement('div');
      dashboard.style.height = '42px';
      document.querySelector('#app').before(dashboard);
      window.dispatchEvent(new Event('resize'));
    }""")
    page.wait_for_function("""() => {
      const send = document.querySelector('.lh-send').getBoundingClientRect();
      return send.height >= 44 && send.bottom <= visualViewport.height;
    }""")
    field = page.locator('#lh-panel-tutor .lh-composer-input')
    field.fill('Keep this draft.')
    field.blur()
    assert field.input_value() == 'Keep this draft.'
    assert page.locator('#lh-panel-tutor .lh-log').bounding_box()['height'] >= 100
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
