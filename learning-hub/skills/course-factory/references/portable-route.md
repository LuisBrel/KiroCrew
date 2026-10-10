# Portable route: a course folder outside learning-protocol

The factory (`aion course factory`) builds courses that live in `learning-protocol/input/<slug>/`.
For a course folder anywhere else, the portable runtime under `learning-hub/skills/study-pack/runtime/`
runs the same intake, validator and renderer on explicit paths. The contract rules are the same:
[quality-rulebook.md](quality-rulebook.md), the playbooks and [model-brief.md](model-brief.md).
Merged here from the former study-pack skill (R17).

## Rules

- The source folder is read-only during intake, validation and build. Transcription is the one
  exception: transcripts are written beside their media.
- Default output: `<course-folder>/study_pack/`. Reader-facing files at its root, everything technical
  under `assets/` (`intake/manifest.json`, `intake/corpus.md`, `study_package.json`, reports, visuals,
  render evidence). Reject an output path inside a source file; never overwrite a source.
- An output folder that already holds a run is preserved: use a new output folder.
- Exclude prior outputs, caches and generated folders from synthesis.
- The runtime's `runtime/tools/` is a generated mirror of `learning-protocol/tools/`; never edit it by
  hand (`tools/sync_portable_visuals.py --apply` refreshes it, `--check` must report no drift).

## Commands

Set `SKILL_ROOT` to `learning-hub/skills/study-pack`. Install the runtime's pinned dependencies into
a virtual environment outside the skill folder (never `sudo`, `--break-system-packages` or a global
pip install), then:

```bash
python "$SKILL_ROOT/runtime/cli.py" bootstrap --input-dir "/path/to/course" --name "Course name"
python "$SKILL_ROOT/runtime/cli.py" intake --input-dir "/path/to/course" --output-dir "/path/to/course/study_pack"
python "$SKILL_ROOT/runtime/cli.py" validate --input-dir "/path/to/course" --output-dir "/path/to/course/study_pack"
python "$SKILL_ROOT/runtime/cli.py" build --input-dir "/path/to/course" --output-dir "/path/to/course/study_pack" \
  --content "/path/to/course/study_pack/assets/study_package.json" --format html
```

Always pass `--format html`: it writes the offline, coverage-gated `Study_Guide.html` (standard library
only), the one maintained guide format. Without it the runtime falls back to `Study_Guide.docx`, an
older export that is not maintained; do not use it. The six factory
gates and `course quality` run only inside learning-protocol: to score a portable course, copy its
folder into `input/<slug>/` (or point `UNIVERSITY_ROOT` at a checkout holding it) and run
`python aion.py course quality <slug>`.

## Boundaries

- Do not synthesize from filename matching or partial extraction; an unread source is reported, not
  filled in.
- Do not put internal paths, pseudo-LaTeX or verification details into reader-facing text.
- The pack is incomplete until validation passes and the scorecard has run.
