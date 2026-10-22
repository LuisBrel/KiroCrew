"""The Content studio's ONE script flow: write -> read -> approve (or ask for a change).

Chromium (Python Playwright, file://, no network). Drives the REAL
ui/app/content-studio.mjs through tests/ui/harness/studio-make.html, which mounts it with the
app-shaped ctx (real store + api) and a stand-in chat session in chat.mjs's own shape. The
content routes are served by patching the mounted transport in-page, because the frozen
harness only answers the routes it was written for.

What is asserted: no saved-script <select> and no separate "Ask the tutor" button in the maker
rows; the row's action opens the scope + brief dialog; the request handed over carries the scope
words and the learner's brief verbatim; a NEW script id (polled from GET courses/<id>/content) is
read from GET courses/<id>/content/scripts/<sid> and shown as plain preview text; and only
Approving posts POST courses/<id>/content/jobs with that script id. A no-session studio renders
with the write action disabled.
"""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
PAGE = LH / 'tests' / 'ui' / 'harness' / 'studio-make.html'
STUDIO = 'ui/app/content-studio.mjs'
COURSE = 'math-analysis'

FIRST = 'cs-' + 'b' * 24
SECOND = 'cs-' + 'c' * 24
JOB = 'cg-' + 'a' * 24


def url(rel):
    return (LH / rel).resolve().as_uri()


# Pure modules import dom.mjs, which touches `document` only when called; give node a tiny one.
DOM_SHIM = "globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};\n"


