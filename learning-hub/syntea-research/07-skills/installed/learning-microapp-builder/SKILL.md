---
name: learning-microapp-builder
description: Build sandboxed learning microapps with versioned manifests, typed tools, RPC, restoration state, and lazy-loaded focused interfaces.
---

# Learning Microapp Builder

Use this skill when adding a coursebook, quiz, progress, audio, document, or
other specialized learning surface to a conversational learning product.

## Architecture defaults

- Sandboxed iframe or equivalent isolation for every microapp.
- Versioned manifest and typed tool schemas.
- Lazy-load app code on first use.
- Per-app capability token scoped to learner, course, thread, and API.
- Parent-mediated network access where feasible.
- Stable restoration-point schema and migration version.
- Explicit RPC call IDs, timeout, cancellation, and idempotency.

## Required integration

1. Define the learner job and app boundary.
2. Declare tools with exact trigger and non-trigger descriptions.
3. Define host/app messages and reject malformed payloads.
4. Persist only non-secret, versioned UI state.
5. Add visible loading, empty, error, unauthorized, and timeout states.
6. Verify actual panel visibility after restoration.
7. Add keyboard, 320 px mobile, zoom, and screen-reader paths.
8. Add bundle budget and load telemetry.

Read [references/contract.md](references/contract.md) before defining a manifest
or bridge implementation.

Never treat same-realm custom-element mounting as a security boundary for
untrusted app code.
