# Course quality rulebook

The bar every Learning Hub study guide meets. `python aion.py course quality <slug>` (run from
`learning-hub/learning-protocol/`) prints one `FIX` line per scorecard miss and points back here.
Every new or updated course requires `QUALITY OK` and a separate Gate 7 pass from `pedagogy_gate.py`.

The base scorecard has 13 rows. It includes six factory gates (coverage, structure, priorities,
exam signals, diagrams, method cards) and seven rubric checks (validation, key points, glossary, math,
teaching depth, Python checks, renderer sync). An inline `unit0` block adds a pedagogy row. Exit codes
are `0` when every row passes, `1` when a row fails, `3` while the contract is missing, and `4` when
some rows could not run and the rest passed.

Rules marked **checked** are enforced by the scorecard. Apply the Gate 7 authoring rules below and
verify them with the standalone check. The other authoring rules need reviewer judgment. Provenance
tags such as (R16 H5) name the round that set the rule. Each tag points to a file under "Sources cited".

The guide format is HTML only: one self-contained offline `Study_Guide.html`. DOCX (Word) is an older
export that is not maintained; no rule here applies to it and the scorecard never builds or checks it.

## Coverage

- **checked** Every learner text leaf of `study_package.json` reaches `Study_Guide.html`: the gate is
  token-exact, `COVERAGE OK ... missing=0`. A dropped point reads `missing`, a reworded one
  `mismatched`. (R13, R16 H5)
- **checked** The guide opens offline: 0 external references, 0 network requests.
- Never make the gate fuzzy, partial or threshold-based to get a guide through. When a field does
  not render, report it; never delete the point to make the count match. (R16 H5 ruling)
- Governance, evidence and tutor-contract text goes to the collapsed appendix, which is still
  coverage-checked; it is never dropped. (R13)
- Source-to-contract coverage is the model's job: every source paragraph that teaches something
  lands in a section. The gate proves contract-to-guide only.
- Use only what the sources say, for every field, not just for unreadable sources. Outside research
  happens only when the learner asks for it, and is labelled as such. (R15 G1 §1; CANON "AI knowledge")
- Make source-to-contract coverage measurable where you can: every heading and learning objective of
  the intake corpus is cited by some section's `source_refs`, and the share is reported. (R13 audit §5.2)
- Declare `coverage_requirements` (scope, prerequisites, a capability-to-section map, an independent
  assessment) that covers every official section and every supplied source. A missing capability stays
  `planned` or `partial`; a chapter is not complete because it has text. (CANON "Mandatory
  completeness contracts", §3)
- Transcribe before intake (`python aion.py course transcribe <slug> --pending`). Never claim full
  coverage while a media file is untranscribed; name it. List every skipped, corrupt, encrypted or
  extraction-error item in the intake manifest instead of continuing silently. (CANON §1; PLAY Stage 2)
- Keep earlier outputs out of synthesis (`output/`, generated files, caches, earlier guides). In a
  comparison, finish the new contract before reading the old pack's wording. (CANON §1; PLAY Stage 5)
- When the only source is an authored starter (`guide.md`), copy its summaries, worked examples, tasks
  and glossary definitions verbatim, add no outside fact, and prove it with a fidelity check
  (`must_be_verbatim_failures=0`). (R13 S1 §2.2, §2.4)
- An annotated reading view reproduces its complete source field: never rewrite a fact to fit a
  highlight, and keep every qualification. (CANON §4e)
- Language courses: the target is the declared curriculum mapped to CEFR can-do descriptors. Keep
  authoring until the level's vocabulary and grammar inventory is covered; a token sample fails.
  (CANON §4b; HOWTO "Language courses")
- A programme split into one file per CEFR level is gated per file, each against its own
  `levels/<name>.study_package.json`, plus the split proof: every learner leaf of the full contract
  lands byte-identical in a part (`split text_leaves=N covered=N missing=0`). (R13 B3 §3, C3 §2; R15 G3,
  G7 §4)
- Prove offline in a browser too: over `file://`, `console_errors=0`, `non_file_requests=0` and
  `broken_links=0`; every `href` starts with `#` except sibling level-file links, and the CSP stays
  `default-src 'none'`. (R13 B3 §1, S1 §4; R15 G3, G7 §5)
- The guide carries exactly one `<style>` and one `<script>`. Extra CSS lives in
  `tools/guide_html/extra/*.css` and is inlined after `guide.css`; never write one with `@import`, an
  external `url(` or `</style`, which the renderer skips with only a stderr warning. (R15 G3)
- A field leaves the coverage gate only through the reviewed `EXCLUDED_FIELDS` allowlist in
  `tools/guide_html/learner_view.py` (hashes, ids, pointers, version and layout tags), printed with its
  count. Never add a learner text field to it. (R13 audit §5.2, A3 §2)
- Never deliver shallow automatic extraction as a finished guide. When evidence, synthesis or
  validation is incomplete, stop and report it. (CANON "Mission")

Fix: rebuild (`python aion.py course factory <slug> --from-stage validate`); a point that stays
missing is a renderer gap to report.

## Structure

- **checked** Units and `N.M` sections equal `COURSE_PROJECT.md` (numbers, titles, order, course type).
- **checked** Every section has a summary and `source_refs`; PDF and PPTX refs carry pages or slides.
- **checked** Every intake source is in `meta.generated_from` or `meta.unresolved_sources` (with its
  reason). An unreadable source is never filled in from memory.
- **checked** No `course bootstrap` placeholder is left, and every `source_refs` entry names a source in
  the intake manifest (`assets/intake/manifest.json`); with no manifest, structure fails. (R15 G1 §1, §6)
- After bootstrap, correct `COURSE_PROJECT.md`'s defaults ("IU International University",
  "Assessment Type: exam"), which can be false, and set `meta.institution` for any non-IU course.
  (R13 S1 §2.1; CANON §4c)
