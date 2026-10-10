# Change log

This is the Agentic Voice Crew Bridge app's change log, built from the consolidation round reports. Versions up to 0.3.7 are not described in the round reports; README.md lists the dated 2026-09-15 and 2026-09-16 additions without version numbers.

## 0.3.8: review fixes and its own conductor

- Round 14 work; the round report is dated 2026-10-02. (source: r14-pipeline-voice-crossapp.md)
- The app ships its own `agentic-voice-crew-bridge-conductor`; it is listed in `app.json` and the `Conductor` folder points at it. (source: r14-pipeline-voice-crossapp.md)
- Usage and caps: reading `/api/usage` can no longer erase a concurrent reservation (a cap bypass); a reservation open at midnight is carried over; the cloud spend cap is now read, and 0 refuses cloud use. (source: r14-pipeline-voice-crossapp.md)
- Config and credentials: choosing the `openai` provider no longer crashes after the credential is forwarded; an unreadable `config.json` is no longer overwritten with defaults (409 instead); concurrent writers no longer share one temp file. (source: r14-pipeline-voice-crossapp.md)
- Runtime health no longer follows redirects or ambient proxies, and the backend imports on Windows. (source: r14-pipeline-voice-crossapp.md)
- Models: GPT Audio Mini is catalog-only, not selectable; the highlight names the OpenRouter route. (source: r14-pipeline-voice-crossapp.md)
- UI: the chip's Settings readout looks for provider `grok`, as the catalog names it; non-startable profiles are not selectable; the header says Wanda; a busy flag no longer sticks after a chat switch. Fixed in the UI source and the shipped bundle. (source: r14-pipeline-voice-crossapp.md)
- README, architecture, verification and skill docs now match the code; recorded in `docs/CHANGE-2026-10-02-review-fixes.md`. (source: r14-pipeline-voice-crossapp.md)
