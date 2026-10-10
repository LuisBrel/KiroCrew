# AWS perimeter and production rules

Load this reference before any change to an internet-facing resource (API Gateway
route, stage, authorizer or deployment; Lambda function URL; S3 public access;
CloudFront; the IaC that defines them), before any deployment, and before any
destructive or protection-weakening command. These rules add to the pre-write gate;
they never replace it. Every command below is read-only unless it says WRITE.

## 1. Assume production

- An account, stage or resource is production unless its name, tag or profile
  shows `dev`, `test`, `beta`, `alpha`, `staging` or `sandbox`. Unknown means
  production.
- Reads use a ReadOnly role profile. A write role is used only for an approved
  write, only for that write, and never as a default or fallback profile.
- Every command names `--profile` and, for regional services, `--region`.

## 2. Deploy flow: preview, explicit yes, apply, read back

1. Preview. Create the CloudFormation change set and show it before anything runs:

   ```bash
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-change-set \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}"
   aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation get-template \
     --stack-name "${STACK_NAME:?set STACK_NAME}" --change-set-name "${CHANGE_SET_NAME:?set CHANGE_SET_NAME}" \
     --template-stage Processed --output json
   ```

   For SAM, grep the Processed template for `"security"`: SAM's `Auth` transform
   rewrites it, so the file you wrote is not the one that ships. Confirm no
   unexpected IAM change, replacement or deletion is in scope.
2. Explicit yes. Show the exact command, account ID, Region, resources, blast
   radius and rollback, then wait for an explicit yes in the active conversation.
   A broad request, an earlier yes, or a schedule is not that yes.
3. Apply only what was previewed (WRITE: `execute-change-set`).
4. Read back the live result (section 4) and the alarms for the observation window.

## 3. No unauthenticated route. Health checks are NOT an exception.

- `AuthorizationType: NONE`, `security: [{NONE: []}]` or a missing `security`
  requirement on an internet-facing route is a CRITICAL finding. A Lambda function
  URL with `AuthType: NONE`, on the function or on any alias, is the same finding.
  An API key alone (`apiKeyRequired`, an `x-api-key` scheme) is not
  authentication.
- Rejected justifications: health or liveness probe, non-prod, internal, demo,
  "no sensitive data", IP allowlisting, and authentication enforced downstream of
  the gateway. The only exception is a CORS `OPTIONS` preflight whose integration
  is `MOCK`. Anything else needs a documented security exception, not a comment.
- Set `OpenApiVersion` on every `AWS::Serverless::Api`; without it SAM creates a
  second stage named `Stage` that serves the same routes.
- Enumerate stages, not only APIs. A stage nobody created on purpose is a finding:

  ```bash
  aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-stages --rest-api-id "${REST_API_ID:?set REST_API_ID}" \
    --query 'item[].{stage:stageName,deployment:deploymentId,accessLog:accessLogSettings.destinationArn}'
  ```

## 4. Audit route auth from the DEPLOYED export, never from the template

Routes inherit `DefaultAuthorizer` at SAM-transform time and a stage serves a
deployment, not the latest edit, so neither the template nor `get-resources` says
what is live. Export each stage and check that every method carries a `security`
requirement naming a real authorizer (a scheme with `x-amazon-apigateway-authtype`
or `x-amazon-apigateway-authorizer`, or a JWT `oauth2` scheme), not only an API key:

```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-export \
  --rest-api-id "${REST_API_ID:?set REST_API_ID}" --stage-name "${STAGE_NAME:?set STAGE_NAME}" \
  --export-type oas30 --parameters extensions=apigateway --accepts application/json export.json
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigatewayv2 export-api \
  --api-id "${HTTP_API_ID:?set HTTP_API_ID}" --stage-name "${STAGE_NAME:?set STAGE_NAME}" \
  --specification OAS30 --output-type JSON --include-extensions export.json
```

The AWS Operations scan does this per stage. Delete the export file afterwards: it
names integrations and authorizers.

## 5. Logging: access logs ON, data tracing NEVER

- Never set `dataTraceEnabled: true` (console: "Log full requests/responses data")
  on any stage, in any method setting. Requests carry bearer tokens in headers, and
  data tracing writes those tokens into CloudWatch Logs for anyone with log read.
  There is no technical control that stops it, so treat it as CRITICAL wherever found.
- Access logging is required. Never add a request-header field to an access-log
  format; use named `$context` fields only.

## 6. Rollback, recorded before the deploy

Record these before any deploy; they are the minimum rollback inputs:

- API Gateway: the stage's current `deploymentId` (`get-stages` above). Rollback is
  WRITE: `aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway update-stage --rest-api-id <id>
  --stage-name <stage> --patch-operations op=replace,path=/deploymentId,value=<previous-id>`,
  through the same preview and yes.
- CloudFormation: the prior template revision and parameters; roll back with a
  reviewed change set, never by hand-editing resources.
- Lambda: the previous version behind the alias. CloudFront: the prior config ETag.
  S3 site: the previous release prefix.

After a rollback, repeat the export check in section 4.

## 7. Destructive and protection-weakening actions

Delete, terminate, remove, revoke, detach, deregister, a modify or update that
replaces or drops data, and disabling termination protection, deletion protection,
MFA delete, versioning, backups or backup retention each need an explicit
confirmation in the active conversation. Ask for it only after showing: the exact
command, the account ID, Region and resource, what is lost or exposed, and whether
it can be undone. Never disable a protection to make a deploy or delete succeed.

Before deleting a stack that touches API Gateway, check whether it owns the
account-wide `AWS::ApiGateway::Account` singleton; deleting it removes the
CloudWatch role every API in the Region uses for access logs:

```bash
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" apigateway get-account --query cloudwatchRoleArn
aws --profile "${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}" --region "${AWS_REGION_NAME:?set AWS_REGION_NAME}" cloudformation describe-stack-resources \
  --stack-name "${STACK_NAME:?set STACK_NAME}" --query "StackResources[?ResourceType=='AWS::ApiGateway::Account']"
```
