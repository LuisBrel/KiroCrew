# Project context — stable decisions and explicit proposals

## Objective and boundaries
Build and validate a first sellable Apple app, starting with FieldBrief (unverified working name): a native local-first job-photo/report utility for solo maintenance professionals. Product choice and pricing are hypotheses backed by limited competitor/review research, not revenue forecasts or proven willingness to switch.

V1: iPhone-first with adaptive iPad UI; Swift/SwiftUI; local persistence and owned media; before/after observations; repeatable PDF export; restorable backup; non-consumable StoreKit Pro unlock. Proposed free scope and pricing remain owner decisions. Export, access to owned records and deletion must not disappear because purchase verification temporarily fails.

Not V1: custom accounts, hosted backend, automatic sync, AI-generated findings, subscriptions, social/UGC hosting, contractor payment processing or certified inspection/legal claims. Conditional skill coverage is available without silently expanding scope. A Mac editor/direct-distribution app is a separate later decision.

## Human and environment
The owner uses a Mac Studio. Exact hardware/OS/Xcode, local path, remote repository, account status, bundle IDs, product IDs, final name, test devices and legal/business identity must be inspected/confirmed, not inferred from historical suggestions. No private Apple account was accessed. No tool has been installed on the owner's machine by this package.

## Context order
1. Root steering and implementation status.
2. Selected skill bodies and linked workflows.
3. Actual repository code/config and test evidence.
4. Canonical gate/source registries and current official source review.
5. Product specs and ADRs; market material is background, not a binding technical rule.

Higher-priority platform/user instructions still govern. Conflicts between current official rules, old notes, code and owner intent must be surfaced and resolved, never silently averaged. Local instructions cannot grant permissions that the agent client or owner has not granted.

## Definitions
- **Documented:** procedure/specification exists.
- **Implemented:** code exists and is wired to the selected target; not automatically tested.
- **Verified:** relevant tests/review were actually run on the exact version/environment and evidence retained.
- **Release-ready:** all applicable gates and owner decisions are satisfied for a named candidate; still not Apple's approval.

`KIT_ROOT` and `REPO_ROOT` follow [bootstrap contract](../steering/BOOTSTRAP_CONTRACT.md). Local checkpoint files are not a background autonomous agent system. The kit enables a deliberate bounded workflow using the owner's chosen coding client.

## Frontend direction (v2.2)
Native-first and content-centered. System navigation/control materials; calm legible job/photos/report content. The proposed iOS 17 minimum is retained, while iOS 26 custom styling uses availability guards. Brand palette/name/icon are provisional. The Debug gallery is synthetic engineering reference, not a delivered product or marketing capture. [Design contract](../../design/README.md) defines token/state/rubric ownership.
