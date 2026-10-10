# Venture Research

Venture Research is the bounded evidence domain for the KiroCrew venture suite.
It owns questions, sources, citations, freshness, evidence extraction, and
handoff packets. It does not own company policy, approvals, finance,
publishing, deployment, or the agent roster.

The package contains one staged research role, three app-local skills, and three
staged workflow SOPs. The role has read-only tools (fs_read, grep, glob, thinking) and no
write, command or network tool; its requested search/research capabilities are
policy records only, not grants. The workflows are not cron
jobs and cannot create a session or invoke a tool. Add an evidence store only
after a KiroCrew research broker has an allowlist, credential boundary, and
receipt contract.

`data/research-register.v1.json` is its self-contained bootstrap register. It
contains the staged question only; evidence records, sources, citations,
credentials, and broker access remain absent.

Research is an internal module of the single `venture-control` package, not a
separate install (the former `venture-research/` package was retired). Build and
install the parent package instead:

```bash
# from the root of your kirocrew_apps checkout
(cd venture-control/ui && npm ci --ignore-scripts && npm run check)
kirocrew app install "$PWD/venture-control"
```
