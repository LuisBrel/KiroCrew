# AWS service playbooks (more)

The app's scanner (Scan now) runs the core reads of sections 10-12 automatically:
bucket policy status and Block Public Access, Access Analyzer findings, CloudFront
posture and stack termination protection. Ownership controls, encryption and drift
in those sections, and all of sections 1-9, are manual read checks.

Same shape as `aws-service-playbooks.md`. Unlabelled commands are reads. Every WRITE
runs the pre-write gate (`SKILL.md` rule 5), then preview, explicit yes, apply,
read back (`aws-perimeter-and-production.md` section 2). A destructive or
protection-weakening step also needs the impact statement of `SKILL.md` rule 3.
Every command names `--profile` and, for a regional service, `--region`; set
`AWS_PROFILE_NAME` and `AWS_REGION_NAME` explicitly, never from a shell default.

## 1) AWS SAM playbook

### Scope
SAM templates deployed through CloudFormation change sets. The SAM transform rewrites
the template, so the Processed template is what ships, not the file you wrote.

### Read-only checks
```bash
sam validate --lint --template-file template.yaml \
  --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}"
sam build --template-file template.yaml
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stacks \
  --stack-name "${STACK_NAME:?set STACK_NAME}" \
  --query 'Stacks[0].{Status:StackStatus,TerminationProtection:EnableTerminationProtection,Drift:DriftInformation.StackDriftStatus}'
```

Record the rollback inputs before any change (for a JSON template use `--output json`):
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation get-template \
  --stack-name "${STACK_NAME:?set STACK_NAME}" --template-stage Original --query TemplateBody --output text > prior-template.yaml
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stacks \
  --stack-name "${STACK_NAME:?set STACK_NAME}" --query 'Stacks[0].Parameters'
```

### WRITE steps
1. Package (WRITE: uploads build artifacts to the bucket; changes no stack). Image
   functions also need `--image-repository`.
   ```bash
   sam package --template-file .aws-sam/build/template.yaml \
     --s3-bucket "${SAM_ARTIFACT_BUCKET:?set SAM_ARTIFACT_BUCKET}" --output-template-file packaged.yaml \
     --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}"
   ```
2. Preview (WRITE: creates a change set; changes no resource). Use
   `--change-set-type CREATE` for a new stack. Pass only the capabilities the template
   needs: `CAPABILITY_NAMED_IAM` for named IAM resources, `CAPABILITY_AUTO_EXPAND`
   for nested applications. Above 51,200 bytes, upload the template and use
   `--template-url`.
   ```bash
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation create-change-set \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" \
     --change-set-type UPDATE --template-body file://packaged.yaml --capabilities CAPABILITY_IAM
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation wait change-set-create-complete \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}"
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-change-set \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" \
     --query 'Changes[].ResourceChange.{Action:Action,Logical:LogicalResourceId,Type:ResourceType,Replace:Replacement}'
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation get-template \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" \
     --template-stage Processed --output json > processed.json
   ```
   Grep `processed.json` for `"security"` and check every route against
   `aws-perimeter-and-production.md` section 3. Any `Replace: True`, deletion or IAM
   change not in the plan stops the deploy.
3. Explicit yes: show the command, account ID, Region, the change list, blast radius
   and rollback, then wait.
4. Apply (WRITE):
   ```bash
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation execute-change-set \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}"
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation wait stack-update-complete \
     --stack-name "${STACK_NAME:?set STACK_NAME}"
   ```
5. Read back: the `describe-stacks` check above, then the deployed-export check of
   `aws-perimeter-and-production.md` section 4 for every API in the stack.

With `sam deploy`, stop at the change set with `--no-execute-changeset` and review it
as in step 2. Never pass `--no-confirm-changeset`; keep `confirm_changeset = true` in
`samconfig.toml`.

Termination protection (WRITE; disabling it with `--no-enable-termination-protection`
is protection-weakening):
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation update-termination-protection \
  --enable-termination-protection --stack-name "${STACK_NAME:?set STACK_NAME}"
```

### Rollback
- Update still in progress: `cloudformation cancel-update-stack` (WRITE) returns the
  stack to its prior state.
- Completed update: a new reviewed change set from `prior-template.yaml` with the
  recorded parameters, through the same gate. Never hand-edit stack resources.
- `UPDATE_ROLLBACK_FAILED`: fix the blocking resource, then
  `cloudformation continue-update-rollback` (WRITE).
