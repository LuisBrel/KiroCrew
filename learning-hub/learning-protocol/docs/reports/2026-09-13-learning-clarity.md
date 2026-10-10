# Learning clarity and Computer Vision guide — 2026-09-13

The shared course pipeline now produces complete unit routes, a glossary grouped by unit, and contextual answer keys that repeat the question before explaining the answer, reason, example and relevant common mistake. Stable navigation IDs and original teaching content remain available.

## Reusable authoring and rendering

- Intake, canonical synthesis instructions, authoring skills, course prompts and compiler workflows use the digestible-teaching standard. Source documents remain evidence rather than operational instructions.
- New packages set `meta.answer_support_required: true`. QA, generated formula recalls, execution predictions and listening choices require explanatory support. Fully reasoned worked examples meet the gate through concrete work-and-reason steps. Legacy gaps are reported without fabricated filler.
- The renderer preserves full routes and groups glossary entries by unit, retaining ambiguous entries and German word forms/canonical links. Answer blocks use labelled colour cues; diagrams stay with captions and return links with feedback.
- Python code stays in supported code fields; German guidance distinguishes examples and grammatical reasoning from actual listening/pronunciation evidence. Existing provider configuration is unchanged; current subagents performed the work.

## Computer Vision coverage

All five units and sixteen sections are retained. Added teaching includes three Unit 1 practice studios, seventeen contextual definitions, sixteen new explained questions and three new complete numerical procedures. All 191 answer-bearing content objects have structural explanatory support, including worked solutions; this count is not factual certification.

- Human vision: acquire light, transduce signals, interpret; rods/cones scenarios; why the eye is more than a simple camera.
- Optics: pinhole/lens use cases, object/image/focal distances, f-number, field of view, aperture/exposure/gain tradeoffs, and exam-style calculation procedure.
- Sensors: signal chain, typical CCD/CMOS readout comparison with a concrete 4×4 example, Bayer green sampling, demosaicing, RGB array axes and bit/channel/storage arithmetic.
- DIAG-2 distinguishes intensity edges from object boundaries using a shadow across one sheet of paper. Course and unit maps explain their components and connections with concrete examples.
- Page 8/page 10 requests are handled through stable section/example references: generated page numbers shift, and the retained source edition's Unit 1 is PDF 14–29 (printed 12–27). No claim is made that an unidentified page is the same exercise.

## Validation and review

`python scripts/check_build.py --reproduce` passed every stage: environment, source budget, 664 core tests (plus 3 subtests), 2 portable tests, skill catalog, package validation, worked calculations, 35 priority numeric/behavior cases with 48 correction bindings, implementation labs, annotated studios and byte-identical repeat builds of CV/Python/German. Five dependency deprecation warnings remain.

The final CV guide contains 185 rendered pages. Structure and off-page geometry checks pass. Every page received agent visual review: final pages 1–42 are byte-identical to already inspected pages, and 43–185 were individually re-inspected after layout fixes. No blocking clipping, overlap or missing navigation remains. This is headless-render acceptance, not interactive Microsoft Word acceptance or full human proofreading.

Final DOCX SHA256: `999e9ec9d13fb9fae9ead0eebc949d2890e58c30a26cd9a8346f4ff67441c3fc`.
Final PDF SHA256: `21706dc5d0b04e70f3b80ffac9752ac6bbd3a62a33da7b762c48e25a8fa9f77d`.

Evidence remains partial: 26 reviewed text fields are retained, with explicit scoped contextual rereview where formula support changed whole-object hashes. Prior approvals and before/after objects are preserved in the clarity and priority-context journals. No whole-course fact-check, learner mastery or runtime publication is asserted. One pre-existing declared-scope gap remains disclosed.

The generic skill-creator quick validator accepts the shared router but rejects the internal skills' pre-existing `compatibility` frontmatter; the project's own package/catalog validators pass. Existing supported metadata was preserved.

## Ownership and delivery

Repository: `nibelung-vault/agents`, immutable ID 1331194261. Session: `learning-clarity-0701fdefcc95`; independent clone and owned branch from base `7f96dce28d4f6e0052913bded043e4c612b54600`. Writes and checks ran through the session runner. New exports use a unique directory under the canonical Learning Protocol output; earlier guides and learner state are preserved. Local integration has a separate exact-SHA receipt; no remote push or provider activation is part of this task.
