# Active compiler tools

| Outcome | Canonical entry |
|---|---|
| Check pinned environment (DOCX builds) | `build_doctor.py` |
| Build the learner guide: one offline HTML file (default) | `../aion.py course build <slug>` → `build_docs.py <slug> --format html` |
| Build and publish it to the app (`<app data>/guides/<course_id>/`) | `../aion.py course build <slug> --publish` |
| Build every authored HTML guide and re-gate each file | `rebuild_unified_guides.py --format html --all --out <dir>` |
| Gate one HTML guide (exit 1 on any missing atom) | `guide_coverage.py <contract> <guide.html>` |
| Build all/selected authored DOCX guides | `rebuild_unified_guides.py` |
| Build one contract as DOCX (export) | `build_docs.py <slug>` / `../aion.py course build <slug> --format docx` |
| Apply maintained concept notes/visual studios | `enrich_visual_curricula.py --apply` |
| Verify the complete suite | `../scripts/check_build.py` |
| Prove same-toolchain DOCX repeatability | `verify_rebuild.py` |
| Render and audit | `release_checks.py render` / `unified_quality.py` |
| Package review downloads | `package_unified_review.py` |
| Synchronize the portable adapter | `sync_portable_visuals.py --apply` (`--check` exits 1 on drift) |

Applied one-off code migrations are preserved as non-executable historical text
under `../docs/history/applied-migrations/`. The optional legacy companion builders
are compatibility exports, not the supported default workflow. No tool here may
infer learner mastery from a successful document build.

## HTML guide (learner default)

`build_docs.py <slug> --format html` renders `study_package.json` through
`guide_html/` (learner view, course-type views, SVG/MathML/code/markdown engines)
into one self-contained `Study_Guide.html` (no network, CSP pinned, light/dark,
print) and writes it only after `guide_coverage.py` proves every learner atom is
in it. Outputs: `Study_Guide.html`, `assets/learner_view.json`,
`assets/coverage.json`, `assets/html_build_report.json`; a multi-level language
programme also gets `levels/` (`index.html` + one file per CEFR level, each gated).
It needs only the standard library: no `build_doctor` gate and no matplotlib. The
contract validator runs when its DOCX-visual checks can import, otherwise the
build records `Validation not run` and the coverage gate still decides.
`--publish` copies the gated build to `<app data>/guides/<course_id>/`
(`Study_Guide.html`, `learner_view.json`, `coverage.json`, plus the level files),
which the app's study mode reads first. `<app data>` defaults to the bundling
learning-hub's `data/`; `--data-root` overrides it.

Legacy, kept:
- `guide_progress_reader.py` (P9 page-image reader): legacy, kept: imported by
  guide_progress, release_bundle, personalize_listening_reader
  (`guide_progress.py`, `release_bundle.py`, `personalize_listening_reader.py`).
  No `aion`, rebuild or study-pack HTML path reaches it, and the study-pack
  adapter no longer ships it.
- `render_pipeline.py` is live: it is the release render path with receipts
  (`release_checks.py render`, `unified_quality.py`, `release_bundle.py`).
- `build_python_master_guide.py` and `build_german_grammar_companion.py` stay as
  DOCX exports; the HTML guide shows the same material as its "Master path" and
  "Grammar companion" views.

## Retained detailed reference

# Toolkit commands

- `bootstrap_course.py <slug> --name "<Course Name>"`: create a starter COURSE_PROJECT.md,
  inferring the `Course Type` (conceptual/procedural/hybrid/language) from the subject.
  `--type` overrides the guess; `--language <tag>` for language courses. Also `python aion.py course bootstrap`.
- `course_intake.py <slug>`: inventory and fully extract supported source files.
- `transcribe_media.py <slug>`: create or detect transcript sidecars for course media.
- `validate_study_package.py <json> --course-slug <slug> --manifest <manifest>`:
  validate hierarchy, source coverage, questions, and procedural verification. Also errors
  on a missing `COURSE_PROJECT.md` and on a `meta.course_type` that disagrees with its
  `Course Type`.