- Lambda alias and API Gateway `deploymentId`: `aws-perimeter-and-production.md` section 6.

### Cost
SAM and CloudFormation add no charge for AWS resource types; you pay for the deployed
resources and the artifact bucket's storage. Third-party resource types and hooks are
billed per handler operation.

## 2) AWS CDK playbook

### Scope
CDK apps deployed as CloudFormation stacks. The CDK CLI has no `--region` flag: pin
`env` (account and Region) on every stack so the target never comes from a profile
default, and commit `cdk.context.json` so `cdk synth` is reproducible.

### Read-only checks
```bash
cdk synth --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" > /dev/null
cdk diff "${CDK_STACK:?set CDK_STACK}" --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}"
cdk bootstrap --show-template > bootstrap-template.yaml
```

Bootstrap stack review (default qualifier `hnb659fds`):
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stacks \
  --stack-name CDKToolkit \
  --query "Stacks[0].{Status:StackStatus,TerminationProtection:EnableTerminationProtection,Version:Outputs[?OutputKey=='BootstrapVersion'].OutputValue}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-role \
  --role-name "cdk-hnb659fds-deploy-role-${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}-${AWS_REGION_NAME:?set AWS_REGION_NAME}" \
  --query 'Role.AssumeRolePolicyDocument'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-attached-role-policies \
  --role-name "cdk-hnb659fds-cfn-exec-role-${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}-${AWS_REGION_NAME:?set AWS_REGION_NAME}"
```
Findings: a deploy-role trust naming another account (`cdk bootstrap --trust`), an
execution role with `AdministratorAccess` (the default unless
`--cloudformation-execution-policies` narrows it), an old bootstrap version, or
termination protection off.

### WRITE steps
1. Preview (WRITE: publishes assets to the bootstrap bucket and repository and creates
   a change set; changes no stack resource):
   ```bash
   cdk deploy "${CDK_STACK:?set CDK_STACK}" --method=prepare-change-set \
     --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}"
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-change-set \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" \
     --query 'Changes[].ResourceChange.{Action:Action,Logical:LogicalResourceId,Type:ResourceType,Replace:Replacement}'
   ```
   `STACK_NAME` is the deployed CloudFormation stack name, which can differ from the
   construct ID in `CDK_STACK`.
2. Explicit yes, as in section 1 step 3.
3. Apply (WRITE). `--require-approval broadening` (the default) is the minimum;
   prefer `any-change` in production. Never `--require-approval never`, on the command
   line, in `cdk.json` or in CI, and never `--method=direct` or `--hotswap` in
   production: both skip the change-set preview.
   ```bash
   cdk deploy "${CDK_STACK:?set CDK_STACK}" --method=execute-change-set \
     --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" --require-approval any-change \
     --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}"
   ```
4. Read back: `describe-stacks` status and the deployed-export check of
   `aws-perimeter-and-production.md` section 4.

`cdk bootstrap` is a WRITE to the `CDKToolkit` stack. Review `--trust`,
`--trust-for-lookup` and `--cloudformation-execution-policies` in the plan first.

### Rollback
- A failed deploy rolls back automatically; never pass `--no-rollback` in production.
- A completed bad deploy: redeploy the prior commit of the app through the same
  preview, explicit yes, apply, read back.
- Record the Lambda version, API Gateway `deploymentId` and template revision first
  (`aws-perimeter-and-production.md` section 6).

### Cost
The CDK itself is free. The bootstrap bucket and repository store every published
asset, so prune them; you pay for the deployed resources.

## 3) Amazon ECR playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr describe-repositories \
  --query 'repositories[].{Name:repositoryName,TagMutability:imageTagMutability,ScanOnPush:imageScanningConfiguration.scanOnPush,Encryption:encryptionConfiguration.encryptionType}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr get-registry-scanning-configuration \
  --query 'scanningConfiguration.{Type:scanType,Rules:rules}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr describe-image-scan-findings \
  --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --image-id imageTag="${IMAGE_TAG:?set IMAGE_TAG}" \
  --query '{Status:imageScanStatus.status,Counts:imageScanFindings.findingSeverityCounts}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr get-lifecycle-policy \
  --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --query lifecyclePolicyText --output text
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr get-repository-policy \
  --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --query policyText --output text
```
Findings: `MUTABLE` tags (a tag can be repointed under a running deploy; pin by
digest or go `IMMUTABLE`); scan-on-push off with basic scanning; CRITICAL or HIGH
counts; `ScanNotFoundException` (never scanned: UNKNOWN, not clean);
`LifecyclePolicyNotFoundException` (storage grows without bound); a repository policy
with `"Principal": "*"` or `"AWS": "*"` and no restricting `Condition` (public pull).
`RepositoryPolicyNotFoundException` means access is by IAM only.

