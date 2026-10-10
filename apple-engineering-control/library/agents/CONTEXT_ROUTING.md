# Context routing

Canonical metadata: [.agents/registry.json](../.agents/registry.json). Human map: [skills](../docs/steering/SKILLS_MAP.md). `scripts/route_task.py` suggests relevant entries from task text/path; it never executes them or proves complete coverage.

Start with root steering. Load selected SKILL.md bodies, their linked workflows, gate records and current primary sources. Add safety skills for payments, storage, permissions, dependencies and account/cloud changes even when not mentioned in the request. Do not load all skills by default or maintain a second conflicting registry here.

[Team workflow](../workflows/12_MULTI_AGENT_COORDINATION.md) controls delegation. [Update protocol](../research/UPDATE_PROTOCOL.md) separates page retrieval from reviewed requirements.
