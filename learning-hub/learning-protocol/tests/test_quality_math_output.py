"""R17 K7: the scorecard's math_delimited row reads the published guide, not only the contract.

Root's ruling (2026-10-04): a formula counts when it sits in $..$ OR the published guide renders it as math
through the shared detector (``tools/guide_html/mathdetect.py``: ``<math class="am">``, annotated with the
span's own text). Any formula-like token -- a span the shared detector reads as math in a field the guide
reads for math -- that is left raw in the published HTML fails, and so does explicit math the engine could
not draw (``<code class="tex">``). With no published guide the row keeps the input rule (nothing outside
$..$), so it is never looser without the output to read.
"""
import copy
import html
import json
import re
from pathlib import Path

import pytest

from tools.course_factory import quality
from tools.guide_html import learner_view as lv
from tools.guide_html import mathdetect as md
from tools.guide_html import render

LP = Path(__file__).resolve().parents[1]
AM = re.compile(r'<math class="am"[^>]*>.*?<annotation encoding="application/x-tex">(.*?)</annotation>.*?</math>', re.S)


def mini():
    sec = {"number": "1.1", "title": "T", "summary": "A short summary.",
           "key_points": ["Use P(A)=0.5 here.", "Keep $x^2$ typed."],
           "explanation": "The rule y = 2x + 1 gives the line."}
    return {"meta": {"course_name": "Mini", "course_type": "procedural"},
            "units": [{"number": "1", "title": "U", "sections": [sec]}]}


def page(contract):
    return render.render_guide(copy.deepcopy(lv.learner_view(contract)))


def unrender(text, keep=0):
    """The guide with every detector-rendered formula after the first ``keep`` put back as raw text."""
    seen = [0]

    def back(m):
        seen[0] += 1
        return m.group(0) if seen[0] <= keep else html.unescape(m.group(1))
    return AM.sub(back, text)


def test_plain_math_the_guide_renders_as_math_passes():
    c = mini()
    out = page(c)
    assert len(AM.findall(out)) >= 2, "positive control: the guide renders the plain math"
    row = quality.rubric_math(c, html=out)
    assert row["status"] == "pass", row
    assert "rendered" in row["reason"]


def test_comparison_survives_escaped_markdown_operators():
    c = mini()
    c["units"][0]["sections"][0]["explanation"] = "At the \x60threshold\x60, x<=3 and x>1."
    out = page(c)
    annotations = [html.unescape(tex) for tex in AM.findall(out)]
    assert any("x<=3" in text for text in annotations)
    assert any("x>1" in text for text in annotations)
    assert quality.rubric_math(c, html=out)["status"] == "pass"


def test_visible_text_scan_keeps_line_breaks_and_rendered_math_separate():
    prose = '<p data-atom="explanation">0<br>for days.</p>'
    assert quality._raw_math_in_page(prose, render.plain_math_field, render._explicit_spans) == []


def test_an_undetected_raw_formula_fails():
    """Red first: the guide shows P(A)=0.5 as plain text -- the formula was not detected in the output."""
    c = mini()
    raw = unrender(page(c), keep=0)
    assert "<math class=\"am\"" not in raw
    row = quality.rubric_math(c, html=raw)
    assert row["status"] == "fail", row
    assert any(f.startswith("units[0].sections[0].key_points[0]: plain-text math 'P(A)=0.5' is left raw in "
                            "Study_Guide.html") and f.endswith("see references/quality-rulebook.md#math")
               for f in row["fixes"]), row["fixes"]
    assert any(f.startswith("Study_Guide.html [data-atom=key_points/0]: plain-text math 'P(A)=0.5'")
               for f in row["fixes"]), row["fixes"]


def test_a_formula_drawn_once_but_left_raw_elsewhere_fails():
    """The formula is drawn in one place, so the contract check alone would pass; the page check fails."""
    c = mini()
    sec = c["units"][0]["sections"][0]
    sec["summary"] = "Use P(A)=0.5 in the summary too."
    sec["explanation"] = "This explanation carries no formula at all, only words."
    out = page(c)
    assert len(AM.findall(out)) == 2, "positive control: both copies of P(A)=0.5 are drawn"
    raw = unrender(out, keep=1)
    row = quality.rubric_math(c, html=raw)
    assert row["status"] == "fail" and any("[data-atom=" in f for f in row["fixes"]), row
    assert not any("never drawn" in f for f in row["fixes"]) and row["reason"].startswith("0 detected span(s) never")


def test_removing_mathdetect_output_from_a_published_guide_fails():
    """Red first: strip mathdetect's output from a real published guide (computer vision: it passes)."""
    c = json.loads((LP / "input" / "introduction_to_computer_vision" / "study_package.json").read_text(encoding="utf-8"))
    guide = LP / "output" / "introduction_to_computer_vision" / "Study_Guide.html"
    if not guide.is_file():
        pytest.skip("computer-vision guide not built here")
    real = guide.read_text(encoding="utf-8")
    good = quality.rubric_math(c, html=real)
    assert good["status"] == "pass", good["reason"]
    stripped = unrender(real)
    assert 'class="am"' not in stripped
    bad = quality.rubric_math(c, html=stripped)
    assert bad["status"] == "fail", bad["reason"]
    never, raw_left = (int(n) for n in re.findall(r"(\d+) (?:detected span\(s\) never drawn|raw formula)",
                                                   bad["reason"]))
    assert never > 100 and raw_left > 100, bad["reason"]


def test_explicit_math_the_engine_could_not_draw_fails():
    c = mini()
    base = page(c)
    out = base.replace("</body>", '<code class="tex">$\\frac{$</code></body>', 1)
    assert out != base
    row = quality.rubric_math(c, html=out)
    assert row["status"] == "fail" and any("code class=\"tex\"" in f or "could not draw" in f for f in row["fixes"])


def test_without_a_published_guide_the_input_rule_stays():
    row = quality.rubric_math(mini())
    assert row["status"] == "fail"
    assert any(f.startswith("units[0].sections[0].key_points[0]: plain-text math ") for f in row["fixes"])


def test_the_row_uses_the_shared_detector(monkeypatch):
    calls = []
    real = md.auto_math_segments
    monkeypatch.setattr(quality, "auto_math_segments", lambda *a, **k: calls.append(1) or real(*a, **k))
    c = mini()
    quality.rubric_math(c, html=page(c))
    assert calls


def test_fenced_code_blocks_are_not_scanned_as_math():
    c = mini()
    c["units"][0]["sections"][0]["procedure"] = [
        {"step": "1", "action": "Run code", "write": "```python\nx = 1_000_000\ny = x + 1\n```"},
        {"step": "2", "action": "Doctest", "write": "````rust\n/// ```\n/// assert_eq!(average(&[2, 4]), Some(3.0));\n/// ```\n````"},
    ]
    out = page(c)
    assert "<pre class=\"code\"><code>" in out
    row = quality.rubric_math(c, html=out)
    assert row["status"] == "pass", row
