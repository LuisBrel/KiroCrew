"""G3 reading layout: width setting, contents pane (numbering, collapse, priority, done counts,
current section, filter), extra CSS hook, accessibility and print. Static checks run everywhere;
the browser checks drive real guides in Chrome or Playwright's Chromium, and skip when none starts."""

import json
import re
import shutil
from pathlib import Path

import pytest

from tools import guide_coverage as gc
from tools.guide_html import markdown, render
from tools.guide_html import learner_view as lv
from tests.test_guide_html import Tree
from tests.test_learner_view import tiny_contract

LP = Path(__file__).resolve().parents[1]
GH = LP / "tools" / "guide_html"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


@pytest.fixture(scope="module")
def tiny():
    contract = tiny_contract()
    view = lv.learner_view(contract, course_type="procedural")
    return contract, view, render.render_guide(view, engines={})


def _nav(html):
    return re.search(r'<nav class="toc" id="toc".*?</nav>', html, re.S).group(0)


def test_contents_pane_numbers_units_and_lessons_and_collapses(tiny):
    _, view, html = tiny
    nav = _nav(html)
    assert "data-atom" not in nav and "data-ref" not in nav and "data-pattern" not in nav, "the index is never gated text"
    tree = Tree(nav).root
    units = [n for n in tree.walk() if n.tag == "li" and "tu" in n.cls() and n.attrs.get("data-unit")]
    assert len(units) >= len(view["units"])
    for li, u in zip(units, view["units"]):
        btn = next(n for n in li.walk() if n.tag == "button" and "tx" in n.cls())
        assert btn.attrs["aria-expanded"] == "true"
        target = btn.attrs["aria-controls"]
        assert any(n.tag == "ol" and n.attrs.get("id") == target for n in li.walk())
        assert f"Unit {u['number']}:" in btn.all_text() and u["title"] in btn.all_text()
        nums = [n.all_text() for n in li.walk() if n.tag == "span" and "tn" in n.cls()]
        assert nums[0] == str(u["number"])
        assert nums[1:] == [s["number"] for s in u["sections"]]
    sids = re.findall(r'data-sid="([^"]+)"', nav)
    assert sids == [s["id"] for p in view["units"] + view["back"] for s in p["sections"]]
    assert 'id="toc-q"' in nav and 'id="toc-all"' in nav and 'id="toc-n"' in nav


def test_priority_badges_come_from_the_contract(tiny):
    _, view, html = tiny
    nav = _nav(html)
    wanted = [render._priority(s.get("priority")) for u in view["units"] for s in u["sections"]]
    assert any(wanted), "the tiny contract carries a priority"
    for u in view["units"]:
        for s in u["sections"]:
            m = re.search(rf'data-sid="{re.escape(s["id"])}">(.*?)</a>', nav, re.S).group(1)
            p = render._priority(s.get("priority"))
            assert (f'class="tp tp-{p[0]}"' in m) if p else ('class="tp' not in m)
    assert render._priority("HIGH") == ("high", "High") and render._priority("Medium") == ("medium", "Medium")
    assert render._priority({"text": "low"}) == ("low", "Low") and render._priority("") is None
    assert render._priority("unknown") is None and render._priority(None) is None


def test_width_switch_is_in_the_bar_and_wide_is_the_default(tiny):
    _, _, html = tiny
    bar = re.search(r'<header class="bar">.*?</header>', html, re.S).group(0)
    group = re.search(r'<div class="widths" id="widths" role="group" aria-label="Reading width">(.*?)</div>', bar, re.S)
    assert group
    buttons = re.findall(r'<button type="button" data-w="(\w+)" aria-pressed="(\w+)">', group.group(1))
    assert buttons == [("comfortable", "false"), ("wide", "true"), ("full", "false")]
    css = (GH / "guide.css").read_text(encoding="utf-8")
    assert "main{--lh-col:60rem}" in css
    assert 'html[data-width="comfortable"] main{--lh-col:min(72ch,700px)}' in css
    assert 'html[data-width="full"] main{--lh-col:none}' in css
    assert "main>section,.lesson{max-width:var(--lh-col);" in css
    assert "max-width:72ch" not in css, "no fixed narrow column left"
    printing = css[css.index("@media print"):]
    assert ".widths" in printing and ".toc" in printing
    assert "prefers-reduced-motion:reduce" in css and "forced-colors:active" in css


def test_one_style_one_script_and_coverage_still_full(tiny):
    contract, view, html = tiny
    assert html.count("<style>") == 1 and html.count("<script>") == 1
    rep = gc.check(view, html, contract=contract)
    assert rep["ok"] and rep["missing"] == 0 and rep["offline"]["external_references"] == 0


