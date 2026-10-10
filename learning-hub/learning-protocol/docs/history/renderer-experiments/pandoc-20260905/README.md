# Computer Vision — restored unified guide

This is the reference-blue-teal-v2 restoration of the document-only Pandoc builder. It corrects the loss of teaching structure and visual hierarchy in the earlier plain 68-page edition. It does not replace the full Learning Protocol runtime or claim completion of other courses.

## What is restored

- Real unit/section headings, blue and teal heading bands, a clickable index, unit routes and running unit headers.
- Named teaching blocks for intuition, purpose, connections, recognition, assumptions, misconceptions, errors and exam-sheet checks.
- Comparison, notation, procedure and fully worked solution tables with repeated header rows.
- Per-unit tutor prompts, restrained emphasis, and answer navigation organized by teaching section.

The current main lesson content and question/answer text are retained. The earlier guide's teaching cues and tables are separately attributed. Existing technical correction notes remain visible; the formatting pass is not a fresh technical-source audit.

The verified document has 5 units, 16 sections, 74 glossary terms, 25 worked examples, 119 questions, 23 figures, 70 tables, 149 native Word equations and 378 valid internal links. All 22 figures from the previous guide are byte-preserved; the additional illustration comes from the user's supplied older guide. The inspected render has 98 pages. Pagination may vary across office/font environments.

## Build from the supplied reproducibility package

The repository contains the renderer and tests, not the original university sources or the private document fixtures. The accompanying build package supplies the enriched authored contract, preserved figures and comparison fixtures needed for the full test suite.

With Pandoc installed and available on PATH, run from the package root:

```bash
python -m pip install -r requirements.txt
python -m pytest -q repaired_pipeline
python repaired_pipeline/local_course_build.py restored_study_package.json \
  --visual-root preserved_visuals --out rebuilt/Study_Guide.docx
```

Use a fresh output directory. Reusing an output path replaces that generated document. The verified delivered copy remains under `output/`; building to `rebuilt/` does not overwrite it.

The contract must explicitly supply the named teaching fields. Missing required cues fail the audit rather than disappearing silently. To test a repository checkout with these full fixtures, set `RESTORATION_FIXTURE_DIR` to the package root. Without the private fixtures, fixture-dependent tests skip and must not be reported as a complete 84-test run.

## Verification and release boundaries

`restoration_qa.json` records the exact delivered DOCX hash, PDF hash and review scope. All 98 rendered pages were visually inspected, and 84 tests passed. Tests cover content/structure retention, visual hashes, navigation, style hierarchy and bounded numerical examples; they do not certify every original source statement, a full ML project or current examination rules.

A rebuild does not inherit visual approval. Render it to page images and inspect every page again. The generation report intentionally leaves visual review pending until that independent review is completed.

This backend has been exercised with the Computer Vision contract only. It is not a complete German grammar/vocabulary or Python project-ladder renderer. No learner state, live app, default branch, credentials, original university PDFs or font files are changed or included by this package.

Only trusted, reviewed authoring contracts should be processed: Markdown passed to Pandoc is not a sandbox for hostile documents. Preserved visual paths are bounded to the supplied visual root and verified by hash.
