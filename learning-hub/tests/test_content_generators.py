"""The generation presets: the look of a picture, the size of a deck, the shape of a diagram.

Offline. These tests are about the promises the tables make: every value is one the code accepts, the
tables are published from one place, and "nothing chosen" is the behaviour that existed before the
tables did -- byte for byte, so a preset can never quietly change what an unhelped request does.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import create_resources as cr  # noqa: E402
import practice  # noqa: E402
from content import config, generators  # noqa: E402


def test_every_preset_is_a_value_the_code_accepts():
    for key, row in generators.IMAGE_STYLES.items():
        assert row["label"] and row["blurb"] and row["prompt"], key
        assert row["size"] in config.IMAGE_SIZES, (key, row["size"])
        assert len(generators.BASE_PROMPT.format(topic="x", focus="") + " " + row["prompt"]) <= 2000, key
        assert len(generators.BASE_NEGATIVE + ", " + row["negative"]) <= 1000, key
    for key, row in generators.DECK_SIZES.items():
        assert 1 <= row["flashcards"] <= practice.MAX_ITEMS, key
        assert 1 <= row["quiz"] <= practice.MAX_ITEMS, key
        assert row["quiz"] < row["flashcards"], "a quiz asks more than a flashcard set would"
    assert set(generators.DIAGRAM_KINDS) == {"flow", "sequence", "concept_map", "mind_map", "contrast",
                                            "timeline"}


def test_nothing_chosen_is_the_brief_that_existed_before():
    """The promise the whole module rests on: an empty choice changes nothing at all."""
    plain = cr.image_brief("Limits", "the intuition")
    assert plain == {"prompt": "An educational explainer illustration of Limits. Focus: the intuition. "
                               "Clean flat style, clear shapes, high contrast, plain white background, "
                               "simple and uncluttered. No text, letters, numbers, labels or "
                               "mathematical notation anywhere in the picture.",
                     "negative_prompt": "text, letters, words, numbers, captions, labels, subtitles, "
                                        "writing, handwriting, signature, watermark, formula, equation, "
                                        "mathematical notation, symbols, gibberish text, blurry, "
                                        "cluttered, long paragraphs of text",
                     "alt": "Explainer picture about Limits", "caption": "the intuition"}
    assert "size" not in plain, "with no look chosen the backend's own size stands"
    request = cr.tutor_request("quiz", "Limits", "", "math-analysis")
    assert request.startswith("Please write a six-question mixed assessment")
    assert "single_choice" in request and "open_response" in request
    assert cr.tutor_request("flashcards", "Limits", "", "math-analysis").startswith("Please write a deck of 10 flashcards")
    assert "Draw it as" not in cr.tutor_request("diagram", "Limits", "", "math-analysis")


def test_a_chosen_look_reaches_the_picture_brief():
    brief = cr.image_brief("Limits", "", "labeled-figure")
    assert brief["prompt"].endswith(generators.IMAGE_STYLES["labeled-figure"]["prompt"])
    assert brief["prompt"].startswith("An educational explainer illustration of Limits.")
    assert brief["negative_prompt"].startswith(generators.BASE_NEGATIVE)
    assert "handwriting" in brief["negative_prompt"]
    assert brief["size"] == 1328
    assert brief["alt"] == "Explainer picture about Limits", "the alt text is about the topic, not the look"


def test_no_look_asks_the_model_to_draw_words():
    """A diffusion model renders letters as confident gibberish -- it looks like information and is
    not -- so no look may *ask* for text. Every picture is drawn to be looked at, and each word a
    learner reads is real text the app writes itself (the caption, the alt text, the transcript).

    Naming text in the negative prompt is the fix, not the bug, so this checks the *asking* side.
    """
    for key, row in generators.IMAGE_STYLES.items():
        ask = (generators.BASE_PROMPT + " " + row["prompt"]).lower()
        assert "no text" in ask or "no words" in ask, f"{key} does not forbid words in the picture"
        for banned in ("labelled with", "numbered 1", "caption under", "short labels", "readable text"):
            assert banned not in ask, f"{key} still asks the model to draw words: {banned!r}"


def test_a_chosen_deck_size_and_diagram_shape_reach_the_tutor():
    deep = cr.tutor_request("quiz", "Limits", "the edge cases", "math-analysis", deck_size_keys="deep")
    assert "20 questions with model answers and four choices each" in deep
    assert 'focusing on the edge cases' in deep and deep.endswith("so it opens here in the chat.")
    quick = cr.tutor_request("flashcards", "Limits", "", "math-analysis", deck_size_keys="quick")
    assert "10 flashcards" in quick
    shape = cr.tutor_request("diagram", "Limits", "", "math-analysis", diagram_kind="timeline")
    assert 'Draw it as a "timeline".' in shape


def test_the_tables_are_published_from_one_place():
    seen = content_routes.dispatch_content(None, "GET", ["content", "settings"], None, "")
    assert seen["generator_presets"] == {"image_styles": generators.image_view(),
                                         "deck_sizes": generators.deck_view(),
                                         "diagram_kinds": generators.diagram_view()}
    assert seen["generator_defaults"] == generators.defaults_view()
    assert seen["generator_defaults"]["image_style"] == "", "nothing is chosen by default"


def test_the_choices_are_remembered_and_validated(data):
    body = {"create": {"image_style": "step-strip", "deck_size": "quick", "diagram_kind": "contrast"}}
    saved = content_routes.dispatch_content(None, "POST", ["content", "settings"], body, "")["settings"]["create"]
    assert saved == {"length": "", "styles": [], "focus": "", "image_style": "step-strip",
                     "deck_size": "quick", "diagram_kind": "contrast"}
    kept = content_routes.dispatch_content(None, "GET", ["content", "settings"], None, "")["create"]
    assert kept == saved
    for bad in ({"image_style": "nope"}, {"deck_size": "huge"}, {"diagram_kind": "spiral"}):
        with pytest.raises(ValueError, match="must be empty or one of"):
            content_routes.dispatch_content(None, "POST", ["content", "settings"], {"create": bad}, "")
    cleared = content_routes.dispatch_content(None, "POST", ["content", "settings"],
                                              {"create": {"image_style": "", "deck_size": "", "diagram_kind": ""}}, "")
    assert cleared["settings"]["create"]["image_style"] == ""


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    return tmp_path / "data"
