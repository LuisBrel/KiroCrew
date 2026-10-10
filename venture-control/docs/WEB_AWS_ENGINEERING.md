# Web & AWS Engineering

Moved on 2026-09-30 from the `agents` repository (`docs/web-aws-engineering/README.md`)
into the Venture package, whose Web & AWS Engineering group it governs.

## Mission

Provide a reusable engineering operating contract for websites, web applications, APIs and services. AWS is the canonical cloud target.

This team composes existing canonical capabilities rather than cloning them:

- AWS: the `aws-operations` app in this repository (`aws-agent` + `aws-cli` skill).
- Web UI: the `ui-designer` skill of the `software-engineering-control` app.
- Security: shared security-review capability and independent review.
- Data: shared database/data capability.
- Browser evidence: the scoped verification task on an available, authorized browser. The Browser QA skill was removed; report missing coverage.
- Apple-native work: the `apple-engineering-control` app.

## Change route

```
request
 -> classify scope/risk
 -> architecture/product clarification when needed
 -> relevant implementation roles
 -> independent applicable security/privacy/reliability review
 -> tests/integration evidence
 -> AWS pre-write and service-specific gates when AWS is affected
 -> explicit approval for privileged/external writes
 -> staged rollout/canary
 -> live readback/observability
 -> rollback readiness
 -> evidence report
```

Do not invoke every specialist mechanically. Low-risk changes receive bounded review; auth, IAM, DNS, public endpoints, sensitive data, database migrations, production deployments and irreversible/costly effects receive stronger gates.

## AWS authority

The `aws-cli` skill in `aws-operations/` is the only AWS skill source; no copy exists elsewhere. Every AWS task loads it; every write follows its identity/account/Region, plan/credits, coverage, readiness, operations, cost/blast-radius, rollback and approval requirements. Public web/API/DNS/CDN/origin changes also use the website-deployment reference.

## Frontend authority

Web frontend agents load `ui-designer` and the smallest relevant references. Do not copy all frontend guidance into every persona. Require applicable purpose/state, design-system, accessibility, responsive, error/recovery, content, mechanical audit, render and regression evidence before shipping.

## Working modes

Follow kirocrew_apps' `docs/shared-team-working-modes.md` (in the checkout, not the installed app; the
`venture-workspace` skill carries the same three modes): **Teach me**, **Build with me**, **Execute and report**.
