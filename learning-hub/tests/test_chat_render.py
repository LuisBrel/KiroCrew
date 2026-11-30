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


def _render_widget(lang, payload):
    result = rb.render_text(f"```{lang}\n{json.dumps(payload)}\n```")
    fragment = result["html"]
    tags = Tags()
    tags.feed(fragment)
    assert result["engine"] == "markdown" and rb.safe_fragment(fragment)
    assert problems(fragment) == []
    assert all("data-lh-fallback" not in attrs for _, attrs, _ in tags.found)
    for tag, attrs, _ in tags.found:
        if tag == "pre":
            code_lang = attrs.get("data-lang") or ""
            assert code_lang != lang and not code_lang.startswith("lh-")
        if tag == "code":
            assert not any(cls.startswith("language-lh-") for cls in (attrs.get("class") or "").split())
    return fragment, tags.found


@pytest.mark.parametrize("sim_id,fields,expected", [
    ("bayes-explorer", {"prior": 0.05}, {"prior": 0.05, "population": 1000}),
    ("scope-frame-stepper", {"step": 1}, {"frames": [
        {"label": "Module", "scope": "global", "vars": {"x": 10}, "note": "The module binds x to 10."},
        {"label": "Function call", "scope": "local", "vars": {"x": 20}, "note": "The local x shadows the module binding."},
    ]}),
    ("mro-dispatch-stepper", {"cls": "D"}, {"target_class": "D", "method_name": "run"}),
    ("conv2d-stepper", {"stride": 1, "padding": 0}, {"stride": 1, "padding": 0, "kernel": [[1, 0, -1]] * 3}),
    ("search-mdp-stepper", {"gamma": 0.9}, {"mode": "mdp", "gamma": 0.9}),
    ("cloud-sla-architecture-sim", {"replicas": 2}, {
        "preset": "availability", "tiers": [{"name": "API Gateway", "sla": 0.999, "replicas": 2}],
    }),
    ("german-syntax-builder", {"clause": "weil"}, {"sentence_mode": "nebensatz", "connector": "weil"}),
    ("spanish-contrast-lab", {"pair": "ser-estar"}, {"focus": "ser_estar"}),
    ("comm-framework-studio", {"model": "4-ears"}, {"preset": "four-ears", "utterance": "The report is due today."}),
    ("argument-evidence-mapper", {"claim": "AI needs evals"}, {"claim": "AI needs evals"}),
    ("series-ratio-plot", {"state": {"n": 8}}, {"preset": "geometric", "n_terms": 8}),
    ("sql-join-explorer", {"join": "left"}, {"join_type": "LEFT", "left_key": "id"}),
    ("function-shift-explorer", {"config": {"a": 2}}, {"preset": "quadratic", "a": 2}),
    ("distribution-ci-explorer", {"n": 25}, {"preset": "normal_ci", "n": 25}),
])
def test_minimal_and_aliased_simulators_render(sim_id, fields, expected):
    for payload in ({"sim_id": sim_id}, {"sim_id": sim_id, **fields}):
        _, tags = _render_widget("lh-sim", payload)
        [spec] = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in tags if "data-sim-spec" in attrs]
        assert spec["sim_id"] == sim_id
    assert expected.items() <= spec["params"].items()


