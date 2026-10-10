# Learning Protocol operating guide

This subtree owns source-to-mastery curricula, study artifacts, canonical
learning knowledge, learner state, sessions, evidence, reviews, and projects.

## Read first

Read `docs/design/document-output-standard.md` before changing any DOCX builder,
prompt, template, dashboard, or published learning document.

1. `README.md`
2. `docs/coverage-and-completeness.md`
3. `docs/continuous-learning.md`
4. `knowledge/README.md`
5. `integration/mcp-bindings.yaml`

Use the shared `$learning-protocol` router. `$study-pack` is the narrow portable
compatibility adapter for arbitrary folders that only need standalone study
documents.

For German A1-B2, use `knowledge/german-a1-b2/program.json`, the grammar/theme
inventory, and `knowledge/german-a1-b2/grammar/grammar-curriculum.json`. The
integrated grammar reference must cover every canonical grammar domain and must not present
CEFR as an exhaustive German grammar or vocabulary list.
Load all four `lexicon/*.jsonl` files. Do not claim that any finite
bank is every German word or an official CEFR vocabulary count.

For Python/AI, use `knowledge/python-zero-to-ai/program.json` and
`project-ladder.json`. The advanced endpoint includes neural networks from
scratch, transformers, embeddings, evaluated RAG, agents, and production AI.

For external tutoring, generate prompts and import reports through
`scripts/tutor_handoff.py`; never promote unconfirmed model evaluations. Render
the one living dashboard with `scripts/render_learning_dashboard.py`.

For online research, use built-in web search/browser tools. Do not use Ego Lite
unless the user explicitly requests it for that task.

MCP bindings are optional runtime boundaries. A declaration is not evidence
that an MCP is installed, enabled, authenticated, or operational.

## Validation

```bash
uv sync --locked
uv run --locked python scripts/check_build.py --reproduce
```

Before editing prose layout or adding practice, read `docs/design/annotated-reading-standard.md`. Do not equate source-preserving formatting with factual re-verification, or runnable toy studios with a production implementation.

For generation and main/release parity, read `docs/BUILD_AND_RELEASE.md` and `docs/design/illustrated-teaching-standard.md`. Build and review do not publish learner state.

## Claim evidence and model knowledge

Use [the model-knowledge and evidence policy](docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md). Model memory is useful for authoring, not proof. Source-only and authorized research expansion are separate modes. `research_sources.json` validation is metadata-only. The new claim ledger records exact targets, retained passages, review scope, inference and uncertainty; partial evidence remains visibly partial.

For new or changed courses, read `docs/GROUNDED_GAP_REVIEW.md`. The build produces a bounded source/evidence-bound model-review packet. The host reviews omissions and proposes changes; it must not certify its own suggestions, invoke unapproved providers or mutate learner state. Use `validate-response`, then the ordinary authoring and evidence checks.

## Local file ownership

Always follow [the repository-local artifact policy](docs/LOCAL_ARTIFACTS.md). Keep learning exports, logs, screenshots, staging and old editions inside `learning-protocol/output/`. Do not place them on the Desktop or outside the owner unless the user explicitly requests a destination. New exports default to `output/exports/`. Preserve personal copies and source originals; local placement does not authorize a Git upload.

## Storage and history budget

Run the tracked-source budget check in the common validation command before committing. Keep generated files and backups ignored; apply bounded retention only to verified obsolete caches. Preserve unique sources, personal progress and review evidence. Never use a history rewrite or force-push as routine cleanup. See `docs/STORAGE_BUDGET.md`.

## Owner rule: model-generated animation only

For all character, scene and animated concept video, read `docs/learning-media/VIDEO_MODEL_ONLY.md`. Never use hand/script drawing, SVG/canvas puppets or deterministic scene animation as a fallback. Exact overlays and static mathematical representations are separate. The prior local drawing-video routes are retired; an unavailable model route must report unavailable. This owner decision overrides older skill/workflow suggestions.
