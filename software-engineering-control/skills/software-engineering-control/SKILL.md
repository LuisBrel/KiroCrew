---
name: software-engineering-control
description: "Software Engineering Control — scope a bounded engineering task graph, route neighbour-owned work to its owning conductor, assign one skill-backed specialist per path, and accept only on recorded evidence."
---

# Software Engineering Control

The app's control surface. Conductor: `software-engineering-lead-swe`.

Paths below are relative to the app folder
(`~/.kiro/crew/apps/software-engineering-control/` on a default install).

## Route first

Decide which team owns the work before deciding who implements it.

- Router: `python tools/route_work.py --domain <domain>` (`python3` where `python`
  is not Python 3; add `--verify-host` to check the target conductor is registered;
  `--list-domains` lists them). For a domain this team owns, `local_specialists`
  names the one specialist that owns it (`data/roster.v1.json` `specialistDomains`).
- Routing registry: `library/agent-system/registries/neighbour-teams.yaml`
- Protocol: `library/agent-system/ROUTING.md`
- Control contract: `library/agent-system/CONTROL.md`

If the work is in a neighbour-owned domain, hand it to that team's conductor. Do
not re-implement a neighbour-owned procedure and do not maintain a parallel copy.
A routing entry is a record, not a permission.

## Team

One specialist per task node; a reviewer is never the author. Each agent's
skills are mapped to it as `skill://` resources.

- `software-engineering-lead-swe` — Software Engineering Control: software-engineering-control, wayfinder, grilling, handoff, wait-what, wizard, coding-discipline, session-folders
- `software-architect-swe` — Software Architect: codebase-design, prototype, grilling, coding-discipline
- `implementation-engineer-swe` — Implementation Engineer: implement, tdd, diagnosing-bugs, prototype, coding-discipline
- `test-engineer-swe` — Test Engineer: tdd, diagnosing-bugs, coding-discipline
- `refactoring-engineer-swe` — Refactoring Engineer: codebase-design, tdd, coding-discipline
- `debugging-engineer-swe` — Debugging Engineer: diagnosing-bugs, tdd, coding-discipline
- `code-reviewer-swe` — Code Reviewer: code-review, codebase-design, tdd, security-review, coding-discipline
- `security-reviewer-swe` — Security Reviewer: security-review, skill-inspector
- `ui-engineer-swe` — UI Engineer: ui-designer, tdd, diagnosing-bugs, coding-discipline
- `database-specialist-swe` — Database Specialist: database, diagnosing-bugs, coding-discipline
- `documentation-engineer-swe` — Documentation Engineer: documentation, writing-for-agents, coding-discipline
- `repo-maintainer-swe` — Repository Maintainer: repo-audit, repo-hygiene, resolving-merge-conflicts, coding-discipline

Full record, including the in-team domain owners (`specialistDomains`):
`data/roster.v1.json`. Role cards behind each specialist:
`library/agent-system/personas/`.

## Boundaries

The app declares no network, spawn, cron or storage permission and mounts no
MCP server of its own. Agents have local file and shell tools; only the conductor
also has `chat_folder_tree` (auto-approved) and `chat_folder_create`
(approval-gated) for the session folders. Read-only tools are auto-approved, and
every `fs_write` and `execute_bash` call waits for the user.
The conductor cannot dispatch sessions itself; KiroCrew Core and the owner do.
