# Catalogue, progress and compact-storage delivery — 2026-09-07

The prior source commit succeeded, but its release stopped because the intended
export folder already contained an earlier HTML preview. The new bundle exporter
uses isolated staging, requires a clean source revision, validates the exact
Word/PDF/browser identities, and creates one ZIP containing every selected format.
It does not overwrite the earlier folder or silently omit the HTML files.
The matching JSON report records pre-publication checks; final release identity
and file hashes are supplied by RELEASE_MANIFEST.json in the delivery.

## Verified outputs

| Guide | Rendered pages | Main sections | Teaching visuals | Questions |
| --- | ---: | ---: | ---: | ---: |
| Computer Vision | 125 | 16 | 34 | 147 |
| Python foundations through AI implementation | 416 | 55 | 100 | 496 |
| German A1–B2 | 1,511 | 48 | 101 | 914 |

All 11 authored course variants passed structure and matching-render checks:
4,692 pages in total. Repeated builds into fresh output directories for all three primary guides
produced identical DOCX bytes in the qualified toolchain. The final Python build
was repeated after its two layout corrections. All three complete HTML editions
passed actual saved-copy download/reopen, live unit/overall counters, JSON transfer,
wrong-course rejection and no-network browser checks. No learner mastery changed.

The final core suite passed 502 tests and 3 subtests. The standard check workflow
also passed portable end-to-end tests, root skill checks, execution labs, reviewed
examples, implementation programs, environment qualification and source budgets.
The exact results and hashes are recorded in delivery-checks-20260907.json.

## German data and review boundary

All 3,590 canonical records have the required metadata supplied, with zero missing
required-field records and zero metadata-validation errors. This is availability
of explicitly scoped properties, not independent linguistic verification of every
entry. Dictionary transcription, grammar inference and authored usage analysis
remain distinguished. The level/word-class catalogue and base-form links are kept.

Whole-course factual review and complete manual proofreading remain partial.
The Python capability map still labels broader systems, large-model training and
research work honestly. Neither file length nor checked sections certifies mastery.
The seven manually inspected final pages are listed in the JSON report; the
remaining pages have automated render checks, not a forged visual approval.

## Storage and fixes

The previous archive compaction preserved unique non-raster objects in a roughly
433 MB recovery archive instead of three archives totalling 5.82 GB. This delivery
additionally removed 3,622 explicitly obsolete diagnostic contact sheets,
reclaiming 3,490,424,024 bytes. Current Word/PDF files, sources and personal copies
were retained. Old render views can be regenerated, rather than kept indefinitely.
No Git history rewrite or unrelated worktree operation was performed.

Visual inspection also exposed two Python presentation defects: I/O had been
mistaken for a mathematical fraction, and a narrow status column split the word
implemented. Both are corrected and covered by regression tests. Source teaching
text and code remain unchanged. The final artifacts remain review editions.
