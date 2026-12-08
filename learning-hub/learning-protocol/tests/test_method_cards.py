"""Method cards (R15 G2): coverage, build-time checks, policy and the CLI.

The overlays are LP/input/<course>/method_cards.json (authored-R15); these tests never edit them."""

import copy
import json
from fractions import Fraction
from pathlib import Path

import pytest

from tools import method_cards as mc
from tools.method_cards import cli, core, discover, latexlite, overlay as ov, render_md, runner, verify

LP = Path(__file__).resolve().parents[1]
COURSES = {"math_analysis": 189, "statistics": 163, "introduction_to_computer_vision": 17, "python_zero_to_ml_ai": 22,
           "german_a1_b2_researched": 52, "german_a1": 11, "german_a2": 10, "german_b1": 10, "german_b2": 10,
           "artificial_intelligence": 273}   # R24 B8: 55 cards cover all 273 formulas and procedures
NUMERIC = {"math_analysis": 138, "statistics": 141, "introduction_to_computer_vision": 41, "python_zero_to_ml_ai": 8,
           "cloud_computing": 16,   # R24 + tricky: all numeric worked examples with recorded checks
           "artificial_intelligence": 124}   # R24 B8 + tricky: every numeric worked example has a recorded passing check


def contract(slug):
    return json.loads((LP / "input" / slug / "study_package.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("slug", sorted(COURSES))
def test_every_formula_procedure_and_rule_has_a_card(slug):
    cov = mc.check_coverage(contract(slug))            # the exact call G1 makes
    assert isinstance(cov["found"], int) and isinstance(cov["carded"], int) and isinstance(cov["missing"], list)
    assert cov["found"] == cov["carded"] == COURSES[slug]
    assert cov["missing"] == [] and cov["stale_covers"] == []


@pytest.mark.parametrize("slug", sorted(COURSES))
def test_factory_keyword_call_with_the_course_overlay(slug):
    # G1's course_factory gate: check_coverage(contract, cards=load(<course dir>/method_cards.json))
    own = LP / "input" / slug / "method_cards.json"
    path = own if own.is_file() else LP / "input" / "german_a1_b2_researched" / "method_cards.json"
    cov = mc.check_coverage(contract(slug), cards=mc.load(path))
    assert cov["found"] == cov["carded"] == COURSES[slug] and cov["missing"] == []
    assert cov["stale_covers"] == [] and cov["overlay"] == str(path)


@pytest.mark.parametrize("slug", sorted(NUMERIC))
def test_every_numeric_worked_example_has_a_recorded_passing_check(slug):
    ex = mc.check_coverage(contract(slug))["examples"]
    assert ex["found"] == ex["verified"] == NUMERIC[slug] and ex["missing"] == []


def test_overlays_are_labelled_and_valid():
    files = ov.overlay_files()
    # R24: + cloud_computing (Q), + artificial_intelligence (B8): exactly these 7 course overlays
    assert sorted(f.parent.name for f in files if f.parent.parent == LP / "input") == [
        "artificial_intelligence",
        "cloud_computing",
        "german_a1_b2_researched",
        "introduction_to_computer_vision",
        "math_analysis",
        "python_zero_to_ml_ai",
        "statistics"]
    for f in files:
        data = ov.load(f)
        assert data["label"] == "authored-R15" and data["schema"] == "method-cards/1"
        for c in data["cards"]:
            assert c["steps"] and c["sheet"] and c["when"] and c["checks"] and c["pitfalls"]


def test_contract_without_overlay_reports_everything_missing():
    c = copy.deepcopy(contract("math_analysis"))
    c["meta"]["course_code"] = "NO-SUCH-COURSE"
    c["meta"]["course_name"] = "No such course"
    cov = mc.check_coverage(c)
    assert cov["overlay"] is None and cov["found"] == 189 and cov["carded"] == 0 and len(cov["missing"]) == 189


def test_removed_card_shows_up_as_missing():
    c = contract("statistics")
    data = copy.deepcopy(ov.overlay_for(c))
    gone = data["cards"].pop(3)
    cov = mc.check_coverage(c, data)
    assert set(cov["missing"]) == set(gone["covers"]) and cov["carded"] == cov["found"] - len(gone["covers"])


def test_discover_keys_are_title_based_and_stable():
    keys = [i["key"] for i in discover.items(contract("math_analysis"))]
    assert "Series: Definition and Convergence#formula:Infinite geometric series" in keys
    assert "Series: Definition and Convergence#procedure" in keys
    lang = [i for i in discover.items(contract("german_a2")) if i["kind"] == "rule"]
    assert len(lang) == 10


@pytest.mark.parametrize("computed,text", [(Fraction(5, 2), "\\frac52"), (50400, "50{,}400"), (0.00028377, "2.84\\times10^{-4}"),
                                           (38, "a_{12}=38"), (6, "Max 6"), (0.42308, "0.4231"), (Fraction(10, 21), "\\tfrac{10}{21}")])
def test_latexlite_numbers(computed, text):
    ok, why = latexlite.same(computed, text)
    assert ok, why


def test_method_check_retains_order_in_literal_terminal_output():
    assert runner.compare("3.4 3 2 1024", "3.4 3 2 1024")[0]
    assert not runner.compare("3.4 2 3 1024", "3.4 3 2 1024")[0]


def test_method_check_compares_matrix_rows_and_columns_in_order():
    matrix = [[58, 64], [139, 154]]
    assert runner.compare(matrix, "[[58, 64], [139, 154]]")[0]
    assert not runner.compare(matrix, "[[139, 154], [58, 64]]")[0]
    assert not runner.compare(matrix, "[[64, 58], [139, 154]]")[0]


def test_latexlite_expressions_and_disagreement():
    sp = pytest.importorskip("sympy")
    x = sp.symbols("x")
    assert latexlite.same(4 * x**3 - 6 * x, "4x^3-6x")[0]
    assert latexlite.same(sp.pi * (5 * sp.exp(6) + 1) / 4, "\\pi(5e^6+1)/4")[0]
    assert not latexlite.same(4 * x**3 - 5 * x, "4x^3-6x")[0]
    assert not latexlite.same(3051.76, "3052")[0]          # an unrounded value does not match an exact claim


@pytest.mark.parametrize("code", ["open('x', 'w')", "import os\nos.system('dir')", "import subprocess",
                                  "x = ().__class__", "eval('1')", "import socket"])
def test_policy_refuses_unsafe_check_code(code):
    assert verify.policy(code, "check")
    res = verify.run([{"id": "bad", "mode": "check", "code": code, "claims": [{"var": "x", "text": "1"}]}])["bad"]
    assert res.get("refused") and not res["ok"]


def test_a_number_that_disagrees_with_its_computed_value_fails():
    good = {"id": "t", "mode": "check", "code": "from fractions import Fraction\nS = 1 / (1 - Fraction(1, 4))\n",
            "claims": [{"var": "S", "text": "4/3"}]}
    bad = dict(good, id="u", claims=[{"var": "S", "text": "5/3"}])
    res = verify.run([good, bad])
    assert res["t"]["ok"] and not res["u"]["ok"]
    assert "!=" in res["u"]["claims"][0]["why"]


def test_claim_must_be_shown_by_the_example():
    chk = {"id": "t", "claims": [{"var": "S", "text": "4/3"}]}
    assert core.tie_problems(chk, "The series converges to $4/3$.") == []
    assert core.tie_problems(chk, "The series converges to $5/3$.")


def test_tampered_overlay_fails_the_build():
    c = contract("introduction_to_computer_vision")
    data = copy.deepcopy(ov.overlay_for(c))
    chk = next(k for k in data["checks"] if k["id"] == "CV-1.1-w0")
    chk["code"] = chk["code"].replace("50 / 1000", "40 / 1000")     # now computes 25 dioptres
    rep = core.build(data, c, write=False)
    assert any(e.startswith("CV-1.1-w0") for e in rep["errors"])


def test_fresh_build_reproduces_every_recorded_output():
    for slug in sorted(NUMERIC):
        c = contract(slug)
        rep = core.build(ov.overlay_for(c), c, write=False)
        assert rep["errors"] == [], (slug, rep["errors"][:3])
        assert rep["passed"] == rep["checks"]
    assert core.build(ov.overlay_for(contract("python_zero_to_ml_ai")),
                      contract("python_zero_to_ml_ai"))["labs"]["matched"] == 22


def test_cli_check_prints_the_ok_line(capsys):
    assert cli.main(["check", "--no-run", "math_analysis", "german_b1"]) == 0
    out = capsys.readouterr().out
    assert f"math_analysis: METHOD CARDS OK found={COURSES['math_analysis']} carded={COURSES['math_analysis']} missing=0" in out
    assert "german_b1: METHOD CARDS OK found=10 carded=10 missing=0" in out


def test_show_gives_the_tutor_a_complete_card(capsys):
    assert cli.main(["show", "statistics", "2.5"]) == 0
    md = capsys.readouterr().out
    for part in ("## Method card:", "**When to use it**", "\\[", "**Steps**", "1. ", "**Checks before you box the answer**",
                 "**Pitfalls**", "**Worked example:", "```python", "Output:", "**On the exam sheet**"):
        assert part in md, part


def test_card_markdown_for_a_language_card():
    c = contract("german_a1_b2_researched")
    data = ov.overlay_for(c)
    md = render_md.card_markdown(render_md.find_card(data, "8.1"), data, c)
    assert "**Pattern**" in md and "Answer:" in md and "**On the exam sheet**" in md
