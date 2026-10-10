# Secure AWS website and API delivery

Use this runbook for a new or changed public website, web application, API, custom
domain, certificate, CDN behavior, WAF policy, origin, or public deployment pipeline.
It applies to static sites, SPAs, server-rendered sites, container services, Lambda,
API Gateway, App Runner, and Amplify Hosting.

## 1. Mandatory sequence and stop conditions

Before the first AWS write command, complete all of the following in order:

1. `aws-full-coverage-matrix.md`
2. `aws-readiness-verification.md`
3. Section B of `aws-operations-checklist.md`
4. This runbook's relevant topology, security, observability, and rollout sections

Treat uploads, cache invalidations, DNS changes, certificate changes, WAF changes,
configuration changes, and pipeline releases as writes. Record the target account,
region, domains, entry point, origin, environment, owner, approval, blast radius,
and exact rollback release before continuing.

Stop and obtain a corrected plan when any item is unknown or fails:

- The caller identity, account, region, domain ownership, or deployment role is not
  expected.
- The public entry point lacks HTTPS, an intentional authentication boundary, a Web
  ACL where AWS supports direct association (or an approved protected-edge design),
  logs, alarms, or a tested rollback path.
- A static origin can be read directly from the internet, a workload has accidental
  public network access, or a secret could be delivered to a browser.
- A change would use a broad, unreviewed policy, a long-lived CI key, a wildcard
  bucket policy, an unbounded cache invalidation, or an unscoped security scan.

## 2. Select the topology before designing resources

Choose the smallest managed topology that meets the product requirement. Keep
production separated from non-production, preferably by account, and do not reuse a
development distribution, bucket, Web ACL, or deployment role for production.

| Workload | Default secure shape | Do not use it when |
|---|---|---|
| Public static site or SPA | Route 53 -> CloudFront + WAF -> private S3 REST origin with OAC | The application needs server-side rendering, private server logic, or long-running work. |
| SPA plus API | CloudFront + WAF for the site; authenticated API Gateway + Lambda or a separate protected application origin | The API requires private networking or sustained CPU/connection handling. |
| Server-rendered or container web app | CloudFront + WAF -> ALB -> private ECS/Fargate or EKS workloads across multiple AZs | A managed serverless or App Runner service is demonstrably simpler and meets the runtime needs. |
| Serverless HTTP application | CloudFront + WAF -> API Gateway -> Lambda; use Cognito/JWT or a Lambda authorizer on every route | It needs long-running connections, unsupported runtime behavior, or private service topology. |
| Managed front-end hosting | Amplify Hosting with a dedicated environment, protected deployment role, custom domain, WAF, logs, and alarms | It would hide a required network, compliance, or deployment control. |

For public content, separate the presentation origin from API and administrative
paths. Never rely on a hidden URL, client-side route, CloudFront custom header, or
frontend code as an authorization boundary.

## 3. Verify CLI capability, then account authorization

CLI help proves that the installed CLI recognizes a service. It does **not** prove
that the profile is authorized, the service is enabled, a quota is available, or a
resource is correctly configured. Run this local, read-only capability check before
planning a site topology; add only the services used by the chosen topology.

```bash
website_services=(sts iam s3api cloudfront wafv2 acm route53 cloudwatch logs cloudtrail configservice securityhub inspector2)
for website_service in "${website_services[@]}"; do
  aws --no-cli-pager "$website_service" help >/dev/null || {
    printf 'AWS CLI does not provide required service: %s\n' "$website_service" >&2
    exit 2
  }
done
```

Add these capability checks as needed:

```bash
# Serverless API
aws --no-cli-pager apigatewayv2 help >/dev/null
aws --no-cli-pager lambda help >/dev/null
aws --no-cli-pager cognito-idp help >/dev/null

# Containers or server-rendered application
aws --no-cli-pager elbv2 help >/dev/null
aws --no-cli-pager ecs help >/dev/null
aws --no-cli-pager ecr help >/dev/null
aws --no-cli-pager secretsmanager help >/dev/null
```

Then use the intended AWS profile for identity and discovery. All following commands
are read-only; replace every placeholder and stop on an unexpected result.

