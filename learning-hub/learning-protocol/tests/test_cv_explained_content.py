"""Numerical and teaching-contract regressions for the explained CV edition.

These checks use the actual authored answers. They do not certify every
scientific statement, source passage or rendered page in the course.
"""
import hashlib
import json
import math
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

from tools.unified_study_guide import glossary_groups

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def course():
    return json.loads((ROOT / "input/introduction_to_computer_vision/study_package.json").read_text())


def records(course):
    """Collect explicit content IDs, including practice inside studios."""
    found = {}
    def visit(value):
        if isinstance(value, dict):
            if isinstance(value.get("id"), str):
                found[value["id"]] = value
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
    visit(course)
    return found


def numbers(text):
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", str(text))
    return [float(value) for value in re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?", text)]


def contains_number(text, expected, tolerance=0):
    assert any(abs(actual - float(expected)) <= tolerance for actual in numbers(text)), (
        f"Expected {float(expected)} in authored result: {text}"
    )


def support(item):
    for field in ("question", "answer", "answer_explanation", "answer_example"):
        assert isinstance(item.get(field), str) and item[field].strip(), (item.get("id"), field)


@pytest.mark.parametrize("identifier", [
    "CV-CLEAR-EYE-CAMERA", "CV-CLEAR-RODS", "CV-CLEAR-DEFINITIONS-1",
    "CV-CLEAR-PERCEPTION", "CV-CLEAR-CAMERA-CHOICE", "CV-CLEAR-FNUMBER",
    "CV-CLEAR-FOV", "CV-CLEAR-CONTROLS", "CV-CLEAR-LENS-PLAN",
    "CV-CLEAR-CCD-CMOS", "CV-CLEAR-BAYER-GREEN", "CV-CLEAR-DEMOSAIC",
    "CV-CLEAR-RGB", "CV-CLEAR-STORAGE", "CV-CLEAR-DEFINITIONS-3",
    "CV-CLEAR-SIGNAL-CHAIN",
])
def test_requested_cv_topics_have_answer_explanation_and_example(course, identifier):
    # Topic IDs are maintained slots, not matching an exact paragraph version.
    support(records(course)[identifier])


def test_human_vision_teaching_connects_three_stages_and_receptor_tradeoffs(course):
    item = records(course)["CV-CLARITY-1-1"]
    text = item["explanation"].casefold()
    for concept in ("cornea", "retina", "transduction", "optic nerve", "brain", "rod", "cone"):
        assert concept in text
    assert "low light" in text and "colour" in text and "detail" in text
    assert item["source_refs"] and item["provenance"]
    caution = records(course)["CV-CLEAR-RODS"]["common_mistake"].casefold()
    assert "peripheral" in caution and "colour" in caution


def test_acquisition_controls_explain_effects_and_side_effects(course):
    item = records(course)["CV-CLEAR-CONTROLS"]
    text = " ".join(item.get(field, "") for field in (
        "answer", "answer_explanation", "answer_example", "common_mistake")).casefold()
    for concept in ("aperture", "shutter", "gain", "depth of field", "blur", "photon"):
        assert concept in text
    assert "iso" in text
    assert item["common_mistake"]


def test_sensor_explanation_separates_measurement_reconstruction_and_interpretation(course):
    section = records(course)["CV-CLARITY-1-3"]
    text = section["explanation"].casefold()
    for concept in ("readout", "amplification", "analogue-to-digital", "ccd", "cmos", "bayer", "demosaic"):
        assert concept in text
    items = records(course)
    assert "rolling shutter" in items["CV-CLEAR-CCD-CMOS"]["common_mistake"].casefold()
    assert "estimate" in items["CV-CLEAR-DEMOSAIC"]["answer"].casefold()
    assert "identify" in items["CV-CLEAR-SIGNAL-CHAIN"]["common_mistake"].casefold()
    bayer = items["CV-CLEAR-BAYER-GREEN"]
    # A 4 x 4 pattern has four RGGB tiles: eight G, four R and four B sites.
    example = bayer["answer_example"]
    contains_number(example, 4 * 2)
    contains_number(example, 4)
    assert "green" in example.casefold() and "red" in example.casefold() and "blue" in example.casefold()


def test_thin_lens_answer_matches_independent_exact_fraction_and_back_substitution(course):
    example = records(course)["CV-CLEAR-THIN-LENS-WORKED"]
    f, u = Fraction(50), Fraction(1000)
    v = 1 / (1 / f - 1 / u)
    assert v == Fraction(1000, 19)
    assert 1 / f == 1 / u + 1 / v
    assert v > f
    contains_number(example["answer"], v, tolerance=0.005)
    assert "mm" in example["answer"]
    assert len(example["steps"]) >= 4
    assert all(step.get("reason", "").strip() for step in example["steps"])
    work = " ".join(step["work"] for step in example["steps"]).replace(" ", "")
    assert "1/f=1/u+1/v" in work
    assert "v=fu/(u-f)" in work
    assert "1000/19" in work  # The check uses the unrounded result.


def test_fov_answer_holds_sensor_size_fixed_and_reports_degrees(course):
    example = records(course)["CV-CLEAR-FOV-WORKED"]
    wide = math.degrees(2 * math.atan(36 / (2 * 50)))
    narrow = math.degrees(2 * math.atan(36 / (2 * 100)))
    assert narrow < wide
    contains_number(example["answer"], wide, tolerance=0.005)
    contains_number(example["answer"], narrow, tolerance=0.005)
    assert "degrees" in example["answer"].casefold()
    work = " ".join(step["work"] for step in example["steps"])
    for ratio in (36 / (2 * 50), 36 / (2 * 100)):
        contains_number(work, ratio)
    assert all(step.get("reason", "").strip() for step in example["steps"])


def test_fnumber_diameter_and_light_ratio_are_not_confused(course):
    example = records(course)["CV-APERTURE"]
    at_four, at_eight = Fraction(50, 4), Fraction(50, 8)
    area_ratio = (at_eight / at_four) ** 2
    assert area_ratio == Fraction(1, 4)
    contains_number(example["answer"], at_four)
    work = " ".join(step["work"] for step in example["steps"])
    contains_number(work, at_eight)
    assert f"{area_ratio.numerator}/{area_ratio.denominator}" in work
    support(records(course)["CV-CLEAR-FNUMBER"])


@pytest.mark.parametrize("identifier,width,height,channels,bits", [
    ("CV-CLEAR-STORAGE", 30, 20, 3, 8),
    ("CV-IMAGE-STORAGE", 640, 480, 3, 8),
    ("CV-CLEAR-STORAGE-16BIT", 320, 240, 3, 16),
])
def test_actual_rgb_storage_answers_separate_pixels_values_and_bytes(
        course, identifier, width, height, channels, bits):
    answer = records(course)[identifier]["answer"]
    pixels = width * height
    components = pixels * channels
    byte_count = Fraction(components * bits, 8)
    assert byte_count.denominator == 1
    for expected in (pixels, components, byte_count):
        contains_number(answer, expected)
    assert "pixel" in answer.casefold() and "byte" in answer.casefold()
    assert components == 3 * pixels
    assert byte_count == components * (bits // 8)


def test_diagnostic_and_course_map_have_concrete_explanations(course):
    diagnostic = course["diagnostic"][1]
    support(diagnostic)
    assert "shadow" in diagnostic["answer_example"].casefold()
    visual = course["orientation_visual"]
    support(visual)
    for unit in course["units"]:
        assert "Unit " + str(unit["number"]) in visual["answer_explanation"]
    assert visual["common_mistake"] and len(visual["nodes"]) == len(course["units"])
    support(records(course)["CV-EYE-OPTICS"])


@pytest.mark.parametrize("identifier,expected", [
    ("DIAG-2", "d51e74df9857228f9d07a35bbce3a1d7a83c8f16ce49d0a8ad8721249be90e50"),
    ("CV-COURSE-MAP", "83a6e2c60c97f3c430047afdc8c0ef9b940a41d57961f6a8c8c27a2c402d3b6e"),
    ("CV-EYE-OPTICS", "93c81e0dc7b558ef072d2441b4a7ebd3c907274f7d75c040e13acb71b4709876"),
])
def test_selected_prior_answers_are_preserved_beneath_added_explanations(course, identifier, expected):
    # Deliberate source-preservation bindings from committed edition
    # 7f96dce28d4f6e0052913bded043e4c612b54600. Only the retained direct
    # answer is bound; examples and explanations remain independently editable.
    item = course["diagnostic"][1] if identifier == "DIAG-2" else records(course)[identifier]
    assert hashlib.sha256(item["answer"].encode()).hexdigest() == expected


def test_actual_cv_glossary_covers_every_unit_without_losing_definitions(course):
    groups = glossary_groups(course)
    titles = [title for title, _ in groups]
    for unit in course["units"]:
        assert any(title.startswith(f"Unit {unit['number']} · ") for title in titles)
    emitted = Counter(tuple(row) for _, rows in groups for row in rows)
    original = Counter((entry["term"], entry["definition"]) for entry in course["glossary"])
    assert emitted == original
