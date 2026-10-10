> Historical status: scripted character/scene video routes below were retired by the owner on 2026-09-14. They are not active generation or reuse guidance. See [current video policy](VIDEO_MODEL_ONLY.md).

# Learning media integration and remaining course work

This is a bounded source/workflow and input-folder audit for the learning-assets session. It distinguishes implemented guidance, verification still needed for this change, and future course work. It is not a claim of learner completion or production media acceptance.

## Verified in this bounded change

- Shared [teaching asset selection](../design/teaching-asset-selection.md) explicitly chooses **reuse → adapt → create when needed**, with source fit, accessible presentation, a learner action and review of changed content.
- `scripts/prepare_synthesis_job.py` embeds the full shared policy in its generated Markdown job and records its path in the job JSON. Source-only authoring remains source-only.
- `scripts/tutor_handoff.py` embeds the policy in the existing German and Python external tutoring prompts without writing learner progress.
- The shared Learning Protocol router, visual-explainer skill, content-contract-authoring skill, W28 synthesis and W29 artifact QA reference the same policy. This is operational guidance, not a new model invocation or a promise that every asset format is implemented.
- **Three focused tests passed** in `tests/test_teaching_asset_policy.py`: generated authoring output; both existing program handoffs with no progress mutation; and missing-policy failure. These policy tests are separate from the root integration evidence below; they do not establish installed-host or listening acceptance.

## Integration evidence and remaining runtime acceptance

- **733 core tests passed** and source pushed at commit `f057266d`. The full reproduction check passed all 12 stages: Computer Vision, Python and German DOCX bytes were identical, with no portable-adapter drift or learner-state change. Source test evidence remains distinct from the live app identity below.
- **12 media-job tests passed**, covering course-bound lookup, launch failure, busy admission, expired jobs, host/worker dependency separation, label bounds and storage admission. A synthetic end-to-end worker created and registered a hash-verified candidate in 2.92 seconds; see `output/media-job-review/repeat-verified.json` in the owned session evidence. No real learner records were used for that canary.
- **Six course starter videos were registered as candidates** with verified delivery hashes. See `output/media-explainers/course-starters-canonical-delivery-receipt.json` and each delivered bundle's manifest. Candidate registration does not certify teaching accuracy, narration quality or production acceptance.
- The live app installation was verified at `6e3de4c`: MCP/backend/UI bytes match, configuration is unchanged, all six course video lists respond (Mathematics has two, each other course one), and Mathematics exposes 20 source records. A subsequent label-readability fix is pushed at app commit `8580c02` (31 UI tests plus typecheck/build passed). After final readback confirmed the test slot inactive, the supported update installed the larger-label patch `8580c02`; installed UI bytes match the candidate and app configuration is byte-preserved. Canonical and remote app main match. The owned app session is complete and its branch deleted; its checkout and evidence remain retained. Nine unrelated app-repository deletions were preserved. The native Mathematics canary produced no tool events within six minutes and was stopped; native tool execution remains unverified. This live list/build check does not complete all tutoring or listening acceptance.
- An actual tutor session still needs to demonstrate selecting a suitable existing asset, adapting an example, and requesting a supported new asset when appropriate, while preserving course source/memory boundaries. The automated checks do not claim that all tutoring scenarios have been completed.

These remaining checks concern runtime acceptance, not completion of all future university coursework.

## Input audit: original sources versus authored material

Inspected the canonical `learning-protocol/input/` folders recursively, including ignored source directories. This was a file-presence and declared-source audit, not a full reading or factual re-verification of the books.

