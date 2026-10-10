# Claude / coding-agent entry point

Read these files before changing or operating the repository:

1. `README.md` and `ARCHITECTURE.md` for the unified system boundary.
2. `PIPELINE.md` for the source-to-mastery lifecycle.
3. `agents.md` and `docs/BUILD_AND_RELEASE.md` for canonical contracts and builds.
4. `docs/design/structured-reading-standard.md` and
   `docs/design/digestible-teaching-standard.md` for complete, non-repetitive teaching.
5. `.claude/commands/goal.md` for the course-factory command; `skills/` and
   `workflows/` for runtime teaching behavior.

Use `uv run --locked python aion.py ...` from the Learning Protocol root.
`python cli.py ...` remains a compatibility alias. The default output is one
unified Study_Guide.docx, including full worked solutions. Separate component
exports require an explicit user request.

Current reviewed `input/<course>/study_package.json` is the authoring truth.
Do not reconstruct it from historical course builders as a routine update.
Never infer mastery from generated content or change learner-source registrations
as part of a build. Learner evidence belongs to the governed workspace tools.

For this readability update, start with `docs/release/MAC-READABILITY-HANDOFF.md`.
It separates the committed source changes from the later local build and visual
acceptance; `docs/release/READABILITY-20260923.md` retains the validation history.
