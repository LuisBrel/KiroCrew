# Personal Crew crons

Host schedules that belong to Personal Crew, kept here as **source only**.
`app.json` declares no cron and `permissions.cron` is false. Google and Apple
polling remain unregistered: Luis did not want scheduled account calls on
2026-10-01. On 2026-10-22 he approved one exception, the generic public-page
`opportunity_watch.py` job. It uses no model and does not call Google or Apple.
Each module is deterministic and exposes `main(ctx)`.

The owner separately requested an AI radar host schedule. Its bounded command
invokes `skills/ai-radar/scripts/radar.py`; it does not register a job through
the app manifest or change the existing Google and Protocol schedule decisions.

They moved here from the agents repository's `crons/` on 2026-10-01. Every path
is resolved from the module's own location, so the same file works in the
kirocrew_apps checkout and in the installed app (`~/.kiro/crew/apps/personal-crew/`).

| Module | Job | Schedule | Writes |
|---|---|---|---|
| `google_workspace_triage.py` | Google inbox, today's calendar and health, through `../skills/google-workspace/scripts/gapi.py`. **Source only, not registered** | none | notification only (read-only) |
| `protocol_research_radar.py` | Protocol research discovery scan. **Source only, not registered on any host** (see below) | none | `../data/radar/YYYY-MM-DD.md` and `latest.md` |
| `protocol-research-breakthrough-radar/bin/run-scan.sh` | The one fixed launcher the radar cron calls; drives `../personal-protocol/lifeos-engine` | — | `../data/protocol-research-breakthrough-radar/` (`state/`, `exports/`) |
| `opportunity_watch.py` | Checks due public watches under `../data/alerts/`, sends event-only alerts to the owner's iMessage (native route, then signed bridge) and finally the dashboard bell | one generic host job, every 5 min | `../data/alerts/_state/<slug>/` |
| `finance_watch.py` | Checks one owner-confirmed finance-threshold config with no model, deduplicates events and falls back from owner iMessage to the dashboard. **Source only; disabled and unregistered** until exact thresholds, schedule and target are approved | none | `../data/finance/alerts/budget-watch/` |

## Boundary

- The opportunity watcher is installed by copying this file to
  `~/.kiro/crew/crons/opportunity_watch.py` and registering
  `opportunity_watch.py:main` once. It is the only approved timed job in this directory;
  the separate AI radar lives under `skills/ai-radar/`.
  Adding a ticket, event, travel or deal watch changes `data/alerts/`, not the
  schedule. Register it as a **script** cron with a `timeout` of at least 300
  seconds; the scheduler's default script timeout is too short for one browser
  read. Keep the job silent and wake it every 5 minutes. Do not declare it in
  `app.json`: discoverability of one reusable host source is not app-install
  authority, and an app update must not silently create a scheduled network job.
- `finance_watch.py` is not installed or registered. The owner turned all existing
  crons off on 2026-10-24. Do not turn them back on or add a finance schedule
  without a fresh, exact approval for that config.
- The Google inbox triage and research radar remain explicitly unregistered. Do
  not add a `crons.json` entry or a timer for either.
- All are read-only or write only into the app's git-ignored `data/` folder,
  which a KiroCrew app update keeps. No secret is printed;
  `google_workspace_triage.py` reaches Gmail and Calendar only through the
  Keychain-backed `gapi` CLI beside it.
- `protocol_research_radar.py` fails closed if the launcher is missing or the
  runtime is unmet (exit 78), or a Keychain requirement is unmet (exit 3: wrong
  default keychain; exit 4: an item is missing); it reports all three as blocked. Human review is required
  before any paper is downloaded, archived, or treated as canonical knowledge.
- A run by hand (`python3 -B crons/<module>.py` from the app root) calls Google
  or the radar's services, so make one only when Luis asks for that run.

## Runtime prerequisites for a run by hand (learned 2026-09-28)

A cron's dependencies belong to the interpreter it runs under, not to the schedule.

- `google_workspace_triage.py` is stdlib-only but runs `gapi.py` with
  **`sys.executable`**, so the cron's own `interpreter` must import `keyring` and
  `google-api-python-client`. Until 2026-10-01 the Mac job ran with `interpreter`
  set to `~/.kiro/crew/crons/.venv/bin/python`; that job is to be unregistered.
- `protocol-research-breakthrough-radar/bin/run-scan.sh` takes its Python from
  `PROTOCOL_RADAR_PYTHON` (then a fixed candidate list) and requires
  `cryptography` and `jsonschema`. Without them it fails closed. It also needs
  `PROTOCOL_CODEX_EXECUTABLE_SHA256` set to the reviewed `sha256` that
  `protocol-research-breakthrough-radar/bin/codex-machine-profile.sh` prints;
  without that pin it exits 78 and runs nothing.

If a run by hand fails, check that interpreter's imports first, then the job's
Keychain items.

`~/.kiro/crew/crons/.venv` is the shared cron venv. Rebuild it with:

```sh
python3 -m venv ~/.kiro/crew/crons/.venv
~/.kiro/crew/crons/.venv/bin/pip install 'keyring>=25' 'google-api-python-client>=2' \
  'google-auth-oauthlib>=1' 'cryptography>=42' 'jsonschema>=4'
```

## Radar: not registered (owner decision 2026-09-28)

The radar is **kept as versioned source only**. Its KiroCrew job and host loader
were removed on 2026-09-28 at the owner's request, so nothing schedules it and no
cron prerequisite is outstanding.

It needs three Keychain items that are deliberately **not** enrolled (state as
recorded on 2026-09-28). The enrollment prompt reads each value interactively, so
no agent may supply them:

| Keychain service | Variable | State |
|---|---|---|
| `agents/lifeos-db-passphrase` | `LIFEOS_DB_PASSPHRASE` | not enrolled |
| `agents/protocol-scholarly-grant` | `PROTOCOL_SCHOLARLY_GRANT_ID` | not enrolled |
| `agents/protocol-codex-model-grant` | `PROTOCOL_CODEX_MODEL_GRANT_ID` | not enrolled |

The service names keep their `agents/` prefix on purpose: renaming them would
orphan any item already enrolled.

Bringing it back needs Luis's explicit yes, which he withheld again on 2026-10-01
(no scheduled calls to external services). Until he gives it, treat the radar as
unused source: it is not a pending task and must not be reported as one.

## Google triage: not registered (owner decision 2026-10-01)

The triage job ran daily on the Mac until 2026-10-01 from the agents repository's
`crons/` copy. That job is to be unregistered (Mac runbook), and nothing in this
app or in the agents repository registers it. Treat it as source only: it is not
a pending task and must not be reported as one.
