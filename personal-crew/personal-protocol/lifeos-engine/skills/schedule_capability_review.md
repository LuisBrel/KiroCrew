# Schedule Capability Review

- **Category:** knowledge
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Schedule retrieval, application, transfer or reconfirmation based on current capability evidence.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A review record with due time, purpose, target object and status.

## Failure behavior

Do not schedule from unsupported mastery assumptions; avoid notification overload and respect attention policy.
