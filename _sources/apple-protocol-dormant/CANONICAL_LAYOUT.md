# Apple Protocol Canonical Layout

**Status:** canonical organization record; repair addendum — 2026-09-07.
Relocated from `nibelung-vault/agents` on 2026-09-27; dormant, not installed.

`apple-protocol-dormant/` is the sole canonical **32-role Apple Agent System** package.
Paths are relative to the selected checkout. This does not replace other
separately owned Apple-related tools or integrations.

| Location | Purpose | Change policy |
| --- | --- | --- |
| `kit/` | Source personas, skills, control plane, evals, and reference product | Canonical implementation source. |
| `integration/` *retired 2026-09-14* | Was the generated/staged bridge into `_STUDIO/company-layer` (destination retired 2026-09-08); archive: `_BACKUPS/apple-unification-2026-09-14/` | Retired; do not recreate. |
| `provenance/` | Validation and custody records | Append reviewed evidence only. |
| `team-profiles/` | Apple team-profile template, compiled snapshot and extracted 32-role Kiro bindings | Dormant; not applied to a host from here. |
| `kit/scripts/create_git_bundles.py` | Regenerates the portable bundle set deterministically (retired custody box: the `agents` copy was removed 2026-09-27) | Run it from the kit; never vendor a stale bundle copy as a second kit. |

The substantive tree was relocated on 2026-08-24 from
`apple-ecosystem/Apple/Apple-Agent-System/` to `apple-protocol-dormant/kit/`; the old
directory retained only legacy bundle/archive material until it was retired.
There is deliberately no symlink or compatibility mirror: one canonical path
prevents edits and checksums from diverging.

On 2026-09-27 the retained bundle box was relocated from the root
`apple-ecosystem/` to `archive/apple-ecosystem/` under a recorded custody
decision, the root `Apple/` symlink index was removed, and this tree was moved
out of `nibelung-vault/agents` into `nibelung-vault/kirocrew_apps`. The box was then
retired the same day: both bundles are deterministic outputs of
`kit/scripts/create_git_bundles.py`, the objects remain in the `agents` Git
history, and no live copy is retained. `README.md` carries the location table.

## Custody boundary

The retired legacy archives were referenced by the `venture-protocol` quarantine
record, which was retired with the candidate on 2026-09-27 and survives only in
Git history. That record described them as founder-supplied export material and
marked their redistribution provenance unresolved, even though this kit carries
Apache-2.0 text. Do not infer third-party trademark or redistribution rights from
that text. No legacy archive is retained in any live tree; do not restore a copy
from history without a separate recorded custody and source-rights decision.

## Current Apple-platform review

- [App Intents](https://developer.apple.com/documentation/appintents/appintent)
  are a product framework for declaring system-facing integrations. Any agent
  use of a product action still requires separate application authorization and
  test coverage; the framework does not itself grant agent permission.
- [WidgetKit interactive widgets and Live
  Activities](https://developer.apple.com/documentation/widgetkit/adding-interactivity-to-widgets-and-live-activities)
  execute through extension boundaries. Those boundaries do not themselves
  define agent permissions or grant agent access to host-app/user data.
- [Xcode Cloud](https://developer.apple.com/documentation/Xcode/Xcode-Cloud/)
  is an external CI/distribution service and stays outside the local,
  no-external-effect Studio tranche.
- Any future networked MCP server must be explicitly versioned and separately
  authorized; the [current MCP authorization
  specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
  defines the HTTP authorization boundary. This package grants no Studio
  runtime attachment; any effective role attachment needs separate supported
  Buzz readback and acceptance evidence.

This review adds no dependencies, MCP servers, credentials, deployment, or
runtime authorization. It only records how future Apple work must remain
least-privilege and product-scoped.

## Repair addendum

The role and skill registries are canonical; `.codex` is a generated projection,
not a second editable instruction source. The only supported symlinks are
contained `kit/.agents/skills/<id>` aliases into canonical skill directories.
Archive delivery omits those aliases and regenerates them from the catalog.
The local control plane is simulation-only; its journal is not immutable against
its owner. Source delivery is one non-overwriting archive. See the current repair
receipt for executed checks and the separate app-kit adoption gate.

## App-kit integration — 1.2.0

The canonical 34 entry cards live in `kit/app-kit/skills/`; only parent
`kit/.agents/skills/` exposes them. The former 97 cards remain referenced specialist
material, not an additional discovery tree. Parent registries generate role and
source views. The module has one Apple-release catalog; product profiles own
application-specific decisions. Read `kit/app-kit/PROTOCOL_ADAPTER.md` and the
current integration receipt before interpreting historical setup/status notes.
