---
name: personal-protocol
description: Route Buzz Protocol community work, the sealed LifeOS engine (Protocol product, lifeos CLI, preflight) and the personal knowledge library through the canonical personal-protocol tree bundled in the Personal Crew app. Use before touching Protocol agents, providers, credentials, relay paths, VM state or anything under lifeos-engine; not for mail, calendar, briefs, dates or LinkedIn.
---

# Personal Protocol

The canonical tree is the `personal-protocol/` directory bundled in the Personal
Crew app beside `skills/` (`../../personal-protocol/` from this file). Every
`personal-protocol/...` path below is relative to the app root. It moved here from
the agents repository on 2026-09-30, byte for byte.

## Read first

- Buzz Protocol, agents, providers, credentials, relay paths or VM state: read
  `personal-protocol/protocol/RETIREMENT_STATUS_20260925.md`, then
  `personal-protocol/protocol/CURRENT_STATUS.md`. The MCP-dependent Protocol
  launch paths are disabled (they exit 78) and must not inherit provider defaults.
  Old receipts and readbacks are dated evidence, not launch approval.
- LifeOS engine: read `personal-protocol/lifeos-engine/CURRENT_STATUS.md` and
  `PROJECT_CHECKPOINT.md`, then run its own preflight with its accepted Python
  runtime (the command in `personal-protocol/README.md`):

  ```sh
  cd personal-protocol/lifeos-engine
  PYTHONPATH=. "$HOME/.lifeos-demo/venv/bin/python" scripts/preflight.py
  ```

- Knowledge library: `personal-protocol/knowledge/README.md`. Markdown is
  canonical; the PDFs are reading copies.

## Rules

- `lifeos-engine/` is a sealed release. Do not edit any file listed in its
  `MANIFEST.sha256`; the package test verifies every entry. A change there needs
  a new, reviewed release and a regenerated manifest.
- The Research Breakthrough Radar cron drives this one engine. It lives in this
  app (`crons/protocol_research_radar.py`) as source only and is not registered
  (`crons/README.md`). Never re-bundle the engine, never register the cron without
  Luis's yes, and registering a source grants no model, network or publication
  access.
- Protocol tests import `personal.protocol.*`. Run them from the app root, where
  the `personal/` alias package resolves that name:
  `python3 -B -m pytest personal-protocol/protocol/tests -q`.
- Live providers stay disabled by default. Real personal data needs the
  encrypted storage backend and an owner-held passphrase.
