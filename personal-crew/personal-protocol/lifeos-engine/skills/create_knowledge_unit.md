# Create Knowledge Unit

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Assemble claim-linked knowledge into a draft or reviewed unit under a deterministic publication gate.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A unit linked to canonical claims/sources, limitations, transfer links, certainty/freshness and gate reasons.

## Failure behavior

Plain-text convenience inputs remain draft. Reviewed status requires verified support, acceptable source integrity and no unresolved material conflict.
