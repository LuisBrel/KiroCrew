# Security review report

## Order

1. Findings, critical to info.
2. Scope and threat model.
3. Required-lens coverage.
4. Limitations and blocked evidence.
5. No-findings rationale when applicable.

## Finding format

For each:

- ID, severity, confidence, title, CWE when useful;
- file and exact line range;
- evidence;
- attacker and preconditions;
- numbered attack path;
- concrete impact;
- remediation at the correct control point; and
- verification that would fail before and pass after the fix.

Do not include working exploit payloads beyond what is necessary to prove the
finding. Never include real secrets or personal data.

## Good finding excerpt

> **SEC-001 High / high confidence - Cross-tenant invoice download**
>
> `src/routes/export.py:88`. The route validates ID format but calls
> `storage.get(invoice.storage_key)` without checking `invoice.tenant_id`
> against the authenticated tenant.
>
> Attack path: authenticate in tenant A; supply a valid tenant B invoice ID;
> route resolves the record globally; storage object is returned.
>
> Impact: billing PDF and personal address exposure across tenants.
>
> Remediation: load by `(tenant_id, invoice_id)` and return the same not-found
> response for unauthorized/missing records.
>
> Verify: integration test using tenant A token and tenant B ID returns 404 and
> emits no object-storage fetch.

## Bad finding

> There may be an IDOR. Add more authorization.

It lacks a location, reachable path, evidence, impact, control point, and test.

## No-findings language

Set `result` to `no-findings`, keep `findings` empty, and provide a concrete
review rationale. All nine lenses must be recorded, none may be blocked, and at
least one must be `checked`; all-not-applicable coverage is invalid.

Say:

> No reportable findings in the reviewed scope. This is not proof of security;
> dynamic deployment behavior and the limitations below were not assessed.

Never say "secure" or "no vulnerabilities."
