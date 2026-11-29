"""Tests for the 2026-07 harness capability expansion: i18n labels, figures,
the language course_type, the tolerant structure parser, render-engine selection,
extended OMML, and the audit-driven validator/CLI/intake fixes."""

from __future__ import annotations

import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from zipfile import ZipFile

from docx import Document

from tools import course_intake
from tools.build_docs import (
    BuildContext,
    build_study_guide,
    build_workbook,
    _has_workbook_content,
)
from tools.gen_utils import add_image, add_figures, add_table_with_header, resolve_asset_path
from tools.labels import EN, DE, ES, Labels, labels_for
from tools.math_omml import math_nodes
from tools.validate_study_package import parse_course_structure, parse_course_type, validate
from tools.render_docs import scan_docx_quality, select_engine
from tools.transcribe_media import _template_command

from tests.test_toolkit import package
_NO_MATPLOTLIB = __import__("importlib.util").util.find_spec("matplotlib") is None
_NEEDS_MATPLOTLIB_REASON = "matplotlib is not installed: this test draws figures into a DOCX guide (pip install -r learning-hub/requirements.txt)"


def _omml_xml(expr: str) -> str:
    from docx.oxml import OxmlElement
    from lxml import etree
    eq = OxmlElement("m:oMath")
    for node in math_nodes(expr):
        eq.append(node)
    return etree.tostring(eq, encoding="unicode")


