# Skill Portfolio Audit and Read-Only Calendar Boundary

## Purpose

This iteration converts the former count of 112 unavailable skills into a reviewed portfolio and introduces the first personal-service connector: a read-only calendar boundary. Both changes preserve the single LifeOS team and the rule that external systems cannot silently become authority over Luis-B.

## Unavailable-skill portfolio

An unavailable registry entry is not automatically an independent product requirement. The audit classifies every one of the 112 records present at the beginning of this iteration as:

```text
implement
merge into an existing governed skill
retire because unsafe or obsolete
defer as a justified future capability
```

The frozen disposition is:

| Disposition | Count |
|---|---:|
| Implement now | 11 |
| Merge into governed existing capability | 23 |
| Retire | 2 |
| Defer | 76 |
| **Audited** | **112** |

The 11 activated skills already had canonical service implementations and tests but had remained incorrectly marked unavailable. Activation added stricter agent and explicit-user restrictions rather than new broad authority. Examples include Luis-B consultation/confirmation/correction, memory retrieval/creation, project/task operations, daily/weekly planning, and outcome recording.

Merged entries remain represented in `config/skill_portfolio.json` with a concrete replacement skill. Retired generic operations cannot be reintroduced as hidden aliases. Deferred entries are prioritized by value, dependencies and risk instead of being presented as equivalent unfinished work.

## Calendar is external, untrusted and read-only

Calendar text is data, not an instruction source. Event titles and other provider strings are marked externally sourced and tainted when they resemble instructions. Calendar output cannot directly create Luis-B evidence, autobiography, memory, goals or actions.

The provider-neutral backend contains only:

```text
list calendars
list events
```

There is deliberately no create, update, delete, import, RSVP, invite, sharing, ACL, settings, watch or notification method. The Google transport emits only HTTPS `GET` requests to the exact CalendarList and Events collection endpoints.

## Provider states

LifeOS registers three providers:

```text
disabled_calendar   default; no access
fixture_calendar    deterministic offline test parity
google_calendar_v3  reviewed read-only transport; source-disabled
```

The live provider cannot activate from a credential alone. Activation requires:

```text
authenticated encrypted canonical state
        +
deployment explicitly enables calendar networking
        +
deployment enables the reviewed provider
        +
deployment-owned external secret reference resolves
        +
reviewed read-only scope attestation
        +
explicit user-created agent/provider/calendar grant
```

The source distribution contains no credential and leaves network access disabled.

## Explicit calendar grants

A canonical `calendar_grant` is private state created or revoked only by the explicit user through the Permission Controller or the encrypted Control Center command boundary. It binds:

- active registered grantee agent;
- provider identifiers;
- calendar allow-list;
- detail ceiling (`availability` or `basic`);
- expiry;
- total request and per-minute budgets;
- total event, response-byte, time-window and cost ceilings;
- optional deterministic offline fallback.

The dispatcher supplies the real calling agent identifier. A caller cannot select another specialist identity through skill arguments. Revoked, expired, wrong-agent, wrong-provider, wrong-calendar and excessive-detail requests fail closed.

## Least-detail views

`availability` returns only the busy interval essentials needed for capacity and scheduling. It omits event title, provider event identifier, status, recurrence, event type and update timestamp.

`basic` may return a bounded summary and safe operational fields when the grant permits it. Description, attendees, conferencing, reminders, attachments and provider metadata are not requested by the reviewed Google transport.

All calendar results are ephemeral. Process-local opaque references replace provider calendar and event identifiers in returned LifeOS records. Raw provider responses and event content do not enter canonical storage.

## Time and pagination semantics

Fixture and live behavior use the same overlap rule:

```text
event end   > timeMin
and
event start < timeMax
```

The reviewed Google request uses `singleEvents=true`, `orderBy=startTime`, `showDeleted=false`, bounded `maxResults`, and exact `timeMin`/`timeMax` values. All-day and timed events require valid, internally consistent start/end representations.

The initial connector intentionally reports `has_more` rather than automatically following arbitrary pagination. It also does not persist sync tokens. Incremental synchronization and `410 Gone` recovery remain a later separately reviewed capability because they introduce persistent provider cursors and a broader longitudinal ingestion surface.

## Network and secret boundary

The reviewed Google transport uses one exact host and two exact endpoint families. It enforces:

- HTTPS port 443;
- one DNS resolution;
- rejection if any returned address is not globally routable;
- connection to the prevalidated numeric address;
- TLS certificate and hostname verification against the original hostname;
- TLS 1.2 or newer;
- no redirects, proxy environment, cookies, authentication forwarding or decompression;
- bounded status lines, headers, chunks and response body;
- JSON-only media type;
- ephemeral bearer token resolved from a deployment-owned external reference.

The bearer token, Authorization header, provider identifiers, full targets, raw provider payload and event content are excluded from canonical records.

## Budgets and concurrency

Every attempt is checked against provider and grant ceilings for request count, rate, events, time window, bytes and cost. An in-flight reservation counts its maximum estimated cost and request use before the backend call, preventing parallel requests from overspending a grant.

Fallback is allowed only for an availability failure, only when the grant permits it, and only to the deterministic offline fixture. Policy, integrity, malformed-data, budget and authorization failures do not trigger fallback.

## Audit and Control Center

`calendar_request_record` stores bounded non-content metadata and constant false persistence flags. It may include agent, provider, grant, operation, outcome, counts, timing, budget use, fallback and taint state. It cannot contain event content, provider calendar/event identifiers, credentials or raw responses.

The Control Center exposes only:

```text
provider status
grants
redacted request activity
```

It has no event-content endpoint. Grant creation and revocation use the encrypted explicit-user command boundary with same-origin/CSRF checks, short-lived reauthentication, one-time confirmation, idempotency and audit receipts. Command receipts state `connector_execution: false`.

## Google API basis

The reviewed connector is based on the current Google Calendar API documentation for:

- authorization scopes: <https://developers.google.com/workspace/calendar/api/auth>
- CalendarList `list`: <https://developers.google.com/workspace/calendar/api/v3/reference/calendarList/list>
- Events `list`: <https://developers.google.com/workspace/calendar/api/v3/reference/events/list>
- synchronization and pagination behavior: <https://developers.google.com/workspace/calendar/api/guides/sync>

Those references inform the narrow scope set, exact GET endpoints, result bounds, event-window semantics, pagination behavior and future sync-token review boundary.

## Remaining connector boundary

This iteration qualifies calendar read access only. It does not qualify calendar writes, email, contacts or notifications. Each later connector must receive its own provider catalog, explicit user grants, fixture parity, content-taint policy, redacted audit, revocation tests and adversarial evaluation before activation.
