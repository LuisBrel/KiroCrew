# AWS service playbooks (expanded)

Every command names `--profile` and, for a regional service, `--region`, through
guarded variables (`SKILL.md` rule 8). IAM, Route 53 and Organizations are global
and take only `--profile`; CloudFront is served from `us-east-1`. More services:
`aws-service-playbooks-more.md`.

## 1) S3 production playbook

### Scope and goal
Use this for new bucket creation, hardening, and public-access remediation.

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api head-bucket \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api get-bucket-ownership-controls \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api get-bucket-encryption \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api get-public-access-block \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api get-bucket-policy \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}"
```

### Safe hardening actions
- Block public ACLs and public bucket policy.
- Confirm object ownership and ownership enforcement.
- Enforce server-side encryption. Select SSE-S3, SSE-KMS, or DSSE-KMS from the data
  classification and access model; a per-bucket KMS key is not universally required.
- For a CloudFront website origin, use origin access control (OAC), not a new
  origin access identity (OAI), and use the S3 REST origin rather than an S3
  website endpoint. Restrict the bucket policy to the intended distribution.

### Deploy commands (example)
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api put-public-access-block \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" s3api put-bucket-encryption \
  --bucket "${BUCKET_NAME:?set BUCKET_NAME}" \
  --server-side-encryption-configuration "file://${S3_ENCRYPTION_CONFIGURATION_FILE:?set S3_ENCRYPTION_CONFIGURATION_FILE}"
```

### Rollback
- Restore prior policy from versioned backup.
- Remove restrictions only with explicit risk approval.

## 2) Lambda production playbook

### Scope
Function code, aliases, concurrency, permissions.

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda get-function \
  --function-name "${FUNCTION_NAME:?set FUNCTION_NAME}" \
  --query 'Configuration.{Runtime:Runtime,Role:Role,Handler:Handler,Timeout:Timeout,MemorySize:MemorySize,Version:Version}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda get-function-configuration \
  --function-name "${FUNCTION_NAME:?set FUNCTION_NAME}" \
  --query '{Runtime:Runtime,Role:Role,Handler:Handler,Timeout:Timeout,MemorySize:MemorySize,Version:Version}'
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda get-policy \
  --function-name "${FUNCTION_NAME:?set FUNCTION_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda list-tags \
  --resource "${FUNCTION_ARN:?set FUNCTION_ARN}"
```

### Safe deploy sequence
1. Validate runtime, timeout, memory, and role.
2. Publish an immutable version.
3. For a progressive release, use weighted alias routing configuration or CodeDeploy;
   a direct alias version update is a full cutover and needs explicit approval.
4. Validate canary.

### Example
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda publish-version \
  --function-name "${FUNCTION_NAME:?set FUNCTION_NAME}"
# Direct alias updates are full cutovers. Use only for an approved full-cutover plan.
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" lambda update-alias \
  --function-name "${FUNCTION_NAME:?set FUNCTION_NAME}" --name prod --function-version "${LAMBDA_VERSION:?set LAMBDA_VERSION}"
```

### Security hardening checks
- Enable code signing where required.
- Remove unused IAM permissions from execution role.
- Use least privilege resource-based permissions.

## 3) ECS production playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecs describe-clusters \
  --clusters "${ECS_CLUSTER:?set ECS_CLUSTER}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecs describe-services \
  --cluster "${ECS_CLUSTER:?set ECS_CLUSTER}" --services "${ECS_SERVICE:?set ECS_SERVICE}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ecs describe-task-definition \
  --task-definition "${TASK_DEFINITION:?set TASK_DEFINITION}" \
  --query 'taskDefinition.{Family:family,Revision:revision,TaskRole:taskRoleArn,ExecutionRole:executionRoleArn,Images:containerDefinitions[].image}'
```

### Safe deploy sequence
1. Register new task definition revision.
2. Update service with conservative `minimumHealthyPercent` and `maximumPercent`.
3. Wait until target health is steady.
4. Increase traffic gradually.

## 4) EC2 production playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-instances \
  --instance-ids "${INSTANCE_ID:?set INSTANCE_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-security-groups \
  --group-ids "${SECURITY_GROUP_ID:?set SECURITY_GROUP_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-vpcs
```