```bash
aws --profile <profile> sts get-caller-identity
aws --profile <profile> cloudfront get-distribution-config --id <distribution-id>
aws --profile <profile> wafv2 list-web-acls --scope CLOUDFRONT --region us-east-1
aws --profile <profile> wafv2 list-web-acls --scope REGIONAL --region <region>
aws --profile <profile> acm list-certificates --region us-east-1
aws --profile <profile> route53 list-resource-record-sets --hosted-zone-id <zone-id>
```

For a static origin, also inspect bucket public-access block, ownership controls,
encryption, policy, and versioning. For an application origin, inspect listeners,
target groups, security groups, task/function configuration, resource policies,
image provenance, and secret references before changing them.

```bash
aws --profile <profile> s3api get-public-access-block --bucket <bucket>
aws --profile <profile> s3api get-bucket-ownership-controls --bucket <bucket>
aws --profile <profile> s3api get-bucket-encryption --bucket <bucket>
aws --profile <profile> s3api get-bucket-policy --bucket <bucket>
aws --profile <profile> s3api get-bucket-versioning --bucket <bucket>
aws --profile <profile> s3control get-public-access-block --account-id <account-id>
aws --profile <profile> cloudfront get-origin-access-control --id <oac-id>
aws --profile <profile> elbv2 describe-listeners --load-balancer-arn <alb-arn>
aws --profile <profile> ecs describe-services --cluster <cluster> --services <service>
aws --profile <profile> lambda get-function-configuration --function-name <function> \
  --query '{Runtime:Runtime,Role:Role,Handler:Handler,Timeout:Timeout,MemorySize:MemorySize,Version:Version}'
aws --profile <profile> lambda get-policy --function-name <function>
```

## 4. Identity, delivery pipeline, and change control

- Humans use MFA and IAM Identity Center or tightly scoped role assumption. Do not
  use the root user, root access keys, shared human users, or copied credentials.
- CI/CD uses short-lived OIDC role assumption. Restrict the role trust policy to the
  exact issuer, organization/repository, branch or protected environment, and
  audience; constrain its permissions to the named account, environment, and
  resources. Use a permissions boundary when the account policy requires it.
- Keep deployment and runtime roles separate. A web runtime must not receive DNS,
  IAM, KMS administration, or deployment permissions merely because the pipeline
  needs them.
- Build from an immutable source revision. Pin dependencies, scan dependencies and
  container images, retain artifact hashes/digests, and promote the exact verified
  artifact from staging rather than rebuilding for production.
- Use infrastructure as code with a reviewed plan or CloudFormation change set.
  Do not make console drift the source of truth. Require a second review for IAM,
  bucket policy, security group, DNS, certificate, WAF, and public-origin changes.

## 5. Public-edge baseline

### TLS and DNS

- Serve HTTPS only. Redirect HTTP at the edge; use a current AWS managed TLS policy
  compatible with the supported clients, rather than inventing a legacy policy.
- A CloudFront alternate-domain certificate and an edge-optimized API Gateway REST
  custom-domain certificate must be in `us-east-1`. Regional API Gateway REST/HTTP
  APIs and ALBs use an ACM certificate in their workload Region. Lambda function URLs
  do not provide a direct custom-domain/TLS attachment; place a supported edge or API
  entry point in front of them. Prefer ACM DNS validation and renewal monitoring.
- Map Route 53 records only after the distribution/origin and certificate validation
  are ready. Keep the prior record target and a TTL-aware rollback plan.
- Use CAA records where the domain policy requires them. Evaluate DNSSEC deliberately:
  do not combine initial DNSSEC enablement with an unrelated DNS cutover. Establish
  alarms first, lower relevant maximum/SOA TTLs, create the required KMS-backed KSK
  in `us-east-1`, enable signing, wait for `INSYNC` and prior TTL expiry, then publish
  the parent-zone DS record. Confirm registrar/DNS compatibility and maintain a
  rotation owner. Roll back in reverse: remove the DS record, wait its TTL, then
  disable signing and deactivate the KSK.

### CloudFront, WAF, and headers

- Attach an AWS WAF Web ACL to the public entry point when that resource supports a
  direct association. CloudFront Web ACL operations use `us-east-1`; regional
  resources use a regional Web ACL. API Gateway REST APIs are supported directly;
  API Gateway HTTP APIs and Lambda function URLs require a supported protective edge
  such as CloudFront when WAF is required.
