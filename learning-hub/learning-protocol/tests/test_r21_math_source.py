"""R21 M: statistics and math_analysis draw every formula in their published guides.

`aion course quality` failed math_delimited for two courses (R17 K7, rows 6 and 7 of r17-learning-hub.md):

* statistics -- 11 raw formula snippets and 1 broken span.
  - 9 glossary definitions repeated a section definition word for word, so the guide showed each as
    a cross-reference snippet ("↗ “f_{X,Y}(x,y)=P(X=x, …” as in 3.1"), which is plain escaped text
    and never drawn as math. Their formulas are now written inside $..$ (the TeX the guide already
    drew for the section copy), so the glossary shows the whole definition with its math.
  - 3.4's procedure step 3 repeated 3.1's step 5, so it showed as a snippet with an unpaired $.
    It is now written with \\dfrac{..}{..} (the same formula).
  - "$E[X]=\\$0.50>0$": the guide's $..$ reader closes the span at the escaped \\$, so the engine got
    "E[X]=\\" and showed it as code. It is now "$E[X]=0.50\\text{ dollars}>0$".
* math_analysis -- "D_{\\mathbf u}f=..." needs a braced argument for the engine: "D_{\\mathbf{u}}f=...".

The fixes are in the course source only: the renderer, the shared detector, the coverage gate and the
scorecard are unchanged. Each test below failed before the fix (red) and passes after it.
"""
import copy
import json
import re
from fractions import Fraction
from math import isqrt
from pathlib import Path

import pytest

from tools.course_factory import quality
from tools.guide_html import learner_view as lv
from tools.guide_html import mathml, render

LP = Path(__file__).resolve().parents[1]
GLOSSARY = (6, 8, 31, 32, 34, 40, 54, 55, 64)
OLD_DD = "D_{\\mathbf u}f=(8,3)\\cdot(3/5,4/5)=\\frac{36}{5}"   # the R17 text, for the same-math check


def contract(course):
    return json.loads((LP / "input" / course / "study_package.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def pages():
    out = {}
    for course in ("statistics", "math_analysis"):
        c = contract(course)
        out[course] = (c, render.render_guide(copy.deepcopy(lv.learner_view(c))))
    return out


def element(page, atom):
    """(attributes, inner HTML) of the first element carrying exactly this data-atom."""
    m = re.search(r'<(\w+)\b([^>]*\bdata-atom="%s"[^>]*)>(.*?)</\1>' % re.escape(atom), page, re.S)
    assert m, atom
    return m.group(2), m.group(3)


def lesson(page, number):
    return re.search(r'<article class="lesson[^"]*" id="s-%s".*?</article>' % number.replace(".", "-"),
                     page, re.S).group(0)


def draws(tex):
    try:
        out = mathml.latex_to_mathml(tex)
    except Exception:  # noqa: BLE001 - MathError: the engine cannot read it
        return False
    return out.startswith("<math") and "<merror" not in out


# ---------- the scorecard row the two courses failed ----------

@pytest.mark.parametrize("course", ["statistics", "math_analysis"])
def test_math_row_passes_on_the_rendered_guide(pages, course):
    c, page = pages[course]
    row = quality.rubric_math(c, html=page)
    assert row["status"] == quality.PASS, (row["reason"], row["fixes"][:5])


@pytest.mark.parametrize("course", ["statistics", "math_analysis"])
def test_no_explicit_math_falls_back_to_code(pages, course):
    _, page = pages[course]
    assert '<code class="tex">' not in page, re.findall(r'<code class="tex">(.*?)</code>', page)[:3]


# ---------- statistics: the glossary snippets ----------

@pytest.mark.parametrize("i", GLOSSARY)
def test_glossary_formula_is_drawn_not_a_snippet(pages, i):
    _, page = pages["statistics"]
    attrs, inner = element(page, f"/glossary/{i}/definition")
    assert 'class="ref"' not in attrs and "ref-mark" not in inner, inner[:200]
    assert "<math" in inner, inner[:200]


@pytest.mark.parametrize("i", GLOSSARY)
def test_glossary_words_are_the_section_definition_words(i):
    """Only $ delimiters (and the escaped set braces plain_tex writes) were added: without them the
    glossary text is, word for word, a definition the course already states in a section."""
    c = contract("statistics")
    text = c["glossary"][i]["definition"]
    plain = text.replace("$", "").replace("\\{", "{").replace("\\}", "}")
    sections = [d.get("definition") for u in c["units"] for s in u.get("sections", [])
                for d in s.get("definitions", [])]
    assert plain in sections, plain


# ---------- statistics: the procedure snippet ----------

def test_conditional_pmf_step_is_drawn_and_is_the_same_formula(pages):
    c, page = pages["statistics"]
    attrs, inner = element(lesson(page, "3.4"), "procedure/2/write")
    assert 'class="ref"' not in attrs and "ref-mark" not in inner, inner[:200]
    assert "<math" in inner and "<merror" not in inner, inner[:200]
    new = c["units"][2]["sections"][3]["procedure"][2]["write"]
    first = c["units"][2]["sections"][0]["procedure"][4]["write"]     # 3.1, the copy it repeated
    assert re.sub(r"\\dfrac\{(.+?)\}\{(.+?)\}(?=\$)", r"\1/\2", new) == first


# ---------- statistics: the escaped dollar ----------

def test_expected_gain_answer_draws_and_checks():
    ex = contract("statistics")["units"][3]["sections"][0]["worked_examples"][5]
    spans = [next(g for g in m.groups() if g is not None) for m in lv.MATH_SPAN.finditer(ex["answer"])]
    assert spans and all(draws(t) and not t.endswith("\\") for t in spans), spans
    assert spans[0] == "E[X]=0.50\\text{ dollars}>0"
    gain = Fraction(1, 4) * (1 + 2 + 3 - 4)          # the example's own check: 0.25*(1+2+3-4)=0.5
    assert gain == Fraction(1, 2) and gain > 0
    assert "0.25*(1+2+3-4)=0.5" in ex["verification"]


# ---------- math_analysis: the unbraced \mathbf ----------

def test_directional_derivative_draws_and_equals_36_over_5():
    ex = contract("math_analysis")["units"][2]["sections"][4]["worked_examples"][2]
    tex = ex["steps"][2]["work"]
    assert draws(tex), tex
    assert tex.replace("\\mathbf{u}", "\\mathbf u") == OLD_DD          # the same mathematics
    # f(x,y)=x^2+3xy at (1,2) toward (4,6): grad=(2x+3y, 3x)=(8,3), u=(3,4)/5, grad.u=36/5
    x, y = 1, 2
    grad = (2 * x + 3 * y, 3 * x)
    d = (4 - x, 6 - y)
    norm = isqrt(d[0] ** 2 + d[1] ** 2)
    assert norm * norm == d[0] ** 2 + d[1] ** 2
    u = (Fraction(d[0], norm), Fraction(d[1], norm))
    value = grad[0] * u[0] + grad[1] * u[1]
    assert value == Fraction(36, 5)
    m = re.fullmatch(r"D_\{\\mathbf\{u\}\}f=\((\d+),(\d+)\)\\cdot\((\d+)/(\d+),(\d+)/(\d+)\)=\\frac\{(\d+)\}\{(\d+)\}", tex)
    assert m, tex
    g1, g2, a, b, c, e, num, den = map(int, m.groups())
    assert (g1, g2) == grad and (Fraction(a, b), Fraction(c, e)) == u and Fraction(num, den) == value
    assert "36/5" in ex["answer"]