| Course | Present now | Actual remaining source gap |
|---|---|---|
| Mathematics: Analysis | Three authored files plus **18 byte-verified originals under `input/math_analysis/sources/`**, copied from the owner’s Study/Mathematics folder with originals preserved | All 18 copied sources are registered: five official catalog roles (coursebook, review book, practice exam, master solution and formulary) plus 13 supplemental sources. The course has 20 registered source records including two pre-existing records. Bounded title/course-code checks passed. Full factual review and reconciliation of the existing authored guide remain pending; availability is not coverage certification. |
| Computer Vision | Authored package/config/reconciliation, six small external-review notes, and **28 files under `sources/`: nine PDFs, 18 text transcripts and one configuration Markdown** | The official `001-2024-1018_DLBAIICV01_Course_Book.pdf` and six unit slide PDFs are present. Earlier statements that CV originals were entirely absent are outdated. Presence does not establish complete claim review, original authenticity or assessment-source completeness. |
| Statistics | `COURSE_PROJECT.md`, `Visual_Teaching_20260906.md`, `study_package.json` — three authored files | 32 of 33 exact `generated_from` paths are absent. This includes the official 2025 coursebook, 2024 review book, six session PDFs and referenced transcripts. Historical metadata describing these as supplied must not be treated as current availability. |
| Artificial Intelligence | Only `COURSE_PROJECT.md` | No original `001-2025-0801_DLBDSEAIS01_Course_Book.pdf`, session slides, prep questions, readings or notes found here; no `study_package.json` in the input folder. The course scaffold is not a completed sourced course. |

The source audit was limited to these named folders. It does not claim that missing materials are absent from every disk, account or previous chat. The initial audit was read-only. The subsequent authorized Mathematics intake copied 18 files into the local source directory and verified their hashes; the original files were neither moved nor modified.

## Prior Mathematics roadmap attachment

The supplied `pasted-text.txt` is a prior AI-authored roadmap. It says that another AI reviewed books and describes five Analysis units, a confidence scale, mastery criteria and an arithmetic-sequence starting point. The attachment is **secondary planning text**, not the original textbook, formulary, exam or an independently verified progress record. Its claim about an 80% unit-test threshold remains attributed until checked against the actual official source.

The user's later explicit update establishes the intended resumption point: **P0.5 fraction division was introduced but not yet practised independently**. Do not replace this with the older arithmetic-sequence claim, or treat the previous 29%/30–40-hour estimates as measured mastery or a promised schedule. No progress record was changed by this audit.

## Future course work, separate from integration completion

Mathematics originals are now locally available and its five official roles registered; reconcile its authored guide against those sources. Restore or explicitly register the missing Statistics and AI materials before claiming source-complete exam guides. Reconcile assessment requirements against the actual applicable documents. Continue source/claim review for CV now that its originals are available. German and Python retain their existing broader learning programmes; their presence is not learner completion or automatic equivalence to an IU module.

For each course, assets should follow the learning need and verified source content. Reusable templates enable consistent quality; they neither limit teaching to existing demos nor eliminate course-specific authoring, practice, review and evidence.

## Mathematics source intake completed

The bounded Desktop/Downloads/attachment filename lookup located 18 Mathematics originals. Their local intake receipt is `output/source-intake/math-2026-09-14/receipt.json`, including original/copy SHA-256 hashes, the five official role IDs and 13 supplemental registrations (20 total course source records including two pre-existing records). Registration changed curriculum source records only: all non-curriculum state object digests, including learner progress, were identical before and after. No books were committed or uploaded. Statistics and AI originals were not located by that bounded filename lookup; this is not a claim about every disk or account.

## Installed app video request

The owner-saved Mathematics visual story was submitted through the actual installed app UI. Job `video-ca71adb051824db98c1c38b0` completed and registered a 33.295-second candidate with SHA-256 `43efff4158ce509ac6557e583505b4492f22d390a816f274b2aec6519633896a`. Its status and manifest are under canonical `output/media-explainers/`. This verifies the host request and local render route, separately from the native model canary that produced no tool events. Full listening review remains pending.

The actual served MP4 returned HTTP 200 and matched the registered SHA-256 (864,021 bytes). Browser controls were enabled, autoplay was disabled and the player remained paused at time zero. Browser metadata reported 33.333 seconds; the source manifest reports 33.295 seconds, reflecting the encoded-frame/audio duration boundary. Rendering took 16.266 seconds. Final evidence: `learning-hub/output/host-video-acceptance.json` in owned app session `learning-visual-story-2d6ca7e221`. This was an owner UI request, not an observed native-model tool call.
