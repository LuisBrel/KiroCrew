"""R15 G4: tutor reply rendering through backend/render_bridge.py (the guide's one renderer).

Diagrams: a fenced ``visual`` JSON spec is drawn by A4's SVG engine. Safety: hostile
markdown, HTML, LaTeX, SVG and links come out with nothing that can run, load or submit,
judged structurally on the parsed fragment. Bundle: no credential string ships in the app.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

LH = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / "backend"))
import render_bridge as rb  # noqa: E402

ENG = rb.load_engines()
FLOW = {"kind": "flow", "title": "Ratio test <b>steps</b>", "alt_text": "Three steps of the ratio test.",
        "nodes": ["Form |a(n+1)/a(n)|", "Take the limit L", "L < 1: converges"]}

HOSTILE = [
    "<script>window.__pwned=1</script>", "<img src=x onerror=alert(1)>", "<svg onload=alert(1)><circle/></svg>",
    "<svg><foreignObject><div onclick=alert(1)>x</div></foreignObject></svg>", "<iframe src=https://example.com></iframe>",
    "<object data=x></object><embed src=x>", "<div style=\"position:fixed;inset:0;background:red\">cover</div>",
    "<style>body{display:none}</style>", "<link rel=stylesheet href=https://example.com/x.css>", "<form action=https://e.com><input name=a></form>",
    "[click](javascript:alert(1))", "[click](  JaVaScRiPt:alert(1))", "[d](data:text/html,<script>alert(1)</script>)",
    "[v](vbscript:msgbox(1))", "<a href=\"java&#115;cript:alert(1)\">y</a>", "![pixel](https://example.com/track.png)",
    "$\\href{javascript:alert(1)}{x}$", "$x<script>alert(1)</script>$", "\\[\\style{background:url(https://e.com)}{x}\\]",
    "$\\unicode{<img src=x onerror=alert(1)>}$", "```html\n<script>alert(1)</script>\n```",
    "```visual\n" + json.dumps({"kind": "flow", "title": "</title><script>alert(1)</script>", "alt_text": "<img src=x onerror=1>",
                               "nodes": ["<script>alert(1)</script>", "</text><foreignObject>z</foreignObject>", {"label": "a\" onload=\"x", "detail": "javascript:alert(1)"}]}) + "\n```",
    "```visual\n{\"kind\": \"image_asset\", \"src\": \"https://example.com/x.png\"}\n```",
    "| a | <script>x</script> |\n|---|---|\n| [l](javascript:1) | <img src=x> |",
    "<math><maction actiontype=statusline xlink:href=javascript:alert(1)>x</maction></math>",
]

DENY = {"script", "iframe", "frame", "object", "embed", "applet", "img", "image", "picture", "video", "audio", "source", "track",
        "link", "meta", "base", "form", "textarea", "select", "option", "foreignobject", "use", "animate", "set", "portal", "template", "noscript"}
URL_ATTRS = {"href", "xlink:href", "src", "srcset", "action", "formaction", "poster", "background"}
SAFE_URL = re.compile(r"^(?:#[A-Za-z0-9_.:-]+|https?://\S+)$", re.I)
# The only style values A4 emits outside SVG: table/array alignment and \\boxed (markdown.py:506, mathml.py:639, :735).
ENGINE_STYLE = re.compile(r"^(?:text-align:(?:left|center|right)|border:1px solid;padding:0\.15em 0\.3em)$")


class Tags(HTMLParser):
    """Every element with its attributes and whether it sits inside an <svg>."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        self.found.append((tag.lower(), dict(attrs), "svg" in self.stack or tag.lower() == "svg"))
        if tag.lower() not in {"br", "hr", "input", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "stop"}:
            self.stack.append(tag.lower())

    def handle_endtag(self, tag):
        if tag.lower() in self.stack:
            while self.stack and self.stack.pop() != tag.lower():
                pass


def problems(fragment):
    p = Tags()
    p.feed(fragment)
    out = []
    for tag, attrs, in_svg in p.found:
        if tag in DENY:
            out.append(f"<{tag}>")
        if tag == "style" and not in_svg:
            out.append("<style> outside svg")
        if tag == "input" and (attrs.get("type") or "").lower() != "checkbox":
            out.append("input")
        if tag == "button" and (attrs.get("type") or "").lower() != "button":
            out.append("button")
        for name, value in attrs.items():
            value = value or ""
            if name.startswith("on"):
                out.append(f"{tag}[{name}]")
            if name in URL_ATTRS and not SAFE_URL.match(value.strip()):
                out.append(f"{tag}[{name}={value[:40]}]")
            if re.search(r"javascript:|vbscript:|data:|expression\s*\(", value, re.I):
                out.append(f"{tag}[{name}] active value")
            if name == "style" and not in_svg and not ENGINE_STYLE.match(value):
                out.append(f"{tag}[style] outside svg")
            if name == "style" and re.search(r"url\(\s*(?!#)|@import|position\s*:\s*fixed", value, re.I):
                out.append(f"{tag}[style] loads or covers")
    return out


