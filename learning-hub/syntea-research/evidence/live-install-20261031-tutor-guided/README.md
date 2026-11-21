# Learning Hub 0.23.6 Tutor-hosted Guided Study acceptance

Date: 2026-10-31

## Installed state

- Repository: `nibelung-vault/kirocrew_apps` (`1414204383`)
- Source base commit: `abc8321301e96a49ffa3d3447f3e53a6802931fa`
- Worktree: `/Users/luisbrel/Desktop/kirocrew_apps`
- Candidate: `learning-hub/data/install-candidate-20261031-tutor-guided-final`
- Installed root: `~/.kiro/crew/apps/learning-hub`
- Gateway readback: version `0.23.6`, enabled, lifecycle `gateway`
- Candidate source hash: `679e0050cdd59b298181bfe0c6c56662b1678b904f43ec740aa5593e5cfb9cec`
- Candidate integrity: 1,318 expected, 1,318 present, 1,318 hashes matched,
  zero missing or unlisted files, no `.incomplete` marker
- Registration: 11 agents, 5 skills, 10 MCP servers, zero registration errors
- Backend route canary: `GET /apps/learning-hub/api/courses` returned HTTP 200

## Behaviour delivered

- Guided Study is an inner Tutor surface beside Tutor chat, not a global tab.
- Home's Guided Study action opens the Tutor workspace with Guided Study selected.
- The scope selector groups Course, entire Unit, and numbered sections.
- Learning Hub's custom listbox replaces native OS pickers while retaining hidden
  native selects for compatibility.
- Warm Up checks all answers on the server, then shows correct/incorrect results,
  the correct match and an aggregate result before Reading can start.
- Warm-up answer keys remain server-only in learner-facing payloads.
- Narrow layouts show the study work before the progress/saved-state rail.

## Validation

- Full suite: 1,748 passed, 16 skipped, 336 subtests passed.
- Browser checks ran with a real Chrome executable, not the skip path.
- Learner data: 5,228-file SHA-256 manifest unchanged before/after update.
- Before: `evidence/learning-hub-install-data-before.sha256`
- After: `evidence/learning-hub-install-data-after.sha256`

## Visual evidence

- `evidence/learning-hub-redesign-tutor-guided-final.png`
- `evidence/learning-hub-redesign-grouped-scope-final.png`
- `evidence/learning-hub-redesign-warmup-feedback-final.png`
- `evidence/learning-hub-redesign-mobile-content-first-final.png`

These are local browser-harness captures of the shipped source. A post-update
Ego live screenshot was not completed because Chrome presented a notification
permission prompt and handed control back to the user. Installation and backend
acceptance were verified independently through the authenticated Gateway.

## Boundaries

- No commit, push, PR, or GitHub Actions action was performed.
- No Syntea source, proprietary content, CSS, artwork, or branding was copied.
- One warm-up attempt is practice evidence, not a durable mastery verdict.