- Check `COURSE_PROJECT.md` itself against the coursebook's contents, objectives and assessment
  instructions before authoring; record the edition and the source authority. Keep the coursebook's
  objectives, terminology, notation and stated limits. (CANON §2, "Source authority"; PLAY Stage 1)
- Rank sources: assessment task, rubric and current guidance; coursebook; slides; transcripts; personal
  notes; external readings, labelled external. Flag a contradiction instead of blending it. (CANON
  "Source authority")
- Give every lesson, worked example and question a stable `id`: progress, the tutor and edition
  migrations depend on it. (CANON §3; PLAY failure modes)
- Each unit opens with its learning objectives, a learning route and a concept map drawn from the
  sources, plus a copy-ready tutor prompt with five modes: from zero, one section, practice only,
  testing, Socratic. (CANON "Mission", §3)
- Do not start a section title with its `N.M`: the index numbers sections from the contract.
  (R15 G3, inferred)
- Keep visible words before lesson 1 under 400: contents, the full glossary, evidence status, roadmap
  and study routine fold or move to the index. (R13 audit §3.5, §5.4; A3 §3; B3 §4)
- An authored, unverified course says so first: `how_to_use` opens with the status, and
  `meta.source_policy` / `content_status` record it. (R13 S1 §2.2)
- A large language programme ships as one file per CEFR level plus an index. The Python master path
  and the German grammar companion are views (View switch) of the one guide, never separate guides.
  (R13 audit §5.1, §5.5, §5.7; B3 §5)
- Do not set `content_profile: unified-visual-v1` when the sources cannot fill its extra required
  section fields. (R13 S0 §3)
- Review a contract in this order: hierarchy; metadata and source policy; coverage and page or slide
  refs; teaching depth for the type; fit to the assessment; recall and practice answers; numeric,
  symbolic, code and data checks; open limitations. (PLAY Stage 4)

## Priorities

- **checked** Every unit has `exam_priority` (HIGH, MEDIUM or LOW), or every one of its sections has
  `priority`; each priority has a `priority_rationale`.
- The rationale cites source evidence: the practice exam question, the coursebook's own emphasis, a
  stated mark weight. "Important topic" is not a rationale.
- **checked** Section levels discriminate: not all the same once there are four or more.
- **checked** Use exactly `HIGH`, `MEDIUM` or `LOW`: `MED-HIGH`, `MED` and `FOUNDATIONAL` render but fail
  the gate. (R15 G1 §6, §9)
- Priority, rationale, key points and exam notes render together as the lesson's focus card, and
  the priority is a badge in the left index, so the learner sees what to study first. (R15 G3, R16 H5)

## Exam signals

