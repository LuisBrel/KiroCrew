# Priority content review and economical CI

## What this pass actually does

This is a targeted review of consequential teaching, not a declaration that every
claim in the course collection is true. The earlier three-record pilot is expanded
with explicit reviewed corrections, source passages and fixed test oracles.
Original LP-authored wording is preserved in `knowledge/priority-review-20260906/corrections.json`.
Original university files and external publications are not rewritten.

The reviewed changes address misleading German auxiliary and word-order shortcuts,
two-way-preposition scope, dative plural exceptions, unsupported subjunctive frequency,
a mislabelled relative-clause table row and the position of a passive participle.
The combined German guide and matching A2/B1 variants are corrected together.
Six Python exercises now specify real inputs and complete answers rather than vague
instructions. Assessment text distinguishes the five-project foundation sequence
from the complete P00–P14 program; German exam calibration is separated from our
own practice, scoring criteria and lexical targets.

## Make a useful review queue

`grounding_cli.py priorities` and `research-queue` include previously unregistered
teaching fields, not just claims that somebody already entered in a ledger.
Formulas, grammar-table cells/notes, answer keys and assessment assertions receive
higher triage priority. The result exposes pointers, hashes and reasons, not
private source text or automatic web queries. This is a review-order heuristic,
not a correctness score, and a source snapshot failure prevents reviewed fields
from silently disappearing from the CLI queue.

```bash
uv run --locked python tools/grounding_cli.py priorities input/new_course/study_package.json
uv run --locked python tools/verify_priority_review.py
```

## Bind answers to their questions

A claim target can now include `context: [{pointer, sha256}]`. This binds a review
to the related question, table row, formula or example. Changing the question while
leaving its answer unchanged invalidates that review even after a general content
hash is recomputed. Optional review records on authored examples are also checked
for binding drift. This prevents a correct answer to an old question from being
presented as checked after the exercise changes.

`numerical-review.json` binds 35 fixed numerical/behavior cases to the exact current
course context. Twenty-four are the numerical CV worked examples, two are symbolic
formula checks, and nine are Python behavior/transfer cases. The oracle recomputes
specified results without executing arbitrary code from source documents. A passing
toy example does not verify an entire model, deployment, empirical claim or course.

## Scope, preservation and maintenance

The active ledger remains `partial_review`. Source support, inference, authored
exercise and internal curriculum decision remain distinct. Inspect the recorded
assumptions and contrary examples; a matching excerpt or checksum is not proof of
truth. The inventory now includes grammar rows/notes and assessment fields missed
by the earlier inventory, so its denominator increases without pretending new
verification has occurred.

`apply_priority_review.py` is a bounded migration for the recorded base content,
not a general fact-correction model. It refuses stale old evidence and preserves
an old/new journal. Normal guide rebuilding reads the reviewed committed contracts.
Re-authoring or replacing whole reference sections is a separate operation and
requires renewed evidence review; do not mechanically refresh hashes to keep an
old approval. The retained correction-binding tests flag such regressions.

## CI configuration

Ordinary relevant pushes and pull requests now run the locked test, package,
example and priority-content checks on a standard Ubuntu runner. They do not
install LibreOffice or render thousands of pages. Manual workflow dispatch can
request primary-program rendering/repeatability with `render_documents`, or all
available courses with `full_render`. Both default to false. Jobs remain read-only,
actions are pinned, superseded jobs are cancelled and retained check artifacts
expire after seven days. No paid runner, self-hosted service or billing setting
is enabled by this change.

The Mac Studio remains useful for full release rendering and local checks.
Hosted CI adds a separate clean-checkout environment and continuous regression
feedback; it does not independently judge the truth of prose or certify pedagogy.
The last inspected hosted run was blocked before starting by GitHub's account
payment/spending restriction. Passing local checks must not be reported as a
successful hosted run.

## Cost guidance, checked 2026-09-06

Official GitHub documentation lists 2,000 standard-runner minutes per month for
Free and 3,000 for Pro on private repositories. Allowances are owned by the account,
not a separate grant for each repository. Standard Linux x64 paid overage is
USD 0.006/minute; baseline macOS is USD 0.062/minute. For illustration, 500 already-
billable minutes cost USD 3 on Linux or USD 31 on macOS, before storage/taxes. This
is arithmetic, not a measurement of this account's usage or a promise of its bill.

Recommendation: resolve the existing account block, start with included standard
Linux usage, and measure it before upgrading a plan. A small optional Actions
budget (for example USD 5–10/month) should enable **Stop usage when budget limit
is reached**, not alerts alone. Review other repositories' usage too. There is no
need to make a private repository public or attach the personal Mac as a persistent
self-hosted runner merely to save a few dollars. No budget was created here.

Primary references (consulted 2026-09-06):
- https://docs.github.com/en/billing/concepts/product-billing/github-actions
- https://docs.github.com/en/billing/reference/actions-runner-pricing
- https://docs.github.com/en/billing/how-tos/set-up-budgets

## Diagram regression discovered during this review

Inspection of the changed German page exposed text crossing concept-map box borders.
The renderer now measures wrapped title/detail text before allocating map, flow and
comparison heights. Nodes reject insufficient space or placement outside the canvas
instead of silently clipping. Long tokens are wrapped without deleting their text.
This supplements page-level geometry checks, which cannot see overflow inside one
embedded image. Regression fixtures cover the measured node layout. Existing
reference text and visual labels remain unchanged.
