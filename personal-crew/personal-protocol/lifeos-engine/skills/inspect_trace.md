# Inspect Trace

- **Category:** core
- **Action level:** A1
- **Risk:** low
- **Status:** unavailable (compatibility alias)
- **External effect:** false

## Purpose

Compatibility name for the governed `inspect_traces` capability. This legacy
singular identifier is retained in the catalog so older plans remain
understandable, but it has no executable handler in this release.

## Replacement

Use `inspect_traces`, which applies the caller's role grant, privacy ceiling,
schema validation, and redaction rules before returning trace summaries.

## Failure behavior

Dispatch through `inspect_trace` fails closed. It must not be treated as an
alias that bypasses the canonical skill's authorization or audit path.
