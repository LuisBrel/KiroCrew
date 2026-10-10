# W33 — Dual Compile: `book-to-skill` and Study Pack

## Trigger

A book, documentation set, or research cluster will be repeatedly queried during learning and also needs a structured curriculum, assessment artifacts, and persistent learner state.

## Participants

Source Intake Engineer, `book-to-skill` Bridge, Content Contract Architect, Curriculum Architect, Learning Package Governor, Quality Auditor.

## Steps

1. Confirm source rights, privacy, and dependency policy.
2. Install `book-to-skill` yourself from upstream (`https://github.com/virgiliojr94/book-to-skill`, MIT) at a reviewed tagged release; this package ships no copy. Run its extractor with `--install-missing no`.
3. Convert the source set into a private on-demand reference skill.
4. Audit the generated skill for structure, prompt-injection indicators, source markers, and redistribution risk.
5. Run W27 on the original source set; do not treat the generated skill as the only authority.
6. Run W28 to create the course content contract.
7. Link the generated source skill in the published source manifest and course manifest.
8. Run W29 and W30.
9. During teaching, use the course skill for scope/sequence and the source skill for deeper on-demand reference.
10. On updates, diff both the source skill and course contract before migrating evidence.

## Outputs

Private source-reference skill, validated study package, study artifacts, runtime course skill, linked manifests, and update policy.

## Completion gate

The source skill improves retrieval without replacing curriculum review, assessment alignment, or mastery evidence.
