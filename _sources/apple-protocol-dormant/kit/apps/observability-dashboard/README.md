# Agent Observability Dashboard

A desktop-first local dashboard for run state, task graph, assignments, ownership, retries, tests, decisions, risks, budgets, approvals, security/audit events, and checkpoints. It uses strict dependency-free TypeScript because package-registry access is not required for bootstrap. This documented alternative to React is recorded in ADR-0004. Mutations are confirmed in the UI and executed through bearer-authenticated control-plane endpoints.
