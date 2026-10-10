# Inspect Calendar Grants

- **Category:** calendar
- **Action level:** A1
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** true

## Purpose

Dispatcher command `calendar_grants` — execute `calendar_grants`. Requires: The calling role must hold the skill grant. Calendar reads additionally require an active agent-bound calendar grant, an allowed provider, an allowed calendar, bounded time/result budgets, and a permitted detail level. Produces: Ephemeral, provenance-bearing, tainted calendar data or redacted connector metadata. Raw pro…

## Preconditions

The calling role must hold the skill grant. Calendar reads additionally require an active agent-bound calendar grant, an allowed provider, an allowed calendar, bounded time/result budgets, and a permitted detail level.

## Output

Ephemeral, provenance-bearing, tainted calendar data or redacted connector metadata. Raw provider responses, credentials, calendar identifiers in audit, and event content are not persisted.

## Failure behavior

Fail closed on missing or revoked grants, agent mismatch, expiry, scope mismatch, detail excess, time-window excess, rate/cost/byte limits, malformed provider data, unavailable credentials or disabled networking. No calendar write path exists.
