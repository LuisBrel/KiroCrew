"""Golden study guides: one small real excerpt per course type renders at 100 % coverage (B3).

Each ``tests/fixtures/golden/<type>/`` holds ``study_package.json`` (a verbatim excerpt of a real
contract), ``expected_atoms.json`` (atom ids and counts) and ``expected_outline.txt`` (the heading
skeleton).  Every fixture must also pass the offline HTML checks of the audit (pipelines.md §5.3):
no external reference, dark and light variables, every <svg> with <title> and role="img", a size
bound.  Refresh the snapshots after an intended change with ``GOLDEN_UPDATE=1``.
"""

import json
import os
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tools import guide_coverage as gc
from tools.guide_html import kinds, render
from tools.guide_html import learner_view as lv
from tools.guide_html.kinds import levels

LP = Path(__file__).resolve().parents[1]
GOLD = LP / "tests" / "fixtures" / "golden"
FIXTURES = ("procedural-math", "procedural-stats", "hybrid-programming", "hybrid-cv", "language-german", "conceptual")
SIZE_BOUND = 700_000          # bytes per fixture page (the largest, language-german, is ~0.4 MB)
UPDATE = os.environ.get("GOLDEN_UPDATE") == "1"

# A marker each course-type view must put in its own fixture (and that the others need not have).
VIEW_MARKERS = {
    "procedural-math": ['class="tbl role-steps steps-table"', 'class="formula fcard"', 'class="reveal-steps"',
                        'caution trap-cards role-mistake', '<span class="sym"'],
    "procedural-stats": ['class="formula fcard"', 'class="symlegend"', 'class="reveal-steps"', 'trap-cards'],
    "hybrid-programming": ['class="lab lab-drill"', 'class="ls-predict"', 'class="ls-run"', 'class="ls-compare"',
                           "v-ms", '"id": "master"'],
    "hybrid-cv": ['class="visual fig"', 'class="fignum"', 'class="figkind"', 'class="zoom"', 'class="readfig"',
                  'data-kind="camera"', 'data-kind="matrix"', 'data-kind="sampling_grid"', 'data-kind="plot"'],
    "language-german": ['class="vcard g-', 'class="art art-', 'class="ventry"', 'id="lh-chrome"', 'lang="de"',
                        '"id": "grammar"', "v-gr paradigm"],
    "conceptual": ['class="tbl compare"', 'th scope="row"', 'caution argmap', 'class="arrow"'],
}


def load(name):
    return json.loads((GOLD / name / "study_package.json").read_text(encoding="utf-8"))


def build(name, engines=None):
    contract = load(name)
    view = lv.learner_view(contract)
    return contract, view, render.render_guide(view, engines=engines)


