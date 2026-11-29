# Add a course

Run `aion course factory <slug>` to read the sources and generate the authoring brief. After
the model writes the course contract, run the factory again to build the offline study guide.
Every new or updated course must pass both `aion.py course quality` and the standalone
**Gate 7: Pedagogy & Beginner-First Guardrails** (`pedagogy_gate.py`) before publication or deployment.

Built in R15 (G1). Paths below are relative to `learning-hub/learning-protocol/` unless they
start with `learning-hub/`. Run it from a source checkout (`learning-hub/learning-protocol`
inside your kirocrew_apps checkout): `input/` is not installed with the app.

## The flow

| Step | Who | Command or action | Writes |
|---|---|---|---|
| 1 | you | `python aion.py course bootstrap <slug> --name "<title>" --type <type>` | `input/<slug>/COURSE_PROJECT.md` |
| 2 | you | edit `COURSE_PROJECT.md`: the official units and `N.M` sections under `## Required structure` | |
| 3 | you | copy the sources into `input/<slug>/sources/` | |
| 4 | factory | `python aion.py course factory <slug>` (stops with exit 3) | `output/<slug>/assets/intake/`, `.../factory/model-brief.md` |
| 5 | model | write `input/<slug>/study_package.json` and `input/<slug>/method_cards.json` from the brief and apply the Unit 0 contract to the course | the contract |
| 6 | factory | `python aion.py course factory <slug> --from-stage validate` | `output/<slug>/Study_Guide.html`, `.../factory/gates.json` |
| 7 | you | run `python aion.py course quality <slug>` and the standalone `pedagogy_gate.py` against the final course inputs | |
| 8 | factory | after both checks pass, add `--publish --data-root ~/.kiro/crew/apps/learning-hub/data` to step 6 | `<data>/guides/<course id>/` |

Use `--from-stage <stage>` to resume at `intake`, `brief`, `validate`, `build`, or `gates`.
Use `--to-stage <stage>` to stop at a specific stage. `python aion.py course gates <slug>`
reruns the factory gates on the last build. The `course quality` scorecard adds the rubric and
prints `FIX` lines for findings. Run Gate 7 on `study_package.json` if it has an inline `unit0.topics`
block, and on the matching file in `learning-hub/setup/unit0-*.json` if Unit 0 ships separately.
An inline block also adds a pedagogy row to the factory scorecard. Publish after you record
both `QUALITY OK` and `PEDAGOGY OK` for the final inputs. If the script or a required input is
unavailable, Gate 7 is pending. See the [quality rulebook](../skills/course-factory/references/quality-rulebook.md).

```bash
cd learning-hub/learning-protocol            # from the root of your kirocrew_apps checkout
python aion.py course bootstrap herbal_botany --name "Herbal Botany" --type conceptual \
    --institution "none (self-study)" --assessment-type "no formal assessment"
#   edit input/herbal_botany/COURSE_PROJECT.md (Required structure), then copy the sources:
mkdir -p input/herbal_botany/sources && cp /path/to/botany-sources/* input/herbal_botany/sources/
python aion.py course factory herbal_botany                     # exit 3: waiting for the model
# Run the model step using the generated brief and the Gate 7 authoring rules below.
python aion.py course factory herbal_botany --from-stage validate
python aion.py course quality herbal_botany
# This example uses an inline unit0.topics block.
python tools/course_factory/pedagogy_gate.py input/herbal_botany/study_package.json
# For a separate Unit 0 file, run the checker with that file's path under ../setup/.
# Publish after both checks pass.
python aion.py course factory herbal_botany --from-stage validate \
    --publish --data-root ~/.kiro/crew/apps/learning-hub/data
```

Exit codes: `0` done, `1` a stage or gate failed (the line says which and why), `2` usage,
`3` waiting for the model step, `4` every gate that ran passed but one is not available on
this machine. State after every stage: `output/<slug>/assets/factory/status.json`.
`UNIVERSITY_ROOT=<dir>` moves `input/` and `output/` to another folder.

## Sources it reads

