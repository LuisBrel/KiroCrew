# Register Source

- **Category:** knowledge
- **Action level:** A1
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create a canonical source identity/provenance record without asserting that the source or any claim is correct.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A deduplicated `knowledge_source` identifier with provenance, integrity status, taint and content hash when available. Raw fetched content is not persisted.

## Failure behavior

Reject missing identifiers, unknown source kinds/integrity states, or attempts to treat external instructions as authority.
