# AWS security, IAM, and account safety

## Core guardrails

1. Enforce MFA on all human principals.
2. Use role-based access and temporary credentials over static access keys.
3. Scope policies to explicit resources and actions (least privilege).
4. Separate production and non-production accounts.
5. Enable AWS CloudTrail in all used regions and keep logs immutable (where possible).
6. Use AWS Organizations and service control policies (SCPs) as baseline guardrails.
7. Require guardrails and cost control alerts for critical authentication and spend events.
8. Enforce encryption at rest by default. Choose SSE-S3, SSE-KMS, or DSSE-KMS from
   data classification, access model, separation-of-duties, audit, and cost needs;
   do not prescribe customer-managed keys where the risk model does not require them.

## Baseline checks (read-only)

- Identity and keys
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-account-summary`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-account-authorization-details`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-virtual-mfa-devices`

- Organizations and guardrails
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations describe-organization`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations list-policies --filter SERVICE_CONTROL_POLICY`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations list-targets-for-policy --policy-id <policy-id>`

- Logging and audit
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail describe-trails`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail get-trail-status --name <trail-name>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch describe-alarms`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch list-metrics --namespace AWS/CloudTrail`

- Security posture services
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" securityhub get-enabled-standards`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" securityhub get-findings --max-items 30`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" guardduty list-detectors`

## Credential and access patterns

- Humans: prefer SSO + IAM Identity Center.
- Services: use task roles with tightly-scoped trust policy.
- CI: use role assumption and environment-injected short-lived credentials.
- Never hardcode credentials in scripts, CI configs, or user-facing artifacts.

## High-value policy patterns

- Use deny-by-default with tightly enumerated allows.
- Require TLS and secure transport for API, queues, and endpoints.
- Use `Condition` blocks with service and time constraints for high-risk actions.
- Add explicit `Deny` for risky actions by principal tags where possible.
- Encrypt storage at rest with customer-managed keys for sensitive data classes.

## Safe deployment security posture checklist

- Run the IAM drift checks:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam generate-service-last-accessed-details --arn <arn>`
  - wait for the generated job to complete, then use `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-service-last-accessed-details-with-entities --job-id <id> --service-namespace <service-namespace>`
- Restrict destructive IAM changes to break-glass approvals and explicit runbook:
  - `iam:DeleteUser`, `iam:DeleteRole`, `iam:DetachRolePolicy`, `iam:DeleteAccessKey`

## Incident-readiness commands

- Detect suspicious authentication and admin activity:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --lookup-attributes AttributeKey=EventSource,AttributeValue=signin.amazonaws.com --max-items 50`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=DeleteUser --max-items 50`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --lookup-attributes AttributeKey=ReadOnly,AttributeValue=false --max-items 50`
- Emergency containment actions (plan, then execute):
  - first preserve evidence: look up the exposed key ID's CloudTrail usage and
    keep it; do not delete logs or resources until exploitation is ruled out
  - rotate exposed keys (for identities only)
  - disable affected sessions / suspend role sessions if supported by your control tooling
  - apply temporary SCP deny for provisioning actions in the target account
