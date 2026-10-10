# AWS Operations

AWS Operations is a self-contained KiroCrew App Kit package. It stays separate
from KiroCrew Core so an upstream Core update cannot overwrite the app.
Source v0.3.4 audits API Gateway route auth from each stage's deployed export
and adds the perimeter and production rules to the `aws-cli` skill. Since v0.3.3
this package is the only source of the `aws-agent` and the `aws-cli` skill. Like
v0.3.2 it does not scan on backend or page startup, and it
retains v0.3.1's CLI discovery fix for packaged macOS backends. Source
publication is not proof that the installed package was updated or that an AWS
scan passed.

**Runs executable code: trust this app alone.** It ships a backend process, which KiroCrew refuses to run for a third-party app until you trust it: add `aws-operations` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## Source ownership

- This package owns the dashboard UI, signed-proxy backend, App Kit manifest,
  SOPs, the `aws-agent` definition (`agents/aws-agent.json`), the
  `aws-operations-conductor` definition (`agents/aws-operations-conductor.json`)
  and the `aws-cli` skill (`skills/aws-cli`).
- These are the only authoring copies. The `agents` repository no longer keeps
  `agents/aws-agent/` or `skills/aws-cli/`, and there is no mirror or sync
  step: edit here, then reinstall the app. Do not recreate a copy elsewhere.
- Installing the app copies this package into KiroCrew. That installed copy is
  deployment output; `python scripts/check_runtime_layout.py` fails when its skill,
  agents, backend, SOPs, UI bundle or version differ from this source.
- The shared working-modes block inside the agent prompt (between the
  `canonical-team-modes:v1` markers) is projected from kirocrew_apps'
  `docs/shared-team-working-modes.md` (moved from the `agents` repository on
  2026-10-01). Change it there and re-project; never edit it by hand here.

## Runtime layout

- KiroCrew registers exactly one `aws-agent`, one `aws-operations-conductor` and
  one `aws-cli` skill, all supplied by this app. The conductor explains the app,
  plans read-only monitoring and gated deployments, runs only approved read-only
  commands itself, and routes every AWS write to `aws-agent`: after the person's
  explicit yes it starts `aws-agent` in `AWS Operations/aws-agent` with
  `session_create`/`session_send` (both always ask) and reads the reply with
  `session_read_message`; if KiroCrew refuses app-scoped sessions it writes a
  handoff instead. It has no spawn or cron tool. It is the default
  agent of the `AWS Operations/Conductor` session folder. The app also registers `setup/session-folders`, the
  shared folder-setup skill vendored into every app; it holds no AWS logic. The built-in `aws-control` app is a separate account UI
  and registers neither.
- Codex loads the skill through a `~/.codex/skills/aws-cli` symlink and Claude
  Code through `~/.claude/skills/aws-cli`; both point at this package's
  `skills/aws-cli`. `~/.agents/skills/aws-cli` stays absent so Codex cannot
  discover the same skill through two user-level roots.
- Run `python scripts/check_runtime_layout.py` (Windows, macOS, Linux; the
  `.sh` wrapper calls it) after changing or installing the
  agent or skill. It reads links and `kirocrew` registration only and makes no
  AWS call. It fails if either link points elsewhere, the shared root would
  create a collision, KiroCrew exposes more than one agent or skill binding,
  the installed copy is stale, or an app cron is enabled.

## Authentication roles

- `default` is a Keychain-backed bootstrap/source profile. Commands must still
  name a profile explicitly; never rely on implicit AWS defaults.
- `kirocrew-admin` is for supervised, MFA-authenticated changes only.
- `kirocrew-audit` is reserved for a separately proven, least-privilege,
  read-only identity. Never substitute `kirocrew-admin` for an unattended job.

No scan schedule may be created until `kirocrew-audit` exists, matches the
expected account, passes the read-only readiness checks, and a human reviews
its first bounded run.

## Safety boundary

