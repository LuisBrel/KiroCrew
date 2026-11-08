"""Fixtures for the zero-build GUI tests.

Pure modules run under node (`node --input-type=module`). The browser tests drive the
real ES modules over file:// in Chromium through the Python Playwright library, with
an in-page fixture API: no server, no network. Chromium is skipped with a reason when
none can be launched. Set LH_UI_SHOTS to a directory to keep the screenshots.
"""
import glob
import json
import os
import pathlib
import shutil
import subprocess

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui'
APP = UI / 'app'
HARNESS = pathlib.Path(__file__).resolve().parent / 'harness' / 'index.html'
BROWSER_ARGS = ['--allow-file-access-from-files', '--no-sandbox']


@pytest.fixture(scope='session')
def node_bin():
    path = shutil.which('node') or shutil.which('node', path='/opt/homebrew/bin:/usr/local/bin:/usr/bin')
    if not path and pathlib.Path('/opt/homebrew/bin/node').exists():
        path = '/opt/homebrew/bin/node'
    if not path:
        pytest.skip('node is not installed; the pure-module tests need node >= 20')
    return str(path)


@pytest.fixture(scope='session')
def run_node(node_bin):
    """Run an ES-module script; the last stdout line must be JSON and is returned."""
    def run(script, timeout=60):
        r = subprocess.run([node_bin, '--input-type=module', '-'], input=script, capture_output=True,
                           text=True, encoding='utf-8', timeout=timeout, cwd=str(LH))
        assert r.returncode == 0, f'node exit {r.returncode}\n{r.stderr[-3000:]}'
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        assert lines, f'node printed nothing\n{r.stderr[-2000:]}'
        return json.loads(lines[-1])
    return run


def module_url(rel):
    return (LH / rel).resolve().as_uri()


def _candidates():
    found = []
    base = os.environ.get('LOCALAPPDATA') or str(pathlib.Path.home() / '.cache')
    for pattern in ('ms-playwright/chromium_headless_shell-*/chrome-*/headless_shell*',
                    'ms-playwright/chromium-*/chrome-*/chrome*'):
        found += sorted(glob.glob(os.path.join(base, pattern)), reverse=True)
    # macOS may have Chrome available while the Playwright-managed bundle has not
    # been downloaded. Chrome is Chromium-compatible and keeps interaction tests
    # runnable instead of silently treating UI coverage as unavailable.
    chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if os.path.isfile(chrome) and os.access(chrome, os.X_OK):
        found.append(chrome)
    return [p for p in found if os.path.isfile(p) and os.access(p, os.X_OK)]


@pytest.fixture(scope='session')
def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip('Python Playwright is not installed; browser checks not run')
    manager = sync_playwright().start()
    instance, reasons = None, []
    for exe in [None] + _candidates():
        try:
            instance = manager.chromium.launch(headless=True, executable_path=exe, args=BROWSER_ARGS, timeout=30000)
            break
        except Exception as exc:  # try the next local Chromium build
            reasons.append(f'{exe or "playwright default"}: {str(exc).splitlines()[0][:160]}')
    if instance is None:
        manager.stop()
        pytest.skip('No Chromium could be launched: ' + ' | '.join(reasons))
    yield instance
    instance.close()
    manager.stop()


class Harness:
    """One page on the harness, recording console errors and every request URL."""

    def __init__(self, page):
        self.page = page
        self.errors = []
        self.requests = []
        page.on('console', lambda m: m.type == 'error' and self.errors.append({'text': m.text, 'url': (m.location or {}).get('url', '')}))
        page.on('pageerror', lambda e: self.errors.append({'text': f'pageerror: {e}', 'url': ''}))
        page.on('request', lambda r: self.requests.append(r.url))
        page.on('requestfailed', lambda r: self.errors.append({'text': f'requestfailed: {r.failure}', 'url': r.url, 'failed': True}))

    def open(self, config=None, hash_=''):
        self.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
        self.page.goto(HARNESS.as_uri() + hash_, timeout=20000)
        self.page.wait_for_function('window.__lhReady === true', timeout=15000)
        return self.page

    def non_file_requests(self):
        # blob: URLs here are page-local objects (for example the sandboxed guide
        # preview), not network traffic.
        return [u for u in self.requests if not u.startswith(('file:', 'blob:'))]

    def app_errors(self, allow_missing=()):
        """Console errors, minus a missing-module load for a view not built yet."""
        out = []
        for e in self.errors:
            url = e.get('url', '')
            if any(url.endswith(name) for name in allow_missing):
                continue
            out.append(e)
        return out


@pytest.fixture
def harness(browser):
    created = []

    def make(viewport=(1440, 1000), color_scheme='light', reduced_motion='no-preference', forced_colors='none',
             is_mobile=False, has_touch=False):
        context = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, color_scheme=color_scheme,
                                      reduced_motion=reduced_motion, forced_colors=forced_colors,
                                      is_mobile=is_mobile, has_touch=has_touch)
        page = context.new_page()
        page.set_default_timeout(10000)
        h = Harness(page)
        created.append(context)
        return h
    yield make
    for c in created:
        c.close()


@pytest.fixture(scope='session')
def shots_dir(tmp_path_factory):
    target = os.environ.get('LH_UI_SHOTS')
    path = pathlib.Path(target) if target else tmp_path_factory.mktemp('lh-ui-shots')
    path.mkdir(parents=True, exist_ok=True)
    return path
