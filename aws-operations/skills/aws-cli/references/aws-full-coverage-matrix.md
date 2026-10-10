# AWS workload coverage and evidence matrix

Revision: 2026-09-18. This is a bounded baseline for the actual account/workload
inventory, not a claim to cover every AWS service or to certify an account safe.
The canonical `aws-cli` skill, pre-write gate, account-plan/credits gate and
website deployment gate remain mandatory. This reference does not grant access,
activate a security product, spend money or authorize deployment.

## 0. Establish the exact assessment scope

Record the expected account, explicit profile, partition, enabled/in-scope Regions,
global resources, workload/service identifiers, owner, candidate Git SHA, source
and collection time. Reconcile the inventory against IaC, deployment records and
service APIs. A tagging search alone is not an exhaustive inventory.

All examples below are read-only. They use explicit guarded profile/Region values;
never substitute shell defaults or an administrator identity for an unavailable
read-only identity. Do not print credential files, tokens or secret values.

```bash
: "${AWS_PROFILE_NAME:?set the approved profile}"
: "${AWS_REGION_NAME:?set the explicit Region}"
: "${EXPECTED_ACCOUNT_ID:?set the expected 12-digit account}"
ACTUAL_ACCOUNT_ID="$(aws --profile "$AWS_PROFILE_NAME" --region "$AWS_REGION_NAME" \
  --no-cli-pager sts get-caller-identity --query Account --output text)" || exit 1
[ "$ACTUAL_ACCOUNT_ID" = "$EXPECTED_ACCOUNT_ID" ] || {
  printf '%s\n' 'Account mismatch: stop.' >&2; exit 1;
}
aws --profile "$AWS_PROFILE_NAME" --region "$AWS_REGION_NAME" --no-cli-pager \
  ec2 describe-regions --all-regions --query 'Regions[].{Name:RegionName,OptIn:OptInStatus}'
```

Regional support and endpoint behavior must be checked against current official
AWS documentation. Global services, CloudFront-scoped WAF and certificate placement
need their service-specific handling; do not assume the application's Region
applies to every resource. Record every excluded Region with a supported reason.

## 1. Evidence states and inventory completeness

Each applicable control has an expected result, observed result, target scope,
collection time, candidate/configuration revision, responsible reviewer and retained
redacted evidence reference. Missing evidence is `NOT_RUN`. Denial, timeout,
throttling, stale data, unparsed output and unsupported/unmapped scope are `UNKNOWN`.
A confirmed failed control is `FAIL`. None of those states can become a pass.

`NOT_APPLICABLE` requires a specific applicability reason and accountable review;
an API failure, disabled collector or missing permission is never that reason.
An empty result proves only that the particular successful, complete query returned
nothing. It is not proof that an unscanned account or Region has no resources.

Follow every pagination token or record a bounded incomplete scan. A `--max-items`
sample, first page, default ECS cluster or list of security-product findings does
not establish inventory completeness. For ECS, list cluster ARNs first and describe
each returned cluster in documented batches; do not rely on default-cluster lookup.
Any newly discovered service without a reviewed checklist remains an explicit gap.

## 2. Security: identity, data and network

| Domain | Required review evidence |
|---|---|
| Identity | Root/MFA and recovery posture, federated/session boundaries, minimum permissions, trust policies, permission boundaries and external access. |
| Governance | Applicable organization/account boundaries and audit ownership. Preserve the Free Plan/credit gate before even proposing Organizations or Control Tower changes. |
| Data | Classification, permissioned sources, minimization, encryption/key custody, secret rotation, retention, erasure and recovery obligations. Do not retrieve secret values for an inventory check. |
| Storage | Bucket/object ownership, policies/public-access blocks, encryption and versioning/lifecycle according to workload requirements. Public exposure requires an explicit approved design. |
| Network | IPv4 AND IPv6 ingress, egress, routes, subnet/public reachability, private endpoints, origin access, DNS/TLS, and abuse controls. |
| Detection | Applicable CloudTrail event selectors/delivery, logs and response ownership; Config, GuardDuty, Security Hub and Inspector coverage where required by the reviewed architecture. |

Do not automatically enable paid security services as part of a read-only scan.
Required-but-absent protection blocks the change unless the canonical gate permits
a separately approved, bounded bootstrap/remediation. Security findings are one
input, not a replacement for configuration, identity and coverage verification.

