"""Browser tests for the Personal Crew page: every panel, button and route, offline.

Each test gets a fresh copy of the app (tests/browser/pc_harness.py), the real
backend routes on 127.0.0.1 and a local headless Chrome. The fixture fails a test
whose page threw an error or tried to reach anything off the machine.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import pytest

from pc_harness import APP, ROUTE_HITS

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect  # noqa: E402


def review_token_fields():
    issued = datetime.now(timezone.utc)
    return {"reviewToken": f"{int(issued.timestamp() * 1_000_000)}." + "a" * 64,
            "reviewTokenExpiresAt": (issued + timedelta(minutes=15)).isoformat().replace("+00:00", "Z")}


VIEWS = [  # nav label, view id, page heading
    ("Overview", "overview", "Overview"), ("Daily brief", "brief", "Daily brief"),
    ("Projects & Goals", "portfolio", "Projects & Goals"), ("Finance & Energy", "finance", "Finance & Energy"),
    ("Sources", "sources", "Briefing sources"), ("Topics", "topics", "Topics"),
    ("Discover", "discover", "Discover proposals"), ("Source health", "health", "Source health"),
    ("Skills", "skills", "Skills"), ("Parameters", "params", "Parameters"), ("Your edits", "edits", "Your edits"),
    ("LinkedIn", "linkedin", "LinkedIn"), ("Mail & Browser", "status", "Mail & Browser"),
    ("Research", "radar-research", "Personal Crew Radar · Research"),
    ("YouTube", "radar-youtube", "Personal Crew Radar · YouTube"),
    ("People to connect", "radar-people", "Personal Crew Radar · People to connect"),
]


def nav(page, label):
    page.locator("nav.pc-nav").get_by_role("button", name=re.compile("^" + re.escape(label))).click()


def heading(page, text):
    expect(page.locator("main h2")).to_have_text(text)


def wait_loaded(page):
    expect(page.locator("main [aria-busy='true']")).to_have_count(0)
    expect(page.locator("main .pc-error")).to_have_count(0)


def toast(page, pattern):
    """Wait for a toast, then clear it, so the next call can only match a toast shown after this one."""
    expect(page.locator(".pc-toast")).to_contain_text(re.compile(pattern))
    page.evaluate("document.querySelector('.pc-toast').textContent = ''")


def read(root, rel):
    return (root / rel).read_text(encoding="utf-8")


# ------------------------------------------------------------------ adapter
def test_index_adapter_mounts_loads_css_and_unmounts(pc):
    page = pc.open(page="/index.html")
    expect(page.locator(".pc nav.pc-nav button")).to_have_count(len(VIEWS))
    heading(page, "Overview")
    wait_loaded(page)
    assets = page.evaluate("""() => ({
      css: [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l => l.href)
        .find(href => new URL(href).pathname.endsWith('/ui/panel.css')),
      resources: performance.getEntriesByType('resource').map(r => r.name),
    })""")
    assert assets["css"]
    assert urlsplit(assets["css"]).query == "v=0.2.0"
    assert any("/ui/panel.mjs?v=0.2.0" in name for name in assets["resources"])
    gets = page.evaluate("window.__idx.calls.filter(c => c.m === 'GET')")
    assert gets and all(c["o"] == {"redirect": "error"} for c in gets), gets
    assert all(c["p"].startswith("/api/apps/personal-crew/") for c in page.evaluate("window.__idx.calls"))
    page.evaluate("window.__idx.cleanups.forEach(f => f && f())")
    assert page.evaluate("window.__idx.host.childElementCount") == 0
    assert page.evaluate("window.__idx.host.classList.contains('pc')") is False
    assert not page.evaluate("[...document.head.querySelectorAll('link')].some(l => new URL(l.href).pathname.endsWith('/ui/panel.css'))")


# ------------------------------------------------------------------ navigation
def test_every_nav_button_opens_its_panel(pc):
    page = pc.open()
    for label, view, title in VIEWS:
        nav(page, label)
        heading(page, title)
        wait_loaded(page)
        cur = page.locator("nav.pc-nav button[aria-current='page']")
        expect(cur).to_have_count(1)
        expect(cur).to_contain_text(label)
        expect(page.locator("main h2")).to_be_focused()
        pc.shot(f"{VIEWS.index((label, view, title)) + 1:02d}-{view}")
    assert page.evaluate("window.__pcViews") == ["overview"] + [v for _, v, _ in VIEWS]
    expect(page.locator(".pc-nav-foot")).to_have_text("Settings come from local app files. External source links open separately.")


def test_each_view_opens_directly_and_dark_theme_follows_the_host(pc):
    for _, view, title in VIEWS:
        page = pc.open(view)
        heading(page, title)
        wait_loaded(page)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    expect(page.locator("#root")).to_have_attribute("data-theme", "dark")
    page.evaluate("delete document.documentElement.dataset.theme; document.documentElement.dataset.colorTheme = 'light'")
    expect(page.locator("#root")).to_have_attribute("data-theme", "light")
    page.evaluate("delete document.documentElement.dataset.colorTheme; document.documentElement.className = 'dark'")
    expect(page.locator("#root")).to_have_attribute("data-theme", "dark")
    pc.shot("11-dark-status")


def test_network_block_is_real(pc):
    """Positive control: a request off the machine is aborted and counted."""
    page = pc.open()
    wait_loaded(page)
    out = page.evaluate("fetch('https://example.org/x').then(() => 'reached', e => 'blocked')")
    assert out == "blocked"
    assert pc.external == ["https://example.org/x"]
    pc.external.clear()


def test_a_load_error_shows_retry_and_retry_recovers(pc):
    page = pc.open()
    wait_loaded(page)
    state = {"n": 0}

    def fail_once(route):
        state["n"] += 1
        if state["n"] == 1:
            return route.fulfill(status=500, content_type="application/json", body=json.dumps({"error": "disk on fire", "code": "x"}))
        return route.continue_()

    page.route("**/api/apps/personal-crew/briefing/health", fail_once)
    nav(page, "Source health")
    err = page.locator("main .pc-error")
    expect(err).to_contain_text("Could not load source health.")
    expect(err).to_contain_text("disk on fire")
    err.get_by_role("button", name="Retry").click()
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("Warnings from the last brief")


def test_delayed_overview_does_not_render_after_navigation(pc):
    import threading

    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    def delayed(_original):
        started.set()
        try:
            if not release.wait(5):
                raise RuntimeError("delayed overview fixture was not released")
            return {"app": {"version": "STALE-OVERVIEW"}, "pending_edits": 0,
                    "warnings": [], "last_brief": None, "briefs": [], "skills": [], "paths": []}
        finally:
            finished.set()

    pc.server.overview_stub = delayed
    page = pc.open("overview")
    assert started.wait(5), "overview request did not reach the delayed fixture"
    nav(page, "Research")
    heading(page, "Personal Crew Radar · Research")
    wait_loaded(page)
    release.set()
    assert finished.wait(5), "overview fixture did not complete"
    page.wait_for_timeout(100)
    expect(page.locator("main .pc-overview")).to_have_count(0)
    expect(page.locator("nav .pc-nav-ver")).not_to_contain_text("STALE-OVERVIEW")



# ------------------------------------------------------------------ overview
def test_overview_cards_warnings_skills_and_open(pc):
    page = pc.open()
    wait_loaded(page)
    main = page.locator("main")
    preview = main.locator("section.pc-brief-preview")
    expect(preview).to_contain_text("Your day, without the noise")
    expect(preview).to_contain_text("Morning brief")
    expect(preview).to_contain_text("Kernel patch")
    expect(preview).to_contain_text("Primary source")
    expect(preview).to_contain_text("3 saved editions")
    expect(preview).to_contain_text("Tabs and full story reading are in Daily brief.")
    preview.get_by_role("button", name="Open daily brief").click()
    heading(page, "Daily brief")
    wait_loaded(page)
    main = page.locator("main")
    brief = main.locator("section.pc-brief")
    tabs = brief.get_by_role("tab")
    expect(tabs).to_have_count(5)
    expect(brief.locator("#pc-brief-panel-overview .pc-story")).to_have_count(1)
    expect(brief.locator("#pc-brief-panel-news .pc-story")).to_have_count(9)
    brief.get_by_role("tab", name=re.compile("^News")).click()
    expect(brief.locator("#pc-brief-panel-news")).to_be_visible()
    all_stories = brief.get_by_role("button", name=re.compile("^All stories"))
    security = brief.get_by_role("button", name=re.compile("^Security"))
    expect(all_stories).to_have_attribute("aria-pressed", "true")
    security.click()
    expect(security).to_be_focused()
    expect(security).to_have_attribute("aria-pressed", "true")
    expect(brief.locator("#pc-brief-panel-news .pc-story")).to_have_count(1)
    all_stories = brief.get_by_role("button", name=re.compile("^All stories"))
    all_stories.click()
    expect(all_stories).to_be_focused()
    expect(brief.locator("#pc-brief-panel-news .pc-story")).to_have_count(9)
    nav(page, "Overview")
    wait_loaded(page)
    main = page.locator("main")
    readiness = main.locator("section.pc-readiness")
    expect(readiness).to_contain_text("checks passed")
    readiness.get_by_text("Show every check").click()
    expect(readiness).to_contain_text("Keychain entries")
    expect(readiness).to_contain_text("See each skill's setup section.")
    expect(main.locator("section.pc-skills-summary")).to_contain_text("skills installed")
    main.get_by_role("button", name="Manage sources", exact=True).click()
    heading(page, "Briefing sources")
    nav(page, "Overview")
    wait_loaded(page)
    main = page.locator("main")
    main.get_by_role("button", name="Browse skills").click()
    heading(page, "Skills")
    wait_loaded(page)
    tree = page.locator(".pc-tree")
    btn = tree.get_by_role("button", name=re.compile(r"^[▸▾] briefing\s*\d+$"))
    if btn.get_attribute("aria-expanded") == "false":
        btn.click()
    tree.locator('button[title$="/briefing/SKILL.md"]').click()
    wait_loaded(page)
    expect(page.locator(".pc-file-head h3")).to_have_text("skills/briefing/SKILL.md")
    expect(main.get_by_role("button", name="Open Your edits")).to_have_count(0)   # nothing pending yet


def test_daily_brief_history_and_narrow_layout(pc):
    page = pc.open()
    nav(page, "Daily brief")
    wait_loaded(page)
    brief = page.locator("section.pc-brief")
    picker = brief.get_by_label("Stored briefs")
    expect(picker.locator("option")).to_have_count(3)
    picker.select_option("data/briefs/2026-10-02-morning.json")
    wait_loaded(page)
    expect(brief).to_contain_text("No featured story")
    expect(brief).to_contain_text("1 source note")
    expect(brief).to_contain_text("FRESHNESS UNKNOWN")
    expect(brief).not_to_contain_text("STALE ·")
    page.set_viewport_size({"width": 760, "height": 1000})
    expect(page.locator(".pc-frame")).to_have_css("display", "grid")
    assert " " not in page.locator(".pc-frame").evaluate("el => getComputedStyle(el).gridTemplateColumns")
    expect(page.locator(".pc-nav")).to_have_css("position", "relative")
    expect(brief).to_be_visible()


@pytest.mark.parametrize("device,width,height,side_by_side", [
    ("mac-wide", 2048, 1154, True),
    ("ipad-9th", 810, 1080, False),
    ("iphone-17e", 390, 844, False),
])
def test_responsive_shell_across_device_widths(pc, device, width, height, side_by_side):
    page = pc.open()
    wait_loaded(page)
    nav(page, "Daily brief")
    wait_loaded(page)
    page.set_viewport_size({"width": width, "height": height})
    page.wait_for_timeout(200)

    layout = page.evaluate("""() => {
      const frame = document.querySelector('.pc-frame').getBoundingClientRect();
      const nav = document.querySelector('.pc-nav').getBoundingClientRect();
      const main = document.querySelector('.pc-main').getBoundingClientRect();
      return {
        viewport: innerWidth,
        scrollWidth: document.documentElement.scrollWidth,
        frame: {left: frame.left, right: frame.right, width: frame.width},
        nav: {left: nav.left, right: nav.right, top: nav.top, bottom: nav.bottom},
        main: {left: main.left, right: main.right, top: main.top, width: main.width},
        navPosition: getComputedStyle(document.querySelector('.pc-nav')).position,
      };
    }""")
    assert layout["scrollWidth"] <= layout["viewport"], (device, layout)
    assert layout["frame"]["left"] >= 0 and layout["frame"]["right"] <= width + 1
    assert layout["main"]["left"] >= 0 and layout["main"]["right"] <= width + 1
    if side_by_side:
        assert layout["nav"]["right"] <= layout["main"]["left"] + 1
        assert layout["frame"]["width"] <= 1840
        assert layout["navPosition"] == "sticky"
    else:
        assert layout["nav"]["bottom"] <= layout["main"]["top"] + 1
        assert layout["navPosition"] == "relative"
    if device == "ipad-9th":
        assert page.evaluate("getComputedStyle(document.querySelector('.pc-nav')).flexWrap") == "wrap"
        assert page.evaluate("document.querySelector('.pc-nav').scrollWidth <= document.querySelector('.pc-nav').clientWidth")
    if device == "iphone-17e":
        assert page.evaluate("getComputedStyle(document.querySelector('.pc-brief-tab-count')).display") == "none"
        assert page.evaluate("document.querySelector('.pc-brief-tabs').scrollWidth <= document.querySelector('.pc-brief-tabs').clientWidth")
        assert page.evaluate("document.querySelector('.pc-brief-picker select').getBoundingClientRect().width >= document.querySelector('section.pc-brief').getBoundingClientRect().width - 40")

    brief = page.locator("section.pc-brief")
    for tab_id in ("overview", "news", "weather", "changes", "evidence"):
        brief.locator("#pc-brief-tab-" + tab_id).click()
        expect(brief.locator("#pc-brief-panel-" + tab_id)).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    pc.shot(f"responsive-{device}-evidence")


def test_brief_tabs_keyboard_and_in_app_article_reader(pc):
    page = pc.open()
    nav(page, "Daily brief")
    wait_loaded(page)
    brief = page.locator("section.pc-brief")
    tabs = brief.get_by_role("tab")
    overview = brief.get_by_role("tab", name=re.compile("^Overview"))
    overview.focus()
    page.keyboard.press("End")
    evidence = brief.get_by_role("tab", name=re.compile("^Evidence"))
    expect(evidence).to_be_focused()
    expect(evidence).to_have_attribute("aria-selected", "true")
    expect(brief.locator("#pc-brief-panel-evidence")).to_be_visible()
    expect(brief.locator("#pc-brief-panel-news")).to_be_hidden()
    page.keyboard.press("Home")
    expect(overview).to_be_focused()
    expect(overview).to_have_attribute("aria-selected", "true")

    mode = {"error": False}

    def article(route):
        # This fake fulfils the request before it reaches PanelServer, so record
        # the browser's route usage here rather than letting the final coverage
        # check mistake an intentionally intercepted endpoint for an untested one.
        ROUTE_HITS.add(("GET", "/briefing/article"))
        if mode["error"]:
            route.fulfill(status=502, content_type="application/json", body=json.dumps({
                "error": "The publisher refused this reader.", "code": "reader_unavailable",
            }))
            return
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "available": True, "source_url": "https://example.com/kernel-final",
            "title": "Kernel patch: full report", "byline": "Ada Example",
            "published_at": "2026-10-29T08:00:00Z", "fetched_at": "2026-10-29T09:00:00Z",
            "blocks": [
                {"type": "paragraph", "text": "A complete article paragraph from the public source."},
                {"type": "heading", "text": "A heading with <literal> brackets"},
            ],
            "chars": 83, "bytes": 2048,
        }))

    page.route("**/api/apps/personal-crew/briefing/article?*", article)
    featured = brief.locator("#pc-brief-panel-overview .pc-story-featured")
    read = featured.get_by_role("button", name="Read in app")
    read.click()
    dlg = page.locator("dialog.pc-story-reader-dialog")
    expect(dlg).to_contain_text("Saved in this brief")
    expect(dlg).to_contain_text("A concise summary remains readable")
    expect(dlg).to_contain_text("A complete article paragraph from the public source.")
    expect(dlg).to_contain_text("A heading with <literal> brackets")
    expect(dlg.locator("b, script")).to_have_count(0)
    expect(dlg.get_by_role("link", name=re.compile("Open original source"))).to_have_attribute(
        "href", "https://example.com/kernel-final")
    dlg.get_by_role("button", name="Close story reader").click()
    expect(dlg).to_have_count(0)
    expect(read).to_be_focused()

    brief.get_by_role("tab", name=re.compile("^News")).click()
    second = brief.locator("#pc-brief-panel-news .pc-story").filter(has_text="vLLM 0.9.4").first
    mode["error"] = True
    second.get_by_role("button", name="Read in app").click()
    dlg = page.locator("dialog.pc-story-reader-dialog")
    expect(dlg).to_contain_text("The release changes the default KV-cache block size")
    expect(dlg).to_contain_text("EXTRACTION UNAVAILABLE")
    expect(dlg).to_contain_text("The publisher refused this reader.")
    expect(dlg.get_by_role("link", name=re.compile("Open original source"))).to_have_count(1)
    page.keyboard.press("Escape")
    expect(dlg).to_have_count(0)
    expect(second.get_by_role("button", name="Read in app")).to_be_focused()


def test_brief_view_runs_and_reports_the_local_runner(pc):
    page = pc.open()
    nav(page, "Daily brief")
    wait_loaded(page)
    brief = page.locator("section.pc-brief")
    brief.get_by_role("button", name="Run brief", exact=True).click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg).to_contain_text("does not send mail, post to social media, book, pay")
    expect(dlg.locator("#pc-run-slot")).to_be_visible()
    dlg.get_by_role("button", name="Run brief", exact=True).click()
    toast(page, "brief started")
    status = brief.locator(".pc-brief-run-state")
    expect(status).to_contain_text("runtime is not ready", timeout=15_000)
    expect(status).to_contain_text("Technical output")
    expect(status).not_to_contain_text("null")
    expect(brief.get_by_role("button", name="Run brief", exact=True)).to_be_enabled()
    assert (pc.root / "data/briefing/brief-run.json").is_file()
    assert (pc.root / "data/briefing/brief-run.log").is_file()


# ------------------------------------------------------------------ channels
CH = "data/briefing/youtube-channels.json"


def test_channels_add_refuse_duplicate_switch_remove(pc):
    page = pc.open("sources")
    wait_loaded(page)
    form = page.locator("form.pc-card")
    expect(form).to_contain_text("(first opened: seeded from the registry)")
    seeded = json.loads(read(pc.root, CH))["channels"]
    rows = form.locator("tbody tr")
    expect(rows).to_have_count(len(seeded))
    box = page.locator("#pc-ch-input")
    for bad, msg in (("https://www.youtube.com/watch?v=abc", "video, playlist or page link"),
                     ("@ab", "A handle is @ followed by"), ("https://notyoutube.com/@abc", "Only youtube.com")):
        box.fill(bad)
        form.get_by_role("button", name="Add channel").click()
        expect(page.locator("#pc-ch-err")).to_contain_text(msg)
        expect(box).to_have_attribute("aria-invalid", "true")
    box.fill("youtube.com/@robotstv_g6")
    expect(page.locator("#pc-ch-err")).to_have_text("")
    page.locator("#pc-ch-name").fill("Robots G6")
    form.get_by_role("button", name="Add channel").click()
    toast(page, "Added Robots G6")
    expect(rows).to_have_count(len(seeded) + 1)
    expect(page.locator("#pc-ch-input")).to_be_focused()
    doc = json.loads(read(pc.root, CH))
    new = [c for c in doc["channels"] if c.get("handle") == "@robotstv_g6"]
    assert new and new[0]["name"] == "Robots G6" and new[0]["enabled"] is True and new[0]["source"] == "luis"
    page.locator("#pc-ch-input").fill("@ROBOTSTV_G6")
    form.get_by_role("button", name="Add channel").click()
    expect(page.locator("#pc-ch-err")).to_contain_text("already in your list")
    sw = page.get_by_role("switch", name="Disable Robots G6")
    sw.click()
    toast(page, "Disabled Robots G6")
    expect(page.get_by_role("switch", name="Enable Robots G6")).to_have_attribute("aria-checked", "false")
    assert [c for c in json.loads(read(pc.root, CH))["channels"] if c.get("handle") == "@robotstv_g6"][0]["enabled"] is False
    page.get_by_role("button", name="Remove Robots G6").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg).to_contain_text("The brief stops reading @robotstv_g6")
    dlg.get_by_role("button", name="Cancel").click()
    expect(dlg).to_have_count(0)
    expect(page.get_by_role("button", name="Remove Robots G6")).to_be_focused()
    page.get_by_role("button", name="Remove Robots G6").click()
    page.keyboard.press("Escape")
    expect(page.locator("dialog.pc-dialog")).to_have_count(0)
    assert "@robotstv_g6" in read(pc.root, CH)
    page.get_by_role("button", name="Remove Robots G6").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Remove").click()
    toast(page, "Removed Robots G6")
    expect(rows).to_have_count(len(seeded))
    assert "@robotstv_g6" not in read(pc.root, CH)


# ------------------------------------------------------------------ sources
OV = "data/briefing/source-overrides.json"


def _first_switchable(pc, status):
    import yaml
    reg = yaml.safe_load(read(pc.root, "skills/briefing/config/source-registry.yaml"))
    from backend.sources import Sources
    locked = Sources.locked
    return next(s for s in reg["sources"] if s.get("status") == status and s.get("category") != "youtube" and locked(s) is None)


def test_registry_switch_off_and_back_drops_the_override(pc):
    src = _first_switchable(pc, "enabled")
    page = pc.open("sources")
    wait_loaded(page)
    off = f'button[aria-label="Switch off {src["name"]}"]'
    cat = page.locator("details.pc-cat", has=page.locator(off))   # a closed <details> hides its rows from get_by_role
    cat.locator("summary").click()
    page.get_by_role("switch", name="Switch off " + src["name"], exact=True).click()
    toast(page, "Switched off " + re.escape(src["name"]))
    expect(page.get_by_role("switch", name="Switch on " + src["name"], exact=True)).to_be_focused()
    assert json.loads(read(pc.root, OV))["toggles"] == {src["id"]: False}
    expect(page.locator("main")).to_contain_text("1 switched by you")
    page.get_by_role("switch", name="Switch on " + src["name"], exact=True).click()
    toast(page, "Switched on")
    assert json.loads(read(pc.root, OV))["toggles"] == {}
    import yaml
    from backend.sources import Sources
    wait_loaded(page)
    reg = yaml.safe_load(read(pc.root, "skills/briefing/config/source-registry.yaml"))
    want = sorted({"unavailable": "Unavailable", "no_fetcher": "Read by hand"}[Sources.locked(s)]
                  for s in reg["sources"] if s.get("category") != "youtube" and Sources.locked(s))
    got = sorted(page.evaluate("[...document.querySelectorAll('main details .pc-lock')].map(e => e.textContent)"))
    assert got == want and got, got


def test_add_a_source_dialog_refuses_then_adds_switches_and_removes(pc):
    page = pc.open("sources")
    wait_loaded(page)
    page.get_by_role("button", name="Add a source…").click()
    dlg = page.locator("dialog.pc-dialog")
    url, err = dlg.locator("#pc-src-url"), dlg.locator("#pc-src-err")
    for bad, msg in (("http://plain.example.org/feed", "Only https://"), ("https://www.youtube.com/@x", "YouTube channels go"),
                     ("https://10.0.0.1/feed", "public web address"), ("https://u:p@feed.example.org/x", "without a user name")):
        url.fill(bad)
        dlg.get_by_role("button", name="Add source").click()
        expect(err).to_contain_text(msg)
    url.fill("https://github.com/astral-sh/ruff-g6")
    expect(dlg.locator("#pc-src-cat")).to_be_disabled()
    expect(dlg.locator("#pc-src-hint")).to_contain_text("GitHub releases are always filed under")
    url.fill("https://robots.example.org/feed.xml")
    expect(dlg.locator("#pc-src-cat")).to_be_enabled()
    expect(dlg.locator("#pc-src-hint")).to_contain_text("Read as: RSS")
    dlg.get_by_role("button", name="Add source").click()
    expect(err).to_have_text("Choose a category.")
    dlg.locator("#pc-src-cat").select_option(index=1)
    dlg.locator("#pc-src-name").fill("Robot Feed G6")
    dlg.get_by_role("button", name="Add source").click()
    toast(page, "Added Robot Feed G6")
    expect(page.locator("dialog.pc-dialog")).to_have_count(0)
    added = json.loads(read(pc.root, OV))["added"]
    assert [(a["name"], a["kind"], a["enabled"]) for a in added] == [("Robot Feed G6", "rss", True)]
    page.get_by_role("switch", name="Switch off Robot Feed G6").click()
    toast(page, "Switched off Robot Feed G6")
    assert json.loads(read(pc.root, OV))["added"][0]["enabled"] is False
    page.get_by_role("button", name="Add a source…").click()
    page.locator("#pc-src-url").fill("https://robots.example.org/feed.xml/")
    page.locator("dialog.pc-dialog").get_by_role("button", name="Add source").click()
    expect(page.locator("#pc-src-err")).to_contain_text("You already added that address")
    page.locator("dialog.pc-dialog").get_by_role("button", name="Cancel").click()
    page.get_by_role("button", name="Remove Robot Feed G6").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Remove").click()
    toast(page, "Removed Robot Feed G6")
    assert json.loads(read(pc.root, OV))["added"] == []


# ------------------------------------------------------------------ topics
INT = "skills/briefing/config/interests.yaml"


def test_topics_chips_add_remove_review_save_and_refusal(pc):
    import yaml
    before = yaml.safe_load(read(pc.root, INT))
    page = pc.open("topics")
    wait_loaded(page)
    expect(page.locator(".pc-topic")).to_have_count(len(before["topics"]))
    muted = page.get_by_label("Add to Muted terms")
    muted.fill("g6term")
    muted.press("Enter")
    expect(page.get_by_role("button", name="Remove g6term")).to_be_visible()
    muted.fill("G6TERM")
    muted.press("Enter")
    expect(page.locator(".pc-card", has=muted).locator(".pc-err")).to_contain_text("is already there")
    muted.fill("")
    muted.fill("g6other")
    muted.press("Enter")
    muted.press("Backspace")                      # an empty box: Backspace drops the last chip
    expect(page.get_by_role("button", name="Remove g6other")).to_have_count(0)
    page.get_by_role("button", name="Add topic").click()
    n = len(before["topics"])
    page.locator(f"#pc-tn-{n}").fill("g6_robots")
    page.locator(f"#pc-tw-{n}").fill("0.4")
    kw = page.locator(".pc-topic").nth(n).get_by_role("textbox", name=re.compile("^Add to Keywords"))
    kw.fill("humanoid")
    kw.press("Enter")
    page.get_by_role("button", name="Review changes").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Review topic changes")
    expect(dlg.locator(".pc-checks")).to_contain_text("PASS")
    expect(dlg.locator(".pc-diff")).to_contain_text("g6_robots")
    expect(dlg.locator(".pc-diff")).to_contain_text("g6term")
    pc.shot("12-topics-review")
    dlg.get_by_role("button", name="Save").click()
    toast(page, "Saved. A backup is in Your edits.")
    after = yaml.safe_load(read(pc.root, INT))
    assert {"name": "g6_robots", "weight": 0.4, "keywords": ["humanoid"]} in after["topics"]
    assert after["muted_terms"] == before["muted_terms"] + ["g6term"]
    assert {k: v for k, v in after.items() if k not in ("topics", "muted_terms")} == \
        {k: v for k, v in before.items() if k not in ("topics", "muted_terms")}
    wait_loaded(page)
    page.get_by_role("button", name="Add topic").click()
    page.locator(f"#pc-tn-{n + 1}").fill("Bad Name")
    page.get_by_role("button", name="Review changes").click()
    toast(page, "the name must be 2–40 lowercase letters")
    expect(page.locator("dialog.pc-dialog")).to_have_count(0)
    page.get_by_role("button", name="Discard changes").click()
    wait_loaded(page)
    expect(page.locator(".pc-topic")).to_have_count(n + 1)
    page.get_by_role("button", name="Remove topic g6_robots").click()
    page.get_by_role("button", name="Review changes").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Save").click()
    toast(page, "Saved")
    assert "g6_robots" not in read(pc.root, INT)


# ------------------------------------------------------------------ discover
def test_discover_states_accept_a_feed_and_a_channel_and_a_candidate(pc):
    import yaml
    from backend.sources import Sources
    page = pc.open("discover")
    wait_loaded(page)
    card = page.locator("main .pc-card", has=page.locator("h3", has_text="robot learning"))
    expect(card).to_contain_text("5 found")
    row = lambda name: card.locator("tbody tr", has=page.get_by_role("link", name=name, exact=True))  # noqa: E731
    expect(row("Robot Feed")).to_contain_text("Proposed")
    expect(row("Robot Lab News")).to_contain_text("Web page")
    expect(row("Robot API")).to_contain_text("No feed")
    expect(row("Old Robots")).to_contain_text("Excluded")
    expect(row("Robot API").get_by_role("button")).to_have_count(0)
    expect(row("Old Robots").get_by_role("button")).to_have_count(0)
    row("Robot Feed").get_by_role("button", name="Add…").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Add this source?")
    expect(dlg.locator("#pc-src-url")).to_have_value("https://robots.example.org/feed.xml")
    expect(dlg.locator("#pc-src-url")).to_have_attribute("readonly", "")
    expect(dlg.locator("#pc-src-kind")).to_be_disabled()
    expect(dlg).to_contain_text("From “robot learning”, scored 8/10.")
    dlg.get_by_role("button", name="Add source").click()
    expect(dlg.locator("#pc-src-err")).to_have_text("Choose a category.")
    dlg.locator("#pc-src-cat").select_option(index=1)
    dlg.get_by_role("button", name="Add source").click()
    toast(page, "Added Robot Feed")
    expect(row("Robot Feed")).to_contain_text("Added")
    row("Robots TV").get_by_role("button", name="Add…").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Add Robots TV to your YouTube channels?")
    dlg.get_by_role("button", name="Add channel").click()
    toast(page, "Added Robots TV to your channels")
    assert "@robotstv" in read(pc.root, CH)
    expect(row("Robots TV")).to_contain_text("Added")
    reg = yaml.safe_load(read(pc.root, "skills/briefing/config/source-registry.yaml"))
    cand = next(s for s in reg["sources"] if s.get("status") == "candidate" and Sources.locked(s) is None)
    page.get_by_role("switch", name="Switch on " + cand["name"], exact=True).click()
    toast(page, "Switched on")
    assert json.loads(read(pc.root, OV))["toggles"] == {cand["id"]: True}
    added = json.loads(read(pc.root, OV))["added"]
    assert [a["url"] for a in added] == ["https://robots.example.org/feed.xml"]


def test_discover_copy_sends_luis_to_an_agent_that_can_search(pc):
    """Discover needs web search. The conductor has none and may not go online, so the page must
    not tell Luis to ask the conductor for proposals (finding G6-F1)."""
    page = pc.open("discover")
    wait_loaded(page)
    text = page.locator("main").inner_text()
    assert "conductor" not in text.lower(), text
    assert "personal-assistant" in text
    assert "find good sources on" in text
    expect(page.locator("main")).to_contain_text("can still add it to the registry")


# ------------------------------------------------------------------ health
def test_source_health_lists_latest_warnings_failing_and_unavailable(pc):
    import yaml
    page = pc.open("health")
    wait_loaded(page)
    tables = page.locator("main table")
    expect(tables.nth(0)).to_contain_text("source_failed: rss:example (timeout)")
    expect(tables.nth(0)).to_contain_text("data/briefs/2026-10-04-morning.json")
    expect(tables.nth(0)).not_to_contain_text("older warning")
    expect(tables.nth(1).locator("tbody tr")).to_have_count(1)
    expect(tables.nth(1)).to_contain_text("HTTP 503")
    reg = yaml.safe_load(read(pc.root, "skills/briefing/config/source-registry.yaml"))
    unavailable = [s for s in reg["sources"] if s.get("status") == "unavailable"]
    if unavailable:
        expect(tables.nth(2).locator("tbody tr")).to_have_count(len(unavailable))
    else:
        expect(page.locator("main")).to_contain_text("Nothing is marked unavailable.")


# ------------------------------------------------------------------ skills
OWN = "skills/date-planner/references/budget.md"


def _open_file(page, skill, rel_in_skill):
    tree = page.locator(".pc-tree")
    btn = tree.get_by_role("button", name=re.compile("^[▸▾] " + re.escape(skill) + r"\s*\d+$"))
    if btn.get_attribute("aria-expanded") == "false":
        btn.click()
    tree.locator(f'button[title$="/{skill}/{rel_in_skill}"]').click()
    wait_loaded(page)


def test_skills_tree_groups_read_only_reasons_and_collapse(pc):
    page = pc.open("skills")
    wait_loaded(page)
    tree = page.locator(".pc-tree")
    for group in ("Your skills", "Vendor skills · read-only", "Public skills · read-only", "Shared setup skills · read-only"):
        expect(tree.locator(".pc-dir", has_text=group)).to_have_count(1)
    _open_file(page, "ego-browser", "SKILL.md")
    expect(page.locator(".pc-file-head h3")).to_have_text("vendor-skills/ego-browser/SKILL.md")
    expect(page.locator(".pc-lock")).to_contain_text("Vendor skill: an upstream refresh would overwrite your edit.")
    expect(page.locator(".pc-file-head").get_by_role("button", name="Edit", exact=True)).to_have_count(0)
    _open_file(page, "i-have-adhd", "SKILL.md")
    expect(page.locator(".pc-lock")).to_contain_text("Public skill from GitHub")
    _open_file(page, "session-folders", "SKILL.md")
    expect(page.locator(".pc-lock")).to_contain_text("Shared app-kit skill")
    _open_file(page, "date-planner", "scripts/plan.py")
    expect(page.locator(".pc-lock")).to_contain_text("Code file: change code in a reviewed change")
    expect(page.locator("main pre.pc-pre")).to_contain_text("import")
    exp = tree.get_by_role("button", name=re.compile(r"^▾ date-planner\s*\d+$"))
    exp.click()
    expect(tree.get_by_role("button", name=re.compile(r"^▸ date-planner\s*\d+$"))).to_have_attribute("aria-expanded", "false")
    pc.shot("13-skills-readonly")


def test_skill_edit_leave_guard_review_save_and_refused_front_matter(pc):
    page = pc.open("skills")
    wait_loaded(page)
    _open_file(page, "date-planner", "references/budget.md")
    expect(page.locator(".pc-md")).to_be_visible()
    page.get_by_role("button", name="Edit", exact=True).click()
    ta = page.get_by_role("textbox", name="Edit " + OWN)
    ta.fill(ta.input_value() + "\nG6 note.\n")
    _open_file_btn = page.locator(".pc-tree button", has=page.locator("span.pc-mono", has_text=re.compile("^SKILL.md$"))).first
    _open_file_btn.click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Leave without saving?")
    dlg.get_by_role("button", name="Keep editing").click()
    expect(ta).to_be_visible()
    page.get_by_role("button", name="Review changes").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator(".pc-diff")).to_contain_text("+G6 note.")
    expect(dlg).to_contain_text("A backup is kept in Your edits.")
    dlg.get_by_role("button", name="Save").click()
    toast(page, "Saved. A backup is in Your edits.")
    assert read(pc.root, OWN).endswith("\nG6 note.\n")
    expect(page.locator(".pc-file-head .pc-meta")).to_contain_text("edited")
    _open_file(page, "date-planner", "SKILL.md")
    page.get_by_role("button", name="Edit", exact=True).click()
    ta = page.get_by_role("textbox", name="Edit skills/date-planner/SKILL.md")
    ta.fill(re.sub(r"(?m)^name: .*$", "name: renamed", ta.input_value(), count=1))
    page.get_by_role("button", name="Review changes").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator(".pc-error")).to_contain_text("The front matter name must stay 'date-planner'.")
    expect(dlg.get_by_role("button", name="Save")).to_be_disabled()
    dlg.get_by_role("button", name="Cancel").click()
    page.locator(".pc-file-head ~ div").get_by_role("button", name="Cancel").click()
    expect(page.locator("dialog.pc-dialog h3")).to_have_text("Leave without saving?")
    page.locator("dialog.pc-dialog").get_by_role("button", name="Leave").click()
    expect(page.get_by_role("button", name="Edit", exact=True)).to_be_focused()
    assert "name: date-planner" in read(pc.root, "skills/date-planner/SKILL.md")


# ------------------------------------------------------------------ parameters
def test_parameters_forms_review_save_and_links(pc):
    import yaml
    before = yaml.safe_load(read(pc.root, INT))
    page = pc.open("params")
    wait_loaded(page)
    yt = page.locator("section.pc-card", has=page.locator("h3", has_text="YouTube in the brief"))
    yt.get_by_label("Videos per brief").fill("12")
    expect(yt).not_to_contain_text("Read transcripts")
    expect(yt).not_to_contain_text("Transcript languages")
    yt.get_by_role("button", name="Review changes").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Review: YouTube in the brief")
    expect(dlg.locator(".pc-diff")).to_contain_text("12")
    dlg.get_by_role("button", name="Save").click()
    toast(page, "Saved")
    after = yaml.safe_load(read(pc.root, INT))
    y0, y1 = before["feeds"]["youtube"], after["feeds"]["youtube"]
    assert y1["max_items"] == 12 and y1["transcripts"] is False
    assert {k: v for k, v in y1.items() if k != "max_items"} == {k: v for k, v in y0.items() if k != "max_items"}
    wait_loaded(page)
    rank = page.locator("section.pc-card", has=page.locator("h3", has_text="Ranking and duplicates"))
    rank.get_by_label("Stories per brief").fill("99")
    expect(rank.locator(".pc-err").first).to_contain_text("Enter a whole number from 5 to 50.")
    rank.get_by_role("button", name="Review changes").click()
    toast(page, "Stories per brief: must be from 5 to 50.")
    expect(rank).to_contain_text("Already-shown window")
    rank.get_by_role("button", name="Discard changes").click()
    wait_loaded(page)
    page.get_by_role("button", name="Edit in Briefing › Topics").click()
    heading(page, "Topics")
    nav(page, "Parameters")
    wait_loaded(page)
    page.get_by_role("button", name="Open Briefing › Sources").click()
    heading(page, "Briefing sources")


def test_voice_profile_create_from_template_then_edit(pc):
    page = pc.open("params")
    wait_loaded(page)
    card = page.locator("section.pc-card", has=page.locator("h3", has_text="LinkedIn voice profile"))
    expect(card).to_contain_text("Not created yet.")
    card.get_by_role("button", name="Create from template").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Create data/linkedin/voice-profile.md")
    dlg.get_by_role("button", name="Save").click()
    toast(page, "Saved")
    tpl = read(pc.root, "vendor-skills/ego-browser/references/linkedin/templates/voice-profile.md")
    assert read(pc.root, "data/linkedin/voice-profile.md") == tpl
    wait_loaded(page)
    card = page.locator("section.pc-card", has=page.locator("h3", has_text="LinkedIn voice profile"))
    ta = card.get_by_role("textbox", name="LinkedIn voice profile")
    ta.fill(ta.input_value() + "\n- G6: plain words.\n")
    card.get_by_role("button", name="Review changes").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Save").click()
    toast(page, "Saved")
    assert read(pc.root, "data/linkedin/voice-profile.md").endswith("- G6: plain words.\n")


def test_posting_safety_is_read_only_everywhere(pc):
    page = pc.open("params")
    wait_loaded(page)
    safety = page.locator("section.pc-card", has=page.locator("#pc-safety-h"))
    expect(safety).to_contain_text("Read-only: changed only in the terminal or in a reviewed change")
    expect(safety).to_contain_text("autopost.py on")
    expect(safety.locator("button, input, select, textarea")).to_have_count(0)
    expect(safety).to_contain_text("OFF")
    expect(safety.locator("tbody tr").first).to_be_visible()
    pc.shot("14-params-safety")
    page = pc.open("linkedin")
    wait_loaded(page)
    main = page.locator("main")
    expect(main.locator("button, input, select, textarea, form")).to_have_count(0)
    expect(main).to_contain_text("Nothing is posted from here")
    expect(main.get_by_role("group", name="Posting switch (read-only)")).to_contain_text("OFF")
    expect(main).to_contain_text("1 / 1")          # one linkedin.post in 24 h; the comment and the naive time are not counted
    expect(main.locator(".pc-preview")).to_contain_text("A draft about **robots**.")
    expect(main.locator("tbody tr")).to_have_count(3)
    expect(main).not_to_contain_text("yes post it")   # the approval quote is never shown
    pc.shot("15-linkedin")
    r = page.request.post(pc.server.origin + "/api/apps/personal-crew/linkedin", data="{}", headers={"Content-Type": "application/json"})
    assert r.status == 405, r.status


def test_mail_and_browser_status_reads_disk_only(pc):
    page = pc.open("status")
    wait_loaded(page)
    mail = page.locator("main .pc-card", has=page.locator("h4", has_text="Mail triage"))
    expect(mail).to_contain_text("ON FILE")
    expect(mail).to_contain_text("skills/google-workspace/state/inbox-triage-2026-10-02.json")
    ego = page.locator("main .pc-card", has=page.locator("h4", has_text="Browser (Ego Lite)"))
    import sys
    expect(ego).to_contain_text("NOT CHECKED" if sys.platform != "darwin" else re.compile("FOUND|NOT FOUND"))
    expect(ego).to_contain_text("The panel never opens or drives it.")
    expect(page.locator("main button")).to_have_count(0)


def test_uncertain_youtube_action_reconciles_through_panel(pc, monkeypatch):
    from backend import youtube_ego
    from backend.radar import Radar
    from backend.youtube_transactions import YouTubeTransactions

    ledger = YouTubeTransactions(Radar(pc.root))
    intent = {"action": "subscribe", "account": "@example", "target": "@channel",
              "target_label": "Example Channel", "current": "Subscribe", "proposed": "Subscribed"}
    row = ledger.prepare(intent)
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.finish(row["id"], claim["claim"])
    def age(doc):
        doc["youtube"]["execution_transactions"][0]["finished_at"] = (datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()
    ledger.radar._mutate(age)
    monkeypatch.setattr(youtube_ego, "_channel_url", lambda *args: "https://www.youtube.com/@channel/videos")
    def read(url, kind, *, root, guard_space):
        assert guard_space == space
        return {"account": "@example", "label": "Example Channel", "state": "Subscribed"}
    monkeypatch.setattr(youtube_ego, "native_observation", read)
    page = pc.open("radar-youtube")
    wait_loaded(page)
    page.get_by_role("tab", name="Review changes").click()
    page.get_by_role("button", name="Recheck in Ego Lite").click()
    expect(page.locator(".pc-toast")).to_contain_text("proposed state was verified")
    assert ledger.radar._read()["youtube"]["execution_transactions"][0]["status"] == "verified"


def test_research_refresh_runs_radar_lane_and_shows_its_progress(pc):
    page = pc.open('radar-research')
    wait_loaded(page)
    calls = []
    running = {'status': 'running', 'slot': 'Personal Crew Radar', 'mode': 'radar_research',
               'message': 'Running the reviewed Radar research lane.'}
    def start(route):
        calls.append(route.request.post_data_json)
        route.fulfill(status=200, content_type='application/json', body=json.dumps(running))
    page.route('**/briefing/run', start)
    page.route('**/briefing/run/status', lambda route: route.fulfill(
        status=200, content_type='application/json', body=json.dumps(running)))
    page.get_by_role('button', name='Refresh public research').click()
    expect(page.locator('.pc-brief-run-state')).to_contain_text('Radar research')
    assert calls == [{'slot': 'radar-research'}]


def test_research_history_opens_unique_report_with_source_excerpt_label(pc):
    now = datetime.now(timezone.utc)
    ident = 'a' * 32
    path = pc.root / f'data/briefs/{now.date().isoformat()}-personal-crew-radar-{ident}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'slot': 'Personal Crew Radar', 'run_id': ident,
        'publication': {'status': 'published'}, 'generated_at': now.isoformat(),
        'brief': {'news': [{'card_id': 'fixture', 'title': 'Fixture research story',
            'summary': 'A public source provides a specific observation.',
            'why': 'A public source provides a specific observation.',
            'why_source': 'model', 'why_kind': 'source_excerpt',
            'source_ref': 'https://example.org/research', 'verification': 'verified_curated_feed'}]}}))
    page = pc.open('radar-research')
    wait_loaded(page)
    history = page.locator('section.pc-card', has=page.get_by_role('heading', name='Radar research history'))
    history.get_by_role('button', name='Open brief').first.click()
    expect(page.locator('main')).to_contain_text('Fixture research story')
    expect(page.locator('main')).to_contain_text('Source excerpt · verify source.')


def test_research_refresh_opens_the_report_from_its_completion_receipt(pc):
    now = datetime.now(timezone.utc)
    ident = 'b' * 32
    rel = f'data/briefs/{now.date().isoformat()}-personal-crew-radar-{ident}.json'
    path = pc.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'slot': 'Personal Crew Radar', 'run_id': ident,
        'publication': {'status': 'published'}, 'generated_at': now.isoformat(),
        'brief': {'news': [{'card_id': 'selected', 'title': 'Exact refreshed Radar result',
                            'summary': 'A distinct source result for this completed run.'}]}}))
    (path.parent / f'{now.date().isoformat()}-night.json').write_text(json.dumps({
        'slot': 'night', 'generated_at': now.isoformat(),
        'brief': {'news': [{'card_id': 'other', 'title': 'Ordinary night brief'}]}}))
    page = pc.open('radar-research')
    wait_loaded(page)
    running = {'status': 'running', 'slot': 'Personal Crew Radar', 'mode': 'radar_research',
               'message': 'Running the reviewed Radar research lane.'}
    seen = []
    page.route('**/briefing/run', lambda route: route.fulfill(
        status=200, content_type='application/json', body=json.dumps(running)))
    def status(route):
        seen.append(True)
        result = running if len(seen) == 1 else {**running, 'status': 'completed', 'brief_file': rel}
        route.fulfill(status=200, content_type='application/json', body=json.dumps(result))
    page.route('**/briefing/run/status', status)
    page.get_by_role('button', name='Refresh public research').click()
    expect(page.locator('main')).to_contain_text('Ordinary night brief')
    expect(page.locator('main')).to_contain_text('Exact refreshed Radar result', timeout=10000)
    assert len(seen) >= 2


def test_timestamped_transcript_paste_is_saved_and_searchable(pc):
    from backend.radar import Radar

    page = pc.open("radar-research")
    wait_loaded(page)
    page.get_by_label("Video ID", exact=True).fill("abcdefghijk")
    page.get_by_label("Title", exact=True).fill("Pasted talk")
    page.get_by_label("Language (use und when unknown)", exact=True).fill("en")
    page.get_by_label("Your summary (optional)", exact=True).fill("A user-supplied summary.")
    page.get_by_label("Timestamped transcript or JSON segments").fill("0:00\nIntroduction\n1:23 A useful result\ncontinued here")
    page.get_by_role("button", name="Save transcript locally").click()
    from playwright.sync_api import expect
    expect(page.get_by_text("Pasted talk")).to_be_visible()
    saved = Radar(pc.root).transcript("abcdefghijk", "en")
    assert saved["segments"] == [{"start_ms": 0, "text": "Introduction"},
                                  {"start_ms": 83000, "text": "A useful result continued here"}]
    assert Radar(pc.root).transcript_search("abcdefghijk", "continued", "en")["matches"][0]["time"] == "00:01:23"


def test_timestamped_transcript_parser_rejects_missing_or_invalid_times(pc):
    page = pc.open("radar-research")
    parsed = page.evaluate("""async () => {
      const {parseTranscriptSegments: parse} = await import('/ui/panel.mjs');
      const invalid = ['No timestamp', '0:99 invalid', '1:00', '0:00 okay\\n1:00'];
      return {json: parse('[{"start_ms":0,"text":"hi"}]'),
              errors: invalid.map(value => { try { parse(value); return false; } catch (_) { return true; } })};
    }""")
    assert parsed["json"] == [{"start_ms": 0, "text": "hi"}]
    assert parsed["errors"] == [True, True, True, True]


def test_panel_imports_supplied_captions_with_exact_times(pc):
    from backend.radar import Radar
    page = pc.open("radar-research")
    wait_loaded(page)
    page.get_by_label("Video ID", exact=True).fill("abcdefghijk")
    page.get_by_label("Language (use und when unknown)", exact=True).fill("en")
    page.get_by_label("Timestamped transcript or JSON segments").fill(
        "WEBVTT\n\nNOTE supplied by owner\n\ncue-1\n00:01.250 --> 00:02.500 align:start\n<v Speaker>Hello &amp; welcome</v>\n\n00:03.000 --> 00:04.000\nSecond line")
    page.get_by_role("button", name="Save transcript locally").click()
    expect(page.get_by_text("abcdefghijk", exact=True).first).to_be_visible()
    radar = Radar(pc.root)
    assert radar.transcript_search("abcdefghijk", "hello", "en")["matches"][0]["start_ms"] == 1250
    parsed = page.evaluate("""async () => {
      const {parseTranscriptSegments: parse} = await import('/ui/panel.mjs');
      const srt = parse('1\\n00:00:01,250 --> 00:00:02,500\\nHello &amp; welcome');
      const invalid = ['WEBVTT\\n\\n00:99.000 --> 01:00.000\\nBad',
                       'WEBVTT\\n\\n00:01.000 --> 00:00.000\\nBad',
                       'WEBVTT\\n\\n00:01.000 --> 00:02.000'];
      return {srt, errors: invalid.map(value => { try { parse(value); return false; } catch (_) { return true; } })};
    }""")
    assert parsed["srt"] == [{"start_ms": 1250, "text": "Hello & welcome"}]
    assert parsed["errors"] == [True, True, True]


def test_panel_reads_visible_transcript_for_review_before_saving(pc):
    from backend.radar import Radar
    page = pc.open("radar-research")
    wait_loaded(page)
    def fake_read(route):
        body = route.request.post_data_json
        assert body["action"] == "transcript" and body["args"]["video_id"] == "abcdefghijk"
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "ok": True, "video_id": "abcdefghijk", "segments": [{"start_ms": 123000, "text": "Visible fixture"}], "complete": False, "language": None}))
    page.route("**/radar/youtube/ego", fake_read)
    page.get_by_label("Video ID", exact=True).fill("abcdefghijk")
    page.get_by_label("Language (use und when unknown)", exact=True).fill("en")
    page.get_by_role("button", name="Read visible transcript with Ego Lite").click()
    expect(page.get_by_label("Timestamped transcript or JSON segments")).to_have_value(re.compile("Visible fixture"))
    assert Radar(pc.root).transcript_index() == []
    page.get_by_label("Transcript source").select_option("authorized")
    page.get_by_label("Video ID", exact=True).fill("lmnopqrstuv")
    page.get_by_role("button", name="Save transcript locally").click()
    expect(page.locator(".pc-toast")).to_contain_text("video ID changed")
    assert Radar(pc.root).transcript_index() == []
    page.get_by_label("Video ID", exact=True).fill("abcdefghijk")
    page.get_by_role("button", name="Save transcript locally").click()
    expect(page.locator(".pc-toast")).to_contain_text("visible review-only")
    assert Radar(pc.root).transcript_index() == []
    page.get_by_label("Transcript source").select_option("youtube_visible_review")
    page.get_by_role("button", name="Save transcript locally").click()
    expect(page.get_by_text("abcdefghijk", exact=True).first).to_be_visible()
    assert Radar(pc.root).transcript_search("abcdefghijk", "fixture", "en")["matches"][0]["start_ms"] == 123000
    assert Radar(pc.root).transcript("abcdefghijk", "en")["source_coverage"] == "partial"
    assert Radar(pc.root).transcript("abcdefghijk", "en")["provenance"] == "youtube_visible_review"
    expect(page.locator("main")).to_contain_text("source coverage partial")


def test_transcript_read_does_not_overwrite_changes_made_while_waiting(pc):
    page = pc.open("radar-research")
    wait_loaded(page)
    page.evaluate("""() => {
      const original = window.fetch;
      window.fetch = (...args) => {
        if (String(args[0]).includes('/radar/youtube/ego')) {
          window.__readStarted = true;
          return new Promise(resolve => { window.__finishRead = () => resolve(new Response(JSON.stringify({
            ok: true, video_id: 'abcdefghijk', segments: [{start_ms: 1000, text: 'First video'}], complete: false
          }), {status: 200, headers: {'Content-Type': 'application/json'}})); });
        }
        return original(...args);
      };
    }""")
    page.get_by_label("Video ID", exact=True).fill("abcdefghijk")
    page.get_by_role("button", name="Read visible transcript with Ego Lite").click()
    page.wait_for_function("window.__readStarted === true")
    page.get_by_label("Video ID", exact=True).fill("lmnopqrstuv")
    page.get_by_label("Timestamped transcript or JSON segments").fill("0:00 User text")
    page.evaluate("window.__finishRead()")
    expect(page.locator(".pc-toast")).to_contain_text("Nothing was replaced")
    expect(page.get_by_label("Timestamped transcript or JSON segments")).to_have_value("0:00 User text")


def test_transcript_summary_does_not_claim_partial_source_is_full_video(pc):
    from backend.radar import Radar
    radar = Radar(pc.root)
    radar.import_transcript({"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                             "source_coverage": "partial", "segments": [{"start_ms": 0, "text": "Only one part."}]})
    row = radar.transcript("abcdefghijk", "en")
    radar.save_transcript_draft("abcdefghijk", "en", radar.transcript_source_hash(row), "A draft about the saved excerpt.", "full")
    page = pc.open("radar-research")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("source coverage partial")
    expect(page.locator("main")).to_contain_text("Local model draft (all saved text)")
    expect(page.locator("main")).not_to_contain_text("full transcript")


def test_people_panel_warns_about_legacy_duplicate_without_merging(pc):
    from backend.radar import Radar
    radar = Radar(pc.root)
    candidate = {"name": "alice", "category": "applied_ai_peer", "mini_bio": "Public contributor.",
                 "fit": "Works on MLX.", "starter": "Ask about inference.",
                 "source_url": "https://github.com/alice/project", "source_note": "GitHub public repository search · repository owner"}
    ident = radar.import_people([candidate])["added"][0]
    radar.person_decision(ident, "saved")
    def add_legacy(doc):
        doc["people"]["candidates"].append({**doc["people"]["candidates"][0], "id": "a" * 24,
            "name": "Alice Example", "public_identity_url": "https://github.com/alice", "decision": "new"})
    radar._mutate(add_legacy)
    page = pc.open("radar-people")
    wait_loaded(page)
    expect(page.get_by_text("Possible duplicate:", exact=False)).to_contain_text("alice (saved)")
    assert radar.people()["saved"][0]["id"] == ident


def test_uncertain_upload_notification_is_visible_and_can_be_confirmed(pc):
    from backend.radar import Radar
    radar = Radar(pc.root)
    radar.record_upload_alerts([{"video_id": "abcdefghijk", "title": "Uncertain upload"}])
    radar.reserve_upload_notifications(["abcdefghijk"])
    page = pc.open("radar-youtube")
    wait_loaded(page)
    page.get_by_role("tab", name="Review changes").click()
    expect(page.locator("main")).to_contain_text("Uncertain upload")
    expect(page.get_by_text("Notification delivery is unconfirmed.", exact=False)).to_be_visible()
    page.get_by_role("button", name="I received the notification").click()
    expect(page.get_by_text("Notification delivery is unconfirmed.", exact=False)).to_have_count(0)
    assert radar._read()["youtube"]["upload_alerts"][0]["notification_status"] == "sent"


def test_personal_crew_radar_panels_and_local_routes_work_offline(pc):
    from backend.radar import Radar

    radar = Radar(pc.root)
    candidate = {"name": "Ada Example", "category": "applied_ai_peer",
        "mini_bio": "Builds evaluated language models.", "fit": "Matches the applied AI goal.",
        "local_summary_draft": "An unverified model interpretation.",
        "starter": "Ask about evaluation methods.", "source_url": "https://example.org/ada",
        "source_note": "Conference biography"}
    candidate_id = radar.import_people([candidate])["added"][0]
    (pc.root / "data/personal-crew-radar/networking-inbox.json").write_text(json.dumps([candidate]), encoding="utf-8")
    transcript = {"video_id": "abcdefghijk", "title": "A public talk", "language": "en",
        "provenance": "user_supplied", "summary": "A local fixture summary.",
        "segments": [{"start_ms": 1000, "text": "A local transcript segment."}]}
    radar.import_transcript(transcript)
    (pc.root / "data/ai-radar").mkdir(parents=True, exist_ok=True)
    (pc.root / "data/ai-radar/history.html").write_text("<h1>Historical report</h1>", encoding="utf-8")

    page = pc.open("radar-research")
    heading(page, "Personal Crew Radar · Research")
    wait_loaded(page)
    nav(page, "YouTube")
    heading(page, "Personal Crew Radar · YouTube")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("Europe/Madrid")
    expect(page.locator("main")).to_contain_text("The host may delay scheduled starts")
    expect(page.locator("main")).not_to_contain_text("undefined")
    nav(page, "People to connect")
    heading(page, "Personal Crew Radar · People to connect")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("1 proposal queued privately")
    expect(page.locator("main")).to_contain_text("Builds evaluated language models.")
    expect(page.locator("main")).to_contain_text("Local model draft · verify source:")
    expect(page.locator("main")).to_contain_text("An unverified model interpretation.")

    base = pc.server.BASE
    results = page.evaluate("""async ({base, candidateId}) => {
      async function call(method, path, body) {
        const response = await fetch(base + path, {method, headers: body ? {'Content-Type': 'application/json'} : {},
          body: body ? JSON.stringify(body) : undefined});
        return [method, path.split('?')[0], response.status];
      }
      const key = 'UC' + 'A'.repeat(22);
      const transcript = {video_id:'abcdefghijk', title:'A public talk', language:'en', provenance:'user_supplied',
        summary:'A local fixture summary.', segments:[{start_ms:1000, text:'A local transcript segment.'}]};
      return [
        await call('GET', '/radar/research'),
        await call('GET', '/radar/research/report?file=history.html'),
        await call('GET', '/radar/youtube'),
        await call('GET', '/radar/people'),
        await call('GET', '/radar/jobs/artifact?lane=research&run_id=missing'),
        await call('GET', '/radar/transcripts/item?video_id=abcdefghijk'),
        await call('GET', '/radar/transcripts/search?video_id=abcdefghijk&q=local'),
        await call('POST', '/radar/youtube/tracking', {key, tracked:true, name:'Fixture channel'}),
        await call('POST', '/radar/youtube/group', {key, group:'Fixture topic'}),
        await call('POST', '/radar/youtube/mute', {kind:'channel', target:key, title:'Fixture channel'}),
        await call('POST', '/radar/youtube/unmute', {kind:'channel', target:key}),
        await call('POST', '/radar/youtube/filter', {name:'Fixture channels', filters:{query:'fixture', type:'channel'}}),
        await call('POST', '/radar/youtube/filter/delete', {id:'missing-filter'}),
        await call('POST', '/radar/youtube/discovery/dismiss', {key:'UC' + 'B'.repeat(22)}),
        await call('POST', '/radar/youtube/upload/review', {video_id:'abcdefghijk', status:'reviewed'}),
        await call('POST', '/radar/youtube/feedback', {kind:'video', target:'abcdefghijk', action:'not_interested', proposed:true}),
        await call('POST', '/radar/youtube/feedback', {kind:'video', target:'abcdefghijk', action:'not_interested', proposed:false}),
        await call('POST', '/radar/transcripts/import', transcript),
        await call('POST', '/radar/transcripts/delete', {id:'0'.repeat(24)}),
        await call('POST', '/radar/transcripts/summarize', {video_id:'zzzzzzzzzzz', language:'en'}),
        await call('POST', '/radar/people/decision', {id:candidateId, decision:'skipped'}),
        await call('POST', '/radar/jobs/approve', {lane:'research', run_id:'missing'}),
        await call('POST', '/radar/youtube/ego', {action:'not-a-supported-action'})
      ];
    }""", {"base": base, "candidateId": candidate_id})
    assert all(status in (200, 404) for _, _, status in results), results
    assert next(status for method, path, status in results if path == "/radar/youtube/ego") == 404
    nav(page, "People to connect")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("1 resolved people")
    page.get_by_role("button", name="Archive", exact=True).click()
    toast(page, "archived privately")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("0 resolved people")
    expect(page.locator("main")).to_contain_text("1 archived records remain in private Radar memory")
    pc.shot("personal-crew-radar")


def test_legacy_structured_youtube_filter_is_not_silently_run(pc):
    from backend.radar import Radar

    radar = Radar(pc.root)
    radar._mutate(lambda doc: doc["youtube"]["filters"].append({
        "id": "legacy-date-filter", "name": "Old date filter",
        "filters": {"query": "AI", "type": "video", "published_after": "2026-11-01T08:15:17Z"},
        "updated_at": "2026-11-29T09:00:00Z"}))
    page = pc.open("radar-youtube")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("Unavailable in the visible Ego Lite search: published_after")
    expect(page.get_by_role("button", name="Unavailable", exact=True)).to_be_disabled()


def test_legacy_handle_mute_hides_aliased_youtube_search_result(pc):
    from backend.radar import Radar

    channel_id, handle = "UC" + "Z" * 22, "@mutedfixture"
    channels_path = pc.root / CH
    channels_path.parent.mkdir(parents=True, exist_ok=True)
    channels = {"schema": 1, "channels": [{"handle": handle, "channel_id": channel_id,
        "url": "https://www.youtube.com/" + handle, "name": "Muted legacy channel",
        "enabled": True, "added_at": "2026-11-29T09:00:00Z", "source": "luis"}]}
    channels_path.write_text(json.dumps(channels), encoding="utf-8")
    radar = Radar(pc.root)
    radar._mutate(lambda doc: doc["youtube"]["mutes"].append({"kind": "channel", "key": handle,
        "title": "Muted legacy channel", "reason": "Fixture legacy alias", "active": True}))

    def search(action, args, apply):
        assert action == "search" and not apply
        return {"results": [{"type": "channel", "id": channel_id, "title": "Muted legacy channel",
            "url": "https://www.youtube.com/channel/" + channel_id}], "count": 1, "incomplete": False}

    pc.server.youtube_ego_stub = search
    page = pc.open("radar-youtube")
    wait_loaded(page)
    page.get_by_label("Type").select_option("channel")
    page.get_by_label("Search").fill("muted fixture")
    page.get_by_role("button", name="Search", exact=True).click()
    expect(page.locator("main")).to_contain_text("0 visible results · partial page · 1 hidden by local mutes")
    expect(page.locator(".pc-radar-result")).to_have_count(0)


def test_stale_manual_review_is_visible_without_approval_controls(pc):
    import hashlib
    from backend.radar import Radar

    schedule = pc.root / "crons/personal-crew-radar.schedule.json"
    schedule.parent.mkdir(parents=True, exist_ok=True)
    schedule.write_text((APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"),
                        encoding="utf-8")
    radar = Radar(pc.root)
    run_id = "fixture-stale-run"
    rel = f"data/personal-crew-radar/runs/research-{run_id}.json"
    path = pc.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    artifact = {"schema_version": 1, "lane": "research", "run_id": run_id, "status": "success",
        "app_version": radar.app_version(), "review_fingerprint": radar.review_fingerprint("research")}
    raw = json.dumps(artifact, sort_keys=True).encode()
    path.write_bytes(raw)
    radar.record_job_run("research", "success", "Fixture", run_id=run_id, review_artifact=rel,
        review_sha256=hashlib.sha256(raw).hexdigest(), review_fingerprint=artifact["review_fingerprint"],
        review_app_version=artifact["app_version"], manual_review=True)
    manifest = json.loads((pc.root / "app.json").read_text(encoding="utf-8"))
    manifest["version"] = "fixture-new-version"
    (pc.root / "app.json").write_text(json.dumps(manifest), encoding="utf-8")

    page = pc.open("radar-research")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("STALE · RE-RUN REVIEW")
    expect(page.get_by_role("button", name="Review run")).to_have_count(0)


def test_youtube_tracked_channel_shows_its_own_check_time(pc):
    from backend.radar import Radar
    channel = "UC" + "A" * 22
    Radar(pc.root).tracking(channel, True, "Fixture tracked channel")
    state = pc.root / "data/personal-crew-radar/youtube-upload-state.json"
    state.write_text(json.dumps({"channel_checked_at": {channel: "2026-11-29T09:00:00+00:00"}}), encoding="utf-8")
    page = pc.open("radar-youtube")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("Fixture tracked channel")
    expect(page.locator("main")).to_contain_text("Last Videos check")
    expect(page.locator("main")).to_contain_text("Shorts check time unknown")
    expect(page.locator("main")).to_contain_text("Live check time unknown")


def test_youtube_channel_tab_reader_displays_partial_results_and_model_provenance(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    calls = []
    def ego(action, args, apply):
        calls.append((action, args.copy(), apply))
        if action == "open_saved_target":
            return {"ok": True, "verified": True, "mode": "opened_in_ego", "handed_off": True}
        return {"ok": True, "verified": True, "mode": "read", "source_tab": args["tab"],
                "summary": "A local model draft.", "incomplete": True,
                "results": [{"type": "video", "id": "abcdefghijk", "title": "Visible short",
                             "url": "https://www.youtube.com/watch?v=abcdefghijk",
                             "native_url": "https://www.youtube.com/shorts/abcdefghijk"}]}
    pc.server.youtube_ego_stub = ego
    page.get_by_label("Channel handle or ID").fill("@example")
    page.get_by_label("Channel tab").select_option("shorts")
    page.get_by_role("button", name="Read channel tab").click()
    dialog = page.locator("dialog.pc-dialog")
    expect(dialog).to_contain_text("shorts tab")
    expect(dialog).to_contain_text("Visible short")
    expect(dialog).to_contain_text("Local model draft · verify in Ego Lite")
    assert calls == [("channel_videos", {"target": "@example", "tab": "shorts", "limit": 25}, False)]
    dialog.get_by_role("button", name="Open exact page in Ego Lite").click()
    expect(page.locator(".pc-toast")).to_contain_text("opened the exact YouTube page")
    assert calls[-1] == ("open_saved_target", {"target_url": "https://www.youtube.com/shorts/abcdefghijk"}, True)


def test_youtube_visible_search_and_reviewed_subscription_use_ego_laya(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    channel = "UC" + "B" * 22
    calls = []

    def ego(action, args, apply):
        calls.append((action, args.copy(), apply))
        if action == "search" and not apply:
            return {"ok": True, "verified": True, "mode": "read", "source": "Ego Lite visible page via Laya",
                "summary": "Visible search cards; result set is partial.", "incomplete": True,
                "results": [{"type": "channel", "id": channel, "title": "Fixture AI channel",
                    "url": "https://www.youtube.com/channel/" + channel, "description": "Fixture visible description"}]}
        raise AssertionError(f"unexpected Ego/Laya fixture action: {action}, apply={apply}")

    pc.server.youtube_ego_stub = ego
    native_calls = []
    def preview(action, args):
        native_calls.append(("preview", action, args))
        return {"status": "prepared", "id": "fixture-id", "digest": "fixture-digest",
                "intent": {"action": action, "account": "@owner", "target": channel,
                           "target_label": "Fixture AI channel", "current": "Subscribe", "proposed": "Subscribed"}}
    def apply(ident, digest):
        native_calls.append(("apply", ident, digest))
        return {"status": "verified"}
    pc.server.youtube_native_preview_stub = preview
    pc.server.youtube_native_apply_stub = apply
    page.get_by_label("Type").select_option("channel")
    page.get_by_label("Search").fill("fixture AI channel")
    page.locator(".pc-radar-search button[type='submit']").click()
    expect(page.locator(".pc-radar-result")).to_contain_text("Fixture AI channel")
    expect(page.locator("main")).to_contain_text("1 visible results · partial page")
    expect(page.locator("main")).to_contain_text("Visible search cards; result set is partial.")

    page.get_by_role("button", name="Review subscribe").click()
    expect(page.locator("dialog.pc-dialog")).to_contain_text("@owner")
    expect(page.locator("dialog.pc-dialog")).to_contain_text("Fixture AI channel")
    expect(page.locator("dialog.pc-dialog")).to_contain_text("Subscribe → Subscribed")
    page.locator("dialog.pc-dialog").get_by_role("button", name="Subscribe", exact=True).click()
    expect(page.locator(".pc-toast")).to_contain_text("verified after reload")
    assert calls == [("search", {"query": "fixture AI channel", "type": "channel", "max": 25}, False)]
    assert native_calls == [("preview", "subscribe", {"channel": channel}), ("apply", "fixture-id", "fixture-digest")]
    pc.shot("radar-youtube-subscription-review")


def test_transcript_cleanup_can_be_retried_from_panel(pc):
    from unittest import mock
    from backend.radar import Radar
    radar = Radar(pc.server.root)
    ident = radar.import_transcript({"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                                     "segments": [{"start_ms": 0, "text": "Private test transcript"}]})["id"]
    with mock.patch.object(radar, "_remove_transcript_files", return_value=False):
        radar.delete_transcript(ident)
    page = pc.open("radar-research")
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("private files awaiting cleanup")
    page.get_by_role("button", name="Retry transcript cleanup").click()
    expect(page.locator("main")).not_to_contain_text("private files awaiting cleanup")
    assert radar.research()["transcript_cleanup_pending"] == []


def test_uncertain_upload_requires_explicit_notification_review(pc):
    from backend.radar import Radar
    radar = Radar(pc.root)
    radar.record_upload_alerts([{'video_id': 'abcdefghijk', 'title': 'Uncertain visible upload',
        'observed_age': '1 hour ago'}], initial_status='candidate')
    page = pc.open('radar-youtube')
    wait_loaded(page)
    page.get_by_role('tab', name='Review changes').click()
    expect(page.locator('main')).to_contain_text('Freshness is unverified; no notification was queued.')
    assert radar.pending_upload_alerts() == []
    page.get_by_role('button', name='Queue notification').click()
    expect(page.locator('.pc-toast')).to_contain_text('Notification queued')
    assert [row['video_id'] for row in radar.pending_upload_alerts()] == ['abcdefghijk']


def test_youtube_playlist_move_review_keeps_owner_reported_progress(pc):
    from backend.radar import Radar
    radar = Radar(pc.server.root)
    page = pc.open("radar-youtube")
    wait_loaded(page)
    item = radar.record_youtube_action(
        "playlist_move", "https://www.youtube.com/playlist?list=PL1234",
        {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678", "video_id": "abcdefghijk"})
    page.reload()
    wait_loaded(page)
    page.get_by_role("tab", name="Review changes").click()
    page.on("dialog", lambda dialog: dialog.accept())
    expect(page.locator("main")).to_contain_text("awaiting copy")
    page.get_by_role("button", name="I copied the video").click()
    expect(page.locator("main")).to_contain_text("copy reported")
    page.get_by_role("button", name="I checked the destination").click()
    expect(page.locator("main")).to_contain_text("destination reported")
    page.get_by_role("button", name="I removed the source item").click()
    expect(page.locator("main")).to_contain_text("source removal reported")
    assert radar._read()["youtube"]["account_actions"][0]["id"] == item["id"]


def test_youtube_library_reads_are_sequential_and_partial(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    channel = "UC" + "C" * 22
    playlist = "PLfixture123"
    calls = []

    def ego(action, args, apply):
        calls.append((action, args, apply))
        if action == "subscriptions":
            return {"ok": True, "verified": True, "mode": "read", "summary": "Visible subscription cards.",
                "subscriptions": [{"channelId": channel, "title": "Visible subscription",
                    "url": "https://www.youtube.com/channel/" + channel}]}
        if action == "playlists":
            return {"ok": True, "verified": True, "mode": "read", "summary": "Visible playlist cards.",
                "playlists": [{"playlistId": playlist, "title": "Visible playlist",
                    "url": "https://www.youtube.com/playlist?list=" + playlist}]}
        if action == "playlist_items":
            return {"ok": True, "verified": True, "mode": "read", "summary": "Visible video rows.",
                "items": [{"videoId": "abcdefghijk", "title": "Visible video",
                    "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        raise AssertionError(f"unexpected Ego/Laya fixture action: {action}")

    pc.server.youtube_ego_stub = ego
    page.get_by_role("tab", name="Library").click()
    page.get_by_role("button", name="Read subscriptions and playlists with Ego Lite").click()
    expect(page.locator("main")).to_contain_text("Visible subscription")
    expect(page.locator("main")).to_contain_text("Visible playlist")
    expect(page.locator("main").get_by_text("Local model draft of the initial view · verify in Ego Lite", exact=False)).to_have_count(2)
    assert calls[:2] == [("subscriptions", {"max": 50}, False), ("playlists", {"max": 50}, False)]
    page.get_by_role("button", name="Read visible contents").click()
    expect(page.locator("main")).to_contain_text("Visible video")
    expect(page.locator("main")).to_contain_text("Visible contents are partial")
    assert calls[-1] == ("playlist_items", {"playlist_id": playlist, "max": 25}, False)
    assert all(not apply for _, _, apply in calls)


def test_youtube_library_prevents_overlapping_reads_and_shows_progress(pc):
    import threading

    started, release = threading.Event(), threading.Event()
    calls = []

    def ego(action, args, apply):
        calls.append(action)
        if action == 'subscriptions':
            started.set()
            if not release.wait(10):
                raise RuntimeError('library fixture was not released')
            return {'ok': True, 'verified': True, 'subscriptions': []}
        if action == 'playlists':
            return {'ok': True, 'verified': True, 'playlists': []}
        raise AssertionError(f'unexpected action: {action}')

    pc.server.youtube_ego_stub = ego
    page = pc.open('radar-youtube')
    wait_loaded(page)
    page.get_by_role('tab', name='Library').click()
    page.get_by_role('button', name='Read subscriptions and playlists with Ego Lite').click()
    try:
        assert started.wait(5), 'the library request did not start'
        busy = page.get_by_role('button', name='Reading YouTube library…')
        expect(busy).to_be_disabled()
        expect(busy).to_have_attribute('aria-busy', 'true')
        busy.evaluate("button => button.dispatchEvent(new MouseEvent('click', {bubbles: true}))")
        assert calls == ['subscriptions']
    finally:
        release.set()
    expect(page.get_by_role('button', name='Read subscriptions and playlists with Ego Lite')).to_be_enabled()
    assert calls == ['subscriptions', 'playlists']


def test_youtube_advisory_remains_visible_for_human_review(pc):
    page = pc.open('radar-youtube')
    wait_loaded(page)
    message = ('Ego Lite handed the page to you for review. Radar did not click a YouTube control. '
               'Unverified Inkling suggestion from the earlier page snapshot: Research. Verify it yourself.')
    page.route('**/radar/youtube/ego', lambda route: route.fulfill(
        status=409, content_type='application/json', body=json.dumps({'error': message, 'code': 'ego_handoff_required'})))
    page.get_by_role('tab', name='Library').click()
    page.get_by_role('button', name='Read subscriptions and playlists with Ego Lite').click()
    dialog = page.locator('dialog[open]')
    expect(dialog).to_contain_text('Unverified Inkling suggestion')
    expect(dialog).to_contain_text('Verify it yourself')
    assert dialog.get_by_role('button', name='Close').count() == 2
    dialog.get_by_role('button', name='Close').first.click()
    expect(dialog).to_have_count(0)


def test_channel_advice_form_requests_handoff(pc):
    page = pc.open('radar-youtube')
    wait_loaded(page)
    calls = []
    message = ('Ego Lite handed the page to you for review. Radar did not click a YouTube control. '
               'Unverified Inkling suggestion from the earlier page snapshot: December skywatching. Verify it yourself.')
    def respond(route):
        calls.append(route.request.post_data_json)
        route.fulfill(status=409, content_type='application/json',
                      body=json.dumps({'error': message, 'code': 'ego_handoff_required'}))
    page.route('**/radar/youtube/ego', respond)
    page.get_by_label('Channel for advice').fill('@NASAJPL')
    page.get_by_label('What are you looking for?').fill('Find December skywatching')
    page.get_by_role('button', name='Get review-only suggestion').click()
    dialog = page.locator('dialog[open]')
    expect(dialog).to_contain_text('Unverified Inkling suggestion')
    expect(dialog).to_contain_text('December skywatching')
    assert calls == [{'action': 'channel_advice', 'args': {'target': '@NASAJPL',
                     'goal': 'Find December skywatching'}, 'apply': False}]
    dialog.get_by_role('button', name='Close').first.click()
    expect(dialog).to_have_count(0)


def test_youtube_library_busy_state_clears_after_navigation(pc):
    import threading

    started, release = threading.Event(), threading.Event()
    calls = []

    def ego(action, args, apply):
        calls.append(action)
        started.set()
        if not release.wait(10):
            raise RuntimeError('library fixture was not released')
        return {'ok': True, 'verified': True, 'subscriptions': []}

    pc.server.youtube_ego_stub = ego
    page = pc.open('radar-youtube')
    wait_loaded(page)
    page.get_by_role('tab', name='Library').click()
    page.get_by_role('button', name='Read subscriptions and playlists with Ego Lite').click()
    try:
        assert started.wait(5), 'the library request did not start'
        nav(page, 'Research')
        nav(page, 'YouTube')
        expect(page.get_by_role('button', name='Reading YouTube library…')).to_be_disabled()
    finally:
        release.set()
    expect(page.get_by_role('button', name='Read subscriptions and playlists with Ego Lite')).to_be_enabled()
    assert calls == ['subscriptions']


def test_youtube_library_visible_reads_stay_partial_and_do_not_handoff(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    calls = []

    def ego(action, args, apply):
        calls.append((action, apply))
        return {"ok": True, "verified": True, "mode": "read", "incomplete": True,
                "results": [{"type": "video", "id": "abcdefghijk", "title": "Visible fixture video",
                             "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}

    pc.server.youtube_ego_stub = ego
    page.get_by_role("tab", name="Library").click()
    for label, action in (("Read visible Watch Later", "watch_later"),
                          ("Read visible liked videos", "liked"),
                          ("Read visible watch history", "history")):
        page.get_by_role("button", name=label).click()
        modal = page.get_by_role("dialog", name="YouTube page read")
        expect(modal).to_contain_text("Visible fixture video")
        expect(modal).to_contain_text("partial result set")
        modal.get_by_role("button", name="Close").first.click()
        assert calls[-1] == (action, False)


def test_youtube_library_opens_full_playlist_page_for_owner_review(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    calls = []
    def ego(action, args, apply):
        calls.append((action, args, apply))
        return {"ok": True, "verified": True, "handed_off": True}
    pc.server.youtube_ego_stub = ego
    page.get_by_role("tab", name="Library").click()
    page.get_by_role("button", name="Open playlists in Ego Lite").click()
    expect(page.get_by_text("Ego Lite opened the exact YouTube page and handed it to you.")).to_be_visible()
    assert calls == [("playlists", {}, True)]


def test_youtube_copy_review_binds_video_source_and_destination(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    source = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    dest = {"title": "Destination", "privacy": "private", "video_ids": ["lmnopqrstuv"]}
    before = {"source_id": "PLsource", "source_label": "Source", "source": source,
              "destination": dest, "video_id": "abcdefghijk"}
    after = {**before, "destination": {**dest, "video_ids": ["lmnopqrstuv", "abcdefghijk"]}}
    def ego(action, args, apply):
        if action == "subscriptions":
            return {"ok": True, "verified": True, "mode": "read", "subscriptions": []}
        if action == "playlists":
            return {"ok": True, "verified": True, "mode": "read", "playlists": [
                {"playlistId": "PLsource", "title": "Source"}, {"playlistId": "PLdest", "title": "Destination"}]}
        if action == "playlist_items":
            return {"ok": True, "verified": True, "mode": "read", "items": [{"videoId": "abcdefghijk", "title": "Visible video"}]}
        raise AssertionError(action)
    calls = []
    def preview(action, args):
        calls.append((action, args))
        return {"status": "prepared", "id": "fixture-id", "digest": "fixture-digest", "intent": {
            "action": "playlist_copy", "account": "@owner", "target": "PLdest", "target_label": "Destination",
            "current": before, "proposed": after}}
    def apply(ident, digest):
        calls.append((ident, digest))
        return {"status": "verified"}
    pc.server.youtube_ego_stub = ego
    pc.server.youtube_native_preview_stub = preview
    pc.server.youtube_native_apply_stub = apply
    page.get_by_role("tab", name="Library").click()
    page.get_by_role("button", name="Read subscriptions and playlists with Ego Lite").click()
    page.get_by_role("button", name="Read visible contents").first.click()
    page.get_by_role("button", name="Review copy", exact=True).click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Review copy").click()
    review = page.locator("dialog.pc-dialog")
    expect(review).to_contain_text("@owner")
    expect(review).to_contain_text("Source · PLsource")
    expect(review).to_contain_text("Destination · PLdest")
    expect(review).to_contain_text("abcdefghijk")
    expect(review).to_contain_text("Source remains unchanged")
    review.get_by_role("button", name="Copy video").click()
    expect(page.locator(".pc-toast")).to_contain_text("Video copy verified after reload")
    assert calls == [("playlist_copy", {"source_playlist_id": "PLsource", "destination_playlist_id": "PLdest",
                                        "video_id": "abcdefghijk"}), ("fixture-id", "fixture-digest")]


def test_youtube_move_review_explains_destination_verification(pc):
    page = pc.open("radar-youtube")
    wait_loaded(page)
    def ego(action, args, apply):
        if action == "subscriptions":
            return {"ok": True, "verified": True, "mode": "read", "subscriptions": []}
        if action == "playlists":
            return {"ok": True, "verified": True, "mode": "read", "playlists": [
                {"playlistId": "PLsource", "title": "Source"},
                {"playlistId": "PLdest", "title": "Destination"}]}
        if action == "playlist_items":
            return {"ok": True, "verified": True, "mode": "read", "items": [
                {"videoId": "abcdefghijk", "title": "Visible video"}]}
        raise AssertionError(f"unexpected action: {action}, apply={apply}")
    pc.server.youtube_ego_stub = ego
    src = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    dst = {"title": "Destination", "privacy": "private", "video_ids": []}
    before = {"source_id": "PLsource", "source_label": "Source", "source": src,
              "destination": dst, "video_id": "abcdefghijk"}
    after = {**before, "source": {**src, "video_ids": []}, "destination": {**dst, "video_ids": ["abcdefghijk"]}}
    pc.server.youtube_native_preview_stub = lambda action, args: {"status": "prepared", "id": "fixture-id", "digest": "fixture-digest",
        "intent": {"action": "playlist_move", "account": "@owner", "target": "PLdest", "target_label": "Destination",
                   "current": before, "proposed": after}}
    page.get_by_role("tab", name="Library").click()
    page.get_by_role("button", name="Read subscriptions and playlists with Ego Lite").click()
    page.get_by_role("button", name="Read visible contents").first.click()
    expect(page.locator("main")).to_contain_text("Visible video")
    page.get_by_role("button", name="Review move").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Review move").click()
    expect(page.locator("dialog.pc-dialog")).to_contain_text("Verify the destination copy before removing the source.")
    expect(page.locator("dialog.pc-dialog")).to_contain_text("@owner")
    expect(page.locator("dialog.pc-dialog")).to_contain_text("abcdefghijk")


def test_partial_move_requires_explicit_review_before_continuing(pc):
    from backend.radar import Radar
    from backend.youtube_transactions import YouTubeTransactions
    ledger = YouTubeTransactions(Radar(pc.root))
    src = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    dst = {"title": "Destination", "privacy": "private", "video_ids": []}
    before = {"source_id": "PLsource", "source_label": "Source", "source": src,
              "destination": dst, "video_id": "abcdefghijk"}
    after = {**before, "source": {**src, "video_ids": []}, "destination": {**dst, "video_ids": ["abcdefghijk"]}}
    intent = {"action": "playlist_move", "account": "@owner", "target": "PLdest", "target_label": "Destination",
              "current": before, "proposed": after}
    row = ledger.prepare(intent); claim = ledger.claim(row["id"], row["digest"])
    ledger.checkpoint_move_copy(row["id"], claim["claim"], {"account": "@owner", "target": "PLdest",
        "state": {**before, "destination": after["destination"]}})
    assert ledger.finish(row["id"], claim["claim"], pre_dispatch_failure=True)["status"] == "partial"
    calls = []
    pc.server.youtube_native_continue_stub = lambda ident, digest: calls.append((ident, digest)) or {"status": "verified"}
    page = pc.open("radar-youtube"); wait_loaded(page)
    page.get_by_role("tab", name="Review changes").click()
    page.get_by_role("button", name="Review and continue move").click()
    review = page.locator("dialog.pc-dialog")
    expect(review).to_contain_text("@owner")
    expect(review).to_contain_text("Source · PLsource")
    expect(review).to_contain_text("Destination · PLdest")
    expect(review).to_contain_text("abcdefghijk")
    assert calls == []
    review.get_by_role("button", name="Continue move").click()
    expect(page.locator(".pc-toast")).to_contain_text("Video move verified after reload")
    assert calls == [(row["id"], row["digest"])]


def test_partial_move_can_keep_both_copies_via_real_route(pc, monkeypatch):
    from backend import youtube_ego
    from backend.radar import Radar
    from backend.youtube_transactions import YouTubeTransactions
    ledger = YouTubeTransactions(Radar(pc.root))
    src = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    dst = {"title": "Destination", "privacy": "private", "video_ids": []}
    before = {"source_id": "PLsource", "source_label": "Source", "source": src,
              "destination": dst, "video_id": "abcdefghijk"}
    after = {**before, "source": {**src, "video_ids": []}, "destination": {**dst, "video_ids": ["abcdefghijk"]}}
    row = ledger.prepare({"action": "playlist_move", "account": "@owner", "target": "PLdest",
                          "target_label": "Destination", "current": before, "proposed": after})
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.checkpoint_move_copy(row["id"], claim["claim"], {"account": "@owner", "target": "PLdest", "state": {**before, "destination": after["destination"]}})
    ledger.finish(row["id"], claim["claim"], pre_dispatch_failure=True)
    monkeypatch.setattr(youtube_ego, "_route", lambda action, args, root: (args["playlist_id"], ""))
    def read(url, kind, *, root, guard_space):
        assert guard_space == space
        return {"account": "@owner", "label": "Source" if url == "PLsource" else "Destination",
                "state": src if url == "PLsource" else after["destination"]}
    monkeypatch.setattr(youtube_ego, "native_observation", read)
    page = pc.open("radar-youtube"); wait_loaded(page)
    page.get_by_role("tab", name="Review changes").click()
    page.get_by_role("button", name="Keep both copies", exact=True).click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Keep both copies", exact=True).click()
    expect(page.locator(".pc-toast")).to_contain_text("Both copies verified")
    assert ledger.radar._read()["youtube"]["execution_transactions"][0]["status"] == "copied_only"


def test_youtube_account_page_does_not_infer_identity_and_old_api_route_is_gone(pc):
    from backend.core import PanelError

    page = pc.open("radar-youtube")
    wait_loaded(page)
    seen = []

    def ego(action, args, apply):
        seen.append((action, args, apply))
        if action == "account":
            return {"ok": True, "verified": True, "mode": "read", "summary": "Account page is open; check the signed-in identity in Ego Lite.", "results": []}
        raise PanelError("bad_action", "Unsupported action.", 404)

    pc.server.youtube_ego_stub = ego
    page.get_by_role("button", name="Read account page with Ego Lite").click()
    expect(page.locator(".pc-toast")).to_contain_text("visible YouTube account page")
    expect(page.locator("main")).to_contain_text("save its handle privately with the reviewed action")
    assert seen == [("account", {}, False)]
    status = page.evaluate("fetch('/api/apps/personal-crew/radar/youtube/api', {method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify({action:'search',args:{query:'x'}})}).then(r=>r.status)")
    assert status == 404



# ------------------------------------------------------------------ your edits (journal)
GIFTS = "skills/date-planner/references/gifts.md"


def save_via_page(page, rel, append):
    """Open Skills, edit ``rel`` (a date-planner file), review and save, as Luis would."""
    nav(page, "Skills")
    wait_loaded(page)
    _open_file(page, "date-planner", rel.split("skills/date-planner/", 1)[1])
    page.get_by_role("button", name="Edit", exact=True).click()
    ta = page.get_by_role("textbox", name="Edit " + rel)
    ta.fill(ta.input_value() + append)
    page.get_by_role("button", name="Review changes").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Save").click()
    toast(page, "Saved")
    wait_loaded(page)


def edits_row(page, rel):
    files = page.locator("main table", has=page.locator("caption", has_text="Edited files"))
    return files.locator("tbody tr", has=page.locator("td.pc-mono", has_text=re.compile("^" + re.escape(rel) + "$")))


def test_undo_twice_then_revert_to_shipped_and_history(pc):
    shipped = read(pc.root, OWN)
    page = pc.open()
    save_via_page(page, OWN, "\nG6 one.\n")
    v1 = read(pc.root, OWN)
    save_via_page(page, OWN, "G6 two.\n")
    nav(page, "Your edits")
    wait_loaded(page)
    row = edits_row(page, OWN)
    expect(row).to_contain_text("Your edit is in place")
    expect(row.locator("td").nth(1)).to_have_text("2")
    row.get_by_role("button", name="Undo last").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text(f"Undo the last save of {OWN}?")
    dlg.get_by_role("button", name="Undo").click()
    toast(page, "Undone")
    assert read(pc.root, OWN) == v1
    wait_loaded(page)
    edits_row(page, OWN).get_by_role("button", name="Undo last").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Undo").click()
    toast(page, "Undone")
    assert read(pc.root, OWN) == shipped
    wait_loaded(page)
    row = edits_row(page, OWN)
    expect(row).to_contain_text("Back to the shipped text")
    expect(row.get_by_role("button", name="Undo last")).to_be_disabled()
    expect(row.get_by_role("button", name="Revert to shipped")).to_be_disabled()
    save_via_page(page, OWN, "\nG6 three.\n")
    nav(page, "Your edits")
    wait_loaded(page)
    edits_row(page, OWN).get_by_role("button", name="Revert to shipped").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text(f"Revert {OWN} to the shipped version?")
    dlg.get_by_role("button", name="Revert").click()
    toast(page, "is back to the shipped version")
    assert read(pc.root, OWN) == shipped
    wait_loaded(page)
    hist = page.locator("main details.pc-cat")
    hist.locator("summary").click()
    expect(hist.locator("tbody tr")).to_have_count(6)       # 3 saves, 2 undos, 1 revert
    pc.shot("16-edits-history")


def test_after_an_update_reapply_one_edit_and_discard_another(pc):
    page = pc.open()
    save_via_page(page, OWN, "\nG6 mine.\n")
    mine = read(pc.root, OWN)
    save_via_page(page, GIFTS, "\nG6 gift note.\n")
    pc.restart(version="0.3.0")                   # the update ships new text for both files
    for rel in (OWN, GIFTS):
        (pc.root / rel).write_text("# Shipped in 0.3.0\n\nNew text.\n", encoding="utf-8", newline="\n")
    page = pc.open()
    wait_loaded(page)
    banner = page.locator("main .pc-banner")
    expect(banner).to_contain_text("2 of your")
    expect(page.locator("nav.pc-nav").get_by_role("button", name=re.compile("^Your edits"))).to_contain_text("2")
    banner.get_by_role("button", name="Open Your edits").click()
    heading(page, "Your edits")
    wait_loaded(page)
    cards = page.locator("main .pc-card", has=page.get_by_role("button", name="Re-apply"))
    expect(cards).to_have_count(2)
    own = cards.filter(has=page.locator("strong", has_text=OWN))
    expect(own).to_contain_text("on v0.2.0")
    expect(own.locator(".pc-diff")).to_contain_text("+G6 mine.")
    own.get_by_role("button", name="Re-apply").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg.locator("h3")).to_have_text("Re-apply over the updated file?")
    dlg.get_by_role("button", name="Re-apply").click()
    toast(page, "Re-applied your edit to")
    assert read(pc.root, OWN) == mine
    wait_loaded(page)
    gifts = page.locator("main .pc-card", has=page.locator("strong", has_text=GIFTS))
    gifts.get_by_role("button", name="Discard").click()
    page.locator("dialog.pc-dialog").get_by_role("button", name="Discard").click()
    toast(page, "Discarded. The backup is kept.")
    assert read(pc.root, GIFTS) == "# Shipped in 0.3.0\n\nNew text.\n"
    wait_loaded(page)
    expect(page.locator("main")).to_contain_text("Nothing to review")
    expect(edits_row(page, GIFTS)).to_contain_text("Discarded")
    expect(page.locator("nav.pc-nav .pc-pill")).to_have_count(0)
    pc.shot("17-edits-after-update")


def test_an_outside_change_is_not_called_an_app_update(pc):
    """A file changed by hand after a panel save is pending, but nothing was updated (finding G6-F2)."""
    page = pc.open()
    save_via_page(page, OWN, "\nG6 mine.\n")
    (pc.root / OWN).write_text("# Edited by hand\n", encoding="utf-8", newline="\n")
    page = pc.open()
    wait_loaded(page)
    banner = page.locator("main .pc-banner")
    expect(banner).to_contain_text("1 of your")
    expect(banner).not_to_contain_text("before the last app update")
    badge = page.locator("nav.pc-nav .pc-pill")
    assert "update" not in (badge.get_attribute("aria-label") or ""), badge.get_attribute("aria-label")
    nav(page, "Your edits")
    wait_loaded(page)
    card = page.locator("main .pc-card", has=page.get_by_role("button", name="Re-apply"))
    expect(card).to_contain_text("changed outside this page")
    expect(card).not_to_contain_text("The update also changed this file")
    expect(page.locator("main h3").first).not_to_contain_text("before the update")
    card.get_by_role("button", name="Re-apply").click()
    dlg = page.locator("dialog.pc-dialog")
    expect(dlg).not_to_contain_text("update")
    dlg.get_by_role("button", name="Cancel").click()
    expect(edits_row(page, OWN)).to_contain_text("Changed outside the panel")


# ------------------------------------------------------ finance and portfolio
def test_finance_artifact_view_and_refresh_are_local(pc):
    artifact = pc.root / "data/finance/artifacts/dashboard/sample.html"
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text("<h1>Fixture financial report</h1>", encoding="utf-8")
    page = pc.open("finance")
    wait_loaded(page)
    expect(page.frame_locator('iframe[title="Personal Finance Overview"]').locator("h1")).to_have_text("Fixture financial report")
    page.get_by_role("button", name="Refresh artifact locally").click()
    toast(page, "refreshed locally")
    expect(page.locator("main h2")).to_have_count(1)
    heading(page, "Finance & Energy")


def test_portfolio_routes_accept_and_persist_synthetic_workflow(pc):
    page = pc.open("portfolio")
    wait_loaded(page)
    page.get_by_role("button", name="+ New project").click()
    dlg = page.locator("dialog.pc-dialog")
    dlg.get_by_placeholder("e.g. ESP32 Voice Bridge").fill("Fixture Project")
    dlg.get_by_role("button", name="Create project").click()
    expect(page.locator("main")).to_contain_text("Fixture Project")
    page.get_by_role("button", name="+ New goal").click()
    dlg = page.locator("dialog.pc-dialog")
    dlg.get_by_placeholder("e.g. Kubernetes CKA Exam").fill("Fixture Goal")
    dlg.get_by_role("button", name="Create goal").click()
    expect(page.locator("main")).to_contain_text("Fixture Goal")
    # Exercise the remaining routes from this browser against the isolated
    # fixture server; the visible create controls were exercised above.
    result = page.evaluate("""async () => {
      const base = '/api/apps/personal-crew';
      async function post(path, value) {
        const r = await fetch(base + path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(value)});
        const data = await r.json();
        if (!r.ok) throw new Error(path + ': ' + JSON.stringify(data));
        return data;
      }
      const pid='fixture-project', gid='fixture-goal';
      await post('/portfolio/project/update', {id:pid, status:'waiting'});
      await post('/portfolio/project/swap', {activate_id:pid, pause_id:'personal-ai-kirocrew'});
      await post('/portfolio/step/add', {project_id:pid, title:'Fixture step', step_id:'fixture-step'});
      await post('/portfolio/step/status', {project_id:pid, step_id:'fixture-step', status:'done'});
      let v = await post('/portfolio/followup/add', {project_id:pid, text:'Fixture follow up'});
      let followup = v.projects.find(p => p.id === pid).follow_ups.find(f => f.text === 'Fixture follow up');
      await post('/portfolio/followup/toggle', {project_id:pid, followup_id:followup.id, done:true});
      await post('/portfolio/log-time', {id:pid, minutes:15, kind:'project'});
      await post('/portfolio/log-cost', {id:pid, amount_eur:2, kind:'project'});
      await post('/portfolio/goal/update', {id:gid, progress_pct:20});
      return await post('/portfolio/learn', {note:'Fixture lesson', section:'Decisions'});
    }""")
    project = next(p for p in result["projects"] if p["id"] == "fixture-project")
    goal = next(g for g in result["goals"] if g["id"] == "fixture-goal")
    assert project["status"] == "active"
    assert project["follow_ups"][0]["done"] is True
    assert goal["progress_pct"] == 20
    assert "Fixture lesson" in result["memory"]


# ------------------------------------------------------------------ coverage of the routes
def test_zz_every_backend_route_was_driven_by_a_browser_test(request):
    """Runs last: the union of routes the tests above drove must be every route the page has."""
    from backend.routes import build_routes
    import tempfile
    from pathlib import Path
    import pc_harness as H
    with tempfile.TemporaryDirectory() as tmp:
        from backend.panel import Panel
        routes = {(m, p) for m, p, _ in build_routes(Panel(H.build_app(Path(tmp))))}
    ran = [i for i in request.session.items if i.module is request.module and i.name != request.node.name]
    if len(ran) < 20:
        pytest.skip("only meaningful when the whole browser module runs")
    missing = sorted(routes - ROUTE_HITS)
    assert missing == [], f"routes no browser test drove: {missing}"
