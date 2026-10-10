"""Offline Chrome check of the Web switch panel and the "while off" marks, from fixtures. No network.

Same mechanism as ``web_activity_browser.py`` (whose ``inline`` and ``browser_path`` it reuses):
Playwright's Python API on a local Chrome, ``page.set_content`` only, the UI modules inlined, so
the page makes no request at all. It renders the view model ``ControlOverview.tsx`` renders (same
text, same controls) with plain DOM; it is not the React component in a live host. The buttons
change the fixture model in the page; nothing is sent anywhere.

    python venture-control/ui/tests/web_switch_browser.py --out <dir>
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from web_activity_browser import browser_path, inline  # noqa: E402  (same folder, same mechanism)

PAGE = """<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><title>Venture web switch (fixture)</title>
<style>
:root{--bg:#ffffff;--text:#111827;--muted:#4b5563;--border:#d1d5db;--ok-bg:#dcfce7;--ok:#166534;--warn-bg:#fef3c7;--warn:#92400e;--chip:#f3f4f6;--btn:#e5e7eb}
[data-theme=dark]{--bg:#0f1115;--text:#e5e7eb;--muted:#a1a1aa;--border:#2f3440;--ok-bg:#14361f;--ok:#86efac;--warn-bg:#3a2a0a;--warn:#fcd34d;--chip:#1f232b;--btn:#262b35}
body{margin:0;background:var(--bg);color:var(--text);font:14px system-ui,sans-serif}
main{padding:20px;max-width:1200px}.muted{color:var(--muted);font-size:11px}.strong{font-size:11px;font-weight:600}
.card{border:1px solid var(--border);border-radius:12px;padding:16px;margin:12px 0}h2{font-size:15px;margin:0}
.row{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
.role{border:1px solid var(--border);border-radius:10px;padding:8px;margin:6px 0}.name{font-weight:500;overflow:hidden;text-overflow:ellipsis}
button{background:var(--btn);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:4px 10px;font:inherit;font-size:12px;cursor:pointer}
button:disabled{opacity:.5;cursor:default}button:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
.badge{display:inline-block;border-radius:999px;padding:1px 8px;font-size:11px;background:var(--chip);color:var(--text)}
.badge.ok{background:var(--ok-bg);color:var(--ok)}.badge.warn{background:var(--warn-bg);color:var(--warn)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:12px;text-align:left}
th,td{border-bottom:1px solid var(--border);padding:8px 12px 8px 0;vertical-align:top}th{font-size:11px;text-transform:uppercase;color:var(--muted);font-weight:500}
.mono{font-family:ui-monospace,monospace;font-size:11px;word-break:break-all}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
</style></head><body><main>
<section class="card" id="switch"><div class="row"><div><h2>Web switch</h2><p id="scope" class="muted"></p></div><span id="switch-state" class="badge"></span></div>
<p id="session" class="strong" role="note"></p><p id="availability" class="muted"></p><div id="roles"></div><p id="notice" class="muted" role="status"></p></section>
<section class="card" id="web"><div><h2>Web activity</h2><p id="summary" class="muted"></p><p id="while-off" class="strong"></p></div><div id="table"></div></section>
</main>
<script id="switch-fixture" type="application/json">__SWITCH__</script>
<script id="log-fixture" type="application/json">__LOG__</script>
<script type="module">
__MODULES__
const raw = JSON.parse(document.getElementById('switch-fixture').textContent)
const log = JSON.parse(document.getElementById('log-fixture').textContent)
const activity = normalizeWebActivity(log)
let model = normalizeWebSwitch(raw)
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n }
function toggle(role, web) {
  // Stands in for the POST: builds the same body, then applies it to the fixture model. No request.
  const body = webSwitchBody(role, web)
  const roles = raw.roles.map((row) => (body.role === 'all' || row.role === body.role)
    ? { ...row, web: body.web, mechanism: 'soft', enforced: false, soft_prompt: !body.web } : row)
  const history = raw.history.concat((body.role === 'all' ? WEB_SWITCH_ROLES : [body.role]).map((r) => ({ at: '2026-10-04T11:00:00Z', role: r, web: body.web ? 'on' : 'off', mechanism: 'soft', trigger: 'owner' })))
  raw.roles = roles; raw.history = history; window.__lastBody = body
  model = normalizeWebSwitch(raw); render()
}
function render() {
  document.getElementById('scope').textContent = WEB_SWITCH_SCOPE_NOTE
  document.getElementById('session').textContent = WEB_SWITCH_SESSION_NOTE
  document.getElementById('availability').textContent = webSwitchAvailability(model)
  const badge = document.getElementById('switch-state')
  badge.textContent = model.status === 'ok' ? (model.available ? 'enforced' : 'soft fallback') : model.status
  badge.className = 'badge ' + (model.status === 'ok' && model.available ? 'ok' : 'warn')
  const roles = document.getElementById('roles'); roles.replaceChildren()
  for (const row of model.roles) {
    const box = el('div', 'role row'); box.dataset.role = row.role
    const left = el('div'); left.append(el('div', 'name', row.role), el('div', 'muted', row.label))
    const action = row.web ? 'Turn web off' : 'Turn web on'
    const button = el('button', '', action); button.setAttribute('aria-label', action + ' for ' + row.role)
    button.addEventListener('click', () => toggle(row.role, !row.web))
    box.append(left, button); roles.append(box)
  }
  const all = el('button', '', 'Turn all web off'); all.id = 'all-off'; all.disabled = model.roles.every((row) => !row.web)
  all.addEventListener('click', () => toggle('all', false)); roles.append(all)
  const marked = markWhileOff(activity, model.history)
  document.getElementById('summary').textContent = webActivitySummary(activity)
  document.getElementById('while-off').textContent = webWhileOffSummary(marked)
  const table = el('table'); const head = el('tr')
  for (const label of ['Time', 'Agent', 'Tool', 'URL or query', 'Result']) { const th = el('th', '', label); th.scope = 'col'; head.append(th) }
  const thead = el('thead'); thead.append(head); table.append(thead); const tbody = el('tbody')
  for (const row of marked.rows) {
    const tr = el('tr'); tr.dataset.id = row.id
    tr.append(el('td', '', row.timeLabel), el('td', '', row.agent), el('td', 'mono', row.tool), el('td', 'mono', row.target))
    const td = el('td'); td.append(el('span', 'badge ' + row.variant, row.status))
    if (row.whileOff) { const d = el('div'); d.append(el('span', 'badge warn while-off', row.whileOff)); td.append(d) }
    tr.append(td); tbody.append(tr)
  }
  table.append(tbody); const wrap = el('div', 'scroll'); wrap.append(table)
  document.getElementById('table').replaceChildren(wrap)
}
render()
window.__ready = true
</script></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "venture-web-switch")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    switch = (UI / "tests" / "fixtures" / "web-switch-state.json").read_text(encoding="utf-8")
    log = (UI / "tests" / "fixtures" / "sel-web-events.json").read_text(encoding="utf-8")
    modules = "\n".join(inline(UI / "src" / name) for name in ("web-activity.mjs", "web-switch.mjs"))
    html = (PAGE.replace("__SWITCH__", switch.replace("<", "\\u003c")).replace("__LOG__", log.replace("<", "\\u003c"))
            .replace("__MODULES__", modules))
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
        check("session note shown", page.locator("#session").inner_text() == "A running session keeps its tools until a new session starts.")
        check("session note is a note", page.locator("#session").get_attribute("role") == "note")
        check("owner-only scope shown", "Owner only" in page.locator("#scope").inner_text()
              and "only web_fetch and web_search" in page.locator("#scope").inner_text())
        check("fallback says not available on this KiroCrew", "not available on this KiroCrew" in page.locator("#availability").inner_text())
        check("fallback says soft: not enforced", "soft: not enforced" in page.locator("#availability").inner_text())
        check("three role rows", page.locator("#roles .role").count() == 3)
        labels = page.locator("#roles .role .muted").all_inner_texts()
        check("role labels", labels == ["Web on (as shipped)", "Web off (soft: not enforced)", "Web off (enforced: web tools removed)"])
        check("buttons named per role", page.get_by_role("button", name="Turn web off for research-opportunity-lead").count() == 1
              and page.get_by_role("button", name="Turn web on for ux-researcher").count() == 1)
        check("four calls marked while off", page.locator(".while-off").count() == 4)
        marked = sorted(page.locator("tr:has(.while-off)").evaluate_all("rows => rows.map(r => r.dataset.id)"))
        check("marked rows are e04 e11 e12 e14", marked == ["e04", "e11", "e12", "e14"])
        check("while-off summary", page.locator("#while-off").inner_text() == "4 of these calls were made while that role's web was switched off.")
        check("soft mark text", "called while web was off (soft: not enforced)" in page.locator("tr[data-id=e11]").inner_text())
        page.screenshot(path=str(out / "w3b-web-switch-light.png"), full_page=True)
        page.evaluate("document.documentElement.dataset.theme = 'dark'")
        check("dark theme applied", page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(15, 17, 21)")
        page.screenshot(path=str(out / "w3b-web-switch-dark.png"), full_page=True)
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        page.get_by_role("button", name="Turn web off for research-opportunity-lead").click()
        check("one role off sends one role", page.evaluate("window.__lastBody") == {"role": "research-opportunity-lead", "web": False})
        check("all off now disabled", page.locator("#all-off").is_disabled())
        page.get_by_role("button", name="Turn web on for ux-researcher").click()
        page.locator("#all-off").click()
        check("all off sends role all, web false", page.evaluate("window.__lastBody") == {"role": "all", "web": False})
        check("all rows off", page.locator("#roles .role .muted").all_inner_texts() == ["Web off (soft: not enforced)"] * 3)
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            check(f"{width}px no page overflow", page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
        page.set_viewport_size({"width": 390, "height": 1000})
        page.screenshot(path=str(out / "w3b-web-switch-mobile.png"), full_page=True)
        check("model text rendered as text, no injected elements", page.locator("#table img, #table script, #roles img").count() == 0)
        check("no JavaScript errors", not errors)
        check("no network requests", not requests)
        version = browser.version
        browser.close()
    (out / "w3b-browser.json").write_text(json.dumps({
        "passed": len(results), "checks": results, "javascript_errors": errors, "network_requests": requests,
        "browser": version, "executable": executable or "playwright default",
        "method": "Chrome page.set_content with inlined ui/src modules and fixtures; not the React component in a live host"},
        indent=2) + "\n", encoding="utf-8")
    print(f"{len(results)} Chrome checks passed; no JavaScript errors; no network requests. Browser {version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
