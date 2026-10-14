"""Which part of the course: the Create picker asks it, the Library groups by it.

Chromium (Python Playwright, file://, no network) over the two harnesses that already drive
these views: tests/ui/harness/h2-create.html for the tutor chat's Create menu, and
tests/ui/harness/index.html + fixtures/practice.mjs for the Library. One node check covers the
pure grouping, so the order the headings follow is asserted without a browser.
"""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
H2 = LH / 'tests' / 'ui' / 'harness' / 'h2-create.html'

#: The guide's own tree as the scope route publishes it (u1 / s-1-1 are real guide ids).
OUTLINE = {'state': 'ready', 'units': [
    {'id': 'u1', 'label': 'Sequences and Series', 'sections': [
        {'id': 's-1-1', 'label': '1.1 Sequences: Convergence and Monotony'},
        {'id': 's-1-2', 'label': '1.2 Series: Definition and Convergence'}]},
    {'id': 'u2', 'label': 'Functions and Inverse Functions', 'sections': [
        {'id': 's-2-1', 'label': '2.1 Functions and Their Properties'}]},
]}


def url(rel):
    return (LH / rel).resolve().as_uri()


# ------------------------------------------------------------------ the pure grouping (node)

def test_group_items_follows_the_guides_own_order_and_never_drops_one(run_node):
    script = """
globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};
import * as lib from %s;
const outline = lib.normalizeScopeOutline(%s);
const items = [
  {key: 'a', scope: 'section:s-1-2'}, {key: 'b', scope: 'course'}, {key: 'c', scope: 'unit:u1'},
  {key: 'd', scope: 'section:s-1-1'}, {key: 'e', scope: 'section:gone-9'}, {key: 'f'},
  {key: 'g', scope: 'unit:u2'},
];
console.log(JSON.stringify(lib.groupItems(items, outline).map(g => [g.scope, g.label, g.items.map(i => i.key)])));
""" % (json.dumps(url('ui/app/views/library.mjs')), json.dumps(OUTLINE))
    assert run_node(script) == [
        ['course', 'Whole course', ['b', 'e', 'f']],                       # no scope, and one the guide cannot place
        ['unit:u1', 'Sequences and Series', ['c']],                        # the unit's own items first
        ['section:s-1-1', '1.1 Sequences: Convergence and Monotony', ['d']],   # then its sections, in guide order
        ['section:s-1-2', '1.2 Series: Definition and Convergence', ['a']],
        ['unit:u2', 'Functions and Inverse Functions', ['g']],
    ]


def test_group_items_with_no_outline_keeps_everything_under_the_whole_course(run_node):
    script = """
globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};
import * as lib from %s;
console.log(JSON.stringify(lib.groupItems([{key: 'a', scope: 'section:s-1-2'}, {key: 'b'}], []).map(g => [g.scope, g.label, g.items.length])));
""" % json.dumps(url('ui/app/views/library.mjs'))
    assert run_node(script) == [['course', 'Whole course', 2]]


# ------------------------------------------------------------------ the Create picker (browser)

def open_menu(harness, scope=None):
    h = harness(viewport=(1100, 1000))
    h.page.add_init_script('window.__lhHarness = ' + json.dumps({'scope': scope} if scope else {}) + ';')
    h.page.goto(H2.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    h.page.click('[data-part="create"]')
    h.page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    return h, h.page


def chips(page):
    return page.eval_on_selector_all('[data-part="create-scope-choice"]',
                                     'els => els.map(e => [e.dataset.value, e.textContent, e.getAttribute("aria-pressed")])')


def posts(page):
    return page.evaluate('window.__h2.api.calls.filter(c => c.method === "POST" && c.path.endsWith("/content/create")).map(c => c.body)')


def test_the_picker_offers_the_real_outline_and_sends_the_part_that_was_chosen(harness):
    h, page = open_menu(harness, OUTLINE)
    page.wait_for_function("document.querySelectorAll('[data-part=\"create-scope-choice\"]').length > 1")
    assert chips(page)[0] == ['', 'The whole course', 'false']             # the whole course, one choice among the parts
    assert [c[0] for c in chips(page)] == ['', 'unit:u1', 'section:s-1-1', 'section:s-1-2', 'unit:u2', 'section:s-2-1']
    assert chips(page)[1][1] == 'Unit: Sequences and Series'               # one row per unit...
    assert chips(page)[2][1] == '1.1 Sequences: Convergence and Monotony'  # ...and per section, from the guide
    page.locator('[data-part="create-scope-choice"][data-value="section:s-1-2"]').click()
    assert page.locator('[data-part="create-scope-choice"][data-value="section:s-1-2"]').get_attribute('aria-pressed') == 'true'
    assert page.locator('[data-part="create-scope-chosen"]').inner_text() == (
        'This will come from: the section 1.2 Series: Definition and Convergence.')
    page.click('.lh-create-item[data-kind="narration"]')
    assert posts(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'narration', 'topic': '1.1 Sequences',
                            'section_id': 's-1-1', 'scope': 'section:s-1-2'}]
    assert h.app_errors() == []