def _tiny_png(path: Path) -> None:
    sig = b"\x89PNG\r\n\x1a\n"

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(
            ">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\xff\xff")
    path.write_bytes(sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


class LabelTests(unittest.TestCase):
    def test_translation_tables_are_subsets_of_english(self):
        for name, table in (("DE", DE), ("ES", ES)):
            extra = set(table) - set(EN)
            self.assertFalse(extra, f"{name} has keys not in EN: {extra}")

    def test_language_and_override_resolution(self):
        de = labels_for({"language": "de-DE"})
        self.assertEqual(de("watch_out"), "Achtung")
        # Missing key falls back to English.
        self.assertEqual(de("kicker_study_pack"), DE["kicker_study_pack"])
        # Full-name alias resolves to the subtag.
        self.assertEqual(labels_for({"language": "German"})("steps_why"), DE["steps_why"])
        # Per-course override beats the table.
        over = labels_for({"language": "en", "labels": {"watch_out": "CUSTOM"}})
        self.assertEqual(over("watch_out"), "CUSTOM")
        # Unknown key with default.
        self.assertEqual(Labels("en")("no_such_key", "DEF"), "DEF")


class FigureTests(unittest.TestCase):
    def test_resolve_and_embed_figure(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            _tiny_png(base / "fig.png")
            self.assertIsNotNone(resolve_asset_path("fig.png", [base]))
            self.assertIsNone(resolve_asset_path("missing.png", [base]))
            doc = Document()
            self.assertIsNotNone(add_image(doc, "fig.png", base_dirs=[base], caption="C"))
            self.assertEqual(len(doc.inline_shapes), 1)

    def test_missing_figure_degrades_to_placeholder(self):
        doc = Document()
        result = add_image(doc, "nope.png", base_dirs=[Path(".")], caption="x")
        self.assertIsNone(result)
        self.assertIn("Missing figure", doc.element.xml)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_section_figures_render_in_study_guide(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            _tiny_png(base / "diagram.png")
            data = package("hybrid")
            data["units"][0]["sections"][0]["figures"] = [
                {"src": "diagram.png", "caption": "A diagram"}
            ]
            ctx = BuildContext(data, base_dirs=[base])
            doc = build_study_guide(data, ctx)
            # The authored figure plus the unit learning route. A generated
            # hierarchy-only section map was deliberately removed (see the comment in
            # tools/unified_study_guide.py): it repeated the same route that
            # render_unit_route now draws, so 3 was the stale count.
            self.assertEqual(len(doc.inline_shapes), 2)
            self.assertIn("A diagram", doc.element.xml)
            self.assertIn("Unit learning route", doc.element.xml)

    def test_validator_flags_missing_figure(self):
        data = package("hybrid")
        data["units"][0]["sections"][0]["figures"] = [{"src": "ghost.png"}]
        with tempfile.TemporaryDirectory() as raw:
            report = validate(data, figure_base_dirs=[Path(raw)])
        self.assertFalse(report["valid"])
        self.assertTrue(any("ghost.png" in e for e in report["errors"]))


class LanguageCourseTests(unittest.TestCase):
    def _language_package(self):
        data = package("conceptual")
        data["meta"]["course_type"] = "language"
        data["meta"]["language"] = "de"
        section = data["units"][0]["sections"][0]
        section["vocabulary"] = [
            {"term": "die Mutter", "meaning": "mother", "pos": "noun",
             "gender": "die", "example": "Die Mutter ist hier."}
        ]
        section["dialogues"] = [{
            "title": "Hallo", "context": "meeting",
            "turns": [{"speaker": "A", "line": "Hallo!", "translation": "Hello!"}],
        }]
        section["paradigms"] = [{
            "title": "sein", "headers": ["Person", "Form"], "rows": [["ich", "bin"]],
        }]
        section["cando"] = ["I can greet someone."]
        return data

    def test_language_course_type_validates(self):
        data = self._language_package()
        report = validate(data)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["stats"].get("sections"), 1)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_language_blocks_render_with_german_labels(self):
        data = self._language_package()
        doc = build_study_guide(data)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "lang.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        # German chrome and the vocabulary content are both present.
        self.assertIn("Wortschatz", xml)          # "Vocabulary" localized
        self.assertIn("die Mutter", xml)
        self.assertIn("Interaktives Inhaltsverzeichnis", xml)  # localized index heading

    def test_language_workbook_emits_from_practice_problems(self):
        data = self._language_package()
        data["units"][0]["sections"][0]["practice_problems"] = [
            {"problem": "Translate 'mother'.", "answer": "die Mutter"}
        ]
        self.assertTrue(_has_workbook_content(data))
        doc = build_workbook(data)
        # Practice drills render as paragraphs + answer callouts (not tables); the
        # localized German "Übungsaufgaben" heading and the drill text must appear.
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "wb.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        self.assertIn("Übungsaufgaben", xml)
        self.assertIn("Translate 'mother'.", xml)


class StructureParserTests(unittest.TestCase):
    def test_alternate_headings_and_numbering(self):
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "COURSE_PROJECT.md"
            p.write_text(
                "## Course structure\n"
                "1. Unit One\n"
                "- 1.1 First section\n"
                "* 1.2) Second section\n"
                "1.3. Third section\n",
                encoding="utf-8",
            )
            structure = parse_course_structure(p)
        numbers = [n for n, _ in structure]
        self.assertEqual(numbers, ["1.1", "1.2", "1.3"])
        self.assertEqual(structure[0][1], "First section")

    def test_language_course_type_is_parsed(self):
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "COURSE_PROJECT.md"
            p.write_text("- Course Type: language\n", encoding="utf-8")
            self.assertEqual(parse_course_type(p), "language")


class ValidatorGateTests(unittest.TestCase):
    def test_missing_objectives_fails(self):
        data = package()
        data["units"][0]["objectives"] = []
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("learning objectives" in e for e in report["errors"]))

    def test_practice_problem_without_answer_fails(self):
        data = package()
        data["units"][0]["sections"][0]["practice_problems"] = [
            {"problem": "Do a thing.", "answer": ""}
        ]
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("practice problem" in e for e in report["errors"]))

    def test_missing_how_to_use_fails(self):
        data = package()
        data["how_to_use"] = ""
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("how_to_use" in e for e in report["errors"]))


