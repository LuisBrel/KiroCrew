# Structured-reading implementation and validation record — 2026-09-23

**Source implementation, not an all-course release approval.**
Baseline inspected: `7fa98f65d342ec62d007c1062933f0b27062bf92`.

## Implemented

- Shared source-preserving question/idea layout, existing semantic annotation
  roles, parent terminology in studios, and subject-sensitive decision guidance.
- Compact complete linked unit routes instead of repeating every lesson summary.
  Full unit tutor instructions appear once in the linked tutor appendix. Explicit
  teaching visuals remain; a redundant hierarchy-only fallback is no longer added.
- Conservative exact-field aliases; no fuzzy removal of teaching or practice.
  Review-only repeat candidates include cross-section JSON locations and hashes.
- Paragraph/cue/source-preservation reports for main and supplemental reading.
  A read-only all-contract audit is part of the regular local/CI check entry.
- The four changed/new shared modules and the authoring reference are mirrored to
  the portable runtime. The shared manifest and sync command include the new files.
- Authoring standards/prompts require meaningful blocks, understandable conditions
  and actions, selective cues, full depth, and non-repetitive navigation.

No input course contract, original source, evidence ledger, learner record,
progress, app setting, source registration or publication receipt was changed.
Current reviewed `input/<course>/study_package.json` remains authoring truth;
historical CV reconstruction scripts were not run.

## Validation actually performed

115 targeted tests passed: reading plans, conditional guidance, native Word cues,
equation XML preservation, connected language, inherited studio terms, read-only
corpus auditing, and byte/hash parity of the changed shared modules/reference.
The tests include 2,000 seeded source-preservation cases. A separate comparison
checked 3,000 v1 source-block boundaries to protect existing illustration placement.
All modified Python files were syntax parsed. Existing route/map regressions were
updated for the new requirements; additional full-builder regressions cover the
linked tutor appendix, aliases, placed deep-dive visuals and purposeful maps.

Native Word component tests used the repository's text functions and full verified
math renderer. In the isolated runtime, the text functions were loaded from an
unchanged source excerpt, not from a complete installed Learning Protocol package.
This targeted run is **not** the complete core/portable integration suite and does
not claim the newly added full-builder tests ran against a complete checkout.

A five-page component DOCX was rendered and every page visually inspected:
Computer Vision opening questions, the supplied practice-studio text, conditional
guidance, equations/programming prose, and connected German reading. The pages had
no replacement-box scan findings or observed clipping/overlap. Review used local
Carlito/Liberation Mono substitutions for unavailable Aptos/Aptos Mono; Microsoft
Word typography and full-course pagination were not certified. No component
preview was presented as a rebuilt final course.

## Outstanding release validation

The owner desktop was offline, and generated course outputs were not present at
the inspected GitHub output path. The exact existing Computer Vision DOCX/PDF
could not be opened. The complete authored corpus, locked Python 3.12.14 build,
full integration suite, all-course rebuilds and final page-by-page acceptance
remain unverified. Local component tests used Python 3.13.5 instead of the pinned
production interpreter.

GitHub Actions was already failing before any steps started: baseline run
`35375835792` and isolated review run `35817741752` supplied no test execution.
The infrastructure cause was not established. No CI status, render receipt or
learner mastery was fabricated. Source changes alone do not update an installed
local guide or authorize a changed source registration.

## Complete-checkout follow-through

When the owner's canonical checkout and original files are available, use the
current reviewed contracts; do not reconstruct them from historical inputs:

```bash
uv sync --locked
uv run --locked python tools/audit_reading_layout.py
uv run --locked python scripts/check_build.py --reproduce --all-courses --office /path/to/soffice
```

Review the repetition candidates in their teaching context, then inspect every
regenerated affected page and the exact Computer Vision before/after output.
Preserve intentional retrieval, question/answer repetition, full worked solutions,
source limits, glossary lookup and learner progress. Resolve any findings and
refresh hash-bound evidence through the existing release workflow; a successful
render command alone is not manual visual approval or runtime publication.

## Follow-through attempt after the implementation commit

The implementation is committed as
`562c5a2301e8cf4f0bc80fdf7050422f8b8177db`; `main` was read back and confirmed
at that revision before this documentation update.

A requested retry of workflow run `35823405646` was accepted. Attempt 2, job
`107062037609`, completed at `2026-09-23T05:50:59Z` with `conclusion: failure`,
`steps: []`, and `runner_id: 0`. This is not a failing test result: no build or
test step ran. The runner-start failure's cause remains undiagnosed; no billing,
permission, or repository-visibility change was made.

The execution workspace contained the supplied screenshots and component preview,
not a full repository checkout. A direct source-download attempt failed DNS
resolution. The connected desktop reported no available device. Repository file
reads and commits worked through the GitHub connector, but that did not establish
a runnable local checkout or install the locked dependencies.

No additional course build or test pass is claimed for this attempt. To continue
in an offline workspace, supply the current tracked repository source as an
archive and the exact existing Computer Vision guide for comparison. Exclude
credentials, personal learner-state folders and unrelated private data. Check
availability of the pinned interpreter and dependencies separately; an uploaded
source archive is not evidence that the production toolchain is installed.

The command above now explicitly includes `--reproduce`, in addition to
`--all-courses` and `--office`, so the completion pass checks reproducibility as
well as the full build/render path. Keep generated guides and render evidence in
ignored `output/`; commit reviewed source fixes and concise validation records,
not caches, credentials, copyrighted source originals, or learner progress.
