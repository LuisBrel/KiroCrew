"""The Content studio's "make something to study with" block: five kinds from the part you read.

Chromium (Python Playwright, file://, no network). Drives the REAL ui/app/content-studio.mjs
through tests/ui/harness/studio-make.html, which mounts it with the app-shaped ctx (real store +
api) and a stand-in chat session in chat.mjs's own shape. What is asserted is only what the studio
posts and what it says: one request body per button -- the kind, the kind's own options, and the
scope the store names (nothing at all for the whole course) -- and a line that never claims
something was made when the route's answer did not say so.
"""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
PAGE = LH / 'tests' / 'ui' / 'harness' / 'studio-make.html'

LABELS = [
    ('flashcards', 'Flashcards'),
    ('quiz', 'Quiz'),
    ('mind-map', 'Mind map'),
    ('concept-map', 'Concept map'),
    ('silent-slides', 'Slides without narration'),
]


def open_make(harness, config=None):
    """The studio on the makes harness, drawn once its makers and its outline have answered."""
    h = harness(viewport=(1100, 1000))
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
    h.page.goto(PAGE.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    h.page.wait_for_selector('[data-part="makes"] [data-part="make-list"] li', timeout=15000)
    h.page.wait_for_function("document.querySelectorAll('[data-part=\"make\"]').length === 5", timeout=15000)
    return h, h.page


def clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def creates(page):
    return page.evaluate('window.__studio.creates')


def status(page, make):
    return page.locator(f'[data-part="make-item"][data-make="{make}"] [data-part="make-status"]')


def toast(page):
    page.wait_for_function("document.querySelector('.lh-toast').textContent.length > 0")
    return page.locator('.lh-toast').inner_text()


def test_the_block_offers_the_five_with_their_labels_and_what_each_makes(harness):
    """Five controls, one short line each, and the part of the course in one line -- read from the
    guide's own tree, never guessed (the store names s-1-2, and the guide lists it)."""
    h, page = open_make(harness, {'section': 's-1-2'})
    buttons = page.locator('[data-part="make-list"] [data-part="make"]')
    assert [(buttons.nth(i).get_attribute('data-make'), buttons.nth(i).inner_text()) for i in range(5)] == LABELS
    line = page.locator('[data-part="makes"] [data-part="make-scope"]')
    assert line.inner_text() == 'From the section 1.2 Series: Definition and Convergence, the part you are reading.'
    makes = page.locator('[data-part="make-list"] li')
    assert makes.count() == 5
    for i, text in enumerate(['A deck of cards from the study guide, ready to review.',
                              'Questions from the study guide, with the answers.',
                              'Your tutor sketches one idea with its branches, and the study guide draws it.',
                              'Your tutor sketches how the ideas connect, and the study guide draws it.',
                              'Slides from a script your tutor writes, with no voice-over.']):
        assert makes.nth(i).inner_text().startswith(text)
    # The studio's own rule: no native select anywhere in it.
    assert page.locator('[data-part="makes"] select').count() == 0
    # Nothing pressed yet: no line claims anything.
    assert page.locator('[data-part="make-status"]').count() == 0
    clean(h)


def test_every_button_posts_its_own_kind_and_the_section_the_store_names(harness):
    """One press, one request: the tutor's own creation route, the conversation's slot, the kind with
    the options only that kind can use, and the scope of the section being read."""
    h, page = open_make(harness, {'section': 's-1-2'})
    for n, (make, _) in enumerate(LABELS, start=1):
        page.locator(f'[data-part="make"][data-make="{make}"]').click()
        page.wait_for_function(f'window.__studio.creates.length === {n}')
    assert creates(page) == [
        {'slot': 'learning-math-analysis-tutor-1', 'kind': 'flashcards',
         'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'},
        {'slot': 'learning-math-analysis-tutor-1', 'kind': 'quiz',
         'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'},
        {'slot': 'learning-math-analysis-tutor-1', 'kind': 'diagram', 'diagram_kind': 'mind_map',
         'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'},
        {'slot': 'learning-math-analysis-tutor-1', 'kind': 'diagram', 'diagram_kind': 'concept_map',
         'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'},
        {'slot': 'learning-math-analysis-tutor-1', 'kind': 'video', 'silent': True,
         'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'},
    ]
    clean(h)


def test_with_no_section_at_all_the_whole_course_is_sent_without_a_scope(harness):
    """No section open, and a section the guide cannot place, are both the whole course: the request
    carries no scope field at all, and the line says so rather than naming a part that is not there."""
    for section in (None, 'sec-1-3'):
        h, page = open_make(harness, {'section': section, 'unit': 'unit-1' if section else None})
        assert page.locator('[data-part="make-scope"]').inner_text() == 'From the whole course.'
        page.locator('[data-part="make"][data-make="flashcards"]').click()
        page.wait_for_function('window.__studio.creates.length === 1')
        assert creates(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'flashcards',
                                  'topic': 'Convergence tests' if section else 'Mathematics: Analysis'}]
        clean(h)