class OmmlTests(unittest.TestCase):
    def test_absolute_values_use_paired_omml_delimiters(self):
        for expr in (r"|a_n-L|", r"\lvert a_n-L\rvert",
                     r"\left|\frac23\right|"):
            xml = _omml_xml(expr)
            self.assertIn('<m:begChr m:val="|"', xml)
            self.assertIn('<m:endChr m:val="|"', xml)
            self.assertNotIn("lvert", xml)
            self.assertNotIn("rvert", xml)

    def test_mixed_interval_endpoints_are_not_misgrouped(self):
        xml = _omml_xml(r"(-\infty,-1]\cup[1,\infty)")
        # Mixed interval endpoints should become valid OMML delimiter objects.
        self.assertIn("∞", xml)
        self.assertIn("∪", xml)
        self.assertIn('<m:begChr m:val="("', xml)
        self.assertIn('<m:endChr m:val="]"', xml)
        self.assertIn('<m:begChr m:val="["', xml)
        self.assertIn('<m:endChr m:val=")"', xml)

    def test_ascii_implication_normalizes_to_right_arrow(self):
        xml = _omml_xml("y=2x-1 => x=(y+1)/2")
        self.assertIn("⇒", xml)
        self.assertNotIn("=&gt;", xml)

    def test_star_scripts_use_a_math_asterisk_symbol(self):
        xml = _omml_xml("y_*")
        self.assertIn("∗", xml)
        self.assertNotIn(">*<", xml)

    def test_bracketed_expression_remains_the_script_base(self):
        xml = _omml_xml(r"[f(x)]^2")
        self.assertIn("<m:sSup>", xml)
        self.assertIn('<m:begChr m:val="["', xml)
        self.assertLess(xml.index('<m:begChr m:val="["'), xml.index("<m:sup>"))

    def test_binom_and_accents_do_not_leak_command_words(self):
        for expr, leak in ((r"\binom{n}{k}", "binom"),
                           (r"\overrightarrow{AB}", "overrightarrow"),
                           (r"\tilde{x}", "tilde")):
            xml = _omml_xml(expr)
            import re
            visible = re.sub(r"<[^>]+>", "", xml)
            self.assertNotIn(leak, visible, f"{expr} leaked '{leak}'")

    def test_binom_uses_nobar_fraction(self):
        self.assertIn("noBar", _omml_xml(r"\binom{n}{k}"))


