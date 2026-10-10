# Design Decisions

## Retained from the supplied learning designs

- exhaustive topic maps before teaching a section
- one method or variant at a time
- intuition before formalism
- fully worked examples with explicit substitution and paper layout
- Socratic error handling before answer revelation
- hidden-ingredient and mixed-concept practice
- source anchoring and progress summaries
- CEFR milestones for languages

## Changes made for reliability

### Persistent files replace claimed permanent memory

The workspace files are authoritative. An assistant must read them before resuming and write a session event after meaningful work.

### Mastery requires transfer and retention

Immediate success on a near-copy problem is not enough. The default gate includes a fresh independent task, a changed-context transfer task, and a later review.

### The Three Pages method is a domain adapter, not a universal straightjacket

It remains the default for mathematics and other procedural subjects. Conceptual, language, programming, and writing domains use analogous cycles suited to their evidence.

### Estimates are ranges with uncertainty

A roadmap records optimistic, expected, and conservative effort rather than a single precise promise. It is recalibrated from observed pace.

### Sources are reconciled before planning

When an old tutor plan conflicts with an official syllabus, the official source wins for course scope and the discrepancy is recorded. Optional extensions remain separate.

### Skills are narrow and progressively disclosed

Large monolithic prompts create triggering and context problems. The system uses small skills plus references, consistent with the Agent Skills format.

### `book-to-skill` is integrated as a source compiler

Its output is not treated as a complete course. The bridge adds prerequisites, objectives, diagnostics, practice, mastery gates, and review state while preserving the generated source skill as the grounded reference.
