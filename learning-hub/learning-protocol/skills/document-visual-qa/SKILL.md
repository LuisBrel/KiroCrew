---
name: document-visual-qa
description: "Use when generated DOCX study materials must be scanned, rendered page-by-page, visually inspected, repaired, and approved for release, especially for equations, tables, figures, accessibility, and long documents."
license: MIT
compatibility: "LibreOffice and Poppler, or Microsoft Word COM and PyMuPDF; scan-only mode available"
metadata:
  version: "1.0.0"
  category: quality
---

# Document Visual QA

## Purpose

Catch defects that content validation cannot see: clipped equations, broken tables, inaccessible color-only meaning, raw LaTeX, missing glyphs, awkward page breaks, leaked paths, and inconsistent hierarchy.

## QA sequence

1. Run the no-renderer OOXML scan.
2. Render every DOCX page to PDF/PNG with the available engine.
3. Inspect every page at 100 percent.
4. Record defects by document and page.
5. Repair source contract or renderer components; do not hand-edit final output unless the source of truth is also repaired.
6. Rebuild and re-render.
7. Approve only the latest render evidence.

## Commands

```bash
python aion.py course render <slug> --scan-only
python aion.py course render <slug>
```

## Mandatory checks

- no intended mathematics with literal `_`, `^`, `lim_(...)`, `Delta`, `infinity`, or unconverted commands;
- native Word equation objects for mathematics;
- readable tables without fixed-height clipping;
- figures have captions and alt text;
- color is never the only encoding;
- real heading styles, lists, page numbers, bookmarks, and internal links;
- no temporary paths, internal builder filenames, or verification implementation details;
- consistent course identity and hierarchy across documents;
- no placeholder text or unresolved figure boxes.

Load `references/page-review-form.md` while inspecting renders.
