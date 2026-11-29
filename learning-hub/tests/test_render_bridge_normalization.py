"""Tutor shorthand renders through the same debate and SVG paths as canonical replies."""
import json
from pathlib import Path
import sys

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
def test_course_tutor_prompt_allows_two_simulators_and_one_visual(course_id):
    agent = LH / "agents" / f"{course_id}.json"
    prompt = json.loads(agent.read_text(encoding="utf-8"))["prompt"]
    assert "Interactive Simulators (`lh-sim`): Max 1 per reply" not in prompt
    interactive = prompt.split("INTERACTIVE CHIPS, INLINE CHECKS, SIMULATORS & NATIVE ACTIONS:\n")[1]
    assert "Interactive Simulators (`lh-sim`): Max 2 per reply" in interactive
    visual = next(line for line in interactive.splitlines() if "Visual Diagrams (`visual`):" in line)
    assert "At most 1 fenced ```visual JSON block per reply" in visual and "course-relevant" in visual


@pytest.mark.parametrize("course_id", COURSES)
def test_coaching_frame_guides_modality_selection_for_each_course(course_id):
    frame = tutor_modes.coaching_frame("default", "manual", {}, course_id=course_id)
    ladder = next(line for line in frame.splitlines() if line.startswith("Modality Decision Ladder:"))
    for phrase in ("MathML", "$...$", r"\[...\]", "`visual` SVG", "static structure, contrast, or plots",
                   "`lh-sim` (max 2 per reply)", "interactive exploration", "`lh-check` for active recall",
                   "`lh-debate` for argumentation", "`lh-project` or the worksheet for code/SQL"):
        assert phrase in ladder
