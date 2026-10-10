# Change record — 2026-09-15: rolling usage counter + voice-start diagnostics

Status: implemented and verified on the Mac path; physical-iPhone microphone
capture remains the single unverified acceptance item (see `VERIFICATION.md`).

## What changed

- `backend/server.py`
  - Rolling usage history: every usage write folds the current day's admitted
    minutes into `data/usage-history.json` (ISO-date keyed, 400-day retention,
    atomic replace, corrupt-file tolerant).
  - `GET /api/usage` now carries a `totals` object — today / rolling-7-day /
    rolling-30-day voice and total minutes (`daysTracked` included).
- `ui/src/SessionControl.tsx` (rebuilt into `ui/dist/session-control.mjs`)
  - Compact usage counter under the voice controls:
    `Voice · today 5s · 7d 3m · 30d 47m` (seconds under a minute, minutes
    under an hour, `h m` above; hidden until the first successful read).
  - Secure-context + microphone preflight BEFORE any admission is created:
    a refused tab no longer burns an admission or charges the ledger.
  - Real microphone failures surface as
    `Microphone unavailable (<ErrorName>: <message>). Page <origin> · secure
    context <true|false>. …` instead of a bare "Voice did not start."
- `data/config.json` (operator config, this machine)
  - Default voice route set to Direct xAI Grok:
    `modelRouting.defaultProvider=grok`,
    `voice.defaultAgentId=xai-grok-voice-think-fast-2`.

## Why (root cause of "The operation is insecure.")

A phone start attempt reached the bridge admission (the ledger charged ~4.7 s)
but never opened a voice socket — the runtime's admission-replay log shows no
attempt after that moment. The panel error was WebKit's `SecurityError` raised
by `getUserMedia`: iOS grants the microphone only on a secure origin. Voice on
a phone must run from the HTTPS Tailnet origin
(`https://luiss-mac-studio.tailee43dd.ts.net`, minted mobile link); a
plain-HTTP or certificate-bypassed tab can never use the microphone. The new
preflight + error text makes that failure self-describing on the next attempt.

## Verification

- Backend: `python3 -m pytest tests -q` — 44 passed (incl. new
  `test_usage_response_reports_today_week_and_month_totals`,
  `test_corrupt_usage_history_degrades_to_todays_totals`).
- UI: `npx vitest run` — 17 passed (incl. counter render and the
  no-usable-microphone refusal).
- Patched backend boots under the gateway's own interpreter and answers
  `/health` with `{"ok": true, ...}`; the rebuilt `ui/dist/session-control.mjs`
  passes `node --check` and a pre-change rebuild with identical flags was
  byte-identical to the shipped bundle (toolchain parity).
- Service health re-probed live: cloud relay `?provider=xai` → ok / ready /
  qualified / credential configured; runtime
  `?voice_backend=xai-grok-voice-think-fast-2.0` → ok / ready / qualified.

## Operations notes

- App backends are started by the dashboard install/update/enable routes and by
  the gateway boot reconcile — never on demand: after a code change, stopping
  the backend process (`kill -TERM`) reloads the code, but the proxy then
  answers "no reachable backend" until the backend is started again. Bring it
  back with Settings → Apps → disable + enable for this app, or with a gateway
  restart (the boot reconcile starts every enabled app). The CLI's
  `app enable` only registers resources; it never starts a backend.
- App UI files are served `Cache-Control: no-cache` + ETag, so a normal
  dashboard reload always picks up a rebuilt bundle.
- Usage history starts on the day this change is deployed; earlier days were
  never persisted by the app and cannot be reconstructed.

## Follow-up (same day): admission lifetime hardening

- The microphone permission is now resolved **before** the admission is
  created. iOS shows its prompt on the first tap; when the prompt was left
  on screen longer than the admission ticket lived, the socket was refused
  with `Voice admission denied` and the panel reported only that the
  socket could not connect. Minting after the prompt removes that window,
  and a pending or refused prompt now reserves nothing at all.
- Admission ticket lifetime 60s -> 240s (the voice runtime caps connect
  lifetime at 300s; the ticket still expires well before the session does).
- Socket failures now name the exact target (`host:port`), the elapsed
  milliseconds and whether the handshake completed, instead of a generic
  message.
