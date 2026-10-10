---
name: voice-crew-operations
description: Operate the Agentic Voice and KiroCrew bridge with receipt-bound summaries, explicit approvals, exact model IDs, and fail-closed budgets.
---

# Voice Crew Operations

Use this skill only for the Agentic Voice Crew Bridge app. KiroCrew remains the
authority for sessions, tools, approvals, and task receipts. Agentic Voice
remains the authority for speech, provider profiles, and audio output.

## Routing

- Use the configured role route for the operation.
- Expose voice-agent profiles only. The current direct xAI profile is
  `grok-voice-think-fast-2.0`; `grok-voice-think-fast-1.0` is a deprecated
  compatibility profile and must not be the default.
- The compact selector offers only the reviewed OpenRouter committed-turn Grok
  pipeline (`openrouter-grok-voice-pipeline`: STT -> grok-4.6 -> TTS, tools
  disabled). Never describe it as a duplex realtime socket. GPT Audio Mini is
  catalog-only and must not be offered or selected.
- Local voice uses the advertised Agentic Voice modular cascade backend.
- Preserve exact provider-qualified model IDs returned by the live Gateway.
- Never substitute a similarly named Grok or OpenRouter model.
- A model catalog row, picker item, or manifest value is not runtime proof.
- Record `requested`, `advertised`, `selected`, and `completed` separately.

## Voice and summaries

- Speak only from verified `chat_done` and `approval` receipts (the two the
  chip subscribes to); a failure is reported from its own readback.
- State what is observed, what is pending, and what is unknown.
- Do not claim a task finished because a slot stopped streaming or a UI badge
  changed.
- Keep proactive announcements quiet while state is unchanged.

## Actions

- Ask for confirmation before sending a message, stopping a task, approving a
  tool, changing a model, or changing the output target. The one exception is
  the owner's own choice: in Trust or YOLO mode the reviewed read-only request
  set is auto-approved through the same one-shot gate; Ask (the default) never is.
- Target only app-owned sessions and respect linked-session refusals.
- Never execute a provider tool directly from a draft voice command.
- Preserve the proposal -> approval -> execution -> receipt sequence.

## Budgets

- Check the app policy before every app-initiated action.
- Stop when a configured voice-minute, agent-minute, turn-minute, total-minute,
  cloud-spend, or tool-call cap is reached.
- Treat missing authoritative cloud usage as blocked when the policy requires a
  usage receipt; never estimate currency from a model ID.
- Keep voice minutes, agent wall time, provider tokens, and currency distinct.
- The panel's compact counter is the app-ledger readback (today / rolling
  7-day / rolling 30-day admitted minutes); it is informational and never a
  substitute for the authoritative usage receipt.

## Output

- Use the configured output target: `computer`, `phone`, `both`, or `silent`.
- Changing output during an active call requires a deterministic session
  transition; do not silently duplicate or drop audio.
- Phone delivery is not accepted until physical-device playback is verified.
