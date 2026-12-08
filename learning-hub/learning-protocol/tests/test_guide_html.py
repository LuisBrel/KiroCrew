"""F3 renderer: one offline file, light/dark, answers in <details> under their question."""

import copy
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tests.test_learner_view import tiny_contract
from tools import guide_coverage as gc
from tools.guide_html import kinds, render
from tools.guide_html import learner_view as lv

LP = Path(__file__).resolve().parents[1]
VOID = {"br", "hr", "img", "input", "meta", "link", "wbr", "col", "source"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self.text = tag, dict(attrs), parent, [], ""

    def cls(self):
        return (self.attrs.get("class") or "").split()

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def all_text(self):
        return self.text + "".join(c.all_text() for c in self.children)


class Tree(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("#root", {}, None)
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.text += data


@pytest.fixture(scope="module")
def page():
    contract = tiny_contract()
    view = lv.learner_view(contract, course_type="procedural")
    return contract, view, render.render_guide(view, engines={})


def test_one_self_contained_file_with_no_external_resources(page):
    _, _, html = page
    assert html.startswith("<!doctype html>")
    assert "{{" not in html, "every template placeholder is filled"
    assert not re.search(r"<link\b", html, re.I)
    assert not re.search(r"<script\b[^>]*\bsrc\s*=", html, re.I)
    assert not re.search(r"\s(?:src|xlink:href|action|poster)\s*=", html, re.I)
    hrefs = re.findall(r"\shref\s*=\s*[\"']([^\"']*)", html, re.I)
    assert hrefs and all(h.startswith("#") for h in hrefs)
    assert f'content="{render.CSP}"' in html
    assert render.CSP == "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
    assert html.count("<style>") == 1 and html.count("<script>") == 1


def _vars(block: str) -> set:
    return set(re.findall(r"(--lh-[\w-]+)\s*:", block))


def test_dark_and_light_variables_are_both_defined():
    css = (LP / "tools" / "guide_html" / "guide.css").read_text(encoding="utf-8")
    light = re.search(r":root\{(.*?)\}", css, re.S).group(1)
    dark_auto = re.search(r"@media \(prefers-color-scheme:dark\)\{:root:not\(\[data-theme=\"light\"\]\)\{(.*?)\}\}", css, re.S)
    dark_set = re.search(r":root\[data-theme=\"dark\"\]\{(.*?)\}", css, re.S)
    assert dark_auto and dark_set
    names = _vars(light)
    assert len(names) >= 15
    assert names == _vars(dark_auto.group(1)) == _vars(dark_set.group(1))
    assert "@media print" in css and "prefers-reduced-motion" in css


def test_answers_and_hints_render_inside_details_under_their_question(page):
    _, view, html = page
    tree = Tree(html).root
    qas = [n for n in tree.walk() if n.tag == "div" and "qa" in n.cls()]
    assert len(qas) >= 4
    for qa in qas:
        kids = [c for c in qa.children if c.tag in ("div", "details", "p", "ol")]
        assert kids[0].tag == "div" and "qline" in kids[0].cls(), "the question comes first"
        answers = [c for c in qa.children if c.tag == "details" and "answer" in c.cls()]
        assert len(answers) == 1, "one answer block, a direct child of its question"
        summary = answers[0].children[0]
        assert summary.tag == "summary" and summary.all_text() == "Answer"
        assert "open" not in answers[0].attrs
    p1 = next(q for q in qas if "P-1" in q.all_text())
    hint = next(c for c in p1.children if c.tag == "details" and "hint" in c.cls())
    assert "Look at n = 1." in hint.all_text()
    ans = next(c for c in p1.children if c.tag == "details" and "answer" in c.cls())
    assert any(n.attrs.get("data-atom") == "practice_problems/0/answer" for n in ans.walk())


def test_focus_box_glossary_first_use_and_appendix(page):
    _, _, html = page
    assert html.count('<aside class="focus"') == 2, "one focus box per lesson"
    assert html.count('prio prio-high') == 1, "only 1.1 has a priority"
    assert len(re.findall(r'<a class="gl" href="#g-sequence-0">', html)) == 1, "first use only"
    assert '<section class="appendix" id="appendix"><details class="app">' in html
    tree = Tree(html).root
    main = next(n for n in tree.walk() if n.tag == "main")
    appendix = next(n for n in main.walk() if n.attrs.get("id") == "appendix")
    assert "The tutor asks one question" in appendix.all_text()
    lessons = [n for n in main.walk() if n.tag == "article"]
    assert all("The tutor asks one question" not in a.all_text() for a in lessons)
    assert 'id="theme"' in html and 'id="print"' in html


def test_render_section_is_a_fragment_for_the_gui(page):
    _, view, _ = page
    frag = render.render_section(view, "s-1-1", engines={})
    assert frag.startswith('<article class="lesson" id="s-1-1" data-ap="/units/0/sections/0">')
    assert "<html" not in frag and "Sequences" in frag
    g = gc.parse_guide(frag)
    assert lv.atom_texts(view)["/units/0/sections/0/summary"] in g.direct["/units/0/sections/0/summary"]
    with pytest.raises(KeyError):
        render.render_section(view, "nope", engines={})



class _Raising:
    def __getattr__(self, name):
        def boom(*a, **k):
            raise RuntimeError("engine failure")
        return boom


class _Evil:
    @staticmethod
    def to_html(text):
        return '<p>x<img src="https://evil.example/p.png" onerror="alert(1)"></p><script>alert(1)</script>'

    @staticmethod
    def highlight(code, lang):
        return '<a href="https://evil.example">x</a>'

    @staticmethod
    def latex_to_mathml(tex, display=False):
        return '<math><mi>x</mi></math><iframe src="https://evil.example"></iframe>'

    @staticmethod
    def render(spec):
        return '<svg><image href="https://evil.example/i.png"/><script>alert(1)</script></svg>'


def _md_contract():
    c = tiny_contract()
    c["units"][0]["sections"][0]["summary"] = "Use **bold** words and `code` here; also $x^2$ and 0.1*0+0.3*1."
    c["units"][0]["sections"][0]["execution_labs"] = [{"title": "Run", "code": "print('hi')\n", "prediction": "What prints?",
                                                       "expected_stdout": "hi\n"}]
    return c


@pytest.mark.parametrize("engines", [{}, {n: _Raising() for n in ("markdown", "mathml", "codefmt", "svg")},
                                     {n: _Evil() for n in ("markdown", "mathml", "codefmt", "svg")}],
                         ids=["absent", "raising", "unsafe"])
def test_missing_failing_or_unsafe_engines_fall_back_to_escaped_text(engines):
    contract = _md_contract()
    view = lv.learner_view(contract, course_type=None)
    html = render.render_guide(view, engines=engines)
    assert "evil.example" not in html and "onerror" not in html and "<iframe" not in html
    assert html.count("<script>") == 1, "only the guide's own inline script"
    assert "Use **bold** words" in html or "Use <strong>bold</strong>" in html
    rep = gc.check(view, html, contract=contract)
    assert rep["ok"], (rep["missing_ids"], rep["mismatched_ids"])


def test_external_links_from_engines_become_visible_text():
    out = render._neutralize_links('see <a href="https://docs.python.org/3/">the docs</a> and <a href="#x">here</a>')
    assert 'href="https' not in out and "https://docs.python.org/3/" in out and 'href="#x"' in out
    assert render._safe('<p><img src="x"></p>') is None
    assert render._safe('<a href="https://x/">x</a>') is None
    assert render._safe('<a href=https://x/>x</a>') is None
    assert render._safe('<p onclick="noop()">x</p>') is None
    assert "https://x/" in render._safe('<a href="https://x/">x</a>', allow_links=True)
    assert render._safe_svg('<svg><path marker-end="url(#a)"/><use href="#b"/></svg>') is not None
    assert render._safe_svg('<svg><use href="https://x/y"/></svg>') is None


def test_escaped_code_examples_do_not_trip_attribute_safety_checks():
    snippet = '<p>Assign <code>const one = 1</code> and load <code>&lt;script src="app.js"&gt;</code>.</p>'
    assert render._safe(snippet) == snippet


def test_kind_registry_override_keeps_coverage(page):
    contract, view, _ = page
    seen = []

    def focus(block, ctx):
        seen.append(block["kind"])
        return '<aside class="focus custom">' + ctx.blocks(block["data"].get("children")) + \
            ctx.leaf(block["data"].get("priority"), "span") + "</aside>"
    kinds.register("focus", focus)
    try:
        html = render.render_guide(copy.deepcopy(view), engines={})
    finally:
        kinds.unregister("focus")
    assert seen and 'class="focus custom"' in html
    assert gc.check(view, html, contract=contract)["ok"]
    assert "focus" not in kinds.registered()


def test_real_contract_renders_and_passes_the_gate():
    path = LP / "input" / "math_analysis" / "study_package.json"
    if not path.exists():
        pytest.skip("math_analysis contract not present")
    contract = json.loads(path.read_text(encoding="utf-8"))
    view = lv.learner_view(contract, course_type=None)
    html = render.render_guide(view, engines={})
    rep = gc.check(view, html, contract=contract)
    assert rep["ok"] and rep["missing"] == 0 and rep["contract"]["unaccounted_count"] == 0
    assert rep["offline"]["external_references"] == 0
    assert "Revision Companion" not in html and "Assessment Companion" not in html
