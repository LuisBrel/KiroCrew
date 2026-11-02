"""D1 end-to-end journey: the real GUI against a real ``backend/server.py``.

Chromium (Python Playwright) loads the zero-build ES modules over loopback HTTP from a
small in-test proxy that plays the KiroCrew host:

* ``/ui/**`` serves ``LH/ui`` read-only, and ``/`` a page that mounts ``ui/app/main.mjs``
  with a fetch transport (the shape ``useAppApi()`` gives the app).
* ``/apps/learning-hub/api/**`` is forwarded to a real ``server.py`` child process,
  signed with the ``X-KiroCrew-Proxy`` HMAC exactly as ``server.verify_signature`` checks.
* ``/api/apps/learning-hub/tutor/**`` and ``/api/chat/slots/**`` (the host's gateway hook
  and slot read) are a scripted tutor: one reply with LaTeX per message, no model.

The child process runs ``server.Handler`` unchanged on a temp hub root: the Learning
Protocol adapter on a temp state root (real file locks on every OS), the app data root
redirected into the temp folder so nothing
is written under ``LH/data``, math-analysis published there (F5), and B2's fake content
backends, with one narration script stored the way the tutor's ``save_content_script``
tool stores it. Journey: open the course -> study a section -> ask the tutor (the reply's math
renders as MathML through the real ``POST /render``) -> take a quiz (two misses) -> see
the weak spot on Home and in Practice -> Content studio states, then generate narration
with the ready fake. Each step asserts 0 console errors, 0 non-local requests and no
failed backend call.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui'
APP_PREFIX = '/apps/learning-hub/api'
COURSE, UNIT, SECTION = 'math-analysis', 'u1', 's-1-2'
SECTION_TITLE = 'Series: Definition and Convergence'
WAIT_MS = 20000          # every Playwright wait
SERVER_START_S = 90      # the child process must publish its port by then
HTTP_TIMEOUT_S = 60      # every forwarded request
QUESTION = 'When does a geometric series converge?'
TUTOR_REPLY = ('For $|r| < 1$ the geometric series converges:\n\n'
               '\\[ \\sum_{n=0}^{\\infty} r^n = \\frac{1}{1-r} \\]\n\n'
               'With $r = \\frac{1}{2}$ the partial sums approach $2$.')
PILLS = ['Ready', 'Problem', 'Needs setup', 'Not installed', 'Ready']

LAUNCHER = r'''
import json, os, pathlib, sys
LH, TMP = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / "backend"))
import practice, render_bridge, reviews, server, service, study_timer
from content import config as content_config, fakes, registry, runner
DATA, CONFIG = TMP / "data", TMP / "hub-config.json"
DATA.mkdir(parents=True, exist_ok=True)
CONFIG.write_text(json.dumps({"protocol_root": str(LH / "learning-protocol"),
                              "state_root": str(TMP / "state")}), encoding="utf-8")
study_timer._app_data = lambda: DATA
content_config.app_data = lambda: DATA
reviews.store_path = lambda: DATA / "reviews.json"
_load_hub = service.load_hub
server.load_hub = lambda config_path=None: _load_hub(config_path or CONFIG)
registry.use(fakes.fake_backends("ready", podcast="error", image="not-configured",
                                 narrated_slides="not-installed"), launcher=runner.execute)
hub, _ = server.load_hub()
for course in service.COURSES:
    hub.initialize(course, "learner-1")
view, source = render_bridge.guide_view("math-analysis", data_root=DATA)
guide = DATA / "guides" / "math-analysis"
guide.mkdir(parents=True)
(guide / "learner_view.json").write_text(json.dumps(view), encoding="utf-8")
practice.package_path = lambda *args, **kwargs: None  # installed runtime omits input contracts
# What the tutor's save_content_script MCP tool would have stored (mcp/course.py -> content.api).
from content import api as content_api
content_api.save_script("math-analysis", "narration", {"title": "Series in one minute", "language": "en", "scenes": [
    {"id": "s1", "narration": "A series converges when its partial sums settle on one number."},
    {"id": "s2", "narration": "The harmonic series shows that small terms alone are not enough."}]})
httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
roots = {"study": str(study_timer._app_data()), "content": str(content_config.app_data()),
         "reviews": str(reviews.store_path()), "published_from": source}
(TMP / "port.part").write_text(json.dumps({"port": httpd.server_address[1], "roots": roots}), encoding="utf-8")
os.replace(TMP / "port.part", TMP / "port.json")
httpd.serve_forever()
'''

PAGE = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="referrer" content="no-referrer">
<title>Learning Hub end-to-end</title><link rel="icon" href="/ui/icon.svg"><link rel="stylesheet" href="/ui/app/lh.css"></head>
<body style="margin:0"><div id="app"></div>
<script type="module">
// The host transport: same-origin fetch; a non-2xx reply throws with .status, like useAppApi().
async function call(method, path, body) {
  const init = {method, credentials: 'same-origin', headers: {}};
  if (method === 'POST') { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body ?? {}); }
  const reply = await fetch(path, init);
  const text = await reply.text();
  let value = null;
  try { value = text ? JSON.parse(text) : null; } catch { value = text; }
  if (!reply.ok) { const e = new Error(`HTTP ${reply.status}`); e.status = reply.status; throw e; }
  return value;
}
const {mountLearningHub} = await import('/ui/app/main.mjs');
window.__lhHandle = mountLearningHub(document.getElementById('app'),
  {api: {get: p => call('GET', p), post: (p, b) => call('POST', p, b)}, host: false, timeoutMs: 30000});
window.__lhReady = true;
</script></body></html>
'''


class Tutor:
    """The host's tutor gateway hooks and slot read, scripted: one reply per message."""

    def __init__(self):
        self.lock = threading.Lock()
        self.messages, self.sent, self.resumed = [], [], []

    def answer(self, method, path, body):
        route = urlsplit(path).path
        m = re.fullmatch(r'/api/apps/learning-hub/tutor/([a-z-]+)/(resume|send)', route)
        if m and method == 'POST':
            course, action = m.groups()
            if action == 'resume':
                self.resumed.append(body)
                return 200, {'slot_key': f'learning-{course}-e2e', 'session_id': body.get('session_id')}
            with self.lock:
                self.sent.append(body)
                seq = len(self.messages)
                self.messages += [{'role': 'user', 'content': body.get('message', ''), 'seq': seq + 1},
                                  {'role': 'assistant', 'content': TUTOR_REPLY, 'seq': seq + 2}]
            return 200, {'status': 'sent'}
        if method == 'GET' and re.fullmatch(r'/api/chat/slots/[A-Za-z0-9._:~@-]+', route):
            with self.lock:
                return 200, {'messages': list(self.messages), 'running': False}
        if method == 'GET' and route == '/api/chat/slots':
            return 200, [{'key': 'learning-math-analysis-e2e', 'pending_approval': False,
                          'pending_approval_info': None}]
        return 404, {'error': 'Unknown host route'}


