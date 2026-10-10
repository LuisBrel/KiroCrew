# Change 2026-09-15 — live session duration + honest display totals

## Panel (ui/src/SessionControl.tsx)

- While a voice session is active the state readback shows the live elapsed
  duration (`active · 00:23`), ticking once per second from the socket opening
  and cleared on every stop path (stop, chat change, foreground loss, limits).
- New exported helper `formatElapsed(seconds)` renders `mm:ss` (and `h:mm:ss`
  past an hour).

## Backend (backend/server.py)

- The panel's rolling usage counter (`GET /api/usage` -> `totals`) now excludes
  open (unreleased) policy reservation holds. `policy_reserve` books the
  MAXIMUM admitted duration into the counters while a session runs and
  `policy_release` replaces that hold with the measured elapsed use; the
  counters keep the hold because cap enforcement depends on reserved capacity,
  but the display totals no longer read `today 10m+` the moment a session
  starts. They settle at the measured minutes on release.
- `_display_usage` is used by both the rolling-history fold and the totals so
  today/week/month stay consistent.

## Tests

- UI: live duration tick (fake timers, 65 s -> `active · 01:05`) + helper
  cases.
- Backend: open-hold exclusion (hold invisible while open, measured use after
  release).

## Evidence / limits

- 45 backend + 18 UI tests green in the source repo; the backend suite also
  passes in the installed app copy. Bundle rebuilt with the project build
  (`npm run build`), SHA-256 prefix `698e7cfc...`.
- Activation: the panel change applies on the next page load; the totals change
  applies when the app backend restarts (dashboard install/update/enable route
  or the gateway boot reconcile). Activation is not claimed here.
