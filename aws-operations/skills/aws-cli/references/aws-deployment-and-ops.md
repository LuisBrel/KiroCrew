# Deployment and operations playbooks

## Pre-deploy checklist

1. Confirm identity, target, and blast radius
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-user`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-regions --query "Regions[].RegionName"`
2. Confirm organization and billing context
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations describe-organization`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" budgets describe-budgets --account-id "${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}"`
3. Verify service quotas and capacity assumptions
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" service-quotas list-service-quotas --service-code s3`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" service-quotas list-service-quotas --service-code lambda`
4. Validate security and policy baseline
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations list-policies --filter SERVICE_CONTROL_POLICY`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" securityhub get-enabled-standards`
5. Confirm no active rollback blockers
   - pending deletions, failed stack updates, active incident window

## Service playbooks (change-only flows)

Every `put-`, `create-`, `update-`, `publish-` and stop/start step below is a
write. Before each one: complete the pre-write gate and
`aws-perimeter-and-production.md`, show the exact command, account, Region,
resource, impact and rollback, and wait for an explicit yes.

### S3 hardening + static site
1. `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api put-public-access-block --bucket <bucket> --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true`
2. Review and apply lifecycle for cost control:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api put-bucket-lifecycle-configuration --bucket <bucket> --lifecycle-configuration "file://${S3_LIFECYCLE_CONFIGURATION_FILE:?set S3_LIFECYCLE_CONFIGURATION_FILE}"`
3. Encrypt and verify:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api put-bucket-encryption --bucket <bucket> --server-side-encryption-configuration file://sse-kms.json`
4. Add bucket policy for specific principals only.
5. For CloudFront behind S3, use OAC for new private origins and inspect the
   distribution configuration/OAC signing behavior, the bucket policy's distribution
   `AWS:SourceArn`, bucket and account-level Block Public Access, and any SSE-KMS key
   policy.

### Lambda deployment
1. Audit role and env first:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda get-function --function-name <fn> --query 'Configuration.{Runtime:Runtime,Role:Role,Timeout:Timeout,MemorySize:MemorySize,Version:Version}'` (never print `Environment`)
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda get-policy --function-name <fn>`
2. Publish immutable versions before alias shifts:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda publish-version --function-name <fn>`
3. Attach aliases for traffic shifting:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda update-alias --function-name <fn> --name prod --function-version <n>`
4. Validate concurrency, timeout, memory, and permissions with canary invocation.
5. Keep code signing on where possible:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda list-code-signing-configs`

### EC2 / Autoscaling operations
1. Snapshot any mutable volume used for production:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 create-snapshot --volume-id <id>`
2. Use controlled stop/start for OS and dependency work.
3. Validate security groups and route tables before service changes.
4. Update with minimal blast radius: one instance / one AZ first in autoscale groups.

### ECS/Fargate rollout
1. Pull current service state:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecs describe-services --cluster <cluster> --services <service>`
2. Register new task definition revision and keep old one usable.
3. Derive `minimumHealthyPercent` and `maximumPercent` from desired count and
   capacity; do not lower minimum healthy percent by default. Use a deployment
   circuit breaker and alarms where appropriate.
4. Verify target health before increasing traffic.

### EKS rollout
1. Validate cluster status and nodegroup drift:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" eks describe-cluster --name <cluster>`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" eks list-nodegroups --cluster-name <cluster>`
2. Stage updates in a non-production environment with same IAM and VPC boundaries.
3. Update workloads with immutable image tags and change approval.
4. Use `kubectl`/GitOps controller validation after each wave.

### RDS changes
1. Snapshot before schema or parameter drift:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" rds create-db-snapshot --db-instance-identifier <id> --db-snapshot-identifier <name>`
2. Confirm encryption and backups are enabled.
3. Apply controlled parameter changes in maintenance window.
4. Validate replication and failover path before user-facing changes.

### CloudFront / API Gateway
1. Export current config:
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront get-distribution --id <dist>`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront get-distribution-config --id <dist>`
2. For API Gateway, record each stage's `deploymentId` and audit live route auth
   from the deployed export, not the template (`aws-perimeter-and-production.md`
   sections 4 and 6):
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-rest-apis`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-stages --rest-api-id <id>`
   - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-export --rest-api-id <id> --stage-name <stage> --export-type oas30 --parameters extensions=apigateway --accepts application/json export.json`
3. Enable WAF in front of public APIs where possible.
4. Validate cache behavior and TTL before production update.

## Post-deploy verification

- Health and capacity
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch get-metric-statistics` (service-specific)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-instances --filters Name=instance-state-name,Values=running`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecs describe-services --cluster <cluster> --services <service>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda get-function-configuration --function-name <fn> --query '{Runtime:Runtime,Timeout:Timeout,MemorySize:MemorySize,Version:Version,State:State}'`
- Logs and error windows:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" logs tail /aws/lambda/<fn> --since 30m`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" logs tail /ecs/<cluster>/<service> --since 15m`
- Access/control confirmation:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<id> --max-items 50`

## Safe rollback defaults

- Keep previous revision and restore pointer.
- Keep immutable artifacts (versioned Lambda, task definitions, AMIs, container image tags).
- API Gateway: point the stage back at the recorded prior `deploymentId`
  (`aws-perimeter-and-production.md` section 6), then repeat the export check.
- Rollback sequence:
  - stop new capacity changes,
  - restore previous alias/traffic/launch config,
  - re-run health checks,
  - remove temporary guard overrides.

## Operations hygiene

- Turn on cost alerting and anomaly alerts.
- Tag every new resource consistently:
  - `Owner`, `Project`, `Environment`, `CostCenter`, `DataClass`.
- Periodically inspect tag coverage with AWS Resource Explorer `tag:none` scoped to a
  Region/resource type or a service inventory joined to tag data. The Resource Groups
  Tagging API cannot find resources that have never had tags.
