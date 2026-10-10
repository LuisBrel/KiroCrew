#!/usr/bin/env python3
"""Exercise the built GUI against the real local API and an isolated simulation."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'packages/apple-agents-core/src'
API = ROOT / 'apps/control-plane-api/src'
sys.path.insert(0, str(CORE))
from apple_agents_core.engine import AgentEngine


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--report-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.report_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright, expect
    checks: list[str] = []
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix='apple-protocol-dormant-gui-') as temporary:
        workspace = Path(temporary)
        feature = workspace / 'Workspace verification.md'
        feature.write_text('# Feature\n\n## Problem\nVerify the local workspace.\n\n## User outcome\nTruthful simulation evidence.\n\n## In scope\nLocal simulation.\n\n## Out of scope\nProduction.\n\n## Acceptance criteria\n- Never report an app release.\n')
        engine = AgentEngine(workspace)
        engine.initialize('Apple Engineering')
        engine.plan(feature)
        with socket.socket() as available:
            available.bind(('127.0.0.1', 0))
            port = available.getsockname()[1]
        credential = secrets.token_urlsafe(32)
        env = {**os.environ, 'PYTHONPATH': os.pathsep.join([str(CORE), str(API)]), 'APPLE_AGENTS_WORKSPACE': str(workspace), 'APPLE_AGENTS_API_TOKEN': credential}
        url = f'http://127.0.0.1:{port}'
        with (output / 'api.log').open('w') as log:
            server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'control_plane_api.app:app', '--host', '127.0.0.1', '--port', str(port)], cwd=ROOT, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        with urllib.request.urlopen(url + '/health', timeout=.2) as response:
                            if response.status == 200: break
                    except OSError: time.sleep(.1)
                else: raise AssertionError('Local API did not start')
                with sync_playwright() as play:
                    browser = play.chromium.launch(channel='chrome', headless=True)
                    page = browser.new_page(viewport={'width': 1440, 'height': 1100}, device_scale_factor=1)
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.on('dialog', lambda dialog: dialog.accept())
                    requests: list[str] = []
                    page.on('request', lambda request: requests.append(request.url))
                    page.goto(url)
                    expect(page.get_by_role('heading', name='Connect to your local workspace')).to_be_visible()
                    checks.append('disconnected onboarding')
                    page.get_by_label('Local access token').fill(credential)
                    page.get_by_role('button', name='Connect', exact=True).click()
                    expect(page.get_by_role('heading', name='Simulation workspace')).to_be_visible()
                    expect(page.get_by_role('button', name='Continue simulation')).to_be_disabled()
                    page.get_by_role('button', name='Approve', exact=True).click()
                    expect(page.get_by_role('button', name='Continue simulation')).to_be_enabled()
                    checks.append('real API approval with explicit confirmation')
                    page.get_by_role('button', name='Continue simulation').click()
                    expect(page.locator('.run-controls')).to_contain_text('COMPLETED', timeout=20000)
                    expect(page.get_by_role('button', name='Continue simulation')).to_be_disabled()
                    checks.append('real simulation execution and state-aware controls')
                    page.locator('[data-task="IOS-101"]').click()
                    expect(page.locator('.inspector')).to_contain_text('apps/golden-reference-product/**')
                    expect(page.locator('.inspector')).to_contain_text('0 retries')
                    expect(page.locator('.readiness')).to_have_text('Not release-ready')
                    checks.append('canonical owned paths, retries and release status')
                    expect(page.get_by_role('heading', name='One library. Explicitly selected capabilities.')).to_be_visible()
                    expect(page.locator('.library-panel')).to_contain_text('34 entry skills')
                    checks.append('integrated library is visible without claiming live-agent activation')
                    assert credential not in page.content()
                    assert all(credential not in value for value in requests)
                    assert page.evaluate('JSON.stringify({...localStorage,...sessionStorage})') == '{}'
                    checks.append('credential absent from URL, DOM and browser storage')
                    page.screenshot(path=str(output/'desktop-light.png'), full_page=True)
                    page.get_by_role('button', name='Toggle color theme').click()
                    page.screenshot(path=str(output/'desktop-dark.png'), full_page=True)
                    page.set_viewport_size({'width': 390, 'height': 844})
                    page.emulate_media(reduced_motion='reduce')
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.screenshot(path=str(output/'mobile.png'), full_page=True)
                    checks.append('desktop/mobile layout, theme and reduced-motion rendering')
                    with page.expect_download() as download:
                        page.get_by_role('button', name='Export status').click()
                    saved = output/'exported-status.json'
                    download.value.save_as(saved)
                    assert credential not in saved.read_text()
                    assert json.loads(saved.read_text())['snapshot']['readiness']['ready'] is False
                    checks.append('truthful credential-free status export')
                    page.get_by_role('button', name='Disconnect', exact=True).click()
                    expect(page.get_by_label('Local access token')).to_be_focused()
                    expect(page.locator('[data-task]')).to_have_count(0)
                    checks.append('disconnect clears snapshot and restores keyboard focus')
                    browser.close()
            finally:
                server.terminate()
                try: server.wait(timeout=5)
                except subprocess.TimeoutExpired: server.kill(); server.wait()
    if errors: raise AssertionError(errors)
    report = {'status':'PASS', 'scope':'real-local-api-browser-integration', 'checks':checks, 'page_errors':errors, 'limitations':['Not a VoiceOver or physical-device audit.', 'Not a production agent competence evaluation.']}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return 0

if __name__ == '__main__': raise SystemExit(main())
