---
name: production-sop-youtube
description: The YouTube production order for Pipeline Studio, from approved brief to a publish request Luis approves. Adapted from Venture's youtube-production SOP and extended to phases A-F/P.
---

# YouTube production SOP

Staged procedure, run by studio-director one step at a time. Adapted from Venture's
`sops/workflows/youtube-production.md`, which stays as it is in Venture. Every step
writes a studio hand-off; each step's output is the next step's data.

| # | Step | Owner | Output | Mode | Gate |
|---|---|---|---|---|---|
| 1 | research | studio-researcher | research packet | read only | none |
| 2 | slate and treatment | studio-showrunner | slate, treatment | draft | G1 Greenlight |
| 3 | script | studio-writer (+ researcher sign-off) | locked script | draft | G2 Script lock |
| 4 | shot list and boards | studio-storyboard | shot list, board prompts | draft | none |
| 5 | voice and captions (C1-C2) | studio-voice | takes plan, subtitles | draft | G8 when it applies |
| 6 | look and characters | studio-art-director, studio-character-designer | look bible, view sets | draft | G3 Look and character lock |
| 7 | shot specs | studio-shot-designer | one spec per shot | draft | none |
| 8 | keyframes and motion | studio-generation-operator, studio-vfx | run requests, receipts, takes | run tab | G4 Paid call per cloud call |
| 9 | sound and music (C3) | studio-sound | mix plan, licensed cue sheet | draft | G9 when it applies |
| 10 | edit and review | studio-editor, studio-continuity-qa | fine cut, review note | draft | G6 Final cut |
| 11 | provenance and package | studio-rights-provenance, studio-packaging | GenAI log, disclosure sheet, package | draft | none |
| 12 | publish request | studio-channel-manager | publish checklist for Luis | irreversible, Luis acts | G7 Publish |

The publish step keeps Venture's three conditions: the package is accepted
(`P0_ACCEPTED`), Luis approved it (`APPROVAL_ROUTER_ACCEPTED`), and the credentials stay
with Luis (`PUBLISHING_CREDENTIALS_BROKERED`), so no agent ever holds them.

On a denied or unavailable gate: stop with `DENIED` and do not route around it.
On a failure: record it, keep the evidence, and stop that step.
