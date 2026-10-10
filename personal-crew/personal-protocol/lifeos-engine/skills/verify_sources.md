# Verify Sources

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create independent source-verification records covering identity, authority, methodological rigor, directness, independence, transparency, recency and applicability.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

One verification record per source, with overall score, certainty ceiling, integrity status, freshness horizon, limitations and verifier identity.

## Failure behavior

Block retracted/withdrawn material; mark unresolved status honestly; do not infer clinical-grade certainty from this cross-domain heuristic.
