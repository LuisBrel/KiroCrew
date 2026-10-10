# How To — University Study-Pack Harness

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

A practical guide to generating study packs with this repository. It covers the fast path
(one command in an AI session), the manual pipeline, adding a new course, language courses,
and the tools that keep everything consistent.

> **Interpreter note:** use `py` (or `python`). On some machines `python3` is a broken shim.
> On Windows, prefix commands with `PYTHONUTF8=1` so German/accented output and math glyphs
> don't crash the console. All commands are run from the repository root (the folder with
> `cli.py`). Quote paths that contain spaces.

---

## What the harness produces

From ONE validated content contract (`study_package.json`) the default builder emits ONE
learner-facing document per course/program:

1. **`Study_Guide.docx`** — a comprehensive glossary-first course containing the real
   unit/section hierarchy, unit AI-tutor instructions and objectives, substantive teaching,
   terracotta/orange Learning Protocol styling, purposeful diagrams/graphs/mind maps,
   formulas and procedures, full worked/model examples beside their lessons, independent
   practice with internal hint/answer links, cumulative assessment, revision, source
   reconciliation, and AI/voice tutor grounding.

Technical assets stay under `output/<slug>/assets/`: contract copies, visual JSON/SVG/PNG,
answer/tutor indexes, source manifests, verification logs, render evidence and prior builds.
Explicit legacy companion exports exist only for compatibility; they are not normal delivery.

`meta.course_type` remains the content router: **conceptual | procedural | hybrid | language**.
`meta.language` localizes the document chrome (en/de/es built in; English fallback).

---

## The fast path (recommended, in an AI session)

Just ask the agent:

> **"Generate a study pack for `<course>`"** — or run the slash command **`/goal <course_slug>`**

`/goal` reads `agents.md` (the canonical workflow) and drives the whole pipeline, delegating
each phase to a dedicated sub-agent. You don't run the tools by hand. Modes:

- `/goal <slug>` — full build (intake → … → audit).
- `/goal <slug> audit-only` — stop after evidence-backed findings, no build.

### The 7 phases `/goal` runs

| # | Phase | Sub-agent | What it does |
|---|-------|-----------|--------------|
| 1 | Intake | `course-intake` | Transcribe media, read every source → `manifest.json` + `corpus.md` |
| 2 | Structure & assessment | `structure-authority` | Verify `COURSE_PROJECT.md` vs coursebook; set `Course Type`; find the real assessment mode |
| 3 | Synthesis | `conceptual-synthesis` / `procedural-synthesis` / `language-synthesis` | Author `study_package.json` |
| 4 | Verification | `calc-verification` (STEM) / `source-grounding-verify` (non-STEM) | SymPy/Python checks, or trace every claim to a source |
| 5 | Validate & build | `validate-build` | validate the contract, then build the single comprehensive Study Guide |
| 6 | Render QA | `render-qa` | Render every page to PNG and inspect (or `--scan-only`) |
| 7 | Audit | `comparison-audit` | Check against the gold-standard rubric |

Do not advance a phase until its gate passes.

---

## The manual pipeline (what runs under the hood)

```bash
python aion.py course list                                   # show available courses
python aion.py course transcribe <slug> --pending            # check media transcription status
python aion.py course intake <slug>                          # inventory + extract every source
# --- a frontier model authors input/<slug>/study_package.json here ---
python aion.py course validate <slug> --content input/<slug>/study_package.json
python aion.py course build    <slug>                         # one comprehensive Study_Guide.docx
python aion.py course render   <slug>                          # DOCX -> PDF -> per-page PNG for visual QA
python aion.py course render   <slug> --scan-only              # no-renderer OOXML QA (pseudo-LaTeX/path leaks)
python aion.py course roadmap  <slug>                           # optional CLU-RAG roadmap bundle
```

The learner file lands at `output/<slug>/Study_Guide.docx`. `generation_report.md`,
contract/validation copies, intake/source manifests, visual assets and render evidence live
under `output/<slug>/assets/`.

### Rendering

`render` uses **LibreOffice + Poppler** if installed, and otherwise falls back to
**Microsoft Word (COM) + PyMuPDF** on Windows — so visual QA works even without LibreOffice.
If neither is available, run `--scan-only` for the structural check and note that visual
inspection is still pending.

---

## Adding a brand-new course

**Point-and-go (recommended):** drop the sources in `input/<slug>/` and just tell the agent
what the course is — e.g. *"generate a study pack for `<slug>`, it's German A1"* (or
statistics, Python, business ethics, ...). The pipeline does the rest:

- `/goal <slug>` first runs `python aion.py course bootstrap <slug> --name "<what you said>"`, which
  **infers the `Course Type`** from the subject (math/python → procedural, AI/cloud →
  hybrid, German/Spanish A1 → language, ethics/history → conceptual) and writes a typed
  `COURSE_PROJECT.md`. `structure-authority` then verifies/corrects it against the sources.
- You can also run bootstrap yourself: `python aion.py course bootstrap <slug> --name "Spanish A1"
  --language es` (or `--type procedural` to override the guess).

