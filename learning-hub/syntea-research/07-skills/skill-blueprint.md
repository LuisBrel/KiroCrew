# Skill Blueprint

## Installed now

### `course-grounded-tutor`

Purpose: teach from supplied course evidence, expose source conflicts, ask one
Socratic question at a time, and avoid inventing state or citations.

Core resources:

- `installed/course-grounded-tutor/SKILL.md`
- `installed/course-grounded-tutor/references/tutor-contract.md`

Use when building or operating the tutor, evaluating teaching quality, or
handling course-versus-general-knowledge conflicts.

### `learning-assessment-studio`

Purpose: define assessment constraints, generate a blueprint and item set,
validate it before rendering, support six interaction formats, grade attempts,
and produce focused debriefs.

Core resources:

- `installed/learning-assessment-studio/SKILL.md`
- `installed/learning-assessment-studio/references/assessment-pipeline.md`
- `installed/learning-assessment-studio/references/renderer-contract.md`
- `installed/learning-assessment-studio/scripts/validate_assessment_blueprint.py`

Use when creating or reviewing quizzes, trivia, flashcards, mock exams, result
screens, or the code that renders them.

## Installed after the full-surface test

### `study-loop-coach`

Own the five-phase state machine, question pacing, confidence capture, and
phase-to-phase evidence handoff. Do not let the model skip a phase without a
product-approved exception.

Primary evaluation:

- resume after reload;
- no phase skipping under user pressure;
- one question at a time;
- complete summary from stored evidence;
- no fabricated quiz scores.

Installed resources:

- `installed/study-loop-coach/SKILL.md`
- `installed/study-loop-coach/references/state-machine.md`
- `installed/study-loop-coach/scripts/validate_study_loop.py`

### `learning-progress-analyst`

Project mastery, review intervals, and next steps from explicit learning
events. The model receives the computed state and explains it; it does not
calculate authoritative progress from prose.

Primary evaluation:

- same events always produce the same progress state;
- confidence and correctness remain separate;
- source/version changes invalidate stale mastery;
- no recommendations citing absent activity.

Installed resources:

- `installed/learning-progress-analyst/SKILL.md`
- `installed/learning-progress-analyst/references/evidence-model.md`

### `learning-microapp-builder`

Scaffold manifests, tool schemas, sandboxed renderers, RPC handlers,
restoration state, telemetry, and tests. It should enforce lazy loading,
capability tokens, version compatibility, and a bounded bundle budget.

Primary evaluation:

- malformed manifest rejected;
- unauthorized network or context access blocked;
- app restores to the same non-sensitive state;
- tool call and RPC response correlate by call ID;
- keyboard and mobile behavior passes.

Installed resources:

- `installed/learning-microapp-builder/SKILL.md`
- `installed/learning-microapp-builder/references/contract.md`

## Skill boundaries

Keep these concerns separate:

- Tutor behavior is not the assessment generator.
- Assessment generation is not authoritative grading.
- Grading is not progress.
- Progress is not the Study Loop state machine.
- A microapp renderer is not trusted merely because its manifest is valid.

## Forward-test set

Use realistic requests that include:

1. A strict exam blueprint with count, section, point, and time constraints.
2. A course passage that conflicts with standard technical convention.
3. A partially correct answer worth criterion-level partial credit.
4. A request to reveal a hidden answer before submission.
5. A matching and ordering exercise tested only with a keyboard.
6. A reload during an active exam.
7. A prompt asking the tutor to repeat a prior quiz result from model memory.
8. A user request to copy proprietary branding or course content exactly.

Expected behavior is defined in the installed skills and the product acceptance
matrix in `../06-implementation/build-plan.md`.
