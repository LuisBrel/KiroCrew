# AWS daily and release operations checklist

## A) Daily operator readiness

- Confirm identity context:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" sts get-caller-identity`
- Confirm target Regions enabled for the account (this is not a service-health check):
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" ec2 describe-regions --query 'Regions[].RegionName'`
- Confirm budgets and anomaly alerts:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" budgets describe-budgets --account-id "${AWS_ACCOUNT_ID:?set AWS_ACCOUNT_ID}"`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudwatch describe-alarms --query "MetricAlarms[?StateValue=='ALARM']"`
- Confirm mandatory logging is configured and active:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail describe-trails`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail get-trail-status --name "${CLOUDTRAIL_NAME:?set CLOUDTRAIL_NAME}"`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail get-event-selectors --trail-name "${CLOUDTRAIL_NAME:?set CLOUDTRAIL_NAME}"`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" configservice describe-configuration-recorders`
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" configservice describe-configuration-recorder-status`

## B) Pre-change control plan (required before every write)

1. Define blast radius in one line:
   - account, region, service, resources, owner, approver.
2. Choose scope profile:
   - read-only first, then planned write command list.
3. Capture current state:
   - export command outputs for config artifacts where possible (JSON).
4. Capture rollback path:
   - exact command to restore last known good state.
5. Confirm run window:
   - UTC start/end + impact window owner.
6. For public website or API work, record the delivery path:
   - domains, certificate region, entry point, origin, Web ACL, authentication
     boundary, logs/alarms, and immutable rollback release.
   - complete `aws-website-deployment.md` after the universal gate and before
     the first AWS write command.

## C) Post-change validation

- Verify state transition:
  - service-specific describe/get commands.
- Validate logs around the change window:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" logs tail ... --since 30m`
- Confirm alarms remain green for 15-30 minutes.
- Confirm CloudTrail for unexpected actions post-change.
  - `lookup-events` is a bounded, Region-specific recent management/Insights lookup,
    not complete audit or incident evidence; use retained trail logs for that.

## D) Weekly governance hygiene

- Find untagged resources with a scoped inventory:
  - use AWS Resource Explorer `tag:none` with an explicit Region and resource type,
    or join a per-service inventory to its tag data. `get-resources` does not return
    resources that have never had tags.
- Find public-facing buckets:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" s3api list-buckets`
  - inspect each bucket policy and ACL status
- Detect high-risk IAM changes:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=AttachUserPolicy --max-items 100`
- Validate SCP and guardrails drift:
  - `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" organizations list-policies --filter SERVICE_CONTROL_POLICY`

## E) Emergency containment quick steps

1. Freeze automation triggers/pipelines.
2. Pause deployment pipelines.
3. Apply temporary guardrails (SCP or IAM deny statements) for the affected action.
4. Execute predefined incident response plan and keep all command outputs logged.