@pytest.mark.parametrize("payload,expected", [
    pytest.param({"sim_id": "distribution-ci-explorer", "n": 50, "confidence": 0.99},
                 {"n": 50, "alpha": 0.01}, id="sim-ci-99"),
    pytest.param({"sim_id": "mro-dispatch-stepper", "step": 1, "method": "run"},
                 {"method_name": "run"}, id="sim-mro-1"),
    pytest.param({"sim_id": "conv2d-stepper", "kernel": "blur", "stride": 1, "padding": 1},
                 {"kernel": [[1 / 9] * 3] * 3, "stride": 1, "padding": 1}, id="sim-conv-blur"),
    pytest.param({"sim_id": "search-mdp-stepper", "algo": "a_star", "step": 2},
                 {"mode": "search", "algorithm": "astar"}, id="sim-mdp-astar"),
    pytest.param({"sim_id": "cloud-sla-architecture-sim", "mode": "parallel", "tiers": [99.9, 99.9]},
                 {"preset": "availability", "topology": "parallel", "tiers": [
                     {"name": "Tier 1", "sla": 0.999, "replicas": 1},
                     {"name": "Tier 2", "sla": 0.999, "replicas": 1},
                 ]}, id="sim-cloud-par"),
    pytest.param({"sim_id": "comm-framework-studio", "framework": "STAR"},
                 {"preset": "four-ears"}, id="sim-comm-star"),
    pytest.param({"sim_id": "argument-evidence-mapper", "claim": "Unit tests catch regressions",
                  "evidence": ["Caught 12 bugs"], "rebuttal": "Mocks can hide integration issues"},
                 {"claim": "Unit tests catch regressions", "rebuttal": "Mocks can hide integration issues",
                  "evidence": [{"id": "e1", "text": "Caught 12 bugs", "strength": 3, "source_type": "empirical"}]},
                 id="sim-arg-full"),
    pytest.param({"sim_id": "distribution-ci-explorer", "config": {"ci": 0.9}},
                 {"alpha": 0.1}, id="confidence-alias"),
    pytest.param({"sim_id": "mro-dispatch-stepper", "params": {"method": "draw", "step": 0}},
                 {"method_name": "draw"}, id="nondefault-method"),
    pytest.param({"sim_id": "conv2d-stepper", "kernel": "edge"},
                 {"kernel": [[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]]}, id="edge-kernel"),
    pytest.param({"sim_id": "conv2d-stepper", "kernel": "sharpen"},
                 {"kernel": [[0, -1, 0], [-1, 5, -1], [0, -1, 0]]}, id="sharpen-kernel"),
    pytest.param({"sim_id": "conv2d-stepper", "kernel": "sobel_x"},
                 {"kernel": [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]}, id="sobel-x-kernel"),
    pytest.param({"sim_id": "search-mdp-stepper", "algorithm": "a_star"},
                 {"algorithm": "astar"}, id="algorithm-spelling"),
    pytest.param({"sim_id": "cloud-sla-architecture-sim", "topology": "parallel", "services": [0.99]},
                 {"topology": "parallel", "tiers": [{"name": "Tier 1", "sla": 0.99, "replicas": 1}]},
                 id="services-alias"),
    pytest.param({"sim_id": "comm-framework-studio", "model": "STAR"},
                 {"preset": "four-ears"}, id="model-alias"),
    pytest.param({"sim_id": "argument-evidence-mapper", "counterargument": "Coverage can be uneven."},
                 {"rebuttal": "Coverage can be uneven."}, id="counterargument-alias"),
])
def test_stress_test_simulator_payloads_render(payload, expected):
    _, tags = _render_widget("lh-sim", payload)
    [spec] = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in tags if "data-sim-spec" in attrs]
    assert spec["sim_id"] == payload["sim_id"]
    assert expected.items() <= spec["params"].items()


