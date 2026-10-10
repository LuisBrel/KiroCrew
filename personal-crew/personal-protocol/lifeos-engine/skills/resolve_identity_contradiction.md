# Resolve Identity Contradiction

- **Category:** memory
- **Action level:** A3
- **Risk:** high
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** true

## Purpose

Dispatcher command `resolve_identity_contradiction` — resolve Identity Contradiction. Requires: The caller must hold an active role grant. Autobiographical objects require canonical source lineage. Agent-created objects remain proposed; user confirmation is separate. Sealed records are not available through ambient or browser workflows. Produces: A schema-valid canonical object, redacted graph…

## Preconditions

The caller must hold an active role grant. Autobiographical objects require canonical source lineage. Agent-created objects remain proposed; user confirmation is separate. Sealed records are not available through ambient or browser workflows.

## Output

A schema-valid canonical object, redacted graph view, correction/erasure receipt, or bounded IICS session with provenance and audit metadata.

## Failure behavior

Fail closed on missing sources, stale previews, unsupported fields, sealed data, invalid graph references, absent explicit-user authorization, schema failures, or attempts to turn model output directly into biography.
