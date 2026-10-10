# Change 2026-09-15 — Voice panel "Settings" tab

## What

The Voice orchestrator panel gains a fourth tab (**Settings**):

- **Playback speed** — live, client-side: 0.75x / 0.85x / 1x / 1.15x / 1.3x /
  1.5x, applied to her audio via `AudioBufferSourceNode.playbackRate` from the
  next frame, persisted in localStorage (`kirocrew.voice.playbackRate`).
  Pitch shifts slightly with speed (no time-stretch).
- **Voice (man / woman / options)** — readout pointing at the one place it can
  be changed safely: the Agentic Voice app's xAI speech profile.
- **Language** — she follows the language you speak; pinning one belongs in the
  profile instructions.
- **Tools switch** — off on this route today; enabling lives in the app profile
  ("Allow enabled tools to be offered for explicit approval").
- **Permissions** — states the design: proposals-only, one-shot review; no
  trust / YOLO mode exists.

## Why the profile controls are not live switches here

The xAI qualification is bound to the exact tuple (model, voice, instructions,
allowToolProposals). Editing any of them in this panel would leave the route
fail-closed until a fresh qualification canary runs — which is owner-side work
in the Agentic Voice app, not something this app can perform. The tab therefore
makes the constraint visible instead of offering switches that would silently
break the route.

## Activation and evidence

- UI-only change: activates on the next panel page load (no backend restart).
- 19 UI tests (new: settings tab persists and applies the speed) + 46 backend
  tests green; bundle SHA-256 prefix `aeacf006...`.
