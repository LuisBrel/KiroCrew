# W31 — Full Source-to-Mastery Course Factory

## Trigger

The learner asks to turn a complete topic/course source set into a ready-to-use learning system.

## Participants

Learning Package Governor plus W27–W30 specialists and the relevant teaching faculty.

## Steps

1. Run W27 Course Intake and Authority.
2. Optionally run W33 Dual Compilation when repeated on-demand source reference will help.
3. Run W28 Content Contract Synthesis.
4. Run W29 Study Artifact Build and Visual QA.
5. Run W30 Publish Course to Learning Runtime.
6. Run W06 Diagnostic Placement.
7. Review the prerequisite graph and recalibrate effort ranges from learner evidence.
8. Start W08 Learn a Topic using the course-specific domain adapter.
9. Schedule W17 spaced reviews and W18 weekly replanning.
10. Commission W24 independent quality release review for major or high-stakes courses.

## Deterministic command

```bash
python aion.py course pipeline <slug> --workspace /path/to/AionLearning
```

When the content contract is absent, the command intentionally stops after producing the model synthesis job. Resume from validation after an agent authors the contract.

## Outputs

Complete learning package plus active learner state and first session objective.

## Completion gate

The course is source-grounded, validated, visually reviewed, published, diagnostically placed, and ready for evidence-gated teaching.