### WRITE steps
- Tag immutability. CI that re-pushes the same tag, such as `latest`, starts failing.
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr put-image-tag-mutability \
    --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --image-tag-mutability IMMUTABLE
  ```
- Scan on push:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr put-image-scanning-configuration \
    --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --image-scanning-configuration scanOnPush=true
  ```
- Lifecycle policy. Preview first (the guard classes `start-` calls as writes; the
  preview expires nothing), then show which images would expire. Applying it is
  destructive: expired images are deleted and cannot be restored, so confirm no task
  definition or deployment still references them.
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr start-lifecycle-policy-preview \
    --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --lifecycle-policy-text "file://${ECR_LIFECYCLE_POLICY_FILE:?set ECR_LIFECYCLE_POLICY_FILE}"
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr get-lifecycle-policy-preview \
    --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}"
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr put-lifecycle-policy \
    --repository-name "${ECR_REPOSITORY:?set ECR_REPOSITORY}" --lifecycle-policy-text "file://${ECR_LIFECYCLE_POLICY_FILE:?set ECR_LIFECYCLE_POLICY_FILE}"
  ```
- A public repository policy: save the current `policyText`, then replace it with
  `ecr set-repository-policy` (WRITE) naming exact principals.

Registry login. The command guard refuses `ecr get-login-password` (it emits a
credential), so an agent never runs it. When a human pushes, the token goes straight
into `docker login` and is never echoed, assigned to a variable or written to a file:
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecr get-login-password \
  | docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION_NAME:?set AWS_REGION_NAME}.amazonaws.com"
```

### Rollback
- `--image-tag-mutability MUTABLE` and `scanOnPush=false` restore the prior settings.
- `ecr delete-lifecycle-policy` (WRITE) stops future expiry only; expired images are gone.
- Re-apply the saved repository policy with `set-repository-policy`.

### Cost
Storage is billed per GB-month, plus data transfer out of the Region. Basic scanning
has no charge; enhanced scanning is billed through Amazon Inspector per image.

## 4) Amazon DynamoDB playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb describe-table \
  --table-name "${TABLE_NAME:?set TABLE_NAME}" \
  --query 'Table.{Status:TableStatus,Billing:BillingModeSummary.BillingMode,DeletionProtection:DeletionProtectionEnabled,SSEType:SSEDescription.SSEType,KmsKey:SSEDescription.KMSMasterKeyArn,Stream:StreamSpecification.StreamViewType}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb describe-continuous-backups \
  --table-name "${TABLE_NAME:?set TABLE_NAME}" \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.{PITR:PointInTimeRecoveryStatus,Earliest:EarliestRestorableDateTime}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb list-backups \
  --table-name "${TABLE_NAME:?set TABLE_NAME}" \
  --query 'BackupSummaries[].{Name:BackupName,Created:BackupCreationDateTime,Type:BackupType,Status:BackupStatus}'
```
Findings: deletion protection off, PITR `DISABLED`, no recent backup on a production
table. A missing `SSEDescription` means an AWS owned key: encrypted, but with no key
policy or CloudTrail record you control. Never `scan`, `query`, `get-item` or an
export to inspect a table: those read the data itself.

### WRITE steps
- Take an on-demand backup before any risky `update-table` (costs storage):
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb create-backup \
    --table-name "${TABLE_NAME:?set TABLE_NAME}" --backup-name "${BACKUP_NAME:?set BACKUP_NAME}"
  ```
