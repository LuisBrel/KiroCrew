"""Offline browser harness for the Personal Crew page (tests/browser).

It copies this app's real skills into a temp folder, seeds data/ with fixture
files, serves the page's own ui/ files plus the backend routes from
backend.routes.build_routes on 127.0.0.1, and drives a local Chrome through
Python Playwright. Nothing is downloaded or installed: a test skips when
Playwright or a local Chrome is missing. Every request that is not for the
local server is aborted and counted, and outbound socket connects from this
process are refused and counted, so a test can assert that none happened.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

COPY = ("scripts", "skills", "vendor-skills", "github-public-skills", "setup")
SKIP = shutil.ignore_patterns("state", "__pycache__", ".pytest_cache", "node_modules", ".venv*")
CID = "UC2WmuBuFq6gL08QYG-JjXKw"
ROUTE_HITS: set = set()   # (method, route) pairs the browser tests drove, across the session


def find_chrome() -> str | None:
    """A local Chrome or Chromium; PC_TEST_CHROME wins. Nothing is downloaded."""
    env = os.environ.get("PC_TEST_CHROME")
    if env:
        return env if Path(env).is_file() else None
    cands = []
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            cands.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
    cands.append(Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    for c in cands:
        if c.is_file():
            return str(c)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        got = shutil.which(name)
        if got:
            return got
    return None


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_app(tmp: Path, *, version: str = "0.2.0") -> Path:
    """A throwaway copy of this app with fixture data in data/."""
    root = tmp / "personal-crew"
    root.mkdir(parents=True)
    for top in COPY:
        if (APP / top).is_dir():
            shutil.copytree(APP / top, root / top, ignore=SKIP)
    schedule = APP / "crons/personal-crew-radar.schedule.json"
    if schedule.is_file():
        (root / "crons").mkdir()
        shutil.copyfile(schedule, root / "crons/personal-crew-radar.schedule.json")
    manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
    manifest["version"] = version
    _w(root / "app.json", json.dumps(manifest, indent=2))
    now = datetime.now(timezone.utc)
    z = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    _w(root / "data/briefs/2026-10-01-night.json", json.dumps({"warnings": ["older warning"]}))
    _w(root / "data/briefs/2026-10-02-morning.json", json.dumps({"warnings": ["source_failed: rss:example (timeout)"]}))
    shutil.copyfile(APP / "skills/briefing/assets/fixtures/sample-brief.json",
                    root / "data/briefs/2026-10-04-morning.json")
    _w(root / "data/briefing/source-health.json", json.dumps(
        {"sources": {"rss:example": {"consecutive_failures": 3, "last_error": "HTTP 503"},
                     "rss:fine": {"consecutive_failures": 0}}}))
    _w(root / "data/briefing/proposals/robot-learning.json", json.dumps({"topic": "robot learning", "scored_on": "2026-10-02", "rows": [
        {"name": "Robot Feed", "url": "https://robots.example.org/feed.xml", "fetch": "rss", "score": 8, "propose": True,
         "reasons": ["relevant", "has a feed"]},
        {"name": "Robot Lab News", "url": "https://lab.example.org/news", "fetch": "page", "score": 6, "propose": True, "reasons": ["page"]},
        {"name": "Robot API", "url": "https://api.example.org/robots", "fetch": "api", "score": 7, "propose": True, "reasons": ["api"]},
        {"name": "Robots TV", "url": "https://www.youtube.com/@robotstv", "fetch": "ego-browser", "score": 7, "propose": True, "reasons": ["channel"]},
        {"name": "Old Robots", "url": "https://old.example.org/rss", "fetch": "rss", "score": 2, "propose": False,
         "reasons": ["excluded: already in the registry"]},
    ]}))
    _w(root / "data/linkedin/drafts/2026-10-02-post.md", "A draft about **robots**.\n\nSecond line.\n")
    audit = [
        {"time": z(now - timedelta(hours=2)), "event": "finish", "action": "linkedin.post", "approval_quote": "yes post it"},
        {"time": z(now - timedelta(hours=3)), "event": "finish", "action": "linkedin.comment"},
        {"time": "2026-10-02T08:00:00", "event": "finish", "action": "linkedin.post"},
    ]
    _w(root / "data/ego-browser/autopost-audit.jsonl", "".join(json.dumps(a) + "\n" for a in audit))
    _w(root / "skills/google-workspace/state/inbox-triage-2026-10-02.json", json.dumps({"unread": 3}))
    return root


class NetGuard:
    """Refuse and count outbound socket connects that are not loopback, in this process."""

    LOCAL = ("127.0.0.1", "::1", "localhost")

    def __init__(self):
        self.attempts: list[str] = []
        self._orig = None

    def _ok(self, address) -> bool:
        host = address[0] if isinstance(address, tuple) and address else address
        return isinstance(host, str) and (host in self.LOCAL or host.startswith("127."))

    def __enter__(self):
        guard, orig = self, socket.socket.connect
        orig_ex = socket.socket.connect_ex
        self._orig = (orig, orig_ex)

        def connect(sock, address):
            if sock.family in (socket.AF_INET, socket.AF_INET6) and not guard._ok(address):
                guard.attempts.append(repr(address))
                raise ConnectionRefusedError("network blocked by the test harness")
            return orig(sock, address)

        def connect_ex(sock, address):
            if sock.family in (socket.AF_INET, socket.AF_INET6) and not guard._ok(address):
                guard.attempts.append(repr(address))
                return 111
            return orig_ex(sock, address)

        socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
        return self

    def __exit__(self, *exc):
        socket.socket.connect, socket.socket.connect_ex = self._orig
        return False



# ---------------------------------------------------------------- static pages
HARNESS = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Personal Crew test</title>
<link rel="stylesheet" href="/ui/panel.css"></head><body style="margin:0">
<div id="root" style="min-height:100vh"></div>
<script type="module">
import {mountPanel} from '/ui/panel.mjs';
async function call(method, path, body) {
  const init = {method, redirect: 'error', credentials: 'same-origin'};
  if (body !== undefined) { init.headers = {'Content-Type': 'application/json'}; init.body = JSON.stringify(body); }
  const r = await fetch(path, init);
  const t = await r.text();
  if (!r.ok) throw new Error('API ' + r.status + ': ' + t);
  return JSON.parse(t);
}
const api = {get: p => call('GET', p), post: (p, b) => call('POST', p, b)};
const q = new URLSearchParams(location.search);
window.__pcViews = [];
window.__pcDispose = mountPanel(document.getElementById('root'), {api, version: '0.2.0',
  initialView: q.get('view') || 'overview', onView: v => window.__pcViews.push(v)});
window.__pcReady = true;
</script></body></html>"""