def test_extra_css_is_inlined_sorted_after_guide_css(tmp_path, monkeypatch):
    home = tmp_path / "guide_html"
    (home / "extra").mkdir(parents=True)
    for name in ("template.html", "guide.css", "guide.js"):
        shutil.copy2(GH / name, home / name)
    (home / "extra" / "b-second.css").write_text(".b-probe{color:red}\n", encoding="utf-8")
    (home / "extra" / "a-first.css").write_text(".a-probe{color:blue}\n", encoding="utf-8")
    (home / "extra" / "c-bad.css").write_text("@import 'https://example.com/x.css';\n", encoding="utf-8")
    (home / "extra" / "notes.txt").write_text(".txt-probe{}", encoding="utf-8")
    assert render.extra_css(home / "extra").count("/* extra/") == 2
    assert render.extra_css(tmp_path / "missing") == ""
    monkeypatch.setattr(render, "HERE", home)
    view = lv.learner_view(tiny_contract(), course_type="procedural")
    html = render.render_guide(view, engines={})
    style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    base = (GH / "guide.css").read_text(encoding="utf-8")
    assert style.startswith(base), "guide.css comes first, unchanged"
    assert style.index(".a-probe") < style.index(".b-probe")
    assert "example.com" not in html and ".txt-probe" not in html
    assert html.count("<style>") == 1


def test_page_style_is_guide_css_then_every_extra_css(tiny):
    _, _, html = tiny
    style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    expected = (GH / "guide.css").read_text(encoding="utf-8") + render.extra_css()
    assert style == expected


# ---------- browser checks (Chrome over file://) ----------

CONTRAST_JS = r"""(sels) => {
  const parse = c => {
    let m = c.match(/^rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; }
    m = c.match(/^color\(srgb\s+([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s\/]+/).filter(Boolean).map(Number); return {r: p[0] * 255, g: p[1] * 255, b: p[2] * 255, a: p.length > 3 ? p[3] : 1}; }
    return null;
  };
  const bg = el => { for (let n = el; n; n = n.parentElement) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0.5) return c; } return {r: 255, g: 255, b: 255, a: 1}; };
  const lum = c => [c.r, c.g, c.b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); })
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  return sels.map(sel => { const el = document.querySelector(sel); return [sel, el ? Math.round(ratio(parse(getComputedStyle(el).color), bg(el)) * 100) / 100 : null]; });
}"""
GUIDE_PAIRS = ["#toc .ts a.tl .tt", "#toc .ts a.tl .tn", "#toc .tu > .tr .tn", "#toc .tc", "#toc .tp",
               "#toc a.tl[aria-current] .tt", "#widths button[aria-pressed=\"true\"]", "#widths button[aria-pressed=\"false\"]",
               "#toc-all", ".bar .progress", "main .lesson .lh h3 .num", "main .lesson .lh h3 .ttl"]


@pytest.fixture(scope="module")
def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Python Playwright is not installed; browser checks not run")
    pw = sync_playwright().start()
    inst, why = None, []
    for exe in ([str(CHROME)] if CHROME.exists() else []) + [None]:
        try:
            inst = pw.chromium.launch(headless=True, executable_path=exe, args=["--allow-file-access-from-files"])
            break
        except Exception as exc:  # try the next browser
            why.append(str(exc).splitlines()[0][:160])
    if inst is None:
        pw.stop()
        pytest.skip("no Chromium could be launched: " + " | ".join(why))
    yield inst
    inst.close()
    pw.stop()


def _build(tmp_path_factory, slug):
    path = LP / "input" / slug / "study_package.json"
    if not path.exists():
        pytest.skip(f"{slug} contract not present")
    view = lv.learner_view(json.loads(path.read_text(encoding="utf-8")))
    out = tmp_path_factory.mktemp(slug) / "Study_Guide.html"
    out.write_text(render.render_guide(view), encoding="utf-8", newline="\n")
    return out, view


@pytest.fixture(scope="module")
def stats(tmp_path_factory):
    return _build(tmp_path_factory, "statistics")


@pytest.fixture(scope="module")
def python_guide(tmp_path_factory):
    return _build(tmp_path_factory, "python_zero_to_ml_ai")


def wait_until(pg, expr, timeout=5.0):
    """Poll an expression (the guide's CSP forbids eval, so Playwright's wait_for_function cannot run)."""
    import time
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pg.evaluate(expr):
            return
        pg.wait_for_timeout(100)
    raise AssertionError(f"timed out waiting for {expr}")