- Deletion protection and PITR:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb update-table \
    --table-name "${TABLE_NAME:?set TABLE_NAME}" --deletion-protection-enabled
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" dynamodb update-continuous-backups \
    --table-name "${TABLE_NAME:?set TABLE_NAME}" --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true
  ```
- Encryption key, billing mode or capacity changes also go through `update-table`
  (`--sse-specification`, `--billing-mode`). Billing-mode switches are rate-limited;
  check the current limit in the DynamoDB documentation before planning one.
- Read back with `describe-table` and `describe-continuous-backups` above.

### Rollback
- Re-apply the prior `describe-table` values. `--no-deletion-protection-enabled` and
  turning PITR off are protection-weakening (SKILL.md rule 3); turning PITR off also
  discards the restore window.
- Data damaged by a bad write: `dynamodb restore-table-to-point-in-time` or
  `restore-table-from-backup` (WRITE) restores into a NEW table, then cut over.

### Cost
PITR and on-demand backups are billed per GB-month of table size, restores per GB.
A customer managed KMS key adds KMS request charges.

## 5) AWS Step Functions playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" stepfunctions list-state-machines \
  --query 'stateMachines[].{Name:name,Type:type,Arn:stateMachineArn}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" stepfunctions describe-state-machine \
  --state-machine-arn "${STATE_MACHINE_ARN:?set STATE_MACHINE_ARN}" \
  --query '{Name:name,Status:status,Type:type,Role:roleArn,Logging:loggingConfiguration,Tracing:tracingConfiguration}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" stepfunctions list-executions \
  --state-machine-arn "${STATE_MACHINE_ARN:?set STATE_MACHINE_ARN}" --status-filter FAILED --max-items 20 \
  --query 'executions[].{Name:name,Arn:executionArn,Start:startDate,Stop:stopDate}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" stepfunctions describe-execution \
  --execution-arn "${EXECUTION_ARN:?set EXECUTION_ARN}" \
  --query '{Status:status,Error:error,Cause:cause,Start:startDate,Stop:stopDate}'
```
The queries leave out `definition` and each execution's `input` and `output`, which
can carry tokens or personal data. Findings: logging `OFF` or no destination (an
Express workflow then keeps no history at all); `includeExecutionData: true`, which
writes execution input and output into CloudWatch Logs, treated like API Gateway data
tracing; tracing disabled.

### WRITE steps
- Logging and tracing. Save the current `loggingConfiguration` and
  `tracingConfiguration` first; the log group's resource policy must allow delivery.
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" stepfunctions update-state-machine \
    --state-machine-arn "${STATE_MACHINE_ARN:?set STATE_MACHINE_ARN}" \
    --logging-configuration "file://${SFN_LOGGING_CONFIGURATION_FILE:?set SFN_LOGGING_CONFIGURATION_FILE}" \
    --tracing-configuration enabled=true
  ```
- `start-execution` and `redrive-execution` run the workflow and every side effect in
  it. Never run one without an explicit yes naming the input.

### Rollback
Re-apply the saved logging and tracing configuration with `update-state-machine`.
A definition change rolls back by re-applying the prior definition or published
version through the same gate.

### Cost
Standard workflows are billed per state transition, Express per request and duration.
X-Ray bills per trace; CloudWatch Logs bills ingestion and storage, which
`includeExecutionData` multiplies.

## 6) AWS Glue + Amazon Athena playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" glue get-databases \
  --query 'DatabaseList[].{Name:Name,Location:LocationUri}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" glue get-data-catalog-encryption-settings \
  --query 'DataCatalogEncryptionSettings.{AtRest:EncryptionAtRest.CatalogEncryptionMode,ConnectionPasswords:ConnectionPasswordEncryption.ReturnConnectionPasswordEncrypted}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" glue get-security-configurations \
  --query 'SecurityConfigurations[].{Name:Name,S3:EncryptionConfiguration.S3Encryption[0].S3EncryptionMode,Logs:EncryptionConfiguration.CloudWatchEncryption.CloudWatchEncryptionMode,Bookmarks:EncryptionConfiguration.JobBookmarksEncryption.JobBookmarksEncryptionMode}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" glue get-connections \
  --hide-password --query 'ConnectionList[].{Name:Name,Type:ConnectionType}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" athena list-work-groups \
  --query 'WorkGroups[].{Name:Name,State:State}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" athena get-work-group \
  --work-group "${ATHENA_WORKGROUP:?set ATHENA_WORKGROUP}" \
  --query 'WorkGroup.Configuration.{Enforce:EnforceWorkGroupConfiguration,CutoffBytes:BytesScannedCutoffPerQuery,Encryption:ResultConfiguration.EncryptionConfiguration.EncryptionOption,Output:ResultConfiguration.OutputLocation}'
```
Always pass `--hide-password` to `glue get-connections`: without it the output carries
connection passwords. Findings: catalog encryption `DISABLED`, connection passwords not
returned encrypted, a security configuration with S3 encryption `DISABLED`, a workgroup
that does not enforce its configuration (clients override output location and
encryption), no bytes-scanned cutoff, or unencrypted query results.

