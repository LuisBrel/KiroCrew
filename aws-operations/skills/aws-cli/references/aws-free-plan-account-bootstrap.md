# AWS Free Plan account bootstrap

Load this reference for every new AWS account and whenever the user mentions a
Free Plan, Free Tier, promotional credits, a plan upgrade, Organizations,
Control Tower, IAM Identity Center, or a first security setup.

This runbook preserves a Free Plan while establishing bounded credentials and
no-service-resource security defaults. It does not claim that every AWS API,
service, or workload is free. Refresh the official pricing and eligibility docs
before each activation or deployment.

## Named failure mode: free control plane, lost credits

AWS Organizations has no separate control-plane fee, but creating or joining an
Organization causes Free Tier credits to expire immediately and automatically
upgrades a Free Plan account to the Paid Plan. Control Tower landing-zone setup
has the same consequence. Deleting the Organization afterward is not documented
as restoring credits.

Do not recommend or run any of these while preserving a Free Plan:

- `freetier:UpgradeAccountPlan`
- `organizations:CreateOrganization`
- `organizations:AcceptHandshake`
- Control Tower landing-zone setup
- Organization-backed IAM Identity Center setup

The initial credit is USD 100. Up to another USD 100 can be earned through
eligible activities; do not describe the full USD 200 as already granted.

## Phase 0: mandatory live gate

