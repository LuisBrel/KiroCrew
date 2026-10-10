# Venture operating status — 2026-09-19

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

> **Superseded (2026-09-21, PR #52; topology finalized 2026-09-27).** This dated
> record describes the pre-consolidation split-package state, where Research and
> Finance still had separate record pages. The owner has since selected ONE
> installable `venture-control` package (display name Venture) with Research and
> Finance as internal tabs/modules, and the split packages were retired. Use
> `docs/SINGLE_VENTURE_MIGRATION.md` and `KIROCREW_VENTURE_SUITE.md` for current
> state. Kept here as a dated record.

This is the current release checklist, not a second task database, dashboard or
approval service. Native Tasks own execution state and native Artifacts own saved
deliverables. Older dated reports are historical and do not override fresh readback.

## User interaction and the one-dashboard requirement

The primary interaction is Venture or Venture / Control chat with chief-of-staff.
The coordinator collects the actual scope and routes to the relevant existing lead
and separate reviewer using admitted native capabilities. It must distinguish a
proposed handoff from a real returned native run ID and result.

The final UI requirement is **one Venture dashboard entry with internal tabs**,
including Research and Finance, rather than multiple Venture dashboards. Retain
those apps' ownership, source provenance, history, permissions and private data;
navigation consolidation is not a grant for Venture Control to read their stores.
AWS remains owned by the canonical AWS agent. Do not add another company app.

**Current release gap:** Research and Finance still declare separate record-page
entries under the Venture section. Existing Venture Control already has internal
operational tabs. Grouping those sidebar entries is not completion of the requested
single-dashboard UI. The retained dashboard repair is still maintenance source,
not an active App.tsx or compiled-bundle change. Do not hide/remove existing record
pages until their replacement tabs are built, independently verified and released.
The reviewed public SDK does not expose a generic app-embed component; do not invent
one or impersonate another app's scoped API context to work around that boundary.

## Completed source changes in this continuation

- The existing planning workflow now accepts both strict structured arguments and
  Core's saved-command `{input: text}` wrapper via an explicit `venture-plan-v1`
  header. Complete inputs follow the same three stages; missing scope returns
  `needs-owner-input` without any model call. Duplicate/unknown headers, invalid
  scope and excessive data are refused. No arbitrary extraction or guessed scope.
- Chief-of-staff is responsible for serializing verified context for the user and
  asking only for missing scope. The user need not manually manage every specialist.
  This is source behavior, not a verified live coordinator installation.
- evaluation-engineer and integration-engineer now have cross-platform web/API/
  data/applied-AI responsibilities. Their previous mandatory Apple capability and
  kit-SQLite requirements are removed; native Apple work still delegates properly.
  Names, models, descriptions and empty tool grants are preserved.
- The current workspace extension includes hash-bound staged specializations for
  those two roles. The dashboard repair helper applies them only to existing,
  manifest-declared own roles; it cannot claim tools or live activation. Its source
  preflight checks actual role hashes. The historical captured index is retained.
- A concrete [permissioned knowledge-assistant pilot offer](../../venture-control/docs/offers/permissioned-knowledge-pilot.md)
  now defines a candidate customer problem, scope, deliverables, evaluation and
  pricing-validation process. It is an internal unvalidated offer, not customer
  evidence, a quote, an accepted contract or a promise of realized value.

## Repeatable source verification

The canonical validator remains in Core, never vendored into this app. The exact
reviewed source is KiroCrew revision
`09f5f0d2f71378ff4c2f2c72b957f8303d2a36f0`, file
`src/kiro_crew/workflows/validate.py`, Git blob
`72202c203bf239bca07fcda63780927293703a74`, SHA-256
`c605b307ad2b14becd911a2a912cac36bd1c16011d6acddb75788e1c5715ed95`.

The revised workflow Git blob is
`24662ca0e38ea595e65a0248ff8c9eb36a6ecbc4`, SHA-256
`4235ddc0f17db00f7c65e060825fde1154a40413db05b55a8ef98e9cce2fac85`.
The actual native validator and context-surface checker accepted these exact bytes.

```bash
python venture-control/maintenance/verify_coordination_source.py \
  --core-root "${KIROCREW_REPO:?set the reviewed Core source root}"
KIROCREW_TEST_ROOT="${KIROCREW_REPO:?set the reviewed Core source root}" \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  venture-control/tests/test_coordination_plan.py \
  venture-control/tests/test_native_coordination_source.py \
  venture-control/tests/test_chat_intake.py \
  venture-control/tests/test_cross_platform_roles.py
node --test venture-control/maintenance/dashboard/payload/ui/tests/*.test.mjs
```

> 2026-10-02: `venture-control/maintenance/dashboard/` was removed (R13-V-D8). The
> current UI suite is `node --test venture-control/ui/tests/*.test.mjs`.

Observed: **175 Python tests passed, zero skipped**, including the unchanged
original workflow suite, native validator checks, 65 chat-intake cases and current
role/profile parity. **81 JavaScript tests passed** for staged roster composition
and team-event/readback guards. Repeated earlier runs are not added to these totals.
The chat suite also executes under Core's exact SAFE_BUILTINS. Models and host
calls are deterministic doubles; Core was a hash-matched source snapshot, not an
installed host. The actual complete suite-index preflight and React build were not
run. These results are not full repository, browser, private-memory or live-agent
acceptance and do not certify execution, approvals or artifact persistence.

The locked dashboard toolchain requires esbuild 0.24.2. It was not available in
this execution environment, and dependency access failed. No alternative unreviewed
compiler, hand-written bundle, guessed dependency upgrade or unsynchronized active
UI source was published. No GitHub Actions were changed or enabled.

## GitHub housekeeping: fresh observation

On 2026-09-19, branch listings for agents, kirocrew_apps and KiroCrew each returned
only `main`. Open-PR listings for all three were empty. The prior dated finding of
11 non-main branches is superseded; no branch was deleted in this continuation.
Do not recreate branches or reopen proposals simply to reproduce the old inventory.

An empty PR list is not evidence that dependency updates were accepted. Core PR52
(setup-uv 9 to 10.1) is closed and unmerged; actual dependency compatibility and
version decisions remain separate from branch hygiene. No archival tag was verified
for the superseded prototype. A recorded SHA or a closed PR alone is not proof of
an independent retention archive. No retention or dependency success is invented.

## Still missing: implementation and live acceptance

| Area | What exists | What must still happen |
|---|---|---|
| Main entry | 14-node folder plan and default coordinator | Apply reviewed real folder IDs, verify history and defaults on the actual host |
| Delegation | Validated planning/critique workflow and explicit intake | Admit native tools, verify executor identity, finite budgets, cancellation and real results |
| Delivery | Native Tasks/Artifacts operating contract | Complete approved implementation, real tests/review, artifact save/version/readback and recovery end to end |
| One dashboard | Existing UI and committed maintenance repair | Implement the consolidated tabs, validate actual roster, build with locked dependencies, publish matching bundle and test native API behavior |
| Working modes | One canonical contract and six-app candidate packager | Build the actual candidates, install and verify all three modes without unintended tool grants |
| Learning | Eight course identities and two 16-topic starter routes | Subject review, approved source registration, private V2 memory/model admission and actual tutor sessions; new-course video support remains absent |
| AWS | Canonical operator/skill and resource coverage gates | Approved read-only identity/account/Region inventory and authenticated evidence; resolve findings only through scoped approvals |
| Business | Existing roles, templates and a concrete draft offer | Real permissioned customer discovery, delivery-cost evidence, actual pricing response and a measured pilot |
| Full acceptance | Targeted source and fixture suites | Complete repository/package/UI builds and real cross-app/private-scope operation |

No authorized KiroCrew device was connected. No app was installed, no live folder
was moved, no role granted tools, no learner state or private memory changed, no
native artifact saved, no customer contacted and no AWS API request made here.
The current coordinator remains unbound by default. Planning-only instructions are
not a sandbox; do not borrow a global session to make an unavailable tool appear.

## Follow-on teams are still proposals, not armed agents

Applied AI & Evaluation; Data & Integrations; shared Independent Assurance;
Creative & Technical Communication; and Hardware/Robotics remain possible
extensions of existing roles rather than reasons for more dashboards. The two
generic engineering roles are now reconciled in source, but broader role admission
and runtime testing are still required. Personal LifeOS/journal data remains a
separate boundary from Venture's commercial work.

Before arming any team, verify its accountable lead, exact outputs, real skills and
tools, narrow data access, finite budget, external-effect approval and independent
acceptance evidence. Use actual native task and artifact references. No proposed
team is activated by this source release.