## 3. Operational excellence: delivery and maintenance

Require an accountable workload owner; versioned infrastructure and reviewed plans;
immutable source/artifact identity; dependency and supply-chain review; minimum-scope
CI federation; reproducible build, negative and integration tests; safe migration
sequencing; staging/canary, abort and rollback criteria; runbooks and ownership.

Verify the actual deployed revision and health after a change, not only a successful
CLI exit or pipeline status. Logs, metrics, traces and alarms must cover the stated
service objectives and feed a real response path. Review patching, drift, dependency
updates, certificates, secrets, backup schedules and decommissioning responsibilities.

## 4. Reliability

Define failure modes and dependencies, recovery-time and recovery-point objectives,
backpressure, retries/timeouts, idempotency, dead-letter handling and failure isolation.
Verify restore/recovery with a bounded rehearsal when applicable. A backup existing,
a rollback document, and a demonstrated successful restore are different evidence.
Record incident escalation, customer communication and post-incident follow-up owners.

## 5. Performance efficiency

Use representative workloads and measurable latency/error/resource budgets. Review
service quotas, capacity headroom, scaling, concurrency, caches and database behavior.
Test degraded/peak conditions and changes in user-visible performance. Report untested
load ranges; do not describe a local unit test as production capacity evidence.

## 6. Cost optimization

The live account-plan and remaining-credit gate is mandatory before every AWS write.
Record expected ongoing and one-time cost, data transfer/logging/storage growth,
quotas, budget/anomaly response and cleanup ownership. Unknown financial impact blocks
mutation. Organizations, Control Tower or plan changes require their separate,
consequence-specific approval under the canonical account-plan reference.

## 7. Sustainability

Review utilization/right-sizing, idle resource elimination, data retention/lifecycle,
storage and transfer efficiency, and architecture trade-offs. Do not manufacture a
carbon estimate; distinguish measured utilization from an inferred efficiency benefit.
Security, reliability and residency requirements remain constraints, not optional costs.

## 8. Service-specific coverage

Apply current service references to EVERY inventoried resource, not only one example:

- Web/edge: S3, CloudFront, Route 53, ACM, API Gateway, WAF, Amplify and App Runner:
  private origin, TLS/domain placement, auth, headers, CORS, cache keys, rollout and recovery.
- Compute: EC2/VPC, Lambda, ECS/Fargate and EKS: instance/task/pod identity, endpoint
  exposure, image/code provenance, patching, runtime limits, health and scaling.
- Data/events: RDS, DynamoDB, SQS, SNS and EventBridge: resource policies, encryption,
  recovery/retention, compatibility, delivery semantics, retries and dead-letter ownership.
- Delivery/operations: CloudFormation, CodeBuild, CodePipeline, KMS, Secrets Manager,
  CloudWatch, CloudTrail, Config, GuardDuty, Security Hub, Inspector and Backup:
  exact scope, least privilege, provenance, retention, alert response and recovery.

This list is deliberately not exhaustive. An additional service is `UNMAPPED` until
its operation-specific checks, owner, applicability and evidence are added. The
Venture workspace catalog expands baseline and mapped-service checks per account and
Region, but does not authenticate evidence or replace this canonical AWS authority.

## 9. Stop, report, then reassess

Stop writes on unexpected identity; incomplete inventory; unknown/failed mandatory
controls; unreviewed public exposure; missing rollback/restore evidence; unknown
plan/credits/cost; missing approval; or unexplained scope changes. Never test a denied
operation by attempting the write. Use documented policy simulation or plan facilities.

Report checked and unchecked scopes, all gaps, exceptions, owners and next actions.
A clean bounded result is `NO_NEW_HIGH_SIGNAL_FINDINGS`, never `SECURE`. Reassess
before each material change and after rollout; ongoing review cadence must be approved
and configured separately. No schedule is activated by reading this reference.

## Sources

- AWS Well-Architected six pillars: https://docs.aws.amazon.com/wellarchitected/latest/framework/the-pillars-of-the-framework.html
- AWS Security Pillar: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html
- Canonical companion references: `aws-prewrite-gate.md`, `aws-account-plan-and-credits.md`,
  `aws-readiness-verification.md`, `aws-operations-checklist.md`, `aws-website-deployment.md`.
