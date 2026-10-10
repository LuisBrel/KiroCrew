# Create Digest

- **Category:** knowledge
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create a personalized learning package only from reviewed, current knowledge units.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A digest linked to objectives, retrieval prompts, application exercises, transfer challenges and review schedules.

## Failure behavior

Reject draft/stale units or open publication blockers. Digest creation never updates demonstrated capability.