class Stack:
    """A real server.py child process plus the signing proxy the browser talks to."""

    def __init__(self, tmp):
        self.tmp, self.secret = tmp, 'lh-e2e-' + os.urandom(12).hex()
        self.tutor, self.forwarded, self.seen = Tutor(), [], []
        (tmp / 'launcher.py').write_text(LAUNCHER, encoding='utf-8')
        self.log = open(tmp / 'server.log', 'wb')
        env = dict(os.environ, KIROCREW_PROXY_SECRET=self.secret, PYTHONDONTWRITEBYTECODE='1')
        self.proc = subprocess.Popen([sys.executable, '-B', str(tmp / 'launcher.py'), str(LH), str(tmp)],
                                     env=env, stdout=self.log, stderr=subprocess.STDOUT, cwd=str(tmp))
        info = self._wait_port()
        self.port, self.roots = info['port'], info['roots']
        self.proxy = ThreadingHTTPServer(('127.0.0.1', 0), self._handler())
        self.proxy.daemon_threads = True
        self.base = f'http://127.0.0.1:{self.proxy.server_address[1]}'
        threading.Thread(target=self.proxy.serve_forever, daemon=True).start()

    def _wait_port(self):
        deadline = time.monotonic() + SERVER_START_S
        target = self.tmp / 'port.json'
        while time.monotonic() < deadline:
            if target.is_file():
                return json.loads(target.read_text(encoding='utf-8'))
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        self.close()
        pytest.fail('server.py did not start:\n' + (self.tmp / 'server.log').read_text(errors='replace')[-3000:])

    def sign(self, method, target, body):
        stamp = str(int(time.time()))
        message = f'{stamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}'.encode()
        return stamp + ':' + hmac.new(self.secret.encode(), message, hashlib.sha256).hexdigest()

    def call(self, method, target, payload=None):
        """One signed request straight to server.py: (status, content type, body bytes)."""
        body = b'' if payload is None else (payload if isinstance(payload, bytes) else json.dumps(payload).encode())
        headers = {'X-KiroCrew-Proxy': self.sign(method, target, body)}
        if body:
            headers['Content-Type'] = 'application/json'
        req = Request(f'http://127.0.0.1:{self.port}{target}', data=body if method == 'POST' else None,
                      method=method, headers=headers)
        try:
            with urlopen(req, timeout=HTTP_TIMEOUT_S) as reply:
                return reply.status, reply.headers.get('Content-Type', ''), reply.read()
        except HTTPError as exc:
            return exc.code, exc.headers.get('Content-Type', ''), exc.read()

    def json(self, method, target, payload=None):
        status, _, data = self.call(method, target, payload)
        assert status == 200, (status, data[:500])
        return json.loads(data)

    def _handler(self):
        stack = self

        class Proxy(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, data, ctype):
                self.send_response(status)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(data)

            def route(self, method):
                length = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(length) if length else b''
                stack.seen.append((method, self.path))
                path = urlsplit(self.path).path
                if method == 'GET' and path == '/':
                    return self.send(200, PAGE.encode('utf-8'), 'text/html; charset=utf-8')
                if method == 'GET' and path.startswith('/ui/'):
                    return self.static(unquote(path[len('/ui/'):]))
                if path.startswith(APP_PREFIX + '/'):
                    target = '/api' + self.path[len(APP_PREFIX):]
                    status, ctype, data = stack.call(method, target, body if method == 'POST' else None)
                    stack.forwarded.append((method, target, status))
                    return self.send(status, data, ctype or 'application/json')
                status, value = stack.tutor.answer(method, self.path, json.loads(body or b'{}'))
                return self.send(status, json.dumps(value).encode(), 'application/json')

            def static(self, rel):
                target = (UI / rel).resolve()
                if UI.resolve() not in target.parents or not target.is_file():
                    return self.send(404, b'{}', 'application/json')
                ctype = {'.mjs': 'text/javascript', '.js': 'text/javascript', '.css': 'text/css',
                         '.svg': 'image/svg+xml'}.get(target.suffix, 'application/octet-stream')
                return self.send(200, target.read_bytes(), ctype)

            def do_GET(self):
                self.route('GET')

            def do_POST(self):
                self.route('POST')

        return Proxy

    def close(self):
        proxy = getattr(self, 'proxy', None)
        if proxy is not None:
            proxy.shutdown()
            proxy.server_close()
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(10)
        self.log.close()


