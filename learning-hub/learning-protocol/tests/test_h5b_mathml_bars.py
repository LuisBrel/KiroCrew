"""R16 H5b: an absolute-value bar pair renders as fences, not as two spaced infix operators.

``mathml.py`` emitted every bare ``|`` as an infix ``<mo>``, so a browser spaced both bars and
``|r| < 1`` read ``|r |  < 1``. A ``|`` closed by a later ``|`` at the same depth is now a
prefix/postfix fence pair in its own ``<mrow>`` (as ``\\lvert ... \\rvert`` already was); a lone bar,
such as the conditional bar in ``P(A|B)``, stays the infix operator it was.
"""
import re

import pytest

from tools.guide_html import mathml

PAIR = (r'<mrow><mo fence="true" stretchy="true" symmetric="true" form="prefix">\|</mo>{}'
        r'<mo fence="true" stretchy="true" symmetric="true" form="postfix">\|</mo></mrow>')


def body(tex):
    return re.sub(r"<annotation\b.*?</annotation>", "", mathml.latex_to_mathml(tex))


@pytest.mark.parametrize("tex,inner", [
    ("|r| < 1", "<mi>r</mi>"),
    ("|q|<1", "<mi>q</mi>"),
    ("\\ln|y|=kt", "<mi>y</mi>"),
])
def test_an_absolute_value_is_a_fence_pair(tex, inner):
    out = body(tex)
    assert re.search(PAIR.format(re.escape(inner)), out), out
    assert "<mo>|</mo>" not in out, out


def test_two_pairs_in_a_ratio():
    out = body("P(A)=|A|/|\\Omega|")
    assert len(re.findall(r'form="prefix">\|</mo>', out)) == 2, out
    assert len(re.findall(r'form="postfix">\|</mo>', out)) == 2, out


def test_a_pair_inside_brackets_and_with_scripts():
    out = body("P(|\\bar X-\\mu|>t)")
    assert re.search(r'form="prefix">\|</mo>.*form="postfix">\|</mo></mrow><mo>&gt;</mo>', out), out


@pytest.mark.parametrize("tex", ["P(A|B)", "f_{X|Y}(x|y)", "P(B|A)P(A)"])
def test_a_lone_conditional_bar_stays_an_infix_operator(tex):
    out = body(tex)
    assert "<mo>|</mo>" in out and 'form="prefix">|' not in out, out
