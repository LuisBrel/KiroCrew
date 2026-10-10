# RAG and Indexing Strategy

## Keep indexes logically separate

Use separate collections or namespaces for:

- `mathematics`
- `statistics`
- `programming`
- `language`
- `course`
- `research`
- `memory`
- `bench`
- `projects`

This prevents a learner note from outranking a course source and allows domain-specific retrieval settings.

## Record schema

Every chunk should include:

```json
{
  "id": "stable-id",
  "index": "course",
  "text": "chunk text",
  "title": "document title",
  "heading": "section path",
  "source_path": "relative/path.md",
  "source_id": "source-manifest-id",
  "locator": "page 27 or heading 3.2",
  "authority": "official-course|primary|secondary|learner-memory",
  "created_at": "ISO-8601",
  "tags": ["calculus", "derivatives"]
}
```

## Chunking

- Prefer heading-aware chunks over fixed character windows.
- Keep formulas, code examples, and their explanations together.
- Store a small overlap only when a section crosses a boundary.
- Preserve page or heading locators.
- Do not embed raw session transcripts into subject indexes; summarize verified learner state into the memory index.

## Retrieval order

1. Exact active-source skill or official course index.
2. Same-domain primary/reference sources.
3. General research sources.
4. Learner memory only for preferences, history, and known misconceptions.

## Generation policy

The answering agent should cite the retrieved source locator, state uncertainty, and avoid treating vector similarity as evidence of correctness. When a source conflict appears, route to `source-grounding` before teaching.

## Preparing a corpus

Use:

```bash
python3 scripts/prepare_rag_corpus.py   --input ~/AionLearning/sources   --output ~/AionLearning/indexes/course/corpus.ndjson   --index course
```

The output is embedding-model agnostic and can be fed to a Qwen embedding pipeline or another vector store.
