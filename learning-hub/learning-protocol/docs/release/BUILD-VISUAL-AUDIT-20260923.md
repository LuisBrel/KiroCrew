# Build and visual hardening audit - 2026-09-23

## Status and boundaries

Audited GitHub baseline: `048ada0c0a10a152af3a41731681ed8d6f183c76` in
`nibelung-vault/agents`. The initial audit produced an offline patch because that
session had read-only GitHub tools. This publication change integrates all 27
reviewed source/test/documentation files into the repository. The source patch is
superseded by this commit: after syncing main, do not apply the old ZIP again.

**Source publication is not full-course release approval.** The qualified Mac
build, full integration suite and final course-page acceptance remain separate.

The work covers shared visual generation, DOCX visual integration, asset and render
evidence validation, batch-build orchestration, and the portable mirror. It is not
an exhaustive review of every repository file, every course claim, all legacy
entrypoints, or the Learning Hub application. No original teaching source, course
contract, learner record, source registration, app setting, lockfile, or learner-
publication approval was changed. Current reviewed `study_package.json` contracts
remain authoritative; historical reconstruction scripts were not run.

## Confirmed defects and changes

| Area | Finding | Repair |
|---|---|---|
| Derived teaching diagrams | Procedures stopped after seven steps; labels and conditions were clipped with ellipses. Comparison dimensions and rows were dropped. | Preserve complete selected procedures and comparison tables, associate each condition with its alternative, and split large visuals into ordered panels. Complete hierarchy lists and tuple-shaped definitions are retained. |
| Diagram layout | Valid long sentence cells, reference labels and timeline descriptions could fail fixed-size node allocation. Narrow multi-column contrasts became difficult to read. | Measure the actual text; choose an appropriate arrangement and paginate rather than shrink or truncate. Continue long explanations without losing tokens. |
| Visual readability | Tall canvases were shrunk to fit one DOCX image; matrix values were rounded with general numeric formatting. | Keep emitted visual type at least 9pt at the supported document size; tile large matrices with coordinates and exact source numeric representations. |
| Visual semantics | Map branches could look causal; skips and segmentation depended too much on colour; tracking displacements used the wrong earlier location. | Use non-directional organizational connectors, labelled/dashed skip connections, redundant semantic/instance labels, and adjacent-frame displacement geometry. |
| Figure spacing | The data-split arrow crossed its explanatory label. Long sentence/reference cells were excessively bold. | Route the arrow around the label and use body-weight long text with a separate heading hierarchy. |
| Input validation | Malformed nested visual values raised accidental exceptions; booleans passed numeric matrix validation. | Typed, bounded validation rejects malformed structures, booleans and non-finite numeric samples before generation. |
| Image assets | The hash-checked file was reopened for rendering; transparent input was converted directly to RGB; edge labels could become small or clipped. | Decode the verified byte snapshot, composite transparency onto white, strip incidental metadata, and measure/clamp numbered markers. Source dimensions and rights requirements remain bounded. |
| Determinism | Ambient Matplotlib settings could influence output, including external TeX rendering. Changing renderer code could reuse an old asset name. | Isolate rendering settings with external TeX disabled; restore caller settings; include renderer/tool/font identities in asset names and provenance. |
| Multi-panel DOCX | The prior integration expected one image per visual. | Embed every checked panel, preserve image/caption cohesion, provide continuation labels and text alternatives, and emit the interpretation question once. Conflicting definitions with the same visual ID are rejected. |
| Asset audit | Only the primary PNG digest and SVG existence were checked. | Verify every modern panel's PNG/SVG, the source specification, manifest order and renderer identity, and confirm the corresponding PNG bytes are embedded in DOCX. |
| Build flags | `--all-courses` without `--office` did not add an all-course build stage. | Build all available authored contracts even when rendering is not requested; keep build/render/reproducibility status separate. |
| Batch reporting | Empty batches could succeed; duplicate slugs rebuilt repeatedly; missing courses failed late; process-launch failures could lose the final report. | Preflight the batch, reject empty or missing contracts, deduplicate requested slugs, and retain explicit failure codes and an atomic report. |
| Render evidence | Malformed receipts, booleans used as counts, and claimed page counts could be accepted or crash a consumer. | Validate exact types, confined paths, matching PDF bytes and actual page count; malformed caches are rebuilt rather than trusted. |
| Source numbering | The quality audit assumed the first unit was named `unit_1`. | Check semantic unit anchors and glossary order without imposing a specific first number. |

## Code and compatibility

New shared modules are `tools/visual_layout.py` and `tools/visual_document.py`.
The seven changed shared modules and both new modules
are mirrored byte-for-byte in `skills/study-pack/runtime/tools/`. The shared
renderer manifest and synchronization list are updated. Unrelated manifest entries
retain their existing values. Complete `sync_portable_visuals.prepare()` requires
the full checkout and remains part of the local acceptance run.