### WRITE steps
- Workgroup guardrails (10 GiB cutoff shown; the minimum is 10 MB):
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" athena update-work-group \
    --work-group "${ATHENA_WORKGROUP:?set ATHENA_WORKGROUP}" \
    --configuration-updates EnforceWorkGroupConfiguration=true,BytesScannedCutoffPerQuery=10737418240
  ```
- Catalog encryption: `glue put-data-catalog-encryption-settings` (WRITE) with the
  prior settings saved.
- Queries, crawlers and jobs spend money: `athena start-query-execution`,
  `glue start-crawler` and `glue start-job-run` each need an explicit yes naming the
  workgroup, its cutoff and the expected data scanned. Never run a query without one.

### Rollback
Re-apply the prior workgroup values. `RemoveBytesScannedCutoffPerQuery=true` removes
the cost cap and is protection-weakening.

### Cost
Athena SQL queries are billed per TB scanned, rounded up per MB with a 10 MB minimum
per query; the workgroup cutoff caps one query. Glue crawlers and jobs are billed per
DPU-hour; the Data Catalog bills storage and requests beyond its free tier.

## 7) AWS KMS playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms list-keys --query 'Keys[].KeyId'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms list-aliases \
  --query 'Aliases[].{Alias:AliasName,Key:TargetKeyId}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms describe-key \
  --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}" \
  --query 'KeyMetadata.{Id:KeyId,State:KeyState,Manager:KeyManager,Spec:KeySpec,Usage:KeyUsage,Origin:Origin,DeletionDate:DeletionDate,MultiRegion:MultiRegion}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms get-key-rotation-status \
  --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms get-key-policy \
  --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}" --policy-name default --query Policy --output text
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms list-grants \
  --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}" --query 'Grants[].{Grantee:GranteePrincipal,Operations:Operations}'
```
Review `KeyManager: CUSTOMER` keys; AWS managed keys rotate automatically and their
policy is not yours to edit. Findings: `PendingDeletion` (urgent: see the rollback),
rotation off on a customer managed symmetric key, and a key policy statement with
`"Principal": "*"` or `"AWS": "*"` and no `Condition` limiting `kms:CallerAccount`,
`aws:PrincipalOrgID` or `kms:ViaService`. Rotation status errors for asymmetric, HMAC
and imported keys; that is unsupported, not a finding. Never run `kms decrypt`,
`encrypt` or `generate-data-key` from a shell: they print plaintext or key material.

### WRITE steps
- Rotation:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms enable-key-rotation \
    --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}"
  ```
- Key policy: save the current policy, then `kms put-key-policy` (WRITE). A wrong
  policy can lock every principal out of the key; never pass
  `--bypass-policy-lockout-safety-check`.
- Deletion is destructive. After the waiting period every ciphertext under the key
  (S3 objects, EBS volumes, RDS storage, secrets, table data) is permanently
  unreadable and AWS cannot recover it. Before asking for the yes: show the key's
  aliases, grants and recent use, and prefer `kms disable-key` (reversible) for an
  observation window first. The window is 7 to 30 days; use 30.
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudtrail lookup-events \
    --lookup-attributes AttributeKey=ResourceName,AttributeValue="${KMS_KEY_ARN:?set KMS_KEY_ARN}" --max-items 20
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" kms schedule-key-deletion \
    --key-id "${KMS_KEY_ID:?set KMS_KEY_ID}" --pending-window-in-days 30
  ```

### Rollback
- During the waiting period only: `kms cancel-key-deletion` (the key returns
  `Disabled`), then `kms enable-key` (both WRITE). After it, nothing restores the key.
- `kms disable-key-rotation` and re-applying an older, broader policy are
  protection-weakening.

### Cost
Each customer managed key has a monthly fee; the first two automatic rotations each
add to it, and requests are billed per 10,000 beyond the free tier.