- **checked** `assessment.overview`, `assessment.task_types` and `assessment.signals` are filled from
  the sources; add `where_marks_are` when the sources show it. A course with no exam says so in the
  overview and in `meta.assessment_type`.
- Put a section's examined forms in its `exam_notes`, with the source (`Practice_Exam.md Q2`).
- Write each worked-step `reason` as the method mark a marker rewards, not a restatement of the
  algebra. (CANONICAL-SYNTHESIS-INSTRUCTIONS item 7)
- Never invent weights, frequencies or "this always comes up" claims the sources do not make, nor
  likely questions, marks, citations, page numbers or assessment percentages. (CANON §2)
- Find the real assessment mode (exam, case study, assignment, presentation, project) and shape the
  guide to it, not to a default exam. (CANON §2; PLAY Stage 1)
- Every section carries its common errors and where marks are lost. (CANON §3)

## Key points

- **checked** Every section has at least two key points: short, one idea each, scannable in seconds.
- Delimit every formula in a key point with `$..$`; the focus card typesets it. (R16 H5)
- Do not repeat the summary sentence by sentence; a key point is what to remember an hour later.
- No glossary highlight inside the focus card: the highlight belongs where the term is taught.

## Glossary

- **checked** The glossary exists and every entry has a `term` and a `definition`.
- Include every term the sections rely on, defined from the sources; add `unit` when a term belongs
  to one unit. The guide highlights the first use of each term.
- Language courses: every noun carries its article; vocabulary rows carry term, meaning, part of
  speech, gender and an example.
- Check first-use highlights in the built guide, and pick term forms that do not catch common words:
  the noun "Map" highlighted the verb in "Map the input…". (R13 S1 §2.4)
- Language: show the learner-level form, never an archaic or rare one (an A1 card gave
  `das Land … die Lande`). (R13 audit §3.2)
- Language word cards show article, plural, word class, meaning and one example. The article is always
  printed (colour is only a second cue); the full grammar entry folds under "Full entry".
  (R13 B3 §5, §7; audit §5.5)
- German with `lexical_policy: require-complete`: nouns carry article, gender, plural and sense scope;
  verbs carry present and past, Partizip II, auxiliary, class, separability, reflexivity and
  construction; adjectives carry comparison forms or a justified restriction. Never infer morphology
  from spelling or read an unknown flag as false; keep unknowns visible. (CANON "Mandatory
  completeness contracts", "German lexical output")
- Use the same lexical fields in the glossary, lesson vocabulary and level tables; never a two-column
  translation-only view. (CANON "German lexical output")
- Multi-level families: each level teaches only its new words (`--seen`); each word declares its first
  level and exact ID; inflected forms link to their infinitive; later reuse is labelled review.
  `python aion.py course vocab-ledger <slugs>` must report `ok: true` with zero duplicates. (CANON §4b;
  HOWTO "Multi-level families")
- A transcription from a primary dictionary is not an independent review of the senses. Dictionary
  provenance (`Dictionary transcription · rev. …`, wiktionary links) goes to the folded sources note,
  never the reading flow. (CANON "Mandatory completeness contracts"; R13 audit §3.2; B3 §1)

## Diagrams

- **checked** Every unit has at least one authored diagram that draws as inline SVG, on the unit
  (`units[i].visuals`) or on one of its sections.
- **checked** Use a drawable kind from `tools/guide_html/svg` (`KINDS`); never `image_asset`, which is
  not drawn offline.
- Each visual has `id, kind, title, purpose, caption, alt_text`, plus the kind's data (`series` and
  axis labels for `plot`, `nodes` for `flow` and `contrast`). The purpose says which question the
  picture answers.
- No filler: an auto-derived diagram that restates the text is worse than none. Sections without
  their own diagram are listed honestly. (R13 decision 4)
- That list is `visuals_missing` in `coverage.json` and in the build line: a to-do list for real
  diagrams. (R13 A3 §5, S1 §1)
- Pick the kind from the content: `flow` or `concept_map` for relationships, `mind_map` for labelled
  concept structure, `image_comparison` for visible effects, `plot` for numbers. `timeline` is for
  order only (drawn evenly,
  labelled "order, not a time scale"); use `plot` when dates or durations matter. (CANON §4d; R13 A4)
