# Autobiographical Life Graph, Interpretation History, Correction, and Erasure

## Purpose

Luis-B needs a longitudinal model of a changing person, not a flat profile and not an indiscriminate transcript archive. The autobiographical life graph represents important life epochs, events, people, relationships, relationship events, places, contexts, and interpretations while preserving three distinctions:

```text
source evidence
    ≠
autobiographical record
    ≠
interpretation of that record
```

A record says that LifeOS has evidence for a bounded autobiographical entity or event. An interpretation says how the user, a historical source, or an agent currently understands it. Interpretations may change without rewriting what happened.

This package is part of the single unified LifeOS team centered on Luis-B. It does not create another personal model.

## Canonical graph objects

The canonical graph contains the following object types:

| Object | Purpose |
|---|---|
| `life_epoch` | A bounded period such as a school stage, residence period, career chapter, or recovery period. |
| `autobiographical_event` | An event or transition with explicit time precision, significance, evidence, and epistemic status. |
| `person` | A user-relevant person record. It stores only bounded relationship context, not an unrestricted dossier. |
| `relationship` | A typed relationship among one or more people, including its own temporal state. |
| `relationship_event` | An event specifically about a relationship, optionally linked to a broader autobiographical event. |
| `place` | A place record with an explicit location-detail scope. Exact location details are not required. |
| `context` | A bounded context such as school, household, community, team, organization, culture, or project. |
| `interpretation_record` | A source-linked interpretation of another graph object, with perspective, confidence, validity interval, and replacement history. |
| `life_graph_correction_request` | A stale-safe request to correct fields, annotate a record, or remove a non-derivation reference. |
| `erasure_request` | A previewed, state-bound request to erase one target or its derived lineage. |

Every autobiographical object requires source lineage. Accepted sources include explicit personal evidence, memories, calibration answers, selected conversation excerpts, journal proposals, and existing evidence-linked Luis-B claims. Raw unselected conversation, unreviewed research text, and unconstrained model output are not valid autobiographical sources.

## Epistemic and review states

Autobiographical records use explicit epistemic types:

```text
explicit   — directly supplied or confirmed by the user
observed   — supported by bounded behavioral/event evidence
inferred   — a hypothesis requiring cautious treatment
```

Review states are separate:

```text
proposed
confirmed
disputed
superseded
archived
```

User-created records are confirmed unless the user deliberately selects another valid state. Agent-created records remain `proposed`. A specialist cannot silently turn a hypothesis into biography.

## Temporal representation

The graph records event time separately from the time LifeOS learned or created the record. Time precision can be exact, day, month, year, range, approximate, or unknown. Missing precision is represented explicitly rather than invented.

Interpretations support:

- what the user thought at the time;
- what the user thinks now;
- what a historical record stated;
- a current reflective interpretation;
- a clearly labeled agent hypothesis.

A new interpretation may replace a previous interpretation while preserving the older record and closing its validity interval. This supports statements such as:

```text
At the time I understood the event as X.
Later I understood it as Y.
Both statements are historically relevant.
```

The underlying event is not destructively rewritten merely because its meaning changed.

## Reference edges versus derivation edges

The graph distinguishes ordinary references from derived lineage.

Non-derivation reference edges include:

```text
part_of_epoch
involves_person
occurred_at_place
has_context
concerns_relationship
relates_to_person
describes_event
```

Removing or erasing one reference object does not automatically erase every object that merely referred to it. For example, erasing a place record does not erase an otherwise independent life event.

Derivation edges include evidence support and generated interpretations/corrections. These may propagate invalidation or erasure because the dependent record would no longer have a valid source basis.

This distinction prevents both over-deletion and under-deletion.

## Privacy and sensitivity inheritance

A graph object cannot be less protected than its evidence or the protected records it references.

```text
result sensitivity = maximum(
    requested sensitivity,
    every source sensitivity,
    every referenced graph-record sensitivity
)

result privacy mode = maximum(
    requested privacy mode,
    every source privacy mode,
    every referenced graph-record privacy mode
)
```

This applies to relationships, events, relationship events, interpretations, epochs, people, places, and contexts. A relationship linked to a restricted person record cannot be stored as ordinary data merely because its textual evidence was ordinary.

Sealed objects are excluded from ambient life-graph dashboards, search, browser mutation, and ordinary history routes. Browser callers receive non-enumerating not-found behavior instead of confirmation that a sealed object exists.

## Model-assisted candidate extraction

A model can propose possible autobiographical candidates only through the strict `autobiographical_candidates` output contract.

The output must:

