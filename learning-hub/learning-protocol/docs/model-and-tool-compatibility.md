# Model and Tool Compatibility

## Minimum host capabilities

- support for Agent Skills folders containing `SKILL.md`
- ability to configure assistant Rules
- access to a selected persistent workspace for stateful use

Agent Skills hosts support custom assistant Rules and configurable Skills paths. The package avoids relying on undocumented assistant-database formats.

## Backend selection

Use the strongest reliable tool-capable backend available for orchestration, curriculum construction, assessment, and source reconciliation. Smaller/local backends can teach focused units when the source and state are well structured, but should not be assumed to perform long-horizon planning or security review equally well.

## Degraded modes

| Missing capability | Degraded behavior |
|---|---|
| No filesystem writes | produce a session receipt for manual save; do not claim state was updated |
| No code execution | show reasoning and label calculations/code unverified; request later verification |
| No web/current research | rely only on supplied sources and state the freshness limit |
| No PDF/figure inspection | request extracted text or page images; do not infer unseen diagrams/tables |
| No vector store | use source-skill chapter loading and exact file search |
| No scheduler | generate due-review prompts and use external calendar/automation manually |

## Tool trust

Tools are independent checks, not authorities. Record inputs, versions, assumptions, and outputs. Validate source-derived commands before execution and keep permissions minimal.
