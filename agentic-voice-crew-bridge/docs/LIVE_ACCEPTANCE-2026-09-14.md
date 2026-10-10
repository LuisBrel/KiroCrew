# Historical installed live-acceptance receipt — 2026-09-14 (v0.3.5)

Target: packaged KiroCrew v0.7.0 on loopback port 5476 with private Tailscale
Serve edges on HTTPS 443 (dashboard) and 8443 (voice). No credential, signed
URL, transcript, or user audio is retained in this receipt.

This preserves evidence for the installed v0.3.5 package only. It does **not**
accept the unaccepted v0.3.6 candidate, its OpenRouter 24 kHz playback change,
its exact Tailnet-host restriction, or any later source file. Use
`CANDIDATE_SOURCE_READBACK.md` to bind a future installed candidate to fresh
acceptance evidence.

## Accepted

- `agentic-voice-crew-bridge` v0.3.5 is enabled. KiroCrew's supported in-place
  update route preserved the app data directory and app secret; installed
  manifest, backend, credential reader, and both UI bundles match the reviewed
  candidate byte-for-byte.
- The picker exposes both genuine local transports: Modular Cascade and
  Nemotron VoiceChat 11B. Each maps to its exact Agentic Voice backend and is
  admitted only when that backend's live health says it is effective.
- Agent Gateway is running on loopback port 8890 with authentication required,
  pairing disabled, and LM Studio selected as its local planning provider.
- VoiceService is managed by `com.luisbrel.agentic-voice.service`. The exact
  staged pipeline owns port 8888; the local VoiceChat adapter owns 8892; the
  local MLX worker owns 8893; the cloud relay owns 8896.
- KiroCrew's installed app admitted a fresh local voice session, returned a
  one-time HMAC-bound socket ticket, and released the exact session after the
  canary. A synthetic 16 kHz speech turn traversed the iPhone-facing Tailnet
  WebSocket and returned 145,920 bytes (4.56 seconds) of generated PCM audio
  with no error or backend substitution.
- Reusing a consumed admission ticket was refused before WebSocket acceptance.
- The browser preflight from KiroCrew HTTPS 443 to VoiceService HTTPS 8443
  allows only the configured Tailnet origin, POST/GET/OPTIONS, and bounded
  content headers. Tool decisions still require the exact Tailnet owner,
  request ID, nonce, and one-time decision.
- The chat control now renders all three VoiceService private-web read tools
  (`mac_runtime_status`, `search_local_files`, and `web_search`) with explicit Allow once and
  Decline buttons. Unsupported, write, oversized, expired, replayed, or malformed
  proposals remain fail-closed.
- The combined Tailnet action canary approved `mac_runtime_status` once,
  received six bounded runtime entries from Agent Gateway, resumed the same
  VoiceChat turn, returned 245,760 bytes (7.68 seconds) of spoken PCM, reached
  `response.done`, and released the exact reservation. Its retained receipt
  contains counts and timings only, never an admission URL or approval nonce.
- Receipt-backed `chat_done` and `approval` events can enqueue a
  bounded static spoken notice only while that same chat's voice socket is
  active, foreground, outside quiet hours, and routed to the current device.
- Hard session, idle, socket-close, control-close, chat-change, loop cycle, and
  loop wall-clock stops are covered by regression tests.
- Tailnet WebSockets require the signed KiroCrew client ticket even if a caller
  omits or changes the client query. The ticket binds a bounded tool budget;
  consumed tickets survive service restarts until expiry. Normal stops retain
  measured elapsed minutes in the daily ledger instead of refunding the call.
- Because KiroCrew emits `chat_done` after success, errors, and stops, proactive
  speech now says only that the chat stopped and directs the user to the result
  or error receipt. iPhone background/page-hide closes the socket immediately;
  server hard expiry remains the fallback if app-side release is suspended.
- The Modular Cascade route also passed the signed Tailnet speech canary with
  one terminal response, one assistant-text event, 84,480 generated PCM bytes,
  no backend error, and no abnormal close. This accepts the configured local
  LM Studio-planner route; it is not a physical iPhone audio-quality review.
- Unsigned Tailnet sockets with a missing client or `client=web` were refused
  with HTTP 403. A consumed signed ticket remained refused with HTTP 403 after
  a supervised VoiceService restart; the owner-only ledger remained mode 0600.

## Not yet accepted

- Physical iPhone microphone capture, speaker playback, and tapping the live
  Allow-once card require an owner check on the actual device. The Mac canary
  proves the same TLS/socket/audio route, not physical-device audibility.
- Tapping the live Allow-once card is still unverified on a physical iPhone.
  The automated Mac route proves the same Tailnet decision, broker execution,
  and spoken continuation contract, not physical-device interaction.
- Direct xAI is disabled and unqualified because no xAI credential/profile is
  configured. No paid xAI request was attempted.
- OpenRouter's Grok voice pipeline now uses a separate committed-turn
  STT → agent → TTS adapter with cancellation and no provider fallback. It is
  not described as persistent duplex; the GPT Audio row remains
  diagnostic-only and is excluded from the compact selector.
- iOS does not permit a background web page to open its microphone or start
  audible playback autonomously. Scheduled work may notify the phone; speech
  starts only in an already active foreground voice session after a user tap.
- OpenRouter emits per-turn provider generation/cost receipts, but the app's
  cross-session USD cap is not yet authoritative; direct xAI spend receipts
  also remain unconnected.

## Verification

- App backend: 35 unit tests passed; static package verifier: 31 checks passed.
- Session UI: 14 mounted tests passed; production ESM bundles rebuilt; npm audit
  reported zero vulnerabilities.
- Agentic Voice complete Python voice/runtime suite: 610 tests passed. Installer
  ownership regression includes staged runtime paths containing spaces.
- Live local speech: PASS, exact backend
  `nvidia-nemotronlabs-voicechat-11b`, 145,920 generated audio bytes.
- Live local Modular Cascade: PASS, 84,480 generated audio bytes, one terminal
  response, and no error code.
- Tailscale Serve remains tailnet-only. No Funnel or LAN listener was created.
