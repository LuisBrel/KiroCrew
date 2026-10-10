# Resource-level AWS coverage

Revision: 2026-09-18.2. Canonical authoring source:
`kirocrew_apps/aws-operations/skills/aws-cli`; no other copy is maintained. This is an additional
inventory/evidence contract, not a new AWS operator, permission or deployment gate.
All existing identity, plan/credit, security, website and pre-write gates remain.

## Assessment granularity

Name the actual workload, accounts, partition, explicit profiles, Regions and global
resources. Reconcile approved IaC/deployment records with permitted service API
inventory. Record pagination, access failures, exclusions and collection time.
Never use an account-level "S3 checked" result as evidence for every bucket.
A target's explicit resources each require their applicable service checks.

The Venture coverage catalog revision `.2` sets `require_resource_inventory: true`.
Each AWS target supplies both `resources` and `empty_services`. A resource has an
assessment-local stable `id`, the catalog `service` family, and an exact `reference`
(ARN or service-native identifier). `empty_services` names only services whose
complete successful enumeration found no resources. It is not an exclusion list.

Synthetic input shape, not a real account or authorization:

```json
{
  "id": "example-workload",
  "area": "aws",
  "scope": {"account": "123456789012", "region": "eu-west-1"},
  "services": ["s3", "lambda"],
  "resources": [
    {"id": "assets", "service": "s3", "reference": "arn:aws:s3:::example-assets"}
  ],
  "empty_services": ["lambda"]
}
```

The checker expands baseline domain cells, mapped service cells, one
`inventory/<service>/enumeration-complete` cell for every declared service, and
`resource/<service>/<id>/<check>` cells for each explicit resource. Submitted
receipts bind to the candidate commit and a digest of the complete target,
including its resource inventory. Changing any resource invalidates that target's
previous evidence. Empty services still require enumeration evidence.

## Fail-closed behavior

Missing resource fields produce an explicit gap under the new catalog. Partial
field pairs, duplicate identities/references, undeclared service families,
conflicting empty/populated inventories and malformed inputs are rejected.
Unknown catalog services remain blockers. Denied, timed-out or incomplete discovery
is unknown, never empty or not applicable. A claimed `complete: true` is not proof.

ARN checks reject malformed partition spelling, mismatched known service namespace,
and a conflicting account or Region when that field is present. Service families
can have narrow namespace aliases (for example VPC uses EC2). These checks are
structural: an ARN with omitted account/Region does not establish ownership;
a syntactically plausible partition or native identifier is not verified live.
Unmapped ARN variants need reviewed mappings rather than a guessed substitution.
Wildcards are forbidden in this exact inventory even where IAM policies allow them.

Bounds are explicit: 100 targets, 1,000 resources per target and 15,000 expanded
cells per report, with bounded input bytes. Larger estates require owner-reviewed
partitions and a separately reconciled parent inventory. Splitting a report must
not be used to conceal omitted accounts, Regions, services or resources.

## Before release or external action

The checker authenticates neither inventory nor receipts. Even a structurally
complete packet returns `ready-for-host-verification`, `write_authorized: false`
and `secure: null`. KiroCrew and the canonical AWS agent must verify the real
identity, scope, freshness, receipt provenance, reviewer independence, approvals,
rollback/recovery and live readback. Do not generate or sign a receipt merely to
make this checker green. Preserve all failed, unknown and not-run cells.

The mapped catalog is a bounded review baseline, not every AWS service or resource
type. Resource-level enumeration reduces an omission class; it does not establish
that a workload has no vulnerabilities, no unmodeled dependencies or no other gaps.

## Official references

- ARN syntax, service namespaces and omitted scope fields:
  https://docs.aws.amazon.com/IAM/latest/UserGuide/reference-arns.html
- Resource-specific formats:
  https://docs.aws.amazon.com/service-authorization/latest/reference/reference_policies_actions-resources-contextkeys.html
- Architecture review and trade-offs:
  https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Companion: `aws-full-coverage-matrix.md`, `aws-prewrite-gate.md`,
  `aws-account-plan-and-credits.md`, `aws-website-deployment.md`.
