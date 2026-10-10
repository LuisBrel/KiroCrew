---
name: aws-cli
description: >
  Use for AWS account operations, safe AWS CLI usage, service-aware operational playbooks,
  AWS security hardening, and AWS deployment guidance. Use for: "AWS", "aws",
  "deploy to AWS", "AWS deploy", "IAM", "VPC", "CloudFront", "Lambda", "ECS",
  "AWS security", "AWS cost", "AWS governance", "AWS Free Plan", "AWS Free Tier",
  "AWS credits", "new AWS account".
---

# AWS CLI Skill

Purpose:
- Provide practical, safe-by-default AWS operating guidance you can use directly in the terminal.
- Keep account changes scoped, auditable, least-privilege, and reversible.
- Keep operational knowledge discoverable without leaking credentials or environment-specific secrets.

Use this skill when the user asks for:
- AWS CLI setup, credential bootstrap, and profile management.
- Service operation guidance with command examples.
- Security and governance guardrails for day-to-day AWS work.
- Deployment checklists and rollout safety for common AWS services.
- Secure website, API, and edge delivery on AWS.

Reference modules (load on demand):
- [references/aws-cli-basics.md](references/aws-cli-basics.md)
- [references/aws-service-map.md](references/aws-service-map.md)
- [references/aws-service-playbooks.md](references/aws-service-playbooks.md)
- [references/aws-service-playbooks-more.md](references/aws-service-playbooks-more.md) -- SAM, CDK, ECR, DynamoDB, Step Functions, Glue/Athena, KMS, Secrets Manager, AWS Health, S3 bucket exposure, Access Analyzer, CloudFront/CloudFormation posture.
- [references/aws-operations-checklist.md](references/aws-operations-checklist.md)
- [references/aws-security-hardening.md](references/aws-security-hardening.md)
- [references/aws-deployment-and-ops.md](references/aws-deployment-and-ops.md)
- [references/aws-website-deployment.md](references/aws-website-deployment.md) -- read for any public website, API, DNS, certificate, CDN, WAF, or origin change.
- [references/aws-perimeter-and-production.md](references/aws-perimeter-and-production.md) -- mandatory before any deployment, any internet-facing change, and any destructive or protection-weakening command.
- [references/aws-reference-index.md](references/aws-reference-index.md)
- [references/aws-readiness-verification.md](references/aws-readiness-verification.md)
- [references/aws-full-coverage-matrix.md](references/aws-full-coverage-matrix.md)
- [references/aws-resource-coverage.md](references/aws-resource-coverage.md) -- required when preparing resource inventories or coverage evidence.
- [references/aws-prewrite-gate.md](references/aws-prewrite-gate.md)
- [references/aws-account-plan-and-credits.md](references/aws-account-plan-and-credits.md) -- mandatory before every AWS write and before any Organizations, Control Tower, or account-plan recommendation.
- [references/aws-free-plan-account-bootstrap.md](references/aws-free-plan-account-bootstrap.md) -- mandatory for new accounts, Free Plan/Free Tier credits, credential bootstrap, and no-service-cost security defaults.
- [references/aws-certified-learning.md](references/aws-certified-learning.md)

Execution rules:
1. Never print, store, or copy IAM keys, access keys, or session tokens in plaintext artifacts. Never print Lambda or ECS environment values: read `lambda get-function`/`get-function-configuration` and `ecs describe-task-definition` through a `--query` that leaves out `Environment` and `containerDefinitions[].environment`.
2. Prefer profile-first workflows:
   - `--profile` or explicit profile context is mandatory when multiple accounts or roles exist.
3. Destructive or protection-weakening commands (delete, terminate, remove, revoke, detach, a modify that replaces or drops data, or disabling termination protection, deletion protection, MFA delete, versioning, backups or backup retention) need an explicit confirmation in the active conversation, asked for only after you show the exact command, account ID, Region, resource name, what is lost or exposed, and whether it can be undone. A broad request, an earlier yes or a schedule is not that confirmation.
4. Default to `--no-cli-pager` and tight `--query` output for read commands. Use `--dry-run` only when the specific AWS operation documents support for it; otherwise use that service's plan, change set, revision/ETag, configuration diff, waiter, and readback facilities.
5. Before any write command, the pre-write gate is mandatory:
   - [references/aws-account-plan-and-credits.md](references/aws-account-plan-and-credits.md)
   - [references/aws-full-coverage-matrix.md](references/aws-full-coverage-matrix.md)
   - [references/aws-resource-coverage.md](references/aws-resource-coverage.md) -- inventory every in-scope resource; unknown discovery is not an empty inventory.
   - [references/aws-readiness-verification.md](references/aws-readiness-verification.md)
   - [references/aws-operations-checklist.md](references/aws-operations-checklist.md) (Section B)
   - Query and record the live AWS account plan and remaining credits. If the check is denied, unavailable, stale, or ambiguous, the financial-impact gate is `UNKNOWN` and the write must stop.
   - Creating or joining an AWS Organization, or setting up an AWS Control Tower landing zone, can immediately expire Free Tier credits and automatically move a Free Plan account to the Paid Plan even though AWS Organizations itself has no additional service fee. Never describe such a change as free or no-cost.
   - If the plan is `FREE` or credits remain, stop before any Organizations, Control Tower, or account-plan mutation. Show the exact credit amount at risk and require separate explicit approval that acknowledges immediate credit forfeiture and the Paid Plan transition. General approval to secure or configure an account is insufficient.
   - Execute the applicable read checks, record expected and actual results, and mark each as `PASS`, `FAIL`, or `N/A` in the change evidence. Reading the Markdown alone does not complete the gate.
   - If the gate is not complete, stop and do not continue. Use the separately approved security-bootstrap mode in `aws-prewrite-gate.md` only to establish a missing baseline control.
