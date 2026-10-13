"""R16 H2: the tutor chat's Create button, in Chromium over file:// (no network).

The page is tests/ui/harness/h2-create.html: a stand-in transcript and composer, the hook
ctx tutor.mjs builds (fake chat session, appendCard, onReply) and an in-page answer for
the Create routes (h2-create-api.mjs). The module under test is the real
ui/app/views/tutor-create.mjs with ui/app/media-cards.mjs. LH_UI_SHOTS keeps screenshots.
"""
import json
import pathlib
import re

import pytest

H2 = pathlib.Path(__file__).resolve().parent / 'harness' / 'h2-create.html'
KINDS = ['image', 'diagram', 'narration', 'podcast', 'video', 'flashcards', 'quiz']
LABELS = ['Image', 'Diagram', 'Narration', 'Podcast (2 voices)', 'Video explainer', 'Step-by-step explainer', 'Flashcards', 'Quiz']
FENCED = 'Here it is.\n\n```visual\n{"kind": "flow", "title": "From sequence to limit", "nodes": [{"label": "Terms"}]}\n```'


def open_h2(harness, config=None, color_scheme='light', viewport=(1100, 1000)):
    h = harness(viewport=viewport, color_scheme=color_scheme)
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
    h.page.goto(H2.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    return h, h.page


def clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def choose(page, kind, prompt=None):
    page.click('[data-part="create"]')
    page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    if prompt is not None:
        page.fill('[data-part="create-prompt"]', prompt)
    page.click(f'.lh-create-item[data-kind="{kind}"]')


def card(page, kind, state=None, nth=0):
    sel = f'.lh-mc[data-kind="{kind}"]' + (f'[data-state="{state}"]' if state else '')
    page.wait_for_selector(sel, timeout=8000)
    return page.locator(sel).nth(nth)


def calls(page, method=None, needle=''):
    return page.evaluate('([m, n]) => window.__h2.api.calls.filter(c => (!m || c.method === m) && c.path.includes(n))', [method, needle])


# ------------------------------------------------------------------ the menu

def test_the_menu_opens_and_moves_with_the_keyboard(harness):
    h, page = open_h2(harness, {'behaviour': {'image': 'unavailable', 'video': 'unavailable'}})
    trigger = page.locator('[data-part="create"]')
    assert trigger.get_attribute('aria-expanded') == 'false' and trigger.get_attribute('aria-haspopup') == 'dialog'
    trigger.focus()
    page.keyboard.press('ArrowDown')
    pop = page.locator('[data-part="create-menu"]')
    assert pop.is_visible() and trigger.get_attribute('aria-expanded') == 'true'
    assert page.locator('[role="menu"] [role="menuitem"]').all_inner_texts()[0].startswith('Image')
    names = page.eval_on_selector_all('[role="menuitem"] .name', 'els => els.map(e => e.textContent)')
    assert names == LABELS
    focused = lambda: page.evaluate('document.activeElement.dataset.kind')  # noqa: E731
    assert focused() == 'image'
    page.keyboard.press('ArrowDown'); assert focused() == 'diagram'
    page.keyboard.press('End'); assert focused() == 'quiz'
    page.keyboard.press('ArrowDown'); assert focused() == 'image'  # wraps
    page.keyboard.press('ArrowUp'); assert focused() == 'quiz'
    page.keyboard.press('Home'); assert focused() == 'image'
    tabbable = page.eval_on_selector_all('[role="menuitem"]', 'els => els.filter(e => e.tabIndex === 0).length')
    assert tabbable == 1  # roving tabindex: Tab leaves the menu
    assert page.locator('[data-part="create-about"]').inner_text() == 'About: 1.1 Sequences'
    page.wait_for_function("document.querySelector('.lh-create-item[data-kind=\"image\"] .tag').textContent !== ''")
    assert page.locator('.lh-create-item[data-kind="image"] .tag').inner_text() == 'Not on this computer'
    assert page.locator('.lh-create-item[data-kind="podcast"] .tag').inner_text() == ''
    page.keyboard.press('Escape')
    assert pop.is_hidden() and trigger.get_attribute('aria-expanded') == 'false'
    assert page.evaluate("document.activeElement.dataset.part") == 'create'
    page.keyboard.press('ArrowUp')
    assert focused() == 'quiz'
    page.mouse.click(5, 990)  # outside closes
    assert pop.is_hidden()
    clean(h)


def test_choosing_by_keyboard_sends_the_section_and_the_focus(harness):
    h, page = open_h2(harness)
    page.click('[data-part="create"]')
    page.fill('[data-part="create-prompt"]', 'just the epsilon definition')
    page.keyboard.press('ArrowDown')  # from the field into the menu
    page.keyboard.press('ArrowDown')
    assert page.evaluate('document.activeElement.dataset.kind') == 'diagram'
    page.keyboard.press('Enter')
    c = card(page, 'diagram', 'waiting')
    assert page.locator('[data-part="create-menu"]').is_hidden()
    post = calls(page, 'POST', '/content/create')[0]
    assert post['body'] == {'slot': 'learning-math-analysis-tutor-1', 'kind': 'diagram', 'topic': '1.1 Sequences',
                            'prompt': 'just the epsilon definition', 'section_id': 's-1-1'}
    assert c.locator('[data-part="focus"]').inner_text() == 'Focus: just the epsilon definition'
    assert c.locator('[data-part="state"]').inner_text() == 'Waiting for your tutor'
    sent = page.evaluate('window.__h2.sent')
    assert len(sent) == 1 and 'just the epsilon definition' in sent[0] and '```visual' in sent[0]
    assert page.locator('[data-part="create-prompt"]').input_value() == ''
    clean(h)


# ------------------------------------------------------------------ each card type

def test_image_card_shows_alt_caption_and_a_keyboard_closable_viewer(harness):
    h, page = open_h2(harness)
    choose(page, 'image', 'the epsilon band')
    c = card(page, 'image', 'done')
    img = c.locator('[data-part="image"]')
    assert img.get_attribute('alt') == 'Explainer picture about 1.1 Sequences'
    assert c.locator('figcaption').inner_text() == 'the epsilon band'
    assert c.locator('[data-part="state"]').inner_text() == 'Ready'
    media = page.evaluate('window.__h2.media')
    assert any(re.search(r'/apps/learning-hub/api/content/jobs/cg-[0-9a-f]{24}/files/image$', u) for u in media)
    page.wait_for_function("document.querySelector('.lh-mc [data-part=image]').naturalWidth > 0")
    zoom = c.locator('[data-part="zoom"]')
    zoom.focus()
    page.keyboard.press('Enter')
    page.wait_for_selector('dialog.lh-mc-zoom[open] [data-part="zoom-view"] img')
    assert page.locator('dialog.lh-mc-zoom h2').inner_text() == 'Picture: 1.1 Sequences'
    page.keyboard.press('Escape')
    page.wait_for_selector('dialog.lh-mc-zoom', state='detached')
    assert page.evaluate("document.activeElement.dataset.part") == 'zoom'
    clean(h)


@pytest.mark.parametrize('kind', ['narration', 'podcast'])
def test_audio_cards_walk_the_job_states_and_toggle_the_transcript(harness, kind):
    h, page = open_h2(harness)
    page.evaluate("""() => { window.__states = []; new MutationObserver(() => {
        for (const c of document.querySelectorAll('.lh-mc')) { const s = c.dataset.state; if (window.__states.at(-1) !== s) window.__states.push(s); }
      }).observe(document.getElementById('h2-log'), {subtree: true, childList: true, attributes: true, attributeFilter: ['data-state']}); }""")
    choose(page, kind)
    c = card(page, kind, 'done')
    states = page.evaluate('window.__states')
    assert states == ['queued', 'waiting', 'queued', 'running', 'done'], states
    audio = c.locator('[data-part="audio"]')
    assert audio.get_attribute('controls') is not None and audio.get_attribute('preload') == 'none'
    toggle = c.locator('[data-part="transcript-toggle"]')
    box = c.locator('[data-part="transcript"]')
    assert toggle.get_attribute('aria-expanded') == 'false' and box.is_hidden()
    assert toggle.get_attribute('aria-controls') == box.get_attribute('id')
    toggle.click()
    assert toggle.get_attribute('aria-expanded') == 'true' and box.is_visible()
    if kind == 'podcast':
        assert c.locator('[data-part="speakers"]').inner_text() == 'Speakers: Ada and Ben'
        turns = box.locator('.lh-mc-turn strong').all_inner_texts()
        assert turns == ['Ada:', 'Ben:', 'Ada:', 'Ben:']
        assert box.locator('.lh-mc-turn[data-speaker="1"]').count() == 2
    else:
        assert 'where a sequence settles' in box.inner_text()
    toggle.click()
    assert box.is_hidden()
    clean(h)


def test_video_card_has_a_player_with_captions(harness):
    h, page = open_h2(harness)
    choose(page, 'video')
    c = card(page, 'video', 'done')
    video = c.locator('[data-part="video"]')
    assert video.get_attribute('controls') is not None
    assert video.locator('track').get_attribute('kind') == 'captions'
    assert 'not generated video' in c.inner_text()
    media = page.evaluate('window.__h2.media')
    assert any(u.endswith('/files/video') for u in media) and any(u.endswith('/files/subtitles') for u in media)
    clean(h)


def test_diagram_card_draws_the_tutor_reply_and_fails_plainly_without_one(harness):
    h, page = open_h2(harness)
    choose(page, 'diagram')
    card(page, 'diagram', 'waiting')
    page.evaluate('t => window.__h2.reply(t)', FENCED)
    c = card(page, 'diagram', 'done')
    assert c.locator('[data-part="diagram"] svg[role="img"]').count() == 1
    assert c.locator('.lh-mc-topic').inner_text() == 'From sequence to limit'
    posted = calls(page, 'POST', '/visual')
    assert len(posted) == 1 and posted[0]['body']['slot'] == 'learning-math-analysis-tutor-1' and '```visual' in posted[0]['body']['text']
    choose(page, 'diagram')
    card(page, 'diagram', 'waiting')
    page.evaluate("() => window.__h2.reply('I would rather explain it in words.')")
    bad = card(page, 'diagram', 'failed')
    assert 'had no diagram' in bad.locator('[data-part="reason"]').inner_text()
    clean(h)


@pytest.mark.parametrize('kind,dialog_cls', [('flashcards', 'lh-cards-dialog'), ('quiz', 'lh-quiz-dialog')])
def test_deck_cards_open_the_shared_practice_dialog(harness, kind, dialog_cls):
    h, page = open_h2(harness)
    choose(page, kind)
    c = card(page, kind, 'done')
    count = c.locator('[data-part="deck-count"]').inner_text()
    assert count == ('4 cards · this section' if kind == 'flashcards' else '2 questions · this section')
    opener = c.locator('[data-part="open-deck"]')
    opener.click()
    page.wait_for_selector(f'dialog.{dialog_cls}[open]')
    assert page.locator(f'dialog.{dialog_cls}').inner_text().count('what is a limit') >= 1
    page.keyboard.press('Escape')
    page.wait_for_selector(f'dialog.{dialog_cls}', state='detached')
    assert page.evaluate("document.activeElement.dataset.part") == 'open-deck'
    clean(h)


@pytest.mark.parametrize('kind', ['image', 'narration', 'podcast', 'video'])
def test_a_maker_not_on_this_computer_says_so_and_makes_nothing(harness, kind):
    h, page = open_h2(harness, {'behaviour': {kind: 'unavailable'}})
    choose(page, kind)
    c = card(page, kind, 'unavailable')
    pill = c.locator('[data-part="state"]').inner_text()
    assert pill in ('Not installed on this computer', 'Not set up on this computer')
    assert c.locator('[data-part="unavailable"]').inner_text() == pill
    assert c.locator('[data-part="detail"]').inner_text()
    assert 'Nothing was made' in c.inner_text()
    assert c.locator('audio, video, img').count() == 0 and c.get_attribute('aria-busy') == 'false'
    assert page.evaluate('window.__h2.sent') == [] and page.evaluate('window.__h2.filled') == []
    if kind != 'image':
        assert c.locator('[data-part="fix"] code').inner_text() and c.locator('[data-part="fix"] button').count() == 1
    clean(h)


def test_a_failed_job_shows_the_reason_and_can_be_tried_again(harness):
    h, page = open_h2(harness, {'behaviour': {'image': 'fail'}})
    choose(page, 'image')
    c = card(page, 'image', 'failed')
    assert c.locator('[data-part="state"]').inner_text() == 'Failed'
    assert 'ran out of memory' in c.locator('[data-part="reason"]').inner_text()
    c.locator('[data-part="retry"]').click()
    page.wait_for_function("document.querySelectorAll('.lh-mc[data-kind=image][data-state=failed]').length === 2")
    assert len(calls(page, 'POST', '/content/create')) == 2
    clean(h)


def test_a_render_failure_after_the_script_is_shown(harness):
    h, page = open_h2(harness, {'behaviour': {'podcast': 'render-fail'}})
    choose(page, 'podcast')
    c = card(page, 'podcast', 'failed')
    assert 'say crashed' in c.locator('[data-part="reason"]').inner_text()
    clean(h)


def test_image_progress_walks_queued_running_done(harness):
    h, page = open_h2(harness, {'behaviour': {'image': 'progress'}})
    page.evaluate("""() => { window.__pills = []; new MutationObserver(() => {
        const p = document.querySelector('.lh-mc [data-part=state]'); if (p && window.__pills.at(-1) !== p.textContent) window.__pills.push(p.textContent);
      }).observe(document.getElementById('h2-log'), {subtree: true, childList: true, characterData: true}); }""")
    choose(page, 'image')
    card(page, 'image', 'done')
    assert page.evaluate('window.__pills') == ['Queued', 'Being made', 'Ready']
    clean(h)


def test_when_the_tutor_is_busy_the_request_goes_in_the_box(harness):
    h, page = open_h2(harness, {'canSend': False})
    choose(page, 'podcast')
    c = card(page, 'podcast', 'waiting')
    page.wait_for_function("document.querySelector('.lh-mc [data-part=progress]').textContent.includes('message box')")
    filled = page.evaluate('window.__h2.filled')
    assert page.evaluate('window.__h2.sent') == [] and len(filled) == 1 and 'save_content_script' in filled[0]
    assert page.locator('#h2-box').input_value() == filled[0]
    assert 'Press Send' in c.locator('[data-part="progress"]').inner_text()
    clean(h)


def test_a_reopened_conversation_rerenders_its_creations_in_order(harness):
    saved = [
        {'creation_id': 'cc-' + 'a' * 24, 'kind': 'quiz', 'topic': '1.1 Sequences', 'state': 'done', 'set_id': 'ps-' + 'b' * 20,
         'scope': 'section:s-1-1', 'count': 3, 'created_at': '2026-10-02T13:00:00Z'},
        {'creation_id': 'cc-' + 'c' * 24, 'kind': 'image', 'topic': '1.1 Sequences', 'state': 'unavailable', 'backend_state': 'unsupported-platform',
         'detail': 'Local image generation runs on macOS or Linux; this host is win32.', 'created_at': '2026-10-02T13:05:00Z'},
        {'creation_id': 'cc-' + 'd' * 24, 'kind': 'diagram', 'topic': '1.1 Sequences', 'state': 'waiting', 'waiting_for': 'visual',
         'request_text': 'draw it', 'created_at': '2026-10-02T13:10:00Z'},
    ]
    h, page = open_h2(harness, {'saved': saved})
    page.wait_for_function("document.querySelectorAll('.lh-mc').length === 3")
    order = page.eval_on_selector_all('.lh-mc', 'els => els.map(e => e.dataset.kind + ":" + e.dataset.state)')
    assert order == ['quiz:done', 'image:unavailable', 'diagram:waiting']
    assert calls(page, 'POST', '/content/create') == [] and page.evaluate('window.__h2.sent') == []
    assert calls(page, 'GET', '/content/creations/learning-math-analysis-tutor-1')
    page.evaluate('t => window.__h2.reply(t)', FENCED)  # a reopened waiting diagram still takes the tutor's spec
    card(page, 'diagram', 'done')
    page.evaluate('window.__h2.handle.destroy()')
    assert page.locator('[data-part="create"]').count() == 0
    clean(h)


def test_hostile_text_never_becomes_markup(harness):
    hostile = '<img src=x onerror="window.__pwned=1"><script>window.__pwned=2</script>'
    h, page = open_h2(harness, {'hostile': True, 'behaviour': {'narration': 'unavailable', 'video': 'fail'}})
    page.evaluate("t => { window.__h2.ctx.sectionTitle = t; }", hostile)
    for kind in ('image', 'podcast', 'narration', 'video', 'diagram'):
        choose(page, kind, hostile)
    card(page, 'image', 'done')
    card(page, 'podcast', 'done')
    page.evaluate('t => window.__h2.reply(t)', FENCED)
    card(page, 'diagram', 'done')
    page.locator('.lh-mc[data-kind="podcast"] [data-part="transcript-toggle"]').click()
    audit = page.evaluate("""() => {
      const log = document.getElementById('h2-log');
      const all = Array.from(log.querySelectorAll('*'));
      return {scripts: log.querySelectorAll('script').length, imgs: Array.from(log.querySelectorAll('img')).map(i => i.getAttribute('src').slice(0, 5)),
        handlers: all.flatMap(e => Array.from(e.attributes).filter(a => a.name.startsWith('on')).map(a => e.localName + '.' + a.name)),
        pwned: window.__pwned === undefined ? null : window.__pwned, text: log.textContent};
    }""")
    assert audit['scripts'] == 0 and audit['handlers'] == [] and audit['pwned'] is None, audit
    assert set(audit['imgs']) <= {'data:'}
    assert audit['text'].count('<img src=x onerror=') >= 5  # shown as text: topic, focus, alt-free caption, transcript, detail
    sent = page.evaluate('window.__h2.sent')
    assert sent and all(hostile in s for s in sent)
    clean(h)


# ------------------------------------------------------------------ inside the real tutor view (H1's tutor.mjs)

def test_inside_the_real_tutor_view_create_mounts_in_the_composer(harness, tmp_path):
    """Read-only use of G4's chat harness: tutor.mjs builds the ctx and mounts this module."""
    from test_chat_tutor import boot
    h, page = boot(harness, tmp_path)
    page.wait_for_selector('#lh-panel-tutor [data-part="create"]', timeout=10000)
    page.click('#lh-panel-tutor [data-part="create"]')
    assert 'About: ' in page.locator('#lh-panel-tutor [data-part="create-about"]').inner_text()
    page.click('#lh-panel-tutor .lh-create-item[data-kind="image"]')
    c = page.locator('#lh-panel-tutor .lh-mc[data-kind="image"]')
    c.wait_for(timeout=8000)
    page.wait_for_function("document.querySelector('#lh-panel-tutor .lh-mc[data-kind=image]').dataset.state !== 'queued'")
    assert c.get_attribute('data-state') in ('failed', 'unavailable', 'done')  # this fixture serves no Create route
    assert page.locator('#lh-panel-tutor textarea').count() == 1  # H1: the composer's own, nothing of ours
    assert page.locator('#lh-panel-tutor button[type=submit]').count() == 1


# ------------------------------------------------- the remembered pre-generation choices

def wait_post(page, n=1):
    page.wait_for_function("window.__h2.api.calls.filter(c => c.method === 'POST' && c.path.includes('/content/create')).length >= %d" % n)


def test_a_creation_from_the_tutor_chat_is_asked_for_the_remembered_way(harness):
    """The choices made in the Content studio (or saved last time) reach the tutor's brief even when
    the learner starts from the composer's Create button: same request, wherever it was started."""
    h, page = open_h2(harness, {'create': {'length': 'short', 'styles': ['analogy', 'misconception']}})
    choose(page, 'narration')
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert body['styles'] == ['analogy', 'misconception'], body
    assert body['length'] == 'short', body
    # Wait for the card to reach 'waiting' rather than reading it the instant the POST returns: the
    # card is appended 'queued' and only shows 'waiting' once the server's answer is drawn onto it.
    assert card(page, 'narration', 'waiting').get_attribute('data-state') == 'waiting'
    clean(h)


def test_a_slide_script_takes_the_length_but_never_a_style(harness):
    h, page = open_h2(harness, {'create': {'length': 'long', 'styles': ['analogy']}})
    choose(page, 'video')
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert body['length'] == 'long' and 'styles' not in body, body
    clean(h)


def test_a_kind_with_no_course_words_is_never_given_a_choice(harness):
    """A diagram is drawn from the topic, so the remembered style and length must not be sent --
    the request stays exactly the shape it has always been."""
    h, page = open_h2(harness, {'create': {'length': 'short', 'styles': ['analogy']}})
    choose(page, 'diagram')
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert 'styles' not in body and 'length' not in body, body
    assert set(body) == {'slot', 'kind', 'topic', 'section_id'}, body
    clean(h)


def test_nothing_chosen_reads_exactly_as_it_did_before(harness):
    """The app's own default is applied by the backend, not invented here: with nothing saved the
    card must send the plain request."""
    h, page = open_h2(harness, {'create': {'length': '', 'styles': []}})
    choose(page, 'narration')
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert set(body) == {'slot', 'kind', 'topic', 'section_id'}, body
    clean(h)


def test_a_deck_offers_its_size_and_a_diagram_its_shape(harness):
    """The two presets the backend already honours but no view offered: a deck's size and a
    diagram's shape. Each row shows only for the kind about to be created, and it starts on whatever
    was saved (nothing saved -> let the tutor decide), so the menu never carries a choice a kind
    cannot use and never a chosen value the learner did not make."""
    h, page = open_h2(harness, {'create': {'deck_size': 'deep', 'diagram_kind': 'flow'}})
    page.click('[data-part="create"]')
    deck = page.locator('[data-row="deckRow"]')
    diagram = page.locator('[data-row="diagramRow"]')
    assert deck.is_hidden() and diagram.is_hidden()
    page.locator('.lh-create-item[data-kind="flashcards"]').focus()
    page.wait_for_selector('[data-row="deckRow"]:not([hidden])')
    assert diagram.is_hidden()
    assert page.locator('[data-row="deckRow"]').inner_text().startswith('How many')
    assert page.locator('[data-row="deckRow"] .lh-small').inner_text() == 'How many'
    # The rows are built from the settings answer, which may land after the menu opens: wait for the
    # chips themselves before reading them, rather than assuming they arrived with the row.
    page.wait_for_selector('[data-row="deckRow"] .lh-preset-pick')
    labels = page.eval_on_selector_all('[data-row="deckRow"] .lh-preset-pick', 'els => els.map(e => e.textContent)')
    assert labels == ['Let the tutor decide', 'Quick drill', 'Standard set', 'Deep set']
    pressed = page.locator('[data-row="deckRow"] .lh-preset-pick[aria-pressed="true"]')
    assert pressed.inner_text() == 'Deep set'  # the remembered size is shown as chosen
    page.locator('.lh-create-item[data-kind="diagram"]').focus()
    page.wait_for_selector('[data-row="diagramRow"]:not([hidden])')
    assert deck.is_hidden()
    shapes = page.eval_on_selector_all('[data-row="diagramRow"] .lh-preset-pick', 'els => els.map(e => e.textContent)')
    assert shapes == ['Let the tutor decide', 'Flow', 'Sequence', 'Concept map']
    assert page.locator('[data-row="diagramRow"] .lh-preset-pick[aria-pressed="true"]').inner_text() == 'Flow'
    clean(h)


def test_choosing_a_deck_size_asks_for_it_and_nothing_chosen_sends_nothing(harness):
    """A size picked by hand reaches the brief; the row's own default ("Let the tutor decide") sends
    no key at all, so the request stays exactly the shape it has always been."""
    h, page = open_h2(harness)
    page.click('[data-part="create"]')
    page.locator('.lh-create-item[data-kind="quiz"]').focus()
    page.wait_for_selector('[data-row="deckRow"] .lh-preset-pick')
    assert page.locator('[data-row="deckRow"] .lh-preset-pick[aria-pressed="true"]').inner_text() == 'Let the tutor decide'
    page.locator('[data-row="deckRow"] .lh-preset-pick[data-value="standard"]').click()
    page.locator('.lh-create-item[data-kind="quiz"]').click()
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert body['deck_size'] == 'standard', body
    assert 'diagram_kind' not in body and 'styles' not in body and 'length' not in body, body
    clean(h)

    h2, page2 = open_h2(harness)
    page2.click('[data-part="create"]')
    page2.click('.lh-create-item[data-kind="flashcards"]')
    wait_post(page2)
    plain = calls(page2, 'POST', '/content/create')[0]['body']
    assert 'deck_size' not in plain and 'diagram_kind' not in plain, plain
    assert set(plain) == {'slot', 'kind', 'topic', 'section_id'}, plain
    clean(h2)


def test_choosing_a_diagram_shape_asks_for_it(harness):
    h, page = open_h2(harness)
    page.click('[data-part="create"]')
    page.locator('.lh-create-item[data-kind="diagram"]').focus()
    page.wait_for_selector('[data-row="diagramRow"] .lh-preset-pick')
    page.locator('[data-row="diagramRow"] .lh-preset-pick[data-value="concept_map"]').click()
    page.locator('.lh-create-item[data-kind="diagram"]').click()
    wait_post(page)
    body = calls(page, 'POST', '/content/create')[0]['body']
    assert body['diagram_kind'] == 'concept_map', body
    assert 'deck_size' not in body, body
    clean(h)


def test_a_finished_artifact_can_be_judged_and_the_reason_is_stored(harness):
    """Everything generated can be liked or disliked, with the reason in the learner's own words, and
    it is stored against the artifact's OWN id -- which is what makes it readable later by an agent
    working out what actually taught well. A card still being made carries no such row."""
    h, page = open_h2(harness)
    choose(page, 'image')
    card(page, 'image', 'done')
    assert page.locator('.lh-mc[data-kind="image"] [data-part="feedback"]').count() == 1
    like = page.locator('[data-part="feedback-like"]')
    assert like.get_attribute('aria-pressed') == 'false'
    like.click()
    page.wait_for_function('window.__h2.api.feedback.length === 1')
    sent = page.evaluate('window.__h2.api.feedback[0]')
    assert sent['kind'] == 'image' and sent['verdict'] == 'like', sent
    assert sent['course_id'] == 'math-analysis' and sent['target_id'].startswith('cg-'), sent
    page.wait_for_function("document.querySelector('[data-part=feedback-like]').getAttribute('aria-pressed') === 'true'")

    # The reason travels with the verdict, and pressing the same button again takes the judgement back.
    page.locator('[data-part="feedback-note"]').fill('the picture had no labels')
    page.locator('[data-part="feedback-save"]').click()
    page.wait_for_function('window.__h2.api.feedback.length === 2')
    assert page.evaluate('window.__h2.api.feedback[1]')['comment'] == 'the picture had no labels'
    like.click()
    page.wait_for_function('window.__h2.api.feedback.length === 3')
    assert page.evaluate('window.__h2.api.feedback[2]')['verdict'] == ''
    clean(h)


def test_the_menu_can_choose_which_model_writes_the_script(harness):
    """The tutor bar has always been able to switch the model; this menu could not, so a learner
    asking for a script had no way to say *who writes it* without leaving the menu they were in. The
    row reads the session's OWN model state, so the composer's picker and this one are one switch,
    and the list is every model KiroCrew offers plus the course default. It is the composer's own
    listbox, never a native select: the tutor panel is required to carry no select at all."""
    h, page = open_h2(harness)
    page.click('[data-part="create"]')
    page.wait_for_selector('[data-part="create-model-row"]:not([hidden])')
    assert page.locator('[data-part="create-model-pop"] select').count() == 0
    page.locator('[data-part="create-model"]').click()
    page.wait_for_selector('[data-part="create-model-pop"]:not([hidden])')
    opts = page.evaluate("Array.from(document.querySelectorAll('[data-part=create-model-list] [role=option]'))"
                         ".map(o => [o.dataset.value, o.textContent])")
    assert opts[0][1].startswith('Course default (Auto'), opts
    ids = [o[0] for o in opts]
    assert 'qwen::qwen3.8-flash-next' in ids and 'deepseek::deepseek-flash' in ids, ids
    # The live model is what the row shows -- not the course default, which is what a fresh session
    # would be on.
    selected = page.evaluate("document.querySelector('[data-part=create-model-list] [aria-selected=true]').dataset.value")
    assert selected == 'qwen::qwen3.8-flash-next', selected
    page.locator('[data-part="create-model-list"] [data-value="deepseek::deepseek-flash"]').click()
    page.wait_for_function('window.__h2.modelPicks.length === 1')
    assert page.evaluate('window.__h2.modelPicks') == ['deepseek::deepseek-flash']
    clean(h)


def test_a_retry_asks_the_same_way_it_asked_the_first_time(harness):
    h, page = open_h2(harness, {'behaviour': {'narration': 'fail'}, 'create': {'length': 'long', 'styles': ['story']}})
    choose(page, 'narration')
    wait_post(page)
    c = card(page, 'narration', 'failed')
    c.locator('[data-part="retry"]').click()
    wait_post(page, 2)
    body = calls(page, 'POST', '/content/create')[1]['body']
    assert body['styles'] == ['story'] and body['length'] == 'long', body
    clean(h)


# ------------------------------------------------------------------ screenshots

ALL = [('image', None), ('diagram', None), ('narration', None), ('podcast', None), ('video', None), ('flashcards', None), ('quiz', None)]


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_h2_screenshots(harness, shots_dir, theme):
    h, page = open_h2(harness, {'theme': theme}, color_scheme=theme, viewport=(1000, 900))
    page.click('[data-part="create"]')
    page.fill('[data-part="create-prompt"]', 'just the definition')
    page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    box = page.locator('[data-part="create-menu"]').bounding_box()
    assert box['y'] >= 0 and box['y'] + box['height'] <= 900, box  # never clipped off the top
    page.screenshot(path=str(shots_dir / f'h2-menu-{theme}.png'))
    page.keyboard.press('Escape')
    for kind, _ in ALL:
        choose(page, kind)
        if kind == 'diagram':
            card(page, 'diagram', 'waiting')
            page.evaluate('t => window.__h2.reply(t)', FENCED)
        card(page, kind, 'done')
    page.locator('.lh-mc[data-kind="podcast"] [data-part="transcript-toggle"]').click()
    mine = page.evaluate("""() => {
      const scopes = [document.querySelector('.lh-create'), ...document.querySelectorAll('.lh-mc')];
      return {textareas: scopes.reduce((n, s) => n + s.querySelectorAll('textarea').length, 0),
        submits: scopes.reduce((n, s) => n + Array.from(s.querySelectorAll('button')).filter(b => b.type !== 'button').length, 0),
        prompt: document.querySelector('[data-part=create-prompt]').type};
    }""")
    assert mine == {'textareas': 0, 'submits': 0, 'prompt': 'text'}, mine  # H1: no textarea / submit in the tutor panel    # The other states, in a second session of the same page: unavailable, failed, waiting.
    page.evaluate("""async () => {
      const {createHarnessApi, fakeCtx} = await import('./h2-create-api.mjs');
      const api = createHarnessApi({behaviour: {narration: 'unavailable', image: 'fail', podcast: 'tutor'}});
      const made = fakeCtx({api, root: document.getElementById('app'), log: document.getElementById('h2-log'),
        composerSlot: document.createElement('span'), canSend: false});
      await window.__h2.mod.createResource(made.ctx, 'narration', {});
      await window.__h2.mod.createResource(made.ctx, 'image', {});
      await window.__h2.mod.createResource(made.ctx, 'podcast', {prompt: 'only the epsilon definition'});
    }""")
    card(page, 'narration', 'unavailable')
    card(page, 'image', 'failed')
    card(page, 'podcast', 'waiting')
    page.wait_for_function("Array.from(document.querySelectorAll('.lh-mc img')).every(i => i.complete)")
    shots = []
    for i, el in enumerate(page.locator('.lh-mc').all()):
        name = f"h2-card-{el.get_attribute('data-kind')}-{el.get_attribute('data-state')}-{theme}.png"
        el.scroll_into_view_if_needed()
        el.screenshot(path=str(shots_dir / name))
        shots.append(name)
    page.locator('#h2-log').screenshot(path=str(shots_dir / f'h2-cards-{theme}.png'))
    kinds = {n.split('-')[2] for n in shots}
    assert kinds == set(KINDS)
    assert any('-unavailable-' in n for n in shots) and any('-failed-' in n for n in shots) and any('-waiting-' in n for n in shots)
    bg = page.evaluate("getComputedStyle(document.querySelector('.lh-mc')).backgroundColor")
    assert bg != 'rgba(0, 0, 0, 0)'
    clean(h)


def test_a_session_that_cannot_switch_the_model_hides_the_row(harness):
    """The row must never be a control that looks live and does nothing.

    It shipped reading the model STATE alone: `tutor.mjs` handed this card a session carrying
    `state()` and not `setModel`/`loadModels`, so on the running app the row showed the current model
    and picking another silently did nothing. Every UI test passed anyway, because the harness stubbed
    the switch. This case is the one that fails when the row is drawn from a session that cannot
    switch, so the pair (this test, and tutor.mjs passing the methods) is what pins it.
    """
    h, page = open_h2(harness, config={'switchModel': False})
    page.click('[data-part="create"]')
    page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    assert page.locator('[data-part="create-model-row"]:not([hidden])').count() == 0
    # The control itself is built either way; what matters is that the learner cannot see or reach it.
    assert page.locator('[data-part="create-model"]').is_visible() is False
    clean(h)
