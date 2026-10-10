# Change 2026-09-15 — benign barge-in cancel race no longer reads as an error

**Symptom.** Occasionally during a live session the panel showed
`Cancellation failed: no active response found`.

**Root cause (upstream, Agentic Voice runtime).** The runtime cancels the
provider response to stop playback on barge-in. Two cancel sites exist in
the Agentic Voice runtime's voice-service module:

- ~line 2293 (barge-in commit path): guarded by `not response_complete.is_set()`,
  but a completion in flight can still race the cancel.
- ~line 3186 (normalized `state == interrupted`): **no completion guard** — it
  sends `response.cancel` even when no response is active.

When the cancel lands after the response completed, the provider answers
`no active response found` and the runtime forwards it as an error event.
Nothing failed and nothing leaked — it is a race, not a session fault.

**Fix on this side (panel).** Error events matching `no active response found`
render as a muted detail line ("Barge-in raced a finished response (harmless).")
instead of a red session error. Every other error still surfaces unchanged.

**Upstream improvement (voice-app workstream).** Add the completion guard to the
~3186 cancel site and/or swallow the provider's no-active-response reply at both
sites. Tracked in `workspace/voice-proxy-roadmap.md`.

**Evidence.** 20 UI tests (new: benign race → detail, real error → alert) and
46 backend tests green; bundle SHA-256 prefix `a11aa552...`.
