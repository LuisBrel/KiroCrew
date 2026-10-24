"""Fixtures for the offline browser tests of the Personal Crew page.

Skips (never fails) when Python Playwright or a local Chrome is missing; nothing
is installed or downloaded. Set PC_TEST_SHOTS to a folder to keep a screenshot
of each panel, and PC_TEST_CHROME to pick the browser binary.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_harness as H  # noqa: E402

CHROME_ARGS = ["--no-first-run", "--no-default-browser-check", "--disable-background-networking",
               "--disable-component-update", "--disable-sync", "--disable-default-apps", "--disable-extensions",
               "--disable-domain-reliability", "--disable-client-side-phishing-detection", "--metrics-recording-only",
               # A dead proxy: anything that slips past the page-level block still cannot leave the machine.
               "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=127.0.0.1;localhost"]

ROUTE_HITS = H.ROUTE_HITS   # every backend route a browser test drove, across the session


# Module scope, not session: Playwright's sync API keeps an asyncio loop running in the main
# thread until pw.stop(), and every later test that calls asyncio.run() (test_panel_backend's
# RouteTests) would fail with "cannot be called from a running event loop".
@pytest.fixture(scope="module")
def chrome():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Python Playwright is not installed (nothing is installed by the tests)")
    exe = H.find_chrome()
    if not exe:
        pytest.skip("no local Chrome or Chromium found (set PC_TEST_CHROME)")
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch(executable_path=exe, headless=True, args=CHROME_ARGS, timeout=60_000)
    except Exception as exc:  # noqa: BLE001 - a browser that will not start is a skip, not a product failure
        pw.stop()
        message = " ".join(str(exc).split())[:300]
        pytest.skip(f"local Chrome did not start: {type(exc).__name__}: {message}")
    yield browser
    browser.close()
    pw.stop()


class PC:
    """One test's app tree, server, page and the offline counters."""

    def __init__(self, root, server, page, guard):
        self.root, self.server, self.page, self.guard = root, server, page, guard
        self.external: list[str] = []      # requests the page tried to send off the machine
        self.page_errors: list[str] = []
        self.origins = {server.origin}      # every local server this test started

    def open(self, view: str = "overview", page: str = "/harness.html"):
        self.page.goto(f"{self.server.origin}{page}?view={view}")
        self.page.wait_for_function("window.__pcReady === true", timeout=20_000)
        return self.page

    def shot(self, name: str) -> None:
        d = os.environ.get("PC_TEST_SHOTS")
        if d:
            Path(d).mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(Path(d) / f"{name}.png"), full_page=True)

    def restart(self, version: str | None = None):
        """Stop the server and start a new one on the same tree (an app update or a new gateway)."""
        ROUTE_HITS.update(self.server.api_hits())
        self.server.stop()
        if version:
            import json
            m = json.loads((self.root / "app.json").read_text(encoding="utf-8"))
            m["version"] = version
            (self.root / "app.json").write_text(json.dumps(m, indent=2), encoding="utf-8", newline="\n")
        self.server = H.PanelServer(self.root).start()
        self.origins.add(self.server.origin)
        return self.server

    def assert_offline(self) -> None:
        assert self.external == [], f"the page tried to reach: {self.external}"
        assert self.guard.attempts == [], f"the backend tried to connect to: {self.guard.attempts}"


@pytest.fixture
def pc(chrome, tmp_path):
    root = H.build_app(tmp_path)
    with H.NetGuard() as guard:
        server = H.PanelServer(root).start()
        ctx = chrome.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
        page = ctx.new_page()
        page.set_default_timeout(15_000)
        box = PC(root, server, page, guard)

        def route(r):
            url = r.request.url
            if any(url.startswith(o + "/") for o in box.origins):
                return r.continue_()
            box.external.append(url)
            return r.abort("blockedbyclient")

        ctx.route("**/*", route)
        page.on("pageerror", lambda e: box.page_errors.append(str(e)))
        try:
            yield box
        finally:
            ROUTE_HITS.update(box.server.api_hits())
            ctx.close()
            box.server.stop()
        assert box.page_errors == [], box.page_errors
        box.assert_offline()