- Never draw a causal link from a map that only shows hierarchy. (CANON §4d)
- `alt_text` is one plain learner sentence a tutor can use on its own. The guide shows it as "What it
  shows", so never add a "Read the visual:" paragraph that repeats it. A diagram never replaces the
  explanation. (R13 audit §1, §3.3; B3 §5; CANON §4d)
- Give a visual an interpretation `question` with its `answer` (`answer_explanation`,
  `answer_example`). (CANON §4d; R16 H5b)
- A `plot` uses a finite set of explicit samples, labels each axis with its unit, and marks synthetic
  data as synthetic. (CANON §4d)
- Every inline `<svg>` has `role="img"` and `aria-labelledby` its `<title>` and `<desc>`; ink uses
  `currentColor` and theme variables. Never cut a label: the canvas grows. Inspect one screenshot per
  kind in both themes, because text widths are estimated. (R13 A4; audit §5.3)

## Method cards

- **checked** Every formula, procedure and grammar rule has a card in `input/<slug>/method_cards.json`
  (schema `method-cards/1`, label `authored-R15`, `applies_to` = `meta.course_code`), and no card
  covers a contract item that does not exist.
- Card fields: `when` (when to use it), `steps` (numbered), `checks` (before you box the answer),
  `pitfalls` (common mistakes), `example` (a contract worked example by title, or an authored one),
  `sheet` (the exam-sheet layout, line by line). The tutor reads them in that order.
- `card.section` is the section NUMBER; a Python check's `section` is the section TITLE.
- Card text is authored; it needs the learner's subject review before it is trusted.
- One card per lesson covers all its formulas, its procedure and (language) its paradigm rule;
  lessons with identical procedures may share one. (R15 G2 §6)
- `covers` keys use the lesson title (`<title>#formula:<name>`, `<title>#procedure`, `<title>#rule`),
  so renaming a lesson or a formula makes them stale: update the overlay in the same change. (R15 G2 §6)
- One overlay may serve several contracts through `applies_to` (one German overlay for five
  contracts); stale covers are reported only against its home contract, so check there. (R15 G2 §6)
- Mark a wrong form as `*form*`; it renders struck through. (R15 G2 §6)
- Keep `method_cards.json` in `input/<slug>/`, never in `sources/`, where it becomes an unsupported
  source and fails the validator. (R15 G1 §9)
- `sheet` defines every symbol with its unit or domain and ends with the final units and one line that
  interprets the result. (CANON §4)

## Gate 7: Pedagogy & Beginner-First Guardrails

Check the final Unit 0 inputs. An inline `study_package.json` carries `unit0.topics`. A standalone
`setup/unit0-*.json` file carries `topics` at the top level. Run the matching command from
`learning-hub/learning-protocol/` and run both if the course ships both carriers.

```bash
python tools/course_factory/pedagogy_gate.py input/<slug>/study_package.json
python tools/course_factory/pedagogy_gate.py ../setup/unit0-<course>-foundations.json
```

Fix every `FIX` finding and record `PEDAGOGY OK` for the inputs being released. An unavailable
check or missing required input leaves Gate 7 pending.

- **Beginner hooks.** Set `stage` to `true_zero` on L0 topics. Each `plain_english_hook` (or `summary`
  when used as the hook) introduces one idea through a familiar situation that needs no subject
  knowledge. Names such as `Field Axioms`, `Taylor series`, `bytecode`,
  `CPython VM`, `three-valued logic`, and `schwa` are forbidden in `true_zero` hooks. Apply the same
  rule to other jargon that assumes a later lesson. Introduce formal terms, symbols, and syntax in
  the layer where their prerequisites are taught, with a plain-language definition before first use.
- **Strict topological order.** Give each Unit 0 topic a stable, unique ID and explicit
  `prereq_ids`. Use an empty list when there is no prerequisite. Each listed ID must resolve to a
  topic earlier in the same `topics` array and in the learner-facing sequence.
  Reject missing IDs, self-links, forward references, cycles, and dependencies on later layers.
  Confirm the displayed order as well as the authored order. Where the official syllabus assumes an
  idea it teaches later, prepare the missing prerequisite in Unit 0 and preserve the syllabus order.
