---
name: study-pack
description: Pointer and portable runtime only. Building a course from source files is the course-factory skill (skills/course-factory/SKILL.md); this folder keeps the path-first runtime that course-factory's portable route runs on a course folder outside learning-protocol/input.
---

# Study Pack (pointer)

Course building lives in one skill: **course-factory** (`../course-factory/SKILL.md`). It holds the pipeline, the
`course quality` scorecard, the quality rulebook, a playbook per course type, the golden examples and
the model-brief template. Read it for any new course, any study guide and any quality question.

This folder keeps only what that skill's portable route needs:

- `runtime/`: the path-first runtime (a generated mirror of `learning-protocol/tools/`, kept by
  `tools/sync_portable_visuals.py`; never edit it by hand);
- `scripts/validate_study_pack.py` and `tests/`: the runtime's own checks;
- `references/`: pointers into course-factory, plus `structured-reading.md`, a synced copy of
  `learning-protocol/docs/design/structured-reading-standard.md`.

The portable commands, with `SKILL_ROOT` set to this folder (full rules in
`../course-factory/references/portable-route.md`):

```bash
python "$SKILL_ROOT/runtime/cli.py" intake --input-dir "/path/to/course" --output-dir "/path/to/course/study_pack"
python "$SKILL_ROOT/runtime/cli.py" build --input-dir "/path/to/course" --output-dir "/path/to/course/study_pack" \
  --content "/path/to/course/study_pack/assets/study_package.json" --format html
```

Self-test of this package: `python "$SKILL_ROOT/scripts/validate_study_pack.py" --self-test`.
