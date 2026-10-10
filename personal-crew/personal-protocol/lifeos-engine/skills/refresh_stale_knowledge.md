# Refresh Stale Knowledge

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Propagate due/stale source verification into dependent claims, units and digests.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

Identifiers of affected verification, claim, unit and digest records with updated status.

## Failure behavior

Never silently leave a digest active when a dependency becomes stale, corrected, retracted or invalidated.
