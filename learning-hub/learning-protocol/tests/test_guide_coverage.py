"""F4 coverage gate: a removed or altered atom fails; the CLI exits 1."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_learner_view import tiny_contract
from tools import guide_coverage as gc
from tools.guide_html import learner_view as lv
from tools.guide_html import render

LP = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def guide():
    contract = tiny_contract()
    view = lv.learner_view(contract, course_type="procedural")
    return contract, view, render.render_guide(view, engines={})


def _drop_element(html: str, attr_fragment: str) -> str:
    """Remove the first element whose start tag contains ``attr_fragment`` (no nesting inside)."""
    m = re.search(r"<(\w+)[^>]*" + re.escape(attr_fragment) + r"[^>]*>", html)
    assert m, attr_fragment
    end = html.index(f"</{m.group(1)}>", m.end()) + len(m.group(1)) + 3
    return html[:m.start()] + html[end:]


def test_complete_guide_passes(guide):
    contract, view, html = guide
    rep = gc.check(view, html, contract=contract)
    assert rep["ok"], (rep["missing_ids"], rep["mismatched_ids"], rep["contract"]["unaccounted"])
    assert rep["missing"] == rep["mismatched"] == 0
    assert rep["rendered"] == rep["atoms"] == len(lv.atoms(view))
    assert rep["contract"]["unaccounted_count"] == 0 and rep["contract"]["changed_count"] == 0
    assert set(rep["how"]) == {"direct", "ref", "pattern"}
    assert rep["offline"]["external_references"] == 0
    assert [v["number"] for v in rep["visuals_missing"]] == ["1.1"]


def test_removed_atom_makes_coverage_fail(guide):
    contract, view, html = guide
    broken = _drop_element(html, 'data-atom="summary"')
    rep = gc.check(view, broken, contract=contract)
    assert not rep["ok"]
    assert "/units/0/sections/0/summary" in rep["missing_ids"]


def test_truncated_atom_text_makes_coverage_fail(guide):
    contract, view, html = guide
    text = lv.atom_texts(view)["/units/0/sections/0/practice_problems/0/answer"]
    assert text in html
    rep = gc.check(view, html.replace(text, text.split(",")[0], 1), contract=contract)
    assert not rep["ok"]
    assert "/units/0/sections/0/practice_problems/0/answer" in rep["mismatched_ids"]


def test_removed_hoisted_note_and_ref_target_fail(guide):
    contract, view, html = guide
    rep = gc.check(view, _drop_element(html, 'class="hoisted" data-pattern="*/level"'), contract=contract)
    assert not rep["ok"] and any(i.endswith("/level") for i in rep["missing_ids"])
    rep = gc.check(view, _drop_element(html, 'data-atom="key_points/1"'), contract=contract)
    assert not rep["ok"]
    assert "/units/0/sections/0/traps/0/avoid" in rep["mismatched_ids"]  # its ref target is gone


def test_atom_dropped_from_the_view_is_unaccounted_against_the_contract(guide):
    contract, _, _ = guide
    view = lv.learner_view(contract, course_type="procedural")
    sec = view["units"][0]["sections"][0]
    sec["blocks"] = [b for b in sec["blocks"] if b.get("atom") != "/units/0/sections/0/summary"]
    html = render.render_guide(view, engines={})
    rep = gc.check(view, html, contract=contract)
    assert not rep["ok"]
    assert "/units/0/sections/0/summary" in rep["contract"]["unaccounted"]
    assert gc.check(view, html)["ok"], "without the contract the view alone is consistent"


def test_tokens_treat_math_and_markup_as_equivalent():
    assert gc.tokens("Find $\\lim_{n\\to\\infty} 1/n$.") == ["find", "mathseg"]
    assert gc.contains("1. one\n2. two", "<ol><li>one</li><li>two</li></ol>")
    assert gc.contains("Use **bold** text", "Use bold text")
    assert not gc.contains("x = 0.1*0+0.3*1", "x = 0.10+0.31")
    assert gc.contains("Variance is sum(x**2) / sum(y**2)", "Variance is sum(x**2) / sum(y**2)")
    assert gc.contains("abc def", "zz abc yy def")


def test_shell_and_sql_dollars_remain_literal_in_code():
    contract = tiny_contract()
    section = contract["units"][0]["sections"][0]
    section["explanation"] = '```bash\nSRC="$HOME/source"\nprintf "%s" "$SRC"\n```'
    section["worked_examples"] = [{"title": "Database function", "answer": "One row",
                                   "steps": [{"format": "code", "work": "$$ SELECT 7 $$"}]}]
    view = lv.learner_view(contract)
    html = render.render_guide(view)
    assert gc.check(view, html, contract=contract)["ok"]
    assert gc.check(view, html.replace("SELECT", "DELETE"), contract=contract)["mismatched"] > 0


def test_shell_brackets_in_verbatim_code_are_not_math():
    contract = tiny_contract()
    section = contract["units"][0]["sections"][0]
    section["worked_examples"] = [{"title": "Literal JSON", "answer": "Match bracketed values",
                                   "steps": [{"format": "code", "work": r"grep '\[ready\]' status.txt"}]}]
    view = lv.learner_view(contract)
    html = render.render_guide(view)
    assert gc.check(view, html, contract=contract)["ok"]
    assert gc.check(view, html.replace("ready", "waiting"), contract=contract)["mismatched"] > 0


def test_relative_ids_resolve_through_data_ap():
    html = ('<section data-ap="/units/0"><article data-ap="sections/2"><p data-atom="summary">Hi there</p>'
            '<a data-atom="traps/0/avoid" data-ref="/units/0/sections/2/summary">x</a></article></section>'
            '<p data-pattern="/r/0/lexicon/*/license">CC BY-SA</p>')
    g = gc.parse_guide(html)
    assert g.direct["/units/0/sections/2/summary"].strip() == "Hi there"
    assert g.refs["/units/0/sections/2/traps/0/avoid"] == ["/units/0/sections/2/summary"]
    idx = gc._pattern_index(g.patterns)
    assert list(gc._pattern_texts("/r/0/lexicon/17/license", idx)) == ["CC BY-SA"]
    assert list(gc._pattern_texts("/r/1/lexicon/17/license", idx)) == []


def _run(args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", GUIDE_HTML_ENGINES="none")
    return subprocess.run([sys.executable, "-B", *args], cwd=LP, capture_output=True, text=True,
                          encoding="utf-8", timeout=300, env=env)


def test_cli_exit_codes(tmp_path, guide):
    contract, _, html = guide
    cpath = tmp_path / "study_package.json"
    cpath.write_text(json.dumps(contract), encoding="utf-8")
    good, bad, out = tmp_path / "good.html", tmp_path / "bad.html", tmp_path / "coverage.json"
    r = _run(["tools/guide_html/render.py", str(cpath), "--out", str(good)])
    assert r.returncode == 0, r.stderr
    r = _run(["tools/guide_coverage.py", str(cpath), str(good), "--out", str(out)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "COVERAGE OK" in r.stdout and "EXCLUDED_FIELDS" in r.stdout
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["ok"] and rep["missing"] == 0 and "visuals_missing" in rep
    bad.write_text(_drop_element(good.read_text(encoding="utf-8"), 'data-atom="summary"'), encoding="utf-8")
    r = _run(["tools/guide_coverage.py", str(cpath), str(bad)])
    assert r.returncode == 1 and "COVERAGE FAILED" in r.stdout
