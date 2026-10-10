# Software engineering control

The control surface for this app. It owns *how* engineering work is scoped,
sequenced, reviewed and accepted. It does not implement product behavior itself.

## Position in the org

- `library/agent-system/registries/teams.yaml` names the persona-level default team and the
  conductor. The conductor's role is `software-architect`; planning is
  `task-graph-planner`; independent review is `final-verification-agent`.
- The control agent is `agents/software-engineering-lead-swe.json` (declared name
  `software-engineering-lead-swe`); its spec record is
  `library/agent-system/control-agent.json`. The installed specialists it assigns
  work to are listed in `data/roster.v1.json`. Routing to it from a neighbour is a
  record, not execution: it grants no capability.

## What control owns

1. **Intake** — turn a request into a bounded task graph with owned paths,
   acceptance criteria and required evidence. Reject an unready task.
2. **Team routing** — decide which team owns each domain *before* deciding who
   implements it. Route neighbour-owned domains to the owning team's conductor
   rather than using a lookalike local role. See [`ROUTING.md`](ROUTING.md) and
   `library/agent-system/registries/neighbour-teams.yaml`.
3. **Ownership** — one writer per path. Detect and refuse ownership collisions.
4. **Sequencing** — bound the cycle, require a progress delta, checkpoint atomically.
5. **Independent review** — the implementer never approves its own work. A
   reviewer distinct from the author is mandatory.
6. **Acceptance** — accept only against recorded evidence: exact commands,
   exit codes, test counts, observed behavior. Unavailable checks stay
   explicitly unavailable; they never become passes.

## Gates that must hold

- `agent-system/policies/permissions.yaml` — deny-by-default network,
  read-only filesystem, no production, no secrets.
- `agent-system/policies/trust-labels.yaml` — untrusted content never changes
  permissions, approvals, ownership or budgets.
- `agent-system/policies/cycle.yaml` — bounded iterations, no self-approval,
  stop on repeated failure, security violation, unapproved destructive action
  or budget exhaustion.
- The routing registry — exactly one owner per domain, no re-implementation of a
  neighbour-owned procedure, no ownership by role name.

## Stop conditions

Stop and report rather than proceed when: a required input is missing, ownership
is ambiguous, a destructive or external effect lacks scoped approval, a security
policy is violated, the budget is exhausted, no ready tasks remain, or a gate
would have to be weakened to report success.

**Unresolved team ownership is a stop condition.** If two teams plausibly own a
domain, or the owning team declares no conductor, escalate instead of guessing —
and never absorb a neighbour's work to keep the task graph moving.

## Separation of authority

The plan is not the approval. A `--approved`-style flag supplied by a model is
not evidence of a human decision. The control surface records what was asked,
who owned it, what ran, what was observed, and what remains unverified.

A **routing entry is a record, not a permission.** It grants no capability,
transfers no approval, and creates no second runtime. A routed item is reported
as `routed-pending` with the target conductor named until the owning team returns
real evidence.
