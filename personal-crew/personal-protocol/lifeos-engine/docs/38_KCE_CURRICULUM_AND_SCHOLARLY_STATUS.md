# KCE Curriculum and Scholarly-Status Governance

## Purpose

This package turns reviewed KCE material into a bounded longitudinal curriculum and adds a conservative DOI-status observation boundary. It does not equate available knowledge with human learning, and it does not permit external metadata to silently rewrite the knowledge graph.

## Curriculum model

A curriculum is a directed acyclic graph of learning nodes. Every node references an active reviewed digest or active learning objective and defines:

- topic and target demonstrated-capability level;
- prerequisite nodes;
- explicit rationale and priority;
- estimated time;
- evidence-backed completion state.

The valid operational states are:

```text
blocked
available
in progress
completed
paused
retired
```

Completion requires a canonical capability state whose user-produced evidence reaches the node's target level. Reading a digest, seeing an explanation, or receiving model output cannot complete a node.

The dashboard exposes states and next actions rather than percentages, streaks, leaderboards, or an overall score. The review queue obeys the active curriculum's configured item and time limits exactly. An item larger than the remaining budget is omitted rather than forcing an overrun.

## Personalized digest selection

Digest recommendations are selected from the highest demonstrated level:

```text
unseen / exposed       → foundation
recognizes / recalls   → retrieval
explains / guided use  → application
independent use        → transfer
transfer or higher     → teach, derive, or build
```

Stale knowledge bypasses ordinary learning recommendations and requests source reverification. Source confidence, limitations, uncertainty, and unresolved conflicts remain visible.

## Scholarly-status observation boundary

Scholarly-status providers are disabled by default. A refresh requires the existing research grant system and creates a pending `scholarly_status_observation`; it does not change the source, claims, knowledge units, digests, or capability history.

LifeOS distinguishes relationship direction:

```text
updated-by / is-…-by
    → another record updates the queried work
    → direct status signal, still pending human review

update-to
    → queried record may be an update notice for another work
    → preserved as an ambiguous relationship
    → never silently applied to the queried record
```

This separation prevents a retraction notice from being misclassified as itself retracted.

## Fail-closed review rules

Only the `source_verifier` role may review or apply an observation, including through direct service calls. Application is rejected when:

- the observation is unknown or ambiguous;
- absence of reported updates is being used to promote an unknown source to current;
- the proposed status is less severe than a prior canonical warning;
- the observation is no longer pending;
- the source or DOI lineage is inconsistent.

Corrections, expressions of concern, withdrawals, and retractions can propagate through claim evidence, claims, knowledge units, and digests. Existing demonstrated-capability history is preserved but its supporting knowledge context is marked stale where appropriate.

## Crossref interpretation basis

Crossref registers post-publication notices as related records and exposes update metadata through the REST API. Current production examples use `updated-by` on an affected work, while `update-to` can describe the target of an update notice. Crossref metadata can also be incomplete or revised. LifeOS therefore treats these records as provenance-bearing observations, not automatic truth.

Reference material used during design:

- Crossref, *Registering updates*.
- Crossref, *Retraction Watch* and production REST API guidance.
- Crossref, *Version control, corrections, and retractions*.
- Crossref REST API documentation and community notes on relationship metadata.

## Executable evidence

- `runtime/curriculum.py`
- `runtime/scholarly_status.py`
- `schemas/knowledge_curriculum.schema.json`
- `schemas/curriculum_node.schema.json`
- `schemas/scholarly_status_observation.schema.json`
- `tests/test_kce_curriculum_dashboard.py`
- `tests/test_scholarly_status_refresh.py`
- `runtime/evaluation.py`
