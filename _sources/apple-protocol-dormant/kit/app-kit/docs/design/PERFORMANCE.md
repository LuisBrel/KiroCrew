# Frontend performance and content integrity

## Measure, do not decorate around slowness
Use Instruments to find unnecessary or expensive SwiftUI updates, main-thread work, hitches and memory growth. Record device model, OS/build, data size and operation. A simulator impression or a fast Linux unit test is not evidence of native scrolling performance. [D09: Instruments](https://developer.apple.com/videos/play/wwdc2025/306/).

## Photo-heavy workflow
Decode/downsample images outside view body at bounded display sizes. Store original media separately from thumbnails and preserve their provenance. Use stable IDs and bounded caches; cancel work when views disappear. Never silently overwrite the original with a compressed display copy. Handle rotation, orientation metadata, corrupt files, iCloud-only selections, cancellation and permission denial explicitly.

Persist before reporting success, and do not run database migrations, full image decoding, archive expansion or report layout synchronously during rendering. Keep a recoverable draft when an operation is interrupted. For long work show real progress where measurable and otherwise an honest indeterminate indicator.

## Material budget
The reference glass action group is small and only for controls. Don't multiply effect containers per image/list row. Compare the native plain and glass versions when custom effects are introduced. Offscreen effects, repeated animations and blur layers must justify their cost.

## Proposed benchmark scenarios (not measured results)
Define an agreed data budget before coding: small job; 50-photo job; many jobs; 200-photo stress job; unusually long captions; low storage; returning after background interruption; a restored archive. Measure cold launch, opening a job, scrolling, thumbnail peak memory, report completion/cancellation and restore integrity on an older supported device and a current device. Set actual budgets after baseline profiling; do not turn invented numbers into release claims.

## Visible correctness is part of performance
A quick but incomplete report is a failure. A placeholder that never resolves is a failure. Keep image dimensions stable while loading, label errors, and let the user retry or remove a reference intentionally. Verify generated output independently of the on-screen preview. The kit does not yet implement this production pipeline.
