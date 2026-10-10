# Record Transfer

- **Category:** knowledge
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Record and assess user-produced evidence for a transfer challenge.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A completed challenge plus linked capability assessment when evidence meets schema and rubric requirements.

## Failure behavior

Reject empty, assistant-only or unrelated evidence. Approval is not automatic merely because the response sounds plausible.
