"""The one style table and the one length table: what a learner picks before anything is written.

These are the app's promises about *how* it will teach, so the tests are about the wording as much as
the plumbing: every style must say what to do (not what mood to be in), every variant id the tutor
engine proposes must exist here, no debunked learning myth may appear in any brief, and the length
sentences must state counts the pipeline can actually produce.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import content_routes  # noqa: E402
from content import config, styles  # noqa: E402

#: Ideas with no supporting evidence that must never reach a brief: matching teaching to a supposed
#: learner type, the fabricated "learning pyramid" percentages, and the usual neuromyths.
BANNED = ("learning style", "learning styles", "visual learner", "auditory learner", "kinaesthetic",
          "kinesthetic", "learning pyramid", "dale's cone", "cone of learning", "left brain",
          "right brain", "mozart", "binaural", "goldfish", "8 second", "eight second",
          "brain gym", "10% of")


def test_every_style_says_what_to_do_and_why_it_works():
    for key, row in styles.STYLE_PRESETS.items():
        assert row["label"] and row["blurb"], key
        brief = row["brief"]
        assert len(brief) > 80, f"{key} brief is too thin to change anything"
        assert brief[0].isupper() and brief.endswith("."), key
        # A method, not a mood: it has to instruct, and it must not flatter a learner type.
        assert re.search(r"\b(say|give|ask|tell|write|work|state|begin|describe|explain|open|keep|"
                         r"use|repeat|never|do not|let|cover|start)\b", brief, re.I), key
        assert row["principle"], key
        assert not re.search(r"\byou are a\b|\blearn best\b", brief, re.I), key


def test_no_brief_repeats_a_debunked_learning_myth():
    """The myths are refused everywhere they could enter: the briefs, the blurbs and the principles."""
    text = " ".join(f"{row['label']} {row['blurb']} {row['brief']} {row['principle']}"
                    for row in styles.STYLE_PRESETS.values()).lower()
    for banned in BANNED:
        assert banned not in text, f"a style mentions {banned!r}"


def test_the_variant_ids_are_the_tutor_engines_and_carry_their_old_clause():
    """The seven "explain it differently" ids stay exactly what the tutor engine proposes, and each
    keeps the short clause an existing variant link was written with."""
    from content import variants
    import tutor_engine
    assert styles.VARIANT_KEYS == variants.STYLES == tutor_engine.STYLES
    assert styles.VARIANT_KEYS == ("analogy", "simpler", "step-by-step", "visual", "story",
                                   "socratic", "exam-style")
    for key in styles.VARIANT_KEYS:
        assert styles.STYLE_PRESETS[key]["ask"], key
    assert not any(row.get("ask") for key, row in styles.STYLE_PRESETS.items()
                   if key not in styles.VARIANT_KEYS), "a create-only style must not pretend to be a variant"


def test_the_two_host_style_is_only_offered_to_a_podcast():
    assert styles.style_line("two-hosts", "podcast").startswith("Style: ")
    assert styles.style_line("two-hosts", "narration") == ""
    assert "two-hosts" not in styles.style_line("analogy", "narration")
    assert styles.style_line("nonsense", "podcast") == ""


def test_every_length_states_counts_and_the_minutes_they_buy():
    for key, row in styles.LENGTHS.items():
        assert row["label"] and row["blurb"] and row["note"], key
        for kind, table in styles.LENGTH_KIND.items():
            counts = row[table]
            unit, per = {"narration": ("scenes", "words_per_scene"), "podcast": ("turns", "words_per_turn"),
                         "slides": ("slides", "words_per_slide")}[table]
            low, high = counts[unit]
            assert 0 < low <= high, (key, kind)
            assert low >= 1
            # The counts must fit the validators, or the brief would ask for a script that is refused.
            ceiling = {"narration": 50, "podcast": 80, "slides": 30}[table]
            assert high <= ceiling, (key, kind, high, ceiling)
        line = styles.length_line("narration", key)
        assert "scenes" in line and "minutes spoken" in line
    assert styles.length_line("narration", "nonsense") == ""
    assert styles.length_line("flashcards", "short") == ""      # a deck has no spoken length


def test_shorter_lengths_promise_less_and_the_minutes_are_derived():
    short = styles.length_line("narration", "short")
    long = styles.length_line("narration", "long")
    def minutes(line):
        found = re.search(r"roughly ([0-9.]+) to ([0-9.]+) minutes", line)
        return float(found.group(1)), float(found.group(2))
    assert minutes(short)[1] < minutes(long)[1]
    # Derived, not asserted: the stated minutes must follow from the word budget at the stated pace.
    row = styles.LENGTHS["short"]["narration"]
    expected = round(row["words_per_scene"][0] * row["scenes"][0] / styles.WORDS_PER_MINUTE, 1)
    assert minutes(short)[0] == expected


def test_the_two_tables_are_published_to_the_gui_from_one_place():
    seen = content_routes.dispatch_content(None, "GET", ["content", "settings"], None, "")
    assert seen["style_presets"] == styles.style_view()
    assert seen["lengths"] == styles.length_view()
    assert set(seen["style_presets"]) == set(styles.STYLE_PRESETS)
    assert set(seen["lengths"]) == set(styles.LENGTHS)
    # The GUI composes the brief from these sentences, so every maker that has a length has one.
    for key, row in seen["lengths"].items():
        assert set(row["sentences"]) == {"narration", "podcast", "slides"}, key


def test_the_ui_style_list_still_matches_the_table():
    """The Studio's variant buttons are the one place the ids and clauses are also written in
    JavaScript; this keeps the two from drifting apart."""
    source = (ROOT / "ui" / "app" / "content-studio.mjs").read_text(encoding="utf-8")
    block = source[source.index("export const STYLES"):source.index("]);", source.index("export const STYLES"))]
    found = dict(re.findall(r"\{id: '([^']+)', label: '[^']*', ask: '([^']+)'\}", block))
    assert list(found) == list(styles.VARIANT_KEYS)
    for key, ask in found.items():
        assert ask == styles.STYLE_PRESETS[key]["ask"], key


def test_the_minutes_the_picker_shows_are_the_minutes_the_brief_promises():
    """One derivation, two readers. The estimate under the Length chips and the sentence the tutor is
    handed are computed by the same function, so the interface can never round its own copy of the
    number and promise a length the script cannot deliver."""
    for key in styles.LENGTHS:
        for kind in styles.LENGTH_KIND:
            minutes = styles.minutes_for(kind, key)
            if not minutes:
                continue
            line = styles.length_line(kind, key)
            assert f"roughly {minutes[0]} to {minutes[1]} minutes spoken" in line, (kind, key, line)
    view = styles.length_view()
    # keyed by the SCRIPT kind the interface works in (a "video" is written as slides)
    assert view["medium"]["minutes"]["narration"] == list(styles.minutes_for("narration", "medium"))
    assert view["long"]["minutes"]["slides"] == list(styles.minutes_for("video", "long"))
    assert view["short"]["minutes"]["podcast"] == list(styles.minutes_for("podcast", "short"))
    assert styles.minutes_for("narration", "nonsense") == ()
    assert styles.minutes_for("image", "medium") == ()


# ---------------------------------------------------------------- how each kind must be written
# The owner's own complaints, pinned: the two-host episode had come out as an argument about whether
# the subject was hard to learn, both kinds were too flat to listen to, and the single voice explained
# without ever saying where any of it came from. The evidence behind these rules, and what in them is
# inference rather than evidence, is recorded in docs/MEDIA_WRITING_RULES.md.

def test_the_two_host_rules_replace_a_sceptic_with_a_learner_stand_in():
    rules = styles.kind_rules("podcast")
    assert "Learner Stand-In" in rules
    # The framing that produced "convince me it is not heavy maths" is named and forbidden.
    assert 'Never: "convince me"' in rules
    assert "never argues about whether the subject is worth learning" in rules
    # And the teaching move that makes the dialogue worth listening to is stated, not implied.
    assert "wrong model" in rules and "counterexample" in rules
    assert "two to four sentences" in rules


def test_the_single_voice_rules_ground_every_claim_in_a_source_it_can_name():
    rules = styles.kind_rules("narration")
    assert "Ground every sentence in my course sources" in rules
    assert "list the sources" in rules            # the source map comes first
    assert "trace back to it" in rules            # every claim
    assert "never invent" in rules                # including numbers and notation
    assert "you have no internet" in rules        # it must not cite what it cannot see
    assert "outside the course" in rules          # and must say when the course is silent


def test_each_kind_is_told_to_be_vivid_and_where_its_delivery_goes():
    """Flat is the other complaint: the rules ask for the second person, concrete verbs and one vivid
    line per segment, and -- now that a podcast turn can carry one -- for a delivery preset per turn."""
    for kind in ("podcast", "narration"):
        rules = styles.kind_rules(kind)
        assert "second person" in rules, kind
        assert "concrete verbs" in rules, kind
        assert "one vivid line" in rules, kind
        assert "answer out loud" in rules, kind
    assert '"delivery"' in styles.kind_rules("podcast")
    assert "one temperature for the whole episode" in styles.kind_rules("podcast")


def test_a_kind_with_no_writing_rules_of_its_own_gets_none():
    """A slide script and a diagram cannot be grounded the way a narration can, so they are not told to
    be: an empty answer here is what keeps the sentence for those kinds exactly as it always was."""
    for kind in ("video", "slides", "diagram", "image", "quiz", "flashcards", "explainer", "nonsense"):
        assert styles.kind_rules(kind) == "", kind


def test_the_two_host_chip_is_a_challenge_not_a_debate_about_the_subject():
    row = styles.STYLE_PRESETS["two-hosts"]
    assert "debate" not in row["label"].lower()
    assert "worth learning" in row["brief"]
    assert "wherever the course is unambiguous" in row["brief"]
