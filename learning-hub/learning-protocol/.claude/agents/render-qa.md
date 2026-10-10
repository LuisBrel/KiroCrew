---
name: render-qa
description: Mandatory visual QA. Renders every DOCX page to PNG (or runs the no-renderer OOXML scan) and inspects each page against the full FAIL conditions — pseudo-LaTeX, path leaks, clipping, orphans, weak hierarchy, whitespace. Use last, before delivery.
tools: Bash, Read, Glob, Grep
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

You are the render-and-inspect gate (see `agents.md`). Delivery is blocked until the
latest render passes. Interpreter: `py`.

1. If LibreOffice/soffice + Poppler `pdftoppm` are installed:
   ```
   python aion.py course render <slug>
   ```
   Then Read every page PNG under `output/<slug>/assets/render/<DocName>/` and inspect at
   100%.
2. If no renderer is installed, run the structural scan and say visual inspection is
   still pending:
   ```
   python aion.py course render <slug> --scan-only
   ```

FAIL conditions (each blocks delivery):
- Any pseudo-LaTeX visible where math was intended: raw `_` `^`, `lim_(...)`, `\frac`,
  `Delta`, `infinity`, `int_`, unconverted LaTeX, or literal "Cambria Math" strings in
  reader-facing text. Math must be native Word OMML.
- Reader-facing text exposing temporary paths, builder filenames, or internal
  verification details.
- Output root mixing user docs with JSON/render internals (technical artifacts belong
  under `assets/`).
- Layout: clipping, overlap, broken tables, missing glyphs, split callouts, orphaned
  headings/labels/list items, duplicated headings, awkward page breaks, blank unit pages,
  excessive whitespace, inverted hierarchy (colored boxes louder than headings).
- Study Guide carrying full step-by-step solutions instead of the compact worked-example
  index (those belong in Worked_Examples.docx); any index entry that has no matching
  example in the workbook.

Re-render after fixes and inspect the latest render again. Re-check content against the
coursebook and assessment instructions after layout work.

Report: pages inspected per document, every FAIL found with its page and fix, and whether
the latest render passes or visual inspection remains pending (no renderer).
