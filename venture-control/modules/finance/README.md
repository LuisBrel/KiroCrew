# Venture Finance

Venture Finance is the bounded assumptions and scenario domain for the
KiroCrew venture suite. It owns runway notes, unit economics, scenarios, and
decision packets. It does not own payments, bank access, subscriptions,
financial commitments, or founder approvals.

The package contains one staged finance role and two app-local skills. The role
has read-only tools (fs_read, grep, glob, thinking) and no write or command tool;
its requested financial capabilities are policy records only, not grants. There was no legacy finance workflow to import, so this app defines
no SOP or cron. It has no backend, network, MCP, spawn, credentials, financial
data, or financial action. Any commitment must go through KiroCrew Core approval
and produce a durable receipt.

`data/finance-register.v1.json` is an intentionally empty, unknown-by-default
bootstrap register. It contains no account, cost, runway, scenario, payment,
or commitment data.

Finance is an internal module of the single `venture-control` package, not a
separate install (the former `venture-finance/` package was retired). Build and
install the parent package instead:

```bash
# from the root of your kirocrew_apps checkout
(cd venture-control/ui && npm ci --ignore-scripts && npm run check)
kirocrew app install "$PWD/venture-control"
```
