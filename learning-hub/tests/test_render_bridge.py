"""B4: backend/render_bridge.py -- the one renderer (a3 C36) over A4's engines and A3's
render_section. Offline; the published-guide root is a temp folder. Cases named for
the plan's §4 bugs: C1 (LaTeX), C2 (tables), C3-C8 (markdown), plus safety and routes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import render_bridge as rb  # noqa: E402


@pytest.fixture(scope="module")
def eng():
    found = rb.load_engines()
    assert {"markdown", "mathml", "codefmt", "render", "learner_view"} <= set(found), sorted(found)
    return found


def html(text, **kw):
    out = rb.render_text(text, **kw)
    assert out["engine"] != "escaped", out
    return out["html"]


def test_c1_latex_becomes_mathml_not_literal_source(eng):
    out = html(r"Keep, change, flip: $\frac{3}{4} \div \frac{2}{5}$ and \[x^2 + 1\]")
    assert out.count("<math") == 2 and "<mfrac>" in out and 'display="block"' in out
    visible = out.split("<annotation")[0]
    assert "$" not in visible and r"\frac" not in visible
    assert rb.render_text("x^2", kind="math")["engine"] == "mathml"


def test_c2_markdown_tables_become_tables(eng):
    out = html("| a | b |\n|---|---|\n| 1 | 2 |")
    assert '<div class="md-table"><table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td>1</td><td>2</td></tr></tbody></table></div>' in out


def test_c3_to_c7_links_lists_nesting_code_and_identifiers(eng):
    out = html("See [docs](https://example.com) and `__init__`.\n\n1. Invert\n\n2. Multiply\n\n- step\n  - detail\n\n"
               "x == 3 and __init__ and 2 * 3 * 4\n\n#### Step\n\n```python\ndef f():\n    return 1\n```")
    assert '<a href="https://example.com" rel="noopener noreferrer" target="_blank">docs</a>' in out
    assert out.count("<ol>") == 1 and out.count("<li>") >= 4                     # C4: one list, numbered once
    assert "<ul><li>" in out and out.count("<ul>") == 2                         # C5: nested list
    assert "x == 3 and __init__ and 2 * 3 * 4" in out                           # C6: no <u>/<mark>/<em>
    assert "<h4>Step</h4>" in out                                               # C7
    assert '<pre class="md-code" data-lang="python">' in out and 'tok-kw' in out


def test_c8_long_text_is_flagged_never_silently_cut(eng):
    small = rb.render_text("word " * 6000)                                     # 30 000 chars: whole
    assert small["truncated"] is False and small["html"].count("word") == 6000
    big = rb.render_text("a" * (rb.MAX_TEXT + 5))
    assert big["truncated"] is True and "lh-truncated" in big["html"] and big["chars"] == rb.MAX_TEXT + 5


def test_raw_html_is_escaped_and_unsafe_fragments_fall_back(eng):
    out = html('<script>alert(1)</script> <img src=x onerror=y> [x](javascript:alert(1))')
    assert "<script" not in out and "<img" not in out and 'href="javascript' not in out and "&lt;script&gt;" in out
    assert rb.safe_fragment('<p>a</p>') and not rb.safe_fragment('<p onclick="x()">a</p>')
    assert not rb.safe_fragment('<a href="javascript:x">a</a>') and not rb.safe_fragment('<img src="https://x">')
    assert not rb.safe_fragment('<input type="text">') and rb.safe_fragment('<input type="checkbox" data-done="s">')
    assert not rb.safe_fragment('<button>Go</button>') and rb.safe_fragment('<button type="button" class="zoom">Zoom</button>')
    assert rb.safe_fragment('<svg><style>.lhv text{fill:currentColor}</style><path marker-end="url(#m1)"/></svg>')
    assert not rb.safe_fragment('<svg><style>body{display:none}</style></svg>')
    assert not rb.safe_fragment('<svg><style>.lhv{background:url(https://x)}</style></svg>')
    assert rb.safe_fragment("<p>if one = 2 then javascript: basics use url(x)</p>")   # prose is not a tag


def test_engines_unavailable_gives_escaped_text(monkeypatch):
    monkeypatch.setenv("GUIDE_HTML_ENGINES", "none")
    out = rb.render_text("**bold** $x$\n\n<b>tag</b>")
    assert out["engine"] == "escaped" and out["html"] == "<p>**bold** $x$</p><p>&lt;b&gt;tag&lt;/b&gt;</p>"
    assert rb.render_text("print(1)", kind="code")["html"] == '<pre class="md-code"><code>print(1)</code></pre>'


def test_render_request_batch_and_validation(eng):
    out = rb.render_request({"items": [{"id": "a", "text": "**x**"}, {"id": "b", "text": "x^2", "kind": "math"},
                                       {"id": "c", "text": "print(1)", "kind": "code", "lang": "python"}]})
    assert [i["id"] for i in out["items"]] == ["a", "b", "c"]
    assert out["items"][0]["html"] == "<p><strong>x</strong></p>" and out["items"][1]["engine"] == "mathml"
    assert out["items"][2]["engine"] == "codefmt"
    assert rb.render_request({"text": "*a*"})["html"] == "<p><em>a</em></p>"
    for bad in ({"text": 1}, {"text": "a", "kind": "html"}, {"text": "a", "path": "/etc"}, {"items": []},
                {"items": [{"id": "a", "text": "x"}, {"id": "a", "text": "y"}]}, {"items": [{"id": "../x", "text": "x"}]},
                {"items": [{"id": "a", "text": "x"}], "text": "y"}, {"text": "a", "lang": "py thon"}, [1]):
        with pytest.raises(ValueError):
            rb.render_request(bad)


def test_study_section_from_the_contract_renders_one_safe_section(eng, tmp_path):
    out = rb.study_section("math-analysis", "s-1-2", data_root=tmp_path)
    assert out["state"] == "ready" and out["source"] == "contract"
    assert out["section"]["title"] == "Series: Definition and Convergence" and out["section"]["index"] == 25
    assert out["prev"]["id"] == "s-1-1" and out["next"]["id"] == "s-1-3"
    assert out["html"].startswith('<article class="lesson" id="s-1-2"') and "<math" in out["html"]
    assert rb.safe_fragment(out["html"])
    assert out["glossary"]["g-partial-sum-1"]["term"] == "Partial sum"


def test_published_guide_wins_over_the_contract(eng, tmp_path):
    view, source = rb.guide_view("math-analysis", data_root=tmp_path)
    assert source == "contract"
    view = json.loads(json.dumps(view))
    view["units"][0]["sections"][0]["title"] = "Published title"
    target = tmp_path / "guides" / "math-analysis" / "learner_view.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(view), encoding="utf-8")
    out = rb.study_section("math-analysis", "s-1-1", data_root=tmp_path)
    assert out["source"] == "published" and out["section"]["title"] == "Published title"


def test_reader_skips_malformed_published_siblings(eng, tmp_path):
    import practice
    module = practice.learner_view_module(practice.APP_ROOT / "learning-protocol")
    view = module.learner_view({"units": [{"sections": [{"number": "1.1", "title": "Readable", "key_points": ["Text"]}]}]})
    view["units"][0]["sections"].insert(0, 42)
    view["units"][:0] = [None, 42, {"id": "empty", "sections": None}]
    path = tmp_path / "guides" / "math-analysis" / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    result = rb.study_section("math-analysis", "s-1-1", data_root=tmp_path)
    assert result["source"] == "published" and result["section"]["title"] == "Readable"
    view["units"][2]["sections"] = 42
    assert not practice.is_usable_published_view("math-analysis", practice.normalize_published_view(view))


def test_unknown_course_section_and_unpublished_course(eng, monkeypatch, tmp_path):
    with pytest.raises(KeyError):
        rb.study_section("not-a-course", "s-1-1", data_root=tmp_path)
    with pytest.raises(KeyError):
        rb.study_section("math-analysis", "s-99-9", data_root=tmp_path)
    with pytest.raises(ValueError):
        rb.study_section("math-analysis", "../x", data_root=tmp_path)
    import practice
    monkeypatch.setattr(practice, "package_path", lambda *a: None)
    out = rb.study_section("communication-business", "s-1-1", data_root=tmp_path)
    assert out["state"] == "not-available" and "not published" in out["detail"]


def test_dispatch_render_routes(eng, monkeypatch, tmp_path):
    monkeypatch.setattr(rb, "_app_data", lambda: tmp_path)
    assert rb.dispatch_render(None, "POST", ["render"], {"text": "**a**"}, "")["html"] == "<p><strong>a</strong></p>"
    assert rb.dispatch_render(None, "POST", ["api", "render"], {"text": "a"}, "")["engine"] == "markdown"
    got = rb.dispatch_render(None, "GET", ["courses", "math-analysis", "study", "s-1-1"], None, "")
    assert got["state"] == "ready" and got["section"]["id"] == "s-1-1"
    for method, parts in (("GET", ["render"]), ("POST", ["courses", "math-analysis", "study", "s-1-1"]), ("GET", ["outline"])):
        with pytest.raises(KeyError):
            rb.dispatch_render(None, method, parts, {}, "")
    with pytest.raises(ValueError):
        rb.dispatch_render(None, "GET", ["courses", "math-analysis", "study", "s-1-1"], None, "x=1")


def test_every_contract_section_renders_safely(eng, tmp_path):
    counts = {}
    for course in ("math-analysis", "computer-vision", "statistics"):
        view, _ = rb.guide_view(course, data_root=tmp_path)
        ids = [s["id"] for u in view["units"] for s in u["sections"]]
        states = {rb.study_section(course, sid, data_root=tmp_path)["state"] for sid in ids}
        counts[course] = (len(ids), states)
    assert counts == {"math-analysis": (18, {"ready"}), "computer-vision": (16, {"ready"}), "statistics": (24, {"ready"})}


def test_import_writes_no_bytecode_into_the_protocol(eng):
    cache = ROOT / "learning-protocol" / "tools" / "guide_html" / "__pycache__"
    stamp = sorted(p.name for p in cache.glob("*")) if cache.is_dir() else []
    rb._ENGINES.clear()
    rb.load_engines()
    after = sorted(p.name for p in cache.glob("*")) if cache.is_dir() else []
    assert after == stamp


def test_a_mathdetect_edit_changes_the_engine_stamp(tmp_path):
    """The engine cache is keyed by the engine files' mtimes. render.py imports mathdetect
    (R16 H5b), so an edit to the detector alone must change the key and reload the
    engines; without it a running hub kept the old detector until a restart."""
    import os
    real = ROOT / "learning-protocol" / "tools" / "guide_html"
    assert "from .mathdetect import" in (real / "render.py").read_text(encoding="utf-8")
    guide = tmp_path / "tools" / "guide_html"
    for name in ("__init__.py", "markdown.py", "mathml.py", "codefmt.py", "render.py", "learner_view.py",
                 "mathdetect.py", "svg/__init__.py"):
        (guide / name).parent.mkdir(parents=True, exist_ok=True)
        (guide / name).write_text("X = 1\n")
        os.utime(guide / name, ns=(1_000_000_000, 1_000_000_000))
    before = rb._stamp(guide)
    os.utime(guide / "mathdetect.py", ns=(2_000_000_000, 2_000_000_000))
    assert rb._stamp(guide) != before


@pytest.mark.parametrize("name", ["kinds/conceptual.py", "svg/plot.py", "kinds/new_kind.py"])
def test_any_engine_submodule_edit_changes_the_engine_stamp(tmp_path, name):
    """render.py imports kinds/* (which import their own siblings) and svg/* too. A stamp over
    a fixed file list kept a stale engine after an edit to any of them, and never saw a new one."""
    import os
    real = ROOT / "learning-protocol" / "tools" / "guide_html"
    assert "from . import kinds" in (real / "render.py").read_text(encoding="utf-8")
    guide = tmp_path / "tools" / "guide_html"
    for rel in ("__init__.py", "render.py", "kinds/__init__.py", "kinds/conceptual.py", "svg/__init__.py", "svg/plot.py"):
        (guide / rel).parent.mkdir(parents=True, exist_ok=True)
        (guide / rel).write_text("X = 1\n")
        os.utime(guide / rel, ns=(1_000_000_000, 1_000_000_000))
    before = rb._stamp(guide)
    path = guide / name
    if not path.exists():
        path.write_text("X = 1\n")
    os.utime(path, ns=(2_000_000_000, 2_000_000_000))
    assert rb._stamp(guide) != before


def test_safe_fragment_allows_search_filter_and_code_attributes_while_blocking_forms():
    assert rb.safe_fragment('<div><input type="search" class="vfilter" placeholder="Find a word"></div>')
    assert rb.safe_fragment('<pre class="md-code"><code>parser.add_argument("--flag", action="store_true")</code></pre>')
    assert not rb.safe_fragment('<form action="https://evil.example/post"><input type="search"></form>')
    assert not rb.safe_fragment('<input type="text">')
    assert not rb.safe_fragment('<a href="javascript:alert(1)">click</a>')


def test_tutor_renders_aligned_proof_and_legacy_options_without_changing_code(eng):
    text = r"""1. Establish the bound $a_n \le 2$.

\[
\begin{aligned}
a_{n+1}-a_n &= \frac{2-a_n}{2} \\
            &\ge 0
\end{aligned}
\]

[OPTIONS: Try one problem | Show a worked example]

```text
[OPTIONS: literal | untouched]
```
"""
    result = rb.render_text(text, engines=eng)["html"]
    assert "<mtable" in result and result.count("<mtr>") >= 2
    assert "<li>Try one problem</li>" in result and "<li>Show a worked example</li>" in result
    assert "[OPTIONS: literal | untouched]" in result


def test_math_bars_remain_inside_their_markdown_table_cell(eng):
    table = r'''| Condition | Meaning |
| --- | --- |
| $|r| < 1$ | Converges |
| \(|r| \ge 1\) | Diverges |
| $5 | $10 |
'''
    result = rb.render_text(table, engines=eng)["html"]
    assert result.count("<td>") == 6
    assert result.count("<math") == 2
    assert "<td>$5</td><td>$10</td>" in result


def test_debate_claim_and_position_render_latex_in_json(eng):
    source = r'''```lh-debate json
{"claim":"**Claim:** $a_n \to 0$", "position":"$a_n=\frac{1}{n} \neq 0$", "counter":"$\lim a_n = 0$"}
```'''
    result = rb.render_text(source, engines=eng)["html"]
    assert '<div class="lh-debate-claim"><p><strong>Claim:</strong> <math' in result
    assert "<mfrac>" in result and result.count("<math") == 3
    supported = json.dumps({"position": r"$a_n \to 0$" + "\nA second line."})
    assert rb.parse_debate(supported)["position"] == "$a_n \\to 0$\nA second line."
    assert rb.default_offer_label('video', 'limits') == 'Make narrated slides for limits?'


def test_piecewise_formula_marks_case_columns_for_readable_spacing(eng):
    formula = r"\[L = \begin{cases} 0 & |r| < 1 \\ 1 & r = 1 \end{cases}\]"
    result = rb.render_text(formula, engines=eng)["html"]
    assert '<mtable class="md-math-cases">' in result
    assert result.count('<mtd style="text-align:left">') == 4


def test_tutor_fences_render_inside_lists_and_quotes(eng):
    text = '''1. Review the ratio test.

    ```lh-offer
    {"kind":"video", "topic":"the ratio test"}
    ```

> ```visual json
> {"kind":"flow", "title":"Ratio test", "alt_text":"Compare L with 1", "nodes":["Find L","Compare"]}
> ```

> ```lh-debate json
> {"position":"Use the ratio test when it applies."}
> ```

> ```lh-offer
> {"kind":"quiz", "topic":"unfinished offer"}
'''
    result = rb.render_text(text, engines=eng)
    assert '<figure class="lh-visual"' in result['html']
    assert '<section class="lh-debate"' in result['html']
    assert 'lh-offer' not in result['html'] and 'unfinished offer' not in result['html']
    assert result['offers'] == [{'kind': 'video', 'topic': 'the ratio test',
                                 'label': 'Make narrated slides for the ratio test?'}]


def test_auto_math_prewraps_bare_subscript_shorthand_without_breaking_code_or_urls(eng):
    text = "How can a_(n+1)-a_n establish monotony? Compare (-1)^n and `a_n`, snake_case, and https://example.com/a_b."
    html = rb.render_text(text, engines=eng)["html"]
    assert html.count("<math") >= 2
    assert "<em>" not in html
    assert "<code>a_n</code>" in html
    assert "snake_case" in html
    assert 'href="https://example.com/a_b"' in html


def test_auto_math_preserves_markdown_table_columns(eng):
    text = (
        "| n | a_n | S_n | verdict |\n"
        "|---|---|---|---|\n"
        "| 1 | 1/2 | 0.5 | converges |\n"
    )
    html = rb.render_text(text, engines=eng)["html"]
    assert "<table" in html and "<th" in html
    assert html.count("<math") >= 2
    assert "<em>" not in html


def test_auto_math_handles_table_abs_and_avoids_chemical_version_slugs(eng):
    table_md = (
        "| expr | bound | note |\n"
        "|---|---|---|\n"
        "| $|a_n - L|$ | \\|a_n - L\\| | checked |\n"
    )
    table_html = rb.render_text(table_md, engines=eng)["html"]
    assert "<table" in table_html and "<math" in table_html
    prose = "Compare H_2O? No: check s-1-1 and v0.26.27 stay plain."
    prose_html = rb.render_text(prose, engines=eng)["html"]
    assert "v0.26.27" in prose_html and "s-1-1" in prose_html and "<em>" not in prose_html


def test_inline_math_steering_strip_and_all_24_unit0_topics_render_safely(eng):
    for sample in (
        "What is the place value of the digit 7 in $4732$?",
        "Expand $6(10+2)$ using the distributive property.",
        "Check $$8+3=3+8$$ inline.",
        "[STEERING steer-123: hidden note]\nCalculate $3 + 4 \\times 2$.",
        r"Two events satisfy $P(A \cap B) = \rule{1cm}{0.15mm}$.",
    ):
        html = rb.render_text(sample, engines=eng)["html"]
        assert "<math" in html
        assert "md-math" not in html
        assert "STEERING" not in html
        assert "\\rule" not in html
        assert "md-math-error" not in html

    topics = json.loads((Path(__file__).resolve().parents[1] / "setup" / "unit0-math-foundations.json").read_text(encoding="utf-8"))["topics"]
    assert len(topics) == 24
    for idx, topic in enumerate(topics):
        frag = rb._render_unit0_fragment(topic, idx + 1, len(topics), eng=eng)
        assert rb.safe_fragment(frag), f"{topic['id']} failed safe_fragment"
        assert "md-math-error" not in frag, f"{topic['id']} had md-math-error"
        assert "$$" not in frag, f"{topic['id']} had raw $$"


def test_foundation_body_keys_and_stage_case(eng):
    topic = {"id": "PY0.1", "title": "Example", "summary": "A simple start.",
             "stage": "Stage A — Basic SQL", "deep_formal_note": {"code": "CODEMARK", "sql": "SQLMARK",
             "problem": "PROBLEMMARK", "solution": "SOLUTIONMARK", "steps": ["STEPMARK"]},
             "tiered_examples": {"everyday": {"problem": "TIERMARK"}}}
    rendered = rb._render_unit0_fragment(topic, 0, 1, eng=eng, course="python")
    for value in ("Stage A — Basic SQL", "CODEMARK", "SQLMARK", "PROBLEMMARK", "SOLUTIONMARK", "STEPMARK", "TIERMARK"):
        assert value in rendered


def test_inline_unit0_and_strict_pedagogy(eng):
    module = eng["learner_view"]
    contract = {"unit0": {"topics": [{"id": "PY0.1", "title": "Start", "summary": "Foundation content"}]}, "units": []}
    view = module.learner_view(contract)
    assert view["units"][0]["id"] == "unit-0-foundations"
    assert "Foundation content" in json.dumps(view["units"])
    assert "Foundation content" not in json.dumps(view["back"])
    sys.path.insert(0, str(ROOT / "learning-protocol"))
    from tools.course_factory.pedagogy_gate import gate_pedagogy, FORWARD_JARGON
    topic = {"id": "x", "summary": "Start here.", "intuitive_explanation": "An example.",
             "worked_examples": [{"title": "empty"}], "watch_out": [{"mistake": "Error"}],
             "exercises": [{"question": "Question"}],
             "tiered_examples": {tier: {"title": "Empty"} for tier in ("everyday", "academic", "domain")}}
    fixes = gate_pedagogy({"topics": [topic]})
    assert sum("SCH01" in f for f in fixes) >= 3
    assert any("EXM01" in f for f in fixes)
    for term in ("field properties", "real analysis", "university-level analysis", "pyodide", "schwa"):
        assert FORWARD_JARGON.search(term) and rb._UNIT0_DENSE.search(term)


def test_foundation_ids_reserve_authored_names_and_keep_duplicate_topics_distinct(eng):
    module = eng["learner_view"]
    anonymous = {"title": "Repeated topic", "summary": "Same material."}
    another = {"title": "Repeated topic", "summary": "Different material."}
    reserved = module.foundation_section_id(anonymous, disambiguate=True)
    authored = {"id": reserved, "title": "Authored topic"}
    topics = [anonymous, anonymous, anonymous, another, authored]
    ids = module.foundation_section_ids(topics)
    assert len(set(ids)) == len(topics)
    assert ids[-1] == reserved
    assert module.foundation_section_ids([authored, another, anonymous, anonymous, anonymous])[1] == ids[3]
    view = module.learner_view({"unit0": {"topics": topics}})
    assert [section["id"] for section in view["units"][0]["sections"]] == ids
