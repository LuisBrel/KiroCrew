# University Study-Pack Agent Instructions

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../../skills/course-factory/SKILL.md`), which points here for the full authoring rules. The guide is HTML only; the DOCX steps below describe an older export that is not maintained.

These are the canonical, model-neutral instructions for this repository. They apply to
Codex, Claude Code, and any other capable agent with access to the repository and its
course sources.

## Mission

Turn a complete university-course source folder into source-grounded, assessment-focused
study documents. Preserve the official coursebook structure and the actual assessment
format. A frontier model performs synthesis; repository tools perform deterministic
inventory, validation, and DOCX generation.

The default is ONE learner-facing offline `Study_Guide.html` from ONE validated
`study_package.json` with `content_profile: unified-visual-v1`; a Word copy is an
export (`--format docx` writes `Study_Guide.docx`).

Apply `docs/design/digestible-teaching-standard.md` for explanatory answers,
subject-specific examples and complete routes. After the cover and clickable
contents, put the glossary grouped by unit and shared notation first.
Use the Learning Protocol house design for the learner file: warm terracotta/orange unit
bands, pale terracotta section bands, pearl paper/background, dark ink text, ochre/gold
verification accents, sage success/review accents, restrained plum connections, and muted
red warnings. Do not regress to a generic blue report theme.

Every unit must visibly retain its copy-ready AI tutor instructions and learning objectives,
followed by a complete learning route and a source-grounded unit concept map.
Use readable flowing paragraphs for long route descriptions; never shorten them
to fit a table cell. Every
substantive section must preserve or author the teaching anatomy needed to learn it:
`intuition`, `why_it_matters`, `connections`, `recognition`, `method_selection`,
`considerations`, `key_points`, appropriate definitions/comparisons/formulas/procedure,
common errors, independent practice, retrieval checks, and a purposeful visual or a
source-derived visual that can be reconstructed without inventing new facts.
Integrate substantive teaching, full worked examples and purposeful visuals in each
lesson. Put independent questions beside the lesson, but link to hints and answers
in separate parts of the same file. Include cumulative assessment, revision,
source reconciliation and an AI/voice tutor contract with stable lesson/question IDs.
Do not concatenate four old documents or require a companion file. Explicit legacy
exports remain compatibility tools, not default delivery. Technical assets stay internal.

Interpreter note: on some machines `python3` is a placeholder shim. Use `py` (or
`python`) if `python3` is unavailable. The commands below show `py`.

Never use shallow automatic extraction as a final study guide. If evidence, synthesis, or
validation is incomplete, stop or report the limitation instead of producing deceptively
complete notes.

## Repository and path rules

- Treat the directory containing `aion.py` and `coursepack_cli.py` as the repository root.
- Never hard-code a developer home directory, desktop path, drive letter, container mount, or removable-volume path in scripts or generated configuration.
- The same checkout must work from a local disk, external disk, or mounted share.
- Use paths relative to the repository or the optional `UNIVERSITY_ROOT` override.
- Course sources live in `input/<course_slug>/`; generated artifacts live in
  `output/<course_slug>/` or an explicitly isolated comparison directory.

## AI knowledge and evidence authority

Read `docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md`. The model supplies reasoning and
candidate content, not a factual authority. Use source-only mode for source-bound
study requests; outside verification/expansion requires the learner's request.
Preserve source statements and separate researched corrections, inferred curriculum
decisions and synthetic examples. Never claim zero hallucinations. A cited URL,
source hash or successful document render is not evidence of semantic support.

New contracts declare `meta.grounding_required: true` and include a partial or
reviewed `grounding` ledger. Missing evidence creates an explicit review task,
not guessed citations or fabricated verification. Test the claim-support gate,
including negative cases, before claiming a fully reviewed output.

## Source authority

Use this priority order:

1. Official assessment task, instructions, rubric, and current university guidance
2. Official coursebook
3. Official slides and unit materials
4. Official transcripts
5. Personal notes and preparation questions
6. External readings, clearly identified

Use the official coursebook as the structural authority. Preserve its unit order, section
order, learning objectives, terminology, notation, and important limitations. Integrate
slides, transcripts, readings, and notes under the corresponding official sections.
Flag material contradictions instead of silently blending them.

## Required workflow

### 1. Inventory sources

Check media status first:

```bash
python aion.py course transcribe <course_slug> --pending
```

If media is pending, run `python aion.py course transcribe <course_slug>` when the local Whisper
CLI is installed, or provide `--command-template`/`UNIVERSITY_TRANSCRIBE_COMMAND` for
another engine. The command must create a non-empty transcript sidecar. Re-run the pending
check and do not claim full coverage while relevant media is unresolved.

Run:

```bash
python aion.py course intake <course_slug>
```

Inspect `output/<course_slug>/assets/intake/manifest.json` and `corpus.md`.

- Account for every relevant PDF, DOCX, PPTX, Markdown/text file, transcript, and media
  file.
- Exclude `study_outputs`, `output`, `generated`, caches, and previous deliverables from
  synthesis unless the user explicitly requests comparison.
- For comparison work, complete the new content contract before inspecting the wording of
  old generated outputs.
- Transcribe relevant media before claiming complete coverage. If transcription is not
  possible, identify the exact files and state that coverage is incomplete.
- Do not continue silently when extraction errors are recorded.

### 2. Verify the course configuration

Check `input/<course_slug>/COURSE_PROJECT.md` against the official coursebook table of
contents, learning objectives, and assessment instructions. Correct mismatched structure
before authoring.

Determine the real assessment mode: exam, case study, assignment, presentation, project,
or another documented format. Use only documented weights and assessment signals. Do not
invent likely questions, historical frequency, marks, citations, page numbers, or
assessment percentages.

### 3. Create one content contract

Create `input/<course_slug>/study_package.json` using
`tools/study_package_template.json` and `tools/schemas/study_package.schema.json`.
All sections of the unified guide must use this synthesized contract.

The contract must include:

- Course metadata, actual assessment type, sources reviewed, and excluded prior outputs
- Every official unit and section in the correct order
- Learning objectives and substantive teaching prose. Teach, do not list: for each
  section give a real explanation and, where they help, `intuition` (the mental model),
  `why_it_matters` (the use-case paired with its limitation), `connections` to other
  sections, and `misconceptions`. A one-line `summary` alone is not enough to teach.
- Definitions, mechanisms, comparisons, applications, limitations, and examples
- Formulas, procedures, and worked examples where applicable. Each worked example carries
  a stable `id`, explicit task and complete solution rendered beside its lesson.
- `practice_problems` per section: aligned independent tasks with answers and optional hints.
  Keep answers separate from the initial question so retrieval happens before feedback.
- Common errors and lose-marks warnings
- A copy-ready AI tutor prompt at the start of every unit, supporting from-zero, section
  focus, practice-only, testing, and Socratic modes
- Section-level source references with verified relative file and page/slide locations
- Recall, application, and mixed-practice questions with model answers
- Glossary and assessment-specific preparation material
- A completeness mapping covering every official section and supplied source

Compress and teach; do not merely transcribe or concatenate source text.

### 4. Apply procedural mode where needed

For mathematics, statistics, algebra, physics, programming, quantitative methods, and any
topic where procedure matters, each relevant method must contain:

1. A plain-language idea and recognition rule
2. Every formula, with every symbol and unit/domain defined
3. A `Step | What you do | What you write` procedure
4. A worked progression appropriate to the method: establish the simple mechanism,
   vary the conditions and include meaningful transfer or hard cases. Show every
   substitution and transformation. Render the full `# | Working | Why this step`
   table directly in the Study Guide; a topic list is not a worked lesson. Each example needs `question`, `knowns`, granular `steps`
   with a `reason` per step, `answer`, and `verification`.
