# Reviewed Live-Model Adapter

## Purpose

LifeOS has a provider-neutral model gateway because model reasoning can help with bounded tasks such as journal interpretation, reflective responses, calibration-question proposals, autobiographical candidates, contradiction candidates, and knowledge-claim extraction. A live model is never a canonical authority. Its output remains tainted proposal data until a deterministic LifeOS service validates provenance, permissions, schema, state, and required user confirmation.

The default installation remains offline. The reviewed live transport is installed but disabled.

## Activation requires independent controls

A credential is not authorization. A live request can occur only when all of the following are true:

```text
authenticated encrypted canonical store
        +
deployment explicitly enables model networking
        +
deployment provides a reviewed provider activation
        +
deployment-owned external secret reference resolves
        +
explicit user-created grant is active
        +
grant belongs to the calling LifeOS agent
        +
provider, contract and sensitivity are inside the grant
        +
request/rate/cost/expiry limits permit the call
```

The source configuration contains no usable endpoint activation, current price declaration, or credential. The default provider is disabled and the deterministic fixture provider remains the only offline fallback.

## Provider boundary

The first reviewed transport targets the OpenAI Responses API through one exact endpoint:

```text
https://api.openai.com/v1/responses
```

The transport denies alternate hosts, paths, ports, schemes, URL credentials, query parameters, fragments, redirects, proxies, cookies, authentication forwarding, compressed responses, streaming, background execution, tool calls, and conversation continuation.

Destination handling is fail-closed:

- the hostname is resolved once;
- every returned address must be globally routable;
- a validated numeric address is selected and pinned for the TCP connection;
- TLS certificate and hostname verification remain bound to the original hostname;
- TLS 1.2 or newer is required;
- response status lines, headers, framing, chunks, trailers, media type and body size are bounded.

Only one `application/json` response media type is accepted. Ambiguous framing, conflicting lengths, malformed chunking, redirects and non-JSON responses are rejected.

## Storeless, tool-less structured request

Every request is constructed by LifeOS rather than by an agent. The request includes:

```json
{
  "store": false,
  "stream": false,
  "background": false,
  "text": {
    "format": {
      "type": "json_schema",
      "strict": true
    }
  }
}
```

No `tools`, prior response identifier, conversation identifier, arbitrary URL, file attachment, or provider-specific extension can be supplied through the LifeOS model skill.

`store: false` requests that the Responses API not retain ordinary response application state. It is not represented as a universal claim of zero provider-side retention: deployment owners must separately review applicable abuse-monitoring, data-control, regional-processing and contractual terms before authorizing sensitive use. Background mode is prohibited because it requires stored response state.

## Structured-output contract

LifeOS converts its local JSON Schema into a strict provider schema and validates compatibility before any network request. Objects are closed, all declared properties are required, recursion and unsupported composition are denied, and schema depth/property/byte limits are enforced.

The returned payload must:

- contain exactly one completed assistant message;
- contain exactly one `output_text` item;
- contain no tool call or non-message output;
- include bounded usage metadata;
- parse as JSON;
- pass the original complete LifeOS Draft 2020-12 contract;
- pass provenance identifier allow-lists where the skill requires them.

Refusals, content-filter outcomes, incomplete output, malformed JSON, unsupported output kinds, missing usage, invented identifiers and schema violations fail closed. They do not become Luis-B data and do not trigger semantic fallback.

## Explicit user grant

A `model_provider_grant` is canonical private state created or revoked only by the explicit user. It binds:

- active registered grantee agent;
- live provider identifiers;
- allowed structured-output contracts;
- sensitivity ceiling;
- expiry;
- total request budget;
- per-minute request budget;
- total cost budget;
- whether an offline deterministic fallback is permitted.

The dispatcher supplies the real calling agent identifier. Callers cannot spoof another agent through skill arguments. Research agents and ordinary specialists receive no general authority to manage grants.

A persistent reservation is written before a live attempt. It prevents concurrent or repeated attempts from overspending a grant and records only non-content metadata. Its fingerprint is derived from a random client request identifier and contract/provider metadata, not from private prompt or context text.

## Secrets and audit

The API secret is resolved from a deployment-owned external secret reference immediately before an attempt and released afterward. Agents cannot provide a credential. LifeOS does not persist the secret, Authorization header, raw prompt, raw context, raw output, full provider response, or private-text-derived hash.

Canonical `model_run_record` and reservation objects may retain only bounded operational metadata such as:

- provider/model/contract identifiers;
- agent, grant and reservation identifiers;
- attempts and timing;
- token and cost accounting;
- safe provider/client request identifiers;
- fallback and circuit state;
- error class;
- constant false persistence/authority flags.

## Budgets, retries and fallback

LifeOS enforces local byte, input-token, output-token, total-token, attempt, timeout and maximum-cost budgets before and after a call. Provider-reported usage cannot reduce the local estimate below the conservative floor.

Retry is limited to eligible transient availability or rate-limit failures. A bounded `Retry-After` may be observed. Billing, quota and spend-limit failures are non-retryable. Refusal, safety filtering, malformed output, provenance failure, policy denial, budget failure and contract failure are also non-retryable.

Offline fallback is permitted only when:

1. the failure is an availability failure;
2. the request budget permits fallback;
3. the explicit user grant permits fallback; and
4. the fallback provider is deterministic and offline.

Fallback does not erase the charged live attempt. Audit records link the failed reservation, attempts and cost to the fallback result.

## Authority boundary

The live adapter can return only a structured proposal to the deterministic service that requested it. It cannot directly:

- create or modify Luis-B claims;
- create autobiographical memories or life-graph records;
- accept journal evidence;
- publish KCE knowledge;
- raise demonstrated capability;
- grant or revoke consent;
- modify agent permissions;
- approve or execute an action;
- call a connector;
- alter provider or grant configuration.

Those effects remain behind their existing schemas, access profiles, user-confirmation rules, action gates and canonical service methods.

## Validation boundary

The adapter is tested without a live credential or external model call. Deterministic transport fixtures exercise the exact reviewed transport and parser boundary, including:

- disabled-by-default activation;
- plaintext-store activation denial;
- endpoint, DNS and TLS policy;
- storeless/tool-less strict request construction;
- agent-bound grant authorization and revocation;
- sensitivity, request, rate and cost ceilings;
- refusal and incomplete-output containment;
- bounded retries and non-retryable spend failures;
- circuit breaking and restricted offline fallback;
- redirect, compression, content-type, framing and chunk attacks;
- secret, prompt, context and output non-persistence;
- proposal-only dispatcher/service behavior.

No live model network request and no real API credential are used by the repository qualification suite.

## Deployment review still required

Before enabling a real provider, a deployment owner must review and attest:

- approved endpoint and model;
- current provider pricing and pricing-review timestamp;
- provider data controls and contractual retention terms;
- permitted sensitivity ceiling;
- credential lifecycle and rotation;
- jurisdiction and organizational policy;
- incident response and revocation procedures;
- pilot budgets and monitoring.

The reviewed transport is an implementation boundary, not permission to transmit Luis-B data by default.

## Primary external references

- OpenAI Responses API create reference: <https://platform.openai.com/docs/api-reference/responses/create>
- OpenAI Structured Outputs guide: <https://platform.openai.com/docs/guides/structured-outputs>
- OpenAI data controls: <https://platform.openai.com/docs/guides/your-data>
- OpenAI API error codes: <https://platform.openai.com/docs/guides/error-codes>
