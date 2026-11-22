---
name: project-portfolio
description: >
  Deterministic Projects & Goals Portfolio engine for Personal Crew. Tracks all
  active/queued/waiting/low-prio engineering & research projects (with repo
  paths, step breakdowns, follow-ups, and blockers) plus long-horizon goals
  (IU University, Anthropic & AWS exams, SQL/Python roadmaps, German, Violin,
  Workout/Weight Loss), weekly time allocation, and WIP guardrails.
  Use for: "what project should I work on", "log time on ...", "add project",
  "break down project", "what are my goals", "am I over-allocated", "swap active
  project", "add follow-up", "weekly portfolio review".
---

# Project & Goals Portfolio

One authority: `data/projects-goals/` (`projects.json`, `goals.json`, `time_log.jsonl`, `memory.md`),
managed by `backend/portfolio.py` so the dashboard UI and agents share the exact same
locking, WIP rules, and weekly rollups (`Europe/Madrid`).

## Commands

Run with `${KIROCREW_RUNTIME_PYTHON:-python3}`:

```bash
python3 skills/project-portfolio/scripts/portfolio.py <command> [--json]
```

| Command | Purpose |
|---|---|
| `status --json` | Full state: WIP count/cap, weekly budget vs logged, guardrail, `up_next`, projects, goals |
| `next --json` | Single highest-priority unblocked step on active projects + University guardrail |
| `allocate --json` | Weekly time budget vs actuals across Goals and Projects |
| `add-project --name "..." [--repo ...] [--status queued] [--priority medium] [--budget 60]` | Add a new project |
| `update-project --id <pid> [--status active|queued|waiting|paused|low-prio|done] [--budget 120]` | Update project metadata or status |
| `swap --activate <pid> --pause <active_pid> [--pause-to queued|waiting|paused]` | Atomically swap an active project within the 2-WIP cap |
| `step-add --project <pid> --title "..." [--blocked-by pid:sid]` | Add a step (cycle-checked) |
| `step-status --project <pid> --step <sid> --status todo|in_progress|done|blocked [--follow-up "..."]` | Update step status + optional follow-up |
| `followup-add --project <pid> --text "..."` | Capture a follow-up item |
| `log-time --id <pid|gid> --min 30 [--kind project|goal] [--step <sid>] [--note "..."]` | Append time to `time_log.jsonl` |
| `goal-update --id <gid> [--progress 50] [--next-action "..."] [--status active|done]` | Update goal progress or next action |
| `learn "..." [--section Decisions|Heuristics]` | Record a durable decision/heuristic in `memory.md` |
| `seed` | Initialize `data/projects-goals/` if missing (never clobbers existing state) |

## Non-negotiable rules

1. **Max 2 active side projects (WIP cap).** If 2 are `active`, use `swap` or move a blocked project to `waiting` (which frees its WIP slot).
2. **University & Life OS outrank side projects.** When `guardrail.dim_side_projects` is true (RED day or IU sprint behind), direct Luis to the IU/Life OS block first.
3. **Never invent time totals.** All weekly and total minutes are derived from `time_log.jsonl`.
4. **Write only via `portfolio.py` or `/api/apps/personal-crew/portfolio/*`.**
