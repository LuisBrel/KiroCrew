# Unified Agent, Skill and Tool Registry

`config/agents.json` is the machine-readable internal organization of the **single LifeOS team**. It currently defines 45 specialist roles (38 active and 7 dormant) across Luis-B, strategy, intelligence, execution, learning, knowledge/capability, health, behavior, career, social/admin/finance/experience, and governance branches.

Every specialist reports to the Life Orchestrator. Roles declare only reusable skill identifiers, an access profile, and an action ceiling; implementation details live in shared runtime services rather than being duplicated inside each agent.

`config/skills.json` defines the shared capability vocabulary. Skills are intentionally provider-neutral: for example, `stage_action` does not mean “send an email.” It means prepare an action proposal that must pass governance before an external adapter may execute it.

`config/tools.json` separates implemented local tools from future adapters. The current implemented tool surface is local canonical storage/schema/search/backup. Web, calendar, email, contacts and notification adapters remain explicitly marked pending.

## Invariants

- all agents belong to the single `LifeOS` team;
- only the orchestrator has no `reports_to` value;
- no role has an A6 autonomy ceiling;
- declared skills must resolve in the skill registry;
- each role's access profile must exist;
- provider connections do not imply permission to perform consequential writes;
- an adapter cannot bypass `ActionManager` for approval-gated operations.