def test_a_line_follows_the_answer_and_never_claims_more_than_it_says(harness):
    """A deck the guide built reads as made, and says where it is; a maker that is not on this
    computer reads as not started, with the reason and the fix, and nothing anywhere says made."""
    h, page = open_make(harness, {'section': 's-1-2'})
    page.locator('[data-part="make"][data-make="flashcards"]').click()
    page.wait_for_selector('[data-part="make-status"][data-state="done"]')
    assert (status(page, 'flashcards').inner_text() ==
            'Flashcards: made. Open it in Practice, under "Your saved sets", or press Play on your tutor\'s card.')
    assert 'Flashcards: made.' in toast(page)
    clean(h)

    h2, page2 = open_make(harness, {'section': 's-1-2',
                                    'kinds': {'video': {'state': 'unavailable', 'fix': 'brew install ffmpeg'}}})
    page2.locator('[data-part="make"][data-make="silent-slides"]').click()
    page2.wait_for_selector('[data-part="make-status"][data-state="failed"]')
    words = status(page2, 'silent-slides').inner_text()
    assert words.startswith('Slides without narration is not ready on this computer, so nothing was started.')
    row = page2.locator('[data-part="make-item"][data-make="silent-slides"]')
    assert row.locator('[data-part="fix"] code').inner_text() == 'brew install ffmpeg'
    # The other four say nothing at all, and nothing in the block reads as made.
    assert page2.locator('[data-part="make-status"]').count() == 1
    assert 'made' not in words and 'made' not in toast(page2)
    clean(h2)


def test_a_kind_waiting_for_the_tutor_hands_its_request_over_and_says_where(harness):
    """The mind map and the silent deck are written by the tutor, so the studio sends that creation's
    own request through the course's session (the same one the tutor's card uses) and says where the
    answer will arrive -- rather than claiming a map or a deck that does not exist yet."""
    h, page = open_make(harness, {'section': 's-1-2', 'bind': 'late'})
    assert page.evaluate('window.__studio.binds.length') == 0
    page.locator('[data-part="make"][data-make="mind-map"]').click()
    page.wait_for_selector('[data-part="make-status"][data-state="started"]')
    # The slot came from the session's own state, after the one-time bind the Tutor does.
    assert page.evaluate('window.__studio.binds.length') == 1
    assert creates(page) == [{'slot': 'learning-math-analysis-tutor-1', 'kind': 'diagram', 'diagram_kind': 'mind_map',
                              'topic': '1.2 Series: Definition and Convergence', 'scope': 'section:s-1-2'}]
    sent = page.evaluate('window.__studio.sends')
    # The creation's own request text, sent once and as it came from the route.
    assert len(sent) == 1 and '1.2 Series: Definition and Convergence' in sent[0] and 'save it' in sent[0]
    assert status(page, 'mind-map').inner_text() == (
        'Mind map: started. Your request went to your tutor, and the answer arrives in your tutor conversation.')
    assert page.locator('[data-part="make-status"]').count() == 1
    clean(h)


def test_without_a_conversation_nothing_is_started_and_the_line_says_why(harness):
    """No chat session to read a slot from: no request at all, and one line that says so -- a slot is
    never invented here."""
    h, page = open_make(harness, {'session': 'absent'})
    page.locator('[data-part="make"][data-make="quiz"]').click()
    page.wait_for_selector('[data-part="make-status"][data-state="failed"]')
    assert creates(page) == []
    assert status(page, 'quiz').inner_text() == (
        "Quiz was not started: this course's tutor conversation is not open yet. Open the Tutor once, then try again.")
    assert page.evaluate('window.__studio.sends') == []
    clean(h)
