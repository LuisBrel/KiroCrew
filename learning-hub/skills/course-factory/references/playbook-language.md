# Playbook: language

For `Course Type: language` (the German A1-B2 programme and any other CEFR course). Read
[quality-rulebook.md](quality-rulebook.md) first. Imitate german_a1_b2_researched 15.1 and 15.2
([golden-examples.md](golden-examples.md)).

## Contract shape

- `meta.language` is the TARGET language tag (`de`); the guide's chrome renders in it.
- The completeness target is the public CEFR specification for the level: loop until the level's
  vocabulary and grammar inventory is covered. A token sample is not acceptable.
- Each section carries, as applicable:
  - `cando[]`: the can-do goals of the section;
  - `vocabulary[]`: `{term, meaning, pos, gender, example}`; every noun has its article and plural,
    irregular verbs their principal parts, prepositions their case (the validator checks these);
  - `paradigms[]`: `{title, headers, rows, note}` conjugation and declension tables;
  - `dialogues[]`: `{title, context, turns[{speaker, line, translation}]}`;
  - `pronunciation`, `practice_problems[{problem, hint, answer, difficulty}]`, `recall_questions`;
  - `misconceptions[{misconception, correction}]` and `traps` for the learner's typical errors.

## Teaching

- Write `intuition` and `why_it_matters` for the section itself. A templated sentence reused across
  sections is a defect (the researched course's capstones show it).
- Explain a grammar rule before its table: when it is used, what signals it, what it contrasts with.
- Dialogues are models of interaction: real speakers, a context, a translation for every line.
- Key points still apply: two or more per section, short, in the learner's language where they
  explain and in the target language where they model.

## Method cards

- One card per grammar rule (a section with `paradigms` is a `#rule` item): `when` the form is used,
  `steps` to build it, `checks` (agreement, word order), `pitfalls`, an authored
  `example{task, lines, answer}`, the `sheet`, and a `pattern[]` of the form.
- Language cards have no Python checks.

## Rendering rules

- Never wrap words in `$..$`; plain-text math is not read in a language course.
- No provenance noise on vocabulary cards; dictionary evidence stays in its own field.
- A diagram per unit still applies: a `contrast`, `flow` or `concept_map` of the forms (for example
  the three subjunctive auxiliaries), never a decorative image.
- A programme of several CEFR levels renders one file per level plus an index; each level file is
  coverage-gated.