Run the deterministic gate before every AWS write. Name each planned write with
its own `--planned-action service:Action` (IAM spelling or the CLI's `service
operation`); a check that names no write fails.

```bash
python scripts/aws_free_plan_gate.py check \
  --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" \
  --expected-account "${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}" \
  --planned-action "${PLANNED_ACTION:?set PLANNED_ACTION to service:Action}"
```

The gate must prove all of the following:

- caller account matches the expected 12-digit account ID;
- plan type is `FREE`;
- plan status is `ACTIVE`;
- remaining credits are known and greater than zero;
- the account is not an Organizations member;
- AWS CLI responses are complete and parseable.

`AccessDenied`, unavailable data, malformed output, a different account, an
Organization membership, or an expired/non-Free plan is `FAIL`, never an
assumed pass.

## Phase 1: credential custody without lockout

Use this order. Do not skip from long-lived administrator credentials directly
to deleting the only working credential.

1. Confirm root MFA is enabled and root has no access keys.
2. Use a dedicated IAM bootstrap user, not root credentials.
3. Store the bootstrap access key in the operating-system credential store.
4. Configure AWS CLI `credential_process`; never print or log its JSON output.
5. Prove authentication while excluding the shared credentials file.
6. Enroll an MFA device for the IAM bootstrap user. Root MFA cannot satisfy an
   MFA condition for an IAM user's access-key session.
7. Create an administrative role whose trust policy requires
   `aws:MultiFactorAuthPresent=true` and trusts only the intended bootstrap user.
8. Apply the Free Plan permissions boundary to the user and administrative role.
9. Prove the role by obtaining a temporary STS session and checking its ARN.
10. Replace broad user permissions with only `sts:AssumeRole`, required account
    reads, and the explicit Free Plan denies.
11. Remove the file-based credential only after Keychain and role canaries pass.

Keep rollback through the MFA-protected root user until the restricted role is
proven. Never place access keys, secret keys, session tokens, MFA seeds, QR
images, or one-time codes in repository files, evidence, command arguments,
chat, logs, or screenshots.

## Phase 2: Free Plan safety boundary

A permissions boundary is a technical guard against accidental plan loss; a
Markdown checklist is not. The boundary can allow approved administration while
explicitly denying:

- `freetier:UpgradeAccountPlan`;
- the Organizations create/join actions above;
- `controltower:*`, `sso:*`, and `sso-admin:*` during Free Plan operation;
- unapproved activation of GuardDuty, Security Hub, Inspector, Config,
  persistent CloudTrail storage, Access Analyzer, Macie, Detective, and Shield;
- Bedrock until its model, Region, quotas, and cost are separately approved.

Validate the boundary with `iam simulate-principal-policy`. Never test it by
calling `upgrade-account-plan`, `create-organization`, or a paid activation API.
Simulation is evidence of IAM evaluation, not proof against root-user actions.

## Phase 3: no-service-resource security defaults

After Phase 0 passes and the exact change is approved, apply only the required
settings in the intended Region:

- account-level S3 Block Public Access: all four flags `true`;
- EBS encryption by default using the AWS-managed EBS key;
- EBS snapshot public access: `block-all-sharing`;
- EC2 account metadata defaults: IMDSv2 required and hop limit `2` when future
  container workloads are possible;
- IAM password policy: minimum 20 characters, all character classes, 24-password
  reuse prevention, user-change allowed, no forced periodic expiration.

Account-level S3 Block Public Access is global. EBS encryption, snapshot
blocking, and IMDS defaults are Regional; apply them only to intended Regions
and repeat the gate before adding another Region. These settings do not create
S3 buckets, EBS volumes, EC2 instances, customer-managed KMS keys, or monitoring
subscriptions.

## Phase 4: cost visibility without activation drift

- Free Tier usage alerts are automatically sent at documented thresholds for an
  individual account; verify the current Billing preferences in the console.
- Standard AWS Budget monitoring and email notifications are currently free.
- A zero-spend budget alerts after spend exceeds USD 0.01, but it needs an
  explicitly approved notification address.
- Budget reports, action-enabled budgets beyond the current free allowance,
  Cost Explorer API polling, and other cost-management features require a fresh
  pricing check.
- Free Plan credit depletion is not the same as billed spend. Monitor both
  `get-account-plan-state` and Free Tier usage.

Do not enable Cost Explorer merely to draw a budget graph. Do not create an SNS
topic when direct Budget email delivery is sufficient.

## Phase 5: audit and deployment boundary

Use CloudTrail Event History for bounded recent management-event review before
creating a persistent trail. An S3-backed trail, CloudWatch Logs delivery,
customer-managed KMS keys, Config recorders, Security Hub, GuardDuty, Inspector,
WAF, NAT Gateways, Route 53 hosted zones, public IPv4 addresses, and workloads
must each have a current estimate and separate approval.

For a website or API, load `aws-website-deployment.md`. Require a reviewed
CloudFormation change set, explicit profile and Region, private origin where
applicable, TLS, security headers, logging decision, rollback artifact, and cost
estimate before creation.

## Required readback

After every approved bootstrap write, independently read back:

- caller identity;
- Free Plan type, status, remaining credits, and expiration;
- Organizations non-membership;
- the exact changed setting;
- whether excluded paid services remain inactive.

Record expected and actual values as `PASS`, `FAIL`, or `N/A`. A successful CLI
exit without configuration readback is not acceptance.

## Official sources

- Free Tier FAQs: https://aws.amazon.com/free/free-tier-faqs/
- Free Tier terms: https://aws.amazon.com/free/terms/
- Choosing a plan: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html
- Tracking Free Tier usage: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/tracking-free-tier-usage.html
- Free Tier service authorization: https://docs.aws.amazon.com/service-authorization/latest/reference/list_freetier.html
- GetAccountPlanState CLI: https://docs.aws.amazon.com/cli/latest/reference/freetier/get-account-plan-state.html
- IAM MFA-protected API access: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_mfa_configure-api-require.html
- IAM permissions boundaries: https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html
- S3 account Block Public Access: https://docs.aws.amazon.com/AmazonS3/latest/userguide/configuring-block-public-access-account.html
- EBS encryption by default: https://docs.aws.amazon.com/ebs/latest/userguide/encryption-by-default.html
- EBS snapshot Block Public Access: https://docs.aws.amazon.com/ebs/latest/userguide/block-public-access-snapshots.html
- EC2 IMDS defaults: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-new-instances.html
- AWS Budgets pricing: https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/
- CloudTrail Event History: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html