def test_the_open_section_is_the_default_and_the_whole_course_sends_nothing(harness):
    """The tutor context names the section being read (s-1-1) and the guide lists it, so that is
    what the picker offers first -- and it is what the creation carries."""
    h, page = open_menu(harness, OUTLINE)
    page.wait_for_function("document.querySelectorAll('[data-part=\"create-scope-choice\"]').length > 1")
    assert chips(page)[2][0] == 'section:s-1-1' and chips(page)[2][2] == 'true'
    assert page.locator('[data-part="create-scope-chosen"]').inner_text() == (
        'This will come from: the section 1.1 Sequences: Convergence and Monotony.')
    page.click('.lh-create-item[data-kind="podcast"]')
    assert posts(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'podcast', 'topic': '1.1 Sequences',
                            'section_id': 's-1-1', 'scope': 'section:s-1-1'}]


def test_choosing_the_whole_course_leaves_the_request_exactly_as_it_was(harness):
    """An absent scope IS the whole course, so the request stays byte for byte the old one."""
    h, page = open_menu(harness, OUTLINE)
    page.wait_for_function("document.querySelectorAll('[data-part=\"create-scope-choice\"]').length > 1")
    page.locator('[data-part="create-scope-choice"][data-value=""]').click()
    assert page.locator('[data-part="create-scope-chosen"]').inner_text() == 'This will come from: the whole course.'
    page.click('.lh-create-item[data-kind="image"]')
    assert posts(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'image', 'topic': '1.1 Sequences',
                            'section_id': 's-1-1'}]


def test_a_chosen_section_names_the_topic_even_with_no_open_section(harness):
    """The tutor's own section wins when one is open; with none open (the course-level tab) the
    picker's choice is the only name there is, so it must reach the brief as the guide's title.

    Before this, the subject came only from the open route, so a chosen unit or section produced a
    brief that opened `about "this topic"` while the menu right above it named the real part.
    """
    h, page = open_menu(harness, OUTLINE)
    page.wait_for_function("document.querySelectorAll('[data-part=\"create-scope-choice\"]').length > 1")
    page.evaluate("() => { window.__h2.ctx.sectionTitle = ''; window.__h2.ctx.sectionId = null; }")
    page.locator('[data-part="create-scope-choice"][data-value="section:s-1-2"]').click()
    assert page.locator('[data-part="create-scope-chosen"]').inner_text() == (
        'This will come from: the section 1.2 Series: Definition and Convergence.')
    page.click('.lh-create-item[data-kind="podcast"]')
    assert posts(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'podcast',
                            'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'}]
    assert h.app_errors() == []


def test_an_outline_that_cannot_be_read_says_so_and_covers_the_whole_course(harness):
    """No scope route at all (the harness answers 404): one short line, one choice, and the
    creation covers the whole course rather than pretending to know a part."""
    h, page = open_menu(harness)
    page.wait_for_selector('[data-part="create-scope-note"]:not([hidden])')
    assert [c[0] for c in chips(page)] == ['']
    assert page.locator('[data-part="create-scope-note"]').inner_text() == 'The course outline is not available.'
    page.click('.lh-create-item[data-kind="narration"]')
    assert 'scope' not in posts(page)[0]