@pytest.fixture
def stack(tmp_path):
    s = Stack(tmp_path)
    yield s
    s.close()


class Recorder:
    """Console errors, page errors, failed loads and every request URL of one page."""

    def __init__(self, page, base):
        self.base, self.errors, self.requests = base, [], []
        page.on('console', lambda m: m.type == 'error' and self.errors.append(
            f'{m.text} [{m.location.get("url", "")}]'))
        page.on('pageerror', lambda e: self.errors.append(f'pageerror: {e}'))
        page.on('requestfailed', self._failed)
        page.on('request', lambda r: self.requests.append(r.url))

    def _failed(self, request):
        """A request the browser aborted on purpose is not a page fault. When the walk leaves a tab
        while its own fetch is still running, Chromium cancels it and reports net::ERR_ABORTED --
        that is this journey navigating, not the app failing. Every other failure (DNS, refused
        connection, TLS, a 4xx/5xx already recorded by check()) is still an error."""
        failure = (request.failure or '')
        if 'ERR_ABORTED' in failure:
            return
        self.errors.append(f'requestfailed: {request.url} {failure}')

    def non_local(self):
        """Requests that leave this machine's proxy; data:/blob: never touch the network."""
        return [u for u in self.requests if not (u.startswith(self.base + '/') or u.startswith(('data:', 'blob:')))]