def test_engines_include_the_svg_renderer():
    assert {"markdown", "mathml", "codefmt", "svg"} <= set(ENG)


def test_a_visual_fence_becomes_the_guides_svg_figure_beside_math_code_and_a_table():
    text = ("Steps:\n\n```visual\n" + json.dumps(FLOW) + "\n```\n\nSo $\\frac{1}{2} < 1$.\n\n"
            "```python\nprint(sum(0.5 ** k for k in range(9)))\n```\n\n| test | best for |\n|---|---|\n| ratio | factorials |")
    out = rb.render_text(text)
    html = out["html"]
    assert out["engine"] == "markdown" and rb.safe_fragment(html)
    assert html.count('<figure class="lh-visual" data-kind="flow">') == 1
    assert 'role="img"' in html and "<figcaption>Ratio test &lt;b&gt;steps&lt;/b&gt;</figcaption>" in html
    assert "<math" in html and "<mfrac>" in html and "<table>" in html and 'class="tok-bi"' in html
    assert "```" not in html and '"kind"' not in html and problems(html) == []


@pytest.mark.parametrize("single_escaped", [False, True])
def test_flat_simulator_and_quick_check_payloads_render_together(single_escaped):
    question = r"Does $\sum_{n=0}^{\infty} (0.5)^n$ converge?"
    options = ["Yes, to 2", "No, diverges", "Yes, to 1"]
    check = json.dumps({"kind": "mcq", "question": question, "options": options, "answer": 0})
    if single_escaped:
        check = check.replace("\\\\", "\\")
    text = (
        'Try these:\n\n'
        '```lh-sim\n{"sim_id": "series-ratio-plot", "r": 0.5, "n": 6}\n```\n\n'
        '```lh-sim\n{"sim_id": "sql-join-explorer", "join": "LEFT"}\n```\n\n'
        f'```lh-check\n{check}\n```'
    )
    result = rb.render_text(text)
    parser = Tags()
    parser.feed(result["html"])
    sims = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in parser.found if "data-sim-spec" in attrs]
    checks = [json.loads(attrs["data-check-spec"]) for _, attrs, _ in parser.found if "data-check-spec" in attrs]

    assert result["engine"] == "markdown"
    assert [sim["sim_id"] for sim in sims] == ["series-ratio-plot", "sql-join-explorer"]
    assert sims[0]["params"]["r"] == 0.5 and sims[0]["params"]["n_terms"] == 6
    assert sims[1]["params"]["join_type"] == "LEFT"
    assert len(checks) == 1
    assert checks[0]["prompt"] == question
    assert checks[0]["mcq"] == {"options": options, "correct_index": 0}
    assert 'data-lh-fallback' not in result["html"] and problems(result["html"]) == []


def test_invalid_simulators_leave_mount_slots_and_invalid_checks_hide_answers():
    text = (
        '```lh-sim\n{"widget": "unknown", "label": "<b>raw</b>"}\n```\n\n'
        '> ```lh-sim\n> {"sim": "series-ratio-plot", "state": {"n": 6}}\n> ```\n\n'
        '```lh-sim\n{"id": "sql-join-explorer", "config": {"join": "LEFT"}}\n```\n\n'
        '```lh-sim\n{"id": "bayes-explorer"}\n```\n\n'
        '```lh-check\n{"type": "multiple_choice", "prompt": "Pick one.", '
        '"choices": ["Hidden answer", "Another answer"], "correct": 3}\n```'
    )
    result = rb.render_text(text)["html"]
    assert result.count('data-part="sim-host"') == 2
    assert result.count('data-lh-fallback="true"') == 2
    assert '<details><summary>Details</summary><pre' in result
    assert '&lt;b&gt;raw&lt;/b&gt;' in result
    assert result.count('<pre') == 2 and problems(result) == []
    assert 'Quick check unavailable — ask the tutor to retry.' in result
    assert 'Hidden answer' not in result