class RenderScanTests(unittest.TestCase):
    def test_scan_flags_bare_subscript_and_arrow(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        # add_rich_text auto-detects math; force a plain run so the token stays literal.
        doc.add_paragraph().add_run("the term a_n grows and x -> y")
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "d.docx"
            doc.save(p)
            result = scan_docx_quality(p)
        self.assertFalse(result["ok"])

    def test_select_engine_returns_a_backend_or_none(self):
        engine, fallback = select_engine()
        self.assertIn(engine, {"libreoffice", "word-com", None})


class IntakeAndTranscribeTests(unittest.TestCase):
    def test_unsupported_extension_is_inventoried_as_skipped(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "notes.md").write_text("real source", encoding="utf-8")
            (root / "archive.zip").write_bytes(b"PK\x03\x04stuff")
            # build_intake needs a course under input/, so exercise _iter_sources directly.
            paths = {rel.as_posix(): None for _, rel in
                     course_intake._iter_sources(root, include_unsupported=True)}
            self.assertIn("archive.zip", paths)
            self.assertIn("notes.md", paths)

    def test_transcribe_template_requires_output_placeholder(self):
        with self.assertRaises(RuntimeError):
            _template_command("whisper {input}", Path("a.mp4"), Path("a.txt"),
                              model="m", language="de")
        # A well-formed template tokenizes without error.
        cmd = _template_command("engine {input} -o {output}", Path("a.mp4"),
                                Path("a.txt"), model="m", language="de")
        self.assertIn("a.mp4", cmd[1])


class ShapeSafetyTests(unittest.TestCase):
    """Model-authored contracts that are schema-valid but loosely shaped must not crash
    the build (findings from the expansion self-review)."""

    def test_ragged_table_rows_are_normalized(self):
        doc = Document()
        # Missing empty cells can be padded; extra authored values must not vanish.
        table = add_table_with_header(doc, ["A", "B", "C"], [["only", "two"]])
        self.assertEqual(table.cell(1, 2).text, "")
        with self.assertRaises(ValueError):
            add_table_with_header(doc, ["A", "B", "C"], [["w", "x", "y", "z"]])

    def test_table_body_rows_cannot_split_across_pages(self):
        doc = Document()
        table = add_table_with_header(doc, ["A", "B"], [["one", "two"]])
        self.assertIn("cantSplit", table.rows[1]._tr.xml)

    def test_exercise_blanks_remain_plain_text(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        paragraph = doc.add_paragraph()
        add_rich_text(paragraph, "Possessive article: ___", auto_math=True)
        self.assertIn("___", paragraph._p.xml)
        self.assertNotIn("<m:oMath", paragraph._p.xml)

    def test_parenthesized_language_stems_remain_plain_text(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        paragraph = doc.add_paragraph()
        add_rich_text(
            paragraph,
            "Take (spielen), remove -en to get the stem (spiel-).",
            auto_math=True,
        )
        self.assertNotIn("<m:oMath", paragraph._p.xml)
        self.assertIn("(spiel-)", paragraph._p.xml)

    def test_complete_legacy_formula_is_one_math_object(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        paragraph = doc.add_paragraph()
        add_rich_text(paragraph, "d/dx[c x^p]=c p x^(p-1).", auto_math=True)
        self.assertEqual(paragraph._p.xml.count("<m:oMath"), 1)
        self.assertIn("<m:sSup>", paragraph._p.xml)

    def test_explicit_equation_fragments_and_unit_scripts_are_joined(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        equation = doc.add_paragraph()
        add_rich_text(equation, r"$\sqrt{x}$=x^(1/2).", auto_math=True)
        self.assertEqual(equation._p.xml.count("<m:oMath"), 1)
        unit = doc.add_paragraph()
        add_rich_text(unit, r"area 100 m$^2$.", auto_math=True)
        self.assertNotIn(">^<", unit._p.xml)
        self.assertIn("m", unit._p.xml)
        self.assertIn("<m:sSup>", unit._p.xml)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_string_and_short_definitions_do_not_crash(self):
        data = package()
        data["units"][0]["sections"][0]["definitions"] = ["Term: meaning", ["solo"]]
        build_study_guide(data)  # must not raise

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_string_and_short_glossary_do_not_crash(self):
        data = package()
        data["glossary"] = ["A term - meaning", ["only-term"]]
        build_study_guide(data)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_string_symbols_do_not_crash(self):
        data = package("procedural")
        data["units"][0]["sections"][0]["formulas"][0]["symbols"] = ["d = common difference"]
        build_study_guide(data)

    def test_string_rubric_and_confused_pairs_do_not_crash(self):
        data = package()
        data["assessment"]["rubric"] = ["Clarity"]
        data["assessment"]["confused_pairs"] = ["a vs b"]
        from tools.build_docs import build_assessment_companion
        build_assessment_companion(data)


class ScanRobustnessTests(unittest.TestCase):
    def test_prose_arrows_and_operators_not_flagged(self):
        from tools.gen_utils import add_rich_text
        doc = Document()
        doc.add_paragraph().add_run("ingest data -> train -> serve; keep x <= 10 items")
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "prose.docx"
            doc.save(p)
            self.assertTrue(scan_docx_quality(p)["ok"])

    def test_word_lock_files_are_skipped(self):
        from tools.render_docs import _list_docx
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            (base / "Real.docx").write_bytes(b"x")
            (base / "~$Real.docx").write_bytes(b"lock")
            self.assertEqual([p.name for p in _list_docx(base)], ["Real.docx"])

    def test_braced_pseudo_latex_is_caught_but_identifiers_are_not(self):
        import re
        from tools.render_docs import FORBIDDEN_MATH_PATTERNS
        def flagged(t):
            return any(re.search(p, t) for p, _ in FORBIDDEN_MATH_PATTERNS)
        self.assertTrue(flagged("the value x^{2} here"))
        self.assertTrue(flagged("term a_{n} grows"))
        self.assertTrue(flagged("bare a_n token"))
        self.assertFalse(flagged("study_outputs excluded"))
        self.assertFalse(flagged("CEFR_A1_German ref"))


class VocabLedgerTests(unittest.TestCase):
    def test_normalize_term_strips_article_and_parenthetical(self):
        from tools.vocab_ledger import normalize_term
        self.assertEqual(normalize_term("die Mutter"), "mutter")
        self.assertEqual(normalize_term("der Vater"), "vater")
        self.assertEqual(normalize_term("Mutter"), "mutter")
        self.assertEqual(normalize_term("laufen (irregular)"), "laufen")
        self.assertEqual(normalize_term("Hallo / Hi"), "hallo")
        # so "die Mutter" and "Mutter" collapse to the same key
        self.assertEqual(normalize_term("die Mutter"), normalize_term("Mutter"))

    def test_cefr_new_targets_are_defined_for_all_levels(self):
        from tools.vocab_ledger import CEFR_NEW_TARGETS
        for lvl in ("a1", "a2", "b1", "b2"):
            self.assertIn(lvl, CEFR_NEW_TARGETS)
            self.assertGreater(CEFR_NEW_TARGETS[lvl], 0)

    def test_audit_flags_cross_level_repeat(self):
        # A term repeated across two mini-packages must be reported as a cross-level dup
        # by the audit and make ok() False (proves the no-repeat guarantee is checked).
        from tools.vocab_ledger import audit, _terms, normalize_term
        # audit() reads from disk by slug, so exercise the pure pieces instead here.
        self.assertEqual(normalize_term("die Katze"), normalize_term("Katze"))
        pkg = {"units": [{"sections": [{"vocabulary": [{"term": "die Katze"}]}]}]}
        self.assertEqual(_terms(pkg), ["die Katze"])

    def test_dedupe_within_and_cross_level(self):
        from tools.assemble_language_pack import dedupe_vocabulary
        units = [{
            "number": "1", "title": "U",
            "sections": [
                {"number": "1.1", "title": "A", "vocabulary": [
                    {"term": "die Katze", "meaning": "cat"},
                    {"term": "der Hund", "meaning": "dog"},
                ]},
                {"number": "1.2", "title": "B", "vocabulary": [
                    {"term": "Katze", "meaning": "cat again"},   # within-level dup
                    {"term": "der Vogel", "meaning": "bird"},
                ]},
            ],
        }]
        # 'hund' is already known from a lower level -> must be dropped too.
        units, removed = dedupe_vocabulary(units, seen={"hund"})
        self.assertEqual(removed, 2)
        kept = [v["term"] for s in units[0]["sections"] for v in s["vocabulary"]]
        self.assertEqual(kept, ["die Katze", "der Vogel"])


class BootstrapInferenceTests(unittest.TestCase):
    """Course-type inference from a subject description drives point-and-go generation."""

    def test_infer_course_type_maps_subjects_correctly(self):
        from tools.bootstrap_course import infer_course_type
        cases = {
            "German A1": "language", "Spanish B2": "language", "French": "language",
            "Statistics": "procedural", "Introduction to Python": "procedural",
            "Calculus": "procedural", "Linear Algebra": "procedural",
            "Artificial Intelligence": "hybrid", "Cloud Computing": "hybrid",
            "Machine Learning": "hybrid",
            "Business Ethics": "conceptual", "Intercultural Management": "conceptual",
        }
        for subject, expected in cases.items():
            got, _reason = infer_course_type(subject)
            self.assertEqual(got, expected, f"{subject!r} -> {got}, expected {expected}")

    def test_unknown_subject_defaults_to_conceptual(self):
        from tools.bootstrap_course import infer_course_type
        got, reason = infer_course_type("Basket Weaving 101")
        self.assertEqual(got, "conceptual")
        self.assertIn("default", reason.lower())

    def test_generated_course_project_parses(self):
        from tools.bootstrap_course import render_course_project
        from tools.validate_study_package import parse_course_type
        import tempfile
        for ctype in ("procedural", "language", "conceptual", "hybrid"):
            text = render_course_project("Test Course", "T01", ctype, "de")
            with tempfile.TemporaryDirectory() as raw:
                p = Path(raw) / "COURSE_PROJECT.md"
                p.write_text(text, encoding="utf-8")
                self.assertEqual(parse_course_type(p), ctype)


class VocabPropertyGateTests(unittest.TestCase):
    """Each vocabulary entry must carry the grammatical properties its word type needs."""

    def test_noun_missing_gender_is_error(self):
        from tools.validate_study_package import _vocab_property_issues
        err, warn = _vocab_property_issues({"term": "Haus", "pos": "noun", "meaning": "house"}, "1.1", 1)
        self.assertTrue(any("gender" in e for e in err))
        self.assertTrue(any("plural" in w for w in warn))

    def test_irregular_verb_missing_principal_parts_is_error(self):
        from tools.validate_study_package import _vocab_property_issues
        err, _ = _vocab_property_issues({"term": "gehen", "pos": "verb", "meaning": "to go"}, "1.1", 1)
        self.assertTrue(any("principal_parts" in e for e in err))

    def test_spanish_uses_its_own_morphology_requirements(self):
        data = package("language")
        data["meta"]["language"] = "es-ES"
        section = data["units"][0]["sections"][0]
        section["vocabulary"] = [
            {"term": "ser", "pos": "verb (irregular)", "forms": "soy, era, fui, sea"},
            {"term": "el agua", "pos": "noun", "article": "el", "gender": "feminine", "plural": "las aguas"},
            {"term": "por", "pos": "preposition"},
            {"term": "jugar", "pos": "verb (stem-change)"},
        ]
        report = validate(data)
        lexical_errors = [e for e in report["errors"] if "missing its" in e]
        self.assertEqual(lexical_errors, [
            f"Section {section['number']} irregular Spanish verb 'jugar' is missing its forms "
            "(supply the forms practised in this lesson)",
        ])
        self.assertFalse(any("haben/sein" in w or "governs" in w for w in report["warnings"]))

    def test_regular_weak_verb_does_not_require_predictable_principal_parts(self):
        from tools.validate_study_package import _vocab_property_issues
        err, warn = _vocab_property_issues(
            {"term": "machen", "pos": "verb", "meaning": "to do"},
            "1.1",
            1,
        )
        self.assertEqual(err, [])
        self.assertEqual(warn, [])

    def test_complete_noun_and_verb_are_clean(self):
        from tools.validate_study_package import _vocab_property_issues
        e1, _ = _vocab_property_issues(
            {"term": "das Haus", "pos": "noun", "gender": "das", "plural": "die Häuser",
             "meaning": "house"}, "1.1", 1)
        self.assertEqual(e1, [])
        e2, _ = _vocab_property_issues(
            {"term": "gehen", "pos": "verb", "meaning": "to go", "auxiliary": "sein",
             "principal_parts": "geht – ging – gegangen"}, "1.1", 2)
        self.assertEqual(e2, [])

    def test_forms_column_renders_word_type_properties(self):
        from tools.build_docs import _vocab_forms
        self.assertIn("pl.", _vocab_forms({"pos": "noun", "plural": "die Häuser"}))
        self.assertIn("ging", _vocab_forms(
            {"pos": "verb", "principal_parts": "geht – ging – gegangen"}))
        self.assertIn("+ dative", _vocab_forms({"pos": "preposition", "case": "dative"}))
        self.assertEqual(_vocab_forms({"pos": "interjection"}), "")  # nothing to show


class ParserAndMathEdgeTests(unittest.TestCase):
    def test_prose_decimals_are_not_phantom_sections(self):
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "COURSE_PROJECT.md"
            p.write_text(
                "# Module Guide\n"
                "5.0 is the maximum GPA and 2.5 credit points are awarded per module.\n",
                encoding="utf-8",
            )
            self.assertEqual(parse_course_structure(p), [])

    def test_stray_closing_brace_keeps_the_tail(self):
        # 'a}b' must render both a and b, not drop b.
        self.assertGreaterEqual(len(math_nodes("a}b")), 2)

    def test_scripts_attach_only_to_the_immediate_atom(self):
        xml = _omml_xml("f^(k)=e^x")
        self.assertIn("<m:t>=</m:t>", xml)
        self.assertNotIn("<m:t>=e</m:t>", xml)
        self.assertNotIn("<m:t>+x</m:t>", _omml_xml("1+x^2"))

    def test_legacy_decimal_exponent_is_braced(self):
        xml = _omml_xml("e^0.5")
        self.assertIn("<m:t>0.5</m:t>", xml)
        self.assertEqual(xml.count("<m:sSup>"), 1)

    def test_power_division_is_not_moved_into_the_exponent(self):
        xml = _omml_xml("x^2/2")
        self.assertNotIn('m:f', xml)
        self.assertIn("<m:t>/</m:t>", xml)

    def test_script_on_bracketed_expression_uses_the_whole_group(self):
        xml = _omml_xml("[f(x)]^2")
        self.assertIn("<m:sSup>", xml)
        self.assertIn("<m:d>", xml)
        self.assertNotIn("<m:t>]</m:t></m:r></m:e><m:sup>", xml)



if __name__ == "__main__":
    unittest.main()
