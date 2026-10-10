> Historical status: scripted character/scene video routes below were retired by the owner on 2026-09-14. They are not active generation or reuse guidance. See [current video policy](VIDEO_MODEL_ONLY.md).

# Learning asset completion status

Inventory baseline: 2026-09-14, before the current narrated-explainer addition. Existing assets are useful starting material, **not a completed visual lesson for every topic**. Counts describe inventory, not factual certification or learner mastery.

## Courses and sources

| Learning area | Current catalogue topics | Existing authored package | Source/coverage status |
|---|---:|---|---|
| Mathematics: Analysis | 40 | 5 official-unit packages plus the hub P0 route | `authored-package-needs-source-verification`; canonical input folder has authored JSON/notes, not the original textbook/exam/formulary files. |
| Computer Vision | 21 | 5-unit package and illustrated export | `authored-package-needs-source-verification`; source reconciliation remains relevant. Render success is not full factual proofing. |
| Statistics | 27 | 5-unit package | `authored-package-needs-source-verification`; original course source verification remains incomplete. |
| Artificial Intelligence | 1 | Intake/project scaffold only | `intake-required`; full course package is missing. |
| German | 149 | Canonical A1–B2 program; integrated authored package has 25 units | `canonical-program`; not a claim to contain every German word or every possible exercise. |
| Python | 80 | Canonical broader program; integrated authored package has 27 units | `canonical-program`; university Python assessments and the broader Python-to-AI program have distinct completion requirements. |

Source: `knowledge/learning-hub/catalog.json` and `input/*/study_package.json`. Catalogue topics and study-package units use different granularity and must not be compared as equivalent counts. The degree tracker is a roadmap; later-semester sources, electives and all assessment deliverables have not been completed by creating the tracker.

## Reusable interactive assets

Four implemented, validated template families exist:

1. **Fraction division:** exact fraction-bar interaction; bounded integer inputs.
2. **Worked steps:** given/required, formula and reason per step, answer and check.
3. **Concept map:** named concepts with explanations and examples.
4. **Retrieval:** question, answer and explanation for recall practice.

`knowledge/learning-hub/starter-artifacts.json` contains **7 starter artifacts**: two Mathematics examples and one each for Computer Vision, Statistics, Artificial Intelligence, German and Python. These are reusable teaching components and starter examples. They are **not seven full courses**, nor an automatically populated artifact library for every catalogue topic.

Additional voice, interactive simulations, algorithm animation and reusable narrated explainers need their own content, rendering and correctness checks. The current root implementation is adding a narrated-explainer route; acceptance of that new artifact belongs to its own review evidence, not this baseline inventory.

## Local generated-video evidence

Existing benchmark report: `output/media-benchmarks/fastmetal-1.3b-2026-09-14/REPORT.md`.

- FastMetal **1.3B** ran locally on Apple M4 Max / 128 GiB unified memory.
- Full baseline: **190.681 seconds** process wall time, **113.74 GiB** peak process footprint.
- Warm fast TAEHV + RIFE route: **57.495 seconds**, **18.45 GiB** peak process footprint.
- Both produced decodable 832×480, 81-frame, 5.0625-second clips.
- **Both failed semantic teaching QA:** the requested pendulum mechanism was not depicted reliably. Decoding and speed do not make the output scientifically correct.
- The earlier 1.3B evidence set contains no 5B run; a separate 5B run is summarized below. The measurements are individual runs with differing decoder/frame/cache settings, not a controlled average or performance promise.

The retained MP4s explicitly say `DIAGNOSTIC`; they must not become accepted lesson assets merely because they play. The report records nine inspected frames per clip, not full playback or independent production approval.

Deterministic diagrams and code-driven animation remain the preferred mechanism for exact mathematics, optics and algorithms. Generated video may be a reviewed illustration; it should not substitute for exact formulas or a checked causal explanation.

## Preservation and remaining completion work

Generated exports, benchmark clips, model files and learner artifacts are inside ignored `output/` locations. Their presence on disk is not proof of a Git backup. See [update preservation audit](UPDATE_SAFETY.md).

To mark a new lesson asset complete, retain its course/topic, source references, teaching objective, exact configuration, readable static fallback, accessibility controls, checked example, independent exercise and rendering review. For narration, also review pronunciation and correspondence to the displayed steps. For animation, verify the mechanism across time. Do not turn a successful renderer or model completion into a claim of full-course coverage.

## Current additions — 2026-09-14

- Seven-scene, original cartoon presenter fraction-division candidate, with explicit Samantha narration, captions, full transcript, exact source/hash binding and independent visual review. 77.85 seconds of output in 28.96 seconds; full-speed listening is still pending.
- Reusable local narration/render/owner-registration route and course-scoped KiroCrew video viewer. No automatic arbitrary-prompt generation or course-wide media library.
- Separate FastMetal 5B diagnostic: 29.28 seconds full wall time for 5.06 seconds of video, 19.13 GiB measured lifetime process peak. Geometry changes still fail the precise mechanism teaching use case.
- Qwen3-TTS English/German short candidates; warm generation below one second in the successful retry. Initial capped outputs remain flagged and long-form/listening acceptance remains open.

See [workflow](README.md) for exact boundaries and retained evidence. Full courses, all assets and all videos are **not complete**.

## New-asset and on-demand integration

The original four interactive families now have a fifth data-only **visual-story** family. Tutors can author new labeled diagrams and step sequences, and request a locally narrated video from a saved story. The authoring renderer supports new hash-bound SVG states in addition to the original fixed fraction presets.

Six new course-starter recipes contain 24 original diagrams, with questions, examples and practice. These are not full-course libraries. See [current workflow](README.md) and [source/integration audit](INTEGRATION_STATUS.md) for the current acceptance boundary.

Correction to source availability: canonical CV originals are present, including the coursebook and six unit slide PDFs. The earlier bounded status was incomplete about file availability. Factual/source review is still partial; book presence is not source-complete certification.
