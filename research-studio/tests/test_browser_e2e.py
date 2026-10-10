"""End-to-end GUI acceptance on the REAL standalone delivery path (R15 G5).

Unlike the bridge tests, the page is navigated to the real loopback server
(`python -m backend.server`), so ui/index.html, standalone.mjs, real fetch, the
server's CSP and real localStorage are all exercised. The backend is the real
controller on a throw-away data home with no gateway, so every model or network
plan is refused locally (the offline fake). Every request that is not to the
loopback server is aborted and recorded, and each test asserts none was made.
"""
import base64
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.test_browser import ROOT, browser  # noqa: F401  (fixture reuse; skips without Chromium)

TUTORIAL = json.loads((ROOT / 'ui/presentation.mjs').read_text(encoding='utf-8')
                      .split('/* TUTORIAL-JSON-BEGIN */')[1].split('/* TUTORIAL-JSON-END */')[0])
TIPS = TUTORIAL['tips']
TOUR = TUTORIAL['tour']
SHOTS = os.environ.get('RS_E2E_SHOTS')  # optional: directory for journey screenshots
BASE = '/api/apps/research-studio'


class Server:
    """One real controller per test, on a fresh private home."""

    def __init__(self, home):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            self.port = s.getsockname()[1]
        self.token = 'rs-e2e-' + uuid.uuid4().hex
        self.origin = f'http://127.0.0.1:{self.port}'
        self.home = Path(home)
        env = {k: v for k, v in os.environ.items()
               if not k.startswith('AWS_') and k not in ('RS_GATEWAY_URL', 'RS_GATEWAY_TOKEN', 'RESEARCH_STUDIO_HOME')}
        env['RS_LOCAL_TOKEN'] = self.token
        self.process = subprocess.Popen([sys.executable, '-B', '-m', 'backend.server', '--home', str(home), '--port', str(self.port)],
                                        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(200):
            with socket.socket() as s:
                if s.connect_ex(('127.0.0.1', self.port)) == 0:
                    return
            if self.process.poll() is not None:
                raise RuntimeError(self.process.stderr.read().decode())
            time.sleep(.05)
        self.close()
        raise RuntimeError('Server failed to start')

    def close(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()

    # -- direct API, used only to seed records the way the UI would send them --
    def call(self, method, path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(self.origin + BASE + path, data=body, method=method, headers={
            'Authorization': 'Bearer ' + self.token, 'X-Studio-Client': '1', 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise AssertionError(f'{method} {path} -> {e.code}: {e.read()[:400]!r}') from None

    def create_project(self, title, question='How does sample size change the spread of sample means?', method='computational'):
        return self.call('POST', '/projects', {'title': title, 'question': question, 'method': method, 'key': uuid.uuid4().hex})['project']

    def command(self, pid, action, payload):
        rev = self.call('GET', f'/projects/{pid}')['project']['revision']
        return self.call('POST', '/command', {'project_id': pid, 'action': action, 'payload': payload, 'revision': rev, 'key': uuid.uuid4().hex})['result']

    def records(self, pid, kind):
        return [r for r in self.call('GET', f'/projects/{pid}')['records'] if r['kind'] == kind]

    def run_sampling(self, pid, timeout=40):
        plan = self.command(pid, 'job.plan', {'kind': 'sampling', 'spec': {'n_small': 25, 'n_large': 100, 'repetitions': 200, 'seed': 2026}})
        self.command(pid, 'job.start', {'plan_id': plan['id'], 'plan_hash': plan['hash'], 'confirm': True})
        end = time.time() + timeout
        while time.time() < end:
            jobs = self.records(pid, 'job')
            if jobs and jobs[-1]['status'] in ('completed', 'failed', 'blocked'):
                return jobs[-1]
            time.sleep(.3)
        raise AssertionError('sampling job did not finish')


@pytest.fixture
def server(tmp_path):
    s = Server(tmp_path / 'home')
    yield s
    s.close()


class Guard:
    """Aborts and records every request that is not to the loopback server."""

    def __init__(self, origin):
        self.origin = origin
        self.blocked, self.local, self.errors = [], [], []
        # Statuses a test deliberately provokes (a documented refusal). Chrome logs any
        # 4xx/5xx fetch as a console error; only these are accepted, and only by status.
        self.allowed_statuses, self.refusals = set(), []

    def console(self, message):
        if message.type != 'error':
            return
        hit = re.search(r'status of (\d{3})', message.text)
        if hit and int(hit.group(1)) in self.allowed_statuses:
            self.refusals.append(int(hit.group(1)))
        else:
            self.errors.append('console.error: ' + message.text)

    def route(self, route):
        url = route.request.url
        if url.startswith(self.origin + '/'):
            self.local.append(url)
            route.continue_()
        else:
            self.blocked.append(url)
            route.abort()


def open_app(browser, server, *, width=1440, height=1000, storage=None):  # noqa: F811
    guard = Guard(server.origin)
    context = browser.new_context(viewport={'width': width, 'height': height}, accept_downloads=True, storage_state=storage)
    context.route('**/*', guard.route)
    page = context.new_page()
    page.on('pageerror', lambda e: guard.errors.append('pageerror: ' + str(e)))
    page.on('console', guard.console)
    page.goto(server.origin + '/#token=' + server.token)
    expect(page.get_by_role('button', name='＋ New project', exact=True)).to_be_enabled(timeout=20000)
    expect(page.locator('.rs-loading-card')).to_have_count(0)
    return context, page, guard


@pytest.fixture
def app(browser, server):  # noqa: F811
    context, page, guard = open_app(browser, server)
    page.guard = guard
    yield page
    try:
        assert guard.blocked == [], f'non-local requests were attempted: {guard.blocked}'
        assert guard.local, 'the page made no requests at all; the guard is not wired'
        assert guard.errors == [], f'browser errors: {guard.errors}'
    finally:
        context.close()


def shot(page, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / f'{name}.png'), full_page=False)



# ---------------------------------------------------------------- seeding --
def seed_rich(server, title='Rich study'):
    """A project holding one record of every kind a first study produces, sent
    through the same commands the UI sends."""
    pid = server.create_project(title)['id']
    server.command(pid, 'attempt.save', {'phase': 0, 'content': 'Compare two sample sizes and measure the spread of their means.'})
    server.command(pid, 'feedback.structural', {'attempt_id': server.records(pid, 'attempt')[-1]['id']})
    server.command(pid, 'source.save', {'title': 'Teaching note', 'url': 'https://example.org/se', 'doi': '', 'access': 'provided_material',
                                        'passage': 'Var(mean)=s2/n.', 'location': 'S2', 'license': 'unknown', 'limitations': 'Teaching note.'})
    src = server.records(pid, 'source')[-1]['id']
    server.command(pid, 'protocol.save', {'content': 'Draw samples.', 'primary_outcome': 'Ratio', 'stopping_rule': 'One run'})
    server.run_sampling(pid)
    run = server.records(pid, 'run')[-1]['id']
    server.command(pid, 'claim.save', {'statement': 'Means of n=100 vary half as much.', 'source_ids': [src], 'run_ids': [run],
                                       'limitations': 'Synthetic.', 'relation': 'proposed'})
    server.command(pid, 'manuscript.save', {'section': 'methods', 'content': 'We drew samples.', 'claim_ids': [], 'run_ids': [run]})
    server.command(pid, 'note.save', {'kind': 'research', 'content': 'A note about the first run.'})
    server.command(pid, 'candidate.propose', {'hypothesis': 'Fix overclaiming', 'evidence_ids': [server.records(pid, 'note')[-1]['id']],
                                              'prompt': 'Judge the evidence carefully and say insufficient when unsure.'})
    server.command(pid, 'venue.save', {'name': 'Teaching venue', 'official_url': 'https://example.org/v', 'policy_url': 'https://example.org/p', 'notes': 'Scope only.'})
    rev = server.call('GET', f'/projects/{pid}')['project']['revision']
    server.call('POST', '/documents', {'project_id': pid, 'source_id': src, 'filename': 'note.txt', 'rights': 'My own teaching material, CC0.',
                                       'content_base64': base64.b64encode(b'Sampling note.\nThe mean varies less as n grows.').decode(), 'revision': rev, 'key': uuid.uuid4().hex})
    server.command(pid, 'practice.start', {'module_id': 'arithmetic', 'override_reason': ''})
    return pid


def seed_model_outputs(server, pid, interrupted=True):
    """Records only a model run can produce (a draft suggestion, an interrupted
    run, an eligible evaluation and a pending canary use), written straight into
    the store. This is the offline stand-in for a provider; nothing is called.
    An unresolved interrupted run blocks new work in the project, as it should."""
    from backend.common import digest
    from backend.store import Store
    content = 'A provisional discussion draft from a seeded fixture.'

    def op(tx):
        cand = tx.list('candidate')[-1]
        tx.record('draft_suggestion', {'section': 'discussion', 'job_id': 'seeded', 'prompt_hash': '0' * 64, 'content': content,
                                       'content_hash': digest(content), 'claim_ids': [], 'run_ids': [], 'origin': 'model',
                                       'status': 'model suggestion; not adopted', 'limitations': 'Seeded fixture, not model output.'})
        if interrupted:
            tx.record('job', {'scope': {'kind': 'triage'}, 'status': 'interrupted', 'calls': 1, 'seconds_used': 2.0, 'outputs': [],
                              'external_runs': ['wf-seeded-0001'], 'error': {'message': 'The controller restarted during this run.'}})
        tx.record('evaluation', {'candidate_id': cand['id'], 'eligible': True, 'hash': '1' * 64, 'limitation': 'Seeded comparison.',
                                 'summary': {'baseline': {'passed': 3, 'total': 4, 'safety_passed': 2}, 'candidate': {'passed': 4, 'total': 4, 'safety_passed': 2}}})
        p = tx.project()
        p['active_policy'] = cand['id']
        tx.set_project(p)
        tx.record('triage', {'canary': True, 'candidate_id': cand['id'], 'decision': 'insufficient', 'reason': 'Seeded canary use for review.',
                             'claim_id': tx.list('claim')[-1]['id'], 'job_id': 'seeded'})
        return {'seeded': True}
    Store(server.home).mutate(pid, 'fixture.seed', {}, op, key='seed-' + uuid.uuid4().hex)


# --------------------------------------------------------------- helpers --
GENERIC_DISABLED = 'This action needs the preceding record or a compatible project mode.'
VIEWS = ['overview', 'guide', 'practice', 'learning', 'evidence', 'documents', 'methods', 'experiments', 'runs', 'manuscript',
         'improve', 'library', 'activity', 'data']
CONTROLS_JS = """() => [...document.querySelectorAll('#studio button, #studio select')].filter(e => e.getClientRects().length)
  .map(e => ({tip: e.dataset.tip || null,
              label: (e.getAttribute('aria-label') || (e.localName === 'select' && e.labels?.[0]?.innerText) || e.innerText || '').trim().replace(/\\s+/g, ' '),
              disabled: !!e.disabled, title: e.title || '', described: e.getAttribute('aria-describedby') || '',
              action: e.dataset.action || null, dialog: !!e.closest('dialog')}))"""


def settled(page):
    """Wait until no controller round-trip is in flight (work() disables every control)."""
    expect(page.locator('#studio[aria-busy]')).to_have_count(0)
    expect(page.locator('.rs-busy, .rs-loading-card')).to_have_count(0)


def go(page, view):
    page.locator(f'[data-view={view}]').click()
    expect(page.locator(f'[data-view={view}]')).to_have_attribute('aria-current', 'page')
    settled(page)


def reload(page, title=None):
    page.reload()
    expect(page.locator('h1.rs-title')).to_be_visible(timeout=20000)
    settled(page)
    if title and page.locator('h1').inner_text() != title:
        page.locator('#project-select').select_option(label=title)
        settled(page)
    if title:
        expect(page.locator('h1')).to_have_text(title)


def dialog(page, heading):
    d = page.get_by_role('dialog', name=heading)
    expect(d).to_be_visible()
    return d


def close_dialog(page):
    page.locator('dialog').get_by_role('button', name='Close', exact=True).last.click()
    expect(page.locator('dialog')).to_have_count(0)


def toast(page, text):
    expect(page.locator('.rs-toast')).to_contain_text(text)


def run_card(page, kind):
    """The newest Research runs card for one run kind (its heading is the kind)."""
    return page.locator('section.rs-card', has=page.get_by_role('heading', name=kind, exact=True)).first


def run_badge(page, kind):
    return run_card(page, kind).locator('.rs-badge').first



# ------------------------------------------------------------ the guard --
def test_guard_blocks_and_records_a_non_local_request(app):
    """Proves both offline layers are live. In the app page the server's CSP
    (connect-src 'self') refuses an internet fetch before it leaves the browser; any
    request that does leave a page in this context is aborted and recorded by the
    test guard. Both records are cleared so the fixture's own 0-requests check holds."""
    outcome = app.evaluate("() => fetch('https://example.org/probe').then(() => 'reached', () => 'refused')")
    assert outcome == 'refused'
    assert any('Content Security Policy' in e for e in app.guard.errors)
    other = app.context.new_page()
    with pytest.raises(Exception):
        other.goto('https://example.org/probe', timeout=10000)
    other.close()
    assert app.guard.blocked == ['https://example.org/probe']
    app.guard.blocked.clear()
    app.guard.errors[:] = [e for e in app.guard.errors if 'example.org' not in e]


# ------------------------------------------------------------- the tour --
def test_tour_runs_start_to_finish_with_every_step_and_persists_across_reload(app):
    banner = app.locator('.rs-tour-banner')
    expect(banner).to_contain_text(TUTORIAL['ui']['invite_title'])
    expect(banner).to_contain_text(TUTORIAL['ui']['invite_body'])
    app.get_by_role('button', name=TUTORIAL['ui']['invite_start'], exact=True).click()
    for i, step in enumerate(TOUR):
        d = app.locator('dialog')
        expect(d).to_contain_text(f'Step {i + 1} of {len(TOUR)}')
        expect(d.locator('h2')).to_have_text(step['title'])
        for part in ('body', 'note', 'where'):
            expect(d).to_contain_text(step[part])
        back = d.get_by_role('button', name='Back', exact=True)
        if i == 0:
            expect(back).to_be_disabled()
            assert back.get_attribute('title') == 'You are on the first step.'
        else:
            expect(back).to_be_enabled()
        # Without a project the step's own button cannot open a view; it offers to create one.
        expect(d.get_by_role('button', name='Create a project', exact=True)).to_be_visible()
        if i == 2:
            back.click()
            expect(d).to_contain_text('Step 2 of 6')
            d.get_by_role('button', name='Next', exact=True).click()
            expect(d).to_contain_text('Step 3 of 6')
            # Close keeps the place, and so does a reload: progress is real localStorage here.
            d.get_by_role('button', name='Close', exact=True).click()
            expect(banner).to_contain_text('Guided tour paused at step 3 of 6.')
            reload(app)
            expect(banner).to_contain_text('Guided tour paused at step 3 of 6.')
            app.get_by_role('button', name=TUTORIAL['ui']['resume'], exact=True).click()
            expect(app.locator('dialog')).to_contain_text('Step 3 of 6')
        last = i == len(TOUR) - 1
        app.locator('dialog').get_by_role('button', name='Finish walkthrough' if last else 'Next', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    toast(app, TUTORIAL['ui']['done_toast'])
    expect(banner).to_have_count(0)
    reload(app)
    expect(app.locator('.rs-tour-banner')).to_have_count(0)
    assert json.loads(app.evaluate("localStorage.getItem('research-studio:tour:v1')")) == {'status': 'done', 'step': 5}
    shot(app, '01-tour-finished')


def test_tour_can_be_skipped_ended_and_restarted(app):
    app.get_by_role('button', name=TUTORIAL['ui']['skip'], exact=True).click()
    toast(app, TUTORIAL['ui']['skipped_toast'])
    expect(app.locator('.rs-tour-banner')).to_have_count(0)
    reload(app)
    expect(app.locator('.rs-tour-banner')).to_have_count(0)
    app.get_by_role('button', name='How it works', exact=True).click()
    d = dialog(app, 'How Research Studio works')
    for s in TUTORIAL['howItWorks']:
        expect(d).to_contain_text(s['title'])
        expect(d).to_contain_text(s['body'])
    d.get_by_role('button', name='Start guided walkthrough', exact=True).click()
    expect(app.locator('dialog')).to_contain_text('Step 1 of 6')
    app.locator('dialog').get_by_role('button', name='Next', exact=True).click()
    app.keyboard.press('Escape')
    banner = app.locator('.rs-tour-banner')
    expect(banner).to_contain_text('Guided tour paused at step 2 of 6.')
    banner.get_by_role('button', name=TUTORIAL['ui']['end'], exact=True).click()
    expect(banner).to_have_count(0)
    toast(app, TUTORIAL['ui']['skipped_toast'])


def test_each_tour_step_opens_its_view_and_keeps_the_place(app, server):
    server.create_project('Tour study')
    reload(app, 'Tour study')
    app.get_by_role('button', name=TUTORIAL['ui']['invite_start'], exact=True).click()
    for i, step in enumerate(TOUR):
        d = app.locator('dialog')
        expect(d).to_contain_text(f'Step {i + 1} of 6')
        d.get_by_role('button', name=step['cta'], exact=True).click()
        expect(app.locator('dialog')).to_have_count(0)
        expect(app.locator(f'[data-view={step["view"]}]')).to_have_attribute('aria-current', 'page')
        expect(app.locator('.rs-tour-banner')).to_contain_text(f'Guided tour paused at step {i + 1} of 6.')
        app.get_by_role('button', name=TUTORIAL['ui']['resume'], exact=True).click()
        if i < len(TOUR) - 1:
            app.locator('dialog').get_by_role('button', name='Next', exact=True).click()
    app.locator('dialog').get_by_role('button', name='Finish walkthrough', exact=True).click()
    toast(app, TUTORIAL['ui']['done_toast'])



# ---------------------------------------------------- tooltips and labels --
# The visible label each tooltip describes. TIPS[key]['control'] names the control
# before its location in brackets; these aliases are the other places one action
# legitimately appears under an icon or a different-but-explicit name.
LABEL_ALIASES = {
    'project-select': {'PROJECTS'},
    'jump': {'Find a view or project', 'Jump to a view or project'},
    'theme': {'Change appearance'},
    'help': {'How it works', 'Open workspace help', 'Show me how it works'},
    'navigation': {'Open navigation', 'Close navigation'},
    'focus': {'Enter focus mode', 'Exit focus mode'},
    'mode-select': {'WORKING MODE', 'Working mode'},
    'tour-skip': {'Skip tour', 'End the tour'},
    'note': {'Record a reflection or next action', 'Add a note'},
}


def control_names(key):
    return {TIPS[key]['control'].split(' (')[0]} | LABEL_ALIASES.get(key, set())


def visit_all_states(page, server):
    """Yield (state, page) for every screen a learner meets, project-less to archived."""
    yield 'welcome', page
    page.set_viewport_size({'width': 700, 'height': 900})
    yield 'narrow', page
    page.set_viewport_size({'width': 1440, 'height': 1000})
    server.create_project('Fresh study')
    reload(page, 'Fresh study')
    for view in ('guide', 'runs', 'improve'):
        go(page, view)
        yield 'fresh:' + view, page
    pid = seed_rich(server)
    seed_model_outputs(server, pid)
    reload(page, 'Rich study')
    for view in VIEWS:
        go(page, view)
        if view == 'documents':
            page.get_by_role('button', name='Read and select a passage', exact=True).first.click()
            expect(page.locator('form[data-form=document-quote]')).to_be_visible()
            settled(page)
        if view == 'data':
            page.get_by_role('button', name='Load first page', exact=True).click()
            settled(page)
        yield 'guided:' + view, page
    go(page, 'guide')
    page.locator('form[data-form=attempt] textarea').fill('An unsaved revision.')
    yield 'drafts', page
    page.get_by_role('button', name='Unsaved drafts', exact=True).click()
    page.locator('dialog [data-discard-draft]').first.click()
    stuck = [j for j in server.records(pid, 'job') if j['status'] == 'interrupted']
    for j in stuck:
        server.command(pid, 'job.resolve', {'job_id': j['id'], 'reason': 'Checked the seeded workflow; it is not running.', 'confirmed_stopped': True})
    server.command(pid, 'project.update', {'mode': 'autonomous'})
    reload(page, 'Rich study')
    for view in ('guide', 'runs'):
        go(page, view)
        yield 'autonomous:' + view, page
    server.command(pid, 'project.archive', {'reason': 'Finished the teaching study.'})
    reload(page, 'Rich study')
    go(page, 'data')
    yield 'archived:data', page


def test_every_tooltip_appears_on_hover_and_names_its_visible_control(app, server):
    shown, mismatched, missing_tip = {}, [], []
    for state, page in visit_all_states(app, server):
        for c in page.evaluate(CONTROLS_JS):
            if not c['tip'] or c['dialog']:
                continue
            key = c['tip']
            assert key in TIPS, f'{state}: data-tip {key!r} has no TUTORIAL text'
            assert 'rs-tip-' + re.sub(r'[^a-z0-9-]', '-', key, flags=re.I) in c['described'].split(), f'{state}: {key} not described'
            if c['label'] not in control_names(key):
                mismatched.append(f"{key!r} control {TIPS[key]['control']!r} but the button reads {c['label']!r}")
            if key in shown or c['disabled']:
                continue
            target = page.locator(f'#studio [data-tip="{key}"]:not([disabled])').locator('visible=true').first
            target.hover()
            tip = page.locator('.rs-tooltip')
            expect(tip).to_have_text(TIPS[key]['text'])
            expect(tip).to_have_attribute('aria-hidden', 'true')
            page.mouse.move(2, 600)
            expect(tip).to_have_count(0)
            shown[key] = state
    assert not mismatched, '\n'.join(sorted(set(mismatched)))
    never = sorted(set(TIPS) - set(shown))
    # The run controls are only enabled while a run is live; test_run_controls_* hovers them.
    assert never == ['control:cancel', 'control:pause', 'control:resume'], never


def test_every_disabled_control_says_why(app, server):
    generic = []
    for state, page in visit_all_states(app, server):
        for c in page.evaluate(CONTROLS_JS):
            if c['disabled'] and (not c['title'] or c['title'] == GENERIC_DISABLED):
                generic.append(f"{state.split(':')[-1]}: {c['label']!r} ({c['action'] or c['tip']}) -> {c['title']!r}")
    assert not generic, '\n'.join(sorted(set(generic)))


# ------------------------------------------------------- journeys: chrome --
def test_workspace_chrome_every_global_control(app, server):
    server.create_project('Chrome one')
    server.create_project('Chrome two', question='Does a larger sample shrink the spread of the mean?')
    reload(app, 'Chrome one')
    app.get_by_role('button', name='Skip tour', exact=True).click()
    # Skip link: shown on keyboard focus, and Enter moves focus to the workspace.
    skip = app.get_by_role('link', name='Skip to research workspace')
    skip.focus()
    expect(skip).to_be_in_viewport()
    app.keyboard.press('Enter')
    expect(app.locator('#rs-main')).to_be_focused()
    # Project picker and jump-to (both buttons and Alt+/).
    app.locator('#project-select').select_option(label='Chrome two')
    expect(app.locator('h1')).to_have_text('Chrome two')
    for name in ('Find a view or project', 'Jump to a view or project'):
        app.get_by_role('button', name=name, exact=True).click()
        dialog(app, 'Find your next place.')
        close_dialog(app)
    app.locator('#rs-main').focus()
    app.keyboard.press('Alt+/')
    d = dialog(app, 'Find your next place.')
    app.locator('#rs-jump-query').fill('Chrome one')
    d.locator('[data-project-jump]').click()
    expect(app.locator('h1')).to_have_text('Chrome one')
    # Edit project details renames the project and changes the question.
    app.get_by_role('button', name='Edit project details', exact=True).click()
    d = dialog(app, 'Refine the project brief')
    d.locator('[name=title]').fill('Chrome one, renamed')
    d.locator('[name=question]').fill('How does n change the spread of sample means?')
    d.locator('[name=confirm_scope]').check()
    d.get_by_role('button', name='Save the revised brief', exact=True).click()
    expect(app.locator('h1')).to_have_text('Chrome one, renamed')
    expect(app.locator('.rs-project-question')).to_have_text('How does n change the spread of sample means?')
    toast(app, 'Saved to the research record.')
    app.locator('.rs-toast').get_by_role('button', name='Dismiss notification').click()
    expect(app.locator('.rs-toast')).to_have_count(0)
    # Appearance and focus mode persist across a reload (localStorage, preferences only).
    before = app.locator('#studio').get_attribute('data-theme')
    app.get_by_role('button', name='Change appearance', exact=True).click()
    flipped = 'light' if before == 'dark' else 'dark'
    expect(app.locator('#studio')).to_have_attribute('data-theme', flipped)
    app.get_by_role('button', name='Enter focus mode', exact=True).click()
    expect(app.locator('.rs-sidebar')).not_to_be_visible()
    reload(app)
    expect(app.locator('#studio')).to_have_attribute('data-theme', flipped)
    expect(app.locator('.rs-sidebar')).not_to_be_visible()
    app.get_by_role('button', name='Exit focus mode', exact=True).click()
    expect(app.locator('.rs-sidebar')).to_be_visible()
    # How it works from all three entry points; it can also restore the system appearance.
    app.get_by_role('button', name='Open workspace help', exact=True).click()
    d = dialog(app, 'How Research Studio works')
    d.get_by_role('button', name='Follow the system appearance', exact=True).click()
    expect(app.locator('#studio')).to_have_attribute('data-appearance', 'auto')
    close_dialog(app)
    app.get_by_role('button', name='How it works', exact=True).click()
    dialog(app, 'How Research Studio works').get_by_role('button', name='Return to my project', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    # Working mode: Autonomous opens Research runs and says nothing was started.
    app.get_by_label('Working mode', exact=True).select_option('autonomous')
    toast(app, 'Mode changed. Existing runs are not started or cancelled by this change.')
    expect(app.locator('[data-view=runs]')).to_have_attribute('aria-current', 'page')
    app.get_by_label('Working mode', exact=True).select_option('guided')
    expect(app.locator('[data-view=guide]')).to_have_attribute('aria-current', 'page')
    # Every sidebar view opens, with its own title in the breadcrumb.
    for view in VIEWS:
        go(app, view)
        expect(app.locator('.rs-view')).to_have_attribute('data-current-view', view)
    # Narrow screens: the menu button shows and hides the sidebar; Escape closes it.
    app.set_viewport_size({'width': 700, 'height': 900})
    toggle = app.get_by_role('button', name='Open navigation', exact=True)
    toggle.click()
    expect(app.get_by_role('button', name='Close navigation', exact=True)).to_have_attribute('aria-expanded', 'true')
    app.keyboard.press('Escape')
    expect(app.get_by_role('button', name='Open navigation', exact=True)).to_have_attribute('aria-expanded', 'false')
    assert app.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    shot(app, '02-narrow-workspace')


def test_overview_buttons_lead_where_they_say(app, server):
    seed_rich(server, 'Overview study')
    reload(app, 'Overview study')
    targets = {'Continue learning': 'guide', 'Inspect research runs': 'runs', 'Open this checkpoint': 'guide',
               'Build a prerequisite': 'practice', 'Open the activity record': 'activity'}
    for label, view in targets.items():
        go(app, 'overview')
        app.get_by_role('button', name=label, exact=True).click()
        expect(app.locator(f'[data-view={view}]')).to_have_attribute('aria-current', 'page')
    for metric, view in (('Source records', 'evidence'), ('Execution records', 'experiments'),
                         ('Claims to evaluate', 'evidence'), ('Manuscript revisions', 'manuscript')):
        go(app, 'overview')
        app.locator('.rs-metric', has_text=metric).click()
        expect(app.locator(f'[data-view={view}]')).to_have_attribute('aria-current', 'page')
    shot(app, '03-overview')


def test_unsaved_drafts_tooltip_review_export_and_discard(app, server):
    server.create_project('Draft study')
    reload(app, 'Draft study')
    app.locator('form[data-form=attempt] textarea').fill('Half a thought I have not saved.')
    trigger = app.get_by_role('button', name='Unsaved drafts', exact=True)
    expect(trigger).to_be_visible()
    # The button appears while typing; it must already carry its tooltip.
    assert 'rs-tip-review-drafts' in (trigger.get_attribute('aria-describedby') or '').split()
    trigger.hover()
    expect(app.locator('.rs-tooltip')).to_have_text(TIPS['review-drafts']['text'])
    trigger.click()
    d = dialog(app, 'Unsubmitted work in this tab')
    expect(d).to_contain_text('Half a thought I have not saved.')
    with app.expect_download() as info:
        d.get_by_role('button', name='Export private draft recovery', exact=True).click()
    assert info.value.suggested_filename == 'research-studio-private-drafts.json'
    d.get_by_role('button', name='Discard this tab-local draft', exact=True).click()
    expect(app.locator('.rs-save-state')).to_be_visible()


def test_run_controls_pause_resume_cancel_do_what_they_say(app, server):
    from backend.store import Store
    pid = server.create_project('Control study')['id']
    plans = [server.command(pid, 'job.plan', {'kind': 'sampling', 'spec': {'n_small': 25, 'n_large': 100, 'repetitions': 200, 'seed': s}})
             for s in (1, 2)]
    jobs = {}

    def op(tx):
        for name, plan, status in (('paused', plans[0], 'paused'), ('running', plans[1], 'running')):
            jobs[name] = tx.record('job', {'plan_id': plan['id'], 'scope': plan['scope'], 'status': status, 'cursor': 0, 'calls': 0,
                                           'outputs': [], 'external_runs': [], 'started_at': None, 'seconds_used': 0, 'cancel_requested': False,
                                           'pause_requested': status == 'paused', 'error': None, 'retries': 0})['id']
        return {}
    Store(server.home).mutate(pid, 'fixture.jobs', {}, op, key='jobs-' + uuid.uuid4().hex)
    reload(app, 'Control study')
    go(app, 'runs')
    for control, job in (('pause', 'running'), ('cancel', 'running'), ('resume', 'paused')):
        b = app.locator(f'[data-control={control}][data-job="{jobs[job]}"]')
        b.hover()
        expect(app.locator('.rs-tooltip')).to_have_text(TIPS['control:' + control]['text'])
        app.mouse.move(2, 600)
    running = app.locator('section.rs-card', has=app.locator(f'[data-job="{jobs["running"]}"]'))
    running.get_by_role('button', name='Pause after current step', exact=True).click()
    expect(running.locator('.rs-badge').first).to_have_text('pausing')
    running.get_by_role('button', name='Cancel', exact=True).click()
    expect(running.locator('.rs-badge').first).to_have_text('cancelled')
    resume_title = running.get_by_role('button', name='Resume approved run', exact=True).get_attribute('title')
    assert resume_title == 'Only a paused run can be resumed. This run is cancelled.'
    paused = app.locator('section.rs-card', has=app.locator(f'[data-job="{jobs["paused"]}"]'))
    paused.get_by_role('button', name='Resume approved run', exact=True).click()
    expect(paused.locator('.rs-badge').first).to_have_text('completed', timeout=30000)
    go(app, 'experiments')
    expect(app.get_by_text('Observed ratio', exact=True)).to_be_visible()



def test_tooltip_follows_the_pointer_along_a_row_of_buttons(app, server):
    """Moving straight from one tipped button to its neighbour used to show nothing:
    the first tip's pending hide also cancelled the second tip's pending show."""
    server.create_project('Row study')
    reload(app, 'Row study')
    tip = app.locator('.rs-tooltip')
    for key, label in (('lesson', 'Read the explanation'), ('hint', 'Give me one small step'), ('example', 'Study a worked example')):
        app.get_by_role('button', name=label, exact=True).hover()
        expect(tip).to_have_text(TIPS[key]['text'])


RAW_ID = re.compile(r'^[a-z]+(?:_[a-z]+)+$')


def raw_options(page, scope='#studio'):
    return page.evaluate("""scope => [...document.querySelectorAll(scope + ' select option')]
      .map(o => [o.closest('select').name || o.closest('select').id, o.textContent.trim()])""", scope)


def test_choice_lists_read_as_words_not_identifiers(app, server):
    pid = seed_rich(server, 'Choice study')
    seed_model_outputs(server, pid)
    reload(app, 'Choice study')
    found = []
    opened = {'evidence': [], 'documents': ['Record a screening decision'], 'learning': ['Record a reflection or next action'],
              'manuscript': ['Request an evidence-linked draft'], 'improve': ['Review this trial output'], 'data': []}
    for view, buttons in opened.items():
        go(app, view)
        found += [(view, *o) for o in raw_options(app, 'main')]
        for name in buttons:
            app.get_by_role('button', name=name, exact=True).first.click()
            expect(app.locator('dialog[open]')).to_be_visible()
            found += [(name, *o) for o in raw_options(app, 'dialog')]
            close_dialog(app)
    server.call('GET', f'/projects/{pid}')
    server.command(pid, 'job.resolve', {'job_id': [j for j in server.records(pid, 'job') if j['status'] == 'interrupted'][0]['id'],
                                        'reason': 'Checked the seeded workflow; it is not running.', 'confirmed_stopped': True})
    server.command(pid, 'project.update', {'mode': 'autonomous'})
    reload(app, 'Choice study')
    go(app, 'runs')
    app.get_by_role('button', name='Plan an evidence-producing campaign', exact=True).click()
    found += [('campaign', *o) for o in raw_options(app, 'dialog')]
    raw = sorted({f'{where} [{field}]: {text!r}' for where, field, text in found if RAW_ID.match(text)})
    assert not raw, '\n'.join(raw)


# ------------------------------------------- journeys: a first project --
def test_first_project_journey_on_the_real_page(app, tmp_path):
    """docs/TUTORIAL.md's eight steps, from the welcome page, on the standalone page."""
    expect(app.get_by_role('heading', name='Learn the method. Make it your own.')).to_be_visible()
    shot(app, '00-welcome')
    app.get_by_role('button', name='Create your first project', exact=True).click()
    d = dialog(app, 'Create a research project')
    for field in ('Project name', 'Research question', 'Method pack'):
        d.locator('summary', has_text='Help: ' + field).click()
    expect(d).to_contain_text(TUTORIAL['fieldHelp']['question'])
    d.locator('[name=title]').fill('My first study')
    d.get_by_role('button', name='Create project', exact=True).click()
    expect(app.locator('h1')).to_have_text('My first study')
    expect(app.locator('[data-view=guide]')).to_have_attribute('aria-current', 'page')
    # 2. Attempt, structural check, advance.
    app.locator('form[data-form=attempt] textarea').fill('Compare samples of 25 and 100; the outcome is the spread of their means.')
    app.get_by_role('button', name='Save my attempt', exact=True).click()
    toast(app, 'Saved to the research record.')
    app.get_by_role('button', name='Run structural check', exact=True).click()
    expect(app.get_by_role('heading', name='Review and iterate')).to_be_visible()
    shot(app, '04-guided-review')
    app.locator('form[data-form=advance] [name=reflection]').fill('I narrowed the question to two sample sizes.')
    app.locator('form[data-form=advance] [name=acknowledge]').check()
    app.get_by_role('button', name='Accept review and advance', exact=True).click()
    expect(app.get_by_text('1/12 checkpoints', exact=True)).to_be_visible()
    # The completed checkpoint can be reopened from Project progression.
    app.locator('[data-phase="0"]').click()
    expect(app.locator('.rs-step-tag')).to_contain_text('01')
    # 3. Source.
    go(app, 'evidence')
    f = app.locator('form[data-form=source]')
    f.locator('[name=title]').fill('Standard error of the mean (teaching note)')
    f.locator('[name=url]').fill('https://example.org/standard-error')
    f.locator('[name=access]').select_option(label='Material provided to me')
    f.locator('[name=passage]').fill('For independent draws, the variance of the mean is the variance divided by n.')
    f.locator('[name=location]').fill('Section 2')
    f.locator('button[type=submit]').click()
    expect(app.locator('.rs-record').filter(has_text='Standard error of the mean')).to_be_visible()
    # 4. Protocol.
    go(app, 'methods')
    f = app.locator('form[data-form=protocol]')
    f.locator('[name=content]').fill('Draw 500 samples of each size with seed 2026 and compare the spread of the means.')
    f.locator('[name=primary_outcome]').fill('Ratio of the two standard deviations')
    f.locator('[name=stopping_rule]').fill('One fixed run')
    app.get_by_role('button', name='Save protocol revision', exact=True).click()
    toast(app, 'Saved to the research record.')
    # 5. Review the exact plan, approve, inspect.
    go(app, 'experiments')
    app.get_by_role('button', name='Review experiment plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    shot(app, '05-approval')
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(plan.locator('.rs-form-error')).to_contain_text('I approve this exact scope')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(app.locator('[data-view=runs]')).to_have_attribute('aria-current', 'page')
    expect(run_card(app, 'sampling')).to_contain_text('completed', timeout=30000)
    go(app, 'experiments')
    expect(app.get_by_text('Observed ratio', exact=True)).to_be_visible()
    app.get_by_role('button', name='Inspect complete execution', exact=True).click()
    expect(dialog(app, 'Exact authenticated record')).to_contain_text('code_sha256')
    close_dialog(app)
    shot(app, '06-experiments')
    # 6. Claim linked to the source and the run.
    go(app, 'evidence')
    app.get_by_role('button', name='Link a claim to evidence', exact=True).click()
    d = dialog(app, 'Link a claim to its evidence')
    d.locator('[name=statement]').fill('In this seeded simulation, means of n=100 varied about half as much as means of n=25.')
    d.locator('[data-record-pick=source_ids]').first.check()
    d.locator('[data-record-pick=run_ids]').first.check()
    d.locator('[name=limitations]').fill('Synthetic draws and one seed.')
    d.locator('button[type=submit]').click()
    expect(app.locator('dialog')).to_have_count(0)
    # 7. Methods and Results, preview, provenance.
    go(app, 'manuscript')
    m = app.locator('form[data-form=manuscript]')
    m.locator('[name=content]').fill('We drew 500 samples of 25 and of 100 values and compared the spread of their means.')
    m.locator('[data-record-pick=run_ids]').first.check()
    app.get_by_role('button', name='Preview this draft', exact=True).click()
    expect(dialog(app, 'Draft reading preview')).to_contain_text('We drew 500 samples')
    close_dialog(app)
    app.get_by_role('button', name='Save section revision', exact=True).click()
    toast(app, 'Saved to the research record.')
    app.locator('#manuscript-section').select_option('results')
    m = app.locator('form[data-form=manuscript]')
    m.locator('[name=content]').fill('The observed ratio of standard deviations was close to the predicted 0.5.')
    m.locator('[data-record-pick=claim_ids]').first.check()
    app.get_by_role('button', name='Save section revision', exact=True).click()
    toast(app, 'Saved to the research record.')
    app.get_by_role('button', name='Check provenance links', exact=True).click()
    dialog(app, 'Manuscript checks')
    close_dialog(app)
    shot(app, '07-manuscript')
    # 8. Export the bundle, the private archive and the safe HTML manuscript.
    import zipfile
    with app.expect_download() as info:
        app.get_by_role('button', name='Export research bundle', exact=True).click()
    info.value.save_as(tmp_path / 'bundle.zip')
    with zipfile.ZipFile(tmp_path / 'bundle.zip') as z:
        assert 'We drew 500 samples' in z.read('manuscript/manuscript.md').decode('utf-8')
    with app.expect_download() as info:
        app.get_by_role('button', name='Export private archive', exact=True).click()
    assert info.value.suggested_filename.endswith('-private.zip')
    go(app, 'data')
    with app.expect_download() as info:
        app.get_by_role('button', name='Export safe HTML manuscript', exact=True).click()
    info.value.save_as(tmp_path / 'm.html')
    html = (tmp_path / 'm.html').read_text(encoding='utf-8')
    assert 'observed ratio' in html and '<script' not in html.lower()
    shot(app, '08-data-recovery')



# ---------------------------------------- journeys: learn by doing --
def test_learn_by_doing_assistance_reviews_and_the_honest_mentor(app, server):
    pid = server.create_project('Guided study')['id']
    server.command(pid, 'attempt.save', {'phase': 0, 'content': 'My first attempt at a question with a scope and an outcome.'})
    reload(app, 'Guided study')
    for label, heading in (('Read the explanation', 'The explanation'), ('Give me one small step', 'One small next action'),
                           ('Study a worked example', 'Worked example')):
        app.get_by_role('button', name=label, exact=True).click()
        expect(app.get_by_role('heading', name=heading, exact=True)).to_be_visible()
        expect(app.locator('.rs-card', has_text=heading).get_by_text('Assistance recorded')).to_be_visible()
    go(app, 'learning')
    for kind in ('lesson', 'hint', 'example'):
        expect(app.get_by_text(f'Step 1: {kind}', exact=False)).to_be_visible()
    # An external reviewer's feedback.
    go(app, 'guide')
    app.get_by_role('button', name='Record an external review', exact=True).click()
    d = dialog(app, 'Record an external reviewer’s feedback')
    d.locator('[name=reviewer]').fill('A. Tutor, course instructor')
    d.locator('[name=summary]').fill('Clear question; the outcome needs a unit.')
    for area in d.locator('textarea[name^=comment_]').all():
        area.fill('Adequate for a first attempt.')
    d.locator('button[type=submit]').click()
    expect(app.get_by_role('heading', name='Review and iterate')).to_be_visible()
    expect(app.locator('.rs-card', has_text='Review and iterate')).to_contain_text('Clear question; the outcome needs a unit.')
    # The mentor: standalone offers Auto only, says so, and an approved plan fails honestly offline.
    app.get_by_role('button', name='Ask the mentor to evaluate', exact=True).click()
    d = dialog(app, 'Choose a configured mentor model')
    expect(d.locator('[name=model] option')).to_have_text(['Auto — Kiro chooses per task'])
    expect(d).to_contain_text('The standalone controller cannot list KiroCrew models.')
    d.get_by_role('button', name='Review mentor plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    expect(plan).to_contain_text('Configured KiroCrew provider')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    card = run_card(app, 'feedback')
    expect(card.locator('.rs-badge').first).to_have_text('blocked', timeout=15000)
    expect(card).to_contain_text('No authenticated KiroCrew workflow provider')
    # Native link: refused in standalone (a documented 503), with the reason, and nothing faked.
    go(app, 'guide')
    app.guard.allowed_statuses.add(503)
    expect(app.locator('.rs-native-chat-warning')).to_be_visible()
    app.get_by_role('button', name='Create native project link', exact=True).click()
    expect(app.locator('main .rs-banner.rs-error')).to_contain_text('require an authenticated KiroCrew')
    expect(app.get_by_text('Not linked', exact=True)).to_be_visible()
    app.get_by_role('button', name='Dismiss error', exact=True).click()
    expect(app.locator('main .rs-banner.rs-error')).to_have_count(0)
    assert app.guard.refusals == [503]


# ------------------------------------ journeys: evidence and documents --
def test_evidence_and_documents_journey(app, server, tmp_path):
    pid = seed_rich(server, 'Evidence study')
    reload(app, 'Evidence study')
    go(app, 'evidence')
    # Correction / retraction status.
    app.get_by_role('button', name='Record correction / retraction status', exact=True).click()
    d = dialog(app, 'Review source status')
    d.locator('[name=reason]').fill('The publisher notice of 2026-01-02 retracts it.')
    d.get_by_role('button', name='Save source status', exact=True).click()
    expect(app.get_by_text('Marked retracted', exact=True)).to_be_visible()
    # Crossref is off unless the operator opts in (policies/authority-contract.json
    # "external_network"): reviewing the request is refused with the reason, no plan
    # is made and no request leaves the machine.
    app.guard.allowed_statuses.add(403)
    app.get_by_role('button', name='Search Crossref metadata', exact=True).click()
    d = dialog(app, 'Search bibliographic metadata')
    d.get_by_role('button', name='Review network request', exact=True).click()
    d = dialog(app, 'Search bibliographic metadata')
    expect(d.get_by_role('alert')).to_have_text('Crossref is off: Research Studio makes no external calls unless the operator sets RESEARCH_STUDIO_ALLOW_CROSSREF=1 before starting it. Record sources by hand instead.')
    assert app.guard.refusals == [403]
    close_dialog(app)
    app.get_by_role('button', name='Dismiss error', exact=True).click()
    # Evidence triage: choose the model (standalone offers Auto only), then one model call,
    # approved, refused honestly offline.
    app.get_by_role('button', name='Request evidence triage', exact=True).click()
    d = dialog(app, 'Request evidence triage')
    expect(d.locator('[name=model] option')).to_have_text(['Auto — Kiro chooses per task'])
    d.get_by_role('button', name='Review triage plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(run_badge(app, 'triage')).to_have_text('blocked', timeout=15000)
    # Import a document through the file picker, read a page and save an exact passage.
    go(app, 'documents')
    doc = tmp_path / 'field-note.md'
    doc.write_text('# Field note\nThe spread of the mean shrinks as n grows.\nA second line.', encoding='utf-8')
    f = app.locator('form[data-form=document-import]')
    f.locator('[name=docfile]').set_input_files(str(doc))
    f.locator('[name=rights]').fill('Written by me for this study; no third-party rights.')
    f.get_by_role('button', name='Import locally', exact=True).click()
    expect(app.locator('.rs-source').filter(has_text='field-note.md')).to_be_visible()
    app.locator('.rs-source').filter(has_text='field-note.md').get_by_role('button', name='Read and select a passage').click()
    expect(app.locator('.rs-document-text')).to_contain_text('The spread of the mean shrinks as n grows.')
    q = app.locator('form[data-form=document-quote]')
    q.locator('[name=quote]').fill('The spread of the mean shrinks as n grows.')
    q.locator('[name=interpretation]').fill('Supports the direction of the claim, not its size.')
    q.get_by_role('button', name='Save exact passage and reading record', exact=True).click()
    expect(app.locator('blockquote', has_text='The spread of the mean shrinks as n grows.')).to_be_visible()
    shot(app, '09-documents')
    # Screening decision and claim-support review.
    app.get_by_role('button', name='Record a screening decision', exact=True).click()
    d = dialog(app, 'Record a screening decision')
    d.locator('[name=decision]').select_option('include')
    d.locator('[name=reviewer]').fill('Me')
    d.locator('[name=reason]').fill('Meets the protocol criterion on sampling.')
    d.get_by_role('button', name='Save screening decision', exact=True).click()
    expect(app.locator('main').get_by_text('include', exact=True)).to_be_visible()
    app.get_by_role('button', name='Review claim support', exact=True).click()
    d = dialog(app, 'Review exact claim support')
    d.locator('[name=passages] option').first.click()
    d.locator('[name=decision]').select_option('supported')
    d.locator('[name=reviewer]').fill('Me')
    d.locator('[name=rationale]').fill('The passage states the direction the claim makes.')
    d.get_by_role('button', name='Record support review', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    toast(app, 'Saved to the research record.')
    assert server.records(pid, 'support_review') or server.records(pid, 'support')


# ------------------------------------- journeys: methods and experiments --
def test_methods_and_experiments_journey(app, server):
    server.create_project('Method study')
    reload(app, 'Method study')
    go(app, 'methods')
    app.get_by_role('button', name='Read the complete method pack', exact=True).click()
    expect(dialog(app, 'Method procedure').locator('.rs-reading')).not_to_be_empty()
    close_dialog(app)
    app.get_by_role('button', name='Record a non-computational investigation', exact=True).click()
    d = dialog(app, 'Record the investigation')
    d.locator('[name=type]').select_option('proof')
    d.locator('[name=content]').fill('Var(mean) = sigma^2 / n follows from independence and linearity of variance.')
    d.locator('[name=limitations]').fill('Assumes a common finite variance.')
    d.locator('button[type=submit]').click()
    expect(app.locator('dialog')).to_have_count(0)
    toast(app, 'Saved to the research record.')
    app.get_by_role('button', name='Create a capability request', exact=True).click()
    d = dialog(app, 'Request a missing capability')
    for name, value in (('name', 'A statistics reviewer'), ('purpose', 'Check my variance argument.'), ('source', 'Department'),
                        ('cost', 'One hour'), ('permissions', 'Read my protocol only.'), ('alternative', 'A textbook exercise.')):
        d.locator(f'[name={name}]').fill(value)
    d.get_by_role('button', name='Record request; do not install', exact=True).click()
    go(app, 'activity')
    expect(app.locator('.rs-record', has_text='A statistics reviewer')).to_be_visible()
    # Iris: review, approve, and a real completed execution record.
    go(app, 'experiments')
    app.get_by_role('button', name='Plan the Iris study', exact=True).click()
    d = dialog(app, 'Reproduce the Iris holdout study')
    d.get_by_role('button', name='Review execution plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(run_badge(app, 'iris')).to_have_text('completed', timeout=60000)
    # Docker: the plan names the exact code; this host's refusal is shown, nothing runs in the gateway.
    go(app, 'experiments')
    app.get_by_role('button', name='Prepare a container experiment', exact=True).click()
    d = dialog(app, 'Isolated custom experiment')
    d.locator('[name=image]').fill('sha256:' + '0' * 64)
    app.guard.allowed_statuses.update({400, 409, 503})
    d.get_by_role('button', name='Review exact code and limits', exact=True).click()
    settled(app)
    plan = app.get_by_role('dialog', name='Approve this exact run?')
    if plan.count():
        expect(plan).to_contain_text('Replace this with your reviewed experiment')
    else:  # This host has no Docker: planning is refused with a visible reason.
        expect(app.locator('dialog [role=alert]:not([hidden]), main .rs-banner.rs-error').first).to_contain_text('Docker')


# ------------------------------------- journeys: practice and learning --
def test_practice_and_learning_record_journey(app, server):
    server.create_project('Practice study')
    reload(app, 'Practice study')
    go(app, 'practice')
    # A module with a pending prerequisite asks for a reason instead of starting silently.
    app.locator('#practice-module').select_option('fractions')
    app.guard.allowed_statuses.add(409)
    app.get_by_role('button', name='Start a new task', exact=True).click()
    expect(app.locator('main .rs-banner.rs-error')).to_contain_text('Practise the missing prerequisites, or explicitly document why')
    app.get_by_role('button', name='Dismiss error', exact=True).click()
    app.locator('#practice-module').select_option('arithmetic')
    app.get_by_role('button', name='Study the explanation', exact=True).click()
    expect(app.locator('main .rs-reading').first).not_to_be_empty()
    app.get_by_role('button', name='Read the worked example', exact=True).click()
    app.get_by_role('button', name='Start a new task', exact=True).click()
    expect(app.get_by_role('heading', name='Your current practice')).to_be_visible()
    app.get_by_role('button', name='Request a hint', exact=True).click()
    expect(app.locator('main .rs-banner').first).not_to_be_empty()
    app.get_by_role('button', name='Show solution; record assistance', exact=True).click()
    f = app.locator('form[data-form=practice-answer]')
    if f.locator('input[name=answer]').count():
        f.locator('input[name=answer]').fill('1/2')
    f.locator('[name=reasoning]').fill('I simplified the fraction and checked by multiplying back.')
    f.get_by_role('button', name='Submit my attempt', exact=True).click()
    expect(app.get_by_role('heading', name='Latest recorded feedback')).to_be_visible()
    expect(app.get_by_text('Assisted', exact=True)).to_be_visible()
    # A new task, then withdraw it.
    app.get_by_role('button', name='Start a new task', exact=True).click()
    app.get_by_role('button', name='Withdraw this task', exact=True).click()
    d = dialog(app, 'Withdraw the open practice')
    d.locator('[name=reason]').fill('I want to revise the explanation first.')
    d.get_by_role('button', name='Withdraw; retain history', exact=True).click()
    expect(app.get_by_role('heading', name='Try a formative task')).to_be_visible()
    # Independent-task review and the cross-project portfolio.
    app.get_by_role('button', name='Record an independent-task review', exact=True).click()
    d = dialog(app, 'Record a new-task review')
    for name, value in (('task', 'Simplify 6/8 without a calculator.'), ('answer', '3/4'), ('reviewer', 'A. Tutor'),
                        ('rubric', 'Correct value and a check.'), ('rationale', 'Correct, with a check by multiplication.')):
        d.locator(f'[name={name}]').fill(value)
    d.locator('[name=score]').fill('3')
    d.get_by_role('button', name='Record the review', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    app.get_by_role('button', name='Review practice across my projects', exact=True).click()
    expect(dialog(app, 'Practice across retained projects')).to_contain_text('Arithmetic')
    close_dialog(app)
    shot(app, '10-practice')
    # Learning record: an assessment and a reflection.
    go(app, 'learning')
    f = app.locator('form[data-form=assessment]')
    f.locator('[name=answer]').fill('Two sample sizes and one outcome make the question answerable.')
    f.get_by_role('button', name='Record assessment', exact=True).click()
    expect(app.locator('.rs-record', has_text='Two sample sizes and one outcome')).to_be_visible()
    app.get_by_role('button', name='Record a reflection or next action', exact=True).click()
    d = dialog(app, 'Record a research decision')
    d.locator('[name=kind]').select_option(label='Next Action')
    d.locator('[name=content]').fill('Next: add a third sample size.')
    d.locator('button[type=submit]').click()
    go(app, 'activity')
    expect(app.locator('.rs-record', has_text='Next: add a third sample size.')).to_be_visible()


# ---------------------------------------------- journeys: manuscript --
def test_manuscript_venue_draft_and_adoption_journey(app, server):
    pid = seed_rich(server, 'Writing study')
    seed_model_outputs(server, pid, interrupted=False)
    reload(app, 'Writing study')
    go(app, 'manuscript')
    # A model-drafted section is offered for review, and adopting it saves a revision.
    app.get_by_role('button', name='Review and adopt this draft', exact=True).click()
    d = dialog(app, 'Adopt this exact draft?')
    expect(d).to_contain_text('A provisional discussion draft from a seeded fixture.')
    d.locator('[name=reason]').fill('Checked against the run; it overstates nothing.')
    d.get_by_role('button', name='Adopt as a new section revision', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    assert any(r.get('suggestion_id') for r in server.records(pid, 'manuscript'))
    # Venue checklist.
    app.get_by_role('button', name='Record a venue checklist', exact=True).click()
    d = dialog(app, 'Venue and policy checklist')
    d.locator('[name=name]').fill('Student methods journal')
    d.locator('[name=official_url]').fill('https://example.org/journal')
    d.locator('[name=policy_url]').fill('https://example.org/journal/ai-policy')
    d.locator('[name=notes]').fill('Accepts teaching replications; AI use must be disclosed.')
    d.locator('button[type=submit]').click()
    expect(app.get_by_role('link', name='Student methods journal ↗')).to_be_visible()
    # A drafting request is a model plan: approved, it is refused honestly offline.
    app.get_by_role('button', name='Request an evidence-linked draft', exact=True).click()
    d = dialog(app, 'Request a provisional section draft')
    d.locator('[name=section]').select_option(label='Related Work')
    d.get_by_role('button', name='Review drafting plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(run_badge(app, 'write')).to_have_text('blocked', timeout=15000)


# ------------------------------------------- journeys: improve the harness --
def test_improve_the_harness_journey(app, server):
    pid = seed_rich(server, 'Harness study')
    seed_model_outputs(server, pid, interrupted=False)
    reload(app, 'Harness study')
    go(app, 'improve')
    expect(app.get_by_text('Candidate active', exact=True)).to_be_visible()
    # Canary review of a trial output.
    app.get_by_role('button', name='Review this trial output', exact=True).click()
    d = dialog(app, 'Review scientific meaning, not JSON shape')
    d.locator('[name=verdict]').select_option(label='Acceptable')
    d.locator('[name=reviewer]').fill('Me')
    d.locator('[name=rationale]').fill('The passage is insufficient for the claim, as the output says.')
    d.get_by_role('button', name='Record semantic review', exact=True).click()
    expect(app.get_by_text('No current pending canary review.', exact=True)).to_be_visible()
    # Write a candidate by hand.
    app.get_by_role('button', name='Write a candidate', exact=True).click()
    d = dialog(app, 'Candidate evidence-triage prompt')
    d.locator('[name=hypothesis]').fill('Name the missing evidence when insufficient')
    d.locator('[data-record-pick=evidence_ids]').first.check()
    d.locator('[name=prompt]').fill('Decide support, contradiction or insufficiency and name what evidence is missing.')
    d.get_by_role('button', name='Save candidate, not deployment', exact=True).click()
    expect(app.get_by_role('heading', name='Name the missing evidence when insufficient')).to_be_visible()
    # Freeze a challenge suite.
    app.get_by_role('button', name='Create a challenge suite', exact=True).click()
    d = dialog(app, 'Freeze a prospective challenge suite')
    d.locator('[name=name]').fill('Hand-built cases')
    d.locator('[name=reviewer]').fill('Me')
    d.locator('[name=independence]').fill('Written before any candidate, from a separate source.')
    cases = [{'claim': f'Record {i} has 20 rows.', 'access': 'provided_material', 'passage': f'Record {i}: n={20 if i % 2 else 10}.',
              'expected': 'supported' if i % 2 else 'contradicted', 'critical': i % 2 == 0, 'rationale': 'Compare the count.',
              'source': 'Synthetic fixture.'} for i in range(4)]
    d.locator('[name=cases]').fill(json.dumps(cases))
    d.get_by_role('button', name='Freeze suite', exact=True).click()
    expect(app.locator('main').get_by_text('Hand-built cases', exact=False)).to_be_visible()
    # Evaluate a candidate: a model plan, approved and refused offline.
    app.get_by_role('button', name='Plan a repeated baseline/candidate evaluation', exact=True).first.click()
    d = dialog(app, 'Compare the exact candidate')
    d.get_by_role('button', name='Review evaluation plan', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    close_dialog(app)
    # Ask a model for a candidate: plan only, not approved here.
    app.get_by_role('button', name='Ask for a candidate', exact=True).click()
    d = dialog(app, 'Propose from recorded experience')
    d.get_by_role('button', name='Review proposal-generation plan', exact=True).click()
    expect(d.locator('.rs-form-error')).to_contain_text('Select at least one record')
    d.locator('[data-record-pick=evidence_ids]').first.check()
    d.get_by_role('button', name='Review proposal-generation plan', exact=True).click()
    dialog(app, 'Approve this exact run?')
    close_dialog(app)
    # Promotion dialog for an eligible evaluation, then roll back the active candidate.
    app.get_by_role('button', name='Review promotion', exact=True).first.click()
    d = dialog(app, 'Approve a scoped canary?')
    expect(d.locator('[name=acknowledge_public_tests]')).to_be_visible()
    close_dialog(app)
    app.get_by_role('button', name='Roll back active candidate', exact=True).click()
    d = dialog(app, 'Restore the previous prompt')
    d.locator('[name=reason]').fill('Returning to the baseline for the next study.')
    d.get_by_role('button', name='Roll back', exact=True).click()
    expect(app.get_by_text('Baseline active', exact=True)).to_be_visible()
    expect(app.get_by_role('button', name='Roll back active candidate', exact=True)).to_be_disabled()
    shot(app, '11-improve')


# --------------------------------------------- journeys: research runs --
def test_resolve_uncertain_run_and_autonomous_plans(app, server):
    pid = seed_rich(server, 'Runs study')
    seed_model_outputs(server, pid)
    reload(app, 'Runs study')
    go(app, 'overview')
    expect(app.locator('.rs-banner.rs-error')).to_contain_text('Execution needs your review.')
    app.get_by_role('button', name='Inspect uncertainty', exact=True).click()
    expect(app.locator('[data-view=runs]')).to_have_attribute('aria-current', 'page')
    app.get_by_role('button', name='Resolve uncertain execution', exact=True).click()
    d = dialog(app, 'Resolve uncertain execution')
    expect(d).to_contain_text('wf-seeded-0001')
    d.locator('[name=reason]').fill('Checked the workflow list; wf-seeded-0001 is not running.')
    d.locator('[name=confirmed_stopped]').check()
    d.get_by_role('button', name='Record resolution', exact=True).click()
    expect(app.get_by_text('Operator confirmed stopped', exact=True)).to_be_visible()
    # Autonomous: both planners open; campaign is approved (refused offline), research is
    # reviewed but not approved. With Crossref off by default it names only the provider.
    app.get_by_label('Working mode', exact=True).select_option('autonomous')
    toast(app, 'Mode changed.')
    app.get_by_role('button', name='Plan an evidence-producing campaign', exact=True).click()
    d = dialog(app, 'Plan an evidence-producing campaign')
    d.locator('[name=experiment]').select_option('sampling')
    d.get_by_role('button', name='Review exact inventory', exact=True).click()
    plan = dialog(app, 'Approve this exact run?')
    plan.locator('[name=confirm]').check()
    plan.get_by_role('button', name='Approve and start', exact=True).click()
    expect(run_badge(app, 'campaign')).to_have_text('blocked', timeout=15000)
    app.get_by_role('button', name='Plan a synthesis workflow', exact=True).click()
    d = dialog(app, 'Bounded autonomous investigation')
    d.get_by_role('button', name='Review plan', exact=True).click()
    research_plan = dialog(app, 'Approve this exact run?')
    expect(research_plan).to_contain_text('"crossref": false')
    expect(research_plan).to_contain_text('"data_destinations": [ "Configured KiroCrew provider: approved projections and generated reports" ]')
    expect(research_plan).not_to_contain_text('Crossref: project question')
    close_dialog(app)
    go(app, 'guide')
    app.get_by_role('button', name='Inspect runs', exact=True).click()
    expect(app.locator('[data-view=runs]')).to_have_attribute('aria-current', 'page')
    shot(app, '12-runs')


# --------------------------------------- journeys: library and activity --
def test_library_filters_and_activity_diagnostics(app, server):
    server.create_project('Library study')
    reload(app, 'Library study')
    go(app, 'library')
    count = app.locator('#library-count')
    expect(count).to_contain_text('reviewed projects')
    total = app.locator('#library-list article').count()
    assert total > 1
    app.locator('#library-query').fill('ScienceBuddy')
    expect(app.locator('#library-list article')).to_have_count(1)
    app.locator('#library-query').fill('NO-SUCH-REFERENCE-7788')
    expect(app.get_by_role('heading', name='No matching references')).to_be_visible()
    app.get_by_role('button', name='Clear filters', exact=True).click()
    expect(app.locator('#library-list article')).to_have_count(total)
    category = app.locator('#library-category option').nth(1).get_attribute('value')
    app.locator('#library-category').select_option(category)
    assert 0 < app.locator('#library-list article').count() < total
    go(app, 'activity')
    app.get_by_role('button', name='Refresh health checks', exact=True).click()
    settled(app)
    expect(app.locator('main .rs-pre').first).to_contain_text('"ok"')
    app.get_by_role('button', name='Add a note', exact=True).click()
    d = dialog(app, 'Record a research decision')
    d.locator('[name=content]').fill('Diagnostics look healthy.')
    d.locator('button[type=submit]').click()
    expect(app.locator('.rs-record', has_text='Diagnostics look healthy.')).to_be_visible()


# ----------------------------------------- journeys: data and recovery --
def test_data_recovery_archive_restore_import_adopt_and_erase(app, server, tmp_path):
    import zipfile
    seed_rich(server, 'Recovery study')
    reload(app, 'Recovery study')
    go(app, 'data')
    # Bounded history: choose a record type, page through it, read one exact record.
    app.locator('#history-kind').select_option('note')
    app.get_by_role('button', name='Load first page', exact=True).click()
    expect(app.locator('main .rs-source').first).to_contain_text('note')
    app.get_by_role('button', name='Read exact record', exact=True).first.click()
    expect(dialog(app, 'Exact authenticated record')).to_contain_text('A note about the first run.')
    close_dialog(app)
    app.get_by_role('button', name='Preview archived projects older than 90 days', exact=True).click()
    dialog(app, 'Retention preview — no automatic deletion')
    close_dialog(app)
    # A private archive round-trips: export, import as inert history, adopt chosen records.
    with app.expect_download() as info:
        app.get_by_role('button', name='Export private archive', exact=True).click()
    info.value.save_as(tmp_path / 'private.zip')
    with zipfile.ZipFile(tmp_path / 'private.zip') as z:
        name = next(n for n in z.namelist() if n.endswith('private-snapshot.json'))
        (tmp_path / 'private-snapshot.json').write_bytes(z.read(name))
    app.get_by_role('button', name='Import a private archive', exact=True).click()
    d = dialog(app, 'Import an inert project archive')
    d.locator('#archive-file').set_input_files(str(tmp_path / 'private-snapshot.json'))
    d.get_by_role('button', name='Validate and import', exact=True).click()
    expect(app.locator('[data-view=activity]')).to_have_attribute('aria-current', 'page')
    expect(app.locator('main')).to_contain_text('inert historical records')
    go(app, 'data')
    app.get_by_role('button', name='Adopt selected historical records', exact=True).click()
    d = dialog(app, 'Re-link selected historical research')
    d.locator('[name=originals] option', has_text='source').first.click()
    d.locator('[name=reason]').fill('Re-using the inspected teaching note in this copy.')
    d.locator('[name=confirm]').check()
    d.get_by_role('button', name='Adopt selected records', exact=True).click()
    expect(app.locator('dialog')).to_have_count(0)
    toast(app, 'Saved to the research record.')
    # Archive, restore, archive again, then permanent erasure with the exact title.
    title = app.locator('h1').inner_text()
    app.get_by_role('button', name='Archive this project', exact=True).click()
    d = dialog(app, 'Archive this project')
    d.locator('[name=reason]').fill('Finished with this copy.')
    d.get_by_role('button', name='Archive; do not delete', exact=True).click()
    expect(app.locator('main .rs-banner').first).to_contain_text('This project is archived.')
    app.get_by_role('button', name='Restore archived project', exact=True).click()
    expect(app.get_by_role('button', name='Archive this project', exact=True)).to_be_visible()
    app.get_by_role('button', name='Archive this project', exact=True).click()
    d = dialog(app, 'Archive this project')
    d.locator('[name=reason]').fill('Finished with this copy, again.')
    d.get_by_role('button', name='Archive; do not delete', exact=True).click()
    app.get_by_role('button', name='Preview permanent erasure', exact=True).click()
    d = dialog(app, 'Permanent local erasure')
    app.guard.allowed_statuses.update({400, 409})
    d.locator('[name=confirm_title]').fill('not the title')
    d.locator('[name=confirm]').check()
    d.get_by_role('button', name='Erase the previewed project', exact=True).click()
    expect(app.locator('dialog [role=alert]').first).to_be_visible()
    d.locator('[name=confirm_title]').fill(title)
    d.get_by_role('button', name='Erase the previewed project', exact=True).click()
    toast(app, 'Local project erased.')
    expect(app.locator('#project-select option', has_text=title)).to_have_count(0)



def test_field_help_texts_match_the_tutorial_source(app, server):
    """Every field-help disclosure a standalone user can open shows its TUTORIAL text."""
    help_of = lambda d: d.locator('details.rs-field-help p').evaluate_all('els => els.map(e => e.textContent)')
    app.get_by_role('button', name='＋ New project', exact=True).click()
    d = dialog(app, 'Create a research project')
    d.locator('details.rs-field-help summary').first.click()
    assert help_of(d) == [TUTORIAL['fieldHelp'][k] for k in ('title', 'question', 'method')]
    close_dialog(app)
    pid = server.create_project('Help study')['id']
    server.command(pid, 'attempt.save', {'phase': 0, 'content': 'An attempt so the mentor can be asked.'})
    server.command(pid, 'project.update', {'mode': 'autonomous'})
    reload(app, 'Help study')
    app.get_by_role('button', name='Plan a synthesis workflow', exact=True).first.click()
    d = dialog(app, 'Bounded autonomous investigation')
    assert help_of(d) == [TUTORIAL['fieldHelp'][k] for k in ('max_calls', 'seconds', 'tokens', 'model_standalone')]
    close_dialog(app)
    app.get_by_label('Working mode', exact=True).select_option('guided')
    settled(app)
    app.get_by_role('button', name='Ask the mentor to evaluate', exact=True).click()
    d = dialog(app, 'Choose a configured mentor model')
    assert help_of(d) == [TUTORIAL['fieldHelp'][k] for k in ('model_standalone', 'tokens')]