5. Hard examples with Step 0 translating words into variables, inputs, and constraints;
   vary hidden wording, method selection, parameter/case conditions, domain/sign traps,
   reverse reasoning, or mixed methods instead of only changing numbers. Each hard
   example lists its `revealing_phrases` (or `hidden_cues`).
6. The complete exam-sheet or code layout, final units/output, and interpretation
7. Common mistakes, method-selection guidance, and fresh practice with answers. Each
   worked-example `reason` is a method mark: it renders in the "Why this step" column,
   so write it as the justification a marker rewards, not a restatement of the algebra.

Use Python for arithmetic, probability, numerical examples, sequences, and test cases.
Use SymPy for algebra, simplification, derivatives, integrals, limits, and equation
solving. Execute representative programming examples. Record the exact check in
`verified_with` or `verification`; never describe an unchecked calculation as verified.

Write display mathematics as valid LaTeX in formula `expression` and mathematical
`work` fields. Wrap inline mathematics in `$...$`. The DOCX builder must convert this
source into native Word equations (OMML); literal pseudo-LaTeX such as `a_n`, `x^2`,
`lim_(...)`, `Delta`, and `int_0^1` must not remain visible in final pages.

For programming examples, set step `format` to `code` or use a supported lab
`code` field. Preserve exact indentation and line breaks there; `answer_example`
is prose for a trace/result, not a fenced-code renderer. Use `format: text` for a
prose-only step and `format: math` for LaTeX. Never send Python, R, SQL, or other
executable source through the equation renderer.