- **Three example tiers.** For each Unit 0 topic, use `tiered_examples` to author an `everyday` example from
  familiar life, an `academic` example that practices the same idea in course notation or classroom
  terms, and a `domain` example that transfers it to the subject's actual work. Present them in that
  order and explain the reasoning in each. Allow zero copy-paste boilerplate across tiers or lessons.
  Review for near-duplicates that merely swap names, numbers, or objects. Keep factual premises
  grounded and identify invented practice scenarios as illustrative.
- **Visual intuition.** Give each Unit 0 topic a drawable `visual_spec` or `diagrams`
  entry that shows the relationship, comparison, or change the learner needs to understand. Specify
  the elements and labels, how they relate or change, and what the learner should notice. Include a
  plain-language text equivalent. For diagrams appearing in the study guide, also meet the render
  requirements in [Diagrams](#diagrams).

| Layer | Scope |
|---|---|
| **L0 Absolute Zero** | Unit 0 starts with prerequisite-free actions, familiar concrete examples, and `true_zero` hooks. |
| **L1 Foundations** | Unit 0 builds basic vocabulary, symbols, rules, and skills in prerequisite order. |
| **L2 Prerequisite Bridge** | Unit 0 combines established basics into tasks that prepare the learner for named L3 outcomes. |
| **L3 Official Units** | The official syllabus starts after Unit 0, with source unit titles, section numbering, and order preserved. |

Review the published order and layer labels alongside the lint result. Check that each layer stays
within its scope and that the examples use distinct wording and reasoning within each topic. For a
self-study curriculum, use the declared syllabus as L3. If the guide's `units` list includes Unit 0,
list its section numbers and titles under `## Required structure` in `COURSE_PROJECT.md`, and verify
that its teaching content and order match the checked Unit 0 topics.

## Validation

- **checked** `tools/validate_study_package.py` (via `validation.validate_contract`) reports VALID.
  matplotlib is imported only to draw, so the row runs in full without it. If a library the
  checks import (numpy) is missing, the row is NOT CHECKED (exit 4), never a pass; run the
  scorecard with the locked toolchain's python for a full run.
- Procedural sections carry the full kit the validator requires: `recognition`, `method_selection`,
  `considerations`, `exam_notes`, a `procedure` of `{step, action, write}` and the 1 easy + 2 medium
  + 3 hard worked-example ladder with `knowns`, `verification`, `exam_plan`, `exam_tip`, and
  `hidden_cues` on hard ones.
- With `meta.answer_support_required: true`, every question, practice problem, formula and self-test
  item has an `answer_explanation` (why) and an `answer_example` (a concrete case), each different
  from the answer. Every question has its answer; never leave one empty.
- Open tasks the sources do not answer go in one `practice_tasks` Markdown list per lesson, never in
  `recall_questions`, `practice_problems`, `worked_examples` or `unit_self_test`, which demand answers.
  (R13 S1 §2.2, S0 §3)
- Never author a task identical to another field: the renderer collapses it to "↗ same as in 1.1",
  which passes coverage and reads badly. (R13 S1 §2.3)
- A hard worked example opens with Step 0 (words to variables, inputs and constraints) and varies more
  than the numbers: hidden wording, method choice, case conditions, sign traps, reverse reasoning,
  mixed methods. (CANON §4)
- Include a cumulative assessment, a revision section and source reconciliation. Every internal
  reference resolves inside the file: glossary lookups, questions, hints, solutions, visuals, revision
  cues. (CANON "Mission", §5)
- Set `meta.grounding_required: true` and keep a `grounding` ledger. Missing evidence becomes a review
  task, never a guessed citation. Test the claim-support gate, negative cases included, before calling
  an output reviewed. Never claim zero hallucinations: a URL, a hash or a clean render is not evidence
  that a source supports a claim. (CANON "AI knowledge")
- Label every synthetic example or value (`Hypothetical example:`, `Hypothetical setup:`) and mark
  supplemental practice as authored; keep researched corrections and inferred curriculum decisions
  apart from source statements. (CANON §4d, §4e; R16 H5b)
- Write contract, evidence and snapshot files as UTF-8 with LF: a CRLF write changes the recorded
  sha256 and fails claim evidence. (R13 D1 §2, S1 §6)
- A run with a stubbed check is labelled partial and the stubbed checks NOT CHECKED; report starter
  warnings as they are. (R13 S1 §2.4)

## Math

- **checked** Delimit math at the source: every symbol, formula and quantity in prose goes inside
  `$..$` in `study_package.json`. The scorecard reads the fields the guide reads for math
  (`render.plain_math_field`) with the shared detector `tools/guide_html/mathdetect.py`, and every
  plain-text hit is a FIX. (R16 H5, H5b)
- Formula `expression` fields and `format: "math"` steps are math by type: write valid LaTeX there,
  without `$`.
- Never fix raw math with a one-off rule in `render.py` or by loosening the coverage gate: fix the
  contract, then re-stamp its ledgers (`grounding.content_sha256`). (R16 H5 ruling)
- No visible pseudo-LaTeX (`x^2`, `a_n`, `Delta`) in prose. Use `\mid` for a conditional bar,
  `\dfrac` when an inline fraction must be readable.
- Language courses never wrap words in `$..$`; plain-text math is not read there, nor in courses
  with execution labs, where code-like prose stays as written.
- Delimit the whole formula once: never each command (`z=$\frac${x-$\mu$}{$\sigma$}`), never a fragment
  (`20 × 30 = 600` once rendered as `30 = 600`). Sentence punctuation stays outside `$..$`.
  (R13 A4; R16 H5b)
- In prose these are plain math and must be delimited: spelled-out Greek (`theta`, `sigma`, `Omega`),
  ASCII operators (`!=`, `>=`, `<=`, and `*` for a product, which otherwise reads as Markdown
  emphasis), `lim_(n->infinity)`, `sum_(k=1)^n`, `sqrt x`, primes (`f'`), `C(n,k)`.
  (R16 H5b math_analysis, statistics; R13 A3 §5)
- Never wrap prose that only looks like math: process arrows (`IaaS -> PaaS`), reference tags
  (`(Q11)`), years, slash compounds (`CI/CD`), placeholders, CLI flags, file names, list labels
  (`(a)`). (R16 H5b cloud_computing)
- Escape a currency dollar inside math as `\$` (`$E[X]=\$0.50>0$`); a price in prose stays `pay $4`.
  (R13 A4)
- A formula's `symbols` and `domain` are math too (MathML in the symbol legend): write LaTeX. One
  notation per symbol across the guide: `Ω` everywhere, never `Omega` in one place. (R13 B3 §5;
  audit §3.9)
- Code never goes through the equation renderer: programming steps are `format: code` (or a lab's
  `code`) with exact indentation, prose steps `format: text`, LaTeX steps `format: math`, and
  `answer_example` is prose. Tag Python with its language and keep it byte for byte. (CANON §4, §4e)
- No raw source syntax in rendered text: no fence markers, `|---|` table rules or raw JSON.
  (R15 G4 §4, inferred from the tutor surface)

## Readability

- **checked** No thin section: the validator's teaching-depth floor (at least 240 characters of
  summary, explanation, intuition and why it matters) and, for language courses, structured content
  in every section.
