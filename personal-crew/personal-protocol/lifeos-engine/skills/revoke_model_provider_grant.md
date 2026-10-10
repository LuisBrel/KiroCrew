# Revoke Model Provider Grant

- **Status:** implemented

## Purpose

Immediately revoke an existing live-model authorization.

## Boundary

- Requires the explicit user principal.
- Does not erase historical redacted audit or reservation records.
- Revocation is observed again at reservation time before any network call.