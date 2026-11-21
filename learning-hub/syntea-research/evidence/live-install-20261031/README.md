# Learning Hub 0.23.5 Live Acceptance

Date: 2026-10-31

## Final installed build

- App: `learning-hub`
- Installed version: `0.23.5`
- Install candidate:
  `/Users/luisbrel/Desktop/kirocrew_apps/learning-hub/data/install-candidate-20261031-guided-assessment-r9`
- Candidate files: 1,313
- Candidate source hash:
  `e25a8a9ed16cb32256664443e3351841e97d64bc5293e87ccae4e0f98634e558`
- Installed files checked against candidate: 1,313 matched; 0 missing; 0 mismatched.
- KiroCrew update receipt: `v0.23.4 -> v0.23.5`.

## Learner-data preservation

- 3,932 installed app data files were hashed before and after the final update,
  excluding logs and Python bytecode caches.
- Before/after manifest hash:
  `b892796393c7b8b743d9013c831ae03a89ec64146ad2b36c7c31d7feb280198a`.
- The before and after manifests were identical.
- Detailed copies:
  `/Users/luisbrel/Library/Application Support/ChatWorkspaceSafety/evidence/learning-hub-0.23.5-preinstall-20261031/`

## Validation

- Full Learning Hub suite: 1,442 passed, 316 skipped, 336 subtests passed.
- JavaScript syntax checks and `git diff --check`: clean.
- Candidate provenance check: 1,313 expected files, 1,313 present, zero hash
  mismatches, no incomplete files.
- Installed version and module cache-bust query read back as `0.23.5`.

## Live product evidence

- Guided Study reached Selection, Warm Up, Reading, Deep Dive, Quiz, and Summary.
- Deep Dive completed a recorded exchange and passed one exchange into the quiz.
- Guided quiz completed 2 of 2 and reached the evidence-based Summary.
- Mock exam saved a draft, restored an exact answer and flag after reload, was
  submitted, and rendered score, per-unit results, answer release, and debrief.
- Course Radio showed a real episode, waveform/player, speed control, download,
  transcript, and cue navigation.
- The final 0.23.5 install restored the completed Study Loop summary from server
  state after update.

## Important boundary

KiroCrew restarted during the final optional approval-canary setup and its local
browser session expired. The installed app, file integrity, and learner data were
already verified before that restart. Re-authentication is required before further
live interaction; no credentials or sign-in URL were retained.

Syntea's proprietary source, course content, images, CSS, and branding were not
copied. This implementation is a clean-room functional reconstruction with its
own interface and assets.