6. Log every production change plan with: objective, blast radius, rollback path, and owner.
7. For website delivery, complete the website-specific gate in `references/aws-website-deployment.md` after the universal pre-write gate and before any AWS write. This includes DNS, certificates, CloudFront, WAF, origins, application code, headers, cache behavior, CI roles, and content deployment.
8. Treat any command containing `<placeholder>` as non-executable pseudocode. Copyable commands must use quoted, guarded variables such as `${AWS_PROFILE_NAME:?set AWS_PROFILE_NAME}` and `${AWS_REGION_NAME:?set AWS_REGION_NAME}`. Never infer a profile or region from the shell default.
9. Production and perimeter (details and commands in `references/aws-perimeter-and-production.md`):
   - Unknown environment means production. Reads use a ReadOnly role profile; a write role is used only for the approved write.
   - Deploys are preview first (change set, and for SAM the Processed template), then an explicit yes, then apply, then readback. Record the rollback inputs (prior `deploymentId`, template revision, Lambda version) before the deploy.
   - No internet-facing route may be unauthenticated: `AuthorizationType: NONE` is CRITICAL, health checks included. Only a CORS `OPTIONS` preflight with a `MOCK` integration is exempt.
   - Audit route auth from each stage's deployed export (`apigateway get-export`, `apigatewayv2 export-api`), never from the template.
   - Never enable `dataTraceEnabled` ("Log full requests/responses data") on any API Gateway stage; access logging stays on.
10. When the account is new, `PlanType` is `FREE`, or the user mentions Free Tier or credits:
   - Load [references/aws-free-plan-account-bootstrap.md](references/aws-free-plan-account-bootstrap.md).
   - Run `python scripts/aws_free_plan_gate.py check` with an expected account ID, a named profile and one `--planned-action service:Action` per planned write before every AWS write. A check that names no write fails.
   - Treat a failed or unknown gate as a hard stop. Never test a denied plan-impacting operation by attempting it live; use IAM policy simulation.
11. Command guard (code-enforced). In KiroCrew, run every AWS CLI command through `scripts/aws_command_guard.py`, never as a bare `aws` command: `python <this skill folder>/scripts/aws_command_guard.py run -- <service> <operation> ... --profile ... --region ...` (the arguments after `--` leave out the word `aws`). `check` validates the same arguments without calling AWS. The guard enforces rules 1, 2 and 9 in code: an explicit `--profile` (never `default`, never an administrator profile for a read) and `--region` for regional services; credential-printing commands refused; enabling `dataTraceEnabled` and creating an unauthenticated endpoint (`--authorization-type NONE`, Function URL `--auth-type NONE`, a template that says so) refused with no override; any write refused unless it carries `--approve-write --account <12 digits>`, which the guard checks against STS before running; an account not listed as non-production (app settings `nonProductionAccounts`, or `AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS`) also needs `--confirm-production <same id>`. Output is redacted for keys and secrets. Add those flags only after the explicit yes in rule 3 and rule 9; the flags are a seat belt, not the approval.

## Runtime ownership

- This directory, inside the AWS Operations app
  (`kirocrew_apps/aws-operations/skills/aws-cli`), is the only editable AWS skill
  source. No other repository keeps an authoring copy or a synchronized mirror.
- The agent that loads this skill is the same app's `agents/aws-agent.json`;
  runtime ownership rules live in the app's `README.md`.
- Codex and Claude Code installations must link to this directory rather than
  copy it. Do not also install the same skill through a shared discovery root.
- Installing the app copies this directory into KiroCrew. That installed copy is
  deployment output: change this source and reinstall rather than editing it.

If a safer alternative exists, start with read-only validation first (describe/list/status checks), then propose a minimal write plan.