def check(step, rec, stack):
    assert rec.errors == [], f'{step}: console errors {rec.errors}'
    assert rec.non_local() == [], f'{step}: non-local requests {rec.non_local()}'
    failed = [f for f in stack.forwarded if f[2] >= 400]
    assert failed == [], f'{step}: backend refused {failed}'


def forwarded(stack, method, pattern):
    return [f for f in stack.forwarded if f[0] == method and re.fullmatch(pattern, urlsplit(f[1]).path)]


def wait_until(page, condition, what, timeout_ms=WAIT_MS):
    """Poll a Python-side condition while Playwright keeps the page running."""
    deadline = time.monotonic() + timeout_ms / 1000
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f'timed out waiting for {what}')
        page.wait_for_timeout(100)


def test_the_server_runs_on_the_temp_root_with_the_published_guide(stack):
    """Nothing the journey writes can land under LH/data: every store resolves into tmp."""
    for name in ('study', 'content'):
        assert pathlib.Path(stack.roots[name]) == stack.tmp / 'data', name
    assert pathlib.Path(stack.roots['reviews']).parent == stack.tmp / 'data'
    assert stack.roots['published_from'] == 'contract'
    status, _, data = stack.call('GET', '/api/courses')
    # The catalog is the source of truth: nine courses since cloud-computing was registered. This
    # used to say eight; it was never updated, so the test only failed once the ninth shipped.
    assert status == 200 and len(json.loads(data)['courses']) == 9
    outline = stack.json('GET', f'/api/courses/{COURSE}/outline')
    assert outline['state'] == 'ready' and outline['source'] == 'published'
    steps = stack.json('POST', '/api/practice/steps', {'course_id': COURSE, 'section_id': SECTION})
    assert steps['status'] == 'ready' and steps['set']['count'] >= 2
    unsigned = urlopen(Request(f'http://127.0.0.1:{stack.port}/health'), timeout=HTTP_TIMEOUT_S)
    assert json.loads(unsigned.read())['ok'] is True
    try:
        urlopen(Request(f'http://127.0.0.1:{stack.port}/api/courses'), timeout=HTTP_TIMEOUT_S)
        raise AssertionError('an unsigned request was served')
    except HTTPError as exc:
        assert exc.code == 401


