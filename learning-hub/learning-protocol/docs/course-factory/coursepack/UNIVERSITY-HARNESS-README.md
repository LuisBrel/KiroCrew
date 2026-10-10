# University Course Study-Pack Harness

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

This repository turns a course folder into source-grounded, assessment-focused Word
documents. A frontier model performs the synthesis; deterministic tools inventory every
source, validate coverage, render the documents, and make the result auditable.

## Repository layout

```text
University/
├── agents.md                         model-neutral synthesis instructions (canonical)
├── CLAUDE.md                         Claude entry point
├── ../skills/study-pack/             shared portable arbitrary-folder skill
├── .claude/agents/                   phase sub-agents (intake, synthesis, verify, QA, audit)
├── .claude/commands/goal.md          end-to-end orchestration command
├── cli.py                            interactive and command-line interface
├── input/<course_slug>/              official course materials
│   ├── COURSE_PROJECT.md             official hierarchy and assessment configuration
│   └── study_package.json            model-generated structured content contract
├── output/<course_slug>/
│   ├── Study_Guide.docx
│   ├── Worked_Examples.docx           practice & solutions workbook (procedural/hybrid)
│   ├── Revision_Companion.docx
│   ├── Assessment_Companion.docx
│   ├── generation_report.md           human-readable build and QA status
│   ├── roadmap/                        SUMMARY.md, project_instructions.md, roadmap.html, xtracker.js
│   └── assets/
│       ├── intake/                    manifest and extracted corpus
│       ├── render/                    PDF/PNG page-level QA evidence
│       ├── archive/                   retained prior runs
│       ├── study_package.json
│       ├── validation_report.json
│       └── build_report.json
└── tools/
    ├── bootstrap_course.py              starter COURSE_PROJECT.md + course_type inference
    ├── course_intake.py
    ├── transcribe_media.py
    ├── validate_study_package.py
    ├── build_docs.py
    ├── render_docs.py                   LibreOffice/Poppler, or Word COM + PyMuPDF fallback
    ├── gen_utils.py                     shared DOCX components, figures, BuildContext
    ├── labels.py                        localizable UI labels (en/de/es) keyed by meta.language
    ├── math_omml.py
    ├── vocab_ledger.py                  cross-level CEFR vocabulary audit (no repeats)
    ├── assemble_language_pack.py        assemble a language study_package.json with dedup
    ├── roadmap_creator.py
    ├── study_package_template.json
    ├── prompts/                        COURSE_PROJECT and synthesis prompt templates
    └── schemas/study_package.schema.json
```

All paths are resolved from the repository itself. The harness can be moved or mounted
anywhere; no user-specific University path is hard-coded. The repository path may contain
spaces (for example `/path/to/University copy`), so quote it in shell commands.

## Quality architecture

1. **Transcription and intake** inventory media, consume transcript sidecars, and read
   complete PDFs, DOCX files, Markdown, transcripts, and PowerPoint decks. Untranscribed
   media is explicitly marked `needs_transcription`.
2. **Synthesis** is performed by a capable model using `agents.md` or the shared
   `$study-pack` skill. Existing `study_outputs` folders are excluded.
3. **Validation** checks official section coverage, source references, active-recall
   answers, and calculation-verification evidence for procedural courses.
4. **Rendering** generates up to four polished DOCX documents from the same validated
   content contract, so every deliverable uses the same high-quality synthesis:
   - `Study_Guide.docx` teaches in official coursebook order (prose, definitions,
     comparisons, formulas, exam-sheet procedures) and carries a compact per-section
     worked-example index (Example | Level | Final answer) that points into the workbook.
     It no longer contains full step-by-step solutions.
   - `Worked_Examples.docx` is the Practice & Solutions Workbook: every easy/medium/hard
     worked example in full as compact marking-scheme step tables (# | Working | Why this
     step), plus optional unsolved `practice_problems` with answers at the end of each
     section. Emitted automatically for procedural/hybrid courses that contain worked
     examples (`course_type` is the router); its build keyword is `workbook`.
   - `Revision_Companion.docx` drives active-recall Q&A.
   - `Assessment_Companion.docx` rehearses the actual assessment format.
5. **Visual QA** renders every DOCX page to PNG and checks layout before delivery. A
   fast no-renderer scan (`python aion.py course render <slug> --scan-only`) also flags pseudo-LaTeX
   leaks and path leaks without needing LibreOffice.

The old shallow fallback (first 20 PDF pages, partial transcripts, filename matching) has
been removed from the final-quality path. If `study_package.json` is missing or invalid,
the builder stops instead of producing deceptively weak notes.

## Commands

Create an environment and install the harness dependencies once:

```bash
cd "/path/to/University"
py -m venv .venv
source .venv/bin/activate
py -m pip install -r requirements.txt
```

The repository path can live anywhere (for example `/path/to/University`) and may contain
spaces, so quote it in shell commands. The scripts resolve the repository root dynamically.

```bash
cd "/path/to/University"

python aion.py course list
python aion.py course transcribe artificial_intelligence --pending
python aion.py course intake artificial_intelligence
python aion.py course validate artificial_intelligence
python aion.py course build artificial_intelligence study_guide workbook revision assessment
python aion.py course render artificial_intelligence
python aion.py course render artificial_intelligence --scan-only
python aion.py course roadmap artificial_intelligence
```

