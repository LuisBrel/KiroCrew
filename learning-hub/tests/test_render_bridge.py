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
    assert out["section"]["title"] == "Series: Definition and Convergence" and out["section"]["index"] == 18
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


def test_unknown_course_section_and_unpublished_course(eng, tmp_path):
    with pytest.raises(KeyError):
        rb.study_section("not-a-course", "s-1-1", data_root=tmp_path)
    with pytest.raises(KeyError):
        rb.study_section("math-analysis", "s-99-9", data_root=tmp_path)
    with pytest.raises(ValueError):
        rb.study_section("math-analysis", "../x", data_root=tmp_path)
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
