# Navigation and consolidation qualification — 2026-09-07

## Completed implementation

The shared offline reader now preserves the exact PDF link annotations as
clickable, keyboard-accessible overlays. Answers, return-to-question links,
contents and references navigate to the recorded page and vertical location.
The overlays remain aligned at 150% zoom and a mobile-width viewport. Saved
copies retain the full link data, all page images, selectable text, zoom and
progress. No additional companion file or network request is required.

The three current review guides preserve **6,864 internal links**:

| Guide | Rendered pages | Main sections | Internal links |
| --- | ---: | ---: | ---: |
| Computer Vision | 125 | 16 | 378 |
| Python | 444 | 55 | 1,424 |
| German A1–B2 | 1,530 | 48 | 5,062 |

All supported link records were extracted and validated. Browser acceptance
clicked representative real answer/return and reference routes in each course,
including keyboard navigation and reopening an actual saved download. It does
not claim that a person manually clicked every link or proofread every page.
The safe-URI and malformed-inventory regressions use controlled test fixtures.

The portable adapter contains the identical reader module and templates.
New-profile release checks reject stale browser receipts. Completed release
packaging also applies the bounded, hash-checked render-cache retention policy.

## Actual checks

The final local qualification passed **573 tests and 3 subtests**, including the
new navigation regressions. Five upstream SWIG import deprecation warnings were
reported; none was hidden or described as an assertion failure. The portable,
source-budget, catalog, package, maintained examples, priority-content,
implementation and studio checks passed. The three principal DOCX repeat builds
were byte-identical. All **11 authored variants, 4,765 rendered pages**, passed
matching document/render structure and geometry checks.

The eight-clip German personal edition separately passed actual audio decoding,
playback, saved-copy and recording/rubric persistence tests. These are software
tests using authored answers, not a learner's listening or pronunciation result.
The personal audio edition is kept on the Mac, not in the course-template release.

The Mac was brought forward to the already-merged Apple Protocol main work,
without changing pending Learning Protocol bytes. Its two already-merged topic
refs were retired with exact-head checks. See the repository consolidation report.
Publication SHA, downloaded asset hashes, final branch parity and storage readback
are recorded in the versioned release's final delivery receipt.

## Explicit acceptance limits

Independent whole-course factual review and full manual proofreading remain
partial. Native Word checkbox clicking/save/reopen is **not passed**: the latest
Accessibility/System Events preflight returned **false**. No permissions or
personal documents were changed. XML checks, browser tests and LibreOffice
rendering are not substitutes for this native UI acceptance. The courses remain
review editions, and section checkmarks are self-report rather than mastery.
The JSON beside this report retains the exact checks, hashes and boundaries.