`workbook` emits the Worked Examples workbook; for a procedural/hybrid course with worked
examples it is also produced automatically, and conceptual courses skip it unless you name
it explicitly. `--scan-only` runs the no-renderer OOXML quality scan (pseudo-LaTeX and path
leaks) without LibreOffice.

`transcribe` automatically uses a locally installed Whisper CLI. For another engine, set
`UNIVERSITY_TRANSCRIBE_COMMAND` to a tokenized command containing `{input}` and `{output}`
placeholders. `render` uses LibreOffice/soffice + Poppler `pdftoppm` when present, and
otherwise falls back to Microsoft Word (COM, via the `pywin32` dependency) + PyMuPDF on
Windows; it creates a render report plus one PNG per page, which still requires human or
visual-model inspection. If no renderer is available, use `--scan-only`.

### Portability

The repository is self-contained and dependency-light: everything resolves from the repo
root (no machine-specific paths), and installed packages are **not** carried in the checkout
(`.venv/`, `__pycache__/`, and regenerable `output/` render artifacts are git-ignored). To
move it, copy the repo (or clone), then recreate the environment fresh with
`py -m pip install -r requirements.txt`. Generated documents and render PNGs are regenerable
with `python aion.py course build/render <slug>`; the sources of truth kept in the repo are each course's
`input/<slug>/COURSE_PROJECT.md`, reference materials, and `study_package.json` contract.

The canonical course listing is available with:

```bash
python aion.py course list
```

The legacy `python cli.py` interactive menu remains available through the
compatibility shim.

Run the regression suite with:

```bash
py -m unittest -v tests.test_toolkit tests.test_expansion
```

`tests.test_toolkit` covers the core pipeline; `tests.test_expansion` covers the language
course type, i18n labels, figures, the tolerant structure parser, render-engine selection,
extended OMML, and the validator/CLI/intake hardening.

## Adding a course

1. Create `input/<course_slug>/`.
2. Add the official coursebook, assessment instructions, slides, transcripts, notes, and
   any media.
3. Copy `tools/prompts/course_project_config_template.md` to
   `input/<course_slug>/COURSE_PROJECT.md` and fill it from the official coursebook.
4. Check/transcribe media, then run intake.
5. Ask a frontier model to use the repository instructions or the bundled Codex skill to produce
   `study_package.json`.
6. Validate, build, run the render command, and visually inspect every page.

## Course types, figures, and languages

`Course Type` (in `COURSE_PROJECT.md`, cross-checked against `meta.course_type`) routes the
pipeline: `conceptual`, `procedural`, `hybrid`, or `language`. A **language** course
(e.g. German A1) is built to CEFR completeness — vocabulary tables, grammar paradigms,
model dialogues, pronunciation, and can-do goals per section — and loops until the level's
vocabulary and grammar inventory is covered. A full CEFR family (German A1→B2 ships as a
worked example, ~3550 unique words total) is built level by level; `python aion.py course vocab-ledger
<slug1> <slug2> ...` audits the family, proving each level meets its CEFR net-new
active-vocabulary target with **zero repeated words across levels** (`tools/vocab_ledger.py`
normalizes terms and reports within-/cross-level duplicates), and
`tools/assemble_language_pack.py --seen <lower-levels.json>` deterministically removes any
word already taught at a lower level. Set `meta.language` to the target language tag
(`de`, `es`, ...) so the document chrome (headings, callout captions, table headers) renders
in that language; the builder falls back to English for any untranslated label and honors
per-course overrides in `meta.labels`. Set `meta.institution` for non-IU courses. Embed
diagrams for visual subjects with section or worked-example `figures[]` (`{src, caption,
alt}`); the file resolves against the course input or output `assets/` folder, and a missing
file becomes a visible placeholder that validation flags. Rendering works via LibreOffice +
Poppler where present, and otherwise falls back to Microsoft Word (COM) + PyMuPDF on Windows.

## Procedural courses

For mathematics, statistics, algebra, programming, and similar courses, set
`Course Type: procedural` or `hybrid`. Each relevant concept must include formulas,
symbol definitions, recognition cues, method-selection guidance, considerations, a
`Step | What you do | What you write` method, and at least one easy, two medium, and three
genuinely different hard fully worked examples. Hard examples vary hidden wording,
parameters, domain/sign conditions, mixed methods, or other real reasoning demands rather
than only the numbers. Python must verify numerical
work and SymPy must verify symbolic transformations where applicable.

Sections may also carry optional teaching fields that deepen the Study Guide without
bloating it: `intuition`, `why_it_matters`, `explanation`/`deep_dive`, `connections`, and
`misconceptions[]`. Worked examples accept `id` and `result_summary` (used for the
Study-Guide index), plus optional `hidden_cues` and `calculator`; a section may list
unsolved `practice_problems[]`. The Study Guide keeps only the worked-example index; the
full step-by-step solutions and practice drills render into `Worked_Examples.docx`.

Mathematical `expression` and `work` fields use LaTeX and are emitted as editable native
Word equations (OMML), including fractions, roots, limits, integrals, sums, matrices,
Greek letters, subscripts, and superscripts. Inline mathematics uses `$...$`. Programming
steps use `"format": "code"` so executable source remains monospaced code rather than
being interpreted as mathematics.

Every unit begins with a copy-ready AI tutor prompt, and every document includes a
clickable bookmark-backed index in addition to Word's Navigation pane.