class _Outline(HTMLParser):
    """Heading skeleton: h1-h4 text plus one line per lesson and part, whitespace collapsed."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.cur, self.depth, self.in_main = [], None, 0, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main":
            self.in_main = True
        if not self.in_main:
            return
        if tag in ("svg", "script", "style", "math"):
            self.depth += 1
        if tag == "article":
            self.lines.append(f"lesson {a.get('id')}")
        elif tag == "section" and (a.get("class") or "").split()[:1] in (["unit"], ["part"]):
            self.lines.append(f"{(a.get('class') or '').split()[0]} {a.get('id')}")
        elif tag in ("h1", "h2", "h3", "h4") and not self.depth:
            self.cur = [tag, []]

    def handle_endtag(self, tag):
        if tag in ("svg", "script", "style", "math") and self.depth:
            self.depth -= 1
        if self.cur and tag == self.cur[0]:
            text = " ".join("".join(self.cur[1]).split())
            self.lines.append(f"{tag} {text}")
            self.cur = None
        if tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.cur is not None and not self.depth:
            self.cur[1].append(data)


def outline(html: str) -> str:
    p = _Outline()
    p.feed(html)
    return "\n".join(p.lines) + "\n"


def atom_summary(view) -> dict:
    ids = lv.atoms(view)
    return {"count": len(ids), "by_field": dict(sorted(Counter(lv.field_pattern(a) for a in ids).items())),
            "atoms": ids}


def _write(path: Path, text: str):
    path.write_text(text, encoding="utf-8", newline="\n")


def test_the_six_course_type_fixtures_exist():
    found = sorted(p.name for p in GOLD.iterdir() if p.is_dir())
    assert found == sorted(FIXTURES)
    for name in FIXTURES:
        for f in ("study_package.json", "expected_atoms.json", "expected_outline.txt"):
            assert (GOLD / name / f).is_file() or UPDATE, f"{name}/{f}"


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_renders_at_full_coverage_and_matches_its_snapshots(name):
    contract, view, html = build(name)
    rep = gc.check(view, html, contract=contract)
    assert rep["ok"], (rep["missing_ids"][:5], rep["mismatched_ids"][:5], rep["contract"]["unaccounted"][:5])
    assert rep["missing"] == rep["mismatched"] == 0 and rep["rendered"] == rep["atoms"] > 0
    assert rep["contract"]["unaccounted_count"] == rep["contract"]["changed_count"] == 0
    summary, skeleton = atom_summary(view), outline(html)
    if UPDATE:
        _write(GOLD / name / "expected_atoms.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
        _write(GOLD / name / "expected_outline.txt", skeleton)
        pytest.skip("snapshots written")
    expected = json.loads((GOLD / name / "expected_atoms.json").read_text(encoding="utf-8"))
    assert summary["count"] == expected["count"] and summary["by_field"] == expected["by_field"]
    assert summary["atoms"] == expected["atoms"]
    assert skeleton == (GOLD / name / "expected_outline.txt").read_text(encoding="utf-8")


def _vars(css: str, rx: str) -> set:
    m = re.search(rx, css, re.S)
    assert m, rx
    return set(re.findall(r"(--lh-[\w-]+)\s*:", m.group(1)))


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_page_passes_the_offline_html_checks(name):
    _, _, html = build(name)
    assert len(html.encode("utf-8")) < SIZE_BOUND
    assert f'content="{render.CSP}"' in html
    assert not re.search(r"<link\b", html, re.I) and not re.search(r"<script\b[^>]*\bsrc\s*=", html, re.I)
    assert not re.search(r"\s(?:src|xlink:href|action|poster)\s*=", html, re.I)
    hrefs = re.findall(r"\shref\s*=\s*[\"']([^\"']*)", html, re.I)
    assert hrefs and all(h.startswith("#") for h in hrefs), [h for h in hrefs if not h.startswith("#")][:5]
    assert gc.parse_guide(html).external == 0
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    light = _vars(css, r":root\{(.*?)\}")
    dark_auto = _vars(css, r"@media \(prefers-color-scheme:dark\)\{:root:not\(\[data-theme=\"light\"\]\)\{(.*?)\}\}")
    dark_set = _vars(css, r":root\[data-theme=\"dark\"\]\{(.*?)\}")
    assert len(light) >= 15 and light == dark_auto == dark_set
    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", html, re.S)
    for svg in svgs:
        head = svg[:svg.index(">") + 1]
        assert 'role="img"' in head and "<title" in svg, head[:120]
    if name in ("hybrid-cv", "hybrid-programming", "language-german"):
        assert svgs, "the fixture's authored diagrams render as inline SVG"


@pytest.mark.parametrize("name", FIXTURES)
def test_course_type_view_is_applied(name):
    _, _, html = build(name)
    main = html[html.index("<main"):]
    for marker in VIEW_MARKERS[name]:
        assert marker in main, f"{name}: {marker!r}"


def test_views_can_be_switched_off_and_coverage_does_not_depend_on_them(monkeypatch):
    monkeypatch.setenv("GUIDE_HTML_VIEWS", "none")
    assert not kinds.enabled()
    for name in ("language-german", "hybrid-programming", "conceptual"):
        contract, view, html = build(name)
        main = html[html.index("<main"):]
        assert 'class="vcard' not in main and "lab-drill" not in main and "argmap" not in main
        assert gc.check(view, html, contract=contract)["ok"]


def test_views_survive_engines_switched_off():
    for name in FIXTURES:
        contract, view, html = build(name, engines={})
        assert gc.check(view, html, contract=contract)["ok"], name


def test_programming_lab_reads_predict_run_compare_in_that_order():
    _, _, html = build("hybrid-programming")
    lab = html[html.index('class="lab lab-drill"'):]
    lab = lab[:lab.index("</ol>")]
    order = [lab.index(f'class="ls-{k}"') for k in ("read", "predict", "run", "compare")]
    assert order == sorted(order)
    compare = lab[order[-1]:]
    assert '<details class="answer"><summary>Expected output</summary>' in compare
    assert "Hello, Ada!" in compare and "Hello, Ada!" not in lab[:order[-1]], "expected output stays folded"


def test_german_cards_colour_the_article_and_hide_provenance():
    _, view, html = build("language-german")
    main = html[html.index("<main"):html.index('id="appendix"')]
    assert re.search(r'<span class="art art-m">der</span> Abend', main)
    for noise in ("Dictionary transcription", "rev. 10", "source details are retained", "wiktionary.org"):
        assert noise not in main
    assert 'lang="de"' in main and '<html lang="en"' in html
    chrome = json.loads(re.search(r'id="lh-chrome" data-lang="de">(.*?)</script>', html, re.S).group(1))
    assert chrome["Why it matters"] == "Warum es wichtig ist" and chrome["Vocabulary"] == "Wortschatz"


def test_german_programme_renders_one_file_per_level_plus_an_index(tmp_path):
    contract = load("language-german")
    parts = levels.split_program(contract)
    assert [p.name for p in parts] == ["index", "A1", "A2"]
    split = levels.check_split(contract, parts)
    assert split["ok"] and split["missing"] == split["changed"] == 0 and split["covered"] == split["text_leaves"]
    man = levels.render_program(contract, tmp_path)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert {"index.html", "A1.html", "A2.html", "levels.json"} <= set(names)
    total = 0
    for f in man["files"]:
        part = json.loads(Path(f["contract"]).read_text(encoding="utf-8"))
        html = Path(f["html"]).read_text(encoding="utf-8")
        view = lv.learner_view(part)
        rep = gc.check(view, html, contract=part)
        assert rep["ok"] and rep["missing"] == 0, (f["name"], rep["missing_ids"][:5])
        total += rep["atoms"]
        links = re.findall(r'\shref="([^"#][^"]*)"', html)
        assert links and all(re.fullmatch(r"(?:index|A1|A2)\.html(?:#[\w-]+)?", h) for h in links), links[:5]
    assert total >= split["text_leaves"]
    index = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'class="levels"' in index and 'class="companion"' in index
    assert re.search(r'href="A1\.html#r\d+-s\d+"', index), "the grammar companion links into the level files"
    a1 = (tmp_path / "A1.html").read_text(encoding="utf-8")
    assert 'aria-current="page">A1<' in a1 and "Erste Kontakte" in a1 and "Alltag und Vergangenheit" not in a1


def test_level_of_an_entry():
    assert levels.item_level({"title": "A1 - Erste Kontakte"}) == "A1"
    assert levels.item_level({"title": "B2 grammar: complete domain reference"}) == "B2"
    assert levels.item_level({"level": "A2", "title": "Keep the verb second"}) == "A2"
    assert levels.item_level({"term": "Hallo", "unit": "A1"}) == "A1"
    assert levels.item_level({"title": "Learning System, Placement"}) is None


def test_registry_override_still_wins_over_a_view_and_unregister_restores_it():
    calls = []
    kinds.register("records", lambda b, ctx: calls.append(1) or "")
    try:
        _, _, html = build("language-german")
        assert calls and 'class="vcard' not in html[html.index("<main"):]
    finally:
        kinds.unregister("records")
    assert getattr(kinds.get("records"), "views", None) == "records"
    _, _, html = build("language-german")
    assert 'class="vcard' in html[html.index("<main"):]
