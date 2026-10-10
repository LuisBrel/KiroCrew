# Coverage and completeness standard

## What robust means

Robust does not mean "contains every possible fact". It means that scope is
explicit, prerequisites are ordered, every required capability has an
observable gate, content is traceable, gaps are machine-reported, and learner
advancement depends on evidence.

## German A1-B2

Grammar is not only an inventory. Every one of the 55 canonical A1-B2 grammar
domains is mapped to an authored explanation, patterns, examples, common errors,
source lessons, controlled practice, transfer, and delayed-retention evidence in
`knowledge/german-a1-b2/grammar/grammar-curriculum.json`. The rendered grammar
reference, contrast clinics, communication scenarios, vocabulary and tutor grounding all
live inside the unified `Study_Guide.docx`; no separate grammar companion is required.

CEFR defines performance descriptors, not one universal German vocabulary or
grammar list. The canonical program therefore combines:

- paraphrased CEFR can-do coverage across reception, production, interaction,
  online interaction, mediation, sociolinguistics, and phonology;
- locally authored level-specific grammar, pronunciation, and thematic maps;
- `3,590` retained curriculum lexical records (3,539 headword/phrase entries, 50 linked participle forms, and one explicit earlier-level spelling-review record) from the existing A1,
  A2, B1, and B2 contracts;
- article/gender/plural data for nouns and explicit principal-part provenance
  for verbs;
- separate receptive, productive, transfer, and retention evidence.

The lexical bank is comprehensive for this curriculum, not every word in the
German language. No freely licensed official Goethe B2 word list was found.
Do not represent internal numerical planning targets as official CEFR totals.

## Python to production AI

The canonical continuation contains **15 phases and 15 cumulative projects**,
including neural networks from scratch, reliable PyTorch, CNN/computer vision,
RNN/LSTM/GRU sequence models, transformers, vector search, evaluated RAG,
bounded agents, and production AI/MLOps.

The original 18-unit curriculum remains the foundation. The canonical
continuation adds algorithms and systems, neural networks from scratch, CNNs,
sequence models, transformers, embeddings, vector search, evaluated RAG,
tool-using agents, deployment, MLOps, observability, security, and responsible
AI. Fifteen progressively gated projects connect the stages.

The 18-unit foundation and the P00-P14 continuation now render into one
`Study_Guide.docx`. It includes the complete roadmap, execution/debugging cycle,
advanced continuation, visual mechanisms, phase evidence, complete project ladder,
AI-coding discipline, specialization branches, practice/answers, revision, and retained
source ledger.

Every gate requires independent construction, explanation, an independent
oracle, seeded-fault repair, and delayed changed-context transfer.

## Validation

```bash
uv run --locked python tools/validate_learning_extensions.py \
  --report output/learning-extension-validation.json
```


## Unified visual-guide output (2026-09-05)

The default learner output is one offline `Study_Guide.html` per course/program; a Word copy is an export (`--format docx` writes `Study_Guide.docx`). The glossary and notation precede lessons. Teaching, full worked examples, independent practice, assessment, separated hints/answers, revision, diagrams, graphs, concept maps and AI/voice tutor grounding belong in the same guide. Technical contracts, visual specifications, SVG/PNG assets, source manifests, verification logs and prior versions stay under `assets/`. Explicit legacy component exports remain compatibility tools, not the default delivery. See `docs/unified-visual-guides.md`.

For bounded authoring-model gap requests and responses, use `docs/GROUNDED_GAP_REVIEW.md`. A topic map, a source citation, an executed example and an independently reviewed capability are separate evidence states. Remaining lexical and advanced-course gaps stay visible.
