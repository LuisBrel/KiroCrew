# AWS CLI foundations

## 1) Verify installation and version

```bash
aws --version
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity
```

`aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity` confirms network, credentials, and role/account context.

## 2) Install and update

- macOS: `brew install awscli`
- Recheck: `aws --version`
- Upgrade: `brew upgrade awscli`
- Verify CLI docs visibility: `aws help`

## 3) Credential methods (prefer in this order)

1. IAM Identity Center / SSO (preferred for humans)
   - `aws configure sso --profile <profile>`
   - `aws sso login --profile <profile>`
2. Temporary credentials via role assumption / role chaining (preferred for automation)
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts assume-role`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity`
3. Long-term access keys (least preferred)
   - use `aws configure --profile <profile>` only in approved secure contexts

## 4) Profiles and environment layout

- Shared location: `~/.aws/config` and `~/.aws/credentials`
- Key pattern:
  - Always set `--profile <profile-name>` for deterministic target selection.
  - Example config snippet:

```ini
[profile prod-readonly]
region = eu-west-1
output = json
role_arn = arn:aws:iam::123456789012:role/ReadOnlyRole
source_profile = mfa

[profile dev]
region = us-east-1
output = json
sso_start_url = https://d-xxxx.awsapps.com/start
sso_region = us-east-1
sso_account_id = 123456789012
sso_role_name = ReadOnly
```

## 5) Safer default command style

- Use JSON output for automation: `--output json`
- Narrow output with `--query`
- Pagination control with `--page-size` and `--max-items`
- Use table mode only for human reading: `--output table`
- Avoid unbounded list calls on production accounts:
  - `--max-items 100`
- Treat examples using `<placeholder>` as non-executable pseudocode. For an actual
  command, set and quote explicit target context rather than relying on shell defaults.

## 6) Common safe checks

- Caller context:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity --query Arn --output text`
- Current IAM user (only when the expected principal is an IAM user):
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-user`
- Account aliases:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-account-aliases`
- Region state:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-regions --all-regions --query "Regions[].RegionName" --output table`
  - `echo $AWS_REGION`
  - `echo $AWS_DEFAULT_REGION`

## 7) Profile-first command template

```bash
export AWS_PROFILE_NAME="replace-with-approved-profile"
export AWS_REGION_NAME="replace-with-approved-region"
aws --no-cli-pager --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" \
  --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-instances \
  --filters "Name=instance-state-name,Values=running" \
  --query "Reservations[].Instances[].{Id:InstanceId,Name:Tags[?Key=='Name']|[0].Value,Type:InstanceType}" \
  --output table
```

Use this shape for all account-changing operations: profile, region, query, tight output shape.

## 8) Optional local safety bootstrap

- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" configure set cli_auto_prompt off`
- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" configure set cli_follow_urlparam false`
- `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" configure set output json`
- Set shell pager off: `export AWS_PAGER=""`
- Ensure AWS CLI output truncation does not hide evidence:
  - `export AWS_MAX_ATTEMPTS=10`

## 9) Common account-scope preflight (before any write)

```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-user # only for an expected IAM user
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations describe-organization # only when Organizations is in scope
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-regions --query 'Regions[].RegionName'
```

`sts get-caller-identity` is the universal identity check. The other checks are
conditional discovery checks, not proof that an assumed role, organization, or target
Region is safe to change.
