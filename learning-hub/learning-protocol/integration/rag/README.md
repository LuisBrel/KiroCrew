# RAG Integration

Use `scripts/prepare_rag_corpus.py` to produce heading-aware NDJSON chunks. Feed the resulting records to your preferred embedding model/vector store.

## Recommended logical collections

`mathematics`, `statistics`, `programming`, `language`, `course`, `research`, `memory`, `bench`, and `projects`.

## Example

```bash
python3 scripts/prepare_rag_corpus.py   --input ~/AionLearning/sources   --input ~/.agents/skills/my-course/chapters   --output ~/AionLearning/indexes/course/corpus.ndjson   --index course   --authority official-course
```

## Retrieval policy

- retrieve official active-course material first
- use domain references second
- use current research when the question requires it
- use learner memory only for preferences, prior evidence, and misconceptions
- preserve source IDs/locators in generated answers
- do not let high vector similarity override source authority

The NDJSON format is compatible with a local Qwen embedding pipeline after you write/import the vector-store adapter of your choice.
