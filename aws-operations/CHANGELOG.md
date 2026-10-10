# Change log

This is the AWS Operations app's change log, built from the consolidation round reports. Versions before 0.3.1 are not described in the round reports or in README.md.

## 0.4.0: no built-in account, a code-enforced command guard, and wider coverage

- Round 2 of the kirocrew_apps audit, 2026-10-08. (source: kirocrew-apps-audit/aws-operations.md, round2/aws-operations.md)
- The scanner has no built-in account, Region or profile. It reads `auditAccount`, `auditRegion`, `auditProfile` (and optional `extraRegions`, `productionAccounts`, `nonProductionAccounts`, `allowProductionScan`) from the app settings, `data/config.json`, else from `AWS_OPERATIONS_AUDIT_*` variables, and refuses with "Configure the scanner" when they are unset. `default` and admin-named profiles are refused. The STS assumed-role gate now checks the configured account. (F1)
- An account not listed as non-production is production, and a production account is scanned only after `allowProductionScan` is true. (F11)
- New reads: S3 bucket policy status and bucket Block Public Access, IAM Access Analyzer active findings, CloudFront distributions (global endpoint), CloudFormation stack status and termination protection, ECS service public IPs. Up to 8 extra Regions for regional checks; findings carry their Region. (F3, F4)
- `lambda list-functions` runs with `--query` so environment values stay in the CLI process. (F5)
- New `skills/aws-cli/scripts/aws_command_guard.py`: every agent AWS command goes through it; explicit profile and Region, no credential output, no data tracing, no unauthenticated endpoint, writes need `--approve-write --account`, production accounts also `--confirm-production`, output redacted. Both agents' shell settings deny direct `aws`, `boto3`, `sam deploy`/`cdk deploy` and `~/.aws` credential reads, and auto-approve only the guard's `check`. (F2)
- The conductor can start `aws-agent` in its folder with `session_create`/`session_send` (both always ask) and read the reply with `session_read_message`; it is denied `--approve-write`, and `spawn`/`cron` stay off. Its paths honour `AWS_OPERATIONS_DATA_DIR` and `KIROCREW_HOME`. (F7, F8)
- New playbooks for SAM, CDK, ECR, DynamoDB, Step Functions, Glue/Athena, KMS, Secrets Manager, AWS Health, S3 bucket exposure, Access Analyzer and CloudFront/CloudFormation posture; the older playbooks use guarded `${AWS_PROFILE_NAME:?}`/`${AWS_REGION_NAME:?}` variables. (F9, F10)
- Windows is a declared platform; the runtime layout check is now `scripts/check_runtime_layout.py`, and docs say `python`. (F6)

## 0.3.4: route auth from the deployed export, and its own conductor

- Rounds 13 and 14; the reports date both 2026-10-02. (source: integration-r10.md)
- API Gateway route auth is read from each stage's deployed export (`get-export`, `export-api`), written to a temporary directory and deleted at once. An unauthenticated route is Critical, health checks included; if the export cannot be read, the scan falls back to the resource tree and says so. (source: r13-aws-operations.md)
- New stage checks: data tracing on is Critical; a stage without access logs and SAM's implicit `Stage` stage are Medium. An API-key-only method no longer counts as authenticated. (source: r13-aws-operations.md)
- An unauthenticated Lambda Function URL is Critical, and every alias URL is checked. On a WebSocket API only `$connect` is judged, and a missing `$connect` is Critical. (source: r13-aws-operations.md)
- An open route on a REST API whose only endpoint type is PRIVATE is Medium; README and the daily-scan SOP now say so. (source: r14-ops-venture-research.md)
- The Free Plan gate now blocks hyphenated services (`access-analyzer`, `sso-admin`) and the CLI spelling `configservice`, fails when no planned write is named, tokenises full command lines and blocks anything it cannot parse. (source: r13-aws-operations.md, r14-ops-venture-research.md)
- Scan fixes: AWS-supplied names are passed as `--opt=value`; CloudTrail access-key IDs are masked; a later "disabled" answer no longer resets a failed read to `checked`; unreadable budget recipients are a coverage gap, shown as `?`; terminated instances are skipped; Inspector status is read from the right field; budget spend shows the highest reading. (source: r13-aws-operations.md, r14-ops-venture-research.md)
- A usage budget (unit `GB`) no longer crashes the dashboard's money view; the guard is in the backend and in the UI source and bundle. Duplicate React keys are fixed. (source: r13-aws-operations.md, r14-ops-venture-research.md)
- The `aws-cli` skill: every documented AWS CLI command names `--profile`; Lambda and ECS environment values are never printed; destructive steps need the exact command, what is lost and whether it can be undone before an explicit yes; a new perimeter-and-production reference covers preview, rollback and the no-open-route rule. (source: r13-aws-operations.md)
- Backend hardening: malformed proxy headers fail closed, the handler has a 30-second socket timeout, and the package verifier's write-verb check is an allowlist. (source: r13-aws-operations.md)
- The app ships its own `aws-operations-conductor`, which the `AWS Operations/Conductor` folder opens, plus a session-folder declaration. The conductor can read and (after asking) create its folders. (source: r13-aws-operations.md, r14-ops-venture-research.md)
- The runtime layout check also compares the installed backend, SOPs, UI bundle and version. The backend route is declared as `/apps/aws-operations/api`, and `backend/server.py` and the UI package files carry 0.3.4. (source: r14-ops-venture-research.md)

## 0.3.3: this package is the only source of `aws-agent` and `aws-cli`

- `aws-agent` and the `aws-cli` skill now live only in this package (moved here on 2026-09-30). The synchronized mirror and `tools/sync_aws_cli_skill.py` are gone, and `scripts/check-runtime-layout.sh` reports an installed copy that differs from this source. (source: aws-operations.md)
- Every AWS subprocess gets `os.devnull` as its credential file, instance metadata disabled, and ambient credential variables removed. (source: aws-operations.md)
- The pre-write Free Plan gate has a 120-second timeout and fails closed on it. (source: aws-operations.md)
- The `aws-cli` skill's triggers name AWS ("deploy to AWS", "AWS cost", ...) instead of bare words like "deploy". (source: aws-operations.md)

## 0.3.2: no scan on startup

- The app does not scan on backend or page startup. (source: README.md)

## 0.3.1: AWS CLI discovery for packaged macOS backends

- CLI discovery fix for packaged macOS backends. (source: README.md)
