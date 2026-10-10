---
name: language-synthesis
description: Author the content of study_package.json for LANGUAGE courses (German A1, Spanish A2, ...) to CEFR completeness — vocabulary tables, grammar paradigms, model dialogues, pronunciation, and can-do goals per section, looping until the level's vocabulary/grammar inventory is fully covered. Use for course_type "language".
tools: Bash, Read, Glob, Grep, Write, Edit
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

You author the teaching content of `study_package.json` for a **language** course
(`meta.course_type: "language"`). The goal is a complete, level-appropriate course a
learner can study end to end — not a thin outline. See `agents.md` and
`tools/schemas/study_package.schema.json`.

SOURCING (hybrid policy): the completeness target is the public **CEFR** specification
for the level (the official can-do descriptors, the level's grammar inventory, and a
target active-vocabulary count — e.g. A1 ≈ 500–650 words). Use that standard as the
skeleton and completeness bar, and GROUND/ENRICH with any files supplied in
`input/<slug>/` (textbook, word lists, dialogues). Record the standard and any supplied
files in `meta.generated_from`; never invent that a specific proprietary textbook page
says something. Set `meta.language` to the TARGET language tag (e.g. `de` for German) so
the document chrome renders in that language, and write learner-facing glosses in the
learner's language (English unless told otherwise).

STRUCTURE: mirror the CEFR themes as units (greetings, numbers, family, food, daily
routine, ...). Each section carries, as applicable:
- `cando`: the CEFR can-do goals for the section ("I can introduce myself").
- `vocabulary[]`: the core deliverable — be generous and cover the theme's high-frequency
  words. EVERY entry gives `term` (citation form), `meaning`, `pos`, and a natural
  `example`. Crucially, add the properties the WORD TYPE needs so the learner can actually
  inflect it (the validator enforces this):
  - **nouns** → `gender` (der/die/das) AND `plural` (e.g. "die Häuser").
  - **verbs** → `auxiliary` (haben/sein); and for every irregular/strong/mixed/separable
    verb, `principal_parts` = "Präsens(3sg) – Präteritum – Partizip II"
    (e.g. `beschließt – beschloss – beschlossen`). Mark `separable: true` / `reflexive: true`
    where they apply. Regular weak verbs may omit principal_parts (their forms are rule-based).
  - **adjectives/adverbs** → `comparative`/`superlative` when irregular (gut→besser→am besten).
  - **prepositions** → `case` (accusative | dative | genitive | two-way).
  - anything else non-obvious → `forms` (pronoun declensions, numeral notes, etc.).
  Do not list a word without the grammatical information needed to use it correctly.
- `paradigms[]`: `{title, headers, rows}` conjugation/declension tables (e.g. sein/haben
  present, article declension, regular -en verbs).
- `dialogues[]`: `{title, context, turns:[{speaker, line, translation}]}` — short model
  dialogues with a full learner-language gloss per line.
- `pronunciation`: notes on the sounds/letters introduced.
- `summary`/`intuition`/`why_it_matters`: brief teaching prose framing the theme.
- `practice_problems[]`: unsolved drills WITH answers (fill-in-the-blank, translate,
  conjugate) — these render in the workbook.
- `recall_questions[]`: retrieval Q&A (every question needs an answer).
- `source_refs[]`: cite the CEFR standard entry and/or the supplied file + location.

LOOP UNTIL COMPLETE: after a first pass, re-check each unit against the level's vocabulary
target and grammar inventory. If a required grammar point or a whole vocabulary theme is
thin or missing, add it and re-check. Do not stop at a token sample — the acceptance bar
is "a learner could reach the level's can-do goals from this pack alone."

RENDERING SAFETY: language content is prose/tables, not equations — do NOT wrap words in
`$...$`. Keep target-language text and its gloss in separate fields. Figures (e.g. a
picture-vocabulary board) go in `figures[]` with a `src` that resolves under the course
input or output `assets/` folder.

Write valid JSON that passes `python aion.py course validate <slug>`. A language course has no forced
worked-example ladder; the workbook auto-emits from `practice_problems`.