- Teach before you list: intuition (the picture), why it matters (where it is used), explanation
  (the mechanism), then the method. Break an explanation into short paragraphs.
- One self-contained offline file, light and dark, printable; every answer one click from its
  question; no QA or provenance text, raw ids or machine status strings shown to the learner. (R13)
- Highlight sparingly: glossary first uses and the focus card. Never a highlight inside a formula.
- Wide layouts and the left index (collapsible units, priority badges, done counts) are the guide's;
  the contract keeps titles short so the index reads well. (R15 G3)
- Measured targets: repeated words under 5 %, 0 QA-leak lines in the reading flow, under 400 visible
  words before lesson 1. (R13 audit §5.4; A3 §3; C3 §7)
- A substantive section has the full teaching anatomy: intuition, why it matters (the use and its
  limit), connections, misconceptions, recognition, method selection, considerations, key points,
  whichever of definitions, comparisons, formulas and procedure fit, common errors, independent
  practice, retrieval checks and a purposeful visual. Compress and teach; never paste source text.
  (CANON "Mission", §3)
- No templated filler repeated across sections ("Connections: Use this section in the next
  project…", "When to use this reasoning: Use these ideas when a task depends on <title>…", the same
  "Lose-marks alerts" in consecutive sections), and no mad-lib recall question built from the title
  ("What is the central mental model for …"). (R13 audit §3.1)