## 8) AWS Secrets Manager playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager list-secrets \
  --query 'SecretList[].{Name:Name,Rotation:RotationEnabled,LastRotated:LastRotatedDate,LastAccessed:LastAccessedDate,KmsKey:KmsKeyId}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager describe-secret \
  --secret-id "${SECRET_ID:?set SECRET_ID}" \
  --query '{Name:Name,Rotation:RotationEnabled,Rules:RotationRules,RotationLambda:RotationLambdaARN,NextRotation:NextRotationDate,KmsKey:KmsKeyId,Deleted:DeletedDate}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager get-resource-policy \
  --secret-id "${SECRET_ID:?set SECRET_ID}" --query ResourcePolicy --output text
```
NEVER `get-secret-value` or `batch-get-secret-value`: the app's command guard refuses
both, and no check needs the value. Findings: rotation off on a credential that can
rotate, a secret not accessed for months (confirm with its owner before removing),
no `KmsKeyId` (the `aws/secretsmanager` key, which cannot be shared cross-account),
a policy statement with `"Principal": "*"` and no `Condition`, and a `DeletedDate`.

### WRITE steps
- Rotation. This rotates immediately unless `--no-rotate-immediately` is passed, so
  every client still holding the old value must be able to refetch it:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager rotate-secret \
    --secret-id "${SECRET_ID:?set SECRET_ID}" --rotation-lambda-arn "${ROTATION_LAMBDA_ARN:?set ROTATION_LAMBDA_ARN}" \
    --rotation-rules AutomaticallyAfterDays=30
  ```
- Resource policy: save the current one, then `secretsmanager put-resource-policy`
  with `--block-public-policy`.
- Deletion: `delete-secret --recovery-window-in-days 30`; never
  `--force-delete-without-recovery`.

### Rollback
- A bad rotation: list versions (prints no values), then move `AWSCURRENT` back.
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager list-secret-version-ids \
    --secret-id "${SECRET_ID:?set SECRET_ID}" --query 'Versions[].{Id:VersionId,Stages:VersionStages}'
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" secretsmanager update-secret-version-stage \
    --secret-id "${SECRET_ID:?set SECRET_ID}" --version-stage AWSCURRENT \
    --move-to-version-id "${PREVIOUS_VERSION_ID:?set PREVIOUS_VERSION_ID}" --remove-from-version-id "${CURRENT_VERSION_ID:?set CURRENT_VERSION_ID}"
  ```
- `cancel-rotate-secret` turns automatic rotation off and is protection-weakening.
- A deleted secret: `restore-secret` (WRITE) within the recovery window.

### Cost
Billed per secret per month (replicas included) and per 10,000 API calls; the rotation
Lambda bills as a normal function.

## 9) AWS Health playbook

### Read-only checks
The Health API is served from `us-east-1` and covers every Region.
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 health describe-events \
  --filter '{"eventStatusCodes":["open","upcoming"]}' \
  --query 'events[].{Arn:arn,Service:service,Type:eventTypeCode,Category:eventTypeCategory,Region:region,Status:statusCode,Start:startTime}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 health describe-affected-entities \
  --filter eventArns="${HEALTH_EVENT_ARN:?set HEALTH_EVENT_ARN}" \
  --query 'entities[].{Entity:entityValue,Status:statusCode}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 health describe-event-details \
  --event-arns "${HEALTH_EVENT_ARN:?set HEALTH_EVENT_ARN}" --query 'successfulSet[].eventDescription.latestDescription'
```
The API needs a Business, Enterprise On-Ramp or Enterprise Support plan. Without one it
returns `SubscriptionRequiredException`: record Health as UNKNOWN, never as "no
events". The free alternative is the AWS Health Dashboard in the console, which has no
CLI. A `scheduledChange` event (instance retirement, maintenance) needs action before
its start time.

### WRITE steps
None in this playbook. The organizational view
(`enable-health-service-access-for-organization`) is an Organizations write and falls
under the account-plan gate of `SKILL.md` rule 5.

### Rollback
Not applicable.

### Cost
The API carries no per-call charge; the support plan it needs does.

## 10) S3 bucket exposure playbook

### Read-only checks
Bucket control-plane metadata only. Never read objects: no `get-object`, `s3 cp`,
`s3 sync` or `select-object-content`.
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3control get-public-access-block \
  --account-id "${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}"
