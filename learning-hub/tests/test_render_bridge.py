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


def test_teaching_reference_keeps_whole_fields_from_only_the_registered_section(monkeypatch):
    ptr = "/units/0/sections/0"
    section = {"id": "s-1", "ptr": ptr, "blocks": [
        {"atom": ptr + "/summary", "text": "For positive denominators, compare these ratios."},
        {"atom": ptr + "/explanation", "text": "lengthy explanation " * 220},
        {"atom": ptr + "/intuition", "text": "The intersection can also be empty."},
        {"atom": ptr + "/quiz/0/answer", "text": "held-out answer"},
        {"atom": "/units/0/sections/1/summary", "text": "different section"}]}
    unit = {"id": "u-1", "sections": [section]}
    monkeypatch.setattr(rb, "guide_view", lambda course: ({"units": [unit]}, "published"))
    assert rb.teaching_reference("statistics", "u-1", "s-1") == {
        "summary": section["blocks"][0]["text"], "intuition": section["blocks"][2]["text"]}
    assert rb.teaching_reference("statistics", "u-2", "s-1") == {}
    assert rb.teaching_reference("statistics", "u-1", "s-2") == {}
    section["blocks"].append({"kind": "deflist", "data": {"items": [
        {"data": {"term": {"atom": ptr + "/definitions/0/term", "text": "Conditional probability"},
                  "definition": {"atom": ptr + "/definitions/0/definition", "text": "A probability given an event of positive probability."}}},
        {"data": {"term": {"atom": ptr + "/definitions/1/term", "text": "Probability"},
                  "definition": {"atom": ptr + "/quiz/0/answer", "text": "held-out answer"}}},
    ]}})
    result = rb.teaching_reference("statistics", "u-1", "s-1", question="Define conditional probability.")
    assert result["definitions"] == {"Conditional probability": "A probability given an event of positive probability."}
    assert "held-out answer" not in str(result)
    unit["sections"].append(section)
    assert rb.teaching_reference("statistics", "u-1", "s-1") == {}


def test_foundation_reference_uses_only_teaching_fields(monkeypatch):
    monkeypatch.setattr(rb, "_load_unit0_rich", lambda *, course: {"found-a": {
        "summary": "Local names", "plain_english_hook": "Where can you use this name?", "answer": "hidden"}})
    assert rb.teaching_reference("python", rb.UNIT0_ID, "found-a") == {
        "summary": "Local names", "intuition": "Where can you use this name?"}
    assert rb.teaching_reference("python", rb.UNIT0_ID, "missing") == {}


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
    view = module.learner_view({"unit0": {"topics": [{"title": "Foundation"}]},
                                "units": [{"sections": [{"number": "1.1", "title": "Readable", "key_points": ["Text"]}]}]})
    view["units"][1]["sections"][:0] = [42, {}]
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


def test_auto_math_keeps_strong_sequence_formulas_and_prose_separate(eng):
    source = (
        "- Explicit: **a_n = a_1 + (n − 1)d**  \n"
        "- Recursive: **a_n = a_{n−1} + d** for n ≥ 2, with seed **a_1**\n\n"
        "| Purpose | Explicit formula | Recursive formula |\n"
        "|---|---|---|\n"
        "| Jump straight to a term | **a_n = f(n)** | — |\n"
        "| Step from one term to the next | — | **a_{n+1} = g(a_n)**, with seed **a_1** |\n"
        "| **Arithmetic** | **a_n = a_1 + (n − 1)d** | **a_n = a_{n−1} + d** for n ≥ 2 |"
    )
    result = html(source, engines=eng)
    assert "<li>Explicit: <strong><math" in result
    assert "<li>Recursive: <strong><math" in result
    assert "a_n = a_1 + (n − 1)d</annotation></semantics></math></strong>" in result
    assert result.count("a_n = a_{n−1} + d</annotation></semantics></math></strong> for <math") == 2
    assert "a_{n+1} = g(a_n)</annotation></semantics></math></strong>, with seed <strong><math" in result
    assert "<td><strong>Arithmetic</strong></td>" in result
    assert result.count("<td>") == 9
    assert "**" not in result


