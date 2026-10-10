# Refresh Scholarly Status

- **Category:** research
- **Action level:** A1
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Fetch grant-scoped Crossref/Crossmark metadata and create a reviewable scholarly-status observation.

## Preconditions

The source has a DOI, the selected adapter is enabled, and the calling agent holds an active provider/domain research grant. Live access remains disabled by default.

## Output

A provenance-linked pending observation containing bounded update metadata and no raw response content.

## Failure behavior

The refresh cannot rewrite a source, claim, unit, digest, capability or Luis-B state. DOI mismatches and malformed metadata fail closed.
