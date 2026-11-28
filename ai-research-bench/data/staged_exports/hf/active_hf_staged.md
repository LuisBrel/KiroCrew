---
license: apache-2.0
tags:
- mlx
- weight-surgery
---

# Model Card (active)

# STATUS — AI Research Bench (append-only session ledger)

> Append one entry per session boundary; never rewrite another agent's entry.
> Required entry header:
> `## <YYYY-MM-DD HH:MM Europe/Madrid> — <harness> (<account>) — <branch> — <commit>`
> followed by changed files, commands/results, and open next steps.
>
> Accounts: `primary` = `luismachadoesp@gmail.com` (Drive/Notebook owner);
> `overflow` = `luisbrel35@gmail.com` (Gemini Web chat/planning only).

## 2026-11-13 11:43 Europe/Madrid — Antigravity + dsh-worker (primary: luismachadoesp@gmail.com) — main — a049cd7

- **Notebook architecture aligned:** canonical Hub `AI Research (Gemini Hub)` =
  `notebooks/191901ba-0621-4d8f-8b07-cb8f7d874d6a` recorded in the manifest and README;
  duplicate `AI Research` notebook + two empty untitled notebooks noted as deleted.
- **Source 36 registered:** `36_Weight_Space_Programming_and_Edge_Models_Deep_Research`
  (Google Doc `13RxZ5PAjguqEu30nnfaC_iV9lGBXAUwZ9ZXMEcNuE5w` — see manifest for the exact ID)
  is `gemini-web-managed`; `sync_notebook_drive.py` skips it so it is never overwritten or
  duplicated by local push.
- **Zero double-work boundary enforced** in `target-campaign`, `gemini-consultant`,
  `session-hygiene`, and the Antigravity orchestration rule (mirrored to `antigravity-ide`).
- **Docs:** `PLAN.md` created; `STATUS.md` seeded (this entry).
- **Files touched:** `export/gemini_notebook_sources/NOTEBOOK_SOURCES_MANIFEST.json`,
  `export/gemini_notebook_sources/README_GEMINI_NOTEBOOK.md`,
  `scripts/sync_notebook_drive.py`, `docs/skills/target-campaign/SKILL.md`,
  `docs/academic_publication_pipeline/SKILL.md`,
  `docs/academic_publication_pipeline/scripts/sync_with_bender_bench.py`, `PLAN.md`,
  `STATUS.md`; workspace skills/rules under `~/.agents/skills` and
  `~/.gemini/antigravity*/rules` (outside git).
- **No Drive/Notebook mutation performed** (no `--push`). No push to GitHub.
- **Open next steps:** Q2 → Q1 → Q3 (see `PLAN.md`), each on its own `worker/<slug>` branch;
  run `generate_session_state.py --write` after the next material change.

## 2026-11-13 12:31 Europe/Madrid — Antigravity + dsh-worker (primary: luismachadoesp@gmail.com) — feat/session-consolidator — e32bb66

- **Local AI-research session consolidation:** scanned 36 `dsh` sessions + 44 Antigravity
  conversation artifacts; strictly filtered to research (`bender`/`mlx`/`wssc`/paper/notebook).
  21 `dsh` sessions matched; **16 archived (move only)** to
  `~/.dsh/archive/sessions/20261113T113136Z` (5 skipped: active GUI locks). No deletions.
- **Antigravity research conversations:** 2 relevant (`target-campaign Nemotron RSI Swarm`,
  `Summarize Research Papers And Save`), recorded in the consolidated log.
- **Doc:** `docs/session_logs/CONSOLIDATED_LOCAL_SESSIONS.md` — zero numeric claims copied;
  `audit_claim.py` exit 0; disputed topics tagged `[DISPUTED — RE-RUN REQUIRED]`.
- **Skills:** mandatory Saturation Rule + Ready-to-Paste Fresh-Session Boot Prompt wired into
  `session-hygiene`, `dsh-worker`, `target-campaign` (synced docs copy), `gemini-consultant`, and
  the Antigravity orchestration rule (+ide mirror); template added at
  `session-hygiene/templates/fresh_session_boot_prompt.md`.
- **New helper:** `scripts/consolidate_web_export.py` — Gemini Web export → dedupe against
  `docs/` + manifest → audit gate → `37_Consolidated_Gemini_Web_Research.md`.
- **No merge to `main` yet** — branch `feat/session-consolidator` awaits review.

## 2026-11-13 12:36 Europe/Madrid — merge + owner-account Drive sync — main — e523e1b

- **Merge completed:** `feat/session-consolidator` fast-forwarded into `main` (`e523e1b`);
  merged branch deleted. Working tree clean; nothing pushed to GitHub.
- **Drive push completed under verified owner account** (`luismachadoesp@gmail.com`, folder
  owner confirmed via `gdrive readonly permissions`): 35 local Notebook sources synced to
  `target-campaign` (`1fKz5pIC6TFirH8OhHH_wgt4H4i0NaGtB`); source 36 skipped by design
  (`gemini-web-mana