@pytest.mark.parametrize("sim_id,fields,expected", [
    pytest.param("series-ratio-plot", {"r": 0.1, "n": 4}, {"r": 0.1, "n_terms": 4}, id="analysis-four-terms"),
    pytest.param("series-ratio-plot", {"r": -2.0, "n": 1}, {"r": -2.0, "n_terms": 1}, id="analysis-one-term"),
    pytest.param("series-ratio-plot", {"params": {"r": 2.0, "n_terms": 40}},
                 {"r": 2.0, "n_terms": 40}, id="analysis-upper-bound"),
    *[
        pytest.param("search-mdp-stepper", {"algo": algo, "gamma": 0.9, "step": 0},
                     {"mode": "search", "algorithm": canonical, "step": 0}, id=f"ai-{algo}")
        for algo, canonical in [("bfs", "bfs"), ("dfs", "dfs"), ("ucs", "ucs"), ("a_star", "astar"), ("astar", "astar")]
    ],
    *[
        pytest.param("search-mdp-stepper", {"algo": algo, "gamma": 0.9, "step": 0},
                     {"mode": "mdp", "gamma": 0.9, "step": 0}, id=f"ai-{algo}")
        for algo in ("value_iteration", "mdp")
    ],
    pytest.param("search-mdp-stepper", {"params": {"algorithm": "VALUE_ITERATION", "gamma": 0.99, "step": 20}},
                 {"mode": "mdp", "gamma": 0.99, "step": 20}, id="ai-mdp-final-iteration"),
    pytest.param("search-mdp-stepper", {"mode": "search", "algorithm": "BFS", "gamma": 0.9, "step": 2},
                 {"mode": "search", "algorithm": "bfs", "step": 2}, id="ai-explicit-search-step"),
    *[
        pytest.param("cloud-sla-architecture-sim", {"mode": mode, "tiers": [99.9, 99.95]},
                     {"topology": topology, "tiers": [
                         {"name": "Tier 1", "sla": 0.999, "replicas": 1},
                         {"name": "Tier 2", "sla": 0.9995, "replicas": 1},
                     ]}, id=f"cloud-{mode}")
        for mode, topology in [("serial", "series"), ("parallel", "parallel"), ("hybrid", "hybrid")]
    ],
    pytest.param("cloud-sla-architecture-sim", {"params": {"topology": "HYBRID", "tiers": [0.99, 99.9, 99.95, 0.98, 99.5]}},
                 {"topology": "hybrid", "tiers": [
                     {"name": f"Tier {i}", "sla": sla, "replicas": 1}
                     for i, sla in enumerate([0.99, 0.999, 0.9995, 0.98, 0.995], start=1)
                 ]}, id="cloud-five-mixed-unit-tiers"),
    *[
        pytest.param("spanish-contrast-lab", {"pair": pair}, {"focus": focus}, id=f"spanish-{pair}")
        for pair, focus in [("preterite-imperfect", "past_aspect"), ("indicative-subjunctive", "mood_subjunctive"),
                            ("saber-conocer", "saber_conocer"), ("Por-Para", "por_para")]
    ],
    pytest.param("spanish-contrast-lab", {"focus": "indicativo-subjuntivo"}, {"focus": "mood_subjunctive"},
                 id="spanish-canonical-field-with-alias"),
    *[
        pytest.param("comm-framework-studio", {"framework": framework}, {"preset": "four-ears", "framework": canonical},
                     id=f"communication-{canonical}")
        for framework, canonical in [("STAR", "star"), ("PREP", "prep"), ("PYRAMID", "pyramid"), ("NVC", "nvc"), ("sCqA", "scqa")]
    ],
    pytest.param("comm-framework-studio", {"framework": "4-EARS"}, {"preset": "four-ears"}, id="communication-4-ears"),
    pytest.param("comm-framework-studio", {"params": {"model": "Pyramid Principle"}}, {"framework": "pyramid"},
                 id="communication-model-full-name"),
])
def test_simulator_edge_case_matrix(sim_id, fields, expected):
    _, tags = _render_widget("lh-sim", {"sim_id": sim_id, **fields})
    [spec] = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in tags if "data-sim-spec" in attrs]
    assert spec["sim_id"] == sim_id
    assert expected.items() <= spec["params"].items()


def test_past_aspect_scene_normalizes_the_observed_provider_fields():
    scene = "Mientras Rosa leía, sonó el timbre"
    _, tags = _render_widget("lh-sim", {"sim_id": "spanish-contrast-lab",
                                       "params": {"focus": "imperfecto_indefinido", "scene": scene,
                                                  "task": "classificar_fondo_cambio"}})
    [spec] = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in tags if "data-sim-spec" in attrs]
    assert spec["params"] == {"focus": "past_aspect", "scene": scene}


