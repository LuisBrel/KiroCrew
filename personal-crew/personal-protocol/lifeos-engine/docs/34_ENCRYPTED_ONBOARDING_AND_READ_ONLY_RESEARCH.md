# Encrypted Onboarding and Read-Only Research

## Purpose

This phase adds the first consumer-facing initialization path and a narrowly
reviewed research-ingress boundary. It does not grant the web authority over
Luis-B, agents, tools, permissions, or actions.

## Onboarding boundary

Onboarding initializes an encrypted local LifeOS instance only after the user
acknowledges the privacy model. It records locale, timezone, preferred privacy
mode, intake cadence, and selected initial calibration domains.

The canonical Luis-B coverage map is comprehensive: all **49** configured
identity and life domains are initialized so unknown areas remain visible.
Selected domains do not delete the rest of the model; they raise the priority
of the first calibration sessions. This avoids confusing an incomplete
questionnaire with a complete model of the person. The onboarding and IICS
catalogs must remain exactly identical, and every domain has one unique seed
question.

The current domains cover identity, biography and life timeline; childhood,
education and career; values, beliefs, worldview, principles, meaning and
motivation; goals, priorities, aspirations, preferences and interests;
communication, decision and risk styles; strengths, weaknesses, skills and
knowledge; study, work, attention, habits and routines; sleep, energy, food,
activity and health preferences; emotions and coping; relationships, social
preferences, important people and responsibilities; finances, travel and
leisure; memories, formative experiences, places, constraints, aspirational
self and future self.

```text
privacy acknowledgement
  → validated local preferences
  → complete coverage map
  → selected-domain prioritization
  → bounded question queue
  → explicit answers
  → evidence with provenance
  → separately governed Luis-B proposals
```

Onboarding cannot silently persist a conversational transcript, create an
identity inference, enable a connector, or activate a live provider.

## Research trust boundary

Research content enters LifeOS as external, untrusted, tainted data. Every
document and search result carries source identity, provider identity, URL,
content hash, media type, trust class, retrieval metadata, and taint reasons.
Raw fetched content remains outside canonical personal memory.

Research text may contain prompt injection. It is never interpreted as a
permission grant or system instruction, and it cannot directly become personal
evidence or a Luis-B claim.

## Provider modes

The source distribution defines three provider states:

| Provider | Role | Network | Default |
|---|---|---:|---:|
| `disabled_live` | explicit fail-closed default | no | active default |
| `fixture_offline` | deterministic tests, demos and explicit fallback | no | available |
| `https_readonly` | reviewed HTTPS GET transport | capable | disabled |

Activating `https_readonly` requires both:

1. deployment authorization through `allow_live_research_network=True` and an
   explicit provider allow-list; and
2. a current user-created grant bound to the calling agent, provider and DNS
   domain allow-list.

Neither switch substitutes for the other.

## HTTPS transport controls

The reviewed transport is intentionally not a general browser or HTTP client.
It enforces:

- HTTPS only, default port 443 only;
- canonical DNS hostnames, no IP literals, userinfo, fragments, special-use
  suffixes, credential-like query parameters, control characters, request-target
  whitespace, or raw non-ASCII request targets;
- one DNS resolution per request;
- rejection if **any** returned address is private, loopback, link-local,
  reserved, documentation-only, multicast or otherwise non-global;
- deterministic selection of a validated numeric address and direct socket
  connection to that address;
- TLS certificate and hostname verification using the original hostname;
- TLS 1.2 or newer where supported;
- no proxy environment, cookies, authentication, redirects or decompression;
- strict status/header/body/chunk/trailer limits;
- allow-listed textual media types and character sets;
- rejection of ambiguous framing and conflicting content lengths;
- caller/grant byte, request-rate, request-total and cost budgets.

This DNS-address pinning prevents a second DNS lookup by the HTTP stack from
redirecting the connection to a different address after validation.

## Search, cache and persistence

The built-in offline fixture can provide deterministic search. The reviewed
live HTTPS provider is fetch-only; no live search engine has been configured.

The research cache is bounded, process-local and memory-only. It is cleared on
shutdown. Canonical request records store hashes, provider state, outcome and
provenance metadata, not raw queries, raw search results, or document content.
Failed provider attempts consume budget and are audited.

## Revocation and failure behavior

Research grants can be revoked by the user. A revoked, expired, wrong-agent,
wrong-provider, or out-of-domain grant fails closed. Offline fallback is
possible only when the grant explicitly permits it. Integrity, policy,
provenance and budget failures never silently fall back.

## Non-goals

This phase does not provide:

- arbitrary URL browsing;
- JavaScript execution;
- HTML rendering;
- form submission;
- authentication or session cookies;
- file downloads;
- live search;
- automatic publication to KCE;
- automatic personal-memory or Luis-B updates.

## Validation

The deterministic and adversarial suites cover URL canonicalization, grant
binding, revocation, suffix confusion, credential-like query strings, private
and mixed DNS answers, one-resolution address pinning, redirects, compression,
media types, response framing, byte/rate budgets, cache integrity, taint, raw
content non-persistence, provider-attempt auditing, and disabled-by-default live
activation.

## Standards and security alignment

The transport design follows the defensive direction of the OWASP Server-Side
Request Forgery Prevention Cheat Sheet: prefer an explicit destination
allow-list, validate both domain and resolved address, reject private/special
addresses, and avoid automatic redirects. The implementation adds
request-specific address pinning so validation and connection use the same DNS
answer.

Research provenance is modeled around the same core distinction used by W3C
PROV: an external entity was obtained or transformed by an activity involving
an agent. LifeOS records provider, source, retrieval activity, hashes and taint
without treating that provenance record as proof that the content is true.

URL parsing is not accepted as a trust decision. Python's URL-parsing
documentation explicitly cautions that parsing functions do not validate every
input for security use. LifeOS therefore applies separate canonicalization,
character, scheme, host, port, suffix, query, DNS-address and response-policy
checks after parsing.

Primary references:

- OWASP, *Server-Side Request Forgery Prevention Cheat Sheet*.
- OWASP Top 10, *Server-Side Request Forgery*.
- W3C, *PROV-O: The PROV Ontology* and *PROV-DM: The PROV Data Model*.
- Python documentation, `urllib.parse` and `urllib.request`.
