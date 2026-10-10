"""tools/guide_html/mathml.py: LaTeX subset -> MathML (frozen interface F2)."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from tools.guide_html import mathml
from tools.guide_html.mathml import MathError, latex_to_mathml

ROOT = Path(__file__).resolve().parents[1]
M = "{http://www.w3.org/1998/Math/MathML}"


def tree(tex, display=False):
    out = latex_to_mathml(tex, display=display)
    root = ET.fromstring(out)  # every result is well-formed XML
    assert root.tag == M + "math"
    return out, root


def tags(root):
    return [el.tag.replace(M, "") for el in root.iter()]


@pytest.mark.parametrize("tex,needed", [
    (r"\frac{a}{b}", "mfrac"), (r"\dfrac{|A|}{|\Omega|}", "mfrac"), (r"\tfrac{1}{2}", "mfrac"),
    (r"\binom{9}{3}", "mfrac"), (r"\sqrt{x}", "msqrt"), (r"\sqrt[3]{8}", "mroot"),
    (r"x_i^2", "msubsup"), (r"a_{n+1}", "msub"), (r"e^{-\lambda t}", "msup"),
    (r"\sum_{i=1}^{n} x_i", "munderover"), (r"\int_0^1 x\,dx", "msubsup"),
    (r"\lim_{n\to\infty} a_n", "munder"), (r"\hat{\beta}", "mover"),
    (r"\begin{pmatrix}1&2\\3&4\end{pmatrix}", "mtable"),
    (r"f(x)=\begin{cases}1 & x>0\\0 & \text{otherwise}\end{cases}", "mtable"),
    (r"\begin{psmallmatrix}a&b\end{psmallmatrix}", "mstyle"),
    (r"\left(\tfrac{5}{6}\right)^{4}", "msup"), (r"\text{even}", "mtext"),
])
def test_constructs_map_to_their_mathml_elements(tex, needed):
    _, root = tree(tex)
    assert needed in tags(root)


def test_tokens_and_operators():
    out, _ = tree(r"P(A\cup B)=P(A)+P(B)-P(A\cap B)\le 1\approx x\cdot y")
    for glyph in ("\u222a", "\u2229", "\u2212", "\u2264", "\u2248", "\u00b7"):
        assert f"<mo>{glyph}</mo>" in out
    assert "<mi>P</mi>" in out and "<mn>1</mn>" in out


def test_greek_capitals_are_upright_and_lowercase_italic():
    out, _ = tree(r"\Omega \omega")
    assert '<mi mathvariant="normal">\u03a9</mi>' in out and "<mi>\u03c9</mi>" in out


def test_limits_operators_use_movablelimits_and_function_application():
    out, _ = tree(r"\lim_{x\to 0}\frac{\sin x}{x}")
    assert '<mo movablelimits="true" form="prefix">lim</mo>' in out
    assert "<mi>sin</mi><mo>&#x2061;</mo>" in out


def test_display_mode_and_annotation_keep_the_source():
    out, root = tree(r"\frac{a<b}{2}", display=True)
    assert root.get("display") == "block"
    note = root.find(f"{M}semantics/{M}annotation")
    assert note.get("encoding") == "application/x-tex" and note.text == r"\frac{a<b}{2}"
    assert "a<b" not in out.replace("&lt;", "")  # escaped, never raw markup


def test_text_keeps_edge_spaces_and_escapes():
    out, _ = tree(r"x \text{ and } y \text{ 50\% }")
    assert "<mtext>\u00a0and\u00a0</mtext>" in out and "50%" in out


def test_dollar_delimiters_never_survive():
    out, _ = tree(r"$x^2$")
    body = out.split("<annotation")[0]
    assert "$" not in body


def test_thousands_group_and_double_struck_and_script():
    out, _ = tree(r"50{,}400 \in \mathbb{R}, \mathcal{N}(\mu,\sigma^2)")
    assert '<mo lspace="0" rspace="0">,</mo>' in out
    assert "\u211d" in out and "\U0001d4a9" in out


def test_stretchy_fences_and_big_sizes():
    out, _ = tree(r"\left\{ x \right\} \Big( y \Big) \lVert G \rVert")
    assert 'stretchy="true"' in out and 'minsize="1.623em"' in out and "\u2016" in out


@pytest.mark.parametrize("tex", [
    r"\frobnicate{x}", r"\frac{1}{", r"x}", "", "   ", r"\begin{tikzpicture}x\end{tikzpicture}",
    r"\right)", r"a & b", r"\frac", "x" * (mathml.MAX_TEX_CHARS + 1),
])
def test_unsupported_or_malformed_input_raises_matherror(tex):
    with pytest.raises(MathError):
        latex_to_mathml(tex)


def test_matherror_is_a_valueerror_and_non_text_is_refused():
    assert issubclass(MathError, ValueError)
    with pytest.raises(MathError):
        latex_to_mathml(None)


def test_deep_nesting_is_refused_not_a_crash():
    with pytest.raises(MathError):
        latex_to_mathml("{" * 200 + "x" + "}" * 200)


def test_symbol_tables_and_normaliser_come_from_math_omml():
    """Reuse, not a copy: the ast path compiles math_omml's own definitions."""
    tables, normalize = mathml._extract_omml_text_api()
    assert tables["GREEK"] == mathml.GREEK
    assert tables["NARY"] == mathml.NARY and tables["DOUBLE_STRUCK"] == mathml.DOUBLE_STRUCK
    samples = ["1/0.05", "x^10", "sqrt(2)", r"\text{a sum} + sum_i x_i", "a <= b", "alpha"]
    assert [normalize(s) for s in samples] == [mathml.normalize_math(s) for s in samples]
    source = (ROOT / "tools/guide_html/mathml.py").read_text(encoding="utf-8")
    assert '"alpha": "\u03b1"' not in source and "def normalize_math" not in source
    assert mathml.OMML_SOURCE in ("import", "ast")


def test_import_path_matches_the_ast_path_when_python_docx_is_present():
    docx = pytest.importorskip("docx")
    assert docx
    from tools import math_omml
    tables, _ = mathml._extract_omml_text_api()
    for name in ("GREEK", "SYMBOLS", "FUNCTIONS", "NARY", "DOUBLE_STRUCK", "PLAIN_CHARS"):
        assert tables[name] == getattr(math_omml, name)


def test_every_statistics_and_math_formula_expression_renders():
    total = 0
    for slug in ("statistics", "math_analysis", "introduction_to_computer_vision"):
        data = json.loads((ROOT / "input" / slug / "study_package.json").read_text(encoding="utf-8"))
        for unit in data["units"]:
            for section in unit.get("sections", []):
                for formula in section.get("formulas") or []:
                    tree(formula["expression"], display=True)
                    total += 1
    assert total >= 98
