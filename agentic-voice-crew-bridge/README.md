# Agentic Voice Crew Bridge

KiroCrew App Kit package that adds one **Wanda** voice chip beside each chat
composer and one app page, Wanda (`/apps/agentic-voice-crew-bridge`), for policy,
routing and limits. The chip starts/stops a bounded Agentic Voice connection and
manages the same chat's native KiroCrew loop. It does not create a second task,
scheduler, approval, or credential authority.

Its conductor, `agentic-voice-crew-bridge-conductor` (the `Voice Crew/Conductor`
folder), explains the chip and the page, walks you through the settings in the
app's own controls and sets up the sidebar folders. It cannot handle a
credential, start or stop a call, change a loop or approve a tool; every shell
command and folder create it makes asks first.

**Runs executable code: trust this app alone.** It ships a backend process, which KiroCrew refuses to run for a third-party app until you trust it: add `agentic-voice-crew-bridge` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## What the chip controls

- Agentic Voice route selection with 1-30 minute hard stop and 10-300 second idle stop.
- A per-chat loop using KiroCrew `/api/autonudge` with cadence, cycle, and wall-clock caps.
- Explicit add, modify, start, stop, and clear actions plus a visible safety/phone-access boundary.
- Tool proposals remain exact one-time approvals; voice never self-approves.

Build and check:

```sh
(cd ui && npm ci && npm test && npm run build && npm audit --audit-level=moderate)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/verify_bridge_contract.py
```

An App Kit control surface for connecting Agentic Voice to KiroCrew without
creating a second task authority. KiroCrew remains authoritative for sessions,
tools, approvals, and receipts. Agentic Voice remains authoritative for speech,
provider profiles, and audio output.

## Scope (source v0.3.8; v0.3.7 was the last installed readback)

The 2026-10-02 review fixes are recorded in
[`docs/CHANGE-2026-10-02-review-fixes.md`](docs/CHANGE-2026-10-02-review-fixes.md).

- Choose voice-agent profiles only; standalone text models are not exposed in
  the bridge UI.
- Direct xAI profiles include `grok-voice-think-fast-2.0` (current) and
  `grok-voice-think-fast-1.0` (deprecated compatibility entry). Their tool
  behavior is proposal-only: the host must explicitly approve an eligible
  action; neither profile executes a tool directly.
- The OpenRouter Grok row uses a bounded committed-turn adapter (Grok STT 1.0
  → Grok 4.6 → Grok Voice TTS 1.0). The compact chat control exposes that row;
  GPT Audio Mini remains catalog-only because it has no accepted transport.
- The browser consumes each runtime's declared PCM output rate; the composed
  OpenRouter route declares 24 kHz rather than being played as 16 kHz.
- Local includes the Agentic Voice modular cascade profile, subject to
  live local backend advertisement.
- Configure voice-agent routing for commands, task summaries, planning, and
  background monitoring.
- Configure daily voice minutes, daily agent minutes, maximum turn minutes,
  total minutes, cloud spend, and tool-call caps.
- Select `computer`, `phone`, `both`, or `silent` output.
- Read live KiroCrew slots/status through the App SDK without exposing the
  general live model catalog.
- Read authenticated Agentic Voice control-plane/provider status and the
  selected voice backend’s bounded runtime health.
- Forward xAI and OpenRouter speech profiles through the Agentic Voice authenticated
  owner-private profile endpoint when the app host has provisioned the documented
  `AGENT_GATEWAY_TOKEN`; the bridge never persists or returns the key.
- Remote control, health, and runtime URLs are accepted only when they target
  the exact owner-configured `integration.trustedTailnetHost`, an exact
  lowercase MagicDNS hostname ending in `.ts.net`; it defaults empty, leaving
  the bridge loopback-only. The browser applies the same exact-host check
  before it opens a remote voice socket.
- Show receipt-bound activity from KiroCrew events.
- Gate app-initiated sends through the configured policy before confirmation.

### 2026-09-15 additions

Recorded in
[`docs/CHANGE-2026-09-15-usage-counter-mic-diagnostics.md`](docs/CHANGE-2026-09-15-usage-counter-mic-diagnostics.md):

- Compact rolling voice-usage counter under the voice controls (today / rolling
  7-day / rolling 30-day) read from the app's own admitted-minutes ledger
  (`GET /api/usage` -> `totals`); every usage write folds the current day into
  `data/usage-history.json` (400-day retention, corrupt-file tolerant).
- Secure-context + microphone preflight before any admission is created, and
  explicit microphone error reporting (error name, message, page origin,
  secure-context state) instead of a bare "Voice did not start."
- Live session duration next to the voice state while a session is active
  (`active · 00:23`), ticking once per second and cleared on every stop path;
  `formatElapsed` renders `mm:ss` / `h:mm:ss`.
- The rolling counter's display totals exclude open reservation holds (the
  maximum admitted duration booked while a session runs), so the counter reads
  real admitted use instead of the session's full hold; cap enforcement itself
  is unchanged. Recorded in
  [`docs/CHANGE-2026-09-15-live-session-timer.md`](docs/CHANGE-2026-09-15-live-session-timer.md).
- xAI route wire fix: the direct xAI route declares the runtime's canonical
  16 kHz WS output (the runtime adapter resamples the upstream 24 kHz audio
  before it reaches the browser), fixing 1.5x fast / raised-pitch playback.
  Recorded in
  [`docs/CHANGE-2026-09-15-xai-wire-rate-fix.md`](docs/CHANGE-2026-09-15-xai-wire-rate-fix.md).