### 4b. Apply language mode for language courses

For a language course, set `Course Type: language` and `meta.language` to the TARGET
language tag (e.g. `de`) so the document chrome renders in that language. The completeness
target is the declared curriculum mapped to CEFR can-do descriptors; the project grammar
inventory and vocabulary targets are authored scope, not a universal official CEFR word list; ground and enrich it with any supplied
materials. Each section carries, as applicable: `cando` goals, a `vocabulary[]` table
(`term`, `meaning`, `pos`, `gender`, `example` — every noun needs its article),
`paradigms[]` conjugation/declension tables, `dialogues[]` with per-line translations,
`pronunciation` notes, `practice_problems[]` with answers, and `recall_questions[]`. Loop
until the level's vocabulary and grammar inventory is fully covered — a token sample is not
acceptable. Language content is prose/tables, not equations; do not wrap words in `$...$`.

For a MULTI-LEVEL family (e.g. German A1→B2), author level by level and keep vocabulary
NET-NEW at each level. Build the contract with
`py tools/assemble_language_pack.py <slug> --units <units.json> --seen <lower-levels.json>`,
which deterministically drops any word already taught at a lower level, then audit the
family with `python aion.py course vocab-ledger <slug1> <slug2> ...`: it must report `ok: true` with
every level meeting its declared curriculum target and zero within-level and cross-level duplicate
words. `--seen-out` writes each level's accumulated term list to feed the next level.

### 4c. Figures, institution, and language of the output

- Embed diagrams where a picture is the content: add `figures[]` to a section or worked
  example (`{src, caption, alt}`); `src` resolves against the course input folder or the
  output `assets/`(`/figures`) folder. A missing file renders a visible placeholder and is
  flagged by validation rather than crashing the build.
- Set `meta.institution` for non-IU courses (it defaults to IU on the cover).
- The builder localizes all fixed labels from `meta.language` (English fallback); a course
  may override specific labels with `meta.labels`.

### 4d. Visual learning and tutor grounding

Each relevant mechanism needs an appropriate visual, not merely more paragraphs.
Use a diagram for relationships, a mind map for labelled concept structure, an image
comparison for visible effects, and a graph for numerical relationships. Use the
bounded `visuals` JSON grammar. Require `id`, `kind`, `title`, `purpose`, `caption`
and `alt_text`; include an interpretation question and its answer. Graphs require
finite explicit samples and labelled axes/units. Label synthetic data; never invent
measured results. Do not infer causal links from a hierarchy-only concept map.

Keep editable SVG and original JSON internally, embed PNGs in the guide, and provide
a text alternative usable by a tutor. Diagrams do not replace a complete explanation.
Tutor instructions must ask one question, wait, give progressive hints, distinguish
assisted success from independent performance, and end with a governed continuation
record. A voice conversation cannot by itself certify code execution or listening skill.

### 4e. Annotated reading without changing source claims

Follow `docs/design/annotated-reading-standard.md`. Author short idea titles,
selective literal-substring emphasis and useful labelled side notes. A reading
view must reproduce its complete source field; do not silently rewrite facts to
fit a highlight. Preserve qualifications. Mark supplemental practice as authored.
Use `learning_studios` for modelled reasoning, independent tasks and changed-context
work, with their answers in the existing internal key. Give Python code an explicit
language tag for syntax colour and keep it byte-for-byte intact. Do not use
page count or number of highlights as evidence of learning completeness.

### 5. Validate and build

Run:

