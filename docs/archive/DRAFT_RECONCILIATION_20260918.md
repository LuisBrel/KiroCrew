# Reconciled draft disposition — 2026-09-18

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

## Architecture decision

Keep the existing Venture Control dashboard and its current native-owner workspace
preview/apply flow. Research, Finance and AWS remain independently owned existing
apps, grouped in one Venture chat hierarchy. Do not register another AI Venture,
Business Studio or Web & AWS dashboard. The separate HTML mockup is a local visual
prototype, not a registered or live product UI.

The current root coordinator is chief-of-staff; engineering-platform-lead owns
Web & AWS routing. Other group defaults remain those in workspace/layout.v1.json.
They are role definitions, not proof that the host has bound delegation tools.
No existing folder or history is migrated by this source change.

## kirocrew_apps PR 47: explicit conflict resolution

Draft head: `8a2c72a83f3647a8c4f2ea3c1fd0c68567980adf`.
Current main baseline: `de5b7ab978c7509ab6f6887d930f0a9505621a66`.
Every changed draft path was classified; its history is retained rather than
silently discarded or force-pushed.

| Draft paths | Current disposition |
|---|---|
| README.md; docs/UNIFIED_CAPABILITY_ARCHITECTURE.md | Retain current main and this current ownership decision; do not add a second architecture authority. |
| aws-operations/README.md | Existing canonical-source/mirror relationship retained; exact AWS agent mirror is synchronized with the canonical mode block. |
| learning-hub/README.md | Updated for eight source course identities and current admission/build sequence; historical six-tutor live check remains historical. |
| venture-control/app.json | Retain correct version/UI path, current role IDs and native workspace hook. Reject obsolete generic chatFolders and the unmatched 0.7.0 bump. |
| venture-control/company/agent-wiring.v1.json | Retain captured historical index and current workspace extension. Do not invent registered permissions or fork the current role roster. |
| agents/backend-api-engineer.json; agents/build-test-engineer.json; agents/engineering-platform-lead.json; agents/performance-reliability-engineer.json; agents/security-privacy-reviewer.json under venture-control | Use current workspace/software/security routing and shared-mode candidate projection; do not restore references to redundant draft-only routing skills. |
| agents/content-production-lead.json; agents/growth-marketing-lead.json; agents/product-manager.json; agents/ux-researcher.json under venture-control | Reuse current product/content/growth roles, shared projection, existing Research/Finance handoffs and business templates. |
| venture-control/docs/BUSINESS_CLIENT_GROWTH.md | Useful discovery/offer/pricing/pilot/delivery/monetization requirements retained in current venture-workspace skill and six blank templates/business artifacts. No Business Studio app. |
| venture-control/docs/CHANGE_ROUTING.md; docs/WEB_AWS_ENGINEERING.md | Current venture-workspace risk route plus scoped coverage checker remain the implementation. Independent review, AWS authority, rollback and exact evidence are retained. |
| venture-control/docs/INSTALL_AND_ACCEPTANCE_UNIFIED.md | Current workspace README/native owner setup, TEAM_MODE_ROLLOUT and Learning FAMILY_ADMISSION replace the obsolete Core-auto-folder dependency. |
| venture-control/skills/business-client-growth/SKILL.md; skills/web-aws-engineering/SKILL.md | Do not register duplicate router skills. Existing venture-workspace is the app entry skill; canonical UI/AWS skills remain separately authoritative. |
| venture-control/sops/workflows/sales-pipeline.md | Keep staged historical SOP, not a scheduled executable graph. Its Research and Finance roles really exist in their own apps. Cross-app dispatch still needs Core verification; do not recreate them in Venture Control. |

All nine agent paths in the two grouped rows above are relative to venture-control.
This resolves the 22-file draft semantically rather than merging conflicting text
or reintroducing two folder-creation mechanisms. Retained legacy captures are not
current execution authority.

## Other PRs and source additions

`agents#47` is merged through `70367fc413a5c7df2da8ab240eec9bfa5505bb52`.
Its canonical implementation was extended in
`8f94b7e12d192d0256a417198441c9435ed6bb5c` with two 16-topic authored family routes,
real state-store integration, expected source hashes and frontend evidence checks.

`KiroCrew#57` is closed as superseded, not merged. Head
`0fc4953c98da6e154bff3d0fc64878cddeac5d2b` remains preserved. Its global automatic
blueprint hook is unnecessary beside the selected native-owner exact-plan flow.
No Core main file is changed by this consolidation.

Learning now has a single eight-course identity vocabulary across its service,
private admission and folder titles. The original six course definitions are
unchanged, and no private learner records are committed. The new routes are
starter material labelled authored-unverified, not complete scientific/business
curricula or certified tutor deployments. New video-worker support is not claimed.

All six requested specialist app targets can receive the same canonical three-mode
contract through the tested build-time projector. AWS agent source and deployment
mirror share blob `f7bb67e694bee1f2665180cd419fe8d0e782f389`; permissions and tool
fields are unchanged. Other installed agents are not silently rewritten.

## Verification scope

The reconciled targeted suite passed 129 tests: 32 family catalog/admin, 13 real
LearningHub/StateStore integration, 41 frontend retained-evidence, 20 app family
wiring, four eight-course install-candidate and 19 team-mode packaging tests.
The new candidate-exclusion regression was also run after its addition.
Six blank business templates were parsed and checked for disabled external effects;
no customer data, revenue, quote or agreement is fabricated.

The earlier repair bundle separately reran 366 tests, but some proposals in that
bundle were wrong or obsolete and are intentionally not used. Do not add that
number to the current suite or claim every old patch was applied. The old
`ui/dist/index.mjs` manifest edit was wrong: App Kit uses `ui/` as the base.
Current main's `dist/index.mjs` and its corrected verifier are retained.

These are targeted source/fixture checks, not full repository CI or real system
acceptance. The existing full LearningHub suite was updated for eight courses but
not rerun with the full external source/catalog environment in this session.
Actual package/UI rebuilds, all installed app/skill registrations, native owner
security, private V2 member memory, coordinator dispatch, and a scoped read-only
AWS inventory still need an authorized connected machine. Device discovery was
empty. No AWS identity, account, Region, credentials or audit results are invented.
GitHub Actions configuration is unchanged; absence of a run is not success.

Before final operational acceptance: verify exact installed source, build the
reviewed candidates, install through existing App Kit controls, preview/apply the
real folder IDs, test retained history/effective defaults and all three modes,
then perform the separately scoped read-only AWS coverage audit. No production
write, credential change, schedule, learner assessment or live migration was
performed by this consolidation.
