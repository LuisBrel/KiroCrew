# Inspect Model Provider Grants

- **Category:** model

- **Status:** implemented

## Purpose

Inspect redacted live-model grants and conservative request reservations.

## Boundary

- Returns metadata only; it never exposes prompts, context, outputs, or credentials.
- Does not create, expand, or revive a grant.
- Sealed Luis-B content remains outside this view.