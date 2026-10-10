# Agentic Voice Crew Bridge boundary

This package is the KiroCrew App Kit control surface. It is not a replacement
for KiroCrew core, the Agentic Voice audio runtime, or a provider gateway.

## Authority map

| Concern | Authority | App responsibility |
| --- | --- | --- |
| Tasks, slots, approvals, tools, and execution receipts | KiroCrew | Request work through the signed App SDK proxy; never claim execution from a request response alone. |
| Microphone, realtime audio, barge-in, speech output, and phone routing | Agentic Voice | Open its canonical WebSocket only after exact readiness; stop media/socket on close, idle, error, or the hard limit. |
| Provider credentials and upstream connections | Agentic Voice owner gateway | Forward only through the reviewed owner-authenticated control plane; never read the general KiroCrew vault. |
| Provider tokens/USD and audio-minute receipts | Provider or Agentic Voice gateway | Treat missing or non-authoritative usage as unavailable; cloud admission fails closed. |
| Per-chat entry, requested voice route, and admission limits | This package | Render one composer chip; persist only app policy and app-admitted usage; label it as non-global enforcement. |
| Loop ownership, wake cadence, cycle cap, runtime cap, and stop state | KiroCrew auto-nudge | Use `/api/autonudge`; do not run a browser timer or shadow scheduler. |

## Credential rule

KiroCrew Settings → Secrets is an encrypted, owner-only vault for KiroCrew/MCP
consumers. App Kit tokens cannot retrieve its values. A `secret://NAME` reference
must never be resolved by this app backend or copied into an Agentic Voice
provider profile. A future integration requires a narrowly-scoped host broker
for named providers, with explicit owner authorization and redacted readback.

The standalone preview has fixture data and must never receive a real key. In a
live host, the xAI field remains disabled until Agentic Voice control is
authenticated; the bridge forwards a key once and clears its local field. This
does not make the current Agentic Voice owner-private profile store equivalent
to the KiroCrew encrypted vault, so paid cloud calling remains a release gate.

## Composer control

The manifest contributes `voice-orchestrator` through
`contributes.sessionControls`. KiroCrew mounts `ui/dist/session-control.mjs`
beside the composer and hands it the exact active `sessionKey`, folder identity,
and working directory. The package also contributes its own product page (`ui.pages` -> "Wanda", route `/apps/agentic-voice-crew-bridge`).

The four compact views are:

1. **Voice** — exact route, idle stop, hard stop, start/stop, and runtime state.
2. **Loops** — add or modify the instruction and start, stop, or clear the KiroCrew-native loop with idle/cycle/wall-clock caps.
3. **Safety** — approval, phone, and ownership boundaries.
4. **Settings** — playback speed, the xAI voice/tools profile editor (saving
   requalifies the route), and the permission mode: Ask, Trust for this call, or
   YOLO kept on.

The live call outlives the control. Closing the popover, switching chats or
backgrounding the device does not stop it; only Stop, the idle limit, the signed
hard limit, or a lost connection ends it. The session lives at module scope: a
re-opened control re-attaches, and Stop targets the chat the call started in.
KiroCrew loops are separate durable KiroCrew records and continue until their
KiroCrew stop/cycle/runtime boundary is reached. Explicit Stop reports an
uncertain backend release instead of hiding a failed signed stop request, and
distinguishes a released reservation from one already expired or finalized.
The browser hard timer starts at admission, including microphone and socket
setup time. The backend deliberately retains its active record until an
explicit stop because deleting a lease cannot prove that a live audio socket
closed; runtime-enforced expiry remains a release gate.

## Runtime sequence

1. The user selects a voice-agent profile and app policy.
2. The app checks its local admission caps.
3. The app reserves the selected maximum duration before opening media.
4. Agentic Voice admits the exact requested backend before the WebSocket is useful.
5. KiroCrew/Agentic Voice create task/tool/approval receipts; Grok cannot self-approve.
6. Agentic Voice speaks only receipt-backed status and routes audio to the
   accepted computer or phone output.
7. The app displays requested, advertised, selected, effective, and completed
   values separately; unknown provider usage is never estimated.

The browser sends mono PCM16 at the `inputSampleRate` declared by the admitted
runtime and plays PCM16 at its separately declared `outputSampleRate`. The
OpenRouter composed route declares 16 kHz input and 24 kHz output. It sends an
explicit commit after bounded silence. It asks the OS for echo cancellation,
noise suppression, and automatic gain control. These requests are preferences,
not proof of acoustic duplex acceptance; a physical microphone/speaker canary
remains required.

## Phone link boundary

KiroCrew's mobile link and Agentic Voice's voice WebSocket are separate:

- the KiroCrew link authenticates the dashboard through Tailscale Serve;
- the voice socket must be loopback or the exact owner-configured
  `integration.trustedTailnetHost` `wss://...:8443/ws` endpoint. It must be a
  lowercase MagicDNS hostname ending in `.ts.net`; the default empty value
  disables remote routing. Arbitrary remote HTTPS/WSS URLs are rejected before
  a bearer or socket is used;
- Safari must grant microphone access to that HTTPS origin.

A desktop canary proving the signed URL exchanges into `mc_token_*` cookies does
not prove the iPhone can reach the Tailnet service. On the phone, first open the
Tailnet `/api/health` URL, then use a newly minted link, then grant microphone
access. Keep the Mac gateway loopback-only behind Tailscale Serve.

The package can be installed independently in an isolated KiroCrew target. No
feature in this document authorizes edits to or installation into KiroCrew core.
