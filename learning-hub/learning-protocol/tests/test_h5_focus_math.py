"""R16 H5: the lesson focus card ("Key points") renders its math as math and carries no stray highlight.

Luis saw a "Key points" card with raw "P(B)=Σ P(B|Ai)P(Ai)", "{A, A^c}" and one highlighted word: the
focus card of Statistics 1.4 (``render.Renderer.k_focus``). Two causes, two fixes:

* the contract's focus-card text (key_points, exam_notes, priority_rationale) wrote formulas without
  ``$...$``, so the existing math engine never saw them -- fixed in the source contracts;
* ``_TermMarker`` spent a glossary term's one highlight inside the card -- the card is now its own
  zone, so the term is highlighted where the lesson teaches it.

The coverage gate is unchanged; the last tests prove it still fails when a key point is dropped,
reworded, loses its math, or changes in the contract.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from tools import guide_coverage as gc
from tools.guide_html import learner_view as lv
from tools.guide_html import mathml, render

LP = Path(__file__).resolve().parents[1]
FOCUS_FIELDS = ("key_points", "exam_notes", "priority_rationale")
COURSES = ("statistics", "math_analysis")
# A formula written as plain text: a script on a one-letter base, a TeX command, a math-only symbol,
# a conditional bar inside P(...), or '=' glued to an operand. Checked outside $..$ only.
UNDELIMITED = re.compile(r"(?<![A-Za-z])[A-Za-z0-9)\]}]\^[A-Za-z0-9{(]"
                         r"|(?<![A-Za-z])[A-Za-z]_[A-Za-z0-9{]"
                         r"|\\[A-Za-z]{2,}"
                         r"|[\u03a3\u2211\u220f\u221a\u222a\u2229\u2264\u2265\u2260\u2248\u2208\u2205\u221e]"
                         r"|\b[A-Z]\([^()]*\|[^()]*\)"
                         r"|[A-Za-z0-9)\]]=[A-Za-z0-9(\-]")


def contract(course):
    return json.loads((LP / "input" / course / "study_package.json").read_text(encoding="utf-8"))


def focus_texts(pkg):
    for ui, u in enumerate(pkg.get("units", [])):
        for si, s in enumerate(u.get("sections", [])):
            for field in FOCUS_FIELDS:
                v = s.get(field)
                items = [(None, v)] if isinstance(v, str) else list(enumerate(v or []))
                for i, text in items:
                    if isinstance(text, str):
                        tail = "" if i is None else f"/{i}"
                        yield f"/units/{ui}/sections/{si}/{field}{tail}", text


def focus_card(fragment):
    m = re.search(r'<aside class="focus".*?</aside>', fragment, re.S)
    assert m, "the lesson has no focus card"
    return m.group(0)


def visible(html):
    """Text a reader sees: tags dropped, MathML (and its TeX annotation) dropped."""
    html = re.sub(r"<math\b.*?</math>", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", "", html)


@pytest.fixture(scope="module")
def stats_view():
    return lv.learner_view(contract("statistics"))


@pytest.mark.parametrize("course", COURSES)
def test_focus_card_text_delimits_every_formula(course):
    raw = [(p, t) for p, t in focus_texts(contract(course)) if UNDELIMITED.search(lv.MATH_SPAN.sub(" ", t))]
    assert raw == [], f"{len(raw)} focus-card entries carry math outside $..$, e.g. {raw[:3]}"


@pytest.mark.parametrize("course", COURSES)
def test_every_focus_card_formula_converts_to_mathml(course):
    spans = 0
    for ptr, text in focus_texts(contract(course)):
        for m in lv.MATH_SPAN.finditer(text):
            tex = next(g for g in m.groups() if g is not None)
            out = mathml.latex_to_mathml(tex, display=False)   # raises MathError on bad TeX
            assert out.startswith("<math") and "merror" not in out, (ptr, tex)
            spans += 1
    assert spans >= (40 if course == "statistics" else 15)


def test_statistics_bayes_key_points_render_as_math(stats_view):
    card = focus_card(render.render_section(stats_view, "s-1-4"))
    for k in (1, 2, 3):
        li = re.search(rf'<li class="item" data-atom="key_points/{k}">(.*?)</li>', card, re.S).group(1)
        assert "<math" in li, (k, li[:200])
    text = visible(card)
    for raw in ("\u03a3 P(", "A^c", "|Ai", "{A, A", "\\sum", "$"):
        assert raw not in text, (raw, text[:400])
    assert '<code class="tex">' not in card, "a formula fell back to escaped TeX"


def test_focus_card_spends_no_glossary_highlight_and_the_lesson_keeps_it(stats_view):
    frag = render.render_section(stats_view, "s-1-4")
    card = focus_card(frag)
    assert "<mark" not in card, re.findall(r"<mark>(.*?)</mark>", card)
    body = frag.replace(card, "")
    marked = {t.casefold() for t in re.findall(r"<mark>(.*?)</mark>", body)}
    assert {"likelihood", "law of total probability"} <= marked, marked


# ---------- the coverage gate is not weaker ----------

@pytest.fixture(scope="module")
def stats_guide(stats_view):
    page = render.render_guide(copy.deepcopy(stats_view))
    return stats_view, page


def _key_point_li(page, k=1):
    art = re.search(r'<article class="lesson" id="s-1-4".*?</article>', page, re.S).group(0)
    li = re.search(rf'<li class="item" data-atom="key_points/{k}">.*?</li>', art, re.S).group(0)
    return art, li


def _mutate(page, change):
    art, li = _key_point_li(page)
    return page.replace(art, art.replace(li, change(li)), 1)


def test_rebuilt_statistics_guide_passes_the_gate(stats_guide):
    view, page = stats_guide
    rep = gc.check(view, page, contract=contract("statistics"))
    assert rep["ok"], {k: rep[k] for k in ("missing", "mismatched", "missing_ids", "mismatched_ids")}


def test_gate_fails_when_a_key_point_is_dropped(stats_guide):
    view, page = stats_guide
    rep = gc.check(view, _mutate(page, lambda li: ""), contract=contract("statistics"))
    assert not rep["ok"] and "/units/0/sections/3/key_points/1" in rep["missing_ids"]


def test_gate_fails_when_a_key_point_is_reworded(stats_guide):
    view, page = stats_guide
    bad = _mutate(page, lambda li: li.replace("Law of total probability", "Law of large numbers"))
    rep = gc.check(view, bad, contract=contract("statistics"))
    assert not rep["ok"] and "/units/0/sections/3/key_points/1" in rep["mismatched_ids"]


def test_gate_fails_when_a_key_point_loses_its_math(stats_guide):
    view, page = stats_guide
    bad = _mutate(page, lambda li: re.sub(r"<math\b.*?</math>", "P(B)=\u03a3 P(B|Ai)P(Ai)", li, flags=re.S))
    assert bad != page
    rep = gc.check(view, bad, contract=contract("statistics"))
    assert not rep["ok"] and "/units/0/sections/3/key_points/1" in rep["mismatched_ids"]


def test_gate_fails_when_the_contract_key_point_changes(stats_guide):
    view, page = stats_guide
    changed = contract("statistics")
    changed["units"][0]["sections"][3]["key_points"][1] += " Extra claim."
    rep = gc.check(view, page, contract=changed)
    assert not rep["ok"] and rep["contract"]["changed_count"] >= 1
    assert "/units/0/sections/3/key_points/1" in rep["contract"]["changed"]
