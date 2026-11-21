# Validation Report

Date: 2026-10-31  
Scope: research package, five installed skills, deterministic validators, local
prototype, and remaining safe product surfaces

## Results

| Check | Result |
|---|---|
| JSON parse across research artifacts | 64 files valid |
| Course-grounded tutor skill | `quick_validate.py`: valid |
| Learning assessment studio skill | `quick_validate.py`: valid |
| Assessment validator positive fixture | Passed |
| Assessment validator mutated point total | Rejected as expected |
| Study Loop validator valid sequence | Passed |
| Study Loop validator skipped phase | Rejected as expected |
| HTML parser sanity | Required document tags present |
| Markdown internal links | 3 checked, 0 missing |
| Browser practice formats | 6/6 exercised |
| Keyboard-only ordering | Passed with final order and feedback |
| Trivia reveal | Passed |
| Exam answer persistence | Numeric answer `64` restored across Back/Next |
| Hidden exam key before submit | Passed; no released-key state in learner page |
| Exam grading/result | 5/5, 100% |
| 390 x 844 active-exam layout | Passed |
| 320 x 700 Documents and Coursebook page viewport | Passed without page-level horizontal overflow |
| Tool catalog invariant | 9 apps, 18 tools |
| Microapp bridge evidence | Four explicit unknowns recorded |
| REA live server | `rea-agents` 6.8.0, 229 MCP tools, protocol 2025-06-18 |
| Learning Hub full suite | 1,442 passed, 316 skipped, 336 subtests passed |
| Installed Learning Hub version | `0.23.5` read back from KiroCrew |
| Installed candidate integrity | 1,313/1,313 files matched; zero missing or mismatched |
| Learner-data preservation | 3,932-file before/after hash manifests identical |
| Learning Hub 0.23.6 full suite | 1,748 passed, 16 skipped, 336 subtests passed with real Chrome |
| Installed Learning Hub 0.23.6 | Gateway readback version `0.23.6`, enabled, zero registration errors |
| 0.23.6 candidate integrity | 1,318/1,318 files matched; zero missing, unlisted or incomplete |
| 0.23.6 learner-data preservation | 5,228-file before/after SHA-256 manifests identical |
| Learning Hub guided reading visual preview | Reading phase, current-phase map, and docked guide rendered |
| Learning Hub Course Radio visual preview | Episode, speed, download, transcript seek, current line, light and dark themes rendered |
| Learning Hub Guided Study live flow | Warm Up, Reading, Deep Dive, 2/2 quiz result, and Summary completed |
| Learning Hub mock exam live flow | Draft autosave, reload restore, submission, score and debrief completed |
| Final update restore | Completed Study Loop summary restored from server state in `0.23.5` |
| Radio Syntea machine transcription | 16/16 episodes, 1,734–2,527 words each; no placeholder transcripts |
| Radio Syntea aggregate analysis | 198.3 minutes, mean 12.4 minutes, 171 words/minute, 284 question marks |
| SHA-256 manifest | `SHA256SUMS`; validated after creation |

## Additional completed coverage

- Full Study Loop from Reading through a personalised four-turn Deep Dive,
  two quiz rounds, 6/6 summary, and progress handoff.
- Fresh coursebook mount, zoom, fit-width, and scroll.
- Fresh Documents mount, folder navigation, and 45-page PDF preview.
- Radio playback, transcript seek, and pause.
- Light/System theme and Bigger/Standard font-size persistence.
- Course switch to Mathematics: Analysis and back to Computer Vision.
- Contradictory assessment constraints rejected correctly.
- Live-state prompt refused to fabricate unavailable numeric progress values.
- All six Learning Hub assessment formats are represented by validated server contracts;
  single choice, multiple select, matching, ordering, numeric and open response each have
  a tested grading path or explicit partial-credit behaviour.
- The Learning Hub Study Loop restores phase and evidence from the server, opens the real
  guide beside Reading, and keeps quiz attempts linked to normal spaced review.
- All 16 radio episodes were transcribed locally for aggregate style evidence. Whisper
  output is research evidence, not an official transcript or quotation source.

The package currently contains 156 image captures, 20 raw probe/capture files,
and 297 checksummed research files before the manifest itself, excluding local
Python bytecode caches.

## Interpretation boundary

This report validates the captured behavior, the research artifacts, the
assessment control script, and the local clean-room prototype. It does not
establish production readiness for Syntea or for a future application.

The Learning Hub test counts are source and test-environment results. Separately,
the final `0.23.5` candidate was installed and hash-verified in the live KiroCrew
runtime, its learner-data manifests were unchanged, and the completed Study Loop
summary restored after update. KiroCrew restarted during a later optional approval
canary and expired the local browser session; further live interaction now requires
the user to sign in again.

The later `0.23.6` update moved Guided Study inside Tutor, replaced native selectors,
made Warm Up feedback server-checked and answer-key-safe, and corrected narrow-layout
ordering. Its authenticated Gateway readback, backend course-route canary, candidate
integrity and 5,228-file learner-data preservation check all passed. A post-update Ego
screenshot was stopped by a Chrome notification permission prompt; the four new visual
captures are local harness renders of the shipped source, not claims of live visual
acceptance.

The minified Syntea Trainer bundle exceeded bounded REA semantic-analysis
deadlines. Static implementation details remain partial; the browser behavior
documented here was independently observed.
