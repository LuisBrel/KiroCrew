# Executable Runtime Foundation

## Canonical write path

Every persisted object passes through `SchemaRegistry` at the `LifeStore.put()` boundary. Unknown object types and schema-invalid payloads are rejected before any SQLite write. This makes schema validation a storage invariant rather than a convention followed only by high-level services.

## Privacy and retrieval

Canonical records carry both a sensitivity classification and a privacy mode. Ambient retrieval is controlled by agent access profiles. Sealed content is omitted from the search index and cannot be retrieved through ordinary agent consultation; the current runtime requires an explicit user retrieval operation.

## Luis-B evidence path

Luis-B claims require evidence identifiers. Evidence-to-claim edges are persisted, allowing downstream invalidation when source evidence is corrected or erased. Explicit statements, observations, inferences, predictions, and simulations remain distinct epistemic classes.

## IICS

The Identity Intake & Calibration System persists domain coverage, confidence, freshness, calibration debt, question queues, user suppression rules, sessions, and answer-to-evidence lineage. Question selection is priority-based and supports interruption-cost limits. `later`, `skip`, and `never ask` are persistent user controls.

## Journal pipeline

Raw journals are immutable-in-spirit evidence sources; processing creates separate semantic proposals. Proposals may represent events, facts, stated feelings, thoughts, concerns, goal signals, open questions, pattern hypotheses, or candidate actions. They do not become Luis-B identity claims automatically. Inferred proposals require explicit acceptance before becoming personal evidence. Memories inherit the strongest privacy and sensitivity of their sources.

## Contradiction and temporal change

`IdentityManager` creates explicit contradiction/supersession cases. Resolution can supersede a prior claim while retaining the historical record and linking to its replacement.

## Knowledge review

`ReviewScheduler` supplies a deterministic spaced-review foundation for knowledge retrieval, application, transfer, goals, memories, and identity reconfirmation. This is a scheduling primitive, not a claim that a fixed interval sequence is optimal for every learner.

## Actions

`ActionManager` stages actions but does not call external tools. A4/A5 external effects require explicit approval. A6/high-impact final actions are denied. Staged or approved actions have expirations so old context cannot be acted upon silently.

## Backup and portability

`BackupManager` uses SQLite's backup API, verifies `PRAGMA integrity_check`, computes SHA-256, and refuses restore when integrity or the expected checksum fails. JSONL export remains available for provider-independent portability.