def test_journey_course_study_tutor_quiz_weak_spots_studio(stack, browser):
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    try:
        page = context.new_page()
        page.set_default_timeout(WAIT_MS)
        rec = Recorder(page, stack.base)

        # 1. Open the course: the catalog and the published outline come from server.py.
        page.goto(stack.base + '/', timeout=WAIT_MS)
        page.wait_for_function('window.__lhReady === true', timeout=WAIT_MS)
        page.wait_for_selector('[data-part="progress-line"]', timeout=WAIT_MS)
        assert page.locator('h1.lh-title').inner_text() == 'Mathematics: Analysis'
        assert page.evaluate('location.hash') == f'#/{COURSE}'
        page.wait_for_selector('.lh-tree a.lh-sec', timeout=WAIT_MS)
        assert page.locator('.lh-tree a.lh-sec').count() == sum(len(u['sections']) for u in stack.json(
            'GET', f'/api/courses/{COURSE}/outline')['units'])
        assert forwarded(stack, 'GET', r'/api/courses') and forwarded(stack, 'GET', rf'/api/courses/{COURSE}/outline')
        check('open course', rec, stack)

        # 2. Study a section from the published guide (F5): one section, rendered by A3/A4.
        page.locator(f'.lh-tree details[data-unit="{UNIT}"] summary').first.wait_for(timeout=WAIT_MS)
        if page.locator(f'.lh-tree details[data-unit="{UNIT}"][open]').count() == 0:
            page.locator(f'.lh-tree details[data-unit="{UNIT}"] summary').click()
        page.locator('.lh-tree a.lh-sec', has_text=SECTION_TITLE).click()
        page.wait_for_function(f"location.hash.startsWith('#/{COURSE}/{UNIT}/{SECTION}')", timeout=WAIT_MS)
        if not page.evaluate("location.hash.endsWith('/study')"):
            page.locator('#lh-tab-study').click()
        reader = page.wait_for_selector('#lh-panel-study .lh-reader[data-source="published"]', timeout=WAIT_MS)
        assert SECTION_TITLE in page.locator('h1.lh-title').inner_text()
        assert 'What object must converge for an infinite series to converge?' in reader.inner_text()
        assert forwarded(stack, 'GET', rf'/api/courses/{COURSE}/study/{SECTION}')
        check('study a section', rec, stack)

        # 3. Ask the tutor: the app resume is real, the reply's LaTeX renders via POST /render.
        page.locator('#lh-tab-tutor').click()
        box = page.locator('#lh-panel-tutor textarea')
        box.wait_for(timeout=WAIT_MS)
        page.wait_for_function("!document.querySelector('#lh-panel-tutor button[type=\"submit\"]').disabled",
                               timeout=WAIT_MS)
        box.fill(QUESTION)
        page.locator('#lh-panel-tutor button[type="submit"]').click()
        bubble = page.locator('#lh-panel-tutor .lh-msg.tutor .lh-bubble').last
        page.wait_for_selector('#lh-panel-tutor .lh-msg.tutor .lh-bubble math', timeout=WAIT_MS)
        assert bubble.get_attribute('data-render') == 'engine'
        assert bubble.locator('math mfrac').count() >= 2 and bubble.locator('math munderover').count() == 1
        assert '\\frac' not in bubble.inner_text() and '$' not in bubble.inner_text()
        assert page.locator('#lh-panel-tutor .lh-msg.me .lh-bubble').last.inner_text() == QUESTION
        assert [m['message'] for m in stack.tutor.sent] == [QUESTION]
        assert forwarded(stack, 'POST', rf'/api/courses/{COURSE}/resume')
        assert stack.tutor.resumed and stack.tutor.resumed[0].get('session_id'), 'app resume gave a session'
        assert forwarded(stack, 'POST', r'/api/render')
        check('ask the tutor', rec, stack)

        # 4. Take a quiz on the section: two open questions, both answered "Not yet".
        page.locator('#lh-tab-practice').click()
        page.wait_for_selector('#lh-panel-practice[data-state="ready"]', timeout=WAIT_MS)
        page.locator('[data-part="scope"]', has_text=SECTION_TITLE).wait_for(timeout=WAIT_MS)
        page.locator('[data-part="quiz-scopes"] button[data-scope="section"]').click()
        page.wait_for_selector('dialog[open].lh-quiz-dialog', timeout=WAIT_MS)
        assert page.locator('[data-part="quiz-count"]').inner_text() == 'Question 1 of 2'
        for number in (1, 2):
            page.locator('dialog[open] textarea').fill('The terms go to zero.')
            page.get_by_role('button', name='Show the answer').click()
            page.locator('[data-part="self-grade"] button', has_text='Not yet').click()
            label = 'Next question' if number == 1 else 'See my result'
            wait_until(page, lambda: len(forwarded(stack, 'POST', r'/api/practice/cards/[^/]+/review')) >= number,
                       f'the review of question {number}')
            page.get_by_role('button', name=label).click()
        assert page.locator('[data-part="quiz-result"]').inner_text() == 'You knew 0 of 2'
        page.keyboard.press('Escape')
        page.wait_for_selector('dialog[open]', state='detached', timeout=WAIT_MS)
        assert len(forwarded(stack, 'POST', rf'/api/courses/{COURSE}/practice')) == 1
        assert len(forwarded(stack, 'POST', r'/api/practice/cards/[^/]+/review')) == 2
        check('take a quiz', rec, stack)

        # 5. See the weak spot on the next visit: B1's engine ranks the section's topic from
        # the two misses. A new visit, because within one page Home caches weak spots per
        # course (views/home.mjs loadWeak) and Practice can read the proposal list before
        # the weak-areas call that creates the proposal (views/practice.mjs load); both are
        # recorded in D1-evidence.md as GUI findings.
        page.reload(timeout=WAIT_MS)
        page.wait_for_function('window.__lhReady === true', timeout=WAIT_MS)
        page.locator('#lh-tab-home').click()
        page.locator('#lh-panel-home [data-part="weak"] li', has_text=SECTION_TITLE).first.wait_for(timeout=WAIT_MS)
        page.locator('#lh-tab-practice').click()
        proposal = page.locator('#lh-panel-practice [data-part="proposals"] > li', has_text=SECTION_TITLE).first
        proposal.wait_for(timeout=WAIT_MS)
        proposal.locator('summary').first.click()
        assert 'Missed answers: 100%' in proposal.inner_text()
        weak = stack.json('GET', f'/api/courses/{COURSE}/weak-areas')['courses'][0]['topics']
        assert [(t['title'], t['label']) for t in weak] == [(SECTION_TITLE, 'weak')]
        check('see weak spots', rec, stack)

        # 6. Content studio: one row per fake backend in its state; only a ready one offers the
        # write flow, and nothing is made until the tutor's saved script is reviewed and approved.
        page.locator('#lh-tab-studio').click()
        page.wait_for_selector('#lh-panel-studio [data-part="backends"] > li', timeout=WAIT_MS)
        rows = page.locator('[data-part="backends"] > li')
        assert [rows.nth(i).get_attribute('data-backend') for i in range(rows.count())] == \
            ['narration', 'podcast', 'image', 'narrated-slides', 'variant']
        assert page.locator('[data-part="backends"] [data-part="pill"]').all_inner_texts() == PILLS
        for backend in ('podcast', 'image', 'narrated-slides'):
            assert page.locator(f'button[data-backend="{backend}"]').is_disabled(), backend
            assert page.locator(f'[data-backend="{backend}"] [data-part="fix"]').count() == 1, backend
        generate = page.locator('button[data-backend="narration"]')
        assert generate.is_enabled()
        generate.click()
        page.wait_for_selector('[data-part="studio-script-dialog"]', timeout=WAIT_MS)
        page.locator('[data-part="studio-script-earlier"] button', has_text='Review it').click()
        preview = page.locator('[data-part="studio-script-text"]')
        preview.wait_for(timeout=WAIT_MS)
        assert 'partial sums settle' in preview.inner_text()
        assert not forwarded(stack, 'POST', rf'/api/courses/{COURSE}/content/jobs')
        page.locator('[data-part="studio-script-approve"]').click()
        job = page.locator('[data-part="job-list"] > li').first
        job.locator('.lh-badge', has_text='Made · not reviewed yet').wait_for(timeout=WAIT_MS)
        assert 'Candidate' in job.inner_text()
        assert forwarded(stack, 'POST', rf'/api/courses/{COURSE}/content/jobs')
        made = sorted(p.name for p in (stack.tmp / 'data' / 'content').rglob('narration.wav'))
        assert made == ['narration.wav']
        check('content studio', rec, stack)
    finally:
        context.close()
