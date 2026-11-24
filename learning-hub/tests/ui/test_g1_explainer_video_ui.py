"""The step-by-step explainer's own frames as a file (the video route), in Chromium over file://
(no network).

The page is tests/ui/harness/h2-create.html: a stand-in transcript and composer, the hook ctx tutor.mjs
builds (fake chat session, appendCard, onReply) and an in-page answer for the Create routes
(h2-create-api.mjs). The module under test is the real ui/app/views/tutor-create.mjs with
ui/app/media-cards.mjs. An explainer comes back `done` with its frames and NO video, so the card has
only the offer; POST .../video then answers with the file its own manifest describes (the road map
and each step's caption, the equations left in the card), and the card is redrawn from that answer.
Nothing here is rendered (no sips, no ffmpeg): the route's file is the harness's own stand-in, and
the test asserts only what the card was actually told. LH_UI_SHOTS keeps screenshots.
"""
import pathlib
import re

H2 = pathlib.Path(__file__).resolve().parent / 'harness' / 'h2-create.html'
COURSE = 'math-analysis'
SLOT = 'learning-math-analysis-tutor-1'
TOPIC = '1.1 Sequences'
VIDEO_POST = re.compile(r'/content/creations/(cc-[0-9a-f]{24})/video$')


def open_page(harness, viewport=(1100, 1000)):
    h = harness(viewport=viewport)
    h.page.add_init_script('''window.__lhHarness = {scope: {state: 'ready', units: [
        {id: 'u1', label: 'Sequences and series', sections: [{id: 's-1-1', label: '1.1 Sequences'}]}
    ]}};''')
    h.page.goto(H2.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    return h, h.page


def create_explainer(page):
    page.click('[data-part="create"]')
    page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    page.locator('[data-part="create-format"]').select_option('explainer')
    page.locator('[data-part="create-submit"]').click()
    card = page.locator('.lh-mc[data-kind="explainer"][data-state="done"]')
    card.wait_for(timeout=8000)
    return card


def video_posts(page):
    return page.evaluate('window.__h2.api.calls.filter(c => c.method === "POST" && /\\/video$/.test(c.path))')


def test_the_explainer_offers_its_animated_version_then_plays_what_the_render_made(harness, shots_dir):
    h, page = open_page(harness)
    card = create_explainer(page)

    # No video in the answer: the card offers to make one and shows nothing it was not handed.
    assert card.locator('[data-part="explainer-video"]').count() == 0
    make = card.locator('[data-part="make-video"]')
    assert make.count() == 1 and make.is_enabled()
    assert make.inner_text() == 'Make the animated version'

    make.click()
    # The hook runs, the harness answers with a file, and the card is redrawn from that answer.
    page.wait_for_function('() => document.querySelector(\'[data-part="explainer-video"]\') !== null', timeout=8000)

    posts = video_posts(page)
    assert len(posts) == 1, posts
    match = VIDEO_POST.search(posts[0]['path'])
    assert match, posts[0]['path']
    cid = match.group(1)
    assert posts[0]['path'] == f'/apps/learning-hub/api/courses/{COURSE}/content/creations/{cid}/video'
    assert posts[0]['body'] == {'slot': SLOT}

    video = card.locator('[data-part="explainer-video"]')
    assert video.count() == 1
    assert video.get_attribute('src') == f'/apps/learning-hub/api/courses/{COURSE}/content/creations/{cid}/video'
    assert video.get_attribute('controls') is not None
    assert video.get_attribute('preload') == 'none'
    assert video.get_attribute('autoplay') is None            # a video is fine; playing itself is not
    assert video.get_attribute('aria-label') == f'Animated step-by-step explainer: {TOPIC}'

    # The manifest's own honest line: the steps and the duration the render was given, and the
    # plainly stated boundary -- the frames carry the road map and each step's caption, and the
    # exact equations stay in the card. The harness rendered 3 steps held 2.5 s each (7.5 s), as
    # the backend does (explainer_video.HOLD).
    note = card.locator('[data-part="animated-note"]').inner_text()
    assert '3 steps' in note and '7.5 seconds' in note, note
    assert 'The exact equations stay in the card' in note, note

    # The offer is gone now the file is here, and the step player the card always had is still there.
    assert card.locator('[data-part="make-video"]').count() == 0
    assert card.locator('[data-part="player"]').count() == 1

    page.screenshot(path=str(shots_dir / 'g1-explainer-video.png'))
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []
