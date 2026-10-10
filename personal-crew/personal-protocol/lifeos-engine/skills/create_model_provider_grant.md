# Create Model Provider Grant

- **Status:** implemented

## Purpose

Create an explicit-user, agent-bound authorization for a reviewed live-model provider.

## Boundary

- Requires the explicit user principal.
- Binds one active agent to allowed providers, contracts, a sensitivity ceiling, expiry, request/rate limits, cost budget, and optional offline fallback.
- A configured provider or available API key is never sufficient authority.
- Stores no prompt, context, output, or credential.