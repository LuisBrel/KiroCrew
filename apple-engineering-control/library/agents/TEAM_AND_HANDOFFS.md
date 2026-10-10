# Team and handoffs

Roles are assignments in the owner's coding client, not installed/running agents: integrator, product, native implementation, data/reports, commerce, security/privacy, QA/reviewer, owner/release. One person/agent can perform several roles, but must label self-review honestly.

Each task names objective, owned paths, interface contracts, loaded skills, gateIDs, current revision, evidence, unresolved blockers and next bounded action. Use [handoff template](../templates/TASK_HANDOFF.md). Separate worktrees and simulator leases for concurrency; rerun integrated tests after merging. No worker can approve its own publication or weaken a gate.

[Multi-agent workflow](../workflows/12_MULTI_AGENT_COORDINATION.md) is canonical. Durable decisions go into ADRs; temporary progress stays in `.local`/handoffs, not root steering.