- `validate_research_sources.py <research_sources.json>`: validate the authority
  manifest for researched courses. Requires stable source IDs, owner/title/URL,
  authority and access dates, and claims labeled as direct evidence or curriculum
  inference. The course CLI and pipeline invoke it when the manifest exists.
- `build_docs.py <slug>`: one unified learner-facing `Study_Guide.docx`; legacy component types are explicit compatibility exports only. Every unified build prepares the bounded gap-review packet under `assets/gap-review/`. `--format html` builds the offline HTML guide instead (see "HTML guide" above).
- `gap_review.py prepare <contract> --out <job-directory>`: create a source-bound prompt and task batch for the authoring host. `validate-response` accepts only advisory proposals, never self-certified facts, tools or learner updates.
- `expand_german_vocabulary.py --apply`: apply the source-traceable, deduplicated vocabulary expansion. New words need complete required fields; ambiguous forms remain out of the approved expansion.
- `german_expansion_studios.py --apply`: integrate original communication exercises for the new vocabulary.
- `render_docs.py <slug>`: convert generated DOCX files to PDF and per-page PNGs for QA.
  Uses LibreOffice + Poppler where present, otherwise falls back to Microsoft Word (COM) +
  PyMuPDF on Windows. `render_docs.py <slug> --scan-only` runs the no-renderer OOXML QA scan
  (flags pseudo-LaTeX / internal-path leaks without a renderer).
- `vocab_ledger.py <slug1> <slug2> ...`: cross-level vocabulary audit for a CEFR language
  family (e.g. `german_a1 german_a2 german_b1 german_b2`). Reports per-level unique/net-new
  counts, within- and cross-level duplicates, and whether each level meets its internally declared vocabulary target (not an official CEFR count);
  `--seen-out <file>` writes the accumulated normalized term list to feed the next level.
  Also exposed as `python aion.py course vocab-ledger`.
- `assemble_language_pack.py <slug> --units <units.json> ... [--seen <lower-levels.json>]`:
  assemble a language-course `study_package.json` from authored units, deterministically
  removing any within-level or cross-level duplicate vocabulary (so no word repeats).
- `roadmap_creator.py <slug>`: create the optional CLU-RAG roadmap bundle.
- `gen_utils.py`: shared dynamic paths and DOCX components (incl. figure embedding and the
  canonical Aptos/orange/pearl theme, sentence-balanced prose, selective bold,
  tables, callouts, and page-layout primitives).
- `build_german_grammar_companion.py`: build the explicit 55-domain A1-B2
  Grammar Companion from the canonical curriculum and level contracts.
  `BuildContext`-driven localized labels).
- `labels.py`: localizable UI-label tables (en/de/es, English fallback, per-course
  `meta.labels` override) so a course's chrome renders in `meta.language`.
- `math_omml.py`: dependency-free LaTeX subset parser that emits editable native Word
  equations; legacy pseudo-LaTeX is normalized for backward compatibility.

`scripts/build_researched_learning_paths.py` is the maintained reference author
for the German A1-B2 and Python zero-to-ML/AI contracts. It writes the source
manifest, research notes, project brief, and study package before the standard
validation/build/render pipeline.

The builder intentionally requires a validated `study_package.json`. It does not use the
old shallow auto-extraction fallback.

Use LaTeX in formula expressions and mathematical work fields, `$...$` inline, and
`"format": "code"` for executable programming steps.

## Maintain current course contracts safely

The reviewed `input/<course>/study_package.json` is the current authoring contract.
Build it with the canonical unified compiler. Historical reconstruction scripts
such as `tools/build_cv_contract.py` and `tools/author_computer_vision.py` may rebuild
an earlier teaching edition; do not run them over a reviewed current contract as a
routine build step. Inspect their exact write scope first, stage any proposed
regeneration in a session-owned location, review its diff and reapply/verify current
clarity, source and visual annotations before adopting it. No provider change is
required to author or rebuild a course. Use the current authorized author/subagents.

Read `docs/design/digestible-teaching-standard.md` for explanatory answers, unit
routes, per-unit glossary and German/Python/quantitative teaching checks. New
contracts opt into `meta.answer_support_required: true`; legacy migrations report
remaining missing support instead of filling it with boilerplate.
