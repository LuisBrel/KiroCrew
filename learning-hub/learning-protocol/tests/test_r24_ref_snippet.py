"""R24 A1: a cross-reference snippet is never empty.

A repeated text is shown as a snippet of its opening words ("↗ “…” as in 3.4"), made by
``learner_view._short``. When the FIRST word was longer than the 22-character limit (a formula, a URL,
a file path, "Singular/mass/collective"), ``_short`` returned only the ellipsis, so the guide showed
``“ …” as in 3.4`` (R21 M1: statistics glossary entry 9). The published learner views held 8,901 such
empty snippets in 8 courses.

Now a long first word is cut at the limit, except a formula, which is kept whole so the guide draws it as
math (a cut formula cannot be drawn, and the scorecard's math_delimited row fails a raw one); a $..$ span
is never split anywhere in a snippet. Each test below failed before the fix (red) and passes after it.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from tools.course_factory import quality
from tools.guide_html import learner_view as lv
from tools.guide_html import render

LP = Path(__file__).resolve().parents[1]
ELLIPSIS = "\u2026"
# the statistics refs whose snippet was empty (R24 A1 scan of the published learner view)
STATS_EMPTY = ("/units/3/sections/1/worked_examples/1/knowns/0", "/units/3/sections/2/worked_examples/2/knowns/1",
               "/glossary/7/definition", "/glossary/9/definition", "/glossary/14/definition",
               "/glossary/26/definition", "/glossary/41/definition", "/glossary/70/definition")


def contract(course):
    return json.loads((LP / "input" / course / "study_package.json").read_text(encoding="utf-8"))


def walk(v):
    if isinstance(v, dict):
        yield v
        for x in v.values():
            yield from walk(x)
    elif isinstance(v, list):
        for x in v:
            yield from walk(x)


def refs(view):
    return {b["atom"]: b for b in walk(view) if b.get("kind") == "ref" and b.get("atom")}


def empty(short):
    return not short.replace(ELLIPSIS, "").strip()


# ---------- _short ----------

def test_long_first_word_is_cut_at_the_limit_not_dropped():
    assert lv._short("https://docs.python.org/3/library/functions.html") == "https://docs.python.or" + ELLIPSIS


def test_first_word_of_exactly_the_limit_is_kept():
    assert lv._short("abcdefghijklmnopqrstuv and more") == "abcdefghijklmnopqrstuv " + ELLIPSIS


def test_formula_first_word_is_kept_whole():
    text = "Var(X)=E[(X-E[X])^2]=E[X^2]-E[X]^2, the spread of X around its mean"
    assert lv._short(text) == "Var(X)=E[(X-E[X])^2]=E[X^2]-E[X]^2, " + ELLIPSIS


def test_first_dollar_span_with_spaces_is_kept_whole():
    span = "$\\binom{n}{n_1,\\dots,n_k}=\\dfrac{n!}{n_1!\\,n_2!\\cdots n_k!}$"
    assert lv._short(span + " counts the ways") == span + " " + ELLIPSIS


def test_a_later_dollar_span_is_never_split():
    # before: "The mean is $n (1 - p) …" -- an unpaired $ that no reader can draw
    assert lv._short("The mean is $n (1 - p) / p$ for this case") == "The mean is " + ELLIPSIS


def test_long_lesson_title_place_is_cut_not_dropped():
    assert lv._place("Unit 2 \u203a \u00dcberblicksdarstellungsverfahrensbeschreibungen") == \
        "\u00dcberblicksdarstellungsverfah" + ELLIPSIS


def test_ordinary_snippets_keep_their_words():
    assert lv._short("The count of successes in n trials") == "The count of successes " + ELLIPSIS
    assert lv._short("Short text") == "Short text"


# ---------- statistics (R21 M1) ----------

@pytest.fixture(scope="module")
def stats():
    c = contract("statistics")
    view = lv.learner_view(c)
    return c, view, render.render_guide(copy.deepcopy(view))


def test_statistics_snippets_are_not_empty(stats):
    _, view, _ = stats
    r = refs(view)
    shorts = {a: r[a]["data"]["short"] for a in STATS_EMPTY}
    assert not [a for a, s in shorts.items() if empty(s)], shorts
    assert all(s.count("$") % 2 == 0 for s in shorts.values()), shorts
    assert shorts["/glossary/9/definition"] == "f_{X|Y}(x|y)=f_{X,Y}(x,y)/f_Y(y), " + ELLIPSIS


def test_statistics_glossary_9_snippet_is_drawn_and_the_math_row_passes(stats):
    c, _, page = stats
    m = re.search(r'<a class="ref"[^>]*\bdata-atom="/glossary/9/definition"[^>]*>(.*?)</a>', page, re.S)
    assert m, "no ref element for /glossary/9/definition"
    inner = m.group(1)
    assert "ref-mark" in inner and '<math class="am"' in inner and "<merror" not in inner, inner[:300]
    assert "\u201c \u2026\u201d" not in page
    row = quality.rubric_math(c, html=page)
    assert row["status"] == quality.PASS, (row["reason"], row["fixes"][:5])


def test_snippet_ellipsis_stays_outside_the_drawn_math(stats):
    _, _, page = stats
    for atom in ("/glossary/7/definition", "/glossary/9/definition"):
        inner = re.search(r'<a class="ref"[^>]*\bdata-atom="%s"[^>]*>(.*?)</a>' % re.escape(atom), page, re.S).group(1)
        maths = re.findall(r"<math\b.*?</math>", inner, re.S)
        assert maths and not any("\u2026" in m for m in maths), maths
        assert inner.endswith("</math> \u2026\u201d as in " + ("3.1" if atom.endswith("7/definition") else "3.4")), \
            inner[-80:]


# ---------- every published learner view ----------

def test_no_published_learner_view_has_an_empty_snippet():
    bad = {}
    for f in sorted((LP / "output").glob("*/assets/learner_view.json")):
        view = json.loads(f.read_text(encoding="utf-8"))
        n = sum(1 for b in walk(view) if isinstance(b.get("short"), str) and empty(b["short"]))
        if n:
            bad[f.parent.parent.name] = n
    assert not bad, bad