- Start new managed WAF rules in count mode, review logs and false positives, then
  promote only understood rules to block. Rate limits need a traffic baseline and a
  documented exception path. Validate the WAF log destination, policy, Region,
  retention, encryption, and `aws-waf-logs-` naming requirement where applicable.
  Log redaction does not protect sampled requests or Security Lake collection; use
  WAF data protection or an approved sampling/data-handling design for sensitive data.
- AWS Shield Standard is included for supported AWS resources. Assess Shield Advanced
  only for an explicit DDoS/business-risk case; it is not a substitute for WAF,
  resilient origins, or application authorization.
- Apply a response headers policy. Define a deployment-specific CSP; set
  `X-Content-Type-Options: nosniff`, an appropriate frame-ancestors/frame policy,
  and a restrictive referrer policy. Enable HSTS only after every covered hostname
  is reliably HTTPS. Set secure, `HttpOnly`, and appropriate `SameSite` flags on
  session cookies at the application layer.
- Cache immutable hashed assets for a long period and keep HTML/entry documents short
  lived. Do not cache authenticated, personalized, error, or mutation responses as
  public content. Forward only required cookies, query strings, and headers. Avoid a
  default `/*` invalidation; invalidate the smallest known-safe paths.

## 6. Origin and application controls

### Static sites and SPAs

- Keep all four S3 Block Public Access settings enabled at account and bucket scope
  unless a documented exception exists. Use Bucket owner enforced object ownership;
  avoid ACL-based access.
- Use CloudFront Origin Access Control (OAC) with the S3 REST origin. Do not create
  new OAI configurations and do not use the S3 website endpoint for a private OAC
  origin. The bucket policy permits only the intended CloudFront distribution, using
  its service principal and distribution source ARN.
- Use versioning and an immutable release prefix or manifest. Keep a previous
  release available for rollback. S3 default encryption is required; if using
  SSE-KMS, include the narrowly scoped CloudFront/S3 KMS permissions OAC requires.
- Do not map every 403/404 to `index.html` without testing. Limit SPA fallback to
  intended client routes so missing assets, failed API calls, and unauthorized paths
  do not become misleading `200` responses.
- Never package secrets, private source maps, internal endpoints, admin routes, or
  environment files into public assets. Treat source maps as release artifacts with
  an explicit exposure decision.

### APIs, Lambda, and containers

- Every internet-facing route is authenticated at the gateway; health checks are
  not an exception (`aws-perimeter-and-production.md`). Verify it from each
  stage's deployed export, not the template.
- Authorize every route at the gateway (IAM, Cognito/JWT or a Lambda authorizer).
  Application session checks add authorization; they never replace the gateway
  authorizer. Enforce authorization per resource/action, validate input, use safe
  CORS allow lists, and throttle/limit costly routes.
- Keep Lambda resource policies narrow. Do not expose a function URL unless it is an
  intentional public endpoint protected by the same edge, authentication, logging,
  and abuse controls as an API.
- Keep ECS/EKS/EC2 application workloads in private subnets without public IPs when
  an ALB or API gateway is the public entry point. Restrict security-group ingress to
  defined sources; never add `0.0.0.0/0` merely to make an origin reachable.
- If an ALB origin must accept CloudFront traffic, restrict ingress using the
  supported CloudFront source control and add origin-request validation. A secret
  header alone is not an authorization boundary.
- Put secrets in Secrets Manager or Parameter Store with a scoped runtime role;
  never in source, frontend bundles, build logs, task definitions, or Lambda
  environment files. Keep databases private, encrypted, backed up, and reachable
  only from explicitly allowed application identities.

## 7. Logging, detection, monitoring, and cost protection

Enable and review the controls appropriate to the topology before release:

- CloudTrail records management events in all used regions; log critical S3 data
  events where the data-risk assessment requires them. Send audit logs to protected,
  access-controlled storage with retention and integrity controls.
- Send CloudFront, WAF, ALB, API Gateway, and application/Lambda access logs to a
  controlled destination. Set retention deliberately, encrypt where required, and
  avoid logging credentials, authorization headers, cookies, request bodies, or
  personal data by default.
