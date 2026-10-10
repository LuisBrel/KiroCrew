# Verify Claim Support

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Record whether a verified source supports, opposes, qualifies or is unclear about one claim.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A `claim_evidence` record with source/claim/verification IDs, locator hash, directness, strength, independence group, rationale and no raw excerpt.

## Failure behavior

Reject missing verification, retracted/withdrawn sources, invalid locators or raw-excerpt persistence. Group correlated evidence to prevent double counting.
