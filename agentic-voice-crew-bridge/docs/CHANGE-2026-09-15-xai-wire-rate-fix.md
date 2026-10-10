# Change 2026-09-15 — xAI wire rate fix (1.5x fast playback)

**Symptom.** On the phone the Grok voice spoke about 1.5x too fast with a
raised pitch ("super fast, super weird").

**Root cause.** The bridge declared `outputSampleRate: 24000` for the
`xai-grok-voice-think-fast-2` route (`VOICE_WIRE_DEFAULTS`). The runtime
normalizes upstream xAI 24 kHz audio to its canonical 16 kHz model WS
(`CANONICAL_INPUT_RATE`; the runtime adapter resamples and re-tags the events)
and sends **binary** frames to the browser with no per-frame rate tag, so the
panel played 16 kHz content at its declared 24 kHz — exactly 1.5x fast and
pitched up.

**Fix.**

- `VOICE_WIRE_DEFAULTS["xai-grok-voice-think-fast-2"]` output 24000 -> 16000.
- Comment updated with the contract rationale.
- Regression test
  `test_direct_xai_wire_matches_the_runtimes_canonical_16khz_contract`.
- The OpenRouter composed-TTS route keeps its 24 kHz declaration (its own
  service streams 24 kHz), and a runtime-supplied `wire` from health still wins.

**Evidence.**

- Live readout before the fix: panel-facing wire output 24000 (probe of the
  running backend); fresh-process readout after: 16000.
- 46/46 backend tests green in the source repo and the installed copy.
- Activation: the app backend must restart to serve the new wire (Settings ->
  Apps -> off/on) and the panel page reloaded; no voice-repo change required.

**Related.** The same session surfaced that the direct xAI route has zero tools
attached (`allowToolProposals: false` in the speech profile; the reviewed tool
registry has no KiroCrew tools). That is a separate, deliberate gate — see
`workspace/voice-proxy-roadmap.md`.

**Superseded 2026-09-17:** tools-on is live, and the tools-on contract was fixed
by the relay's nested-tool normalization (`_normalized_provider_session`); the
profile is certified with `allowToolProposals: true`.
