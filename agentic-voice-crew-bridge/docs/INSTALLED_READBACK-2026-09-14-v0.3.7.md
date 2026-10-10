# Installed readback — 2026-09-14 (v0.3.7)

This receipt distinguishes installed/package acceptance from paid-provider and
physical-device acceptance. It contains no token, API key, signed URL, audio,
or transcript.

## Accepted

- KiroCrew's supported in-place app update changed the enabled installation
  from v0.3.6 to v0.3.7 while preserving its `data/` directory and app secret.
- The installed package matches reviewed source digest
  `bcc133683cb70093c4ee8dbac6d6b47533252b95aa01f9e425da495e822d8b00`;
  the only tree differences are host-owned `installed.json` and ignored source
  dependency directory `ui/node_modules`.
- The installed Gateway proxy returned direct-xAI runtime health from deployed
  Agentic Voice revision `3e5f3c3fc8aa3db2ac92eb005603986ffdb95ade`.
- Qualification state now crosses every layer without exposing a credential:
  `credentialConfigured=true`, `qualificationReason=receipt_missing`, and no
  cloud connection initiated.
- Local Nemotron VoiceChat remained `ready` on the same deployed revision.
- Package verification passed 42 backend tests, 15 mounted UI tests, and 32
  static checks. Agentic Voice passed 951 tests and 36 subtests.

## Not accepted

- The saved xAI credential is rejected by xAI's non-inference model-catalog
  preflight. No paid attempt or profile mutation occurred during that check.
- Direct xAI remains fail-closed until a fresh key authenticates, offers the
  selected realtime voice model, and one explicitly authorized bounded metered
  canary commits a source- and profile-bound qualification receipt.
- OpenRouter composed voice still lacks accepted authoritative provider
  identity for its STT/TTS stages and remains qualification-pending.
- Physical iPhone microphone, speaker, and live approval interaction remain an
  owner-operated acceptance gate.
