from __future__ import annotations

import json
import copy
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn

from tools import course_intake
from tools import transcribe_media
from tools import render_docs
from tools.build_docs import build_study_guide
from tools.gen_utils import (
    CONTENT_WIDTH_DXA,
    UNIVERSITY_ROOT,
    add_code_block,
    list_available_courses,
)
from tools.math_omml import normalize_math, split_legacy_math
from tools.validate_study_package import parse_course_structure, validate
_NO_MATPLOTLIB = __import__("importlib.util").util.find_spec("matplotlib") is None
_NEEDS_MATPLOTLIB_REASON = "matplotlib is not installed: this test draws figures into a DOCX guide (pip install -r learning-hub/requirements.txt)"


def package(course_type="conceptual"):
    formula = []
    example = []
    if course_type in {"procedural", "hybrid"}:
        formula = [{
            "name": "Arithmetic term",
            "expression": "a_n = a_1 + (n - 1)d",
            "meaning": "Find the nth term.",
            "symbols": [{"symbol": "d", "meaning": "Common difference"}],
            "verified_with": "SymPy substitution check passed.",
        }]
        base_example = {
            "title": "Find a term",
            "difficulty": "Easy",
            "question": "Find a_3 when a_1 = 1 and d = 2.",
            "knowns": ["a_1 = 1", "d = 2", "n = 3"],
            "exam_plan": "State, substitute, simplify, interpret.",
            "steps": [
                {"work": "a_n = a_1 + (n-1)d", "reason": "State the formula", "source": "coursebook"},
                {"work": "a_3 = 1 + (3 - 1)2", "reason": "Substitute known values", "source": "question"},
                {"work": "a_3=5", "reason": "Simplify", "source": "arithmetic"},
            ],
            "answer": "a_3 = 5",
            "verification": "Python returned 5.",
            "exam_tip": "Keep one transformation per line.",
        }
        example = []
        for idx, difficulty in enumerate(("Easy", "Medium", "Medium", "Hard", "Hard", "Hard"), start=1):
            item = copy.deepcopy(base_example)
            item["title"] = f"Variant {idx}"
            item["difficulty"] = difficulty
            if difficulty == "Hard":
                item["revealing_phrases"] = ["hidden wording", "domain condition"]
            example.append(item)
    return {
        "schema_version": "1.0",
        "meta": {
            "course_name": "Test Course",
            "course_code": "TEST01",
            "course_type": course_type,
            "assessment_type": "exam",
            "language": "en",
            "source_policy": "coursebook-first",
            "generated_from": ["Course_Book.pdf"],
            "excluded_sources": ["study_outputs/**"],
            "unresolved_sources": [],
        },
        "how_to_use": "Study and retrieve.",
        "units": [{
            "number": "1",
            "title": "Foundations",
            "objectives": ["Explain the concept."],
            "tutor_prompt": "Teach this unit using from-zero, practice, test, and Socratic modes.",
            "sections": [{
                "number": "1.1",
                "title": "Core concept",
                "summary": "A concise explanation.",
                "recognition": "Use this when equal increments create a constant difference.",
                "method_selection": ["Use the arithmetic-term formula for a constant difference."],
                "considerations": ["Check the index convention before substituting."],
                "definitions": [{"term": "Term", "definition": "Definition"}],
                "key_points": ["Point"],
                "comparisons": [{
                    "title": "Comparison",
                    "headers": ["Aspect", "A", "B"],
                    "rows": [["Meaning", "One", "Two"]],
                }],
                "formulas": formula,
                "procedure": [{"step": "1", "action": "List knowns", "write": "$a_1,d,n$"}],
                "worked_examples": example,
                "traps": [],
                "exam_notes": ["State the formula before substitution."],
                "recall_questions": [{
                    "question": "What is the concept?",
                    "answer": "A concise answer.",
                    "type": "define",
                }],
                "source_refs": [{"file": "Course_Book.pdf", "pages": "1-2"}],
            }],
            "unit_self_test": [{
                "question": "Apply the concept.",
                "answer": "Application answer.",
                "type": "application",
            }],
        }],
        "glossary": [{"term": "Term", "definition": "Definition", "unit": "1"}],
        "assessment": {
            "overview": "A documented final exam.",
            "task_types": ["Define and apply concepts."],
            "rapid_recall": ["Fact"],
        },
    }


