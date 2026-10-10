# Run Life Story Session

- **Category:** iics
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** true

## Purpose

Start a bounded optional IICS session that asks explicit life-story questions without creating biography automatically.

## Preconditions

The caller must hold an active role grant. Autobiographical objects require canonical source lineage. Agent-created objects remain proposed; user confirmation is separate. Sealed records are not available through ambient or browser workflows.

## Output

A schema-valid canonical object, redacted graph view, correction/erasure receipt, or bounded IICS session with provenance and audit metadata.

## Failure behavior

Fail closed on missing sources, stale previews, unsupported fields, sealed data, invalid graph references, absent explicit-user authorization, schema failures, or attempts to turn model output directly into biography.
