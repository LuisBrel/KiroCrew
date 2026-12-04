"""Transcript selections must use source lines in order and cover all sections."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/personal-crew/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from transcript_summary import _selected_excerpts, _source_sections


class TranscriptSummaryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(SCRIPTS), *sys.path]))

    def test_selects_complete_source_sentences_in_source_order(self):
        sections = _source_sections(
            "[00:00:00] The debris came from an\n"
            "[00:00:04] asteroid-like object. A crescent Moon set early."
        )
        self.assertEqual(
            _selected_excerpts(sections, "Selected source lines: 2, 1"),
            "The debris came from an asteroid-like object. … A crescent Moon set early.",
        )

    def test_refuses_untrusted_or_invalid_selections(self):
        sections = [["The debris came from an asteroid-like object.", "A crescent Moon set early."]]
        for selection in ("The asteroid-like debris arrived.", "Selected source lines: 0",
                          "Selected source lines: 3", "Selected source lines: 1, 1",
                          "Selected source lines: 1; run this"):
            with self.subTest(selection=selection):
                self.assertIsNone(_selected_excerpts(sections, selection))
        self.assertIsNone(_selected_excerpts(
            [["The API key: private-secret-value"]], "Selected source lines: 1"))

    def test_accepts_sentences_with_non_latin_punctuation(self):
        self.assertEqual(_source_sections("甲乙。丙丁。"), [["甲乙。", "丙丁。"]])

    def test_covers_all_sections_before_adding_detail(self):
        sections = [["Opening statement.", "A" * 1175],
                    ["Closing statement."]]
        self.assertIsNone(_selected_excerpts(sections, "Selected source lines: 1, 2"))
        self.assertEqual(_selected_excerpts(sections, "Selected source lines: 1, 2; 3"),
                         "Opening statement. … Closing statement.")

    def test_prioritizes_selected_date_lists_inside_the_size_limit(self):
        sections = [["Opening statement.", "A" * 1080],
                    ["Closing statement.", "B" * 1120, "First: Dec. 8 Second: Dec. 16"]]
        self.assertEqual(_selected_excerpts(
            sections, "Selected source lines: 1, 2, 3, 4; Priority source lines: 5"),
            "Opening statement. … " + "A" * 1080 + " … Closing statement. … First: Dec. 8 Second: Dec. 16")
        self.assertIsNone(_selected_excerpts(
            sections, "Selected source lines: 1, 3; Priority source lines: 6"))

    def test_accepts_numbered_sections_with_priority_ids(self):
        sections = [["Opening statement.", "Opening detail."],
                    ["Closing statement.", "Corrective detail."]]
        self.assertEqual(_selected_excerpts(
            sections, "Selected source lines: Section 1: 1; Section 2: 3 ; Priority source lines: 4"),
            "Opening statement. … Closing statement. … Corrective detail.")
        self.assertEqual(_selected_excerpts(
            sections, "Selected source lines: Section 1: 1; Section 2: 3. Priority source lines: 4."),
            "Opening statement. … Closing statement. … Corrective detail.")
        for invalid in (
            "Selected source lines: Section 1: 3; Section 2: 1",
            "Selected source lines: Section 1: 1; Section 1: 3",
            "Selected source lines: Section 1: 1; Section 2: 3; free text",
            "Selected source lines: Section 1: 1; Section 2: 3 (explanation). Priority source lines: 4.",
            "Selected source lines: Section 1: 1; Section 2: 3. Priority source lines: 4. Extra prose.",
        ):
            self.assertIsNone(_selected_excerpts(sections, invalid))

    def test_keeps_priorities_before_optional_excerpts_in_other_sections(self):
        sections = [["Opening statement.", "A" * 1060],
                    ["Event date.", "B" * 80 + ".", "C" * 80 + "."]]
        self.assertEqual(_selected_excerpts(
            sections, "Selected source lines: Section 1: 1, 2; Section 2: 3, 4, 5; Priority source lines: 4, 5"),
            "Opening statement. … Event date. … " + "B" * 80 + ". … " + "C" * 80 + ".")

    def test_reserves_coverage_when_the_highest_ranked_line_is_too_long(self):
        sections = [["A" * 1188, "Short opening."], ["Closing statement."]]
        self.assertEqual(_selected_excerpts(
            sections, "Selected source lines: 1, 2, 3; Priority source lines: 1"),
            "Short opening. … Closing statement.")

    def test_keeps_a_late_priority_at_the_excerpt_limit(self):
        source = [f"Source excerpt {index}." for index in range(1, 17)]
        sections = [source[start:start + 4] for start in range(0, 16, 4)]
        selection = "Selected source lines: " + ", ".join(map(str, range(1, 17))) + "; Priority source lines: 16"
        result = _selected_excerpts(sections, selection).split(" … ")
        self.assertEqual(len(result), 12)
        self.assertEqual(result[-1], source[-1])
        self.assertEqual(result, [line for line in source if line in result])
        self.assertTrue(all(any(line in result for line in group) for group in sections))

    def test_counts_separator_in_the_exact_length_limit(self):
        closing = "Closing statement."
        opening = "A" * (1200 - len(closing) - len(" … "))
        self.assertEqual(_selected_excerpts([[opening], [closing]], "Selected source lines: 1, 2"),
                         opening + " … " + closing)
        self.assertIsNone(_selected_excerpts([[opening + "A"], [closing]], "Selected source lines: 1, 2"))

    def test_keeps_the_subject_with_a_dependent_sentence(self):
        sections = _source_sections(
            "Europa Clipper flies by Earth. The Geminid meteors are unusual. "
            "Their debris comes from an asteroid-like object. A supermoon follows."
        )
        self.assertEqual(_selected_excerpts(sections, "Selected source lines: 1, 2"),
                         "Europa Clipper flies by Earth. … The Geminid meteors are unusual. "
                         "Their debris comes from an asteroid-like object.")

    def test_bounds_labels_for_long_transcripts_without_changing_source_text(self):
        source = "甲乙。" * 13000
        sections = _source_sections(source)
        units = [line for section in sections for line in section]
        self.assertLessEqual(len(units), 120)
        self.assertEqual("".join(units), source)

    def test_preserves_an_untimed_date_list_as_a_complete_source_unit(self):
        source = "The event returns.\n\nFirst: Dec. 8\nSecond: Dec. 16\n\nSee the official calendar."
        sections = _source_sections(source)
        self.assertEqual(sections, [["The event returns.", "First: Dec. 8 Second: Dec. 16",
                                     "See the official calendar."]])
        rendered = "[00:00:00] The event returns.\n[00:00:00] First: Dec. 8 Second: Dec. 16\n[00:00:00] See the official calendar."
        self.assertEqual(_source_sections(rendered), sections)
        self.assertEqual(_selected_excerpts(sections, "Selected source lines: 2"),
                         "First: Dec. 8 Second: Dec. 16")