@pytest.mark.parametrize("fields", [
    {"focus": "por_para", "scene": "Mientras Rosa leía, sonó el timbre"},
    {"focus": "past_aspect", "scene": "<details>hint</details>"},
    {"focus": "past_aspect", "scene": "x" * 281},
    {"focus": "past_aspect", "scene": "Llovía cuando entramos.", "task": "arbitrary_task"},
    {"focus": "past_aspect", "task": "classificar_fondo_cambio"},
])
def test_spanish_scene_is_bounded_and_keeps_unknown_requests_explicit(fields):
    payload = json.dumps({"sim_id": "spanish-contrast-lab", "params": fields})
    fragment = rb.render_text(f"```lh-sim\n{payload}\n```")["html"]
    assert rb.safe_fragment(fragment) and 'data-part="sim-error"' in fragment
    assert "data-sim-spec" not in fragment


def test_german_two_verb_sentence_keeps_its_empty_middle_and_explicit_starting_mode():
    _, tags = _render_widget("lh-sim", {"sim_id": "german-syntax-builder",
                                       "params": {"sentence_mode": "nebensatz", "connector": "dass",
                                                  "slots": {"vorfeld": "Wir", "verb1": "dürfen", "verb2": "gehen"}}})
    [spec] = [json.loads(attrs["data-sim-spec"]) for _, attrs, _ in tags if "data-sim-spec" in attrs]
    assert spec["params"] == {"sentence_mode": "nebensatz", "connector": "dass",
                              "slots": {"vorfeld": "Wir", "verb1": "dürfen", "mittelfeld": [], "verb2": "gehen"}}
    assert rb.render_sims.parse_sim(json.dumps(spec)) == spec


@pytest.mark.parametrize("fields,expected", [
    pytest.param({"choices": {"A": "4", "B": "7", "C": "9"}, "correct": "B"},
                 {"options": ["4", "7", "9"], "correct_index": 1}, id="chk-mcq-letters"),
    pytest.param({"options": {"C": "7", "A": "4"}, "answer": "C"},
                 {"options": ["4", "7"], "correct_index": 1}, id="sparse-labels"),
    pytest.param({"options": {"C": "7", "A": "4"}, "answer": "7"},
                 {"options": ["4", "7"], "correct_index": 1}, id="option-text"),
])
def test_lettered_multiple_choice_payloads_render(fields, expected):
    _, tags = _render_widget("lh-check", {"type": "multiple_choice", "prompt": "Which is prime?", **fields})
    [spec] = [json.loads(attrs["data-check-spec"]) for _, attrs, _ in tags if "data-check-spec" in attrs]
    assert spec["mcq"] == expected


@pytest.mark.parametrize("lang,payload,attr,value", [
    pytest.param("lh-check", {"kind": "numeric", "question": "What is 2 + 2?", "answer": 4},
                 "data-part", "check-host", id="numeric"),
    pytest.param("lh-check", {"kind": "blank", "question": "Das ist ____ Buch.", "answer": "ein"},
                 "data-part", "check-host", id="cloze-blank"),
    pytest.param("visual", FLOW, "data-kind", "flow", id="visual-flow"),
    pytest.param("lh-debate", {"position": "Tests clarify what a model can do.", "counter": "Tests have limited coverage."},
                 "data-part", "debate", id="debate"),
    pytest.param("lh-check", {"kind": "mcq", "question": "Which is inert? <img src=x onerror=alert(1)>",
                             "choices": ["<script>alert(1)</script>", "Text"], "answer": 1},
                 "data-part", "check-host", id="mcq-xss"),
])
def test_inline_artifacts_render_without_fallback(lang, payload, attr, value):
    fragment, tags = _render_widget(lang, payload)
    [host] = [attrs for _, attrs, _ in tags if attrs.get(attr) == value]
    if lang == "lh-check":
        spec = json.loads(host["data-check-spec"])
        if payload["kind"] == "numeric":
            assert spec["numeric"] == {"expected": 4.0, "tolerance": 0.05}
        elif payload["kind"] == "blank":
            assert spec["kind"] == "cloze"
            assert spec["cloze"]["template"] == "Das ist {{blank}} Buch."
            assert spec["cloze"]["blanks"] == [{"accepted": ["ein"]}]
        else:
            assert "&lt;img src=x onerror=alert(1)&gt;" in fragment
            assert spec["mcq"] == {"options": payload["choices"], "correct_index": 1}


