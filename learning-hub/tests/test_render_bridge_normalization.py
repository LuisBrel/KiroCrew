"""Tutor shorthand renders through the same debate and SVG paths as canonical replies."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import pytest

LH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
from course_catalog import COURSES  # noqa: E402
import render_bridge as rb  # noqa: E402
import tutor_modes  # noqa: E402


@pytest.fixture(scope="module")
def engines():
    return rb.load_engines(LH / "learning-protocol")


@pytest.mark.parametrize("verdict,rating", [
    ("strong", "strong"), ("Solid", "strong"), ("sound", "strong"), ("PASS", "strong"),
    ("partial", "partial"), ("mixed", "partial"), ("developing", "partial"),
    ("weak", "weak"), ("flawed", "weak"), ("fallacy", "weak"), ("fail", "weak"),
    ("", "partial"),
])
def test_bare_debate_verdict_gets_a_rating_and_nonempty_text(engines, verdict, rating):
    html = rb._debate_html(engines, json.dumps({"position": "A claim needs evidence.", "verdict": verdict}))
    assert f'data-part="debate-verdict" data-rating="{rating}"' in html
    assert f'<div class="lh-debate-body"><p>{rb.DEBATE_RATINGS[rating]}</p></div>' in html
    assert rb.safe_fragment(html)


@pytest.mark.parametrize("verdict,rating", [
    ("Strong: you used the relevant evidence.", "strong"),
    ("You gave evidence for the first premise.", "partial"),
    ({"rating": "weak", "text": "The conclusion needs a warrant."}, "weak"),
])
def test_debate_renders_verdict_before_the_next_question(engines, verdict, rating):
    payload = {"position": "A claim needs evidence.", "verdict": verdict, "your_turn": "What is your warrant?"}
    html = rb._debate_html(engines, json.dumps(payload))
    assert html.index(f'data-part="debate-verdict" data-rating="{rating}"') < html.index('data-part="debate-turn"')
    assert (verdict if isinstance(verdict, str) else verdict["text"]) in html
    assert "What is your warrant?" in html


def test_debate_verdict_and_next_question_escape_hostile_markup(engines):
    payload = {"position": "Check the evidence.", "verdict": "Weak: <script>alert(1)</script>",
               "your_turn": "<img src=x onerror=alert(1)>"}
    html = rb._debate_html(engines, json.dumps(payload))
    assert 'data-rating="weak"' in html and 'data-part="debate-turn"' in html
    assert "&lt;script&gt;" in html and "&lt;img" in html
    assert rb.safe_fragment(html)


def visual_html(engines, kind, **fields):
    return rb._visual_html(engines, json.dumps({"kind": kind, **fields}))


def assert_svg(html, kind):
    assert f'data-kind="{kind}"' in html
    assert '<svg ' in html and 'viewBox="0 0 ' in html
    assert "lh-visual-error" not in html
    assert rb.safe_fragment(html)


MINIMAL_VISUAL_KINDS = (
    "camera", "image_comparison", "acquisition_comparison", "frequency_pair", "sampling_grid", "eye_optics",
    "neural_network", "segmentation", "unet", "detection", "tracking", "room_prepositions", "case_roles",
    "stack_frames", "data_split", "metric_grid", "cafe_menu", "sample_comparison",
)
VISUAL_FIELDS = {
    "flow": {"nodes": [{"label": "Read input"}, {"label": "Return result"}]},
    "sequence": {"nodes": [{"label": "Request"}, {"label": "Reply"}]},
    "timeline": {"events": [{"label": "Day one"}, {"label": "Day two"}]},
    "contrast": {"nodes": [{"label": "Before"}, {"label": "After"}]},
    "concept_map": {"root": "Data", "nodes": [{"label": "Tables"}, {"label": "Indexes"}]},
    "mind_map": {"root": "Study", "nodes": [{"label": "Recall"}, {"label": "Practice"}]},
    "reference_graph": {
        "names": [{"id": "a", "label": "alias"}],
        "objects": [{"id": "o", "label": "List"}],
        "links": [{"from": "a", "to": "o"}],
    },
    "matrix": {"panels": [{"values": [[1, 2], [3, 4]]}]},
    "sentence_lanes": {"columns": ["Subject", "Verb"], "rows": [["Ich", "lerne"]]},
    "plot": {"x_label": "Time", "y_label": "Distance", "series": [{"x": [0, 1], "y": [0, 2]}]},
    "layered_stack": {"columns": ["SaaS"], "layers": [{"label": "Runtime", "owners": ["provider"]}]},
    "architecture": {
        "nodes": [{"id": "ui", "label": "Client", "col": 1}, {"id": "server", "label": "Server", "col": 2}],
        "edges": [{"from": "ui", "to": "server"}],
    },
}


def render_fence(engines, lang, body):
    result = rb.render_text(f"```{lang}\n{body}\n```", engines=engines)
    assert result["engine"] == "markdown"
    return result["html"]


def test_visual_examples_cover_the_svg_registry(engines):
    assert set(MINIMAL_VISUAL_KINDS).isdisjoint(VISUAL_FIELDS)
    assert set(MINIMAL_VISUAL_KINDS) | set(VISUAL_FIELDS) == set(engines["svg"].KINDS)


@pytest.mark.parametrize("kind", [*MINIMAL_VISUAL_KINDS, *VISUAL_FIELDS])
def test_every_svg_kind_renders_from_a_tutor_fence(engines, kind):
    payload = {"kind": kind, **VISUAL_FIELDS.get(kind, {})}
    html = render_fence(engines, "visual", json.dumps(payload))
    assert_svg(html, kind)


@pytest.mark.parametrize("kind,fields,labels", [
    pytest.param("flow", {"nodes": ["Read", "Write"]}, ("Read", "Write"), id="flow"),
    pytest.param("sequence", {"nodes": ["Request", "Reply"]}, ("Request", "Reply"), id="sequence"),
    pytest.param("concept_map", {"root": "Data", "nodes": ["Tables", "Indexes"]},
                 ("Data", "Tables", "Indexes"), id="concept-map"),
    pytest.param("mind_map", {"root": "Study", "nodes": ["Recall", "Practice"]},
                 ("Study", "Recall", "Practice"), id="mind-map"),
    pytest.param("timeline", {"items": ["Draft", "Review"]}, ("Draft", "Review"), id="timeline-items"),
    pytest.param("timeline", {"nodes": ["Draft", "Review"]}, ("Draft", "Review"), id="timeline-nodes"),
    pytest.param("architecture", {"nodes": ["Client", "Server"],
                                   "edges": [{"source": "Client", "target": "Server", "label": "HTTP"}]},
                 ("Client", "Server", "HTTP"), id="architecture"),
    pytest.param("layered_stack", {"cols": ["SaaS"], "layers": [{"label": "Runtime", "owners": ["provider"]}]},
                 ("SaaS", "Runtime", "Provider"), id="layered-stack"),
    pytest.param("sentence_lanes", {"columns": ["Subject", "Verb"], "lanes": [["Ich", "lerne"]]},
                 ("Subject", "Verb", "Ich", "lerne"), id="sentence-lanes"),
])
def test_visual_shorthand_renders_its_labels(engines, kind, fields, labels):
    html = render_fence(engines, "visual", json.dumps({"kind": kind, **fields}))
    assert_svg(html, kind)
    for label in labels:
        assert f">{label}</tspan>" in html


def test_compact_reference_graph_renders_two_names_for_one_object(engines):
    # Reference graphs use explicit IDs and links even when the tutor omits visual metadata.
    html = render_fence(engines, "visual", json.dumps({
        "kind": "reference_graph",
        "names": [{"id": "a", "label": "original"}, {"id": "b", "label": "alias"}],
        "objects": [{"id": "o", "label": "Shared list"}],
        "links": [{"from": "a", "to": "o"}, {"from": "b", "to": "o"}],
    }))
    assert_svg(html, "reference_graph")
    assert html.count("marker-end=") == 2
    for label in ("original", "alias", "Shared list"):
        assert f">{label}</tspan>" in html


@pytest.mark.parametrize("body,kind,labels", [
    pytest.param("flowchart TD\nA[Input] -->|validate| B[Output]", "flowchart",
                 ("Input", "validate", "Output"), id="flowchart-td"),
    pytest.param("graph LR\nA{Check} -->|pass| B[Accept]\nA -->|fail| C[Retry]", "flowchart",
                 ("Check", "pass → Accept", "fail → Retry"), id="graph-lr"),
    pytest.param("sequenceDiagram\nactor A as Learner\nparticipant B as Tutor\nA->>B: Ask a question\nB->A: Explain",
                 "sequence", ("Learner → Tutor", "Ask a question", "Tutor → Learner", "Explain"), id="sequence"),
    pytest.param("mindmap\n  root((Study))\n    Practice\n      Quizzes\n    Rest", "mindmap",
                 ("Study", "Rest", "Practice → Quizzes"), id="mindmap"),
])
def test_supported_mermaid_fences_render_svg_with_diagram_text(engines, body, kind, labels):
    html = render_fence(engines, "mermaid", body)
    assert_svg(html, f"mermaid-{kind}")
    assert '<pre class="md-code"' not in html
    spans = ET.fromstring(html).findall(".//{http://www.w3.org/2000/svg}tspan")
    visible_text = " ".join(span.text or "" for span in spans)
    for label in labels:
        assert label in visible_text


@pytest.mark.parametrize("body", [
    pytest.param("gantt\n    title Study plan\n    dateFormat YYYY-MM-DD\n    Read :2026-01-01, 1d", id="gantt"),
    pytest.param('pie\n    title <b>Study time</b>\n    "Reading" : 60\n    "Practice" : 40', id="pie"),
])
def test_unsupported_mermaid_fences_stay_visible_as_code(engines, body):
    html = render_fence(engines, "mermaid", body)
    pre = ET.fromstring(html)
    assert pre.tag == "pre" and pre.get("class") == "md-code" and pre.get("data-lang") == "mermaid"
    assert pre.findtext("code") == body
    assert "<svg" not in html and "lh-visual-error" not in html
    assert rb.safe_fragment(html)


@pytest.mark.parametrize("field", ["rows", "values", "data"])
def test_matrix_shorthand_renders_cells_and_caption(engines, field):
    html = visual_html(engines, "matrix", title="Input <matrix>", **{field: [[42, -71], [19, 38]]})
    assert_svg(html, "matrix")
    assert "<figcaption>Input &lt;matrix&gt;</figcaption>" in html
    assert ">42</tspan>" in html and ">38</tspan>" in html


@pytest.mark.parametrize("rows", [[[1], [2, 3]], [], [[]], [1, 2], [[[1]]]])
def test_invalid_matrix_shorthand_shows_safe_fallback(engines, rows):
    html = visual_html(engines, "matrix", title="<script>bad()</script>", rows=rows)
    assert 'class="lh-visual lh-visual-error"' in html and "<svg" not in html
    assert "&lt;script&gt;bad()&lt;/script&gt;" in html and rb.safe_fragment(html)


@pytest.mark.parametrize("fields", [
    {"points": [[1, 2], [3, 4]], "name": "Samples"},
    {"x": [1, 3], "y": [2, 4], "label": "Samples"},
    {"series": [{"name": "Samples", "data": [[1, 2], [3, 4]]}]},
    {"series": [{"label": "Samples", "x": [1, 3], "y": [2, 4]}]},
])
def test_plot_shorthand_renders_the_same_samples_and_legend(engines, fields):
    html = visual_html(engines, "plot", **fields)
    assert_svg(html, "plot")
    canonical = visual_html(engines, "plot", x_label="x", y_label="y",
                            series=[{"label": "Samples", "x": [1, 3], "y": [2, 4]}])
    assert html.split('<polyline points="')[1].split('"')[0] == canonical.split('<polyline points="')[1].split('"')[0]
    assert ">Samples</tspan>" in html


def test_single_point_plot_handles_constant_axes(engines):
    html = visual_html(engines, "plot", points=[[3, 5]], mode="points")
    assert_svg(html, "plot")
    assert "<circle " in html


@pytest.mark.parametrize("fields", [
    {"points": [[1, 2], [3, float("nan")]]},
    {"x": [1, float("inf")], "y": [2, 4]},
    {"series": [{"data": [[0, float("-inf")]]}]},
    {"points": [[1, 2]], "annotations": [{"x": "NaN", "y": 2}]},
    {"x": [1, 2], "y": [3]},
    {"points": [[1, 2], [3]]},
])
def test_invalid_plot_shows_safe_fallback(engines, fields):
    html = visual_html(engines, "plot", **fields)
    assert 'class="lh-visual lh-visual-error"' in html and "<svg" not in html
    assert rb.safe_fragment(html)


@pytest.mark.parametrize("left,right", [("left", "right"), ("a", "b"), ("before", "after")])
def test_contrast_shorthand_renders_comparison_nodes(engines, left, right):
    html = visual_html(engines, "contrast", **{
        left: {"title": "Input", "text": "Raw <sample>"}, right: "Output",
    })
    assert_svg(html, "contrast")
    assert ">Input</tspan>" in html and ">Output</tspan>" in html
    assert "Raw &lt;sample&gt;" in html


@pytest.mark.parametrize("course_id", COURSES)
def test_course_tutor_prompt_allows_one_simulator_and_one_visual(course_id):
    agent = LH / "agents" / f"{course_id}.json"
    prompt = json.loads(agent.read_text(encoding="utf-8"))["prompt"]
    interactive = prompt.split("INTERACTIVE CHIPS, INLINE CHECKS, SIMULATORS & NATIVE ACTIONS:\n")[1]
    assert "Interactive Simulators (`lh-sim`): At most one per reply" in interactive
    visual = next(line for line in interactive.splitlines() if "Visual Diagrams (`visual`):" in line)
    assert "At most 1 fenced ```visual JSON block per reply" in visual and "course-relevant" in visual


@pytest.mark.parametrize("course_id", COURSES)
def test_coaching_frame_guides_modality_selection_for_each_course(course_id):
    frame = tutor_modes.coaching_frame("default", "manual", {}, course_id=course_id)
    assert "Use at most one relevant lh-sim and up to two lh-check blocks" in frame
    assert "only available_tools.allowlisted_actions" in frame
    assert "continue with a suitable in-chat task" in frame


def test_oop_dispatch_framing_keeps_inherited_lookup_and_unaided_trace_distinct():
    lesson = dict(course_id="oop-functional-python", intent="in_chat")
    frame = tutor_modes.coaching_frame("default", "manual", user_message="How do inherited methods run?", **lesson)
    assert "first match, which can be inherited" in frame
    assert "named base call as examples" in frame and "may reach a sibling" in frame
    unaided = tutor_modes.coaching_frame("coach", "manual", user_message="Give me an MRO trace without answers.", **lesson)
    assert "privately check the actual method resolution order" in unaided
    assert "each delegated method exists" in unaided and "Leave the trace and outputs for the learner" in unaided
    assert "first match, which can be inherited" not in unaided
    unrelated = tutor_modes.coaching_frame("default", "manual", user_message="Explain pure functions.", **lesson)
    assert "each delegated method exists" not in unrelated
    supplied_only = tutor_modes.coaching_frame("default", "manual", **lesson,
        user_message="Explain method dispatch. Use only this supplied passage.")
    assert "first match, which can be inherited" not in supplied_only


def test_repair_extra_dollars_only_on_a_standalone_tex_line(engines):
    source = r'$$\forall\,\varepsilon > 0,\quad |a_n-L| < \varepsilon.$$$$'
    expected = source[:-2]
    assert rb._normalize_inline_math(source) == expected
    rendered = rb.render_text(source, engines=engines)['html']
    assert rb.render_text(expected, engines=engines)['html'] == rendered
    assert rb._normalize_inline_math('```text\n' + source + '\n```') == '```text\n' + source + '\n```'
    assert rb._normalize_inline_math('The total is $$$$ in this example.') == 'The total is $$$$ in this example.'


def test_two_line_simulator_with_json_params_uses_the_canonical_schema(engines):
    shorthand = 'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":0.05}'
    canonical = json.dumps({'sim_id': 'sequence-tolerance', 'params': {'preset': 'reciprocal', 'epsilon': 0.05}})
    assert rb.render_text(f'```lh-sim\n{shorthand}\n```', engines=engines)['html'] == \
        rb.render_text(f'```lh-sim\n{canonical}\n```', engines=engines)['html']


@pytest.mark.parametrize('shorthand', [
    'sim_id: unknown-widget\nparams: {"epsilon":0.05}',
    'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":0.005}',
    'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":0.05,"epsilon":0.07}',
    'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":0.05,"extra":true}',
    'sim_id: sequence-tolerance\nparams: {"preset":"reciprocal","epsilon":"0.05"}',
    'sim_id: sequence-tolerance\nparams:\n  epsilon: 0.05',
    'sim_id: sequence-tolerance\nparams: [0.05]',
    'sim_id: sequence-tolerance\nparams: {"epsilon":0.05}\ntitle: Extra line',
    'params: {"epsilon":0.05}\nsim_id: sequence-tolerance',
    'sim_id: sequence-tolerance\nparams: {"epsilon":0.05',
])
def test_invalid_two_line_shorthand_keeps_the_existing_simulator_fallback(engines, shorthand):
    html = rb.render_text(f'```lh-sim\n{shorthand}\n```', engines=engines)['html']
    assert 'data-part="sim-error"' in html
    assert 'data-sim-spec' not in html
