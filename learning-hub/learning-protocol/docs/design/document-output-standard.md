# Document output standard

This standard applies to Learning Protocol course documents, the German and
Python program outputs, the living roadmap/status document, and the portable
University Study-Pack adapter.

## Visual contract

- Body and heading font: **Aptos**. Code: **Aptos Mono**.
- Primary terracotta: `#C8613A`; deep terracotta: `#8F3F27`; gold: `#B07A1D`.
- Body ink: `#221B16`; muted text: `#6E6258`; pearl: `#FCF8F3`.
- Supporting fills may use pale orange `#F8E7D9`, pale gold `#F7EFCF`, sage
  `#EEF3EA`, and pale risk red `#FBECEA`.
- Terracotta owns the hierarchy. Restrained sage, ochre, plum and risk-red cues may distinguish semantics; do not replace the house style with a blue report theme.

## Readability contract

- Use 10.5-11 pt body text with approximately 1.16-1.18 line spacing and
  5.5-7 pt after a paragraph.
- Split dense teaching prose at sentence boundaries into balanced paragraphs,
  normally below 560 characters. Do not insert empty spacer paragraphs.
- Start major units on a new page. Keep subsections flowing unless a page break
  prevents an orphaned heading or broken teaching block.
- Use one clear hierarchy: orange unit bands, warm section bands, compact
  callouts, and orange table headers with high-contrast text.
- Keep table rows together where possible, repeat header rows, use comfortable
  cell margins, and avoid tables for prose that reads better as paragraphs.
- Use `**selective bold**` for short terms, decisions, warnings, and key actions.
  Do not bold whole paragraphs or decorate every sentence.
- Keep callouts short. Use them for a real semantic purpose: rule, warning,
  evidence gate, prompt, or correction.

## Authoring and QA

- The course contract may use `**...**` to mark selective emphasis. The shared
  DOCX renderer converts it to native Word bold.
- Long `summary`, `explanation`, `deep_dive`, and pronunciation prose is
  sentence-balanced by the renderer.
- Every final DOCX must be rendered page by page. Inspect clipping, overflow,
  orphan headings, split rows, font substitution, contrast, and excessive empty
  space before publication.
- Aptos is embedded as Word font metadata. A headless renderer without Aptos may
  substitute a metrically different font; final review in Microsoft Word remains
  the authority for the requested typography.



## Unified visual-guide output (2026-09-05)

The default learner output is one offline `Study_Guide.html` per course/program; a Word copy is an export (`--format docx` writes `Study_Guide.docx`). The glossary, grouped by unit, and shared notation precede lessons. Teaching, full worked examples, independent practice, assessment, separated hints/answers, revision, diagrams, graphs, concept maps and AI/voice tutor grounding belong in the same guide. Technical contracts, visual specifications, SVG/PNG assets, source manifests, verification logs and prior versions stay under `assets/`. Explicit legacy component exports remain compatibility tools, not the default delivery. See `docs/unified-visual-guides.md`.

## Source-preserving annotated reading

Apply [the annotated reading standard](annotated-reading-standard.md) to new and existing courses. Named idea blocks, selective native Word highlighting, labelled side notes, readable code and usable-width vocabulary tables are shared renderer features—not a special CV export. Original course text remains unchanged; supplemental studios are separately attributed.

## Clear explanations and complete routes

Apply [the digestible teaching standard](digestible-teaching-standard.md) to authoring,
intake handoffs and review. Answers repeat their question and teach the reason with
a concrete example. Unit routes and captions must render in full; layout may flow
onto another page, but must never remove content to fit a box.

## Non-repetitive structured reading

Apply [structured reading](structured-reading-standard.md) across all generated
courses and the portable adapter. Unit routes contain complete linked titles and
actual activity labels, not repeated lesson summaries. Full tutor prompts live
once in the linked appendix. Separate questions, mechanisms and limitations;
selectively emphasise meaningful terms without deleting deeper teaching or
fragmenting connected language passages. Review all regenerated pages.
