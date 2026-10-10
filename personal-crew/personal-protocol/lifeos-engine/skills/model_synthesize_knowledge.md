# Model Synthesize Knowledge

- **Category:** knowledge
- **Action level:** A1
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Return a structured, ephemeral synthesis proposal from an allow-listed set of source records.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A schema-validated proposal with only authorized source IDs, claims, limitations, transfer links and confidence.

## Failure behavior

No canonical publication, source invention or capability update. Malformed/provenance-violating output fails closed and is not rescued through a weaker fallback.
