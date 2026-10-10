"""R17 K8 (gap G1): the animated step-by-step explainer, in Chromium over file:// (no network).

The page mounts the REAL ui/app/views/tutor-create.mjs and ui/app/media-cards.mjs with H2's
fake tutor ctx (harness/h2-create-api.mjs fakeCtx); its api calls a Playwright-exposed
Python function that runs the REAL backend dispatch (server.dispatch -> content_routes ->
create_resources -> explainer) in this test process on a temp app data root. Every content
maker is "not installed" and no job may start, so the explainer has to be made offline from
the bundled math-analysis study package (read only).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LH / 'backend'))
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402
from content import config, fakes, registry  # noqa: E402

UI = LH / 'ui' / 'app'
HARNESS = pathlib.Path(__file__).resolve().parent / 'harness'
COURSE = 'math-analysis'
SLOT = 'learning-math-analysis-tutor-1'          # fakeCtx's conversation
API_SLOT = 'learning-math-analysis-g1-direct'    # the direct backend call below
SECTION_ID = 's-1-2'
SECTION_TITLE = 'Series: Definition and Convergence'
CREATE = '/apps/learning-hub/api/courses/math-analysis/content/create'

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>G1 explainer</title>
<link rel="stylesheet" href="__CSS__"></head><body style="margin:0">
<div id="app" class="lh-app"><section class="lh-card" aria-label="Course tutor" style="max-width:860px;margin:16px auto">
<ol id="h2-log" class="lh-log" aria-label="Conversation with your tutor" style="list-style:none;padding:0"></ol>
<div><span id="g1-slot" data-part="composer-slot"></span><label class="lh-vh" for="h2-box">Message your tutor</label>
<textarea id="h2-box"></textarea></div></section></div>
<script type="module">
import {fakeCtx} from '__API__';
async function call(method, path, body) {
  const out = await window.lhBackend(method, path, body === undefined ? null : body);
  if (out && typeof out === 'object' && out.__status) { const e = new Error(`HTTP ${out.__status}: ${out.error}`); e.status = out.__status; throw e; }
  return out;
}
const api = {get: p => call('GET', p), post: (p, b) => call('POST', p, b), tutorSaved: () => {}};
const made = fakeCtx({api, root: document.getElementById('app'), log: document.getElementById('h2-log'),
  composerSlot: document.getElementById('g1-slot'), sectionTitle: __TITLE__, sectionId: __SECTION__});
const mod = await import('__CREATE__');
window.__g1 = {...made, handle: mod.mountCreate(made.ctx)};
window.__lhReady = true;
</script></body></html>
"""


def backend(method, path, body):
    """The in-process bridge: the app's own dispatch, errors as {__status} (server.py's codes)."""
    rest = path.split('/apps/learning-hub', 1)[-1]
    try:
        return server.dispatch(None, method, rest, body if method == 'POST' else None)
    except ValueError as exc:
        return {'__status': 400, 'error': str(exc)}
    except KeyError:
        return {'__status': 404, 'error': 'not found'}
    except Exception as exc:  # noqa: BLE001 -- the page sees a 503 like the real handler
        return {'__status': 503, 'error': f'{type(exc).__name__}: {exc}'}


