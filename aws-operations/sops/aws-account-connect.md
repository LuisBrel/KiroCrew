---
name: aws-account-connect
description: Establish a least-privilege AWS CLI connection for aws-agent without storing long-lived AWS access keys in KiroCrew.
---

# AWS account connection

## Safety boundary

This SOP configures authentication only. It does not authorize AWS resource changes or start a scan. Never paste credentials into chat, app files, shell history, repositories, prompts, or KiroCrew secrets.

Use one dedicated read-only profile and record its name as `auditProfile` in the app settings. The commands below use the suggested name `kirocrew-audit`; substitute yours. Do not use or modify the AWS `default` profile, and do not name an administrator profile: the scanner refuses both.

## Route A: IAM Identity Center for supervised operation

IAM Identity Center is the default route for interactive work. It provides temporary credentials and avoids long-lived IAM user access keys.

1. Confirm the installed CLI is AWS CLI v2:

   ```bash
   command -v aws
   aws --version
   ```

2. In AWS, create or select a permission set dedicated to security review. Start with the AWS managed `SecurityAudit` policy and add only the read actions proven necessary by coverage-gap evidence. Do not grant `AdministratorAccess` to make checks convenient.

3. Configure the named SSO profile interactively:

   ```bash
   aws configure sso --profile kirocrew-audit
   ```

4. Authenticate when a human is present:

   ```bash
   aws sso login --profile kirocrew-audit
   ```

5. Record the scan scope in the AWS Operations settings. The app has no built-in account, Region or profile, and Scan now refuses with "Configure the scanner" until these are set. Write `<data folder>/config.json` (the data folder is `AWS_OPERATIONS_DATA_DIR` when set, otherwise the installed app's `data` folder), or set the matching environment variables `AWS_OPERATIONS_AUDIT_ACCOUNT`, `AWS_OPERATIONS_AUDIT_REGION` and `AWS_OPERATIONS_AUDIT_PROFILE`:

   ```json
   {
     "auditAccount": "ACCOUNT_ID",
     "auditRegion": "REGION",
     "auditProfile": "kirocrew-audit",
     "extraRegions": [],
     "nonProductionAccounts": [],
     "productionAccounts": [],
     "allowProductionScan": false
   }
   ```

   An account not listed in `nonProductionAccounts` counts as production, and Scan now refuses a production account until `allowProductionScan` is `true`. Decide that per account; the scan stays read-only either way.

6. Verify that the account configured in the profile matches the temporary identity and the account approved in the settings:

   ```bash
   approved_account="${AWS_OPERATIONS_AUDIT_ACCOUNT:?set AWS_OPERATIONS_AUDIT_ACCOUNT to the auditAccount value}"
   expected_account="$(aws configure get sso_account_id --profile kirocrew-audit)"
   actual_account="$(aws sts get-caller-identity --profile kirocrew-audit --query Account --output text)"
   test -n "$expected_account" && test "$expected_account" = "$actual_account"
   test "$actual_account" = "$approved_account"
   aws sts get-caller-identity --profile kirocrew-audit
   ```

7. Confirm the permission set cannot mutate resources. Run the readiness verification and a bounded read-only scan. Every `AccessDenied` becomes a documented visibility gap for least-privilege review; it is not a reason to grant broad access automatically.

8. After the identity check and read-only review succeed, open AWS Operations and select **Scan now** when a scan is requested. This app does not install a recurring scan schedule.

Modern SSO token-provider profiles can refresh AWS role credentials while the IAM Identity Center login session remains valid. When that login expires, a human must run `aws sso login --profile kirocrew-audit` again. The next requested scan reports the missing audit profile; it never falls back to another profile.

## Route B: IAM Roles Anywhere with macOS Keychain for noninteractive temporary credentials

Use this route only when requested scans need temporary credentials without an interactive SSO login. It requires AWS-side setup and is not a shortcut around least privilege.

1. Create a dedicated read-only IAM role, permission boundary where applicable, IAM Roles Anywhere trust anchor, Roles Anywhere profile, and end-entity certificate. Scope trust to the intended certificate attributes and account.

2. Download the official signed `aws_signing_helper` for the exact macOS architecture from AWS. Verify the published SHA-256 checksum before installation.

3. Put the certificate and associated private key in a dedicated macOS Keychain. Restrict the item's access control to the official helper binary. Do not export the private key into the app package or `~/.aws`.

4. Configure the AWS profile with `credential_process` using `aws_signing_helper credential-process` and `--cert-selector`. On macOS, `--cert-selector` lets the helper find the certificate and associated private key in Keychains on the search list, so no plaintext private-key path is needed.

5. Add a non-secret custom profile value named `kirocrew_expected_account_id` and compare it with STS before every scan:

   ```bash
   aws configure set kirocrew_expected_account_id ACCOUNT_ID --profile kirocrew-audit
   expected_account="$(aws configure get kirocrew_expected_account_id --profile kirocrew-audit)"
   actual_account="$(aws sts get-caller-identity --profile kirocrew-audit --query Account --output text)"
   test -n "$expected_account" && test "$expected_account" = "$actual_account"
   test "$actual_account" = "${AWS_OPERATIONS_AUDIT_ACCOUNT:?set AWS_OPERATIONS_AUDIT_ACCOUNT to the auditAccount value}"
   ```

6. Test after logout and reboot before relying on noninteractive credential retrieval. A locked Keychain, expired certificate, revoked trust anchor, helper upgrade, or changed binary path must fail closed and become a visible coverage gap.

Do not store an IAM user's access key in Keychain and call that equivalent. Keychain protects local storage, but it does not remove the long-lived credential, rotation, revocation, or blast-radius risk. Prefer IAM Identity Center for humans and IAM Roles Anywhere or a native AWS workload role for unattended software.

## Required acceptance evidence

- AWS CLI path and version.
- Profile name and authentication mode, with no credential material.
- Expected account source, the `auditAccount` setting, and the matching STS account.
- The account's production classification and, for a production account, who set `allowProductionScan` and when.
- Caller ARN and partition.
- Default Region plus the enabled-Region inventory.
- Permission-set or role name and review date.
- Successful read-only readiness verification.
- Explicit confirmation that no recurring scan schedule was installed by this app.

Configuration is not production acceptance. Observe the first requested scan, recheck its identity, and review its coverage gaps.