for bucket in $(aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api list-buckets --query 'Buckets[].Name' --output text); do
  bucket_region=$(aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api get-bucket-location --bucket "$bucket" --query LocationConstraint --output text)
  [ "$bucket_region" = "None" ] && bucket_region=us-east-1
  echo "== $bucket ($bucket_region)"
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "$bucket_region" s3api get-bucket-policy-status --bucket "$bucket" --query PolicyStatus.IsPublic
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "$bucket_region" s3api get-public-access-block --bucket "$bucket" --query PublicAccessBlockConfiguration
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "$bucket_region" s3api get-bucket-ownership-controls --bucket "$bucket" --query 'OwnershipControls.Rules[0].ObjectOwnership'
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "$bucket_region" s3api get-bucket-encryption --bucket "$bucket" --query 'ServerSideEncryptionConfiguration.Rules[0].ApplyServerSideEncryptionByDefault'
done
```
Reading the errors: `NoSuchBucketPolicy` means no bucket policy (not public through a
policy); `NoSuchPublicAccessBlockConfiguration` means no bucket-level block, so only
the account-level block protects it; `OwnershipControlsNotFoundError` means ACLs are
still enabled, so check `s3api get-bucket-acl` for `AllUsers` or `AuthenticatedUsers`
grantees. `AccessDenied` is UNKNOWN, never clean. A legacy `EU` location constraint
means `eu-west-1`. Findings: `IsPublic: true`, any block flag `false` where the
account block does not cover it, ACLs enabled.

### WRITE steps
- Bucket-level block: the `put-public-access-block` command in
  `aws-service-playbooks.md` section 1; account level is
  `s3control put-public-access-block --account-id` (WRITE). A site that serves public
  reads straight from S3 goes dark: move it behind CloudFront OAC (section 12) first.
- Disable ACLs. Writers that send ACLs other than `bucket-owner-full-control` start
  failing:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api put-bucket-ownership-controls \
    --bucket "${BUCKET_NAME:?set BUCKET_NAME}" --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'
  ```

### Rollback
Re-apply the recorded prior configuration. Removing a block or re-enabling ACLs is
protection-weakening (SKILL.md rule 3).

### Cost
Block Public Access and ownership controls have no charge; the reads are ordinary
low-cost requests.

## 11) IAM Access Analyzer playbook

### Read-only checks
Analyzers are Regional: run these in every Region in use. No analyzer in a Region is
UNKNOWN coverage, not a clean result.
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" accessanalyzer list-analyzers \
  --query 'analyzers[].{Name:name,Type:type,Status:status,Arn:arn}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" accessanalyzer list-findings-v2 \
  --analyzer-arn "${ANALYZER_ARN:?set ANALYZER_ARN}" --filter '{"status":{"eq":["ACTIVE"]}}' \
  --query 'findings[].{Id:id,Type:resourceType,Resource:resource,Finding:findingType,Owner:resourceOwnerAccount,Updated:updatedAt}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" accessanalyzer get-finding-v2 \
  --analyzer-arn "${ANALYZER_ARN:?set ANALYZER_ARN}" --id "${FINDING_ID:?set FINDING_ID}"
```
What `resourceType` means on an `ExternalAccess` finding: a principal outside the zone
of trust (the account or organization) can reach it.

- `AWS::S3::Bucket`, `AWS::S3Express::DirectoryBucket`: bucket policy, ACL or access point.
- `AWS::IAM::Role`: the trust policy lets an external principal assume the role.
- `AWS::KMS::Key`: key policy or grant lets an external principal use the key.
- `AWS::Lambda::Function`, `AWS::Lambda::LayerVersion`: resource policy allows invoke or layer read.
- `AWS::SQS::Queue`, `AWS::SNS::Topic`, `AWS::SecretsManager::Secret`, `AWS::ECR::Repository`,
  `AWS::EFS::FileSystem`, `AWS::DynamoDB::Table`, `AWS::DynamoDB::Stream`: resource policy.
- `AWS::EC2::Snapshot`, `AWS::RDS::DBSnapshot`, `AWS::RDS::DBClusterSnapshot`: shared
  with another account or public.

Unused-access analyzers report `UnusedIAMRole`, `UnusedIAMUserAccessKey`,
`UnusedIAMUserPassword` and `UnusedPermission` (including `AWS::IAM::User`); internal
access analyzers report `InternalAccess`.

### WRITE steps
- Create the free account analyzer:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" accessanalyzer create-analyzer \
    --analyzer-name "${ANALYZER_NAME:?set ANALYZER_NAME}" --type ACCOUNT
  ```
  `ACCOUNT_UNUSED_ACCESS`, `ORGANIZATION_UNUSED_ACCESS` and internal access analyzers
  cost money: put the monthly charge in the request for the yes. `ORGANIZATION` types
  need Organizations delegated administration, which the account-plan gate covers.