def test_auto_math_keeps_strong_labels_explicit_math_code_and_links(eng):
    source = (
        "**Concept:** **a_n and $a_1$**. Also **a_n and `**a_n**`**. "
        "See [docs](https://example.com/a_b) and https://example.com/a_b.\n\n"
        "```text\n**a_n = a_1 + d**\n```"
    )
    result = html(source, engines=eng)
    assert "<strong>Concept:</strong> <strong><math" in result
    assert "a_1</annotation></semantics></math></strong>" in result
    assert "a_n</annotation></semantics></math> and <code>**a_n**</code></strong>" in result
    assert result.count('href="https://example.com/a_b"') == 2
    assert '<code class="language-text">**a_n = a_1 + d**</code>' in result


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


def test_foundation_application_distinguishes_checks_actions_and_math(eng):
    topic = {
        "id": "P0.1",
        "title": "Place value",
        "considerations": ["**Line up place values** before adding decimals."],
        "procedure": [
            {"title": "Add each column", "action": "Start with the ones.", "write": "$2 + 1 = 3$"},
            "Estimate the result as a check.",
        ],
    }
    rendered = rb._render_unit0_fragment(topic, 0, 1, eng=eng)
    assert '<h5>Before you start</h5><ul><li><strong>Line up place values</strong>' in rendered
    assert '<h5>Steps</h5><ol class="steps"><li><strong>Add each column</strong>' in rendered
    assert '<math' in rendered and 'Estimate the result as a check.' in rendered
    assert rb.safe_fragment(rendered)


def test_bundled_foundations_open_without_a_syllabus_guide(eng, monkeypatch):
    import service

    monkeypatch.setattr(rb, "guide_view", lambda *args, **kwargs: (None, None))
    monkeypatch.setattr(service, "published_outline", lambda course, **kwargs: service._no_outline(course, "No publication"))
    outline = service.course_outline("sql-databases")
    assert outline["source"] == "foundations" and outline["units"][0]["id"] == rb.UNIT0_ID
    selected = outline["units"][0]["sections"][0]["id"]
    result = rb.study_section("sql-databases", selected, engines=eng)
    assert result["state"] == "ready" and result["section"]["id"] == selected
    assert rb.study_section("sql-databases", "s-1-1", engines=eng)["state"] == "not-available"


def test_legacy_contract_reader_reserves_authored_foundation_ids(eng, monkeypatch, tmp_path):
    module = eng["learner_view"]
    anonymous = {"title": "Alpha"}
    authored_id = module.foundation_section_id(anonymous)
    contract = {"unit0": {"topics": [anonymous, {"title": "Beta", "id": authored_id}]}}
    view = module.learner_view(contract)
    sections = view["units"][0]["sections"]
    sections[0]["id"] = "s-u0-1"
    sections[0].pop("id_origin")
    sections[1].pop("id_origin")
    monkeypatch.setattr(rb, "_contract_view", lambda *args, **kwargs: view)
    result = rb.study_section("math-analysis", authored_id, data_root=tmp_path, engines=eng)
    assert result["source"] == "contract" and result["section"]["title"] == "Beta"
    normalized, _ = rb.guide_view("math-analysis", data_root=tmp_path, engines=eng)
    assert [section["id"] for section in normalized["units"][0]["sections"]] == module.foundation_section_ids(
        contract["unit0"]["topics"]
    )


def test_study_wording_applies_only_to_the_matching_published_atom(eng, monkeypatch, tmp_path):
    from hashlib import sha256
    import study_wording

    original = "An abstract definition."
    guide = eng["learner_view"].learner_view({"units": [{"sections": [
        {"number": "1.1", "title": "Sequences", "summary": original, "intuition": "Keep this example."},
        {"number": "1.2", "title": "Series", "summary": "The learner already has a newer revision."},
    ]}]})
    path = tmp_path / "guides" / "math-analysis" / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(guide))
    digest = sha256(original.encode()).hexdigest()
    wording = tmp_path / "study-wording.json"
    wording.write_text(json.dumps({"courses": {"math-analysis": [
        {"atom": f"/units/0/sections/{i}/summary", "before_sha256": digest,
         "text": "Start with a numbered **list** of terms."} for i in range(2)
    ]}}))
    monkeypatch.setattr(study_wording, "EDIT_PATH", wording)
    first = rb.study_section("math-analysis", "s-1-1", data_root=tmp_path, engines=eng)["html"]
    second = rb.study_section("math-analysis", "s-1-2", data_root=tmp_path, engines=eng)["html"]
    assert "<strong>list</strong>" in first and "Keep this example." in first and original not in first
    assert "newer revision" in second and "numbered" not in second
    assert original in path.read_text()


