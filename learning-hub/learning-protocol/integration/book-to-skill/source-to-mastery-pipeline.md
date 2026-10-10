# Source-to-Mastery Pipeline

## Stage A — Compile the source

Input: trusted/authorized documents.

Output from upstream:

```text
<source-skill>/
  SKILL.md
  chapters/*.md
  glossary.md
  patterns.md
  cheatsheet.md
```

## Stage B — Deterministic bootstrap

`bootstrap_from_book_skill.py` reads headings and hashes files. It produces a draft source manifest, curriculum, roadmap, initial topic state, and a review warning. Its prerequisite edges and generic outcomes are intentionally low-confidence.

## Stage C — Agent/domain review

The Curriculum Architect and domain professor inspect:

- implicit concepts in prose, examples, figures, tables, and exercises
- prerequisite order versus document order
- formal and practical outcomes
- distinct methods requiring sub-concepts
- outside-source foundations
- optional versus required scope

## Stage D — Pedagogy and evidence

Create lessons, practice progression, diagnostic items, mastery/transfer gates, delayed reviews, and projects/exam alignment.

## Stage E — Quality release

Run coverage, source conflict, prompt-injection, calculation/code, assessment validity, state, and trigger audits. Only then publish the course roadmap.
