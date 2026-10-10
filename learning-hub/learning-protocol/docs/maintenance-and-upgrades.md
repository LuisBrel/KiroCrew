# Maintenance and Upgrades

## Package changes

1. Back up active workspaces and installed skills.
2. Review `CHANGELOG.md` and version differences.
3. Validate the new package in isolation.
4. Install skills with `--force` only after backups are confirmed.
5. Re-run workspace validation and a representative session.
6. Preserve custom local skills in separate folders or version control.

## `book-to-skill` changes

- keep your installed upstream tag until the new one is reviewed
- inspect upstream release notes, dependencies, and security changes
- install into a test Skills root first
- run extractor checks without automatic dependency installation
- audit generated output before use

## Source/course edition changes

1. retain the old source skill and manifest
2. generate/audit the new skill
3. run `diff_source_skills.py`
4. review removed/renamed locators and changed concepts
5. preserve stable topic IDs where semantics match
6. set changed topics `review_required`
7. rebuild affected assessments and RAG chunks
8. run targeted diagnostics rather than resetting all progress

## Schema evolution

The current schemas use `schema_version: 1.0`. Before a breaking schema update, add a tested migration script and retain an immutable pre-migration backup. Never coerce invalid historical data silently.

## Regression discipline

Every material defect should produce at least one of:

- unit test
- benchmark case
- validator rule
- source conflict record
- skill trigger evaluation

Run `scripts/smoke_test.py` before packaging.