Modern visual records add ordered `parts`, per-part dimensions and PNG/SVG hashes,
a source-file hash, and renderer identity. Primary `png`, `svg` and `path` aliases
remain for compatibility, but consumers must use `parts` to display the entire
visual. The unified DOCX consumer is updated. Legacy single-image records retain
their previous supported audit path; that does not fabricate new provenance for
older assets.

Full labels are never silently shortened to pass a geometry check. Pathological
unbreakable content or an unsupported asset aspect ratio may now produce an
explicit error requiring an authored repair. This is preferable to a successful
build containing unreadable or omitted teaching. Older generated documents and
render receipts must be regenerated and reviewed after applying this change.

## Verification actually performed

- **164 targeted tests passed** against the canonical partial source workspace.
  Tests execute the actual visual renderers for all 29 supported kinds, check
  source preservation, continued panels, exact matrix text, native DOCX embedding,
  malformed input handling, image integrity and deterministic assets.
- **103 visual tests passed again using the portable runtime imports.** These
  repeat the visual subset, not 103 additional independent test cases and not the
  complete portable path-first CLI suite.
- Build orchestration tests use explicit subprocess mocks. The changed nested
  DOCX visual callback is extracted from the actual source and tested with a real
  Document and renderer. Those tests do not run the complete course assembler or
  replace its surrounding schema, evidence, source and progress checks.
- Real synthetic PDFs exercise receipt hash, path and page-count failures. No
  production receipt, source review or learner mastery is manufactured.
- All 25 Python files in the staged patch workspace passed syntax parsing, and
  the nine shared-module pairs and corresponding manifest entries were checked.
- A component DOCX with **36 cases, 47 panels and 46 pages** was rendered. Every
  page was visually inspected; all 29 visual kinds and seven stress cases were
  covered. The final PDF text-bounds and replacement-character scan found no
  findings. Exact DOCX/PDF/page hashes are in the delivery evidence.

The 46-page preview is a review fixture, not a Computer Vision course rebuild.
One-case-per-page spacing is deliberate. A small synthetic raster remains low
resolution; no restoration or new factual image content is claimed. The review
uses a simple test-document style and Carlito/Liberation substitutions, not
Microsoft Word acceptance of the final Aptos course layout.

Environment: Linux, Python 3.13.5, python-docx 1.2.0, Pillow 12.3.0, Matplotlib
3.10.8, NumPy 2.3.5, PyMuPDF 1.26.7 and LibreOffice 25.2.3.2. This is **not** the
repository's qualified Python 3.12.14 and locked dependency environment.

## Local Mac acceptance

Sync the existing checkout using `MAC-READABILITY-HANDOFF.md`; preserve local
changes and use fast-forward-only Git synchronization. These files are now source
changes, not an additional patch to apply on top of the publication commit.
Do not copy generated outputs or learner state into Git.

After syncing, use the existing `MAC-READABILITY-HANDOFF.md`, then run from
`learning-protocol/` with the owner-approved office path:

```bash
uv sync --locked
uv lock --check
export LEARNING_OFFICE="/Applications/LibreOffice.app/Contents/MacOS/soffice"
uv run --locked python tools/build_doctor.py --office "$LEARNING_OFFICE"
uv run --locked python scripts/check_build.py \
  --reproduce --all-courses --office "$LEARNING_OFFICE"
```

Inspect every rebuilt affected page, especially continued diagrams, long glossary
rows, matrix values, mathematical notation, code, source captions, and Computer
Vision's opening routes. Keep generated guides and large evidence in ignored
`output/`. Commit reviewed source changes and a concise actual validation record
only after reconciling the local results. Full locked integration, all-course
builds, before/after course review and GitHub CI remain unverified in this audit;
no bug-free or all-courses-complete guarantee is made.


## Publication preflight - 2026-09-23

Before publishing, main was read back at the exact audited baseline. All 27
bundle source files matched their recorded SHA-256 and Git blob identities.
The production code and tests are unchanged from the reviewed patch; this report
is updated to distinguish the initial offline delivery from source publication.

The publication session reran the real targeted tests under Python 3.13.5:

| Check | Result | Scope |
|---|---|---|
| Canonical targeted tests | 164 passed | Visual renderers, native DOCX panel callback, evidence validation and mocked build orchestration |
| Portable visual subset | 103 passed | Same visual cases using portable module imports; not the full path-first suite |
| Offline patch helper | 12 passed | Guarded application and preservation fixtures; no remote mutation |
| Python syntax | 25 files passed | Every Python file in the publication patch |
| Shared renderer parity | 9 pairs matched | Canonical/portable bytes and shared-manifest hashes |

No all-course build, complete source-content review or successful GitHub Actions
run is inferred from these results. The initial component-review record above
remains historical evidence for unchanged visual code, not a new review of every
course. The Mac acceptance command is still required after synchronization.

This change creates no feature branch and does not merge or delete unrelated
Apple Reminders work. The previously merged readability branch carries no
pending source change; its name may still require the guarded cleanup already
documented in the Mac handoff. Do not claim that this multi-project repository
has no unrelated open work or that testing proves the absence of every bug.
