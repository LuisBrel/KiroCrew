# Evaluation Flow

```mermaid
flowchart LR
  Case[Versioned case] --> Runner[Deterministic runner]
  Runner --> Adapter[Mock/optional provider]
  Adapter --> Output[Artifacts/events]
  Output --> Graders[Schema/file/test/policy graders]
  Graders --> Score[Scorecard]
  Score --> Compare[Baseline regression]
  Compare --> Reports[JSON/Markdown/JUnit]
```
