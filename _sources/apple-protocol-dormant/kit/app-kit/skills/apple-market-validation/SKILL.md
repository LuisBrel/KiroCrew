---
name: market-validation
description: Validate buyers, competitor evidence and willingness to pay before choosing or expanding an app; distinguish hypotheses from sales.
---

# Market Validation

## When to use
Validate the buyer and paid workflow before broad implementation. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then research/FIRST_APP_DECISION.md; research/PRICING_AND_VALIDATION.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Separate observed review facts, developer marketing, inferences and hypotheses. Preserve dates/storefronts; never assign a year to a yearless review.
2. Interview about the last real job and current tool before showing the app. Include satisfied incumbent users and record disconfirming evidence.
3. Run the redacted same-job comparison and distinguish real purchase, sandbox action and stated intent.
4. Evaluate the proposed repeat-use/paid-offer gate. Recommend continue, narrow or stop with reasons.

## Deliverables
Dated competitor comparison, redacted interview ledger, objections, pricing test and explicit go/no-go recommendation. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Reject claims that ratings equal paying users, a historic bug remains unfixed, or a small positive review sample proves demand. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: M01,M02,M03,M10. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Keep the recommendation conditional: compare a real user-created report with the existing workflow, measure edits and repeat usage, and ask for an explicit paid commitment. Record sample size, dates and source limits. Do not use App Store ratings as installs, revenue, current defect evidence or a sales forecast. Do not publish scraped competitor content or contact customers without owner approval.

## Workflow
Use `workflows/01_REPO_SETUP.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G005 | Buyer interviews and repeat-use pilot decision recorded | project_policy |

### Source links to recheck

- [M01 — Site Audit Pro: UK App Store ratings and visible reviews](https://apps.apple.com/gb/app/site-audit-pro/id430234732?platform=iphone&see-all=reviews)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