@pytest.fixture
def data(tmp_path, monkeypatch):
    """Temp app data, every maker 'not-installed', no job and no subprocess allowed."""
    root = tmp_path / 'data'
    monkeypatch.setattr(config, 'app_data', lambda: root)
    monkeypatch.setattr(study_timer, '_app_data', lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(fakes.fake_backends('not-installed'), launcher=lambda job_id: pytest.fail('no job may start'))

    def forbidden(*args, **kwargs):
        raise AssertionError(f'subprocess called: {args[:1]}')
    monkeypatch.setattr(subprocess, 'run', forbidden)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    yield root
    registry.restore(previous)


def expected_steps():
    """Steps of the section's worked example the explainer walks: the one with the most steps
    (4 in the bundled package today), read straight from study_package.json."""
    path = practice.package_path(COURSE, practice.protocol_root())
    contract = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    section = next(s for u in contract['units'] for s in u['sections'] if str(s.get('number')) == '1.2')
    assert section['title'] == SECTION_TITLE
    return max(len(e.get('steps') or []) for e in section['worked_examples'])


def open_page(harness, tmp_path, reduced=False, clock=False):
    page_file = tmp_path / ('g1-reduced.html' if reduced else 'g1.html')
    page_file.write_text(PAGE.replace('__CSS__', (UI / 'lh.css').resolve().as_uri())
                         .replace('__API__', (HARNESS / 'h2-create-api.mjs').resolve().as_uri())
                         .replace('__CREATE__', (UI / 'views' / 'tutor-create.mjs').resolve().as_uri())
                         .replace('__TITLE__', json.dumps(SECTION_TITLE)).replace('__SECTION__', json.dumps(SECTION_ID)),
                         encoding='utf-8')
    h = harness(viewport=(1100, 1000), reduced_motion='reduce' if reduced else 'no-preference')
    if clock:
        h.page.clock.install(time='2026-10-04T10:00:00Z')
    h.page.expose_function('lhBackend', backend)
    h.page.goto(page_file.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    return h, h.page


def assert_clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def test_g1_explainer_builds_one_frame_per_worked_step(harness, data, tmp_path, shots_dir):
    n = expected_steps()
    assert n >= 2

    # The backend knows the kind (red before G1: 400 "kind must be one of image, ..., quiz").
    direct = backend('POST', CREATE, {'slot': API_SLOT, 'kind': 'explainer', 'topic': SECTION_TITLE, 'section_id': SECTION_ID})
    assert '__status' not in direct, direct
    assert direct['state'] == 'done' and direct['kind'] == 'explainer' and len(direct['frames']) == n, direct

    # From the Create menu, with no maker installed: made here, nothing asked of the tutor.
    h, page = open_page(harness, tmp_path)
    page.click('[data-part="create"]')
    page.wait_for_selector('[data-part="create-menu"]:not([hidden])')
    item = page.locator('.lh-create-item[data-kind="explainer"]')
    page.wait_for_function("document.querySelector('.lh-create-item[data-kind=\"image\"] .tag').textContent !== ''")
    assert page.locator('.lh-create-item[data-kind="image"] .tag').inner_text() == 'Not on this computer'
    assert item.locator('.tag').inner_text() == ''        # needs no maker
    item.click()
    card = page.locator('.lh-mc[data-kind="explainer"][data-state="done"]')
    card.wait_for(timeout=10000)
    assert card.locator('[data-part="state"]').inner_text() == 'Ready'
    frames = card.locator('[data-part="frame"]')
    assert frames.count() == n
    label = card.locator('[data-part="step-label"]')
    assert label.inner_text() == f'Step 1 of {n}'
    assert [frames.nth(i).is_visible() for i in range(n)] == [True] + [False] * (n - 1)
    assert frames.nth(0).locator('svg[role="img"]').count() == 1      # A4's SVG engine
    assert frames.nth(0).locator('math').count() >= 1                 # A4's MathML
    nxt, prev = card.locator('[data-part="next"]'), card.locator('[data-part="prev"]')
    assert prev.is_disabled() and card.locator('[data-part="answer"]').is_hidden()
    page.screenshot(path=str(shots_dir / 'g1-explainer-step1.png'))
    for _ in range(n - 1):
        nxt.click()
    assert label.inner_text() == f'Step {n} of {n}'
    assert frames.nth(n - 1).is_visible() and not frames.nth(0).is_visible()
    assert nxt.is_disabled() and card.locator('[data-part="answer"]').is_visible()
    prev.click()
    assert label.inner_text() == f'Step {n - 1} of {n}'
    assert page.evaluate('window.__g1.sent') == [] and page.evaluate('window.__g1.filled') == []
    assert card.locator('[data-part="play"]').count() == 1
    assert_clean(h)

    # Reduced motion: the same conversation reopened is a static numbered list of every step.
    h2, page2 = open_page(harness, tmp_path, reduced=True)
    still = page2.locator('.lh-mc[data-kind="explainer"][data-state="done"]')
    still.wait_for(timeout=10000)
    assert still.locator('[data-part="steps-list"] > li').count() == n
    assert still.locator('[data-part="frame"]').count() == 0 and still.locator('[data-part="play"]').count() == 0
    assert all(still.locator('[data-part="steps-list"] > li').nth(i).is_visible() for i in range(n))
    page2.screenshot(path=str(shots_dir / 'g1-explainer-reduced.png'))
    assert_clean(h2)



def test_g1_play_steps_on_its_own_and_the_arrow_keys_step_too(harness, data, tmp_path):
    n = expected_steps()
    h, page = open_page(harness, tmp_path, clock=True)
    pace = page.evaluate("import('" + (UI / 'media-cards.mjs').resolve().as_uri() + "').then(m => m.EXPLAINER_STEP_MS)")
    page.click('[data-part="create"]')
    page.click('.lh-create-item[data-kind="explainer"]')
    card = page.locator('.lh-mc[data-kind="explainer"][data-state="done"]')
    card.wait_for(timeout=10000)
    label, play = card.locator('[data-part="step-label"]'), card.locator('[data-part="play"]')
    play.click()
    assert play.inner_text() == 'Pause'
    page.clock.run_for(pace)
    assert label.inner_text() == f'Step 2 of {n}'
    page.clock.run_for(pace * n)
    assert label.inner_text() == f'Step {n} of {n}' and play.inner_text() == 'Play'   # stops at the end
    play.click()                                                                       # replays from step 1
    assert label.inner_text() == f'Step 1 of {n}' and play.inner_text() == 'Pause'
    play.click()
    assert play.inner_text() == 'Play'
    page.clock.run_for(pace * 2)
    assert label.inner_text() == f'Step 1 of {n}'                                      # paused stays put
    card.locator('.lh-mc-ex-stage').focus()
    page.keyboard.press('ArrowRight')
    page.keyboard.press('ArrowRight')
    assert label.inner_text() == f'Step 3 of {n}'
    page.keyboard.press('ArrowLeft')
    assert label.inner_text() == f'Step 2 of {n}'
    assert_clean(h)


def test_g1_the_tutor_can_offer_an_explainer(run_node):
    """render_bridge accepts kind "explainer" (test_h3_offers covers every OFFER_KINDS); the chip reads right."""
    out = run_node(f"""
const m = await import('{(UI / 'views' / 'tutor-offers.mjs').resolve().as_uri()}');
const offers = m.normalizeOffers({{offers: [{{kind: 'explainer', topic: 'the ratio test'}}, {{kind: 'gif', topic: 'x'}}]}});
console.log(JSON.stringify({{offers, what: m.describe(offers[0])}}));
""")
    assert out == {'offers': [{'kind': 'explainer', 'topic': 'the ratio test', 'label': 'Make a step-by-step explainer of the ratio test?'}],
                   'what': 'A step-by-step explainer of the ratio test'}
