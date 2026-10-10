# Briefings reader retirement — 2026-09-24

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

The owner chose the original briefing workflow without a separate app. The
`briefings` v0.3.2 App Kit reader had no cron, agent, skill or MCP resource in
its manifest. It read existing engine output and schedule state and linked to
the native `daily-brief` Artifact. Its source remains recoverable from Git history; this
change removes the active app package, not the underlying briefing system.

On the live KiroCrew 0.8.0 gateway, the native Library uninstall was performed
with **Keep app data** checked. The installed `briefings` registration and
sidebar entry disappeared. Readback afterward confirmed that the existing
Morning, Afternoon and Night dashboard-owned jobs kept their IDs, ownership
and enabled states. The separate Personal Context job remained paused. Three
dated brief files for 2026-09-24 remained in the existing agents output
directory. A post-uninstall native CLI readback still listed versions v1–v53
of `daily-brief`. No job was run, paused, recreated or reassigned by this
retirement.

> 2026-09-30: the briefing engine moved into `personal-crew` (`skills/briefing/`);
> the next sentence describes 2026-09-24.

The authoritative components are in `nibelung-vault/agents`: the briefing
skill/engine, its configuration and output. KiroCrew owns native Schedule and
the `daily-brief` Artifact versions. The retired reader source's ignored
`briefings/data` pilot files are historical local data; preserve them outside
the active source path rather than treating them as a cache. Do not reinstall
the reader just to inspect a digest: use the existing engine output and native
Artifact/Schedule surfaces.

This is a registration/source retirement, not evidence that future recurring
runs or phone viewing have been fully accepted. If a later product decision
changes, review a new app design and trust scope separately; never infer
approval from the old reader's Git history.
