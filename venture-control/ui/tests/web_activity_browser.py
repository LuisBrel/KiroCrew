"""Offline Chrome check of the Web activity view, driven by a fixture log. No gateway, no network.

Same mechanism as ``workspace/preview/test_browser.py``: Playwright's Python API on a local
Chromium/Chrome, ``page.set_content`` only. The two UI modules are inlined into the page, so the
page makes no request at all. It renders the view model that ``ControlOverview.tsx`` renders (same
text, same columns) with plain DOM ``textContent``; it is not the React component in a live host.

    python venture-control/ui/tests/web_activity_browser.py --out <dir>

Uses ``CHROME_EXECUTABLE`` when set, then a local Google Chrome, then ``chromium`` on PATH. It
never installs or downloads anything.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[1]
SECRETS = ["abc123", "hunter2", "user:pass@", "XYZ987", "QQ11", "TT22", "SESS44", "SIG55", "CODE66", "CS77", "AU88"]
PROBE = {"schema": "venture.web-permission-probe.v1", "app": "venture-control", "observed_at": "2026-10-04T10:20:00Z",
         "source": "fixture", "kinds": [{"kind": "fetch", "tool": "web_fetch", "asks": "no", "reason": "kind_auto_approved"},
                                        {"kind": "search", "tool": "web_search", "asks": "unknown", "reason": "kind_unproven"}]}

PAGE = """<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><title>Venture web activity (fixture)</title>
<style>
:root{--bg:#ffffff;--text:#111827;--muted:#4b5563;--border:#d1d5db;--ok-bg:#dcfce7;--ok:#166534;--warn-bg:#fef3c7;--warn:#92400e;--chip:#f3f4f6}
[data-theme=dark]{--bg:#0f1115;--text:#e5e7eb;--muted:#a1a1aa;--border:#2f3440;--ok-bg:#14361f;--ok:#86efac;--warn-bg:#3a2a0a;--warn:#fcd34d;--chip:#1f232b}
body{margin:0;background:var(--bg);color:var(--text);font:14px system-ui,sans-serif}
main{padding:20px;max-width:1200px}.muted{color:var(--muted);font-size:11px}.card{border:1px solid var(--border);border-radius:12px;padding:16px;margin:12px 0}
h2{font-size:15px;margin:0}.row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px}
.badge{display:inline-block;align-self:flex-start;border-radius:999px;padding:1px 8px;font-size:11px;background:var(--chip);color:var(--text)}
.badge.ok{background:var(--ok-bg);color:var(--ok)}.badge.warn{background:var(--warn-bg);color:var(--warn)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:12px;text-align:left}
th,td{border-bottom:1px solid var(--border);padding:8px 12px 8px 0;vertical-align:top}th{font-size:11px;text-transform:uppercase;color:var(--muted);font-weight:500}
.mono{font-family:ui-monospace,monospace;font-size:11px;word-break:break-all}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
</style></head><body><main>
<section class="card" aria-live="polite"><div id="probe-line" class="muted"></div></section>
<section class="card" id="web"><div class="row"><div><h2>Web activity</h2><p id="summary" class="muted"></p></div><span id="state" class="badge"></span></div>
<p id="source" class="muted"></p><p id="notice" class="muted" role="note"></p><div id="table"></div></section>
<section class="card" id="missing"><h2>Web activity</h2><p id="missing-summary" class="muted"></p></section>
</main>
<script id="fixture" type="application/json">__FIXTURE__</script>
<script id="probe" type="application/json">__PROBE__</script>
<script type="module">
__MODULES__
const log = JSON.parse(document.getElementById('fixture').textContent)
const probe = JSON.parse(document.getElementById('probe').textContent)
const activity = normalizeWebActivity(log)
const answer = withObservedWebCalls(normalizeWebPermission(probe), observedWebAnswers(activity))
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n }
const line = document.getElementById('probe-line')
line.textContent = webPermissionLine(answer); line.title = webPermissionTooltip(answer)
line.append(el('span', 'sr-only', ' ' + webPermissionTooltip(answer)))
document.getElementById('summary').textContent = webActivitySummary(activity)
const badge = document.getElementById('state'); badge.textContent = activity.status === 'ok' ? 'read' : activity.status.replace('_', ' ')
badge.className = 'badge ' + (activity.status === 'ok' ? 'ok' : 'warn')
document.getElementById('source').textContent = WEB_ACTIVITY_SOURCE
document.getElementById('notice').textContent = WEB_MASK_NOTICE
const wrap = el('div', 'scroll'); const table = el('table'); table.append(el('caption', 'sr-only', 'Web calls by the three research roles, newest first'))
const head = el('tr'); for (const label of ['Time', 'Agent', 'Session', 'Tool', 'URL or query', 'Result']) { const th = el('th', '', label); th.scope = 'col'; head.append(th) }
const thead = el('thead'); thead.append(head); table.append(thead)
const body = el('tbody')
for (const row of activity.rows) {
  const tr = el('tr'); tr.dataset.id = row.id
  tr.append(el('td', '', row.timeLabel), el('td', '', row.agent), el('td', 'mono', row.session), el('td', 'mono', row.tool), el('td', 'mono', row.target))
  const td = el('td'); td.append(el('span', 'badge ' + row.variant, row.status)); tr.append(td); body.append(tr)
}
table.append(body); wrap.append(table); document.getElementById('table').append(wrap)
document.getElementById('missing-summary').textContent = webActivitySummary(webActivityFailure({ status: 404 }))
window.__ready = true
</script></body></html>"""


def inline(path: Path) -> str:
    return re.sub(r"^export ", "", path.read_text(encoding="utf-8"), flags=re.M)


def browser_path() -> str | None:
    for candidate in (os.environ.get("CHROME_EXECUTABLE"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                      shutil.which("chrome"), shutil.which("chromium")):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "venture-web-activity")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    fixture = (UI / "tests" / "fixtures" / "sel-web-events.json").read_text(encoding="utf-8")
    html = (PAGE.replace("__FIXTURE__", fixture.replace("<", "\\u003c"))
            .replace("__PROBE__", json.dumps(PROBE).replace("<", "\\u003c"))
            .replace("__MODULES__", inline(UI / "src" / "web-permission.mjs") + "\n" + inline(UI / "src" / "web-activity.mjs")))
    results, errors, requests = [], [], []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        results.append(name)

    executable = browser_path()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, **({"executable_path": executable} if executable else {}))
        page = browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce").new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.set_content(html, wait_until="load")
        page.wait_for_function("window.__ready === true")
        check("ten research-role web calls listed", page.locator("#table tbody tr").count() == 10)
        check("newest first", page.locator("#table tbody tr").first.get_attribute("data-id") == "e15")
        check("six result columns", page.locator("#table thead th").count() == 6)
        text = page.locator("main").inner_text()
        markup = page.locator("main").evaluate("n => n.outerHTML")  # what is shown; the fixture script sits outside
        for secret in SECRETS:
            check("masked: " + secret, secret not in text and secret not in markup)
        check("masked URL shown", "https://***@example.com/a?api_key=***&sig=***&lang=en#access_token=***" in text)
        check("masking is stated in the UI", "user:password@" in page.locator("#notice").inner_text())
        check("source is stated in the UI", "security event log" in page.locator("#source").inner_text())
        check("summary counts", page.locator("#summary").inner_text().startswith("10 web calls by the research roles in the last 17"))
        check("probe line folds in observed calls",
              page.locator("#probe-line").evaluate("n => n.firstChild.textContent")
              == "KiroCrew asks before each web call: fetch unknown (observed) \u00b7 search yes (observed)")
        check("probe tooltip explains observed", "come from the web calls listed under Web activity" in page.locator("#probe-line").get_attribute("title"))
        check("not available state", page.locator("#missing-summary").inner_text() == "Web activity is not available on this KiroCrew.")
        check("model text rendered as text, no injected elements", page.locator("#table img, #table script").count() == 0)
        page.screenshot(path=str(out / "w3-web-activity-light.png"), full_page=True)
        page.evaluate("document.documentElement.dataset.theme = 'dark'")
        check("dark theme applied", page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(15, 17, 21)")
        page.screenshot(path=str(out / "w3-web-activity-dark.png"), full_page=True)
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            check(f"{width}px no page overflow", page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
        page.set_viewport_size({"width": 390, "height": 1000})
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        page.screenshot(path=str(out / "w3-web-activity-mobile.png"), full_page=True)
        check("no JavaScript errors", not errors)
        check("no network requests", not requests)
        version = browser.version
        browser.close()
    (out / "w3-browser.json").write_text(json.dumps({
        "passed": len(results), "checks": results, "javascript_errors": errors, "network_requests": requests,
        "browser": version, "executable": executable or "playwright default",
        "method": "Chrome page.set_content with inlined ui/src modules and a fixture log; not the React component in a live host"},
        indent=2) + "\n", encoding="utf-8")
    print(f"{len(results)} Chrome checks passed; no JavaScript errors; no network requests. Browser {version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
