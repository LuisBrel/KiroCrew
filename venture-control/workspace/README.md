# Unified Venture workspace — source revision 2026-09-18.2

## One navigation tree; separate authorities

```text
Venture                           the front desk's root (layout.v1.json, anchored by Workspace setup)
├── Conductor                     venture-control-conductor (layout.v1.json)
├── Company                       all company work that is not one client project
├── {client}--{project}           one folder per client project
└── {product}                     one folder per own product
```

Only `Venture` and `Conductor` are layout nodes. The work folders are made by the conductor's first start
in each (`tools/folder_for.py` prints the path, the `role:<agent>` tag and the title prefix); the role is
a tag, never a folder (Venture 0.18.0).

`layout.v1.json` is the one workspace grouping definition. Research and Finance
are internal modules of this package. AWS belongs to the `software-engineering-control` app and has no
node here (Venture 0.13.0); no AWS operator is registered by Venture Control. Existing legacy role files and captured
company indexes are preserved; the missing web, policy, client, sales, customer-success,
legal & contracts and bookkeeping roles are registered
through the explicit `company/workspace-extension.v1.json` source extension.

## Setup through the native owner surface

After installing Venture, open the gateway's own
`/api/apps/venture-control/workspace` page as the authenticated native user.
If the sidebar already has Venture folders, for example from the session-folders
setup (`setup/session-folders.json` declares both), select them as anchors
in the preview so nothing is duplicated.
The existing App Kit route hook loads `workspace.routes:register_routes`.
This implementation does not depend on the separate generic Core blueprint PR.

Preview exact folder IDs and destinations before applying the returned digest.
The default plan moves no existing folder: a root is placed under a branch only
when it is explicitly anchored or mounted. Exact app-owned IDs may be adopted as group nodes. An
unowned/manual Venture-like root is not guessed from its name: use an explicit
`mounts` mapping from its existing ID to a group key. Foreign app roots are refused.

The apply request is native-owner-only, with Core origin checking. App tokens,
internal/session callers and JSON approval flags are refused. Registration is
read from admitted app sources and unique materialized agent identities. The plan
is recomputed against trusted layout/registration and compared inside the existing
DashboardState folder transaction. Stale previews must be reviewed again.

All existing rows and chat history remain. Explicit names, ownership, bindings,
visibility and ordering are not overwritten. A move that changes inherited agent,
project or tag context is blocked; establish an explicit boundary in native folder
settings and preview again. This conservative rule avoids treating an unknown
host default as equivalent to a new ancestor's named agent.

No folder migration runs automatically at import/startup. No AWS request, agent
dispatch, credential change, learner assessment or external effect is performed.
A main-branch source commit is not an installed-host acceptance result.

## Bounded coverage, never a gap-free safety claim

`coverage.v1.json` defines 18 review domains, 87 baseline control cells and 64
additional checks across 32 mapped AWS service families. All six AWS
Well-Architected pillars are represented. Every actual account/Region/workload
expands into its own required cells. A newly inventoried unmapped service is a
blocker until its reviewed checks are added. This is not every AWS service.

The checker rejects missing/stale/future/wrong-scope evidence, duplicate cells,
self-review, wrong review owner, unjustified exceptions and incomplete inventory.
Even a complete submitted packet returns `ready-for-host-verification`, with
`write_authorized: false` and receipt/inventory authenticity explicitly unverified.
It does not call AWS, validate real credentials or authenticate receipts.

The canonical matrix lives in the software-engineering-control app, `software-engineering-control/aws/skills/aws-cli/references/`
in the kirocrew_apps checkout.
Canonical matrix source commit: `acc314f77559b6baa660450ff34bed245bd57afe`.
Canonical/mirror Git blob: `9613c511beef1881b1a5435755a4b4df9b14e590`.

## Source verification

```bash
python -m pytest -q venture-control/tests/test_workspace*.py
python venture-control/workspace/cli.py coverage --inventory inventory.json --evidence evidence.json
python venture-control/workspace/cli.py layout --snapshot folders.json --registered registered.json
```

The CLI only reads supplied files and prints a report; it has no apply command.
The HTML setup page is the native-owner application path. Coverage exit code 3
means gaps/blockers; 2 means invalid input. Code 0 is not permission to deploy.

Run the commands above for the current test count (it grows with each fix). HTTP tests use a real local aiohttp server with explicit Core
identity/admission test doubles. They are not a live Core authentication or OS
sandbox acceptance test. Shell and embedded Python syntax were checked for the
updated repository verifier; the entire legacy suite/build was not run in a full
checkout during this pass.

The offline mockup's `preview/test_browser.py` runs 144 Chromium checks across 320–2560px,
including keyboard focus, navigation, filters, working modes and no external
requests. The earlier repair bundle independently passed 366 isolated regressions;
those are not all part of this targeted workspace main-branch patch.

Remaining acceptance: install/readback the exact source; verify native owner auth,
actual registered skills/roles, the rendered folder tree, repeat setup, existing
history and effective agent choices; then run a separately approved read-only AWS
inventory/coverage audit. No connected device or live AWS audit was available here.
The earlier Learning/Core draft PRs and broader repair bundle are not silently
merged, installed or certified by this workspace patch.