class Page:
    def __init__(self, browser, path, hash_="", **ctx):
        self.ctx = browser.new_context(viewport=ctx.pop("viewport", {"width": 1440, "height": 1000}), **ctx)
        self.page = self.ctx.new_page()
        self.errors, self.requests = [], []
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("request", lambda r: self.requests.append(r.url))
        self.url = Path(path).resolve().as_uri()
        self.page.goto(self.url + hash_, timeout=60000)
        self.page.wait_for_selector("#toc .tcn")

    def clean(self):
        assert self.errors == []
        assert [u for u in self.requests if not u.startswith("file:")] == []

    def lesson_width(self):
        return self.page.evaluate("Math.round(document.querySelector('main article.lesson').getBoundingClientRect().width)")


def test_width_toggle_persists_and_wide_is_the_default(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    assert pg.get_attribute("html", "data-width") == "wide"
    wide = p.lesson_width()
    pg.click('#widths button[data-w="full"]')
    assert pg.get_attribute("html", "data-width") == "full"
    assert pg.evaluate("localStorage.getItem('lh-width')") == "full"
    full = p.lesson_width()
    pg.reload()
    pg.wait_for_selector("#toc .tcn")
    assert pg.get_attribute("html", "data-width") == "full" and p.lesson_width() == full
    assert pg.get_attribute('#widths button[data-w="full"]', "aria-pressed") == "true"
    pg.click('#widths button[data-w="comfortable"]')
    comfortable = p.lesson_width()
    assert comfortable < wide < full and wide >= 1000 and comfortable <= 700
    p.clean()
    p.ctx.close()


def test_narrow_guide_keeps_long_paths_math_and_tables_readable(browser, tmp_path, tiny):
    _, _, html = tiny
    equation = "+".join(f"x_{{{i}}}" for i in range(40))
    prose = markdown.to_html(f"Compute ${equation}$ for the model at sources/{'checkpoint_' * 14}results.txt.")
    columns = [f"Measurement {i}" for i in range(1, 17)]
    table = markdown.to_html("\n".join("| " + " | ".join(row) + " |" for row in (
        columns, ["---"] * len(columns), ["15"] * len(columns),
    )))
    fixture = (
        f'<ol class="howto-steps" id="long-lesson"><li>{prose}</li></ol>'
        + table
        + '<div class="trap-cards"><div class="trap">'
        + f'{prose}</div></div>'
        + '<dl class="symbols"><div class="symrow">'
        + f"<dt>{'ConditionalProbability' * 4}</dt><dd>{prose}</dd></div></dl>"
    )
    path = tmp_path / "Study_Guide.html"
    path.write_text(html.replace("</article>", fixture + "</article>", 1), encoding="utf-8")
    p = Page(browser, path, "#long-lesson", viewport={"width": 320, "height": 740})
    assert p.page.evaluate("document.documentElement.scrollWidth") == 320
    assert p.page.locator("#long-lesson").bounding_box()["y"] >= p.page.locator(".bar").bounding_box()["height"]
    assert p.page.locator(".symbols dt").evaluate("el => el.scrollWidth === el.clientWidth && el.clientHeight > 40")
    for scroll_region in ("#long-lesson math", ".md-table", ".trap math", ".symbols dd math"):
        assert p.page.locator(scroll_region).evaluate("""el => {
            if (el.scrollWidth <= el.clientWidth) return false;
            el.scrollLeft = el.scrollWidth;
            return el.scrollLeft > 0;
        }""")
    p.clean()
    p.ctx.close()


def test_open_worked_solution_table_scrolls_within_narrow_guide(browser, tmp_path):
    contract = tiny_contract()
    step = contract["units"][0]["sections"][0]["worked_examples"][0]["steps"][0]
    step["reason"] = "See sources/" + "checkpoint_" * 20 + "results.txt."
    view = lv.learner_view(contract, course_type="language")
    path = tmp_path / "Study_Guide.html"
    path.write_text(render.render_guide(view), encoding="utf-8")
    p = Page(browser, path, viewport={"width": 320, "height": 740})
    solution = p.page.locator("details.solution").first
    assert solution.locator("table.steps").is_hidden()
    solution.locator("summary").click()
    assert solution.locator("table.steps").is_visible()
    assert p.page.evaluate("document.documentElement.scrollWidth") == 320
    assert solution.locator(".scroll").evaluate("""el => {
        el.scrollLeft = el.scrollWidth;
        return el.scrollWidth > el.clientWidth && el.scrollLeft > 0;
    }""")
    p.clean()
    p.ctx.close()


@pytest.mark.parametrize("width", (320, 390, 1440))
def test_keyboard_glossary_popup_stays_in_view_at_reading_edge(browser, tmp_path, tiny, width):
    _, _, html = tiny
    fixture = (
        '<p style="text-align:right"><button id="before-term">Previous control</button> '
        '<a class="gl" id="edge-term" href="#glossary-edge">Poisson</a></p>'
        '<dl id="glossary-edge"><dt>Poisson</dt><dd>A discrete model for counting events '
        'within a fixed interval when the events occur independently at a constant rate.</dd></dl>'
    )
    path = tmp_path / "Study_Guide.html"
    path.write_text(html.replace("</article>", fixture + "</article>", 1), encoding="utf-8")
    p = Page(browser, path, viewport={"width": width, "height": 740})
    pg = p.page
    pg.locator("#before-term").focus()
    pg.keyboard.press("Tab")
    assert pg.evaluate("document.activeElement.id") == "edge-term"
    pop = pg.locator("#pop")
    assert pop.is_visible() and "counting events" in pop.inner_text()
    assert pop.evaluate("el => el.getBoundingClientRect().right <= document.documentElement.clientWidth")
    assert pop.evaluate("el => el.scrollWidth === el.clientWidth")
    assert pg.evaluate("document.documentElement.scrollWidth") == width
    pg.keyboard.press("Escape")
    assert pop.is_hidden() and pg.evaluate("document.activeElement.id") == "edge-term"
    p.clean()
    p.ctx.close()


def test_units_collapse_by_mouse_and_keyboard_and_all_at_once(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    first = '#toc li.tu[data-unit="u1"]'
    btn = pg.locator(f"{first} > .tr > button.tx")
    assert btn.get_attribute("aria-expanded") == "true" and pg.locator(f"{first} > ol.ts").is_visible()
    btn.click()
    assert btn.get_attribute("aria-expanded") == "false" and pg.locator(f"{first} > ol.ts").is_hidden()
    btn.focus()
    pg.keyboard.press("Enter")
    assert btn.get_attribute("aria-expanded") == "true"
    pg.keyboard.press("Space")
    assert btn.get_attribute("aria-expanded") == "false"
    assert pg.inner_text("#toc-all") == "Collapse all"      # other units are still open
    pg.click("#toc-all")
    assert pg.locator('#toc .tx[aria-expanded="true"]').count() == 0 and pg.inner_text("#toc-all") == "Expand all"
    pg.click("#toc-all")
    assert pg.locator('#toc .tx[aria-expanded="false"]').count() == 0
    p.clean()
    p.ctx.close()


def test_filter_shows_matches_announces_them_and_escape_restores(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    pg.click("#toc li.tu[data-unit='u3'] > .tr > button.tx")         # a closed unit is restored afterwards
    pg.fill("#toc-q", "poisson")
    shown = pg.evaluate("[...document.querySelectorAll('#toc .ts a.tl')].filter(a => a.getClientRects().length).map(a => a.textContent)")
    assert shown and all("poisson" in t.lower() for t in shown)
    assert pg.inner_text("#toc-n") == f"{len(shown)} match" + ("" if len(shown) == 1 else "es")
    assert pg.locator("#toc-all").is_hidden()
    pg.fill("#toc-q", "zzzz-nothing")
    assert pg.inner_text("#toc-n") == "No lesson matches that filter."
    pg.focus("#toc-q")
    pg.keyboard.press("Escape")
    assert pg.input_value("#toc-q") == "" and pg.inner_text("#toc-n") == ""
    assert pg.get_attribute("#toc li.tu[data-unit='u3'] > .tr > button.tx", "aria-expanded") == "false"
    assert pg.get_attribute("#toc li.tu[data-unit='u2'] > .tr > button.tx", "aria-expanded") == "true"
    p.clean()
    p.ctx.close()


def test_current_section_is_highlighted_while_scrolling(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    for sid in ("s-2-3", "s-4-1", "s-1-2"):
        pg.evaluate(f"document.getElementById('{sid}').scrollIntoView({{block: 'start'}})")
        wait_until(pg, f"(document.querySelector('#toc [aria-current]') || {{}}).dataset?.sid === '{sid}'")
        assert pg.locator("#toc [aria-current]").count() == 1
        assert pg.get_attribute("#toc [aria-current]", "aria-current") == "location"
        unit = pg.evaluate("document.querySelector('#toc [aria-current]').closest('li.tu').dataset.unit")
        assert pg.locator("#toc li.tu.has-cur").count() == 1 and unit == "u" + sid.split("-")[1]
    pg.click("#toc a[data-sid='s-3-2']")
    assert pg.get_attribute("#toc a[data-sid='s-3-2']", "aria-current") == "location"
    assert pg.evaluate("location.hash") == "#s-3-2"
    p.clean()
    p.ctx.close()


def test_done_ticks_reuse_the_guide_progress_and_fill_the_unit_counts(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    total = pg.locator("#toc li.tu[data-unit='u1'] a[data-sid]").count()
    assert pg.inner_text("#toc li.tu[data-unit='u1'] .tcn") == f"0/{total}"
    pg.check("input[data-done='s-1-1']")
    assert "done" in pg.get_attribute("#toc a[data-sid='s-1-1']", "class")
    assert pg.inner_text("#toc li.tu[data-unit='u1'] .tcn") == f"1/{total}"
    keys = [k for k in pg.evaluate("Object.keys(localStorage).sort()") if k != "lh-theme"]
    assert keys == ["lh-done:" + pg.get_attribute("body", "data-course")], "one progress store, nothing new"
    pg.reload()
    pg.wait_for_selector("#toc .tcn")
    assert pg.inner_text("#toc li.tu[data-unit='u1'] .tcn") == f"1/{total}"
    for i in range(2, total + 1):
        pg.check(f"input[data-done='s-1-{i}']")
    assert "all-done" in pg.get_attribute("#toc li.tu[data-unit='u1']", "class")
    p.clean()
    p.ctx.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_both_themes_keep_text_contrast_and_visible_focus(browser, stats, theme):
    p = Page(browser, stats[0], "#s-2-2", color_scheme=theme)
    pg = p.page
    pg.wait_for_selector("#toc a.tl[aria-current]")
    pairs = dict(pg.evaluate(CONTRAST_JS, GUIDE_PAIRS))
    assert all(v is not None for v in pairs.values()), pairs
    low = {k: v for k, v in pairs.items() if v < 4.5}
    assert not low, low
    pg.focus("#toc-q")
    pg.keyboard.press("Tab")
    pg.keyboard.press("Tab")
    focused = pg.evaluate("(() => { const e = document.activeElement; const s = getComputedStyle(e);"
                          " return [e.className, e.matches(':focus-visible'), s.outlineStyle, parseFloat(s.outlineWidth)]; })()")
    assert focused[0] == "tx" and focused[1] and focused[2] == "solid" and focused[3] >= 2
    pg.screenshot(path=str(Path(stats[0]).with_name(f"g3-{theme}.png")))
    p.clean()
    p.ctx.close()


def test_reduced_motion_and_print(browser, stats):
    p = Page(browser, stats[0])
    pg = p.page
    assert pg.evaluate("getComputedStyle(document.querySelector('#toc .tx'), '::before').transitionDuration") != "0s"
    p.ctx.close()
    p = Page(browser, stats[0], reduced_motion="reduce")
    pg = p.page
    assert pg.evaluate("getComputedStyle(document.querySelector('#toc .tx'), '::before').transitionDuration") == "0s"
    pg.emulate_media(media="print")
    shown = pg.evaluate("['#toc', '.bar', '#widths'].map(s => getComputedStyle(document.querySelector(s)).display)")
    assert shown == ["none", "none", "none"]
    assert pg.evaluate("getComputedStyle(document.querySelector('main article.lesson')).maxWidth") == "none"
    p.clean()
    p.ctx.close()


def test_long_guides_keep_only_the_unit_being_read_open(browser, python_guide):
    path, view = python_guide
    lessons = sum(len(u["sections"]) for u in view["units"] + view["back"])
    assert lessons > 40
    p = Page(browser, path)
    pg = p.page
    opened = "[...document.querySelectorAll('#toc li.tu[data-unit] > .tr > .tx[aria-expanded=\"true\"]')].map(b => b.closest('li').dataset.unit)"
    assert pg.evaluate(opened) == [view["units"][0]["id"]]
    third = next(u for u in view["units"][2:] if len(u["sections"]) >= 2)
    sid = third["sections"][0]["id"]
    pg.evaluate(f"document.getElementById('{sid}').scrollIntoView({{block: 'start'}})")
    wait_until(pg, f"(document.querySelector('#toc [aria-current]') || {{}}).dataset?.sid === '{sid}'")
    assert pg.evaluate(opened) == [third["id"]]
    pg.click(f"#toc li.tu[data-unit='{third['id']}'] > .tr > button.tx")       # the reader closes it: it stays closed
    nxt = third["sections"][1]["id"]
    pg.evaluate(f"document.getElementById('{nxt}').scrollIntoView({{block: 'start'}})")
    wait_until(pg, f"document.querySelector('#toc [aria-current]')?.getAttribute('href') === '#{third['id']}'")
    assert pg.evaluate(opened) == []
    p.clean()
    p.ctx.close()
