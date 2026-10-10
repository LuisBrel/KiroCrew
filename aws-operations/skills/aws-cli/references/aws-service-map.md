# AWS services: practical operations map

## Identity and access
- IAM: users, roles, groups, policies, identity center
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-role --role-name <name>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-attached-role-policies --role-name <name>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-users`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam list-roles`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations describe-organization`
- Security services:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" guardduty list-detectors`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" securityhub get-enabled-standards`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" iam get-account-summary`
- KMS: customer managed keys
  - Playbook: references/aws-service-playbooks-more.md section 7
- Secrets Manager
  - Playbook: references/aws-service-playbooks-more.md section 8
- IAM Access Analyzer
  - Playbook: references/aws-service-playbooks-more.md section 11

## Compute and container
- EC2: workloads and AMIs
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-instances --filters Name=instance-state-name,Values=running`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 start-instances --instance-ids ...` (WRITE: pre-write gate and an explicit yes)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 stop-instances --instance-ids ...` (WRITE: pre-write gate and an explicit yes)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-volumes`
- Lambda: event-driven functions
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda list-functions`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda get-function --function-name <name> --query 'Configuration.{Runtime:Runtime,Role:Role,Version:Version}'` (never print `Environment`)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" lambda list-function-event-invoke-configs --function-name <function-name>`
- ECS/Fargate: task scheduling and services
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecs list-clusters`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecs list-services --cluster <cluster>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecs describe-services --cluster <cluster> --services <svc>`
- EKS: managed Kubernetes operations
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" eks list-clusters`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" eks describe-cluster --name <cluster>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" eks list-nodegroups --cluster-name <cluster>`

## Storage and data
- S3: object storage and static hosting
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3 ls`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api list-buckets`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api list-objects-v2 --bucket <bucket-name> --max-items 100 --query 'Contents[].Key'` (bounded; object names can be sensitive)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api get-bucket-encryption --bucket <bucket-name>`
  - Playbook: references/aws-service-playbooks-more.md section 10
- EBS / EFS / FSx
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-volumes`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" efs describe-file-systems`
- RDS: managed SQL/NoSQL services
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" rds describe-db-instances`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" rds describe-db-clusters`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" dynamodb list-tables`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" dynamodb describe-table --table-name <name>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api list-buckets` (metadata plane for backups / logs)
- DynamoDB
  - Playbook: references/aws-service-playbooks-more.md section 4

## Networking
- VPC, subnets, route tables, ACLs, SGs
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-vpcs`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-subnets`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-route-tables`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-security-groups`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-network-acls`
- DNS and traffic
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" route53 list-hosted-zones`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" route53 list-resource-record-sets --hosted-zone-id Z...`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-vpc-endpoints`
- Load balancing
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" elbv2 describe-load-balancers`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" elbv2 describe-target-groups`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" wafv2 list-web-acls --scope REGIONAL`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" wafv2 list-web-acls --scope CLOUDFRONT --region us-east-1`

## Content delivery and edge
- CloudFront
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront list-distributions`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront get-distribution --id <distId>`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront list-distributions-by-web-acl-id --web-acl-id <id>`
  - Playbook: references/aws-service-playbooks-more.md section 12
- API Gateway
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-rest-apis`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigatewayv2 get-apis`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-usage-plans`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" apigateway get-export --rest-api-id <id> --stage-name <stage> --export-type oas30 --parameters extensions=apigateway --accepts application/json export.json` (live route auth; see `aws-perimeter-and-production.md`)

## Eventing and integration
- SQS, SNS, EventBridge
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sqs list-queues`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sns list-topics`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" events list-rules`
- Step Functions / SWF (workflow)
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" stepfunctions list-state-machines`
  - Playbook: references/aws-service-playbooks-more.md section 5

## Data and analytics
- Athena / Glue / Redshift
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" athena list-work-groups`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" glue get-databases`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" redshift describe-clusters`
  - Playbook: references/aws-service-playbooks-more.md section 6
- OpenSearch / Elasticsearch
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" opensearch list-domain-names`

## Delivery and CI/CD
- CodePipeline / CodeBuild / CloudFormation
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" codepipeline list-pipelines`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" codebuild list-projects`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE`
  - Playbook: references/aws-service-playbooks-more.md section 12
- AWS SAM
  - Playbook: references/aws-service-playbooks-more.md section 1
- AWS CDK
  - Playbook: references/aws-service-playbooks-more.md section 2
- ECR / deployment artifacts
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecr describe-repositories`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ecr describe-images --repository-name <name>`
  - Playbook: references/aws-service-playbooks-more.md section 3
- Static website baseline
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api list-buckets` and `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudfront list-distributions`

## Observability and operations
- CloudWatch and logs
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" logs describe-log-groups`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" logs describe-metric-filters`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch describe-alarms`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch list-metrics`
- CloudTrail and audit
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail describe-trails`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --max-items 20`
- AWS Health
  - Playbook: references/aws-service-playbooks-more.md section 9

## Identity-safe command selection rule

For every service in production, start with describe/list commands, then include an explicit change plan, and only then run write commands.