- Never mention retired companions ("Revision Companion", "Assessment Companion") or a separate
  "interactive HTML edition": the HTML guide is the one file. No duplicate entries in a sources line.
  (R13 audit §3.7, §3.8, §3.12; A3 §5)
- Lesson order: focus box, explanation, diagram, worked example (steps revealed one at a time), Watch
  out / How to avoid it, Try it (Hint and Answer folded directly under each question, with the why and
  a common mistake), recall, done tick. (R13 audit §5.5)
- One callout colour per meaning (key idea, caution, exam, example) with a legend shown once. The guide
  opens Wide (60rem) and offers Comfortable (72ch) / Wide / Full, remembered as `lh-width`.
  (R13 audit §3.10, §5.5; R15 G3)
- Contrast is at least 4.5:1 for every text and background pair in both themes, badges included;
  keyboard focus shows a solid `:focus-visible` outline of at least 2px; reduced motion stops
  pseudo-element transitions; print hides the index, bar and width switch. (R15 G3)
- The label language is a reader setting (Labels: English / Beschriftung: Deutsch), not
  `meta.language`. Every chrome label goes through `T()` with an entry in
  `tools/guide_html/kinds/chrome_de.py`. Mark German examples `lang="de"`; `<html lang>` stays a
  BCP 47 tag. (R13 audit §3.9, §5.5; B3 §5; R15 G3, G7 §3a)
- The left index carries no `data-atom`, `data-ref` or `data-pattern`; its badges equal the contract
  priorities, and an empty priority gets no badge. (R15 G3)
- No machine or temporary path in learner text; technical assets stay under `output/<slug>/assets/`.
  (CANON "Repository and path rules", §5)
- Long learning-route descriptions are flowing paragraphs, never squeezed into a table cell. (CANON
  "Mission")
- Annotated reading: short idea titles, emphasis on exact substrings, labelled side notes. Modelled
  reasoning and changed-context work go in `learning_studios`, with answers in the internal key.
  (CANON §4e)
- Page count, highlight count, done ticks and self-report counters are never evidence of learning or
  mastery. (CANON §4e, "German lexical output")
- Keep what works: stable question IDs, Step / What you do / What you write tables, unit routes,
  knowledge gates, progress ticks, and a visible line between source claims and supplements.
  (R13 audit §3)

## Python checks

- **checked** Every worked example whose answer has a number has a build-time Python check
  `{id, section, example, code, claims}` in `method_cards.json`; the scorecard runs every check again
  and each claim's text must appear in the example's answer or steps.
- Record a check's output with `python -B -m tools.method_cards build <slug> --write`; editing the
  code without a rebuild makes the check stale, and a stale check is a FIX.
- Use Python for arithmetic and numerical examples, SymPy for algebra; record the tool in
  `verified_with` or `verification`. Never call an unchecked calculation verified.
- Checks run offline in a child process with a timeout; `open`, `subprocess`, `socket` and `eval`
  are refused.
- Python demos for programming courses are `execution_labs` (predict, run, expected output); they run
  at build and must match exactly.
- A check imports only math, cmath, fractions, decimal, statistics, itertools, functools, operator,
  collections, random, sympy and numpy; `exec`, `compile`, `__import__`, `input`, `getattr` and dunder
  attributes are refused too (`tools/method_cards/verify.py`). (R15 G2 §5)
- Labs run with process, network and file-delete modules blocked, and stdout is compared byte for byte
  with `expected_stdout`; a lab may use `if __name__ == "__main__"`. A lab reads Read, Predict, Run,
  Compare (expected output folded), Change one thing. (R15 G2 §5, §6; R13 B3 §5)
- A failing claim stops the build and no guide is written. Lesson and study-mode renders only show the
  recorded output; they never execute code. (R15 G7 §4, G2 §5)
