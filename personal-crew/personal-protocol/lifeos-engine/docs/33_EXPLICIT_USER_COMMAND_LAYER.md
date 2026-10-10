# Explicit-User Command Layer

## Purpose

The LifeOS Control Center remains read-only by default. An opt-in command mode
exposes a deliberately narrow set of local, deterministic user operations. It
is not a generic agent dispatcher and contains no connector-execution route.

## Required boundary

Command mode starts only when all of the following are true:

- the server is bound to loopback;
- the canonical store is the verified encrypted backend;
- a separate deployment-owned reauthentication secret is supplied by
environment-variable reference;
- command mode is explicitly enabled;
- bearer authentication, exact same-origin validation, CSRF validation, and
  request-contract validation all succeed.

The default Control Center behavior remains read-only.

## Protocol

```text
explicit user request
  → bearer authentication
  → exact Host + Origin check
  → CSRF token check
  → short-lived reauthentication
  → command schema validation
  → prepare exact command digest
  → one-time confirmation token
  → commit with idempotency key
  → deterministic local service
  → two-phase command receipt
```

Tokens are process-local and time-limited. A confirmation token is bound to the
exact canonical digest of one command and is consumed once.

## Supported command allow-list

The current command contracts cover:

- journal entry creation;
- IICS answer submission;
- Luis-B claim confirmation;
- Luis-B correction requests;
- goal creation;
- task creation and update;
- consent grant and revocation;
- staged-action approval or denial.

Unknown commands fail closed. There is no route that accepts an arbitrary skill
identifier, tool name, shell command, URL, connector request, or agent prompt.

## Idempotency and crash ambiguity

Every committed request requires an idempotency key. LifeOS stores only its
SHA-256 digest. Reusing the same key with the same command returns the prior
receipt; using it for a different command is rejected.

Receipts move through `executing` and then `succeeded` or `failed`. If a process
fails after an operation becomes ambiguous, the existing receipt prevents
automatic duplicate execution and requires reconciliation.

Receipts exclude raw command text and record that connector execution is
false.

## High-impact and sensitive-data controls

- Sealed objects cannot be modified through the browser command layer.
- A4/A5 staged actions still require explicit user approval.
- A6 high-impact actions can never be approved.
- Approval changes staged state only; it does not execute a connector.
- The command layer cannot bypass Luis-B evidence or confirmation rules.
- Raw reauthentication secrets, CSRF tokens, confirmation tokens, and bearer
  tokens are not persisted to canonical state.

## Browser security

Mutation endpoints are limited to:

```text
POST /api/v1/auth/reauth
POST /api/v1/commands/prepare
POST /api/v1/commands/commit
```

All other mutation routes return a read-only or not-found response. Requests
must be JSON objects and are bounded to 256 KiB. CORS is not enabled; request
logging and external telemetry remain disabled.

## Activation

```bash
export LIFEOS_DB_PASSPHRASE='deployment-owned database secret'
export LIFEOS_CONTROL_REAUTH_SECRET='separate reauthentication secret'
lifeos \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  control-center \
  --host 127.0.0.1 \
  --port 0 \
  --enable-commands \
  --reauth-secret-env LIFEOS_CONTROL_REAUTH_SECRET
```

The consumer shell now exposes encrypted onboarding, calibration,
diary/reflection, goals/tasks, plans/reviews, KCE, research grants, privacy,
action, and health surfaces. It remains a local engineering interface pending
independent accessibility, usability, localization, and security review. See
`34_ENCRYPTED_ONBOARDING_AND_READ_ONLY_RESEARCH.md` and
`35_EPHEMERAL_REFLECTIVE_COMPANION.md`.
