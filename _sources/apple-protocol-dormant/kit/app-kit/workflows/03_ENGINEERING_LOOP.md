# Bounded plan → implement → test → inspect → repair loop


**Trigger:** every nontrivial code change or bug fix.
**Load:** `engineering-loop`, `evidence-traceability`, relevant implementation skills, `qa-testing`.

## Contract before editing
Specify one observable outcome, allowed paths, tests, requirement/gate IDs, migration and privacy impacts, and a maximum of three recorded attempts. Start from a known revision and inspect dirty files. Read the selected skill bodies and their linked sources; the router is a hint, not the full set of obligations.

```sh
python3 scripts/route_task.py "Add job ordering and preserve report order"
python3 scripts/task_loop.py --repo /absolute/repo init JOB_ORDER \
  --objective "Persist the chosen report order across relaunch" \
  --paths 'starter/FieldBriefCore/*' 'starter/AppleApp/*' \
  --checks core simulator-test --gates G022 G024 --max-attempts 3
```
Adjust paths and checks to the **actual** selected project. `core` tests the kit's portable FieldBrief core, not any arbitrary attached app. There is no generic shell hook that silently tests a different repository.

## One attempt
1. Reproduce the failure or write a failing acceptance test. State the hypothesis and make the smallest coherent change.
2. Run checks individually, previewing first. Explicit execution requires `--execute --trust-code`. Example:
   ```sh
   python3 scripts/run_checks.py core --repo /absolute/repo --execute --trust-code
   python3 scripts/run_checks.py simulator-test --repo /absolute/repo \
     --project ActualApp.xcodeproj --scheme ActualApp --simulator-id ACTUAL_UDID \
     --execute --trust-code
   ```
3. Inspect test counts, diagnostics, simulator state and screenshots for UI changes. A zero exit code, static screenshot or passing pure-Swift unit test does not prove the app's camera, persistence or StoreKit works.
4. Record the returned receipt paths (relative to the repo) after all checks finish:
   ```sh
   python3 scripts/task_loop.py --repo /absolute/repo record JOB_ORDER \
     --receipts .local/evidence/ACTUAL_CORE_RECEIPT.json .local/evidence/ACTUAL_UI_RECEIPT.json \
     --summary "Ordering survives save/relaunch; native tests and output inspected"
   ```
5. If failing, diagnose and rerun bounded checks after a justified correction. Two consecutive failures with the same profile/status/exit/log hash or an exhausted three-attempt budget block the task. A reviewer may authorize a separately scoped follow-up after diagnosis; never silently reset the budget.
6. A passed attempt becomes `ready_for_review`, not `approved` or `released`. Perform [independent review](08_INDEPENDENT_REVIEW.md), update affected docs and requirement evidence, then obtain any required merge approval.

## Stop conditions
Scope escape, stale/modified receipts, altered logs, wrong repository, missing tests, unresolved security issue, repeated failure, attempts exhausted, missing credentials or owner-only decision. Preserve data; no force-push, disabling tests, deleting failing fixtures, broad permissions or endless loop.

The checkpoint tool does **not** launch models, self-edit, operate in the background or enforce OS isolation. It records and checks a cooperative workflow. Model/provider budgets and tool permissions must also be configured in the actual client.

## Evidence scope and stop rule
An attached app must explicitly select its own Swift package for the `core` profile. `kit` and `tools` validate KIT_ROOT, not the app. Native tests require nonempty result summaries and the expected bundles. Receipt schema 2 binds both kit and app trees. Two identical failure/status/log hashes stop a loop; volatile log differences can avoid duplicate detection, but the hard three-attempt budget still stops it. Do not reset task IDs to evade a stop.
