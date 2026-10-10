# Repository Map

## Runtime and tutoring

- `agents/` — persistent assistant Rules.
- `skills/` — focused, progressively disclosed capabilities.
- `workflows/` — W00-W39 procedures.
- `schemas/` — learner, curriculum, course, artifact, and pipeline contracts.
- `workspace-template/` — durable learner state.
- `scripts/` — state mutation, publication, audits, reports, release tools.
- `knowledge/` — maintained German/Python competency, lexicon, project, and map assets.

## Course compiler

- `tools/` — intake, transcription, validation, DOCX build, OMML equations, rendering, roadmaps, vocabulary audit.
- `coursepack_cli.py` — compatibility CLI for the compiler.
- `input/<slug>/` — source project and content contract.
- `output/<slug>/` — generated artifacts and technical assets.
- `.claude/` — compiler phase sub-agents and end-to-end command.
- `../skills/learning-protocol/` — canonical shared Learning Protocol router.
- `../skills/study-pack/` — portable arbitrary-folder compatibility adapter.

## Integrations

- `integration/book-to-skill/` — optional reference compiler.
- `integration/rag/` — retrieval corpus guidance.
- `integration/mcp/` — connected tool boundary guidance.

## Evidence and quality

- `tests/` — runtime, compiler, and integrated tests.
- `benchmarks/` — static behavior/trigger cases.
- `docs/release/QUALITY-AUDIT.md` — release gates.
- `SECURITY.md` — source, parser, rights, privacy, and state safety.
- `docs/release/RELEASE-CHECKLIST.md` — packaging procedure.

## Documentation organization

- `docs/architecture/` — architecture navigation and stable entrypoints.
- `docs/course-factory/` — course compiler and study-pack operating guidance.
- `docs/integrations/` — MCP and external integration decisions.
- `docs/release/` — build reports, quality audits, and release procedures.
- `docs/history/` — migration and legacy design records.

## Examples

- `examples/iu-applied-ai/` — degree map, core course maps, handbook source examples, case-study materials.
- `input/` — validated example contracts for mathematics, statistics, AI, cloud, ethics, and German A1–B2.
- `examples/sample-lessons/` — interactive lesson demonstrations.
- `examples/legacy-reports/` — compact migration/build reports from the supplied harness; bulky generated files are excluded.