def open_studio(harness, config=None):
    """The studio on the makes harness, drawn once its makers, scripts and outline have answered."""
    h = harness(viewport=(1100, 1000))
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
    h.page.goto(PAGE.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    h.page.wait_for_selector('[data-part="backends"] > li', timeout=15000)
    h.page.wait_for_function("document.querySelectorAll('[data-part=\"studio-write\"]').length === 4", timeout=15000)
    return h, h.page


def clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def serve_scripts(page):
    """Answer the two script routes from the page, and record the job the studio posts.

    The studio's own transport object is patched in place, so every call it makes for the rest of
    the flow goes through these answers -- the real rendering, polling and DOM work stay unchanged.
    """
    page.evaluate("""() => {
      const api = window.__studio.api;
      window.__scripts = [];
      window.__scriptText = {};
      window.__jobs = [];
      const realGet = api.get.bind(api), realPost = api.post.bind(api);
      api.get = path => {
        if (path.endsWith('/content')) {
          return Promise.resolve({course_id: 'math-analysis', jobs: [], scripts: window.__scripts.slice(), variants: []});
        }
        if (path.includes('/content/scripts/')) {
          const id = decodeURIComponent(path.split('/').pop());
          return window.__scriptText[id] ? Promise.resolve(window.__scriptText[id])
                                        : Promise.reject(new Error('HTTP 404: unknown script'));
        }
        return realGet(path);
      };
      api.post = (path, body) => {
        if (path.endsWith('/content/jobs')) {
          window.__jobs.push(body);
          return Promise.resolve({started: true, job_id: 'cg-' + 'a'.repeat(24), backend: body.backend,
                                  status: 'queued', script_id: body.script_id});
        }
        return realPost(path, body);
      };
    }""")


def add_script(page, script_id, scenes, title):
    page.evaluate("""([id, scenes, title]) => {
      window.__scripts = [{script_id: id, kind: 'narration', title, created_at: '2026-10-21T10:00:00Z',
                           scope: 'section:s-1-2'}];
      window.__scriptText[id] = {script_id: id, course_id: 'math-analysis', kind: 'narration', title,
                                 created_at: '2026-10-21T10:00:00Z', scope: 'section:s-1-2',
                                 payload: {title, language: 'en', scenes}};
    }""", [script_id, scenes, title])


def test_the_maker_rows_have_no_saved_script_select_and_one_write_action(harness):
    """The old flow's dropdown and its second 'Ask the tutor' button are gone; every ready maker
    still shows its pill and one primary action, and a maker that is not ready stays disabled."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    # The frozen harness answers "every backend ready"; make the image maker not-configured through
    # the mounted transport, then re-enter the view so the rows are drawn from that answer.
    page.evaluate("""() => {
      const api = window.__studio.api;
      const realGet = api.get.bind(api);
      api.get = path => path === '/apps/learning-hub/api/content/backends'
        ? Promise.resolve({backends: ['narration', 'podcast', 'image', 'narrated-slides', 'variant'].map(backend =>
            backend === 'image'
              ? {backend, state: 'not-configured', detail: 'No image model is set yet', fix: 'content.image.model_id'}
              : {backend, state: 'ready'})})
        : realGet(path);
      const store = window.__studio.store;
      store.set({route: {...store.get().route, view: 'home'}});
      store.set({route: {...store.get().route, view: 'studio'}});
    }""")
    page.wait_for_function(
        "document.querySelector('[data-part=\"backends\"] > li[data-backend=\"image\"] [data-part=\"pill\"]').textContent === 'Needs setup'",
        timeout=10000)
    assert page.locator('[data-part="backends"] select').count() == 0
    assert page.locator('[data-part="backends"] button', has_text='Ask the tutor').count() == 0
    rows = page.locator('[data-part="backends"] > li')
    assert [rows.nth(i).get_attribute('data-backend') for i in range(rows.count())] == \
        ['narration', 'podcast', 'image', 'narrated-slides', 'variant']
    narration = page.locator('[data-part="studio-write"][data-backend="narration"]')
    assert narration.inner_text() == 'Write & make' and narration.is_enabled()
    # The not-ready maker keeps its state pill, its reason and its fix line.
    row = page.locator('[data-part="backends"] > li[data-backend="image"]')
    assert row.locator('[data-part="pill"]').inner_text() == 'Needs setup'
    disabled = page.locator('[data-part="studio-write"][data-backend="image"]')
    assert disabled.is_disabled()
    assert page.locator('#' + disabled.get_attribute('aria-describedby')).inner_text() == 'No image model is set yet'
    assert row.locator('[data-part="fix"] code').inner_text() == 'content.image.model_id'
    clean(h)


def test_the_write_action_opens_a_scope_and_brief_dialog(harness):
    """One press opens the script dialog: the scope chips are the guide's own practice scopes
    (default: the section being read), and the brief box is there to write in."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    chips = dialog.locator('[data-part="studio-script-scope"]')
    assert [chips.nth(i).get_attribute('data-scope') for i in range(chips.count())] == \
        ['course', 'unit:u1', 'section:s-1-1', 'section:s-1-2', 'unit:u2', 'section:s-2-1']
    assert chips.nth(3).get_attribute('aria-pressed') == 'true'          # the section being read
    prompt = dialog.locator('[data-part="studio-script-prompt"]')
    assert prompt.is_visible() and prompt.input_value() == ''
    assert dialog.locator('[data-part="studio-script-write"]').inner_text() == 'Write the script'
    assert dialog.locator('[data-part="studio-script-preview"]').is_hidden()
    # No native select for the scope either: they are the app's own pick buttons.
    assert dialog.locator('select').count() == 0
    clean(h)


def test_a_pending_tool_approval_is_answered_in_the_dialog(harness):
    """The tutor's own tool gate can stop the write. The dialog asks here, on the same session,
    instead of leaving the flow stalled until the host declines the tools."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    box = dialog.locator('[data-part="studio-script-approval"]')
    assert box.is_hidden()
    page.evaluate("""() => { window.__studio.state.approval = {tool: 'save_content_script',
      toolInput: '{\"kind\":\"narration\"}'}; window.__studio.emit(); }""")
    box.wait_for(timeout=5000)
    assert 'save_content_script' in box.inner_text()
    assert 'narration' in box.inner_text()
    box.get_by_role('button', name='Approve').click()
    page.wait_for_function('window.__studio.approvals.length === 1', timeout=5000)
    assert page.evaluate('window.__studio.approvals[0]') == 'approved'
    assert box.is_hidden()
    clean(h)


def test_the_dialog_chooses_the_model_that_writes_the_script(harness):
    """The creation names and changes the writer at the point of use — not a hidden Qwen default."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    row = dialog.locator('[data-part="studio-script-model-row"]')
    row.wait_for(timeout=10000)
    assert 'Qwen 3.8 Flash Next' in row.inner_text()
    assert 'Written by' in row.inner_text()
    # The same host list the tutor bar uses: open it, pick the routed model.
    dialog.locator('[data-part="studio-script-model"]').click()
    option = dialog.locator('[data-part="studio-script-model-list"] [role="option"]',
                            has_text='DeepSeek V4 Flash (OpenRouter)')
    option.click()
    page.wait_for_function('window.__studio.picks.length === 1', timeout=5000)
    assert page.evaluate('window.__studio.picks[0]') == 'openrouter::deepseek/deepseek-v4-flash'
    page.wait_for_function(
        "document.querySelector('[data-part=\"studio-script-model-row\"]').textContent.includes('DeepSeek V4 Flash')",
        timeout=5000)
    # And the course default is reachable back: choosing it clears the per-conversation pick.
    dialog.locator('[data-part="studio-script-model"]').click()
    dialog.locator('[data-part="studio-script-model-list"] [role="option"][data-value=""]').click()
    page.wait_for_function('window.__studio.picks.length === 2', timeout=5000)
    assert page.evaluate('window.__studio.picks[1]') is None
    page.wait_for_function(
        "document.querySelector('[data-part=\"studio-script-model-row\"]').textContent.includes('Qwen 3.8 Flash Next')",
        timeout=5000)
    # And the preview names the model that wrote the script, once one arrives.
    clean(h)


def test_an_unreadable_model_list_says_so_on_the_row(harness):
    """The warning must be visible without opening the picker."""
    h, page = open_studio(harness, {'section': 's-1-2', 'modelsState': 'unavailable'})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    row = page.locator('[data-part="studio-script-model-row"]')
    row.wait_for(timeout=20000)
    assert 'could not be loaded; the current model will be used' in row.inner_text()
    clean(h)


def test_a_fresh_page_binds_the_tutor_before_sending(harness):
    """Landing straight on the studio must not leave the request in a draft box: the flow binds
    the course's session once (the same bind the Tutor does), then sends."""
    h, page = open_studio(harness, {'section': 's-1-2', 'bind': 'late'})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    dialog.locator('[data-part="studio-script-write"]').click()
    page.wait_for_function('window.__studio.binds.length === 1', timeout=10000)
    page.wait_for_function('window.__studio.sends.length === 1', timeout=10000)
    assert page.evaluate('window.__studio.drafts.length') == 0
    clean(h)


def test_write_waits_for_an_in_flight_bind(harness):
    """Clicking Write while the dialog's first bind is still opening must wait, not give up."""
    h, page = open_studio(harness, {'section': 's-1-2', 'bind': 'late', 'bindSlowMs': 1500})
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    dialog.locator('[data-part="studio-script-write"]').click()
    page.wait_for_function('window.__studio.sends.length === 1', timeout=12000)
    assert page.evaluate('window.__studio.binds.length') >= 1
    assert 'Nothing was sent' not in dialog.inner_text()
    clean(h)


def test_the_tutor_writes_it_the_preview_shows_it_and_approve_posts_the_job(harness):
    """The request carries the scope words plus the learner's brief verbatim; only a NEW script id
    is read and shown; Approve posts POST content/jobs with that id and closes the dialog."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    serve_scripts(page)
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    brief = 'Explain convergence with a shopping analogy, and keep it short.'
    dialog.locator('[data-part="studio-script-prompt"]').fill(brief)
    dialog.locator('[data-part="studio-script-write"]').click()
    # The request went to the course's own session, with the scope in words and the brief verbatim.
    page.wait_for_function('window.__studio.sends.length === 1', timeout=10000)
    page.wait_for_function(
        "document.querySelector('[data-part=\"studio-script-status\"]').textContent.startsWith('Sent — waiting')",
        timeout=10000)
    sent = page.evaluate('window.__studio.sends[0]')
    assert 'Only use the section 1.2 Series: Definition and Convergence of this course.' in sent
    assert 'Save the script with scope "section:s-1-2".' in sent
    assert brief in sent and 'save_content_script' in sent
    modes = [c for c in page.evaluate('window.__studio.calls') if c['path'] == '/api/chat/mode']
    assert modes and modes[-1]['body'] == {'mode': 'trust', 'slot': 'learning-math-analysis-tutor-1'}
    # Nothing is claimed while no new script exists.
    assert page.evaluate('window.__scripts.length') == 0
    page.wait_for_timeout(2500)
    assert dialog.locator('[data-part="studio-script-preview"]').is_hidden()
    # The tutor saves a NEW script: the poll finds it, reads its words, and only then previews.
    add_script(page, FIRST, [{'id': 's1', 'narration': 'A series adds up its terms.'},
                             {'id': 's2', 'narration': 'Convergence means the total settles.'}],
               'Convergence, for the ear')
    text = dialog.locator('[data-part="studio-script-text"]')
    text.wait_for(timeout=15000)
    words = text.text_content()
    assert 'Scene 1' in words and 'A series adds up its terms.' in words
    assert 'Scene 2' in words and 'Convergence means the total settles.' in words
    assert 'Narrator:' in words
    # The preview is plain text, never markup.
    assert text.locator('*').count() == 0
    assert dialog.locator('[data-part="studio-script-approve"]').inner_text() == 'Approve & generate'
    assert page.evaluate('window.__jobs.length') == 0
    dialog.locator('[data-part="studio-script-approve"]').click()
    page.wait_for_function('window.__jobs.length === 1', timeout=10000)
    assert page.evaluate('window.__jobs[0]') == {'script_id': FIRST, 'backend': 'narration'}
    page.wait_for_selector('dialog[data-part="studio-script-dialog"]', state='detached', timeout=10000)
    clean(h)


def test_ask_for_a_change_sends_a_revision_and_previews_the_next_new_script(harness):
    """'Ask for a change' hands a follow-up asking for save_content_script, snapshots again and
    replaces the preview only when another NEW id appears."""
    h, page = open_studio(harness, {'section': 's-1-2'})
    serve_scripts(page)
    page.locator('[data-part="studio-write"][data-backend="narration"]').click()
    dialog = page.locator('dialog[data-part="studio-script-dialog"]')
    dialog.wait_for(timeout=10000)
    dialog.locator('[data-part="studio-script-write"]').click()
    page.wait_for_function('window.__studio.sends.length === 1', timeout=10000)
    add_script(page, FIRST, [{'id': 's1', 'narration': 'First draft.'}], 'First draft')
    dialog.locator('[data-part="studio-script-text"]').wait_for(timeout=15000)
    assert 'First draft.' in dialog.locator('[data-part="studio-script-text"]').text_content()
    dialog.locator('[data-part="studio-script-change-open"]').click()
    change = dialog.locator('[data-part="studio-script-change"]')
    change.fill('Make the second scene simpler, and name the theorem.')
    dialog.locator('[data-part="studio-script-change-send"]').click()
    page.wait_for_function('window.__studio.sends.length === 2', timeout=10000)
    revision = page.evaluate('window.__studio.sends[1]')
    assert 'Please revise the narration script you saved for "First draft".' in revision
    assert 'Make the second scene simpler, and name the theorem.' in revision
    assert 'save_content_script' in revision
    modes = [c for c in page.evaluate('window.__studio.calls') if c['path'] == '/api/chat/mode']
    assert len(modes) == 1, 'trust is armed once per conversation, not on every hand-over'
    # The old preview stays until a genuinely new id is saved.
    page.wait_for_timeout(2500)
    assert 'First draft.' in dialog.locator('[data-part="studio-script-text"]').text_content()
    page.evaluate("""([id]) => {
      window.__scripts = [{script_id: id, kind: 'narration', title: 'Second draft',
                           created_at: '2026-10-21T11:00:00Z', scope: 'section:s-1-2'}];
      window.__scriptText[id] = {script_id: id, course_id: 'math-analysis', kind: 'narration',
                                 title: 'Second draft', created_at: '2026-10-21T11:00:00Z',
                                 scope: 'section:s-1-2', payload: {scenes: [{id: 's1', narration: 'Simpler now.'}]}};
    }""", [SECOND])
    page.wait_for_function(
        "document.querySelector('[data-part=\"studio-script-text\"]').textContent.includes('Simpler now.')",
        timeout=15000)
    assert 'Second draft' in dialog.locator('[data-part="studio-script-preview"]').inner_text()
    dialog.locator('[data-part="studio-script-approve"]').click()
    page.wait_for_function('window.__jobs.length === 1', timeout=10000)
    assert page.evaluate('window.__jobs[0]') == {'script_id': SECOND, 'backend': 'narration'}
    clean(h)


def test_without_a_chat_session_the_write_action_is_disabled_and_says_what_to_do(harness):
    """No tutor session: the studio still draws its rows, but nothing can be sent and no slot,
    model or script is invented."""
    h, page = open_studio(harness, {'section': 's-1-2', 'session': 'absent'})
    write = page.locator('[data-part="studio-write"][data-backend="narration"]')
    assert write.is_disabled()
    assert page.locator('#' + write.get_attribute('aria-describedby')).inner_text() == (
        "Open the Tutor once to start this course's tutor conversation, then write the script here.")
    assert page.locator('dialog[data-part="studio-script-dialog"]').count() == 0
    clean(h)


def test_the_preview_helper_flattens_each_script_shape_to_plain_speaker_text(run_node):
    """`scriptPreview` is pure and exported, so the flattening it feeds the DOM can be checked
    away from the browser: scenes, podcast turns (with names), slides and the image brief."""
    out = run_node(DOM_SHIM + f"import * as s from {json.dumps(url(STUDIO))};\n" + r"""
const narration = s.scriptPreview('narration', {scenes: [
  {id: 's1', narration: ' A series adds its terms. '},
  {id: 's2', narration: 'Convergence means it settles.', delivery: 'warm'}]});
const podcast = s.scriptPreview('podcast', {names: {A: 'Ada', B: 'Ben'}, turns: [
  {speaker: 'A', text: 'Welcome.'}, {speaker: 'B', text: 'Thanks. '}]});
const slides = s.scriptPreview('slides', {slides: [
  {id: 's1', title: 'Terms', narration: 'What a term is.'},
  {id: 's2', narration: 'Partial sums.'}]});
const image = s.scriptPreview('image-brief', {prompt: 'A number line.', alt: 'A line with dots.',
  caption: 'Sums', negative_prompt: 'text'});
const brief = s.scriptBrief('narration', {title: 'Series', scope: 'section:s-1-2',
  label: '1.2 Series', brief: 'Keep it short.'}, {}, {});
const unit = s.scopeWords('unit:u1', 'Sequences');
const course = s.scopeWords('course', '');
console.log(JSON.stringify({narration, podcast, slides, image, brief, unit, course}));
""")
    assert out['narration'] == ('Scene 1\nNarrator: A series adds its terms.\n\n'
                                'Scene 2\nNarrator: Convergence means it settles.')
    assert out['podcast'] == 'Ada: Welcome.\n\nBen: Thanks.'
    assert out['slides'] == 'Slide 1 — Terms\nWhat a term is.\n\nSlide 2\nPartial sums.'
    assert out['image'] == 'Caption: Sums\n\nAlt text: A line with dots.\n\nPicture: A number line.\n\nAvoid: text'
    assert out['unit'] == 'Only use the unit Sequences.'
    assert out['course'] == ''
    assert out['brief'].startswith('Please write a narration script about "Series"')
    assert 'Only use the section 1.2 Series of this course.' in out['brief']
    assert 'Save the script with scope "section:s-1-2".' in out['brief']
    assert out['brief'].endswith('Keep it short.')
