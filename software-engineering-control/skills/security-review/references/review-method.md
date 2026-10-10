# Threat-focused review method

## Required lenses

### input-validation

Trace parsing, canonicalization order, type/range/length limits, ambiguous
encodings, duplicate fields, and failure defaults.

### authentication-authorization

Separate identity proof from permission. Check tenant/object ownership,
role/scope enforcement, confused-deputy paths, and server-side checks on every
sensitive operation.

### secrets

Check committed material, logs/errors, URLs, client bundles, defaults, rotation,
and use of production credentials in tests. Never copy a secret into the report.

### data-exposure

Check overbroad selection/serialization, cross-tenant caching, logs, backups,
error detail, timing differences, and export/download authorization.

### injection

Trace untrusted data to SQL, shell, template, HTML, path, header, LDAP, regex,
deserialization, and code-evaluation sinks. Identify the actual encoding or
parameterization boundary.

### cryptography-session

Check primitives/modes, nonce/key handling, randomness, token validation,
algorithm selection, expiry, revocation, cookie flags, fixation, and replay.

### file-network-boundaries

Check traversal/symlinks, archive extraction, upload validation, SSRF, DNS
rebinding assumptions, redirect handling, allowlists, timeouts, and response
size.

### business-logic

Check state transitions, replay/idempotency, amount/sign/unit errors, races,
quota bypass, workflow order, and invariant enforcement.

### dependencies-configuration

Check pinned versions, integrity, dangerous defaults, debug/admin exposure,
security headers, permissions, CI/release provenance, and environment drift.
Do not install a scanner.

## Candidate finding test

A reportable finding answers yes to all:

1. Is the source attacker-controlled under stated capabilities?
2. Is the path to the sensitive operation reachable?
3. Is a security boundary missing or ineffective?
4. Is the impact concrete?
5. Is the evidence in the reviewed artifact?
6. Can the remediation and verification be stated?

If not, record a review question or limitation, not a vulnerability.

## Good and bad candidate

Good:

> Tenant-controlled `invoice_id` reaches the storage key after only a format
> check; the fetch has no tenant ownership condition. A tenant A user can request
> a valid tenant B ID and receive its PDF.

Bad:

> The function accepts an ID from the URL, which might be insecure.

The bad candidate has no demonstrated missing boundary or impact.
