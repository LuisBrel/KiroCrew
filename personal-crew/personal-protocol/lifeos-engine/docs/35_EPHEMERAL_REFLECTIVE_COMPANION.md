# Ephemeral Reflective Companion

## Purpose

Luis-B can serve as a journal mirror, reflective companion and practical
thought partner without treating every reflection as permanent identity data.
This implementation adds a governed, ephemeral reflection path over the model
contract boundary.

## Retention rule

A reflection request is session data by default. The raw text and generated
response are not written to canonical state, command receipts, model-run
records, traces, journals, personal evidence or Luis-B claims.

```text
raw reflection
  → deterministic safety screen
  → optional bounded Luis-B context
  → strict reflection-response contract
  → ephemeral browser result
  → no automatic persistence
```

Persisting a journal entry, selecting an excerpt, promoting evidence, or
confirming a Luis-B claim remains a separate explicit workflow.

## Modes

The current interface supports:

- `listen` — acknowledge without forcing analysis;
- `reflect` — organize and mirror what was stated;
- `perspective` — offer plausible alternative interpretations;
- `problem_solve` — clarify constraints, options and next actions;
- `pattern_check` — compare only with bounded, authorized Luis-B context;
- `challenge` — identify assumptions and contradictions carefully;
- `next_step` — focus on one small actionable step;
- `luis_b_view` — state what the current evidence-backed model suggests, with
  uncertainty.

Observations and inferences are structurally separate. Inferences carry a
confidence value. Temporary feelings are not identity traits.

## Wellbeing boundary

A deterministic, non-diagnostic screen runs before any model call. It classifies
the text into conservative safety levels without assigning a diagnosis. High
or imminent language bypasses ordinary model reflection and returns immediate,
location-neutral safety-oriented guidance.

LifeOS does not promise monitoring, contact third parties automatically, or
pretend to replace qualified professional care. Location-specific resources
must be resolved from current authoritative information at response time rather
than embedded as stale constants.

## Model containment

The model must return the strict `reflection_response` JSON contract. Unknown
fields, invalid modes, missing safety information, malformed confidence values,
or non-object output are rejected. Model output remains tainted proposal data.

The companion cannot directly:

- create a journal entry;
- create personal evidence;
- update Luis-B;
- diagnose a condition;
- execute a tool or connector;
- approve an action;
- retrieve sealed content.

A deterministic offline response is permitted only when fallback is explicitly
allowed. Contract, policy, provenance and safety violations are not concealed
by fallback.

## Context minimization

Luis-B context is optional, bounded by the calling role's access profile, and
limited to non-sealed content. The raw current reflection is not added to that
context as canonical evidence.

## Browser boundary

The Control Center sends reflection requests through the existing encrypted,
same-origin, CSRF-protected explicit-user command layer. The response is shown
with safe DOM text rendering and is not placed in browser storage. The stored
command receipt contains only bounded metadata and explicitly excludes the raw
reflection and generated response.

## Validation

Tests verify ephemeral retention, no identity or journal mutation, strict
contract validation, context limits, sealed-data exclusion, deterministic
fallback behavior, high/imminent safety bypass, receipt redaction and raw-marker
absence from canonical model/audit records.
