"""Preserve exact learner inputs for supported no-flip Conv2D exercises."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_modes, tutor_worked_visual


SIM = "conv2d-stepper"
ORIGINAL = ("Build a tiny interactive stepper so I can move a kernel across four rows [1,2,1,0], [0,3,4,2], "
            "[3,1,2,1], [4,5,0,2]. Use kernel [[1,0],[0,-1]], stride 2, no padding, and the cross-correlation "
            "convention without flipping. Let me compare the first two windows.")
PADDED = ("Let me use a native stepper for cross-correlation with no flip. Input matrix: "
          "[[2,−1,0,3], [1,4,2,−2], [0,3,5,1]]. Kernel K = [[0,2], [-1,0.5]]. "
          "Use stride of 1 and zero padding of 1 cell on each side. Let me compare the first two windows.")
RECTANGULAR = ("Show an interactive cross-correlation stepper with the kernel as written. "
               "Image = [[3,1,2,5,4], [0,6,7,1,3], [8,2,0,4,9]]. "
               "Kernel [[1,0,-1], [2,-1,0]], stride=2, padding=0. Please let me advance to the second window.")
WRITTEN_ORDER = ("Give me an interactive cross-correlation stepper with image [[1,2,0],[3,4,0],[0,0,0]], "
                 "kernel [[1,2],[0,0]], stride 1 and zero padding 0. Keep the kernel in written order, "
                 "start at the top-left window and say which products give its result.")
VALUES = [
    {"input": [[1,2,1,0],[0,3,4,2],[3,1,2,1],[4,5,0,2]], "kernel": [[1,0],[0,-1]], "stride": 2, "padding": 0},
    {"input": [[2,-1,0,3],[1,4,2,-2],[0,3,5,1]], "kernel": [[0,2],[-1,0.5]], "stride": 1, "padding": 1},
    {"input": [[3,1,2,5,4],[0,6,7,1,3],[8,2,0,4,9]], "kernel": [[1,0,-1],[2,-1,0]], "stride": 2, "padding": 0},
    {"input": [[1,2,0],[3,4,0],[0,0,0]], "kernel": [[1,2],[0,0]], "stride": 1, "padding": 0},
]


@pytest.mark.parametrize("question,params", zip((ORIGINAL, PADDED, RECTANGULAR, WRITTEN_ORDER), VALUES))
def test_supplied_inputs_reach_tutor_metadata_without_rotation(monkeypatch, question, params):
    metadata = {}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *_args, **_kwargs: {
        "available_tools": {"simulators": [SIM]},
    })
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *_args, **_kwargs: {})
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, "computer-vision", {}, {"id": "fresh", "carry_context": False},
        SimpleNamespace(key="learning-computer-vision-fresh", messages=[]), "default", question,
        tools=("@learning-hub:computer-vision",), local_source={}, reply_metadata=metadata,
    ))
    assert metadata["learningHubWorkedVisual"] == {"sim_id": SIM, "params": params}
    assert "learningHubRequestedExplorer" not in metadata
    assert "multiplies each input window by the kernel as written" in prompt
    assert "Keep the kernel orientation unchanged." in prompt
    assert "Next step advances one window." in prompt
    assert "Leave simulator markup and application implementation to the app." in prompt
    assert "```lh-sim" not in prompt
    assert prompt.endswith("Learner message:\n" + question)


@pytest.mark.parametrize("question", [
    ORIGINAL.replace("cross-correlation convention without flipping", "true convolution with flipping"),
    ORIGINAL.replace(" without flipping", ""),
    ORIGINAL.replace("cross-correlation convention", "unspecified convolution convention"),
    ORIGINAL.replace("the cross-correlation convention", "avoid cross-correlation"),
    ORIGINAL + " Also rotate the kernel for me.",
    ORIGINAL + " Multiply the kernel by 2 before using it.",
    ORIGINAL.replace("stride 2", "stride 3"),
    ORIGINAL.replace("stride 2", "stride 1×2"),
    ORIGINAL.replace("stride 2", "stride 1 or 2"),
    ORIGINAL.replace("stride 2, ", ""),
    ORIGINAL.replace("no padding", "padding 2"),
    ORIGINAL.replace("no padding", "reflection padding 1"),
    ORIGINAL.replace("no padding", "padding 1 on top and bottom only"),
    ORIGINAL.replace("no padding", "zero padding"),
    ORIGINAL.replace("[4,5,0,2]", "[4,5,0]"),
    ORIGINAL.replace("[[1,0],[0,-1]]", "[[1,0],[0,-1]] / 2"),
    ORIGINAL.replace("[[1,0],[0,-1]]", "[[1,0],[0,-1]], [[0,-1],[1,0]]"),
    ORIGINAL.replace("[[1,0],[0,-1]]", "[[11,0],[0,-1]]"),
    ORIGINAL.replace("[[1,0],[0,-1]]", "[[1,0],[0,true]]"),
    ORIGINAL + " Give me the source code.",
    ORIGINAL + " Include your implementation.",
    ORIGINAL + " Just text, don't show the widget.",
    ORIGINAL + " No hints or answers.",
    "Use only this message. " + ORIGINAL,
    ("Interactive cross-correlation without flipping. Input [[1,2,3],[3,4,5],[5,6,7]]. "
     "Kernel [[1,0,0],[0,1,0],[0,0,1]], stride 2, no padding."),
])
def test_unsupported_ambiguous_and_nonrender_requests_get_no_substitute(question):
    assert tutor_worked_visual.select("computer-vision", question, "default", "default") is None
    assert tutor_modes.requested_explorer("computer-vision", question, {"simulators": [SIM]}, "default") is None


def test_scoped_fallback_remains_text_and_preserves_generic_conv2d():
    brief = {"available_tools": {"simulators": [SIM]}}
    prompt = tutor_modes.coaching_frame("default", "manual", brief, course_id="computer-vision",
                                      user_message=ORIGINAL.replace("stride 2", "stride 3"))
    assert "Leave out simulator markup and claims of mounted controls." in prompt
    assert "```lh-sim" not in prompt
    assert tutor_modes.requested_explorer("computer-vision", "Show an interactive stride demo.",
                                         brief["available_tools"], "default") == SIM
    assert tutor_worked_visual.select("python", ORIGINAL, "default", "default") is None
    assert tutor_worked_visual.select("computer-vision", ORIGINAL, "default", "recall") is None


COMPARE = ("Go deeper with the same sizes. Use image [[1,2,0],[3,4,0],[0,0,0]] and kernel [[1,2],[0,0]]. "
           "My top-left cross-correlation value is 5. Check it, then compute the top-left mathematical "
           "convolution with the kernel flipped.")
VALID_PREVIOUS = "Briefly explain a 2×2 valid stride-1 output so I understand the geometry."
RECT_COMPARE = (
    "Use image [[2,-1,4,0],[3,5,-2,7],[1,0,6,-3]] and kernel [[2,-1,0],[1,3,-2]], no padding. "
    "What are the top-left cross-correlation and mathematical convolution values?"
)
PAD_COMPARE = (
    "Use image [[2,-1,3,4],[0,5,-2,1],[7,2,1,-1]] and kernel [[2,0,-1],[1.5,-0.5,3]], "
    "padding 1 and stride 2. Compare the top-left cross-correlation and mathematical convolution."
)


@pytest.mark.parametrize("question,prior,correlation,convolution", [
    (COMPARE, VALID_PREVIOUS, "(1 × 1) + (2 × 2) + (3 × 0) + (4 × 0) = 5",
     "(1 × 0) + (2 × 0) + (3 × 2) + (4 × 1) = 10"),
    (RECT_COMPARE, "", "(2 × 2) + (-1 × -1) + (4 × 0) + (3 × 1) + (5 × 3) + (-2 × -2) = 27",
     "(2 × -2) + (-1 × 3) + (4 × 1) + (3 × 0) + (5 × -1) + (-2 × 2) = -12"),
    (PAD_COMPARE, "", "(0 × 2) + (0 × 0) + (0 × -1) + (0 × 3/2) + (2 × -1/2) + (-1 × 3) = -4",
     "(0 × 3) + (0 × -1/2) + (0 × 3/2) + (0 × -1) + (2 × 0) + (-1 × 2) = -2"),
])
def test_exact_top_left_math_is_grounded_in_the_requested_orientation(question, prior, correlation, convolution):
    guidance = tutor_worked_visual.convolution_comparison(question, prior)
    assert correlation in guidance and convolution in guidance


@pytest.mark.parametrize("question,prior", [
    (COMPARE, ""),
    (COMPARE.replace("same sizes", "new example"), VALID_PREVIOUS),
    (COMPARE + " Give me only a hint, no answer.", VALID_PREVIOUS),
    (COMPARE + " Use reflection padding 1.", VALID_PREVIOUS),
    (RECT_COMPARE.replace("no padding", "no padding or padding 1"), ""),
    (RECT_COMPARE.replace("[-1", "[true").replace("[2,-1,4,0]", "[2,true,4,0]"), ""),
    (RECT_COMPARE.replace("[[2,-1,0],[1,3,-2]]", "[[2,-1,0],[1,3,-2]] / 2"), ""),
    (PAD_COMPARE.replace("padding 1", "vertical padding 1"), ""),
])
def test_comparison_respects_ambiguous_scopes_and_withheld_answers(question, prior):
    assert not tutor_worked_visual.convolution_comparison(question, prior)


def test_native_tutor_prompt_checks_the_original_convolution_error(monkeypatch):
    metadata = {}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *_args, **_kwargs: {})
    slot = SimpleNamespace(key="learning-computer-vision-fresh", messages=[
        {"role": "user", "content": VALID_PREVIOUS},
        {"role": "assistant", "content": "The filter fits twice along each axis."},
    ])
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, "computer-vision", {}, {"id": "fresh", "carry_context": False},
        slot, "default", COMPARE, local_source={}, reply_metadata=metadata,
    ))
    assert "Mathematical convolution with the kernel reversed on both axes [[0, 0], [2, 1]]" in prompt
    assert "(1 × 0) + (2 × 0) + (3 × 2) + (4 × 1) = 10" in prompt
    assert "learningHubWorkedVisual" not in metadata
    assert prompt.endswith("Learner message:\n" + COMPARE)