@pytest.mark.parametrize("answer_field", ["answer", "correct", "answer_index"])
def test_multiple_choice_type_and_choice_aliases(answer_field):
    body = json.dumps({"type": "multiple_choice", "prompt": "Pick one.", "choices": ["One", "Two"], answer_field: 0})
    spec = rb.render_checks.parse_check(body)
    assert spec["kind"] == "mcq"
    assert spec["mcq"] == {"options": ["One", "Two"], "correct_index": 0}


def test_engine_alignment_and_boxed_styles_are_the_only_styles_outside_svg():
    html = rb.render_text("| a | b |\n|:-:|--:|\n| 1 | 2 |\n\n$\\boxed{x}$")["html"]
    assert 'style="text-align:center"' in html and problems(html) == []


def test_an_undrawable_spec_shows_its_description_as_code_with_a_plain_note():
    for body in ('{"kind": "nope"}', "{not json", json.dumps({"kind": "flow", "nodes": []}), "x" * (rb.MAX_VISUAL_JSON + 1)):
        html = rb.render_text("```visual\n" + body + "\n```")["html"]
        assert "lh-visual-error" in html and "could not be drawn" in html and "<svg" not in html
        assert problems(html) == []


def test_visual_lines_inside_other_fences_stay_code_and_placeholders_cannot_be_forged():
    inner = "````markdown\n```visual\n" + json.dumps(FLOW) + "\n```\n````"
    html = rb.render_text(inner)["html"]
    assert "<svg" not in html and '"kind": "flow"' in html and "language-markdown" in html
    forged = rb.render_text("LHVIS000000000000N0\n\n```visual\n" + json.dumps(FLOW) + "\n```")["html"]
    assert forged.count("<svg") == 1 and "LHVIS000000000000N0" in forged


def test_at_most_twelve_diagrams_are_drawn_per_reply():
    text = "\n\n".join("```visual\n" + json.dumps(FLOW) + "\n```" for _ in range(rb.MAX_VISUALS + 2))
    html = rb.render_text(text)["html"]
    assert html.count("<svg") == rb.MAX_VISUALS and rb.safe_fragment(html)


@pytest.mark.parametrize("text", HOSTILE, ids=range(len(HOSTILE)))
def test_hostile_input_renders_with_nothing_that_can_run_load_or_submit(text):
    out = rb.render_text(text)
    assert rb.safe_fragment(out["html"]), out["html"][:300]
    assert problems(out["html"]) == [], out["html"][:300]


def test_hostile_batch_through_the_route_is_safe_too():
    payload = {"items": [{"id": f"h{i}", "text": t} for i, t in enumerate(HOSTILE)]}
    out = rb.dispatch_render(None, "POST", ["render"], payload, "")
    assert len(out["items"]) == len(HOSTILE)
    for item in out["items"]:
        assert problems(item["html"]) == [], item["id"]


# ------------------------------------------------------------------ no credential in the bundle

TEXT_SUFFIXES = {".mjs", ".js", ".css", ".html", ".json", ".py", ".md", ".txt", ".svg"}
# Case-sensitive on purpose: home.mjs has an ID_TOKEN regex constant (an id matcher, not a credential).
CREDENTIAL = [
    re.compile(r"\bmc_token"), re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{8,}"), re.compile(r"[Aa]uthorization['\"]?\s*[:=]"),
    re.compile(r"[?&](?:token|access_token|api_key)="), re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    re.compile(r"\b(?:access_token|id_token|refresh_token|api_key|client_secret)\b"), re.compile(r"\bgenerate_token\s*\("),
    re.compile(r"\b(?:token_auth|token_secret|refresh_tokens)\b"), re.compile(r"document\.cookie"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"), re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def bundle_files():
    for root in (LH / "ui", LH / "backend"):
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES and "__pycache__" not in path.parts:
                yield path


def test_no_credential_string_or_token_handling_ships_in_the_app_bundle():
    files = list(bundle_files())
    assert len(files) > 30
    hits = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in CREDENTIAL:
            for m in pattern.finditer(text):
                hits.append(f"{path.relative_to(LH).as_posix()}: {m.group(0)[:40]}")
    assert hits == []


def test_the_scan_would_catch_a_credential():
    sample = "fetch('/api/models?token=abc'); headers.Authorization = 'Bearer abcdefghijklmnop'; mc_token_8080"
    assert sum(1 for p in CREDENTIAL if p.search(sample)) >= 3
