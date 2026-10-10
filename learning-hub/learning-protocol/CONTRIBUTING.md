# Contributing

## Design principles

- Preserve source provenance and distinguish required scope from enrichment.
- Keep assistant Rules compact and always-applicable.
- Keep each Agent Skill focused; place depth in `references/`, scripts, or assets.
- Never use self-report or content completion as mastery evidence.
- Add a regression test or benchmark for every material defect.
- Use stable IDs and explicit migrations for state changes.

## Adding a skill

1. Create `skills/<kebab-name>/SKILL.md`.
2. Use valid frontmatter with matching `name` and a trigger-rich `description`.
3. Keep the core procedure concise; add references for detailed templates.
4. Add routing to the relevant assistant(s), not every assistant by default.
5. Add at least two benchmark cases: a positive trigger and a confusing near-neighbor.
6. Run the smoke test.

## Adding a workflow

Use the format: trigger, participants, preconditions, ordered steps, outputs, stop/quality conditions, and state updates. Add it to `workflows/README.md`.

## Changing state or schemas

Do not make silent breaking changes. Add a migration, backup behavior, tests, and version notes. Historical evidence should remain auditable.
