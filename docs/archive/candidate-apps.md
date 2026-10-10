# Historical KiroCrew app candidates from `~/Desktop/agents`

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

This is a historical ideation inventory, not an instruction to install every
candidate. The owner retired the Briefings reader app on 2026-09-24; the
existing briefing engine, native schedules and Artifact remain in place. Do
not recreate Briefings as an app from the candidate entry below.

Inventory of things in the agents repo that map cleanly onto a KiroCrew app
(`app.json` + agents/ + skills/ + ui/ + optional backend/cron). Ranked by fit:
how much already exists as skills/MCPs/workflows and how much the app surface
(UI + schedules + events) adds.

## Tier 1 — ready to build

- **Briefing Desk** — `skills/briefing`, `mcps/news-brief` (weather + brief
  pipeline), `workflows/news-brief` (scheduled flow), `logs/news-brief.*`.
  Already cron-shaped. App = briefing cards morning/afternoon/night, schedule
  editor, read/unread state. Lowest effort, high daily value.
- **Research OS Dashboard** — `skills/research`, `mcps/web-research`,
  `research-loop`, `citation-verify`, `paper-writer`, `runtime/sword` (arXiv
  harvest + PDF store + dedup), `skills/protocol-research-breakthrough-radar`,
  `runtime/trending-radar`, `knowledge/` (15-domain snapshot, RAG checklist).
  App = research queue, source-verified answer cards with citations, radar
  digest feed, paper store browser.
- **Learning Protocol App** — `learning-protocol/` v2.0.0 (coursepack CLI,
  study_package.json contract, tutor handoffs), `skills/learning-protocol` +
  `study-pack`, `mcps/course-manager`, `language-tutor`,
  `knowledge-distillation`, `feedback`, `memory-tracker`. App = course library,
  learner state/mastery evidence viewer, study artifact downloads, tutor chat.
- **MCP Fleet Manager** — `mcps/` (32 catalogued entrypoints),
  `integrations/mcp/catalog.json`, `tools/agent-core` (shared Executor with
  approval holds), role admission tests, `safe-agent-lab` policies. App =
  catalog browser, per-server health/tools list, approval queue for held side
  effects. Natural fit for KiroCrew's agent/event APIs.

## Tier 2 — strong fit, needs some integration work

- **Agentic Voice Companion** — `agentic_voice/` (macOS voice assistant:
  gateway with OpenAI-compatible SSE, tool approvals, transcripts, Metal orb).
  App = gateway status + approvals + transcript viewer panel that pairs with
  the native app; approvals surface in KiroCrew instead of only in-app.
- **LifeOS Panel** — `personal-crew/personal-protocol/lifeos-engine` (encrypted local-first
  store, 204-skill capability registry, 45-agent faculty, KCE pipeline, `lifeos`
  CLI). App = daily/weekly review UI over the CLI; capability registry browser.
- **Inbox & Comms** — `skills/email` (triage + approval-gated drafting),
  `mcps/gmail`, `mcps/apple` (iCloud mail/calendar/reminders/notes, 21 tools),
  `skills/linkedin` + `tools/Linkedin_helper` (approval-gated publishing).
  App = triage inbox, draft approval cards, LinkedIn monitor.
- **Content Pipeline / YouTube Studio** — `~/Desktop/CONTENT_PIPELINE_MASTER_PLAN.md`,
  the Desktop animation-studio plan, `_CONTENT/`, `pipeline/`, `tools/`,
  `skills/youtube-transcript`. App = pipeline stage board (idea → script →
  animation → publish), transcript ingestion, per-stage agent handoffs.
- **World Updates / News Desk** — `skills/world-updates` (discovery, ranking,
  digest), `mcps/news-brief`. App = feed reader + digest scheduler.
- **Monitoring & Evening Review** — `mcps/monitoring` (evening review,
  followups, free-time), `skills/monitoring`. App = review checklist, followup
  tracker, streaks.

## Tier 3 — smaller / niche

- **Date Planner** — `skills/date-planner`, `mcps/web-research` `plan_date`.
  App = plan cards with verified sources.
- **ML Experiment Tracker** — `mcps/experiment-tracker`, `dataset-registry`,
  `model-registry`, `bench-evaluator`, `reproducibility`. App = run/dataset/
  model tables for the University / Computer Vision work.
- **Study Pack for course folders** — `skills/study-pack` (path-first DOCX
  adapter) over `Introduction to Computer Vision/`, `Case Study/` (DLBCSIDM01).
  App = per-course folder picker + generated study docs.
- **Dev Quality Suite** — `skills/repo-audit`, `security-review`, `browser-qa`,
  `database`, `documentation`, `workflows/audit-rca.js`,
  `frontend-consistency.js`, `code-quality.js`, `understand-codebase.js`.
  App = repo audit reports + workflow runs.
- **Image Generation** — `mcps/image-generation` (loopback-only guard). App =
  prompt UI + gallery (host backend keeps the loopback constraint).
- **Safe Agent Lab Console** — `safe-agent-lab/` (fetch broker, VM policies).
  App = broker allow/deny log viewer; niche but showcases sandbox isolation.

## Notes from the App Kit docs

- Scaffold: `kirocrew app init <name> --ui --backend --cron`; `app.json` is
  the single source of truth; agents are JSON files, skills are SKILL.md dirs,
  UI is React against `@kirocrew/app-sdk` (host-provided via import map — keep
  it + `react`/`react-dom`/`lucide-react` as build externals).
- Backend services are host-managed; cron schedules are declared in the
  manifest (briefing/world-updates/monitoring map directly).
- Publishing: categories/tags for review (e.g. Productivity, Agents &
  Automation, Developer Tools), images served via the App Store git blob proxy
  (no external hosting), catalog entry authored by a maintainer after review.
- Platform direction (RFCs): "everything is an app" + sandbox isolation —
  keep app data in app-owned storage, use the event bus, don't reach around
  the host for privileged state.
