# Personal Crew crons

Host schedules and their runner code are kept here.
`app.json` declares the four Personal Crew Radar lanes paused and
`permissions.cron` is true. Google and Apple
polling remain unregistered: Luis did not want scheduled account calls on
2026-10-01. On 2026-10-22 he approved one exception, the generic public-page
`opportunity_watch.py` job. It uses no model and does not call Google or Apple.
Each module is deterministic and exposes `main(ctx)`.

The former LinkedIn-feed AI radar schedule has been retired. On 2026-11-28 the
owner requested four new Personal Crew Radar lanes; their cadences and independent
entrypoints are recorded in `personal-crew-radar.schedule.json`. The runner is
`personal_crew_radar.py`. The manifest's defaults remain paused until one manual
run per lane is reviewed. The host's live state is maintained independently in
KiroCrew Schedules. YouTube upload checks are
read-only and do not download captions; channel discovery uses saved channel
filters; the networking lane requires a curated public-source inbox at
`data/personal-crew-radar/networking-inbox.json` and pauses when it is absent.

On 2026-11-30 the host upload lane was migrated to the notification-capable
script job `personal-crew:radar-youtube-uploads/v2`. Its host shim is
`personal_crew_radar_uploads_host.py` in this source tree, installed as
`~/.kiro/crew/crons/personal_crew_radar_uploads.py`; it imports the installed
app's `youtube_uploads_main`, so app updates do not leave a second runner copy.
The shim selects this host's Python 3.13 when no interpreter is explicitly
configured, so optional transcript drafts can use the verified briefing runtime;
revalidate the path after a Python upgrade.
The manifest's original agent job remains paused and must not also be enabled.
The script job was enabled after a reviewed manual run, a successful host trigger,
and a real test-message acknowledgement from Radar's notification helper. The
test message was not an actual upload alert. Script entrypoints signal paused
lanes as KiroCrew `Skip` and raise on failures; the host ignores return values.

Channel discovery also runs as a reviewed host script job,
`personal-crew:radar-youtube-channel-discovery/v1`, using
`personal_crew_radar_discovery_host.py` as the source for the installed host
shim. Its Saturday 10:00 Europe/Madrid schedule was tested through KiroCrew;
its 840-second script timeout and 900-second wake budget allow the three
Laya/Ego searches to finish. The older manifest discovery job stays paused.
After app updates, re-run and review each enabled lane before resuming it.

Research runs as the separately reviewed script job
`personal-crew:radar-research/v1`. The host shim is
`personal_crew_radar_research_host.py`, installed as
`~/.kiro/crew/crons/personal_crew_radar_research.py`. It selects this host's
Homebrew Python 3.13 for the app-owned briefing runtime; the launcher still
checks its dependencies before running. Revalidate the path after a Python
upgrade. The older agent-backed research job remains paused: a host trigger
failed because its configured model was unavailable. The script job completed
a host-triggered run after manual review; it must not run alongside the old job.

The networking script host entrypoint is
`personal_crew_radar_networking_host.py`; its installed host copy is
`~/.kiro/crew/crons/personal_crew_radar_networking.py`. It uses the same
review gate and the same machine-specific Python 3.13 runtime check as the
research host. Allow at least 1,500 seconds for the script and 1,560 seconds
for the host wake: source lookups and up to six serial local-model summaries
are bounded, but can exceed the host's short defaults. The saved six-person
weekly cap remains authoritative. Keep the older agent-backed job paused and
enable the script job only after reviewing the current lane and host checks.

On KiroCrew 0.13.1 the script passes the host's script-body vet. A host cron
preview with synthetic upload data confirmed that suppressed preview delivery
does not acknowledge the outbox; a separate mocked production `ScriptContext`
confirmed one acknowledgement and no duplicate on a repeat. The later real test
above exercised the notification helper, but not a newly detected upload end to
end. The host treats a job's `script` and `command` fields as create-only, so the
paused manifest job cannot be converted in place. App or configuration changes
invalidate the review fingerprint and cause the script job to skip until a new
manual run is reviewed; a live Schedule toggle alone does not bypass that gate.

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
| `personal_crew_radar.py:<lane>_main` | Independent Radar lanes for public Briefing, Ego Lite/Laya visible YouTube upload checks, saved-query channel discovery and curated candidate inbox import. Scheduled lanes do not change YouTube accounts. The research, upload and discovery host scripts are enabled after review; the manifest jobs are paused. | see `personal-crew-radar.schedule.json` (Europe/Madrid) | briefs plus `../data/personal-crew-radar/` |

## Boundary

- The opportunity watcher is installed by copying this file to
  `~/.kiro/crew/crons/opportunity_watch.py` and registering
  `opportunity_watch.py:main` once. It is the only approved timed job in this directory;
  Personal Crew Radar's four requested lanes are declared separately in `app.json`
  and remain paused until the per-lane manual review gate passes.
  Adding a ticket, event, travel or deal watch changes `data/alerts/`, not the
  schedule. Register it as a **script** cron with a `timeout` of at least 300
  seconds; the scheduler's default script timeout is too short for one browser
  read. Keep the job silent and wake it every 5 minutes. Do not declare it in
  `app.json`: discoverability of one reusable host source is not app-install
  authority, and an app update must not silently create a scheduled network job.
- `finance_watch.py` is not installed or registered. The owner turned all existing
  crons off on 2026-10-24. Do not turn them back on or add a finance schedule
  without a fresh, exact approval for that config.
- The Google inbox triage and Protocol research radar remain explicitly
  unregistered. Do not add a `crons.json` entry or timer for either. Personal
  Crew Radar's four paused app jobs are independent of those older sources.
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

## Legacy Protocol radar: not registered (owner decision 2026-09-28)

The older Protocol research radar is **kept as versioned source only**. Its
KiroCrew job and host loader were removed on 2026-09-28 at the owner's request,
so nothing schedules it and no cron prerequisite is outstanding. The new Personal
Crew Radar schedule definitions do not reinstate this Protocol job.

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
## OpenRouter free models watch (owner request 2026-12-10)
On 2026-12-10 Luis explicitly asked for a daily job that reports which OpenRouter models
are free, with a versioned KiroCrew artifact and an iMessage to his own number.
`openrouter_free_watch.py` is the source; the installed host copy is
`~/.kiro/crew/crons/openrouter_free_watch.py` and must stay byte-identical. It is registered
in KiroCrew Schedules as a script job (08:45 Europe/Madrid, 900-second timeout), not in
`app.json` (`permissions.cron` stays false). It reads only OpenRouter's public model list (no
key, no account), asks the local LFM2.5-24B-A2B model for a short commentary that is vetted
against the real model ids, and sends one owner DM through the native iMessage transport or
the signed Messages bridge. It never contacts anyone else. State and snapshots live in
`~/.kiro/crew/workspace/openrouter-free-watch/`. Tests: `tests/test_openrouter_free_watch.py`.