- Has no built-in account, Region or profile. The scan reads `auditAccount`,
  `auditRegion` and `auditProfile` from the app settings (`<data>/config.json`,
  the file KiroCrew's `/api/apps/aws-operations/config` edits), else from
  `AWS_OPERATIONS_AUDIT_ACCOUNT`, `AWS_OPERATIONS_AUDIT_REGION` and
  `AWS_OPERATIONS_AUDIT_PROFILE`. Unset, Scan now refuses with "Configure the
  scanner". The `default` profile and any profile name containing `admin` are
  refused.
- Requires temporary STS assumed-role identity for exactly the configured
  account; a profile pointed at another account is refused before inventory calls.
- Refuses a profile whose own configured Region differs from `auditRegion`.
  `extraRegions` (up to 8) adds Regions for the regional checks.
- An account not listed in `nonProductionAccounts` is production (unknown is
  production; `productionAccounts` and `AWS_OPERATIONS_PRODUCTION_ACCOUNTS`
  always win). A production account is scanned only after `allowProductionScan`
  is set to `true`.
- Every agent AWS command goes through `skills/aws-cli/scripts/aws_command_guard.py`.
  It requires an explicit `--profile` (and `--region` for regional services),
  refuses credential-printing commands, enabling `dataTraceEnabled` and
  unauthenticated endpoints outright, needs `--approve-write --account <id>` for
  any write (checked against STS before it runs) plus `--confirm-production <id>`
  for a production account, and redacts keys and secrets from output. Both
  agents' shell settings deny direct `aws`, `boto3`, `sam deploy`/`cdk deploy`
  and reads of `~/.aws` credential caches, and auto-approve only the guard's
  AWS-free `check`. The conductor is also denied `--approve-write`. A deny-list
  cannot stop every obfuscated shell call, so the person's approval of each
  shell call stays the backstop.
- Every AWS subprocess gets `AWS_SHARED_CREDENTIALS_FILE=os.devnull`
  (`/dev/null` on macOS/Linux), `AWS_EC2_METADATA_DISABLED=true`, and an
  environment with ambient credential variables (`AWS_ACCESS_KEY_ID`,
  `AWS_SESSION_TOKEN`, `AWS_PROFILE`, container and web-identity settings)
  removed, so only the named profile can supply credentials.
- Allows only the read operations listed in `backend/audit.py`.
- Never calls Cost Explorer, S3 object APIs, CloudWatch Logs Insights, or an API
  that enables a security service.
- Never stores credentials, MFA codes, session tokens, credential-process
  output, or Keychain values.
- On macOS, if the packaged backend's restricted `PATH` does not include AWS
  CLI, it checks only `/opt/homebrew/bin` and `/usr/local/bin` for the binary.
  Finding a binary does not authorize a scan or replace the dedicated profile
  and temporary-role checks above.

## Scan behavior

Starting the backend and opening the page make no AWS calls. The page reads a
saved report locally and labels it stale after 24 hours; without a saved report
it says no scan has completed. The page's Scan now control sends an authenticated
POST that asks the backend to verify the dedicated temporary role and perform
a bounded read-only scan. Authentication failure becomes an Attention finding; the backend never
falls back to `default` or `kirocrew-admin`. There is no app cron.

API Gateway route authentication is read from each stage's deployed OpenAPI
export (`get-export`, `export-api`), written to a temporary directory that is
deleted before the scan continues. An unauthenticated route or Lambda Function
URL, health checks included, and a stage with data tracing on are Critical (an
unauthenticated OPTIONS preflight with a MOCK integration is Info, the one
accepted exception); a
stage without access logs, an implicit SAM `Stage` stage and an unauthenticated
route on a REST API whose only endpoint type is PRIVATE (reachable only through
a VPC endpoint, not the internet) are Medium. AWS CLI
error text is never stored in the report.

The `aws-agent` remains available for human-directed investigation and change
planning. Every AWS write still requires the account-plan, credits, coverage,
readiness, operations, cost, rollback, and approval gates in `skills/aws-cli`.

## Change contract

1. Edit the agent and skill only in this package.
2. From this directory run `python -m pytest tests -q`,
   `python3 scripts/verify_package.py`, and
   `bash scripts/check-runtime-layout.sh` on the host that runs KiroCrew.
3. Reinstall the package.
4. Keep every review read-only. A schedule is never approval for an AWS write.
5. Before every AWS write, run the account-plan/credits gate, full coverage
   matrix, readiness verification, and operations checklist. Stop on unknown
   identity, account, Region, plan, credit, cost, or rollback state.

Never place account credentials, MFA codes, Keychain values, session tokens,
account-specific evidence, or secret-bearing command output in this package.

## Web & AWS Engineering relationship

The Venture package's `venture-control/docs/WEB_AWS_ENGINEERING.md` contract uses this agent
as its single AWS operations authority. Architecture, frontend, backend,
security, reliability and release roles may orchestrate around an AWS change,
but they must not fork this agent, duplicate the `aws-cli` skill, or bypass its
pre-write gates.

## Acceptance boundary

Package validation, installation, enablement, backend health, authenticated
manual scan, and dashboard rendering are separate acceptance states. A clean
bounded scan means no finding in completed checks; it never means the account is
fully secure.

## Package layout check

App Kit resolves `ui.entry` relative to this package's `ui/` directory. The
manifest therefore declares `dist/index.mjs`, which the package verifier checks
at `ui/dist/index.mjs` after the UI build. Do not rewrite the manifest to a
package-root-relative path merely to satisfy a verifier.