- When another SymPy or Python version prints differently ("output changed since the last recorded
  build"), run `build <slug> --write`, review the overlay diff, then `check`. Keep sympy pinned
  (1.14.0). (R15 G2 §8)
- Python also covers probability, sequences and test cases; SymPy covers simplification, derivatives,
  integrals, limits and solving. (CANON §4)
- Complete programs go in `implementation_labs` with imports, inputs, code, checksums, run
  instructions, tests and limits; label snippets as fragments. (CANON "Mandatory completeness
  contracts")

## Renderer sync

- **checked** The portable study-pack renderer (`skills/study-pack/runtime`) equals the canonical one:
  `tools/sync_portable_visuals.py --check` reports `changed=[] removed=[]`. After any renderer change
  run `--apply`, never edit the runtime copy by hand.
- Synced means the whole `tools/guide_html/` tree (`kinds/*.py` with `chrome_de.py`, `extra/*.css`),
  `guide_coverage.py`, `course_intake.py` and `shared-renderer-manifest.json`, compared byte for byte,
  UTF-8 LF, stale portable files removed. The portable runtime renders without method cards by
  design. (R13 C3 §5; R15 G7 §2)
- After any renderer change, re-render every contract with
  `python -B tools/rebuild_unified_guides.py --format html --all`, which gates every course and level
  file. (R13 C3 §2)
- The six golden fixtures freeze the output: an intended change needs `GOLDEN_UPDATE=1` and a reviewed
  snapshot diff, and a fixture page stays under 700,000 bytes. (R13 B3 §1, §2, §7)

## Course-type views

- Conceptual: comparison tables put the decision axis in the row headers; misconceptions read as
  argument maps (Tempting claim, Better reasoning). Do not author a pair that repeats an earlier one;
  it collapses to a link. (R13 B3 §5)
- Procedural: formula cards carry the display formula, Meaning, a symbol legend and a "Check yourself"
  fold; every Watch out pairs with How to avoid it. (R13 B3 §5)

## Publish and delivery

- Require a recorded `pedagogy_gate.py` pass alongside `QUALITY OK` for the exact course inputs
  being published. Rerun both checks after a change to those inputs.
- Publish only a gated build: `--publish` refuses unless `assets/coverage.json` is ok, and a
  `not-available` gate blocks it like a fail. On the Mac pass
  `--data-root ~/.kiro/crew/apps/learning-hub/data`. (R13 S0 §4, C3 §3; R15 G1 §9)
- A course without a published guide shows `not-available`, never a 404. (R13 C1, C3 §3)
- Rendering is not inspection: look at the built guide, fix, rebuild, look again, and after layout
  work re-check the content against the coursebook and the assessment. (PLAY Stage 6; CANON §6)
- At delivery report the source count, extraction and transcription status, the validation result,
  the files produced, the QA result and every remaining limit; never hide an unread source. (CANON
  "Acceptance gates")
- A new edition: back up, diff the sources and the contract, keep stable IDs, migrate progress only
  after review, revalidate the changed topics. (PLAY Stage 9)
- Never hard-code a home directory, drive letter or mount path in scripts or generated configuration.
  (CANON "Repository and path rules")

## Where older sources disagree

The older Learning Protocol docs differ from this rulebook in four places, and this rulebook wins:
figures as image files or embedded PNGs (the guide draws inline SVG only); the glossary placed after
the cover and a fixed "house design" palette (the guide folds the glossary into the index and uses
its own light and dark theme); `meta.language` setting the label language (labels follow the reader
setting); answers in a separate part or workbook (the answer folds under its question). Their DOCX
steps describe an older export that is not maintained. (CANON §4c, §4d, "Mission"; HOWTO; PLAY)

## Sources cited

- R13 audit: `~/.kiro/crew/workspace/reviews/agents-estate/consolidation/r13-lh-audit/pipelines.md`
- R13 A3, A4, B3, C1, C3, D1, S0, S1: `.../consolidation/r13-lh-build/<tag>-evidence.md`
  (S0 is `S0-sources.md`)
- R15 G1, G2, G3, G4, G7: `~/.kiro/crew/scratch/r15/<tag>-evidence.md`
- R16 H5b: `~/.kiro/crew/scratch/r16/H5b/conversions.md` and its `logs/conversions-v*.md`
- CANON: `learning-protocol/docs/course-factory/coursepack/CANONICAL-SYNTHESIS-INSTRUCTIONS.md`
- PLAY: `learning-protocol/docs/course-factory/operating-playbook.md`
- HOWTO: `learning-protocol/docs/course-factory/coursepack/HOW-TO.md`
- Bare round tags (R13, R13 decision 4, R16 H5, R16 H5 ruling) are the round rulings this rulebook
  already carried before these sources were folded in.

