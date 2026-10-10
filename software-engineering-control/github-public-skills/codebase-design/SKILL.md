---
name: codebase-design
description: "Canonical architecture workflow: design a module, improve existing structure, or maintain domain terminology and decision records."
---

# Architecture workflow

## Route by outcome

Shared architecture vocabulary (module, interface, depth, seam, adapter,
leverage, locality) is in `references/glossary.md`; a project's own domain terms
live in its `GLOSSARY.md`.

- **New design:** compare interfaces at an actual changing seam; read
  `DESIGN-IT-TWICE.md` for materially different alternatives.
- **Improve:** inspect recent change hotspots, call paths and test boundaries;
  read `DEEPENING.md`. When a written review is wanted, render it with
  `references/html-report.md`. Propose only refactors tied to observed friction.
- **Domain:** maintain a glossary and significant architecture decisions using
  `references/domain-records.md`, `references/glossary-format.md` (GLOSSARY.md) and
  `references/adr-format.md` (ADRs).

## Shared procedure

1. Read repository policy, status, the project's `GLOSSARY.md` or
   `GLOSSARY-MAP.md`, ADRs, interfaces and tests. If only a legacy `CONTEXT.md` exists, read it as the glossary and propose renaming it to `GLOSSARY.md`; never keep both.
   Preserve existing sound domain vocabulary; do not force preferred synonyms
   over established names.
2. State the problem, affected callers, constraints and measurable acceptance
   criteria. Separate architectural friction from a style preference.
3. Compare the smallest sufficient options, including leaving the design alone.
   Prefer behavior behind a useful interface, local reasoning, explicit error
   contracts and tests crossing the same interface as real callers.
4. Present affected files, before/after responsibilities, compatibility,
   migration order, risks and rollback. A diagram is optional; a rendered report
   is self-contained by default and loads no network script. Do not upload
   private architecture.
5. Record an agreed decision once. Implement only when authorized, through
   `implement`; it owns execution and evidence. Do not start a second planner.

A design proposal is not tested software. Changes to a glossary or ADR are real
writes: preview the scoped diff, preserve existing records and apply only within
the user's authorization. No automatic branches, commits, issues or deployments.
