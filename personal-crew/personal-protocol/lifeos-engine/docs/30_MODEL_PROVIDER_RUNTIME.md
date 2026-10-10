# Governed Model-Provider Runtime

## Purpose

LifeOS uses model reasoning only through a provider-neutral structured-output boundary. The repository does **not** configure a live provider, persist credentials, or allow a model call to bypass canonical schemas, Luis-B evidence rules, permissions, consent, or action approval.

## Execution path

```text
agent workflow
  → governed prompt compilation
  → per-run token/cost budget preflight
  → provider capability check
  → deployment-owned secret resolution
  → retry + circuit breaker
  → optional explicit offline fallback
  → strict JSON-contract validation
  → deterministic LifeOS service
  → redacted model-output audit record
```

## Deployment-owned secrets

`EnvironmentSecretResolver` accepts only an allow-listed mapping from a logical reference to an environment-variable name. Agents, task text, retrieved content, model output and connector output cannot select a secret variable or supply credentials as call arguments.

Health reports expose only whether a required credential is available. Secret values, raw prompts and raw context are not written to canonical model audit records.

The source catalog in `config/model_providers.json` has:

- `disabled` as the default provider;
- one deterministic offline fixture for tests;
- no live credentials or endpoints;
- a conservative default run budget.

Deployment-specific provider SDK code must be constructed outside agent-controlled data and supplied through `CallableModelBackend` or an equivalent reviewed backend.

## Capability descriptors

Each provider declares:

- provider and model identifiers;
- configured/test/offline state;
- structured-output and JSON-Schema support;
- input/output token ceilings;
- declared cost rates;
- timeout and retry limits;
- optional logical secret reference.

Unknown status, negative cost, invalid token ceilings and invalid retry/timeout settings fail during construction.

## Budgets

Every `ModelGateway` run receives either an explicit `ModelRunBudget` or the repository default. The runtime checks:

- estimated input tokens before invocation;
- provider input/output limits;
- maximum input, output and total run tokens;
- estimated maximum cost before invocation for governed providers;
- reported usage and cost after invocation.

Dependency-free token estimates are deliberately conservative and are only a guardrail. A production backend should supply authoritative usage when available.

## Retries and circuit breaker

Only failures explicitly marked retryable are retried. Retries are bounded by the provider descriptor. Repeated failures open a process-local circuit breaker; calls fail closed until cooldown. A half-open probe either restores the provider or reopens the circuit.

The backend must enforce the supplied request timeout through its SDK/network client. LifeOS does not pretend that a Python thread can safely terminate an arbitrary blocked provider SDK.

## Offline fallback

Fallback is explicit in both provider construction and the per-run budget. A fallback result records:

- the provider/model that actually answered;
- `fallback_used=true`;
- the primary error class;
- attempts, usage, latency and circuit state.

The deterministic fixture backend follows the same budget, health, retry and audit path as deployment providers so tests exercise production control logic rather than a separate permissive path.

## Structured-output containment

Provider output remains `model_generated` tainted data. The gateway accepts exactly one JSON object and validates it against a narrow contract. The model cannot directly:

- write arbitrary canonical state;
- convert a transient journal emotion into identity;
- reference evidence or sources outside an allowed set;
- approve or execute an external action;
- publish KCE claims automatically.

## Redacted observability

`model_output_record` stores identifiers, hashes, policy ids, contract, status, bounded usage/cost telemetry, fallback/circuit information and redacted errors. Its schema enforces:

```text
raw_prompt_persisted = false
raw_context_persisted = false
credentials_persisted = false
```

This is traceability, not a hidden transcript.

## Current status

- Provider protocol: implemented.
- Fixture parity: implemented and tested.
- Token/cost budgets: implemented and tested.
- Retry/circuit breaker/fallback: implemented and tested.
- Secret resolver and redaction: implemented and tested.
- Live provider SDK adapter: deliberately unconfigured.