- Never enable API Gateway data tracing (`dataTraceEnabled`, "Log full
  requests/responses data"): it writes request headers, including bearer tokens,
  into CloudWatch Logs. Access logs use `$context` fields only, never a header.
- Enable AWS Config, Security Hub, GuardDuty, and the applicable conformance packs
  or standards. Enable Amazon Inspector for EC2, ECR, and Lambda workloads; triage
  findings according to exploitability, exposure, and owner. Use Macie only where
  S3 sensitive-data discovery is appropriate and approved.
- If any release-required control is absent, stop the release and use the separately
  approved, narrow security-bootstrap/remediation mode from `aws-prewrite-gate.md`.
  These controls can be regional, organization-dependent, and cost-bearing; mark
  every non-applicable or approved-exception control in the evidence record.
- Alarm on availability and security signals: CloudFront/ALB/API/Lambda 5xx rate and
  latency, unhealthy targets, Lambda errors/throttles, WAF blocked-request anomaly,
  certificate renewal/expiry, DNSSEC failures when enabled, deployment failure,
  security findings, and budget/cost anomaly. Use a request-volume threshold before
  alerting on error percentages to avoid low-traffic noise.
- Add a CloudWatch Synthetics or Route 53 health check for the critical public user
  journey. Use synthetic test accounts/data only and protect their credentials like
  production credentials.

## 8. Security testing and release acceptance

Run the following against a staging environment first and production only with an
explicit scope, rate limit, owner, change window, and rollback plan:

1. Dependency, secret, license, and infrastructure-policy scan in CI.
2. Container image or Lambda package vulnerability scan; resolve or formally accept
   material findings before promotion.
3. TLS, redirect, certificate-chain, DNS, header, CSP, cache, cookie, CORS,
   authentication, authorization, input-validation, rate-limit, and error-page
   checks for every public route class.
4. A controlled application security assessment or penetration test based on a threat
   model. Follow AWS policy and service limits; do not run denial-of-service, broad
   internet scans, uncontrolled load tests, or Route 53 DNS zone walking. Confirm the
   target service is permitted by AWS's current testing policy; command-and-control
   testing requires AWS approval. Track findings to remediation and re-test before the
   relevant release.

Do not claim that a green infrastructure check, vulnerability scan, or dry run proves
that the public application is secure. Release acceptance also requires a functioning
user journey, telemetry, alarms, and rollback evidence.

## 9. Rollout, rollback, and post-deploy verification

- Deploy a small, observable release first. For traffic-shift capable paths, use
  canary or blue/green progression and pause automatically/manual-review on alarms.
- Keep the prior CloudFront configuration ETag, DNS target, S3 release prefix,
  container image digest/task definition, Lambda version/alias, API stage, and IaC
  template revision. These are the minimum rollback inputs, not a substitute for a
  tested restore.
- After deployment, verify from an external client and with a synthetic journey:
  intended hostname only, HTTPS redirect, certificate, expected headers, WAF
  behavior, origin non-bypass, authenticated route denial/allow rules, cache headers,
  health, and rollback capability.
- Review CloudTrail, deployment logs, WAF logs, access logs, errors, latency, alarms,
  Inspector/Security Hub findings, and spend for the agreed observation window. Keep
  the release owner accountable until that window closes.

## 10. Official source set

Use current official documentation when a service behavior or CLI option matters;
the links below were checked on 2026-09-12.

- [CloudFront OAC for private S3 origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [CloudFront alternate domains and HTTPS](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-procedures.html)
- [CloudFront response headers policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/creating-response-headers-policies.html)
- [S3 security best practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)
- [AWS WAF web ACLs](https://docs.aws.amazon.com/waf/latest/developerguide/web-acl.html)
- [Route 53 DNSSEC](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/dns-configuring-dnssec.html)
- [Amazon Inspector](https://docs.aws.amazon.com/inspector/latest/user/what-is-inspector.html)
- [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)
- [Security Pillar guidance for penetration testing](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/sec_appsec_perform_regular_penetration_testing.html)
- [AWS penetration-testing policy](https://aws.amazon.com/security/penetration-testing/)
