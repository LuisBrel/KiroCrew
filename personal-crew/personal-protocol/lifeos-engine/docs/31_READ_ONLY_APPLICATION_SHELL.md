# Read-Only Local Application Shell

## Purpose

The first user-facing layer beyond the CLI is intentionally **read-only**. It lets Luis inspect LifeOS/Luis-B state without granting a browser process authority to mutate canonical records or invoke live connectors.

## Security properties

- loopback binding only (`127.0.0.1`, `::1`, or `localhost`);
- process-local bearer token, at least 24 UTF-8 bytes;
- token is never stored in canonical state;
- no POST, PUT, PATCH or DELETE route;
- no CORS opt-in and no external assets;
- `Cache-Control: no-store`;
- CSP, frame denial, MIME sniffing prevention and no-referrer policy;
- no analytics or external network requests;
- sealed records are never returned;
- journal text is metadata-only unless an authenticated request adds `X-LifeOS-Explicit-Private-Read: yes`.

The shell is a visibility surface, not an approval surface. It cannot approve staged actions, change consent, modify Luis-B, answer IICS questions, send notifications or connect accounts.

## Routes

Public:

- `/` — static local shell;
- `/health` — integrity/read-only status without personal content.

Authenticated:

- `/api/overview` — counts and integrity only;
- `/api/catalog` — team/tool/schema/provider summaries;
- `/api/luis-b` — nonsealed Luis-B evidence and claims;
- `/api/journal` — journal metadata, with explicit private-text opt-in;
- `/api/goals` — goals/projects/tasks/commitments/plans;
- `/api/knowledge` — KCE digests, claims, subscriptions, watches and capability assessments;
- `/api/iics` — calibration coverage, queued questions and sessions;
- `/api/scheduler` — deterministic preview only, never a scheduler tick;
- `/api/briefing/daily` — schema-governed daily operational briefing;
- `/api/briefing/weekly` — schema-governed weekly operational briefing.

## CLI

Inspect configuration without serving:

```bash
python -m runtime.cli app status
python -m runtime.cli models
```

Serve locally with a deployment-owned token:

```bash
export LIFEOS_APP_TOKEN='use-a-long-random-value-from-your-secret-manager'
python -m runtime.cli app serve --host 127.0.0.1 --port 8787
```

When no token is configured, the CLI generates one ephemeral token and prints it once to the local terminal. Non-loopback hosts are rejected.

## Current evolution and limits

The read-only boundary remains the default. A separately gated explicit-user
command layer and consumer shell now exist; see
`33_EXPLICIT_USER_COMMAND_LAYER.md`,
`34_ENCRYPTED_ONBOARDING_AND_READ_ONLY_RESEARCH.md`, and
`35_EPHEMERAL_REFLECTIVE_COMPANION.md`.

- The UI is not yet the final consumer release.
- No live model or personal-service connector is enabled by default.
- Raw journals and sealed memories remain outside ambient read APIs.
- Independent browser-security, accessibility, localization, and usability
  review remain required before broader deployment.