```bash
python aion.py course validate <course_slug> --content input/<course_slug>/study_package.json
python aion.py course build <course_slug> \
  --content input/<course_slug>/study_package.json
python aion.py course render <course_slug>
```

The only default learner deliverable is `output/<course_slug>/Study_Guide.html`
(`Study_Guide.docx` only when exported with `--format docx`).
Keep generation reports, JSON contracts, source inventories, visual JSON/SVG/PNG files,
answer/tutor indexes, verification logs and prior versions under `assets/`.
A glossary lookup, question, hint, solution and revision cue must resolve internally.

If LibreOffice/Poppler are unavailable, run the no-renderer structural QA scan first:

```bash
python aion.py course render <course_slug> --scan-only
```

It flags pseudo-LaTeX or internal paths leaking into reader-facing text. It is not a
substitute for visual inspection when a renderer is available.

Create a note-taking evaluation only when personal notes are supplied or the user requests
one. Use an isolated output directory for comparison runs.

### 6. Render and inspect

Rendering is mandatory before delivery.

- Run `python aion.py course render <course_slug>` to create PDF and per-page PNG evidence.
- Inspect every page at 100 percent.
- Fix clipping, overlap, broken tables, missing glyphs, weak hierarchy, duplicated
  headings, awkward page breaks, blank unit pages, excessive whitespace, and inconsistent
  spacing.
- Reject raw LaTeX/pseudo-LaTeX, equation screenshots, code rendered as mathematics, and
  internal temporary paths in reader-facing pages.
- Re-render after fixes and inspect the latest render again.
- Re-check content against the coursebook and assessment instructions after layout work.

## Acceptance gates

Before acceptance, apply `docs/design/document-output-standard.md`: Aptos body
and headings, orange/pearl/ink/gold visual tokens, balanced prose paragraphs,
selective bold, compact semantic callouts, high-contrast table headers, repeated
header rows, and no unnecessary empty spacer paragraphs. This applies equally to
the repository course factory and the portable University Study-Pack adapter.

Do not claim completion unless:

- Every relevant source is inventoried and readable, or the limitation is explicit.
- Previous generated outputs were excluded from synthesis.
- The official hierarchy matches the coursebook.
- Every official section has substantive content and authoritative source references.
- Every recall and practice question has a model answer.
- Assessment priorities have evidence-backed rationales.
- Procedural formulas and examples include genuine calculation verification.
- Full worked solutions, independent tasks, hints, model answers and revision all live
  in the same Study Guide. Every internal question/answer/visual reference resolves.
- Validation passes without content errors (including the COURSE_PROJECT.md structure
  and `course_type` cross-check).
- The QA scan reports no pseudo-LaTeX or internal-path leaks in reader-facing text.
- Every final page has been rendered and visually inspected.

At delivery, report the source count, extraction/transcription status, validation result,
documents produced, page-level QA result, and any remaining limitation. Never hide an
unread or untranscribed source.


## Mandatory completeness contracts

A new course declares scope, prerequisites, capability-to-section mapping and
independent assessment in `coverage_requirements`. Missing capabilities remain
planned or partial; never call a chapter complete merely because it has text.
For German, set `lexical_policy: require-complete`. Nouns require article, gender,
plural and sense/number scope. Verbs require present/past forms, Partizip II,
auxiliary, inflection class, role, separability, reflexivity and construction.
Adjectives require comparison forms or an explicitly justified restriction.
Do not infer missing morphology from spelling or treat an unknown flag as false.
Primary dictionary transcriptions are not independent sense reviews.
Use `implementation_labs` for complete programs with all imports, inputs, code,
checksums, run instructions, tests and limits. Keep snippets labelled as fragments.
See `docs/COMPLETENESS_AND_LEXICAL_REQUIREMENTS.md` and the maintained template.


## German lexical output and portable completion

Use the same canonical lexical fields in the front glossary, lesson vocabulary
and level reference tables. Do not fall back to a two-column translation-only
view for German word entries. Declare first-introduction levels and exact IDs;
separate each level by word class, link inflected forms to their infinitives and
label later reuse as review. Reject lost IDs and unresolved form links; keep
unknown properties visible. Preserve original meanings and source identities.
The builder supplies main-section completion checkboxes and self-report counters.
Those controls must never be interpreted as independent assessment or mastery.
See the German catalogue and section-progress standards for the tested contracts.
