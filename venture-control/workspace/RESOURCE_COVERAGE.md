# Resource coverage revision 2026-09-18.2

## Changes and boundaries

The existing 14-node Venture folder layout remains authoritative and unchanged.
Research and Finance belong under Venture; AWS belongs under Web & AWS
Engineering. Their app ownership, agent identities, data and approval boundaries
remain separate. Existing native owner preview/apply code, inherited-scope
checks and history preservation are retained, not replaced by the mockup.

The catalog still has 18 review domains, 87 baseline controls and 32 mapped AWS
service families with 64 service checks. This revision additionally requires an
explicit resource inventory for AWS targets. Every declared service receives an
enumeration-complete evidence cell and every inventoried resource receives its
mapped service checks. An empty successful enumeration requires evidence too.
Missing discovery, unknown services, stale receipts, candidate/scope mismatch,
duplicate resources, contradictory inventories and self-review do not pass.

The inventory is bounded and supplied, not collected by this checker. The
checker authenticates neither receipts nor inventory. Even a structurally
complete submission returns `ready-for-host-verification`, `write_authorized:
false` and `secure: null`. No AWS call, permission change, deployment, purchase,
schedule, learner assessment or installed folder mutation was performed by this
source change. An unmodeled service or resource type needs reviewed coverage;
this is not a gap-free security certification.

## Canonical skill parity

Canonical source at the time: the since-retired `agents` repository, commit
`5d3372602bb32cfd2543b46850a6cd139672ff21`. Today the only copy is
`software-engineering-control/aws/skills/aws-cli` in kirocrew_apps (it moved there from the retired `aws-operations` app on 2026-10-30).
The AWS Operations deployment mirror has exactly the same two edited Git blobs:

- `SKILL.md`: `34f53e2fa34c907a4757f9fd7f8422fd41bf13f8`
- `references/aws-resource-coverage.md`: `73ccca57bf3b1a4c67b072b27d7459cf60d2d022`

The original account/profile/Region, plan/credits, pre-write, website, cost,
rollback and approval requirements remain mandatory. The new resource reference
is linked from both the skill router and its pre-write list.

## Reproduced verification

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  venture-control/tests/test_workspace.py \
  venture-control/tests/test_workspace_resource_coverage.py \
  venture-control/tests/test_workspace_arn_aliases.py
python venture-control/workspace/preview/build.py --check
python venture-control/workspace/preview/test_browser.py
```

On 2026-09-18, the selected source suites passed 175 tests: 104 existing layout
and coverage tests with resource-aware fixtures, 68 resource regressions and
three final documented ARN-alias regressions. The final rerun completed in
0.29 seconds. The separate HTML run passed 144 Chromium assertions. Do not add
counts from earlier repeated runs or the old 366-test repair bundle to these.

The source checks exercise the actual main-branch layout algorithm with explicit
host-state/approval test doubles, not a live Core installation. This continuation
did not rerun the entire legacy package/build, the separate HTTP route suite,
full repository CI, real native authentication, actual agent dispatch or AWS
API inventory. Remote device inventory was empty; no live installation or
account acceptance is claimed. The HTML is a source-grounded offline mockup.

## Additional correction during review

Service review family labels do not always match ARN namespaces. The implementation
uses narrow aliases for VPC/EC2, Cognito, CloudWatch Logs, EventBridge/events and
API Gateway/execute-api, rather than rejecting those documented variants. Scope
and freshness checks still apply. All identifiers in tests are synthetic.

Primary references checked for the final aliases:

- https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-use-resource-based.html
- https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-permissions-reference.html
- https://docs.aws.amazon.com/IAM/latest/UserGuide/reference-arns.html

Before describing the system as ready on the user's computer: install/read back
these exact sources, check native owner admission and registrations, preview the
real folder IDs, apply the reviewed digest, verify retained histories/default
agents, and run a separately scoped read-only AWS inventory and evidence review.