@pytest.mark.parametrize("fields", [
    {"expected": 0},
    {"value": 0},
    {"numeric": {"expected": 0}},
    {"numeric": {"tolerance": 0}, "answer": 0},
])
def test_numeric_answer_aliases_keep_zero(fields):
    spec = rb.render_checks.parse_check(json.dumps({"kind": "numeric", "prompt": "What is 1 - 1?", **fields}))
    assert spec["numeric"] == {"expected": 0, "tolerance": fields.get("numeric", {}).get("tolerance", 0.05)}


@pytest.mark.parametrize("fields", [
    {"kind": "fill", "prompt": "I ___ ready.", "expected": "am"},
    {"kind": "fill_in_blank", "template": "I ___ ready.", "blanks": "am"},
    {"type": "fill-in-the-blank", "question": "I ___ ready.", "cloze": {"blanks": ["am"]}},
    {"kind": "cloze", "cloze": {"template": "I {{blank}} ready.", "blanks": [{"accepted": ["am"]}]}},
])
def test_cloze_aliases_render_the_same_blank(fields):
    spec = rb.render_checks.parse_check(json.dumps(fields))
    assert spec["kind"] == "cloze"
    assert spec["cloze"] == {"template": "I {{blank}} ready.", "blanks": [{"accepted": ["am"]}], "case_sensitive": False}


@pytest.mark.parametrize("lang,body", [
    ("lh-sim", "{malformed"),
    ("lh-sim", '{"sim_id":"conv2d-stepper","stride":true}'),
    ("lh-sim", '{"sim_id":"series-ratio-plot","n":0}'),
    ("lh-sim", '{"sim_id":"series-ratio-plot","r":2.01}'),
    ("lh-sim", '{"sim_id":"search-mdp-stepper","gamma":1}'),
    ("lh-sim", '{"sim_id":"search-mdp-stepper","algo":"bfs","gamma":true,"step":0}'),
    ("lh-sim", '{"sim_id":"search-mdp-stepper","algo":"value_iteration","step":21}'),
    ("lh-sim", '{"sim_id":"cloud-sla-architecture-sim","replicas":7}'),
    ("lh-sim", '{"sim_id":"cloud-sla-architecture-sim","mode":"hybrid","tiers":[99.9,100]}'),
    ("lh-sim", '{"sim_id":"spanish-contrast-lab","pair":"unknown"}'),
    ("lh-sim", '{"sim_id":"comm-framework-studio","framework":"unknown"}'),
    ("lh-sim", '{"sim_id":"argument-evidence-mapper","claim":"<script>alert(1)</script>"}'),
    ("lh-check", '{"kind":"mcq","question":"Pick one.","choices":["A","B"]}'),
    ("lh-check", '{"kind":"numeric","question":"What is 2 + 2?","numeric":{"tolerance":0}}'),
    ("lh-check", '{"kind":"blank","question":"I ___ ready."}'),
    ("lh-check", '{"kind":"blank","template":"___ and ____","answer":"one"}'),
])
def test_partial_artifacts_with_invalid_values_or_missing_answers_fall_back(lang, body):
    fragment = rb.render_text(f"```{lang}\n{body}\n```")["html"]
    assert 'data-lh-fallback="true"' in fragment
    assert 'data-check-spec=' not in fragment and 'data-sim-spec=' not in fragment
    assert problems(fragment) == []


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


def test_absolute_distance_line_and_negated_implication_render():
    import render_sims
    for op in ("le", "lt", "ge", "gt"):
        params = {"center": -2, "radius": 3, "relation": op}
        spec = {"sim_id": "absolute-distance-line", "params": params}
        assert render_sims.parse_sim(json.dumps(spec))["params"] == params
    spec["params"]["radius"] = -1
    assert render_sims.parse_sim(json.dumps(spec)) is None
    assert "<mo>⇏</mo>" in rb.render_text(r"\nRightarrow", kind="math")["html"]