**Manual (full control):**
1. Create `input/<course_slug>/` and add the official sources.
2. Copy `tools/prompts/course_project_config_template.md` to
   `input/<course_slug>/COURSE_PROJECT.md` and fill the `## Required structure` (lines like
   `- 1.1 Section title`) and `Course Type` (conceptual | procedural | hybrid | language).
3. `python aion.py course intake <slug>`, then `/goal <slug>` (or author `study_package.json` and run
   validate → build → render).

The validator errors loudly if `COURSE_PROJECT.md` is missing or its `Course Type`
disagrees with `meta.course_type`, and it checks section coverage, source provenance,
answered questions, figures-exist, and (for STEM) calculation verification.

---

## Regenerating an existing course

The 9 courses already have contracts, so rebuilding is instant — no re-authoring:

```bash
python aion.py course build  <slug> --content input/<slug>/study_package.json
python aion.py course render <slug>
```

Existing courses: `artificial_intelligence`, `cloud_computing`,
`math_analysis`, `statistics`, and the German family `german_a1`, `german_a2`, `german_b1`,
`german_b2`.

---

## Language courses (e.g. German A1→B2)

Set `Course Type: language` and `meta.language` to the TARGET language (`de`, `es`, ...) so
the chrome renders in it. The completeness target is the public CEFR spec for the level
(can-do descriptors, grammar inventory, active-vocabulary count); ground it with any
supplied materials and loop until the level's inventory is covered — a token sample is not
acceptable. Sections carry `cando`, `vocabulary[]` (`term, meaning, pos, gender, example` —
every noun needs its article), `paradigms[]`, `dialogues[]`, `pronunciation`,
`practice_problems[]`, and `recall_questions[]`.

### Multi-level families with NO repeated words

Author level by level, keeping vocabulary net-new at each level:

```bash
# 1. author each level's units (per-unit language-synthesis agents), then assemble with the
#    accumulated word list of all LOWER levels so repeats are dropped deterministically:
py tools/assemble_language_pack.py german_a2 \
    --units <units.json> --course-name "German A2" --course-code GER-A2 \
    --reference CEFR_A2_German_Reference.md \
    --seen output/german_a2/assets/seen_a1.json

# 2. prove the whole family: every level meets its CEFR net-new target, zero repeats
python aion.py course vocab-ledger german_a1 german_a2 german_b1 german_b2
#   -> "ok": true, per-level net_new/target/meets, within- and cross-level duplicate counts
#   add --seen-out <file> to export the accumulated term list for the next level
```

The shipped German A1→B2 family totals ~3,551 unique words with zero cross-level repeats.

---

## The CLI commands

| Command | Purpose |
|---------|---------|
| `list` | List available courses |
| `bootstrap <slug> --name "..."` | Create a starter COURSE_PROJECT.md; infers course_type from the subject |
| `transcribe <slug> [--pending]` | Transcribe media / show status (Whisper CLI or `--command-template`) |
| `intake <slug>` | Inventory + extract all sources → manifest + corpus |
| `validate <slug> --content <json>` | Validate the contract against schema + content gates |
| `build <slug>` | Generate the one comprehensive Study Guide; explicit doc types are legacy compatibility only |
| `render <slug> [--scan-only] [--dpi N]` | Render pages to PNG for QA, or structural scan |
| `roadmap <slug>` | Optional CLU-RAG roadmap bundle |
| `vocab-ledger <slug...>` | Cross-level vocabulary audit for a CEFR family |

Use `python aion.py course list` for the canonical course listing. The legacy
`python cli.py` interactive menu remains available through the compatibility shim.

---

## Key tools (in `tools/`)

- `course_intake.py`, `transcribe_media.py` — inventory & transcription.
- `validate_study_package.py` — schema + content-gate validation.
- `build_docs.py` + `unified_study_guide.py` — the comprehensive Study Guide renderer (figures, visuals, i18n via `BuildContext`).
- `render_docs.py` — LibreOffice/Poppler or Word-COM+PyMuPDF rendering, plus the scan.
- `gen_utils.py` — shared DOCX components; `labels.py` — localizable UI labels.
- `math_omml.py` — LaTeX → native Word equations (OMML).
- `vocab_ledger.py`, `assemble_language_pack.py` — CEFR multi-level vocabulary tooling.
- `tools/schemas/study_package.schema.json`, `tools/study_package_template.json` — the contract shape.

Run the regression suite with:

```bash
py -m unittest -v tests.test_toolkit tests.test_expansion
```

---

## Quick reference

- **Canonical workflow spec:** `agents.md` (model-neutral) and `.claude/commands/goal.md`.
- **Contract shape:** `tools/schemas/study_package.schema.json` + `study_package_template.json`.
- **Course config:** `input/<slug>/COURSE_PROJECT.md` (structure + `Course Type`).
- **Do not** hard-code machine-specific paths; everything resolves from the repo root (or
  the optional `UNIVERSITY_ROOT` override).