### Safe change sequence
1. Snapshot root and data volumes.
2. Apply one change per maintenance window.
3. Verify SSH/range rules and patch posture.
4. Revert via snapshot/AMI path if required.

## 5) RDS production playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" rds describe-db-instances \
  --db-instance-identifier "${DB_INSTANCE_ID:?set DB_INSTANCE_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" rds describe-db-snapshots \
  --db-instance-identifier "${DB_INSTANCE_ID:?set DB_INSTANCE_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" rds describe-db-parameters \
  --db-parameter-group-name "${DB_PARAMETER_GROUP:?set DB_PARAMETER_GROUP}"
```

### Safe deploy sequence
1. Snapshot before schema migration.
2. Stage migrations in lower environment.
3. Use controlled maintenance windows.
4. Validate replication and failover before and after.

## 6) CloudFront + API Gateway playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region us-east-1 cloudfront get-distribution \
  --id "${DISTRIBUTION_ID:?set DISTRIBUTION_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-rest-apis
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigatewayv2 get-apis
```

### Live route authentication
Audit from each stage's deployed export, never the template, and record the
stage's `deploymentId` for rollback (`aws-perimeter-and-production.md`):
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-stages \
  --rest-api-id "${REST_API_ID:?set REST_API_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-export \
  --rest-api-id "${REST_API_ID:?set REST_API_ID}" --stage-name "${STAGE_NAME:?set STAGE_NAME}" \
  --export-type oas30 --parameters extensions=apigateway --accepts application/json export.json
```

### Safe rollout
1. Update origin settings and behavior cache policy in staging equivalent.
2. Use immutable deployment artifact IDs.
3. Submit distribution update and wait for deployed state.
4. Run targeted path health checks from multiple regions.

## 7) VPC and security controls playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-vpcs
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-subnets
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-route-tables
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-security-group-rules
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" ec2 describe-nat-gateways
```

### Safe pattern
- Introduce one route/security-group change at a time.
- Add temporary broad-monitoring alarms before opening ingress.
- Prefer private endpoints and security group source constraints.

## 8) SNS / SQS / EventBridge eventing playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" sns list-topics
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" sqs list-queues
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" events list-rules
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" events list-targets-by-rule \
  --rule "${EVENT_RULE_NAME:?set EVENT_RULE_NAME}"
```

### Safe rollout
1. Confirm dead-letter queue and retention policy for every critical queue/topic path.
2. Add idempotent retry/backoff and DLQ redrive policy checks before changing handlers.
3. Validate target permissions and cross-account access boundaries before enabling production rules.
4. Test with one synthetic message and monitor processing until steady state.

### Security hardening checks
- Use resource policies that restrict `Principal`/`AWS` scopes to exact ARNs.
- Encrypt SQS queues and SNS topics where sensitive payloads transit.
- Restrict wildcard events where possible and disable accidental fan-out.

## 9) Route 53 / DNS playbook

Route 53 is global: these commands take `--profile` only.

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" route53 list-hosted-zones
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" route53 list-resource-record-sets \
  --hosted-zone-id "${HOSTED_ZONE_ID:?set HOSTED_ZONE_ID}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" route53 get-health-check-count
```

### Safe rollout
1. Validate records with a TTL-aware staged cutover strategy.
2. Use one reviewed, atomic Route 53 change batch for coupled create/delete, failover,
   or weighted-record changes; do not split an atomic transition for its own sake.
3. Keep rollback A/AAAA and CNAME pointers ready.
4. If health checks are active, confirm thresholds and probe behavior post-change.

## 10) CloudFormation + CI/CD guardrail playbook

### Read-only checks
```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation list-stacks \
  --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stack-events \
  --stack-name "${STACK_NAME:?set STACK_NAME}"
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" codepipeline list-pipelines
```

### Safe rollout
1. Review template change set and explicit IAM/resource policy diffs before execution.
2. Enable stack policy and termination protection where suitable.
3. Use change sets for every non-trivial deployment.
4. Keep rollback triggers and event alarm monitors active for drift-prone resources.

### Audit and security checks
- Ensure CloudFormation operations stay within approved service quotas and SCP boundaries.
- Require signed approval before deleting public endpoints or security groups from stack updates.