def test_an_unready_guide_says_why_in_the_guides_own_words(harness):
    detail = 'This course has no study_package.json in the configured Learning Protocol catalog.'
    h, page = open_menu(harness, {'state': 'unavailable', 'detail': detail, 'units': []})
    page.wait_for_selector('[data-part="create-scope-note"]:not([hidden])')
    assert page.locator('[data-part="create-scope-note"]').inner_text() == detail
    assert [c[0] for c in chips(page)] == [''] and chips(page)[0][2] == 'true'


# ------------------------------------------------------------------ the Library groups by it (browser)

FIXTURES = {'fixtures': ['shell', 'practice']}


def boot_library(harness, practice=None):
    h = harness(viewport=(1200, 1000))
    h.page.add_init_script('window.__lhPractice = ' + json.dumps(practice or {}) + ';')
    page = h.open(FIXTURES, '#/math-analysis/unit-1/sec-1-3/library')
    page.wait_for_selector('#lh-panel-library[data-state="ready"]')
    return h, page


def group_titles(page):
    return page.eval_on_selector_all('[data-part="group-title"]', 'els => els.map(e => e.textContent)')


def test_the_library_heads_each_group_in_the_guides_order_and_filters_still_work(harness, run_node):
    """Two jobs carry a part (a section, a unit); the older media item carries none. The headings
    follow the guide's own order, the unscoped item sits under "Whole course", and the kind
    filters keep working inside the grouping."""
    fixture = json.dumps(url('tests/ui/harness/fixtures/practice.mjs'))
    podcast, image = run_node(f'import * as f from {fixture}; '
                              'console.log(JSON.stringify(["cg-" + f.hex("j1", 24), "cg-" + f.hex("j2", 24)]));')
    h, page = boot_library(harness, {'jobScopes': {podcast: 'section:s-1-3', image: 'unit:u1'}})
    assert group_titles(page) == ['Whole course', 'Unit 1: Sequences and series', '1.3 Convergence tests']
    assert page.locator('[data-scope="section:s-1-3"] li[data-item]', has_text='Two-voice podcast').count() == 1
    assert page.locator('[data-scope="unit:u1"] li[data-item]').count() == 1
    assert page.locator('[data-scope="course"] li[data-item]').count() == 1          # the media item
    page.locator('[data-part="filters"] button', has_text='Videos').click()
    page.wait_for_selector('[data-part="group-title"]')
    assert group_titles(page) == ['Whole course']                                     # the media item only
    assert page.locator('[data-part="items"] li[data-item]').count() == 1
    page.locator('[data-part="filters"] button', has_text='Listening').click()
    assert group_titles(page) == ['1.3 Convergence tests']


def test_an_outline_that_cannot_be_read_leaves_one_whole_course_heading(harness):
    """The same three items under a guide that is not built: one heading, and nothing dropped."""
    h, page = boot_library(harness, {'guide': 'not-available'})
    assert group_titles(page) == ['Whole course']
    assert page.locator('[data-part="items"] li[data-item]').count() == 3


def test_the_library_never_badges_a_deck_with_no_voice_as_narrated_slides(harness):
    """Pinned on the surface that SHOWS the badge, not on the job view.

    The first attempt at this added `silent` to `api.job_view` and asserted there -- and passed while
    the Library, which reads the LISTING route, still called a deck with no voice "Narrated slides".
    This asserts what the learner sees, and that the captions check (which needs audio) is not offered
    on a deck that has none.
    """
    h, page = boot_library(harness, {'silentDeck': True})
    deck = page.locator('li[data-item]', has=page.locator('[data-part="format"]',
                                                           has_text='Slides (no narration)'))
    assert deck.count() == 1, page.locator('[data-part="format"]').all_text_contents()
    assert deck.locator('[data-part="captions"]').count() == 0
    # ...and the row's own TITLE, which is built from the same backend words: the first fix left it
    # reading "Narrated slides: <title>" right beside a badge that said otherwise.
    heading = deck.locator('strong').text_content()
    assert heading.startswith('Slides without narration'), heading
    assert 'Narrated slides' not in heading
    # the podcast beside it keeps both its own badge and its captions control
    voice = page.locator('li[data-item]', has=page.locator('[data-part="format"]', has_text='Two voices'))
    assert voice.count() == 1
    assert voice.locator('[data-part="captions"]').count() == 1
