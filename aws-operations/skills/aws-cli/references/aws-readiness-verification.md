# AWS CLI + documentation + security double-check matrix

Run this matrix before any production deployment and before **every write command**.

## 1) CLI readiness

```bash
aws --version
aws help >/tmp/aws-help.txt
aws lambda help >/tmp/aws-lambda-help.txt
aws s3 help >/tmp/aws-s3-help.txt
aws ec2 help >/tmp/aws-ec2-help.txt
aws ecs help >/tmp/aws-ecs-help.txt
aws eks help >/tmp/aws-eks-help.txt
aws rds help >/tmp/aws-rds-help.txt
aws cloudfront help >/tmp/aws-cloudfront-help.txt
aws wafv2 help >/tmp/aws-wafv2-help.txt
aws acm help >/tmp/aws-acm-help.txt
aws s3control help >/tmp/aws-s3control-help.txt
aws apigateway help >/tmp/aws-apigw-rest-help.txt
aws apigatewayv2 help >/tmp/aws-apigw-v2-help.txt
aws elbv2 help >/tmp/aws-elbv2-help.txt
aws ecr help >/tmp/aws-ecr-help.txt
aws secretsmanager help >/tmp/aws-secretsmanager-help.txt
aws cognito-idp help >/tmp/aws-cognito-help.txt
aws inspector2 help >/tmp/aws-inspector2-help.txt
aws cloudwatch help >/tmp/aws-cloudwatch-help.txt
aws logs help >/tmp/aws-cloudwatch-logs-help.txt
aws cloudtrail help >/tmp/aws-cloudtrail-help.txt
aws guardduty help >/tmp/aws-guardduty-help.txt
aws securityhub help >/tmp/aws-securityhub-help.txt
aws organizations help >/tmp/aws-org-help.txt
aws configservice help >/tmp/aws-config-help.txt
aws budgets help >/tmp/aws-budgets-help.txt
aws iam help >/tmp/aws-iam-help.txt
aws sts help >/tmp/aws-sts-help.txt
aws macie2 help >/tmp/aws-macie-help.txt
aws route53 help >/tmp/aws-route53-help.txt
aws route53resolver help >/tmp/aws-route53resolver-help.txt
```

## 2) Capability gap check

If any command above fails, compare to service dependency requirements in `aws-service-playbooks.md` and remove unsupported services from deployment scope.

`vpc` is not a top-level CLI command; use `aws ec2` for VPC resources:
- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-vpcs`
- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-subnets`
- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-security-groups`
- `config` is reserved for `aws configure`; the AWS Config namespace is `aws configservice`.
- Macie namespace is `aws macie2` (not `aws macie`).
- Amazon Inspector's current CLI namespace is `aws inspector2`; `aws inspector`
  is the legacy Inspector Classic namespace.
- Public website delivery also needs `cloudfront`, `wafv2`, `acm`, `route53`,
  `s3api`, `cloudwatch`, `logs`, `cloudtrail`, and the topology-specific commands
  listed in `aws-website-deployment.md`.

## 3) Identity + auth sanity

```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-user                  # only when the expected principal is an IAM user
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-roles --max-items 20 # only when role inventory is in scope
```

If account context is wrong, stop and do not proceed with write commands.

## 4) Doc/index freshness and official source checks

- The procedural pre-write sequence and evidence requirements live only in
  `references/aws-prewrite-gate.md`; this reference supplies capability and
  documentation checks and does not create a second, recursive gate.
- Use only official AWS docs pages (service docs and CLI docs).
- Confirm each service dependency maps to an official reference in `aws-reference-index.md` before adding commands.
- If any doc is missing for a required service, add it before runbook execution.

## 5) Pre-production security checklist

- Confirm MFA and role constraints:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-account-summary`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity`
- Confirm trail and alerts:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail describe-trails`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch describe-alarms`
- Confirm budgets and cost alarms are set (or approved temporary exceptions).

Only proceed to write commands after all checks pass.