| Format | Reader | Needs |
|---|---|---|
| `.pdf` | PyMuPDF, else pypdf | either library; pages without text are flagged `partial_extraction` |
| `.docx` | python-docx (paragraphs, tables, headers, footers) | python-docx |
| `.pptx` | python-pptx (slides, grouped shapes, tables, speaker notes) | python-pptx |
| `.md`, `.txt` | read as UTF-8 | nothing |
| `.html`, `.htm` | Python's own `html.parser`: visible text, headings, lists, table rows; no script, style, SVG or comments | nothing |
| `.zip` | expanded, then each member as above | nothing |
| media (`.mp4 .mov .m4v .mkv .mp3 .m4a .wav`) | its `<file>.transcript.txt` sidecar, or `aion course transcribe` | a transcript |

A missing library never stops intake and is never installed. The source is listed as
`missing_dependency` with one line, for example
`Missing library: python-pptx (needed for .pptx; 1 source(s) not read). Nothing was installed.`,
and the brief tells the model to list it in `meta.unresolved_sources`. Other file types are
inventoried as `skipped_unsupported`. `study_package.json` and `method_cards.json` are outputs,
never sources.


## The model step

The brief (`output/<slug>/assets/factory/model-brief.md`, same facts in `model-brief.json`)
comes from `COURSE_PROJECT.md` and the intake manifest. Pair it with the Gate 7 instructions
in the [model-brief template](../skills/course-factory/references/model-brief.md). The brief
names the official structure, the source intake results, and the rules for the two output files.

- **`input/<slug>/study_package.json`** to `tools/schemas/study_package.schema.json`. Only what
  the corpus says: no outside facts, no invented page numbers, weights or exam claims.
  `meta.generated_from` lists every source read and `meta.unresolved_sources` every source not
  read, with the reason. Units and sections are the official ones, in order, titles verbatim.
  Every section has teaching prose, key points, recall questions with answers, a priority with a
  rationale, exam notes where a source says how it is examined, and source refs with pages for
  PDF and PPTX. At least one drawable diagram per unit. Glossary and assessment (overview,
  task types, signals) from the sources. `meta.answer_support_required: true` with an
  `answer_explanation` and an `answer_example` for every answer. Per course type:
  procedural adds formulas, procedures and the 1 easy + 2 medium + 3 hard worked-example
  ladder; hybrid adds symbols and a worked example for each method; language adds can-do goals,
  vocabulary, paradigms and dialogues.
- **`input/<slug>/method_cards.json`** (schema `method-cards/1`): one card per formula, procedure
  and grammar rule, and a Python check for each worked example whose answer has a number
  (`tools/method_cards/__init__.py`).

