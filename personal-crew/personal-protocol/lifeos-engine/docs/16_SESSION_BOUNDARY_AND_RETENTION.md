# Conversational Session Boundary

## Purpose

LifeOS conversations may contain raw thoughts, temporary emotions, model-generated suggestions, private disclosures, and statements that the user does not intend to make permanent. The session boundary prevents ordinary conversation from silently becoming Luis-B identity data.

## Invariants

1. Raw turns are transient and held only in the active process/session buffer.
2. LifeOS has no supported `retain all raw turns` mode.
3. Persistence requires explicit selection by the user.
4. Selection and identity-evidence promotion are separate approvals.
5. Assistant, tool, or system text is model-tainted and cannot become direct user evidence.
6. Mixed user/model excerpts may be retained as conversational context but cannot be promoted as explicit user claims.
7. Closing or expiring a session destroys all unselected raw text.
8. A retained excerpt preserves source fingerprints, roles, time, reason, and model-taint status.
9. Luis-B updates still pass through provenance, confidence, contradiction, sensitivity, and curator controls.

## Retention modes

| Mode | Canonical persistence |
|---|---|
| `none` | Nothing from the session |
| `selected` | Only excerpts explicitly selected by the user |

The absence of a full-transcript mode is intentional. A future deployment may support encrypted user-controlled transcript archives as a separate product surface, but those archives must not automatically feed Luis-B.

## Promotion sequence

```text
raw user turn (ephemeral)
        ↓ explicit selection
selected excerpt (context record)
        ↓ separate explicit promotion
personal-evidence proposal
        ↓ Luis-B Curator checks
versioned Luis-B claim, or rejection/uncertain state
```

## Failure behavior

On process termination, expiration, retention disagreement, missing authorization, unknown role, or storage failure, LifeOS destroys or retains only already-authorized selected records. It does not widen retention to avoid data loss.
