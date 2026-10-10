#!/usr/bin/env python3
"""Capture the real UI with an isolated real controller and the shipped Iris example.

Development-only bridge for environments whose managed Chromium blocks loopback
navigation. This is NOT a native KiroCrew, navigation, CSP, or token-storage test.
No user data, model calls, external search, or host app installation is used.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    if output == ROOT or output.is_relative_to(ROOT):
        parser.error('Capture outside the application, then review images before copying them into a release.')
    if output.exists() and any(output.iterdir()):
        parser.error('Output must be absent or empty. Existing evidence is not overwritten.')
    binary = os.environ.get('RS_CHROMIUM_PATH') or shutil.which('chromium')
    if not binary:
        parser.error('A reviewed Chromium installation is required; no browser is installed automatically.')
    output.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT))
    from playwright.sync_api import sync_playwright, expect
    from tests.test_browser import mount_page

    env = {k: v for k, v in os.environ.items() if k not in (
        'RS_GATEWAY_URL', 'RS_GATEWAY_TOKEN', 'RS_LOCAL_TOKEN', 'RESEARCH_STUDIO_HOME')}
    token = secrets.token_urlsafe(32)
    errors: list[str] = []
    captures: list[dict] = []
    with tempfile.TemporaryDirectory(prefix='rs-ui-capture-') as temporary:
        base = Path(temporary)
        home, exported = base / 'data', base / 'example-export'
        subprocess.run([sys.executable, str(ROOT/'tools/example_iris.py'),
                        '--home', str(home), '--output', str(exported), '--run'],
                       cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=90)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        process = subprocess.Popen([sys.executable, '-m', 'backend.server', '--home', str(home),
                                    '--port', str(port)], cwd=ROOT,
                                   env={**env, 'RS_LOCAL_TOKEN': token},
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                with socket.socket() as sock:
                    ready = sock.connect_ex(('127.0.0.1', port)) == 0
                if ready:
                    break
                if process.poll() is not None:
                    raise RuntimeError('Isolated capture server exited during startup.')
                time.sleep(.05)
            else:
                raise RuntimeError('Capture server did not become ready.')

            def bridge(request: dict) -> dict:
                path = request['path']
                if not path.startswith('/api/apps/research-studio/'):
                    raise ValueError('Capture bridge refused an unexpected route.')
                body = json.dumps(request['data']).encode() if request.get('data') is not None else None
                req = urllib.request.Request(f'http://127.0.0.1:{port}'+path, data=body,
                    method=request['method'], headers={'Authorization': 'Bearer '+token,
                    'X-Studio-Client': '1', 'Content-Type': 'application/json'})
                try:
                    with urllib.request.urlopen(req, timeout=30) as response:
                        raw = response.read()
                        return {'status': response.status, 'body': base64.b64encode(raw).decode()
                                if request.get('binary') else json.loads(raw)}
                except urllib.error.HTTPError as error:
                    return {'status': error.code, 'body': json.loads(error.read())}

            with sync_playwright() as playwright:
                # This test browser flag is not an application or experiment policy.
                browser = playwright.chromium.launch(headless=True, executable_path=binary,
                                                     args=['--no-sandbox'])
                page = browser.new_page(viewport={'width': 1440, 'height': 1060})
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.expose_function('__studioHTTP', bridge)
                mount_page(page)
                expect(page.locator('h1')).to_have_text('Iris: a reproducible baseline study')
                page.emulate_media(reduced_motion='reduce')

                def capture(name: str, view: str | None = None) -> None:
                    if view:
                        page.locator(f'[data-view={view}]').click()
                        expect(page.locator('[data-current-view]')).to_have_attribute('data-current-view', view)
                    page.wait_for_timeout(150)
                    path = output/(name+'.png')
                    page.screenshot(path=str(path), full_page=True)
                    captures.append({'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                     'viewport': page.viewport_size, 'horizontal_overflow':
                                     page.evaluate('document.documentElement.scrollWidth > innerWidth + 1')})

                capture('guided', 'guide')
                capture('overview', 'overview')
                page.locator('[data-action=theme]').click()
                capture('dark')
                page.locator('[data-action=theme]').click()
                capture('foundations', 'practice')
                capture('experiments', 'experiments')
                page.get_by_role('button', name='Review experiment plan', exact=True).click()
                expect(page.get_by_role('dialog')).to_be_visible()
                capture('approval')
                page.keyboard.press('Escape')  # Do not launch a new experiment from the screenshot.
                capture('manuscript', 'manuscript')
                capture('evidence', 'evidence')
                capture('documents', 'documents')
                capture('runs', 'runs')
                capture('improve', 'improve')
                capture('recovery', 'data')
                page.locator('[data-view=guide]').click()
                page.set_viewport_size({'width': 390, 'height': 844})
                capture('mobile')
                page.get_by_role('button', name='Open navigation', exact=True).click()
                capture('mobile-navigation')
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    receipt = {'release': json.loads((ROOT/'app.json').read_text())['version'],
               'source': 'Actual shipped ESM UI + actual isolated HTTP controller + executed Iris teaching data',
               'captures': captures, 'browser_errors': errors,
               'ui_source_sha256': {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'ui').glob('*')) if p.is_file()},
               'limitations': ['Explicit HTTP test bridge; normal navigation, native SDK and token persistence not established.',
                               'Test browser used --no-sandbox; this is not an application execution setting.',
                               'No live model calls, external search or user project data.']}
    (output/'capture-receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    if errors or any(row['horizontal_overflow'] for row in captures):
        raise SystemExit('Capture failed: inspect browser errors/overflow in the receipt.')
    print(json.dumps({'captured': len(captures), 'output': str(output), 'browser_errors': 0}))


if __name__ == '__main__':
    main()
