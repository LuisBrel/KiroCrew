# Continuous learning and external AI tutor handoff

Learning Protocol can use any external AI as a temporary tutor without making
chat history authoritative. The repository workspace remains the source of
truth.

## Loop

1. Seed the German and Python program roadmaps into an initialized workspace.
2. Generate a tutor start prompt from current state.
3. Study one bounded objective with any external AI.
4. Close the session with a strict JSON report.
5. Import it as an unconfirmed proposal.
6. Review and explicitly confirm accurate learner activity and evidence.
7. Regenerate the living roadmap/status document.

```bash
python scripts/tutor_handoff.py --workspace <ws> seed-programs
python scripts/tutor_handoff.py --workspace <ws> start-prompt --program german-a1-b2 --output <prompt.md>
python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json>
python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json> --confirm
python scripts/render_learning_dashboard.py --workspace <ws> --output-dir output/status
```

## Trust boundary

An external tutor report is untrusted input. Import is locked, hash-identified,
idempotent, learner-ID checked, program/topic-ID checked, and stored before it
is applied. Evidence IDs are deterministic, so a crash and retry cannot create
duplicates. Without `--confirm`, the report is stored only as a proposal.

Even after confirmation, the importer advances only ordinary learning/practice
status. It does not automatically mark transfer, delayed retention, or mastery.
Those gates remain governed by the existing evidence ladder.

## Artifacts

- `schemas/tutor-session-report.schema.json`: strict external report contract.
- `templates/external-tutor-start.md`: prompt-generation entrypoint.
- `templates/external-tutor-close.md`: close-session instruction.
- `scripts/tutor_handoff.py`: seed, prompt, template, and import commands.
- `scripts/render_learning_dashboard.py`: one clean living DOCX/Markdown status.
- `knowledge/maps/*.mmd`: editable map sources.


## Unified visual-guide output (2026-09-05)

The default learner output is one offline `Study_Guide.html` per course/program; a Word copy is an export (`--format docx` writes `Study_Guide.docx`). The glossary and notation precede lessons. Teaching, full worked examples, independent practice, assessment, separated hints/answers, revision, diagrams, graphs, concept maps and AI/voice tutor grounding belong in the same guide. Technical contracts, visual specifications, SVG/PNG assets, source manifests, verification logs and prior versions stay under `assets/`. Explicit legacy component exports remain compatibility tools, not the default delivery. See `docs/unified-visual-guides.md`.