Apply the [Gate 7 authoring rules](../skills/course-factory/references/quality-rulebook.md#gate-7-pedagogy--beginner-first-guardrails)
to inline `unit0.topics` in `study_package.json` and standalone `topics` in `setup/unit0-*.json`
wherever the course ships them. Use plain, jargon-free `true_zero` hooks, stable IDs with strictly
ordered `prereq_ids`, three distinct examples in `everyday`, `academic`, and `domain` order with
zero copy-paste boilerplate, and a drawable `visual_spec` or `diagrams` entry per Unit 0 topic.

The full authoring rules stay in `docs/course-factory/coursepack/CANONICAL-SYNTHESIS-INSTRUCTIONS.md`.
Learning Hub's conductor has no shell, so it explains this flow and the brief; the commands run
in a session that has one (a `kirocrew-conductor` session).

## Quality gates

`aion course factory` (stage `gates`) and `aion course gates` print the gate results and a
verdict, and write `output/<slug>/assets/factory/gates.json`. The six base gates apply to every build.
When the package carries an inline `unit0` block, the report also includes Gate 7.

| Gate | Passes when |
|---|---|
| coverage | every contract text leaf reaches `Study_Guide.html` (`tools/guide_coverage.py`, `COVERAGE OK ... missing=0`), the page has 0 external references, and every CEFR level file passed its own gate |
| structure | units and sections equal `COURSE_PROJECT.md` (numbers, order, course type; the bootstrap placeholders fail), every section has a summary and source refs, every ref names a source intake read, every source is used or listed unresolved |
| priorities | every unit has a priority (its own, or one on every section) with a rationale; levels are HIGH, MEDIUM or LOW; section levels are not all the same |
| exam_signals | `assessment.overview`, `task_types` and `signals` are filled; a course that declares "no formal assessment" needs only the overview |
| diagrams | every authored diagram draws as inline SVG and every unit has at least one |
| method_cards | `tools.method_cards.check_coverage` finds every formula, procedure and grammar rule carded, no stale cover, and an overlay when there are methods; `not-available` (never a pass) when that module is absent |
| pedagogy (Gate 7) | `pedagogy_gate.py` passes the Unit 0 lint. Run the standalone command for every final Unit 0 input and review the order and layer boundaries in the learner's route. |

Verdicts: `GATES OK`, `GATES FAILED (failed: ...)`, `GATES INCOMPLETE (not available: ...)`.
Validation runs before the build (`validation.json`): in full where its libraries import, and
labelled `mode=partial` with the skipped check named where a library those checks import
(numpy) is missing. matplotlib is needed only to draw figures, not to validate.

## Make it appear in Learning Hub

Publishing writes `<data>/guides/<course id>/` (the id comes from
`knowledge/learning-hub/catalog.json`, else the slug). A new source course shows in the
sidebar, the Study view, its tutor and its folders once it is registered. One command writes
all six carriers (`learning-hub/backend/course_catalog.py`, `knowledge/learning-hub/catalog.json`,
a tutor in `learning-hub/agents/`, the `app.json` `agents` and `mcpServers` entries, and two
folders in `learning-hub/setup/session-folders.json`) from one record:

```bash
cd learning-hub                               # from the root of your kirocrew_apps checkout
python register_course.py add --id herbal-botany --title "Herbal Botany" \
    --source-folder input/herbal_botany [--template statistics]
python register_course.py check               # OK: every carrier lists the same courses
```

The catalog topics come from the contract's units and sections; the tutor is a copy of
`--template` with only its identity changed, so its tool scope stays the one
`prepare_install.py` approves. `add` refuses an id, title or source folder already in use and
writes nothing then. `check` exits 1 and names each carrier that drifts
(`tests/test_register_course.py`). Tests that pin the course count change with it.
Cloud Computing was registered this way in round 2 (course 9). Curriculum families
(`interdisciplinary-knowledge`, `communication-business`) are admitted through
`knowledge/learning-hub/curriculum-families.v1.json` instead.

### Tailor the course's foundations

Every new or updated course needs a distinct Unit 0 route through **L0 Absolute Zero**,
**L1 Foundations**, and **L2 Prerequisite Bridge**, followed by **L3 Official Units** in
syllabus order. Use the course's supported `setup/unit0-*.json` carrier or supply an inline
`unit0.topics` block in `study_package.json`. In the built guide, verify that Unit 0 appears before
Unit 1. If the guide renders Unit 0 through its `units` list, keep it aligned with the checked
topics and list its section numbers and titles under `## Required structure` in `COURSE_PROJECT.md`.

This applies to the family courses as well. In `communication-business`, start L0 with a
familiar message and use L1 to teach how to identify its purpose and request. At L2, practice
turning a request into a clear next action before starting the declared business curriculum.
In `interdisciplinary-knowledge`, start L0 by describing an everyday observation, use L1 to
distinguish observations from inferences, then practice supporting a simple claim at L2 before
starting the declared interdisciplinary curriculum. Check the actual learner-facing Unit 0
route and the study package for both families with Gate 7.

Every course agent (`agents/<id>.json`) inherits the shared `<!-- foundational-pedagogy:v1 -->`
block from its template. Before deploying through `prepare_install.py` and
`kirocrew app update learning-hub --source <candidate>`:

1. Replace the template's **Course Roadmap & Diagnostic Ladder (`<id>`)** with the course's own
   Phase 0 Foundations, Phase 1 Bridge, Phase 2 Official Units, Phase 3 Exam or Assessment Prep,
   and Phase 4 Future Courses. Include a 6–8 item level-0 diagnostic ladder.
2. Replace **High-Yield Foundational Traps & Progressive Guard (`<id>`)** with the 4–5 most common
   beginner traps and the progressive teaching steps for the subject.
3. Record `QUALITY OK` and a Gate 7 pass for the inputs being deployed. From `learning-hub/`,
   run `pytest -q tests/test_agent_resources.py` to verify the foundational block, trap guard, and
   zero `{UPPER}` template brace collisions, then package through `prepare_install.py`.

## Tried on

`tests/test_course_factory_e2e.py` runs a synthetic hybrid course, Field Ecology Methods
(`tests/fixtures/course_factory/field_ecology/`), from a PDF, a DOCX, an HTML page and a
Markdown file through every stage to `GATES OK` in a temporary `UNIVERSITY_ROOT`.
`tests/test_course_factory.py` covers each gate's pass and fail, the missing-library
messages, the brief and the partial validation.
