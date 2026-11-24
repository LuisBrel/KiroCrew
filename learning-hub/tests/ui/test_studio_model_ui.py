"""The Content studio's Model row: which model writes the script, from the session's own state.

Chromium (Python Playwright, file://, no network). The first tests drive the REAL
ui/app/content-studio.mjs through tests/ui/harness/studio-model.html, which mounts it with the
app-shaped ctx (real store + api) and a STAND-IN chat session in chat.mjs's own shape
(state/busy/loadModels/setModel/subscribe). The row must be filled from that session and switch
it -- never from a list of our own -- and must be hidden when the session reports no model and
when there is no session at all. The last test is the app itself: the widening in main.mjs must
hand a view the same per-course session chat.mjs gives the tutor, so one switch serves both.
"""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
PAGE = LH / 'tests' / 'ui' / 'harness' / 'studio-model.html'
CHAT = (LH / 'ui' / 'app' / 'chat.mjs').resolve().as_uri()

MODELS = [{'id': 'auto', 'label': 'Auto (Kiro)'},
          {'id': 'qwen::qwen3.8-flash-next', 'label': 'Qwen 3.8 Flash Next'},
          {'id': 'deepseek::deepseek-flash', 'label': 'DeepSeek Flash'}]


def open_studio(harness, config=None, color_scheme='light'):
    h = harness(viewport=(1000, 900), color_scheme=color_scheme)
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
    h.page.goto(PAGE.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    # The row is drawn with the generation panel, once the course's saved scripts have answered.
    h.page.wait_for_selector('[data-part="studio"] [data-part="backends"]', timeout=15000)
    return h, h.page


def clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def options(page):
    return page.evaluate("Array.from(document.querySelectorAll('[data-part=studio-model-list] [role=option]'))"
                         ".map(o => [o.dataset.value, o.textContent])")


def test_the_studio_shows_the_sessions_model_and_switches_that_session(harness):
    """The row is the session's own state: it shows the model in force, offers the host's list plus
    the course default, reloads the list when it is opened, and picking another switches the very
    session the tutor's picker switches -- disabled while that switch is in flight."""
    h, page = open_studio(harness, {'models': MODELS, 'model': 'qwen::qwen3.8-flash-next',
                                    'defaultModel': 'auto', 'slowSwitch': True})
    row = page.locator('[data-part="studio-model-row"]')
    assert row.is_visible()
    assert row.locator('.lh-small').inner_text() == 'Model'
    trigger = page.locator('[data-part="studio-model"]')
    # The composer's own listbox, never a native select (the same rule the tutor panel carries).
    assert row.locator('select').count() == 0
    assert trigger.get_attribute('aria-label') == 'The model that writes the script: Qwen 3.8 Flash Next'
    assert trigger.is_enabled()
    # The list is read only when the row is opened (it is the host's GET /api/models, via the session).
    assert page.evaluate('window.__studio.loads.length') == 0
    trigger.click()
    page.wait_for_selector('[data-part="studio-model-pop"]:not([hidden])')
    assert page.evaluate('window.__studio.loads.length') >= 1
    assert options(page) == [['', 'Course default (Auto (Kiro))'],
                             ['qwen::qwen3.8-flash-next', 'Qwen 3.8 Flash Next'],
                             ['deepseek::deepseek-flash', 'DeepSeek Flash']]
    selected = page.evaluate("document.querySelector('[data-part=studio-model-list] [aria-selected=true]').dataset.value")
    assert selected == 'qwen::qwen3.8-flash-next'
    page.locator('[data-part="studio-model-list"] [data-value="deepseek::deepseek-flash"]').click()
    page.wait_for_function('window.__studio.picks.length === 1')
    assert page.evaluate('window.__studio.picks') == ['deepseek::deepseek-flash']
    assert trigger.is_disabled()                                   # the switch is in flight
    assert page.evaluate('window.__studio.state.modelBusy') is True
    page.evaluate('window.__studio.release()')                     # the host answered
    page.wait_for_function("document.querySelector('[data-part=studio-model]')"
                           ".getAttribute('aria-label') === 'The model that writes the script: DeepSeek Flash'")
    assert trigger.is_enabled()
    assert page.evaluate('window.__studio.state.model') == 'deepseek::deepseek-flash'
    clean(h)


def test_a_session_that_reports_no_model_shows_no_model_control(harness):
    """A stand-in session that knows no model (the tutor was never opened): nothing is shown, rather
    than a list invented here."""
    h, page = open_studio(harness, {'models': []})
    row = page.locator('[data-part="studio-model-row"]')
    assert row.count() == 1 and row.is_hidden()
    assert page.locator('[data-part="studio-model"]').is_hidden()
    assert page.locator('[data-part="studio-model-pop"]').count() <= 1
    assert page.locator('[data-part="studio-model-pop"]:not([hidden])').count() == 0
    clean(h)


def test_without_a_session_the_studio_shows_no_model_control(harness):
    h, page = open_studio(harness, {'session': 'absent'})
    assert page.locator('[data-part="studio-model-row"]').is_hidden()
    clean(h)


def test_the_app_hands_a_view_the_same_session_its_tutor_would_build(harness):
    """main.mjs's ctx.chatSession and chat.mjs's own registry must be ONE session per study topic, so the
    Studio's row switches what the tutor bar switches. Opened before any tutor visit, that session
    reports no model, so the Studio still shows no control."""
    h = harness(viewport=(1280, 1000))
    page = h.open({'fixtures': ['shell', 'practice']}, '#/math-analysis/unit-1/sec-1-3/studio')
    page.wait_for_selector('#lh-panel-studio[data-state="ready"]')
    out = page.evaluate("""async () => {
      const ctx = window.__lhHandle.ctx;
      const first = ctx.chatSession('math-analysis');
      const again = ctx.chatSession('math-analysis');
      const chat = await import(%s);
      const {unit, section} = ctx.store.get().route;
      const tutors = chat.chatSession(ctx.api, 'math-analysis', {topicId: first.state().topicId, guideLocation: {unit, section: section || null}});
      const row = document.querySelector('[data-part="studio-model-row"]');
      return {one: first === again && first === tutors,
              surface: ['state', 'busy', 'loadModels', 'setModel', 'subscribe'].map(k => typeof first[k]),
              row: !!row, visible: !!row && row.offsetParent !== null, model: first.state().model};
    }""" % json.dumps(CHAT))
    assert out['one'] is True, 'one session per topic, whatever asks for it'
    assert out['surface'] == ['function'] * 5
    assert out['row'] is True and out['visible'] is False
    assert out['model'] is None
    clean(h)