def test_published_oop_summary_distinguishes_an_inherited_match_from_extra_delegation(eng, monkeypatch, tmp_path):
    original = ("Inheritance shares behavior along an is-a hierarchy, whereas composition builds complex components "
                "from smaller collaborators (has-a) and delegates work. Polymorphism lets interchangeable implementations "
                "honor a shared interface. For an ordinary method call, look up the method in the class of the actual "
                "object and follow that class’s method resolution order (MRO). The first matching implementation runs. "
                "A parent implementation is not called automatically.")
    guide = eng["learner_view"].learner_view({"units": [{"sections": [
        {"number": "1.1", "title": "Another lesson", "summary": original},
        {"number": "1.2", "title": "Method dispatch", "summary": original, "explanation": "A separate explanation."},
    ]}]})
    course = "oop-functional-python"
    path = tmp_path / "guides" / course / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(guide), encoding="utf-8")
    before = path.read_bytes()
    monkeypatch.setattr(rb, "_app_data", lambda: tmp_path)
    section = rb.study_section(course, "s-1-2", engines=eng)
    assert section["source"] == "published"
    text = "including an inherited one when no earlier class in the MRO defines the method"
    assert text in section["html"] and "running it does not also run a base implementation" in section["html"]
    reference = rb.teaching_reference(course, "u1", "s-1-2")
    assert text in reference["summary"] and reference["explanation"] == "A separate explanation."
    assert rb.teaching_reference(course, "u1", "s-1-1")["summary"] == original
    assert path.read_bytes() == before


def test_study_wording_preserves_untouched_text_that_references_an_edited_atom(eng, monkeypatch, tmp_path):
    from hashlib import sha256
    import study_wording

    old = ("The old explanation connects the indexed terms to their values and gives a concrete example "
           "for revisiting the result in an exercise.")
    package = {"units": [{"sections": [
        {"number": "1.1", "title": "Sequences", "key_points": [old], "summary": old, "intuition": old},
    ]}]}
    view = eng["learner_view"].learner_view(package)
    rows = view["units"][0]["sections"][0]["blocks"]
    assert next(row for row in rows if (row.get("atom") or "").endswith("/summary"))["kind"] == "ref"
    digest = sha256(old.encode()).hexdigest()
    config = tmp_path / "study-wording.json"
    config.write_text(json.dumps({"courses": {"math-analysis": [
        {"atom": "/units/0/sections/0/key_points/0", "before_sha256": digest, "text": "The revised key point."},
        {"atom": "/units/0/sections/0/summary", "before_sha256": digest, "text": "The revised summary."},
    ]}}))
    monkeypatch.setattr(study_wording, "EDIT_PATH", config)
    revised = study_wording.apply(view, "math-analysis")
    html = eng["render"].render_section(revised, "s-1-1")
    assert "The revised key point." in html and "The revised summary." in html
    assert old in html and "same as above" not in html
    assert "The revised summary." not in json.dumps(view)


def test_study_misconception_retrieval_requires_same_pair_and_section():
    pointer = "/units/4/sections/0"
    prefix = pointer + "/misconceptions/0/"
    premise = {"atom": prefix + "misconception", "text": "Assigning in a function changes the global variable."}
    correction = {"atom": prefix + "correction", "text": "A bare assignment normally binds a local name."}
    item = {"data": {"first": premise, "second": correction}}
    section = {"blocks": [{"kind": "caution", "data": {"items": [item]}}]}
    question = "Does assigning a name in a function always change the global binding?"
    assert rb._matching_correction(section, pointer, question) == correction["text"]
    assert rb._matching_correction(section, pointer, "How are tuples compared?") is None
    correction["atom"] = pointer + "/quiz/0/answer"
    assert rb._matching_correction(section, pointer, question) is None
