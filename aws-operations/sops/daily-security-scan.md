---
name: daily-security-scan
description: Run a bounded, evidence-backed, read-only AWS security review and wake the operator only for findings, degradation, or missing visibility.
---

# Daily AWS security scan

This is a human-run review procedure. The AWS Operations app has no recurring
scan schedule; opening its page only reads the saved report.

## Non-negotiable rules

- Use only `--profile kirocrew-audit` and never fall back to `default`, environment credentials, instance credentials, or a different profile.
- This SOP is read-only. A cron message is not approval for writes. Do not invoke create, put, update, modify, enable, disable, delete, terminate, revoke, attach, detach, associate, disassociate, tag, untag, start, stop, reboot, restore, rotate, or deploy operations.
- Never use `--no-sign-request`, `--no-verify-ssl`, credential exports, or debug output that may expose signed request material.
- Do not print secret values, Lambda environment values, parameter values, secret payloads, credential reports, access tokens, private policies containing secrets, or SSO cache contents.
- A denied, throttled, timed-out, unsupported, disabled, stale, malformed, or skipped check is `UNKNOWN`, never `PASS`.
- Bound list operations and record truncation. If pagination or time limits prevent full enumeration, report the exact incomplete scope.

## 1. Load gates and establish identity

Load these references from the `aws-cli` skill:

- `references/aws-full-coverage-matrix.md`
- `references/aws-readiness-verification.md`
- `references/aws-operations-checklist.md`
- `references/aws-security-hardening.md`
- The service playbooks for every applicable service found during inventory

Run:

```bash
command -v aws
aws --version
aws configure list --profile kirocrew-audit
aws sts get-caller-identity --profile kirocrew-audit
```

For IAM Identity Center, compare STS `Account` with `sso_account_id`. For IAM Roles Anywhere, compare it with `kirocrew_expected_account_id`. For this app, require the account set as `auditAccount` in the app settings as well; with no account configured, stop. If no non-empty expected account is configured, the values differ, the partition is unexpected, or authentication fails, stop the scan and notify the operator. Do not try another credential source.

Discover enabled Regions with the selected profile. Separate global, regional, and edge/global service checks. Record which Regions and organization accounts were actually covered.

## 2. Daily foundational checks

Use read/list/get/describe APIs and current AWS CLI help for exact parameters. Query all configured organization accounts and enabled Regions only when the role has explicit delegated read access. Otherwise report single-account scope.

Check every day:

| Domain | Minimum evidence |
|---|---|
| IAM and root | Root MFA and root access-key indicators, credential age, inactive or unused access, permission-boundary/SCP visibility, Access Analyzer findings |
| Organizations | Organization membership, delegated administrators, SCP visibility, Control Tower drift when applicable; lack of organization scope is a gap |
| CloudTrail | Multi-Region or organization trails, logging state, log-file validation, protected log destination, CloudTrail Lake/event-data-store status when used |
| AWS Config | Recorder and delivery status, aggregator scope, conformance-pack or rule noncompliance; disabled Regions are findings or documented exclusions |
| Security Hub CSPM | Enablement, delegated admin/central configuration, enabled standards, active critical/high findings, stale or failed controls |
| GuardDuty | Detector enablement, organization coverage, protection-plan coverage, active high/critical findings, export destination health |
| Inspector | Account and organization enablement, coverage gaps, active critical/high findings, stale scanning coverage |
| IAM Access Analyzer | External and unused-access analyzers where licensed, active findings, archive-rule visibility |
| S3 account boundary | Account-level Block Public Access, access-point exposure, bucket-policy public findings through supported aggregators |
| Logging and alarms | Security service delivery failures, CloudWatch alarm gaps for root use and high-risk control-plane events, central-log retention and immutability evidence |
| Resilience | AWS Backup plan/vault coverage, vault lock where required, recent failed jobs, restore-testing evidence, service-native backup gaps |
| Cost safety | Budgets, Cost Anomaly Detection monitors/subscriptions, unexpected spend signals; absence is a governance finding, not a vulnerability claim |

Prefer organization-level Security Hub, Config aggregators, GuardDuty, Inspector, and Access Analyzer as the primary signal plane. Then verify the signal plane itself so a disabled aggregator cannot create a false clean result.

## 3. Daily rotating depth

Run the foundational checks every day, then use the local weekday in `Europe/Madrid` for one deeper slice. Apply the full coverage matrix and mark every domain.