INDEX = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>index.mjs test</title>
<script type="importmap">{"imports": {"react": "/shim/react.mjs", "@kirocrew/app-sdk": "/shim/sdk.mjs"}}</script>
</head><body><script type="module">
import PersonalCrew from '/ui/index.mjs';
import {__runEffects} from '/shim/react.mjs';
import {calls} from '/shim/sdk.mjs';
const el = PersonalCrew();
const host = document.createElement('div');
document.body.append(host);
el.props.ref.current = host;
window.__idx = {el, host, calls, cleanups: __runEffects()};
window.__pcReady = true;
</script></body></html>"""

REACT_SHIM = """const effects = [];
export function useRef(v) { return {current: v === undefined ? null : v}; }
export function useEffect(fn) { effects.push(fn); }
export function createElement(type, props, ...children) { return {type, props: props || {}, children}; }
export function __runEffects() { return effects.splice(0).map(f => f()); }
export default {createElement, useRef, useEffect};
"""

SDK_SHIM = """export const calls = [];
async function call(method, path, body) {
  const init = {method, credentials: 'same-origin'};
  if (body !== undefined) { init.headers = {'Content-Type': 'application/json'}; init.body = JSON.stringify(body); }
  const r = await fetch(path, init);
  const t = await r.text();
  if (!r.ok) throw new Error('API ' + r.status + ': ' + t);
  return JSON.parse(t);
}
export function useAppApi() {
  return {get: (p, o) => { calls.push({m: 'GET', p, o: o || null}); return call('GET', p); },
          post: (p, b) => { calls.push({m: 'POST', p}); return call('POST', p, b); }};
}
export function useAppInfo() { return {version: '0.2.0'}; }
"""

JS = "text/javascript; charset=utf-8"


class PanelServer:
    """backend.routes on 127.0.0.1:<free port>, in a thread, for one app root."""

    BASE = "/api/apps/personal-crew"

    def __init__(self, root: Path):
        self.root = root
        self.hits: list[tuple[str, str, int]] = []
        self.port = None
        self._loop = self._runner = self._thread = None
        self.youtube_ego_stub = None
        self.youtube_native_preview_stub = None
        self.youtube_native_apply_stub = None
        self.youtube_native_continue_stub = None
        self.overview_stub = None

    def _app(self):
        from aiohttp import web
        from backend.panel import Panel
        from backend.routes import build_routes

        hits = self.hits

        @web.middleware
        async def dashboard_user(request, handler):
            if request.path.startswith(self.BASE):
                request["app"] = ""          # what the gateway sets for the signed-in dashboard user
            resp = await handler(request)
            hits.append((request.method, request.path, resp.status))
            return resp

        app = web.Application(middlewares=[dashboard_user])
        panel = Panel(self.root)
        original_overview = panel.overview
        def overview():
            if self.overview_stub is not None:
                return self.overview_stub(original_overview)
            return original_overview()
        panel.overview = overview
        original_youtube_ego = panel.radar_youtube_ego

        def youtube_ego(action, args=None, apply=False):
            if self.youtube_ego_stub is not None:
                result = self.youtube_ego_stub(action, args or {}, apply)
                if isinstance(result, dict) and result.get("mode") == "awaiting_user":
                    saved = panel.radar.record_youtube_action(action, result.get("target"), result.get("proposed", {}))
                    result["review_id"] = saved["id"]
                    result["review_status"] = saved["status"]
                return result
            return original_youtube_ego(action, args, apply)

        panel.radar_youtube_ego = youtube_ego
        original_native_preview, original_native_apply = panel.radar_youtube_native_preview, panel.radar_youtube_native_apply
        panel.radar_youtube_native_preview = lambda action, args: (self.youtube_native_preview_stub(action, args)
            if self.youtube_native_preview_stub is not None else original_native_preview(action, args))
        panel.radar_youtube_native_apply = lambda ident, digest: (self.youtube_native_apply_stub(ident, digest)
            if self.youtube_native_apply_stub is not None else original_native_apply(ident, digest))
        original_native_continue = panel.radar_youtube_native_continue
        panel.radar_youtube_native_continue = lambda ident, digest: (self.youtube_native_continue_stub(ident, digest)
            if self.youtube_native_continue_stub is not None else original_native_continue(ident, digest))
        # Finance refresh normally invokes a KiroCrew artifact publisher in a
        # subprocess. Browser fixtures must never publish outside this copy.
        panel.finance.refresh_artifact = lambda: {"ok": True, "overview": panel.finance.overview()}
        for method, path, handler in build_routes(panel):
            app.router.add_route(method, self.BASE + path, handler)
        pages = {"/harness.html": (HARNESS, "text/html; charset=utf-8"), "/index.html": (INDEX, "text/html; charset=utf-8"),
                 "/shim/react.mjs": (REACT_SHIM, JS), "/shim/sdk.mjs": (SDK_SHIM, JS)}

        async def page(request):
            body, ctype = pages[request.path]
            return web.Response(text=body, headers={"Content-Type": ctype, "Cache-Control": "no-store"})

        async def ui(request):
            name = request.match_info["name"]
            if name not in ("index.mjs", "panel.mjs", "panel.css"):
                raise web.HTTPNotFound()
            ctype = "text/css; charset=utf-8" if name.endswith(".css") else JS
            return web.Response(body=(APP / "ui" / name).read_bytes(), headers={"Content-Type": ctype, "Cache-Control": "no-store"})

        for p in pages:
            app.router.add_get(p, page)
        app.router.add_get("/ui/{name}", ui)
        return app

    def start(self) -> "PanelServer":
        import asyncio
        import threading
        from aiohttp import web

        ready = threading.Event()

        def run():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._runner = web.AppRunner(self._app())
            self._loop.run_until_complete(self._runner.setup())
            site = web.TCPSite(self._runner, "127.0.0.1", 0)
            self._loop.run_until_complete(site.start())
            self.port = site._server.sockets[0].getsockname()[1]
            ready.set()
            self._loop.run_forever()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        if not ready.wait(20):
            raise RuntimeError("the test server did not start")
        return self

    @property
    def origin(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def stop(self) -> None:
        import asyncio
        if self._loop is None:
            return
        asyncio.run_coroutine_threadsafe(self._runner.cleanup(), self._loop).result(20)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(20)

    def api_hits(self) -> set[tuple[str, str]]:
        return {(m, p[len(self.BASE):]) for m, p, _ in self.hits if p.startswith(self.BASE)}
