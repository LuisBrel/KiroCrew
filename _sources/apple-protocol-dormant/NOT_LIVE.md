# NOT LIVE — dormant Apple engineering source

**Status: dormant / not live.** Nothing in this directory is installed, enabled,
registered, applied to a host, signed, submitted, or shipped to a user.

- There is **no `app.json`** at this root, so KiroCrew cannot treat it as an app.
- The installable Apple package generated from this kit is the app that contains
  this directory ([`../`](../)) — that is a separate host gate, and installing it
  does not activate anything here.
- Do not add credentials, model weights, runtime state, raw provider responses, or
  generated build output to this tree.
- Do not create a second Apple engineering source tree.

## Why it is kept

So a future, explicitly authorized task can reach one complete Apple engineering
source in one place and implement from it. That is the only reason it is here.

## Before you use it

1. Read [`AGENTS.md`](AGENTS.md), [`CANONICAL_LAYOUT.md`](CANONICAL_LAYOUT.md) and
   [`README.md`](README.md) in this directory — they carry the operating boundary.
2. Re-check the current host, Xcode, account, permission and signing boundaries;
   the dated receipts under `provenance/` are historical, not current health checks.
3. Confirm whether you are building an Apple product or operating Apple
   services (mail/calendar/reminders/notes) — these are distinct tasks with
   distinct sources, permissions and acceptance.

Renamed from `apple-protocol/` to `apple-protocol-dormant/` on 2026-09-28 to make
the dormant status unambiguous. The content is unchanged.

Nested inside `apple-engineering-control/` on 2026-09-30 so the kit and the app
generated from it share one folder instead of two top-level Apple paths. The
content is unchanged and this directory is still not an app.

Moved out of the app to `kirocrew_apps/_sources/apple-protocol-dormant/` on
2026-10-08, outside every app root, so no app install copies it;
`apple-engineering-control/tools/library_seal.py` still reads it from there.
