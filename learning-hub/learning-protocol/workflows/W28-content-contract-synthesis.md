# W28 — Content Contract Synthesis

## Trigger

W27 passed and the complete source corpus must become a structured `study_package.json`.

## Participants

Content Contract Architect, relevant domain professor, Assessment Engineer, Verification Engineer, Quality Auditor.

Read `docs/design/digestible-teaching-standard.md` and apply it to the synthesis job.

Apply `docs/design/teaching-asset-selection.md` during authoring: inspect available course assets, reuse or adapt where suitable, and create a supported new explanation where needed. Carry provenance and review needs into the artifact handoff.

## Steps

1. Read `COURSE_PROJECT.md`, intake manifest, corpus, and source conflict register.
2. Confirm official hierarchy and `course_type`.
3. Build the top-level metadata, usage instructions, glossary grouped by unit, assessment contract, and all units.
4. Author every official section with source-grounded teaching depth and recall answers. Use question → direct answer → why → concrete example → independent check; retain diagnostic independence.
5. Apply the course-type adapter:
   - procedural: recognition, methods, formula/procedure, 1/2/3 example ladder, practice, verification;
   - hybrid: concept-first plus representative verified applications;
   - conceptual: mechanisms, comparisons, evidence, cases, retrieval, transfer;
   - language: CEFR can-do, vocabulary, paradigms, pronunciation, dialogues, four-skill practice.
6. Add assessment alignment without invented weights or frequency.
7. Verify calculations, symbolic work, code, and data.
8. Run schema/content validation.
9. Repair all blocker/high findings.
10. Freeze the validated contract hash for artifact generation.

## Outputs

Validated `study_package.json`, validation report, source/completeness matrix, verification evidence, and residual limitation note.

## Completion gate

Official scope is complete, every section is source-referenced, every practice/recall and visual item has an explanatory answer, complete unit routes are retained, and course-type gates pass.

For any video asset, obey `docs/learning-media/VIDEO_MODEL_ONLY.md`: video-model character/scene/concept footage only, no hand/script drawing fallback, exact overlays separate, and causal/content review before acceptance. An unavailable model route is reported unavailable.
