# Personal Crew crons

Host schedules that belong to Personal Crew. The app registers exactly one
deterministic zero-model job, `opportunity-watch`, which scans enabled watch files
every 30 minutes. It performs no external request when there is no enabled watch,
sends nothing on a quiet check, and keeps a failed delivery pending for the next
run.

The older Google triage and Protocol research-radar jobs remain **source only and
unregistered**. Luis's 2026-10-01 decision against routine scheduled calls to
Google, Apple and other services still applies to them. Each module is
deterministic and zero-LLM, exposes `main(ctx)`, runs from this app and may send a
compact summary through `ctx.notify`.

They moved here from the agents repository's `crons/` on 2026-10-01. Every path
is resolved from the module's own location, so the same file works in the
kirocrew_apps checkout and in the installed app (`~/.kiro/crew/apps/personal-crew/`).

| Module | Job | Schedule | Writes |
|---|---|---|---|
| `opportunity_watch.py` | Reads `../data/watches/*/watch.json`, checks due public sources or manual browser observations, and sends only transition/health alerts to the native iMessage owner DM plus dashboard | every 30 min (registered by `app.json`) | private watch state under `../data/watches/<slug>/`; no booking or purchase |
| `google_workspace_triage.py` | Google inbox, today's calendar and health, through `../skills/google-workspace/scripts/gapi.py`. **Source only, not registered** | none | notification only (read-only) |
| `protocol_research_radar.py` | Protocol research discovery scan. **Source only, not registered on any host** (see below) | none | `../data/radar/YYYY-MM-DD.md` and `latest.md` |
| `protocol-research-breakthrough-radar/bin/run-scan.sh` | The one fixed launcher the radar cron calls; drives `../personal-protocol/lifeos-engine` | — | `../data/protocol-research-breakthrough-radar/` (`state/`, `exports/`) |

## Boundary

- None of these is a model capability. The opportunity job is declared in
  `app.json` as a script cron and runs in the gateway without a model turn. The
  Google triage and radar are not registered; do not add a `crons.json` entry for
  either and do not run either on a timer.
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

## Opportunity watch delivery

`opportunity_watch.py` calls `ctx.notify(message, session="imessage", title=...)`.
That route lets KiroCrew resolve the configured direct owner and never exposes a
recipient in app source. The receipt's `delivered_to` is recorded under
`../data/watches/<slug>/state/delivery.json`; `notification` means the dashboard
fallback took the message and the phone leg did not. A raised send error leaves the
alert pending, so the next run retries without inventing a delivery success.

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