- Voice panel Settings tab: live playback-speed control (0.75x-1.5x, persisted)
  plus a live voice/tools editor bound to the xAI speech profile (the composer
  never re-sends the credential). Saving re-qualifies the route, and the panel
  says exactly that instead of claiming the change is live. Recorded in
  [`docs/CHANGE-2026-09-15-voice-settings-tab.md`](docs/CHANGE-2026-09-15-voice-settings-tab.md)
  and
  [`docs/CHANGE-2026-09-15-voice-settings-controls-and-page.md`](docs/CHANGE-2026-09-15-voice-settings-controls-and-page.md).
- The app registers its own product page (`ui.pages` -> "Wanda", route
  `/apps/agentic-voice-crew-bridge`) and every frontend entry path is
  `ui`-relative (`dist/index.mjs`). Previously the `ui/` prefix resolved to
  `ui/ui/...` and no page was declared, so the app page was unreachable and the
  app had no surface outside the chat composer.
- Benign barge-in cancel race no longer reads as an error in the panel
  ("Cancellation failed: no active response found" now shows as a muted detail;
  the upstream completion-guard fix is tracked in the voice-app roadmap).
  Recorded in
  [`docs/CHANGE-2026-09-15-cancel-race-softening.md`](docs/CHANGE-2026-09-15-cancel-race-softening.md).

- The live voice call outlives the control: closing the popup, clicking around
  the chat, switching chats or backgrounding the device no longer stops it -
  only Stop, the idle limit, the hard limit or a lost connection do. A screen
  wake lock keeps the phone awake while she is on. The assistant is named
  Wanda on every KiroCrew surface. Recorded in
  [`docs/CHANGE-2026-09-15-voice-persistence-and-wanda.md`](docs/CHANGE-2026-09-15-voice-persistence-and-wanda.md).

- The panel's Settings tab carries a live permission mode for the reviewed
  read-only requests (Ask / Trust for this call / YOLO kept on), and the app
  page auto-detects the Trusted Tailnet host from KiroCrew's own dashboard URL
  (or the page's secure host on the phone). Recorded in
  [`docs/CHANGE-2026-09-16-permission-modes-and-tailnet-detect.md`](docs/CHANGE-2026-09-16-permission-modes-and-tailnet-detect.md).

The app deliberately does not store provider keys or Agentic Voice bearer
tokens. The shared control credential is read from the exact macOS Keychain
item at runtime. A configured model is not treated as live: the exact model
must be advertised by the target Gateway and pass a bounded canary.

## KiroCrew Secrets boundary

KiroCrew has an encrypted, owner-only vault at Settings → Secrets. Its supported
purpose is KiroCrew/MCP credentials, referenced by consumers as `secret://NAME`;
the App Kit token cannot read secret values. This app therefore never imports or
proxies the general KiroCrew vault, and a vault entry does not automatically
configure Agentic Voice. Voice provider credentials currently use Agentic Voice's
authenticated owner-private speech-profile path. A future connection to the
KiroCrew vault must be a narrowly scoped, owner-authorized broker for named voice
providers—not generic app access to all KiroCrew secrets.

The full authority and runtime split is documented in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Runtime boundary

The package now has a control-plane adapter, but it is not a replacement for
Agentic Voice’s native audio socket. `GET /api/voice/control` is an
authenticated, redacted readback; `PUT /api/voice/providers/xai` forwards a
write-only speech profile to Agentic Voice; and
`GET /api/voice/runtime-health?agentId=...` checks the local runtime health
contract. Direct xAI realtime is usable only after an owner-run bounded canary
qualifies the exact {model, voice, instructions, allowToolProposals} tuple; any
change fails it closed until the canary re-runs, and
`/api/voice/runtime-health` reports the current state. OpenRouter has a
separate owner-private speech profile and committed-turn adapter, so it remains
available only when that exact runtime reports ready, never silently routed
elsewhere. The current
Agentic Voice provider profile state is owner-private but is not the KiroCrew
AES-GCM vault; credential-storage hardening or Keychain-backed acceptance is a
required gate before paid cloud use.

## Install and build

```sh
cd agentic-voice-crew-bridge/ui
npm ci
npm test
npm run build
cd ..
python3 -m unittest discover -s tests -v
cd ..
kirocrew app install ./agentic-voice-crew-bridge
```

Build before installing, so the install carries the fresh `ui/dist/`.

Installation and runtime acceptance are recorded separately in the dated live
acceptance receipt. Rebuilding the package alone never proves that the currently
installed KiroCrew process loaded the candidate.

## Caps and enforcement boundary

The UI and backend provide an app-action policy gate. It can refuse cloud
actions when no authoritative usage receipt exists, and it refuses requests
that exceed configured caps. This is not a global KiroCrew cap for actions
initiated outside this app. Global enforcement requires the Agentic Voice
gateway and KiroCrew runtime to accept the same policy and emit authoritative
usage receipts.

The app keeps these units separate:

- voice audio minutes;
- KiroCrew agent wall-clock minutes;
- provider tokens and currency;
- tool calls per turn.

Unknown usage is not estimated from a model name.

## Next acceptance gates

1. Install in an isolated target Gateway and verify the app manifest and backend.
2. Read the effective model list and select exact provider-qualified IDs.
3. Run one bounded voice canary for local and direct Grok/xAI routes where each
   is advertised. Keep OpenRouter blocked until its implemented committed-turn
   adapter passes the separately authorized three-stage canary.
4. Harden/accept Agentic Voice provider credential storage, then connect it
   through its authenticated control plane and verify a
   completion, approval, failure, and proactive notification receipt.
5. Verify phone output on the physical device through the approved gateway.
6. Verify cap refusal at the app gate and again at the voice/runtime authority.
