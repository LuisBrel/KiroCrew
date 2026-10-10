# App-kit integration and real-project workflow

## Canonical ownership

The parent core contract owns common steering and authority. The skill registry
owns 34 entry-point cards under `app-kit/skills/` and maps all 97 retained reference
cards to them. Exactly one parent `.agents/skills` exposes entries. Source reviews
live in the parent source catalog; legacy YAML and app-kit JSON are generated views.
The 90 Apple release requirements live in the app-kit gate catalog. Simulated
runtime completion cannot satisfy them. Every app selects its own product profile.

## Connect a real repository without overwriting it

From the protocol's `kit/` directory, prepare a read-only task packet:

```sh
python scripts/prepare_task.py --repo /absolute/path/to/App \
  --role ios-engineer --profile fieldbrief \
  --task "Implement the first durable job workflow" \
  --owned-path 'Sources/**' --owned-path 'Tests/**' \
  --criterion "Saved jobs survive closing and reopening" \
  --output /absolute/path/to/new-task-packet.json
```

The directory must already exist. Omit `--output` to preview the full packet.
The packet records the selected repo/revision, profile, skill source hashes,
criteria, proposed scope, relevant gates and additional context/workflows to read.
It executes no model, writes no application files and grants no permissions.
Use it with a supervised coding client after inspecting that application's own
instructions and obtaining required approvals. Existing app instructions are not
overwritten. For a different app, create and validate its explicit product profile.

The existing `apple_project_generator` offers `new-app` and target/feature tools;
inspect its `--help` and dry-run plan before applying to a new project. It is a
scaffolding utility, not proof of a finished product. FieldBrief's included starter
is available under `app-kit/starter/` with its own clearly labeled implementation
status. The old standalone app-kit bootstrap is blocked in this integrated layout
because detaching the module would lose parent context and source authority.

## One premium design policy, product-scoped assets

Use the design-system, SwiftUI, accessibility, Liquid Glass and visual-quality
entry skills together. Apple native semantics are the baseline. FieldBrief's
sample tokens/components belong to the FieldBrief profile; Atlas's retained
AppleProductUI is its compatibility/reference implementation, not a competing
set of global design decisions. A customer app chooses one token source and
component ownership model, with explicit adapters rather than duplicate styling.
Inspect actual renders, errors, very large text and dark appearance. Do not make
all content glass or use decoration to obscure data/purchase failure.

## Verification commands

`make integration-check` runs the combined Python, TypeScript, catalog and source
structure checks. `make swift-test app-kit-core-test` checks both reference package
sets. `make apple-test` builds/tests Atlas. For the app-kit starter, use
`make app-kit-native-test SIMULATOR_ID=<explicit-id>` with XcodeGen on PATH.

Optional MCP handshake verification is read-only and opt-in:

```sh
python scripts/verify_xcodebuildmcp.py --executable /path/to/xcodebuildmcp \
  --output /path/to/new-evidence-directory --execute --trust-tool
```

It verifies pinned 2.7.0, protocol negotiation and simulator-tool discovery,
not the behavior of a live language model. No package is installed by the script.
The independent native xcodebuild path remains necessary; an MCP wrapper's
success is not independent review or Apple approval.

## Completion safeguards

Task preparation now emits version-2 source/steering snapshots. Verify a packet
with `scripts/verify_task.py` before using it, and prepare a new reviewer packet
after source changes. The old pre-change packet must not pass after implementation.
The [handoff guide](HANDOFF_INTEGRITY.md) defines bounds and excluded content.

Canonical source-review writes compare the old review identity and every critical
receipt field under an exclusive lock. Stale concurrent review submissions fail.
The canonical registry is atomically committed; derived view interruptions are
reported explicitly and repaired by regeneration, never by claiming full success.
Schema validation uses bounded contained references through `referencing.Registry`;
network schema retrieval is not enabled. See canonical source `T12`.