- Fix a finding at the resource (remove the external grant), not at the finding.
  Archiving (`update-findings --status ARCHIVED`) or an archive rule hides it; state why.

### Rollback
`update-findings --status ACTIVE` and `delete-archive-rule` (both WRITE) restore
visibility. `delete-analyzer` discards its findings history.

### Cost
External access analyzers are free. Unused-access and internal access analyzers are
billed monthly per resource analyzed; custom policy checks are billed per call.

## 12) CloudFront + CloudFormation posture playbook

### Read-only checks
CloudFront is global and served from `us-east-1`.
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront list-distributions \
  --query 'DistributionList.Items[].{Id:Id,Domain:DomainName,Viewer:DefaultCacheBehavior.ViewerProtocolPolicy,BehaviorViewers:CacheBehaviors.Items[].ViewerProtocolPolicy,MinTls:ViewerCertificate.MinimumProtocolVersion,DefaultCert:ViewerCertificate.CloudFrontDefaultCertificate,WebAcl:WebACLId,OriginOac:Origins.Items[].OriginAccessControlId,OriginOai:Origins.Items[].S3OriginConfig.OriginAccessIdentity}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront list-origin-access-controls \
  --query 'OriginAccessControlList.Items[].{Id:Id,Name:Name,Signing:SigningBehavior}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stacks \
  --query 'Stacks[].{Name:StackName,Status:StackStatus,TerminationProtection:EnableTerminationProtection,Drift:DriftInformation.StackDriftStatus,Parent:ParentId}'
```
CloudFront findings: `allow-all` on any behavior (plain HTTP served; use
`redirect-to-https` or `https-only`); `MinimumProtocolVersion` older than
`TLSv1.2_2021` on a custom certificate (the default `*.cloudfront.net` certificate
cannot be raised); an empty `WebACLId` (no WAF); an S3 REST origin with no
`OriginAccessControlId` (public bucket or legacy OAI; migrate to OAC).

CloudFormation findings: a production stack with termination protection off; a
`*_FAILED`, `ROLLBACK_COMPLETE` or `UPDATE_ROLLBACK_COMPLETE` status; drift
`NOT_CHECKED` (unknown). The query leaves out `Outputs` and `Parameters`, which can
hold values.

Drift detection changes no resource, but it starts an operation that describes every
resource in the stack and can throttle a large one, so it needs an explicit yes:
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation detect-stack-drift \
  --stack-name "${STACK_NAME:?set STACK_NAME}" --query StackDriftDetectionId --output text
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stack-drift-detection-status \
  --stack-drift-detection-id "${DRIFT_DETECTION_ID:?set DRIFT_DETECTION_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stack-resource-drifts \
  --stack-name "${STACK_NAME:?set STACK_NAME}" --stack-resource-drift-status-filters MODIFIED DELETED \
  --query 'StackResourceDrifts[].{Logical:LogicalResourceId,Type:ResourceType,Status:StackResourceDriftStatus}'
```
The query leaves out `PropertyDifferences`, which can show values such as environment
variables; read it only for the one resource the fix needs.

### WRITE steps
- CloudFront (the website gate, `SKILL.md` rule 7, also applies). Save the config and
  its `ETag`, edit only the `DistributionConfig` part, apply, wait, read back:
  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront get-distribution-config \
    --id "${DISTRIBUTION_ID:?set DISTRIBUTION_ID}" > prior-distribution-config.json
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront update-distribution \
    --id "${DISTRIBUTION_ID:?set DISTRIBUTION_ID}" --if-match "${DISTRIBUTION_ETAG:?set DISTRIBUTION_ETAG}" \
    --distribution-config "file://${DISTRIBUTION_CONFIG_FILE:?set DISTRIBUTION_CONFIG_FILE}"
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront wait distribution-deployed \
    --id "${DISTRIBUTION_ID:?set DISTRIBUTION_ID}"
  ```
- Stack termination protection: the `update-termination-protection` command in section 1.

### Rollback
CloudFront: re-apply `prior-distribution-config.json`'s `DistributionConfig` with the
current `ETag`. Disabling termination protection is protection-weakening.

### Cost
CloudFront configuration reads and drift detection have no charge. A WAF web ACL bills
monthly per ACL and rule plus per request.
