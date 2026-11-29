"""German reader chrome for the R15 reading layout (G3's labels, added by G7).

Static: every label the guide script and template translate through T() has a German entry, and the
seven G3 labels are there. Browser: in a real German guide, "Labels: Deutsch" switches the contents
pane, the filter announcement and the width switch to German and back, with 0 console errors and
0 non-file requests.
"""

import json
import re
from pathlib import Path

import pytest

from tools.guide_html import render
from tools.guide_html import learner_view as lv
from tools.guide_html.kinds.chrome_de import CHROME_DE
from tests.test_guide_layout import Page, browser, wait_until  # noqa: F401  (browser is a fixture)

LP = Path(__file__).resolve().parents[1]
GH = LP / "tools" / "guide_html"

G3_LABELS = {
    "Collapse all": "Alle zuklappen", "Expand all": "Alle aufklappen",
    "Comfortable": "Schmal", "Wide": "Breit", "Full": "Volle Breite",
    "match": "Treffer", "matches": "Treffer",
    "No lesson matches that filter.": "Keine Lektion passt zu diesem Filter.",
}


def test_the_g3_layout_labels_have_german_text():
    for en, de in G3_LABELS.items():
        assert CHROME_DE.get(en) == de, en
    assert all(isinstance(v, str) and v.strip() for v in CHROME_DE.values())


def test_every_label_the_guide_translates_has_a_german_entry():
    js = (GH / "guide.js").read_text(encoding="utf-8")
    literals = set(re.findall(r'\bT\("([^"]+)"\)', js))
    literals |= set(re.findall(r'T\(hits === 1 \? "([^"]+)" : "([^"]+)"\)', js)[0])
    literals |= set(re.findall(r'var label = units\.some\(isOpen\) \? "([^"]+)" : "([^"]+)";', js)[0])
    tpl = (GH / "template.html").read_text(encoding="utf-8")
    widths = re.search(r'<div class="widths".*?</div>', tpl, re.S).group(0)
    literals |= set(re.findall(r'aria-pressed="\w+">([^<]+)</button>', widths))
    assert {"Collapse all", "Expand all", "Comfortable", "Wide", "Full", "match", "matches",
            "No lesson matches that filter."} <= literals, "the parse found G3's labels"
    missing = sorted(s for s in literals if s not in CHROME_DE)
    assert missing == [], f"labels with no German entry: {missing}"


@pytest.fixture(scope="module")
def german_guide(tmp_path_factory):
    path = LP / "input" / "german_a1" / "study_package.json"
    if not path.exists():
        pytest.skip("german_a1 contract not present")
    view = lv.learner_view(json.loads(path.read_text(encoding="utf-8")))
    html = render.render_guide(view)
    assert 'id="lh-chrome"' in html, "a language guide embeds the German chrome map"
    payload = re.search(r'<script type="application/json" id="lh-chrome" data-lang="de">(.*?)</script>', html, re.S)
    embedded = json.loads(payload.group(1).replace("<\\/", "</"))
    for en, de in G3_LABELS.items():
        assert embedded.get(en) == de, en
    out = tmp_path_factory.mktemp("german_a1") / "Study_Guide.html"
    out.write_text(html, encoding="utf-8", newline="\n")
    return out


def _texts(pg):
    return pg.evaluate("""() => ({
      all: document.querySelector('#toc-all').textContent.trim(),
      widths: [...document.querySelectorAll('#widths button')].map(b => b.textContent.trim()),
      note: (document.querySelector('#toc-n') || {}).textContent || '',
      chrome: document.querySelector('#chrome').textContent.trim()})""")


def test_labels_deutsch_switches_the_layout_chrome_and_back(browser, german_guide):  # noqa: F811
    p = Page(browser, german_guide)
    pg = p.page
    t = _texts(pg)
    assert t["chrome"] == "Labels: English"
    assert t["all"] in ("Collapse all", "Expand all")
    assert t["widths"] == ["Comfortable", "Wide", "Full"]
    pg.click("#chrome")
    t = _texts(pg)
    assert t["chrome"] == "Beschriftung: Deutsch"
    assert t["all"] in ("Alle zuklappen", "Alle aufklappen")
    assert t["widths"] == ["Schmal", "Breit", "Volle Breite"]
    before = t["all"]
    pg.click("#toc-all")
    wait_until(pg, f"document.querySelector('#toc-all').textContent.trim() !== {json.dumps(before)}")
    assert _texts(pg)["all"] in ("Alle zuklappen", "Alle aufklappen")
    pg.fill("#toc-q", "zzqqxxjj")
    wait_until(pg, "document.querySelector('#toc-n').textContent.trim().length > 0")
    assert _texts(pg)["note"].strip() == "Keine Lektion passt zu diesem Filter."
    first = pg.evaluate("document.querySelector('#toc a[data-sid] .tt, #toc a[data-sid]').textContent.trim()")
    word = max(re.findall(r"[A-Za-zÄÖÜäöüß]{4,}", first) or ["Unit"], key=len)
    pg.fill("#toc-q", word)
    wait_until(pg, "/Treffer$/.test(document.querySelector('#toc-n').textContent.trim())")
    assert re.fullmatch(r"\d+ Treffer", _texts(pg)["note"].strip())
    pg.reload()
    pg.wait_for_selector("#toc .tcn")
    assert _texts(pg)["widths"] == ["Schmal", "Breit", "Volle Breite"], "the label choice is remembered"
    pg.set_viewport_size({"width": 390, "height": 844})
    assert pg.evaluate("document.documentElement.scrollWidth") == 390
    pg.locator("#toc a[data-sid]:visible").first.click()
    assert pg.evaluate("""() => document.activeElement.getBoundingClientRect().top
        >= document.querySelector('.bar').getBoundingClientRect().bottom""")
    pg.click("#chrome")
    t = _texts(pg)
    assert t["chrome"] == "Labels: English" and t["widths"] == ["Comfortable", "Wide", "Full"]
    assert t["all"] in ("Collapse all", "Expand all")
    p.clean()
    p.ctx.close()