class ToolkitTests(unittest.TestCase):
    def test_root_is_repository_location(self):
        self.assertEqual(UNIVERSITY_ROOT, Path(__file__).resolve().parents[1])
        self.assertIn("artificial_intelligence", list_available_courses())

    def test_intake_excludes_prior_outputs(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "notes.txt").write_text("official notes", encoding="utf-8")
            old = root / "study_outputs"
            old.mkdir()
            (old / "old.txt").write_text("must not be read", encoding="utf-8")
            paths = [rel.as_posix() for _, rel in course_intake._iter_sources(root)]
            self.assertEqual(paths, ["notes.txt"])

    def test_procedural_verification_is_enforced(self):
        data = package("procedural")
        data["units"][0]["sections"][0]["formulas"][0].pop("verified_with")
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("verified_with" in item for item in report["errors"]))

    def test_procedural_example_ladder_is_enforced(self):
        data = package("procedural")
        data["units"][0]["sections"][0]["worked_examples"] = data["units"][0]["sections"][0]["worked_examples"][:2]
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("at least 6 worked examples" in item for item in report["errors"]))

    def test_formula_expression_rejects_english_prose(self):
        data = package("procedural")
        data["units"][0]["sections"][0]["formulas"][0]["expression"] = (
            "For every epsilon there is N such that the condition holds"
        )
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("contains prose in expression" in item for item in report["errors"]))

    def test_media_sidecar_is_consumed_without_duplicate_inventory(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            media = root / "lecture.mp4"
            media.write_bytes(b"media")
            transcript = transcribe_media.sidecar_path(media)
            transcript.write_text("Complete transcript", encoding="utf-8")
            self.assertEqual(course_intake.media_transcript(media), transcript)
            paths = [rel.as_posix() for _, rel in course_intake._iter_sources(root)]
            self.assertEqual(paths, ["lecture.mp4"])
            self.assertEqual(transcribe_media.discover_media(root), [media])

    def test_render_resolves_relative_input_dir_once(self):
        with tempfile.TemporaryDirectory() as raw:
            input_dir = Path(raw).resolve()
            docx = input_dir / "Guide.docx"
            docx.write_bytes(b"placeholder")
            self.assertEqual(
                render_docs.resolve_docx_path(Path("Guide.docx"), input_dir),
                docx,
            )

    def test_manifest_source_coverage_is_enforced(self):
        data = package()
        with tempfile.TemporaryDirectory() as raw:
            manifest = Path(raw) / "manifest.json"
            manifest.write_text(json.dumps({
                "sources": [
                    {"path": "Course_Book.pdf", "type": "pdf", "status": "extracted"},
                    {"path": "Slides.pdf", "type": "pdf", "status": "extracted"},
                ],
                "summary": {"needs_transcription": 0, "errors": 0},
            }), encoding="utf-8")
            report = validate(data, manifest_path=manifest)
        self.assertFalse(report["valid"])
        self.assertTrue(any("Slides.pdf" in item for item in report["errors"]))

    def test_priority_requires_evidence_rationale(self):
        data = package()
        data["units"][0]["sections"][0]["priority"] = "HIGH"
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("priority_rationale" in item for item in report["errors"]))

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_valid_package_and_docx_geometry(self):
        data = package("hybrid")
        report = validate(data)
        self.assertTrue(report["valid"], report)
        doc = build_study_guide(data)
        headings = [
            p.text for p in doc.paragraphs
            if p.style and p.style.name == "Heading 2"
        ]
        self.assertEqual(headings.count("1.1 Core concept"), 1)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "guide.docx"
            doc.save(path)
            reread = Document(path)
            self.assertGreaterEqual(len(reread.tables), 3)
            for table in reread.tables:
                tbl_w = table._tbl.tblPr.find(qn("w:tblW"))
                self.assertIsNotNone(tbl_w)
                self.assertEqual(int(tbl_w.get(qn("w:w"))), CONTENT_WIDTH_DXA)

    def test_legacy_math_normalizes_to_latex(self):
        normalized = normalize_math(
            "lim_(n->infinity) (2n+1)/(n+3) and Delta a_n >= 0"
        )
        self.assertIn(r"\lim_{n\to \infty}", normalized)
        self.assertIn(r"\frac{2n+1}{n+3}", normalized)
        self.assertIn(r"\Delta a_n \ge", normalized)
        self.assertEqual(
            normalize_math("epsilon, sin x, and 1/n"),
            r"\epsilon, \sin x, and \frac{1}{n}",
        )
        self.assertIn(r"\approx", normalize_math("V=pi/4 approx 1.5"))

    def test_legacy_inline_math_is_isolated_from_prose(self):
        segments = split_legacy_math(
            "Determine lim_(n->infinity) (2n+1)/(n+3)."
        )
        prose = "".join(value for is_math, value in segments if not is_math)
        math = "".join(value for is_math, value in segments if is_math)
        self.assertIn("Determine", prose)
        self.assertNotIn("Determine", math)
        self.assertIn("lim_(n->infinity)", math)
        self.assertIn("(2n+1)/(n+3)", math)
        self.assertEqual(split_legacy_math("Compute the complete infinite sum."), [
            (False, "Compute the complete infinite sum.")
        ])
        self.assertEqual(split_legacy_math("Run a sign/size sanity check."), [
            (False, "Run a sign/size sanity check.")
        ])
        self.assertEqual(
            split_legacy_math("German-speaking = categorical imperative"),
            [(False, "German-speaking = categorical imperative")],
        )
        equality = split_legacy_math("a_1 = 1")
        self.assertEqual("".join(value for is_math, value in equality if is_math), "a_1 = 1")

    def test_extended_latex_commands_and_compact_fractions_normalize(self):
        doc = Document()
        from tools.gen_utils import add_equation
        add_equation(
            doc,
            r"\lvert q\rvert<1\Longleftrightarrow\frac23<1\quad\cdots",
        )
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "extended-math.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        self.assertIn("⇔", xml)
        self.assertIn("⋯", xml)
        self.assertIn("<m:f>", xml)
        self.assertNotIn("Longleftrightarrow", xml)
        self.assertNotIn("lvert", xml)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_study_guide_contains_native_word_equations(self):
        data = package("hybrid")
        data["units"][0]["sections"][0]["formulas"][0]["expression"] = (
            r"\lim_{n\to\infty}\frac{2n+1}{n+3}=2"
        )
        data["units"][0]["sections"][0]["worked_examples"][0]["steps"][0]["work"] = (
            r"a_3=\frac{1+(3-1)\cdot 4}{1}"
        )
        doc = build_study_guide(data)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "native-math.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        self.assertIn("<m:oMathPara", xml)
        self.assertIn("<m:f>", xml)
        self.assertIn("<m:limLow>", xml)
        self.assertIn("∞", xml)
        self.assertNotIn(">a_n =", xml)
        self.assertIn("w:hyperlink", xml)
        self.assertIn("w:bookmarkStart", xml)
        self.assertIn("Interactive Index", xml)

    def test_python_source_is_rendered_as_code_not_math(self):
        doc = Document()
        add_code_block(doc, "for value in values:\n    total += value", label="Step 1")
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "code.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        from tools.gen_utils import FONT_CODE
        self.assertIn(FONT_CODE, xml)
        self.assertEqual(doc.paragraphs[-1].text, "for value in values:\n    total += value")
        self.assertIn("for value in values:", xml)
        self.assertNotIn("<m:oMath", xml)

    def test_hybrid_illustrative_example_does_not_force_full_ladder(self):
        # A hybrid course may show one illustrative example without the 6-ladder or the
        # full procedural scaffold; the ladder is a procedural-only mandate.
        data = package("hybrid")
        section = data["units"][0]["sections"][0]
        section["worked_examples"] = section["worked_examples"][:1]
        for field in ("recognition", "method_selection", "considerations", "exam_notes"):
            section.pop(field, None)
        report = validate(data)
        self.assertTrue(report["valid"], report["errors"])

    def test_procedural_still_requires_full_ladder(self):
        data = package("procedural")
        section = data["units"][0]["sections"][0]
        section["worked_examples"] = section["worked_examples"][:1]
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("at least 6 worked examples" in e for e in report["errors"]))

    def test_duplicate_worked_example_id_is_rejected(self):
        data = package("procedural")
        examples = data["units"][0]["sections"][0]["worked_examples"]
        examples[0]["id"] = "dup_1"
        examples[1]["id"] = "dup_1"
        report = validate(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("Duplicate worked-example id" in item for item in report["errors"]))

    def test_missing_course_project_fails_loud(self):
        data = package()
        with tempfile.TemporaryDirectory() as raw:
            report = validate(data, course_dir=Path(raw))
        self.assertFalse(report["valid"])
        self.assertTrue(any("COURSE_PROJECT.md is missing" in item for item in report["errors"]))

    def test_course_type_mismatch_is_rejected(self):
        data = package("conceptual")
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "COURSE_PROJECT.md").write_text(
                "## Overview\n- Course Type: procedural\n\n## Required structure\n- 1.1 Core concept\n",
                encoding="utf-8",
            )
            report = validate(data, course_dir=root)
        self.assertFalse(report["valid"])
        self.assertTrue(any("does not match COURSE_PROJECT.md" in item for item in report["errors"]))

    def test_workbook_builds_with_compact_step_tables(self):
        data = package("procedural")
        from tools.build_docs import build_workbook
        doc = build_workbook(data)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "workbook.docx"
            doc.save(path)
            reread = Document(path)
            # One compact steps table per example (>=6) plus contents/etc.
            self.assertGreaterEqual(len(reread.tables), 6)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        self.assertIn("<m:oMath", xml)
        self.assertIn("Why this step", xml)

    @unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
    def test_study_guide_contains_full_solutions_and_internal_answers(self):
        data = package("procedural")
        doc = build_study_guide(data)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "guide.docx"
            doc.save(path)
            with ZipFile(path) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
        # Full solutions and answers now live in the same learner-facing file.
        self.assertNotIn("Worked_Examples.docx", xml)
        self.assertIn("Final answer", xml)
        self.assertIn("Why this step", xml)
        self.assertIn("Answers and correction guidance", xml)

    def test_qa_scan_ignores_native_equations_but_catches_prose_latex(self):
        from tools.gen_utils import add_equation, add_rich_text, style_document
        from tools.render_docs import scan_docx_quality
        # A document whose ONLY LaTeX-looking content is inside native equations must pass.
        clean = Document()
        add_equation(clean, r"\frac{a}{b}+\sqrt{x}")
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "clean.docx"
            clean.save(p)
            self.assertTrue(scan_docx_quality(p)["ok"], scan_docx_quality(p))
        # Pseudo-LaTeX in reader-facing prose must be flagged.
        dirty = Document()
        add_rich_text(dirty.add_paragraph(), r"the limit is \frac{1}{n} as shown")
        with tempfile.TemporaryDirectory() as raw:
            p = Path(raw) / "dirty.docx"
            dirty.save(p)
            self.assertFalse(scan_docx_quality(p)["ok"])

    def test_ai_course_project_matches_official_structure(self):
        # R24 B2 rebuilt the course from public sources: 12 units, 61 N.M sections, exactly as
        # input/artificial_intelligence/COURSE_PROJECT.md lists them (titles verbatim, in order).
        project = UNIVERSITY_ROOT / "input" / "artificial_intelligence" / "COURSE_PROJECT.md"
        expected_sections = [
            ('1.1', 'The level map, projects and level-up checks'),
            ('1.2', 'How to study: retrieval, spacing and reading papers'),
            ('2.1', 'Defining AI and its historical developments'),
            ('2.2', 'The AI winters'),
            ('2.3', 'Expert systems'),
            ('2.4', 'Notable advances'),
            ('2.5', 'Narrow versus general AI and application areas'),
            ('3.1', 'Linear algebra: vectors, matrices and linear maps'),
            ('3.2', 'Calculus: derivatives, gradients and the chain rule'),
            ('3.3', "Probability, Bayes' rule and information"),
            ('3.4', 'Optimisation and gradient descent'),
            ('3.5', 'Python and NumPy: vectorized computation'),
            ('4.1', 'Intelligent agents and environments'),
            ('4.2', 'Uninformed search and A* search'),
            ('4.3', 'Constraint satisfaction problems'),
            ('4.4', 'Adversarial search and games'),
            ('4.5', 'Logic, inference and planning'),
            ('4.6', 'Probabilistic reasoning and decisions'),
            ('5.1', 'What is reinforcement learning?'),
            ('5.2', 'Markov decision processes and return'),
            ('5.3', 'Value functions, Bellman equations and dynamic programming'),
            ('5.4', 'Temporal-difference learning and SARSA'),
            ('5.5', 'Q-learning step by step'),
            ('6.1', 'Introduction to NLP and application areas'),
            ('6.2', 'Basic NLP techniques'),
            ('6.3', 'Vectorizing text: one-hot, bag-of-words and TF-IDF'),
            ('6.4', 'Word embeddings and semantic similarity'),
            ('7.1', 'Introduction to computer vision'),
            ('7.2', 'Image representation: pixels, channels and sampling'),
            ('7.3', 'Image geometry: the pinhole camera and projection'),
            ('7.4', 'Filtering and convolution'),
            ('7.5', 'Feature detection: edges, corners and descriptors'),
            ('8.1', 'Learning from data: tasks, splits and metrics'),
            ('8.2', 'Linear and logistic regression'),
            ('8.3', 'Overfitting, regularisation and cross-validation'),
            ('8.4', 'Classic models: trees, ensembles, k-NN and SVMs'),
            ('8.5', 'Unsupervised learning: clustering and PCA'),
            ('9.1', 'Neural networks: neurons, layers and activations'),
            ('9.2', 'Backpropagation and automatic differentiation'),
            ('9.3', 'Training deep networks'),
            ('9.4', 'Convolutional neural networks'),
            ('9.5', 'Semantic segmentation'),
            ('9.6', 'Attention and the Transformer'),
            ('10.1', 'Deep reinforcement learning: DQN and policy gradients'),
            ('10.2', 'Autoencoders, VAEs and GANs'),
            ('10.3', 'Diffusion models'),
            ('10.4', 'Multimodal models: vision transformers and CLIP'),
            ('11.1', 'Tokenization and language modelling'),
            ('11.2', 'Pretraining large language models'),
            ('11.3', 'Fine-tuning and parameter-efficient adaptation'),
            ('11.4', 'Learning from human preferences: RLHF and DPO'),
            ('11.5', 'Prompting, in-context learning and test-time reasoning'),
            ('11.6', 'Retrieval-augmented generation'),
            ('11.7', 'LLM agents and tool use'),
            ('12.1', 'Reading and reproducing papers'),
            ('12.2', 'Experiment design, baselines and evaluation'),
            ('12.3', 'Scaling laws and compute'),
            ('12.4', 'Interpretability'),
            ('12.5', 'Alignment and safety'),
            ('12.6', 'AI law, ethics and governance'),
            ('12.7', 'Writing and publishing research'),
        ]
        expected_units = [
            ('1', 'Start Here: How to Learn AI from Zero to Research', 2),
            ('2', 'Level 0: What AI Is and Where It Came From', 5),
            ('3', 'Level 0: Mathematics and Python Toolkit', 5),
            ('4', 'Level 1: Classical AI: Search, Logic and Uncertainty', 6),
            ('5', 'Level 1: Reinforcement Learning', 5),
            ('6', 'Level 1: Natural Language Processing Foundations', 4),
            ('7', 'Level 1: Computer Vision Foundations', 5),
            ('8', 'Level 2: Machine Learning Fundamentals', 5),
            ('9', 'Level 2: Deep Learning', 6),
            ('10', 'Level 3: Deep RL and Generative Models', 4),
            ('11', 'Level 3: Large Language Models', 7),
            ('12', 'Level 4: Research Practice and Responsible AI', 7),
        ]
        self.assertEqual(parse_course_structure(project), expected_sections)
        from tools.roadmap_creator import parse_course_project
        units = parse_course_project(project)
        self.assertEqual([(u["number"], u["title"], len(u["sections"])) for u in units], expected_units)
        self.assertEqual([(s["number"], s["title"]) for u in units for s in u["sections"]], expected_sections)


if __name__ == "__main__":
    unittest.main()
