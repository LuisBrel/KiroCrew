# Native Tasks and Artifacts — Venture operating contract

**No Venture agent can call these host tools (Venture 0.18.2).** The manifest's `permissions.mcpTools`
names only the conductor's four chat verbs (`session_create`, `session_send`, `chat_tag_create`,
`chat_tag_assign`), and KiroCrew 0.12.0.9 (read in its source) withholds every other host tool from all of the
app's agents: Tasks, workflows, artifacts, cron jobs and the rest. A Venture agent writes its
deliverables as files in the Business folder; the person starts native runs and saves native
artifacts. The rest of this page is the contract for that native work.

## One entry, existing execution

Venture Control is the single company overview and coordinator entry: one route,
`/apps/venture-control`, with internal tabs for Overview, Research, Finance,
Tasks & Artifacts and Workspace setup. Research and Finance are internal modules
of this package; their records stay in native Artifacts. The tabs are drill-down
views, not alternative company dashboards.

Use native Tasks for plan/run progress, retries, pause/resume, cancellation and
execution approval. Use native Artifacts for reusable, versioned deliverables.
Venture may show authorized summaries and links to those original records; it
must not create another queue, status ledger, artifact store or approval service.
Do not add a new AI Venture app, Task Runner app or standalone production mockup.

Simple explanations and single small edits do not need an autonomous run. For
multi-step work, plan once and keep the returned task_id and workflow_run_id.
Reuse the admitted native run when resuming; an HTTP timeout is not evidence that
creation failed. Read back the original run before creating another one. Respect
native cancellation and pause decisions. Do not implement app-local retry loops.

## The coordinator is not the executor

The Venture chief-of-staff resolves the objective and chooses the responsible
team lead. product-lead owns the plan and the hand-off packet; the software-engineering-control
app builds, and relevant specialists review. KiroCrew owns effective agent capabilities and execution.
TaskRunner has run-level agent selection: its documented Task model does NOT
supply an automatically enforced per-step specialist assignment. Do not add an
invented agent field to a plan and then claim multiple agents actually ran it.

For specialist work, use supported native delegation/workflows only after the
host verifies the intended identity, capabilities, private scope and approvals.
Record the actual executor and reviewer from host readback. TaskRunner's own
self-review is useful but is not independent specialist signoff. A reviewer name
inside an agent-written document is not an authenticated review receipt.

The built-in pipeline conductor is a separate supervised issue/PR fleet product.
It is not a general Venture replacement; its work items deliberately do not go
to task_run/workflow_run. Do not rename or clone it as our company coordinator.

Before admission record: objective, owner, repository/workspace, candidate commit,
acceptance criteria, data classification, affected services, budget, requested
working mode, dependencies, review owners, external effects and recovery plan.
Keep auto-approval off. Preserve native force_approval and permission checks.
For private members, use admitted inline content and protected host bindings;
never substitute another session, global memory or arbitrary file-based plan.

Unknown registration, unavailable tools, recovery-in-progress or denied permission
means blocked/unknown. Venture agents get per-role file tools in which only reads
are auto-approved. No Venture agent can reach an artifact, Task or workflow tool (see
the top of this page); only the conductor holds MCP tools, its four chat verbs. These
instructions do not install TaskRunner or artifact permissions for anyone.
In particular, do not grant a whole core server merely to expose one operation.

## Deliverables are files or native artifacts, not chat-only claims

A Venture agent's deliverable is a file in the Business folder: it cannot save an
artifact (see the top of this page). When the person saves one, or an agent the host
has admitted for the destination and operation, use the host's existing artifact
APIs: artifact_save, artifact_get, artifact_update and artifact_versions. Use the
returned slug and version, not a made-up link. Read back a saved/updated artifact
before calling it retained. Updates create versions; do not create a new copy for
every edit. Do not automatically delete history or publish to external providers.
Tag every Venture deliverable `venture`, plus `venture:research` or
`venture:finance` for module work: the Research, Finance and Tasks & Artifacts tabs
read only those tags.

A suggested library organization is Venture/<project>/Plans, Design, Research,
Reviews and Deliverables. These are artifact folders, NOT chat folders and NOT
access-control boundaries. Resolve existing folder IDs instead of inventing them;
create only the missing authorized folder when needed. Do not create all folders
and artifacts just because a team has been installed.

Choose the native kind explicitly: markdown for briefs/reports, json for data,
html for an interactive mockup, image/svg for suitable visual output. Keep code
and build inputs canonical in Git. An artifact can reference a repository commit
or approved file; it does not replace the repository, a signed build artifact,
or the exact command/log evidence used for engineering acceptance.

Each substantive handoff should retain:

- native task/run identity and source repository/candidate revision;
- artifact slug, version, kind and content/evidence digest when available;
- purpose, source provenance, actual author and actual reviewer;
- explicit draft/unreviewed/reviewed state, tests run and checks not run;
- limitations, decisions still required and rollback/recovery references.

These are reporting requirements, not a second state schema or permission store.
Native task completion alone does not certify the result. A mockup is not a live
app; a saved report is not proof its checks ran; a saved proposal is not a contract.
Use the existing frontend-evidence and AWS-coverage gates for their own domains.

## Private information and boundaries

Artifact access follows the installed host's rules. Current artifact mutation
routes require an unrestricted session; availability must be verified for the
actual caller. Never work around a restricted member's refusal by calling the
Python default/global store, impersonating dashboard:ui, or copying private data
into a public/shared artifact. Return publication-blocked and keep the output in
its existing permitted workspace until the owner approves a supported route.

Do not embed credentials, private learner records, journals or unrelated client
material. A folder named Private is not a privacy guarantee. Publishing or sharing
externally is a separate action requiring its own native approval. Research and
Finance retain their original ownership; share the minimum approved evidence.

Teach me, Build with me and Execute and report all use these same boundaries.
Only the learner confirms learner evidence; artifacts never self-award mastery.
For AWS work, the canonical aws-operator-swe/aws-cli still owns identity/account/Region,
plan/credit, cost, pre-write, resource coverage, rollout and recovery requirements.
Using TaskRunner is not permission to bypass any of those gates.

## Host verification before calling this operational

On the connected installed host, verify the single Venture overview and links,
then run a bounded no-external-effect canary. Confirm the named coordinator and
specialist actually execute, reuse the native task identity, exercise pause/resume,
and record an independent review. Save one nonsensitive artifact, update it,
read both versions and attach the actual references to the native result. Verify
wrong-scope access is refused and cancellation does not start a duplicate run.

The navigation manifests and this contract are source changes, not that canary.
No extra API permission, live task, artifact, private member, AWS call or runtime
state is created here. Prior React roster/readback repairs still require the full
app build and compiled-output review; this contract does not claim they shipped.

## Source contract inspected

KiroCrew commit 09f5f0d2f71378ff4c2f2c72b957f8303d2a36f0:

- docs/system-specs/modules/taskrunner.md — lifecycle, bindings, native run IDs.
- docs/system-specs/modules/artifacts.md — tools, versions, folders, restrictions.
- docs/system-specs/modules/pipeline-conductor.md — issue/PR-specific fleet scope.
- docs/app-kit/manifest-reference.md — ui.pages and ui.sidebar metadata.

Recheck those actual host contracts before adapting to a different installed
version. An architecture document or source test is not a runtime capability grant.
