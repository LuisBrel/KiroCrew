# Source finalisation and local-build handoff - 2026-09-23

## Scope

The owner has deferred syncing and course builds to their Mac. Source finalisation
is separate from release acceptance. Main was inspected at
`ff0aa32d92024fd39a5e4af2de0ca413bbb55ca2`; it includes implementation
`562c5a2301e8cf4f0bc80fdf7050422f8b8177db`.

## Changes in this finalisation

- Align active conceptual/procedural synthesis, validate-build and goal prompts
  with one unified guide, full-depth teaching, source-preserving reading views,
  deliberate emphasis and non-repetitive navigation. Remove fixed-length source
  compression and index-only/four-document defaults. Preserve tool grants.
- Align the portable procedural reference with integrated worked solutions.
- Link the coding-agent entry point to the detailed Mac sync/build/review handoff.
- Add dependency-free authoring-entrypoint regression tests.
- Consolidate the temporary review branch's already-reverted workflow history into
  main as a second parent, without restoring the workflow or overwriting main.

No runtime renderer, input course contract, source/evidence ledger, credentials,
learner state, app configuration or source registration is modified by this
finalisation. The earlier renderer implementation is retained unchanged.

## Checks actually performed

Eight new documentation-contract tests passed under Python 3.13.5 in an isolated
source staging directory. They verify agent identities/tool grants, shared-standard
references, unified output defaults, full-depth teaching, procedural/hybrid routing,
read-only audit instructions and the Mac handoff. All three Mac shell blocks pass
Bash syntax checks. These are not the full Learning Protocol integration tests.

Five offline local-Git fixtures passed: deletion of the exact merged tip,
already-absent branch, refusal of a changed tip, refusal of an unmerged tip, and
stale-lease refusal after concurrent remote advancement. Main and an unrelated
branch were preserved in every fixture. Only fixture repositories were changed;
these tests did not delete a GitHub branch or execute a course build.

GitHub content blob identities match between canonical and portable versions of
reading_layout.py, annotated_teaching.py, unified_study_guide.py and
audit_reading_layout.py at the inspected main revision. No mirror drift is
introduced by these documentation-only changes; full sync-drift validation remains
part of the local complete-check command.

## Branch accounting and boundaries

The temporary branch tip `793cc8285dbf514a67e9eb24a2bc208fdea467c8` has tree
`67dcba243cc3c3abbfe285455ef0faa3800c2063`, identical to the pre-work baseline.
Its only two commits create and remove the temporary review workflow. Consolidating
this tip makes its history reachable from main; it carries no pending source diff.

The remote branch name is not deleted by this handoff: the available connector
has no branch-delete operation and no remote desktop device was connected.
The [Mac handoff](MAC-READABILITY-HANDOFF.md) includes guarded exact-tip deletion.
The unrelated Apple Reminders branch and PR #49 remain untouched. No claim is made
that this multi-project repository has no other open work.

## Local acceptance still required

Follow [MAC-READABILITY-HANDOFF.md](MAC-READABILITY-HANDOFF.md). It uses safe
fast-forward sync, the pinned environment, the all-course checks including
reproducibility, output/evidence locations and page-review criteria.

The original [implementation record](READABILITY-20260923.md) retains earlier
component-test and infrastructure findings. No course was rebuilt in this
finalisation, no full-page acceptance was invented, and no bug-free or successful
GitHub Actions guarantee is asserted. Record the later Mac results against their
exact source revision and generated document hashes.
