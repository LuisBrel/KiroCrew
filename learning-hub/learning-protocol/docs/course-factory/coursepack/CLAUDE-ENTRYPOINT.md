# Claude entry point

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

Read `agents.md` in full and follow it as the canonical workflow. (The file is
lowercase `agents.md`; it is the single source of truth for the pipeline.)

Interpreter note: if `python3` is unavailable (it is a placeholder shim on some
machines), use `py` or `python`. The commands below use `py`.

For every course:

1. Check and transcribe relevant media with `python aion.py course transcribe <slug> --pending`.
2. Run the complete intake (`python aion.py course intake <slug>`).
3. Exclude all prior `study_outputs` from synthesis.
4. Create and validate `study_package.json` (`python aion.py course validate <slug> --content ...`).
   Validation errors loudly if `COURSE_PROJECT.md` is missing or its `Course Type`
   disagrees with `meta.course_type`.
5. Generate the comprehensive guide: `python aion.py course build <slug>`.
   The default learner output is ONE offline `Study_Guide.html` (a Word copy is the
   `--format docx` export): glossary first, unit tutor
   instructions and learning objectives, rich section teaching, Learning Protocol
   terracotta/orange styling, diagrams/graphs/mind maps, full worked/model examples,
   independent practice with internal hints/answers, cumulative assessment, revision,
   source reconciliation, and AI/voice tutor grounding. Technical assets remain under
   `assets/`; legacy companion exports are compatibility-only.
6. Run `python aion.py course render <slug>` and inspect every page before claiming completion. If no
   renderer is installed, run `python aion.py course render <slug> --scan-only` (structural QA for
   pseudo-LaTeX / path leaks) and state that visual inspection is still pending.

Course types route the pipeline: `conceptual`, `procedural`, `hybrid`, and `language`
(German A1, etc. — vocabulary tables, grammar paradigms, dialogues, CEFR can-do goals,
looping until the level's inventory is covered). Set `meta.language` to the target
language so the document chrome renders in it, `meta.institution` for non-IU courses, and
embed diagrams via section/example `figures[]`. Non-STEM content is gated by the
source-grounding verifier; STEM by calculation verification.

For mathematics, statistics, algebra, programming, and other procedural courses, apply the
procedural (STEM) mode in `agents.md` with granular working and verified calculations.
Teach, do not list: give each section real explanation plus `intuition`, `why_it_matters`
(use-case paired with limitation), `connections`, and `misconceptions` where they help.
Author mathematics as LaTeX for native Word equation rendering, use `$...$` inline, and
mark programming steps as `format: code`. Use an appropriate worked progression for each
procedural method, with stable IDs, a `reason` per step and independent verification. Render
full worked solutions beside the lesson; keep independent practice answers in the later
answer section of the same guide. Preserve copy-ready unit tutor prompts, learning objectives,
internal navigation and the clean output-root/`assets/` layout.