- use only source identifiers supplied in the request allow-list;
- use only existing related graph identifiers supplied in the request allow-list;
- identify every candidate as `observed` or `inferred`;
- state uncertainty and a bounded rationale;
- mark every candidate as requiring user confirmation;
- state that raw content was not persisted;
- state that no canonical write was performed.

The model call is verified to have created no graph, correction, or erasure object. Invented identifiers, unbounded raw excerpts, malformed output, or any claim of canonical mutation fail closed.

## Life-story intake sessions

A user may deliberately start a bounded life-story session. The user chooses a duration from 5 to 120 minutes and an optional focus area. LifeOS returns at most eight questions, approximately one question per five selected minutes.

Starting a session creates no biography. It does not silently persist answers, infer identity, or create people, places, events, or relationships. A later explicit answer/evidence workflow is required before canonical graph creation.

## Correction workflow

Correction is versioned and stale-safe:

```text
current object
    ↓
correction request captures version + payload SHA-256
    ↓
user reviews bounded proposed changes
    ↓
apply only if object version and hash still match
    ↓
new canonical version + audit receipt
```

The correction allow-list is object-type specific. Core lineage, object identifiers, security fields, creation timestamps, and arbitrary schema fields cannot be rewritten through a correction request.

Three correction actions are supported:

- `correct_fields` — version selected user-facing fields;
- `annotate` — create a separate interpretation rather than altering the record;
- `unlink_reference` — remove only an explicitly named non-derivation reference edge.

Stale requests fail closed so an older correction cannot overwrite a newer user decision.

## Erasure workflow

Erasure uses a mandatory preview and state-bound confirmation digest:

```text
target selection
    ↓
affected-lineage preview
    ↓
execution-allowed decision
    ↓
SHA-256 digest over current target/affected state
    ↓
explicit confirmation
    ↓
recompute and compare
    ↓
erase + audit receipt
```

Scopes are:

- `target_only` — allowed only when the target has no active derivation descendants;
- `derived_lineage` — invalidates the target and transitive derived objects while leaving unrelated reference-linked records intact.

Any version, status, target, or lineage change invalidates the preview digest. A stale preview cannot be executed. The resulting erasure request records affected identifiers, count, timestamps, reason, execution state, and failure information when applicable.

This graph-specific erasure complements the broader LifeOS deletion and tombstone system. It is not a claim that data can be erased from independent external services or prior external backups that LifeOS does not control.

User exports omit invalidated object payloads and retain only bounded tombstone
metadata. Internal version history remains available for audit and recovery
analysis; physical purge from the live database, SQLite free pages, and already
created backups remains an explicit operational follow-up rather than an
automatic consequence of logical erasure.

## Contradiction handling

Luis-B does not force changing values, preferences, memories, or interpretations into one timeless statement. Contradiction cases may be resolved by:

- temporal transition;
- contextual difference;
- preference selection;
- insufficient evidence;
- user correction.

Temporal and contextual resolutions preserve both claims and record the explanation. A chosen current preference may mark an incompatible claim contradicted without deleting its historical evidence.

## Control Center boundary

The loopback-only Control Center provides:

- a redacted life-graph overview;
- forms for epochs, people, relationships, relationship events, places, contexts, events, and interpretations;
- proposed-record confirmation;
- version and interpretation history;
- correction request and application;
- erasure preview, execution, and cancellation;
- contradiction-resolution controls;
- bounded life-story session initiation.

All browser writes use the existing explicit-user command boundary: encrypted state, bearer authentication, same-origin and CSRF checks, reauthentication, one-time confirmation, idempotency, strict schemas, and audit receipts. There is no generic model prompt, arbitrary skill, shell, network, or connector route.

## Validation boundary

The life-graph package is tested for:

- mandatory source lineage;
- agent proposal status;
- source and reference privacy inheritance;
- non-cascading reference semantics;
- source-lineage erasure propagation;
- temporal interpretation supersession;
- correction version/hash protection;
- erasure preview/digest protection;
- target-only descendant denial;
- sealed-record browser denial;
- bounded story sessions without biography creation;
- model candidate identifier allow-lists and no canonical writes;
- encrypted Control Center command lifecycles;
- graph history redaction;
- contradiction resolution.

## Deliberate limitations

The graph is an engineering foundation, not a complete autobiographical product. It still needs:

- richer timeline visualization and date uncertainty editing;
- duplicate-person and duplicate-place merge workflows;
- household/group and multi-context modeling;
- attachment/document ingestion with dedicated provenance review;
- recovery UX for partially remembered events;
- independent privacy, security, accessibility, localization, and usability evaluation;
- a controlled encrypted real-user pilot.

Until those gates are passed, the life graph remains an explicitly governed development feature rather than a claim that Luis-B completely represents the user’s life.
