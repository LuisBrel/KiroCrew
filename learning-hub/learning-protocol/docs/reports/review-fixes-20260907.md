# Review-fix qualification — 2026-09-07

## Scope and source identity

This report closes the concrete repair work recovered from the interrupted
review attempt. The starting main revision was `c652a3b9c5160f9bb5e0d40423b37b586a4e8f63`.
The release manifest supplies the exact descendant source commit and artifact
hashes. Review distribution is not the evidence ledger's stricter fully-reviewed
learner-publication gate; that gate remains closed for all three courses.

## Actual checks

| Check | Observed result |
| --- | --- |
| Locked complete test suite | 611 passed and 3 subtests passed; five upstream SWIG/import deprecation warnings |
| Portable adapter, catalog, package and maintained examples | Passed in the common check |
| Source budget and renderer synchronization | Passed; no portable drift |
| Three principal Word repeat builds | Identical entire DOCX bytes and archive members |
| Authored course builds and render checks | 11 of 11 passed; 4,773 rendered pages |
| Complete HTML saved-copy browser tests | All three passed in Chrome 152.0.7977.82 |
| Navigation | 6,864 internal links inventoried; actual answer/return, keyboard, reference, zoom and mobile-alignment probes passed |
| Personal German audio | Eight clips decoded and played; saved answers, recordings and listener notes survived reopening |

The browser tests retained the complete embedded pages/text, checkbox state and
unit/overall counters. They rejected a wrong-course progress record and reported
no unexpected external requests. They are not Microsoft Word application tests.

## Current principal artifacts

| Course | Pages | DOCX SHA-256 |
| --- | ---: | --- |
| Computer Vision | 125 | `e4d5ec5cab1ebb7853acd70252f16fa637efc3256961160f8845da0eb92728e7` |
| Python | 447 | `6d4970517e7586b777a9df4f96f932bcd67d316b74222803657d8d190b4eebb7` |
| German A1–B2 | 1,532 | `55c887700e90636015257e4c7b5a36ce8d27ed91e9fd118adbbc95d93fa02ba7` |

The Word and HTML files are complete alternatives, not separate teaching
companions. The personal edition containing locally synthesized German audio is
kept under the owning output directory and is not a shared release asset.

## Substantive changes and evidence boundaries

Nineteen CV fields were corrected or improved, including iris/pupil roles,
whole-byte allocation assumptions, the distance label in a diagram caption, and
fourteen diagram-specific answers replacing a repeated generic response. Four
canonical unit fields and the raw compiler were reconciled. A retired review and
all changed source wording remain in the correction journal. Python's new scalar
worked example makes frozen-feature versus fine-tuned parameter changes explicit;
its results 6, 9 and 7.5 were checked with exact arithmetic, not claimed training.

A bounded local second-model screen covered all 417 original packets after
explicit response-integrity retries. Eight candidate findings were adjudicated:
seven false positives were rejected, and one teaching clarification was accepted.
This is not independent expert verification or evidence that unflagged text is
true. The model had no tools, source-write or cloud-provider authority.

## Visual and native-application acceptance

Twelve current rendered detail pages were directly inspected: CV 12, 19, 20,
24, 104, 105, 108 and 111; Python 288–289; German 1395–1396. No clipping, overlap,
broken table or detached return-link defect was observed on those pages.
This is deliberately not a declaration of full manual proofreading of 4,773 pages.

The fresh native preflight still reports Accessibility disabled. The earlier
isolated Word 16.112.3 fixture save timed out, created no saved output and left
its source unchanged. No actual mouse-click/save/reopen acceptance has passed.
No security setting was changed or bypassed. This external permission-dependent
test and comprehensive independent factual review remain incomplete.

## Preservation and delivery

The original failed model responses, exact request snapshots and supporting
review artifacts are retained in a private verified archive: 1,737 file members,
26,293,727 bytes, SHA-256
`86e481855b45ae8c7970a3e348c340bc6a44e9d15ca0cdaf52342b12778d4eb8`.
It is Git-ignored under `output/_review_fix_20260907/`, not uploaded as course data.
Only the task-owned local reviewer was unloaded; other loaded models were untouched.

Versioned bundling requires the clean committed source and matching browser/PDF
receipts. GitHub publication is a separate operation followed by downloading every
asset and verifying the ZIP members. The final delivery receipt records those
observed outcomes and storage retention; this qualification report alone does not
assert that an upload happened. Original sources and learner progress remain
protected, and generated outputs never enter the tracked source budget.
