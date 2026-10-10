# Screen and state contracts

`design/screen-contracts.json` is the canonical inventory. "Not implemented" is a valid implementation status, never a passing release state.

## Jobs
Show genuine saved jobs or an honest empty state. Keep New job in a familiar location. Preserve list position after returning. Search/filter should not destroy the underlying list or imply deletion. Long names wrap sufficiently to distinguish sites. Empty search results and an empty database need different explanations. Loading errors must not render as "No jobs".

## Job detail and observation editor
Group evidence in the user's before/work/after order. Multiple photos are allowed by product design but remain implementation work. Reordering must offer an accessible alternative to drag gestures. Preserve notes if a photo import fails. Distinguish unsaved, saving, saved and failed; announce failure and retain the draft. A synthetic sample must never display a genuine saved badge.

## New job
Focus the title when helpful, allow keyboard submission where safe, show inline actionable validation, retain input after failure and reset it only after success or explicit cancellation. Destructive dismissal needs confirmation once durable editing is introduced; this is not permission to change the current prototype's explicitly disposable sample semantics.

## Report preview
Preview the actual generated document. Indicate generation without a fake percentage. A broken image gets a visible recoverable warning, not a silently omitted observation. Test A4/Letter, pagination, long words, captions and non-Latin text in the real PDF engine. Share means the system accepted a share request—not that a customer received it.

## Backup/restore
Name the archive, include a data summary and explain unencrypted archive sensitivity unless actual encryption exists. Preview import, validate before replacing anything, distinguish merge/replace decisions, retain a rollback path. No success screen before the transactional restore and reopening checks finish.

## Pro unlock
Show only product benefits that exist. Use StoreKit-localized price and purchase state; distinguish pending approval, user cancellation, failure, restored access and empty restore. No fabricated crossed-out price, countdown, preselected trial or disguised close button. Preserve data/export access during verification trouble. This is a one-time purchase hypothesis, not a subscription screen.

## Settings
Explain local data storage accurately, backup limits, support, app/build version, restore purchase and data deletion. Do not promise "no data leaves this device" if a later SDK, share action or cloud feature changes that claim. Adding diagnostics changes the privacy review.

## Interaction completion
A screen is unfinished until error, interruption, back/dismiss, keyboard, large-text and assistive-technology behavior have been exercised. The native gallery provides fixtures, not production state management. See [acceptance loop](../../workflows/16_PREMIUM_FRONTEND.md).
