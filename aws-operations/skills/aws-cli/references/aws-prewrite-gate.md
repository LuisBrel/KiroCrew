# AWS pre-write procedural gate (must complete before any AWS write)

This is a procedural control, not a technical authorization boundary. IAM, SCPs,
permissions boundaries, account separation, CI approval rules, and service policies
provide technical enforcement. Merely reading a reference does not complete this gate.

## 1. Select the mode

- `standard change`: a resource, application, DNS, policy, or deployment update.
- `security bootstrap/remediation`: the only allowed exception when a required
  baseline control is missing and the needed write establishes that control. It needs
  separate approval, a narrow resource/action list, expected readback, rollback, and
  no unrelated application release. After readback, the standard gate still applies.

Do not use bootstrap mode to bypass a missing control during a production release.

## 2. Create the change evidence before execution

Record the following in the approved change record or protected evidence location:

| Field | Required value |
|---|---|
| Target | Expected account ID, partition, profile/role, region, resource identifiers, and environment |
| Change | Objective, exact planned writes, owner, approver, UTC window, and blast radius |
| Controls | Each applicable check with expected result, actual result, `PASS`/`FAIL`/`N/A`, and evidence location |
| Recovery | Immutable prior version/configuration, exact rollback action, owner, and stop criteria |

Use explicit command context for every regional command:

```bash
export AWS_PROFILE_NAME="replace-with-approved-profile"
export AWS_REGION_NAME="replace-with-approved-region"
aws --no-cli-pager --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" \
  --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" sts get-caller-identity
```

Do not put credentials, session tokens, or sensitive resource data in the evidence.

## 3. Complete the acyclic standard-change sequence

1. Confirm identity and target: compare `sts get-caller-identity` output with the
   recorded account, role, and partition. Stop on mismatch.
2. Determine applicability: select only the relevant service and topology checks from
   `aws-full-coverage-matrix.md`, `aws-readiness-verification.md`,
   `aws-operations-checklist.md`, and, for public HTTP(S),
   `aws-website-deployment.md`.
3. Confirm approval, rollback, observation window, dependencies, quotas, and the
   current resource configuration using actual read-only commands. Record results.
4. Resolve every `FAIL`; mark genuinely irrelevant checks `N/A` with a reason. Do not
   convert an unknown result into a pass.
5. Review the smallest planned write set and service-native safety mechanism: a
   CloudFormation change set, IAM policy validation, configuration diff, revision or
   ETag, canary/blue-green plan, or a documented operation-specific dry run.
6. Run the approved writes only. Wait for asynchronous service completion, perform
   scoped configuration readback, validate alarms/logs, and run the external/user
   acceptance checks relevant to the topology.

## 4. Public website and API extension

For public HTTP(S) endpoints, DNS, TLS, CloudFront, WAF, S3 origins, API Gateway,
load balancers, Lambda URLs, App Runner, Amplify, uploads, cache invalidations, or
response-header changes, `aws-website-deployment.md` is mandatory. A content-only
release can change the public security boundary and must follow the same evidence,
rollout, and rollback rules.

## Hard-stop conditions

Do not run a standard write when the caller, account, region, resource, ownership,
approval, rollback, required control, expected result, or evidence record is unknown
or failed. Do not treat `AccessDenied` as proof that a service or safeguard is absent;
it can mean the audit role lacks visibility.
