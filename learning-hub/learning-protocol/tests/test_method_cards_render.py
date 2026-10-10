"""Method cards in the rendered guide (R15 G2): placement, coverage, the build gate, no live code."""

import copy
import json
import re
from pathlib import Path

import pytest

from tools import guide_coverage as gc
from tools.guide_html import learner_view as lv, render
from tools.method_cards import overlay as ov, verify

LP = Path(__file__).resolve().parents[1]
GOLD = LP / "tests" / "fixtures" / "golden"


def fixture(name):
    return json.loads((GOLD / name / "study_package.json").read_text(encoding="utf-8"))


def guide(contract, **kw):
    view = lv.learner_view(contract)
    return view, render.render_guide(view, **kw)


def test_procedural_guide_shows_cards_and_checks_at_full_coverage():
    c = fixture("procedural-math")
    view, html = guide(c)
    rep = gc.check(view, html, contract=c)
    assert rep["ok"] and rep["missing"] == rep["mismatched"] == 0
    assert rep["offline"]["external_references"] == 0
    secs = [s for u in c["units"] for s in u["sections"]]
    numeric = sum(1 for s in secs for w in s.get("worked_examples", []) if re.search(r"\d", w.get("answer", "")))
    assert html.count('class="mc-card"') == len(secs) == 3
    assert html.count('class="mc-py"') == numeric
    assert html.count("matches the computed value") >= numeric
    assert "/* extra/method-cards.css */" in html
    assert "<script src" not in html and "data-atom" not in "".join(re.findall(r'<details class="mc-card".*?</details>', html, re.S))


def test_card_sits_after_the_step_table_of_its_lesson():
    _, html = guide(fixture("procedural-math"))
    lesson = re.search(r'<article class="lesson[^"]*" id="s-1-2".*?</article>', html, re.S).group(0)
    assert lesson.index("steps-table") < lesson.index('class="mc-card"')
    assert 'href="#mc-ex-' in lesson and 'id="mc-ex-' in lesson


def test_language_card_comes_before_the_first_paradigm_table():
    c = fixture("language-german")
    view, html = guide(c)
    assert gc.check(view, html, contract=c)["ok"]
    assert html.count('class="mc-card"') >= 2 and 'class="mc-pattern"' in html
    lesson = re.search(r'<article class="lesson[^"]*" id="s-8-1".*?</article>', html, re.S).group(0)
    assert lesson.index('class="mc-card"') < lesson.index("v-gr paradigm")


def test_programming_lab_shows_its_build_time_run():
    c = fixture("hybrid-programming")
    view, html = guide(c)
    assert gc.check(view, html, contract=c)["ok"]
    assert "mc-lab ok" in html


def test_views_off_leave_the_guide_as_before(monkeypatch):
    monkeypatch.setenv("GUIDE_HTML_VIEWS", "none")
    c = fixture("procedural-stats")
    view, html = guide(c)
    assert gc.check(view, html, contract=c)["ok"]
    assert 'class="mc-card"' not in html and 'class="mc-py"' not in html


def test_lesson_render_shows_recorded_output_and_runs_nothing(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a lesson render must not execute code")
    monkeypatch.setattr(verify, "_spawn", boom)
    view = lv.learner_view(fixture("procedural-stats"))
    sid = view["units"][0]["sections"][0]["id"]
    frag = render.render_section(view, sid)
    assert 'class="mc-py"' in frag and "Output" in frag and 'class="mc-card"' in frag


def _private_overlay(tmp_path, monkeypatch, tamper):
    c = copy.deepcopy(fixture("procedural-math"))
    c["meta"]["course_code"] = "TEST-MC"
    data = json.loads((LP / "input" / "math_analysis" / "method_cards.json").read_text(encoding="utf-8"))
    data["applies_to"] = ["TEST-MC"]
    tamper(data)
    (tmp_path / "t").mkdir()
    (tmp_path / "t" / "method_cards.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("METHOD_CARDS_DIRS", str(tmp_path))
    return c


def test_build_gate_fails_when_a_shown_number_disagrees(tmp_path, monkeypatch):
    def tamper(data):
        chk = next(k for k in data["checks"] if k["id"] == "MA-1.2-w0")
        chk["claims"][0]["text"] = "4"            # shown in the answer (4/3) but not the computed value
    c = _private_overlay(tmp_path, monkeypatch, tamper)
    with pytest.raises(ov.MethodCardError, match="MA-1.2-w0"):
        guide(c)


def test_build_gate_fails_when_code_changed_without_a_rebuild(tmp_path, monkeypatch):
    def tamper(data):
        chk = next(k for k in data["checks"] if k["id"] == "MA-1.3-w0")
        chk["code"] = chk["code"].replace("a1, d, n = 5, 3, 12", "a1, d, n = 5, 3, 12  # edited")
    c = _private_overlay(tmp_path, monkeypatch, tamper)
    with pytest.raises(ov.MethodCardError, match="stale"):
        guide(c)


def test_untouched_private_copy_builds(tmp_path, monkeypatch):
    c = _private_overlay(tmp_path, monkeypatch, lambda d: None)
    view, html = guide(c)
    assert html.count('class="mc-card"') == 3 and gc.check(view, html, contract=c)["ok"]


def test_every_authored_formula_renders_as_mathml():
    mathml = pytest.importorskip("tools.guide_html.mathml")
    spans = re.compile(r"(?<!\\)\$(.+?)(?<!\\)\$")
    bad = []
    for f in ov.overlay_files():
        data = ov.load(f)
        for card in data["cards"]:
            texts = card["when"] + card["steps"] + card["checks"] + card["pitfalls"] + card["sheet"] + card.get("pattern", [])
            ex = card["example"]
            texts += [ex.get("task", ""), ex.get("answer", "")] + ex.get("lines", [])
            for t in texts:
                for m in spans.finditer(t):
                    try:
                        mathml.latex_to_mathml(m.group(1), display=False)
                    except Exception as exc:  # noqa: BLE001 - collect every failure
                        bad.append((card["id"], m.group(1), str(exc)))
    assert bad == []