| Day | Deep coverage |
|---|---|
| Monday | Identity, Organizations, Control Tower, IAM Identity Center, KMS, Secrets Manager, Systems Manager, certificate and key rotation |
| Tuesday | S3, EBS, EFS, FSx, AWS Backup, DynamoDB, data classification, Macie when applicable, replication and restore posture |
| Wednesday | EC2, Auto Scaling, Lambda, API Gateway, EventBridge, SQS, SNS, Step Functions, Systems Manager managed-node coverage |
| Thursday | VPC, security groups, NACLs, route tables, gateways, load balancers, PrivateLink, Network Firewall, Route 53, CloudFront, WAF, Shield, ACM |
| Friday | RDS/Aurora, Redshift, OpenSearch, ElastiCache, ECR, ECS, EKS, Fargate, image scanning, runtime and control-plane logs |
| Saturday | CloudWatch, X-Ray, CloudTrail Lake, Config, incident response, quotas, reliability, backup/restore evidence, budgets and anomaly detection |
| Sunday | Full matrix reconciliation across all applicable services, Regions, accounts, workloads, public endpoints, and website deployment controls |

Inventory service use from trusted AWS inventory and configuration sources; do not assume that an empty result in one Region proves the service is unused everywhere. Load the matching service playbook before judging configuration.

## 4. Website and public attack-surface checks

When Route 53 zones, CloudFront distributions, API Gateway endpoints, load balancers, public IPs, S3 website endpoints, Amplify apps, or other public entry points exist, check:

- DNS ownership, DNSSEC where applicable, certificate status and expiry, TLS policy, alternate names, and redirect behavior.
- CloudFront origin access control or another justified private-origin design; S3 Block Public Access must remain enabled unless a documented exception is approved.
- WAF association and managed-rule posture based on threat model, rate limiting, Shield coverage, geo or bot controls where justified.
- Security headers, caching of sensitive content, origin protocol, access logs, real-time or standard logs where justified, log retention, alarms, and synthetic availability checks.
- Deployment provenance, artifact integrity, rollback/version retention, backup and restore evidence, Route 53 health checks/failover when required, budgets and cost alarms.
- Public Lambda function URLs, API authorization, CORS, resource policies, throttling, request validation, logging, tracing, and secret handling. Read API authorization from each stage's deployed export, never from a template (`references/aws-perimeter-and-production.md`).

Follow `references/aws-website-deployment.md`. A DNS resolve or HTTP 200 is not security or production acceptance.

## 5. Finding classification

- `CRITICAL`: active compromise indicators, public sensitive data, exposed credentials, an unauthenticated internet-facing API route or Lambda Function URL (health checks included), API Gateway data tracing on any stage, disabled foundational logging with suspicious activity, or an equivalent immediate threat.
- `HIGH`: exploitable public exposure, root or privileged credential failure, active high-severity native finding, organization-wide control failure, or backup/restore failure with material impact.
- `MEDIUM`: meaningful hardening, monitoring, encryption, resilience, lifecycle, or least-privilege gap without confirmed immediate exploitation, including an unauthenticated route on a REST API whose only endpoint type is `PRIVATE` (VPC-endpoint-only, not internet-facing).
- `LOW`: hygiene, optimization, documentation, or defense-in-depth improvement.
- `UNKNOWN`: any missing permission, unsupported scope, stale result, API failure, unscanned account/Region/resource, or unverified control.

Do not alter AWS while investigating. For remediation, provide a proposed plan, exact scope, cost and outage risk, rollback, validation steps, and the approval boundary.

## 6. Output contract

Return:

```text
STATUS: FINDINGS | COVERAGE_GAP | NO_NEW_HIGH_SIGNAL_FINDINGS
AUTH: profile, auth mode, caller ARN summary, expected-account match
SCOPE: partition, accounts, enabled Regions, completed matrix domains
FINDINGS: counts and concise evidence by severity
CHANGES SINCE LAST RUN: new, resolved, persistent, or baseline unavailable
COVERAGE GAPS: denied, failed, stale, truncated, unsupported, or unscanned scope
WEBSITE EXPOSURE: discovered public entry points and control status
REMEDIATION PROPOSALS: read-only recommendations only
NEXT ACTION: login, permission review, human approval, incident response, or none
```

Notify the operator for any critical/high finding, new public exposure, identity mismatch, expired authentication, foundational-control degradation, or coverage gap. Healthy checks may be concise, but must say `NO_NEW_HIGH_SIGNAL_FINDINGS`, not `SECURE`.
