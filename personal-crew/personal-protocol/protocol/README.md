# Personal Protocol configuration

This directory is the declarative control layer for Luis Brel's private
`protocol` community in Buzz. It describes the desired community, agent
identities, channel bindings, and least-privilege capability profiles.

## Current state

`LIVE_STRUCTURE_APPLIED_SAFE_REPLACEMENT_READY` / `BLOCKED_NOT_READY_FOR_ACTIVATION`

Cross-computer handoff: read
[`CURRENT_STATUS.md`](CURRENT_STATUS.md) first. It is the canonical current
status, architecture map, evidence boundary, safety rules, exact verification
commands, and continuation checklist. The machine-readable snapshot is
`readback.v2.json`; the latest redacted closeout is
`native-gate-closeout-receipt.v1.json`.

For the short setup procedure on another Mac, read
[`PORTABLE_SETUP.md`](PORTABLE_SETUP.md). It defines dynamic path discovery,
local Keychain enrollment, trusted Buzz installation, provider setup, and the
fail-closed gate order.

These files do not attach MCP servers, enable skills, add credentials, start
agents, or grant external authority. The Protocol roster and channel
memberships are live in Buzz, but all ten Protocol agents remain stopped. A
credentialless, redacted live relay-to-disposable-worker route is proven and
admitted by the safe-replacement preflight. A separate synthetic provider wire
smoke also completed an official Buzz ACP/agent turn in the guarded QEMU
fixture. Buzz-managed agent activation remains disabled until its native
isolation, durable assignment, and managed credential-custody gates pass.

## Layering

```text
Buzz                         live community, conversations, and agent state
personal-protocol/protocol/ canonical Protocol community configuration
skills/                      reusable workflow instructions
tools/agent-core/            gateway, policy, audit, and quarantine controls
harness/                     provider adapters for Codex, Claude, Goose
```

The local runtime remains the enforcement layer. These manifests are not a
replacement for the gateway or provider adapters, and they must never be
treated as permission by themselves.

## Files

- `manifest.yaml`: scope, state, defaults, and source references.
- `agents.yaml`: stable personal identities and proposed Buzz mappings.
- `sections.yaml`: the ten Protocol sidebar sections.
- `channels.yaml`: the current short channel inventory and section membership.
- `bindings.yaml`: agent-to-channel access, default-deny.
- `capabilities.yaml`: minimum capability profiles and disabled future tools.
- `policies/safety.yaml`: sandbox, approval, prompt-injection, and audit rules.
- `readback.v1.json`: historical initial snapshot; superseded by v2.
- `readback.v2.json`: current closeout readback with live dispatch and
  disposable-only Lima evidence.
- `runtime/protocol_gate.py`: Protocol-only identity, channel, and capability gate.
- `runtime/protocol_ingress.py`: implemented-but-disabled strict Buzz envelope adapter.
- `runtime/buzz_adapter.py`: unregistered provider seam, disabled by default.
- `runtime/protocol_verified_relay_gateway.py`: disabled pure relay-frame verifier.
- `runtime/protocol_live_relay.py`: optional, bounded, read-only relay observation; install `runtime/requirements-live.txt` in the ignored repository `.venv` before using the live CLI.
- **Retired 2026-09-27:** the disposable-worker / QEMU isolation lane is gone. It
  covered `runtime/protocol_vm_ingress.py`, `runtime/protocol_lima_socket_ingress.py`,
  `runtime/protocol_live_broker.py`, `runtime/protocol_disposable_worker.py` and the
  whole `../safe-agent-lab/` tree. See `manifest.yaml` -> `retired_isolation_lane`
  and `integrations/mcp/retired.json`.
- `runtime/protocol_credential_audit.py`: redaction-safe metadata-only custody audit.
- `runtime/protocol_credential_preflight.py`: fail-closed custody gate; it
  requires explicit provider review before the ACP can start.
- `qemu-snapshot-fixture-receipt.v1.json`: current QEMU snapshot lifecycle
  receipt.
- `lima-disposable-policy-receipt.v1.json`: current redaction-safe Lima policy
  receipt.
- `credential-keyring-metadata-receipt.v1.json`: current metadata-only Buzz
  Keychain and credential-surface receipt.
- `provider-capability-audit.v1.json`: current read-only Buzz capability audit;
  unavailable provider features remain fail-closed requirements.
- `remote-provider-audit.v1.json`: current read-only audit showing that Buzz's
  remote-provider protocol is discoverable, that a credentialless native
  `buzz-acp` relay chain works in the disposable QEMU fixture, but no Protocol
  row is assigned to a provider and no persistent managed worker exists.
- `native-buzz-acp-smoke-receipt.v1.json`: exact, redacted receipt for that
  credentialless native ACP/WebSocket/relay smoke. It is harness evidence only;
  it is not a Buzz-managed assignment, credential-custody proof, or effective
  per-agent isolation proof.
- `native-buzz-agent-smoke-receipt.v1.json`: stronger receipt in which the
  official Buzz ACP harness spawns the official Buzz ACP agent against a local
  deterministic mock model; it still is not a managed Buzz assignment.
- `native-buzz-provider-smoke-receipt.v1.json`: provider-protocol wire smoke
  showing a synthetic deploy acknowledgement, official guest worker turn,
  loopback-only relay/model traffic, payload cleanup, and QEMU restoration. It
  explicitly does not claim managed Buzz dispatch or effective isolation.
- `native-buzz-provider-v2-contract-receipt.v1.json`: current v2 `info`
  capability probe plus source-wiring evidence; it explicitly records that
  the fixture is not a real Protocol relay or managed Buzz assignment.
- `provider-credential-lifecycle-receipt.v1.json`: synthetic provider-owned
  Keychain/encrypted-recovery rotation, revocation, recovery, and cleanup
  proof. The Buzz fork now has a v2 lifecycle seam and typed vault, but this
  receipt does not prove that the installed managed Buzz path owns or calls
  those operations.
- `buzz-source-hardening-receipt.v1.json`: source-level environment-inheritance
  hardening and validation; the installed Buzz app was intentionally unchanged.
- `safe-replacement-e2e-receipt.v1.json`: current end-to-end receipt for the
  credentialless disposable replacement route.
- `runtime/protocol_effective_isolation_guard.py`: refuses to treat empty MCP
  fields as proof of Buzz runtime isolation.
- `runtime/protocol_remote_provider_guard.py`: separates remote-provider
  discovery from actual Protocol assignment, persistent-worker integration,
  and credential-lifecycle proof; it is read-only and fail-closed.
- `runtime/protocol_activation_preflight.py`: includes the remote-provider
  guard, so provider discovery alone cannot admit native activation.
- `runtime/protocol_provider_inventory.py`: matches ten runnable Protocol
  instances to ten keyless persona definitions without double-counting them.
- `runtime/protocol_safe_exec.py`: fixed child-environment launcher; candidate only.
- `credential-rotation-runbook.md`: non-secret provider rotation/recovery checklist.
- `tests/`: deny-first gate and adapter tests with fake downstream handlers.

## Safe rollout rule

Read this directory as a proposal until Buzz readback confirms the exact live
community, agent IDs, channel IDs, memberships, models, and permissions. A
future synchronizer may compare desired state with Buzz, but it must fail
closed and require explicit approval for every live mutation.

Buzz-native runtime activation is currently blocked because Buzz does not
provide an independent effective per-agent isolation receipt or durable
provider assignment, and managed provider credential
encryption/rotation/revocation/recovery are not proven. The safe
replacement route is available only as a one-shot, credentialless, redacted
disposable worker; it is not a Buzz-native agent and must not be changed into
an always-on route without a new review.

The fixed socket ingress and the redacted live broker have been exercised on
the exact disposable VM route. The worker receipt proves zero tools, no
credentials, no outbound network, no host mounts, zero side effects, and
post-delete cleanup. Raw and private content transfer remain disabled.

The ingress adapter is implemented but not registered, enabled, or connected
to a live Buzz hook. It requires identity context supplied separately by a
verified transport and never uses model text or display names as identity
proof. With the current manifest, `tools_enabled: false`, so the real gate
denies every tool request. Installing this file causes no agent starts, MCP
attachment, credential access, network, filesystem, write, or external action.

Current Buzz progress is separate from this declarative layer: ten dedicated
Protocol agent instances plus ten matching keyless definitions exist with
explicit Codex and `gpt-5.6-luna` configuration. Their channel memberships
are applied and all ten are stopped with auto-start disabled. No Protocol
tools, credentials, or global defaults were changed. The supported stored
policy uses `protocol-safe-acp-v2`, the explicit no-tools MCP server, no memory, a
scrubbed child environment, per-agent state directories, and the fixed Codex
wrapper. Buzz's global Runtime surface may still expose inherited
`computer-use` and `node_repl`; stored empty MCP fields are not treated as
provider isolation proof, and existing cross-community agents remain
untouched.

## Latest verification — 2026-08-23

- **181** Protocol tests pass; JSON/YAML and diff checks pass.
- Provider inventory: 42 total rows, 10 runnable instances, 10 matching
  definitions, 20 Protocol backing rows, no duplicate names, no auto-start.
- Live redacted dispatch and hostile-text redaction receipts pass; no raw
  hostile text, tools, credentials, network, mounts, or side effects reached
  the worker.
- The legacy VZ VM still has no snapshot inventory, so it remains stopped and
  quarantined. A separate QEMU-backed `protocol-qemu-base` fixture now has
  available snapshot inventory, one guarded `protocol-clean` snapshot,
  guarded restore/duplicate protection, no detached disks, bounded storage,
  and a stopped state. It is a safety fixture, not yet a Buzz worker target.
- The plaintext `identity.key` is absent. The synthetic provider lifecycle
  receipt proves temporary Keychain custody plus encrypted recovery, rotation,
  revocation, recovery, and cleanup; Buzz-managed provider lifecycle remains
  unproven, so credential preflight and agent activation stay fail-closed.

- Safe replacement preflight **retired 2026-09-27**: the guarded disposable
  route and its preflight were removed with the isolation lane. The durable
  receipt `personal-protocol/protocol/safe-replacement-e2e-receipt.v1.json`
  records a past run and is no longer a current capability. All ten Buzz-native
  Protocol agents remain stopped.

- The synthetic `protocol-qemu` provider wire smoke returned a deploy
  acknowledgement, started the official Buzz ACP plus official Buzz agent in
  the aarch64 QEMU guest, delivered a harmless synthetic kind-9 event through
  the loopback relay, completed one local deterministic `gpt-5.6-luna` call,
  removed the guest payload, and restored the clean snapshot. This proves the
  provider/worker wire only; it does not prove a managed Buzz assignment or
  effective isolation.

- The synthetic provider credential lifecycle proof passed Keychain metadata
  custody, encrypted recovery sealing, rotation, revocation, recovery, and
  cleanup. Buzz's managed provider v1 surface still has no lifecycle contract,
  so the managed credential gate remains blocked.

- The official native `buzz-acp` process was exercised inside the disposable
  QEMU fixture with a synthetic credentialless identity and a harmless fake ACP
  child. WebSocket connection, NIP-42 authentication, channel discovery,
  channel subscription, signed kind-9 delivery, ACP session creation, and
  prompt completion are proven by
  `native-buzz-agent-smoke-receipt.v1.json`. This is narrower than
  Buzz-managed dispatch: no Protocol Buzz agent was started, no provider
  assignment exists, no persistent worker target exists, and the model gateway
  was a local deterministic mock with no real provider credential.
  Effective isolation and provider credential-custody gates remain false, so
  the native managed route remains stopped and fail-closed.

The four native closeout gates are canonicalized in `manifest.yaml` under
`four_closeout_gates`: effective Buzz isolation, a durable persistent worker
target, managed provider credential lifecycle, and managed Buzz dispatch/relay.
The synthetic QEMU/provider receipts are deliberately recorded as wire or
fixture evidence and do not satisfy those managed gates.

## 2026-08-23 source-integration audit

The Buzz fork now has a versioned provider-v2 seam and fail-closed local
plumbing: capability negotiation, deployment-bound redacted receipts, durable
assignment sidecars, a dedicated OS-keyring provider credential vault with
generation checks, raw-credential removal from remote payloads, and a second
closed-world environment filter at the ACP child boundary. These are source
changes in `$AGENTS_ROOT/vendor/buzz`; the installed Buzz
application was not replaced.

The QEMU provider fixture was also tightened to use guest-PID checks and to
perform lifecycle state transitions plus guarded worker/tunnel/model/VM
cleanup. It remains a synthetic test provider: it does not prove that the
real Protocol relay is wired to a Buzz-managed worker, and its credential
proof is not the production Buzz vault proof. Therefore all four native gates
remain open and all ten Protocol agents remain stopped.

The current verification boundary is explicit: the Protocol Python suite
passes 181 tests, Python provider/guard files compile, and the latest candidate
Buzz app bundle builds successfully. The prior Buzz baseline was 2,775 desktop
library tests passed with 20 ignored and 5,397 frontend tests passed; the full
Rust suite was not rerun after the latest MCP-policy patch because Cargo could
not fetch uncached `allocator-api2` from unavailable crates.io DNS. The fork
has not replaced the installed Buzz artifact.

The provider boundary now resolves active typed vault references into a
short-lived, explicit provider environment after `env_clear()`. Raw provider
values remain absent from deploy/lifecycle JSON and receipts; the focused
provider test confirms a hostile parent variable is not inherited while the
approved vault value is visible only to the provider process.

- Lima's VZ snapshot inventory remains unavailable, but QEMU 11.1.0 is now
  installed and a separate `protocol-qemu-base` fixture has proven snapshot
  inventory, one `protocol-clean` snapshot, guarded restore, no duplicate VM
  names, no detached disks, and bounded storage. The legacy `safe-agent-base`
  VM remains stopped and untouched. The receipt is
  `personal-protocol/protocol/qemu-snapshot-fixture-receipt.v1.json`.

- The QEMU lifecycle guard was tightened so stop, snapshot, restore, and
  delete all require the complete inventory/storage predicate before any
  mutation. No Protocol agent was started for this hardening pass.

## Remote-provider feasibility recheck — 2026-08-22

Buzz 0.5.18 supports zero-registration `buzz-backend-*` provider discovery,
and the installed Kubernetes provider answered the read-only protocol `info`
request with protocol version 1. This proves only the provider extension
surface. The managed store still has zero remote assignments; every Protocol
backing row is local.

The native ACP smoke removes only the first part of that earlier evidence gap:
the official aarch64 `buzz-acp` binary and relay transport now run in the
fixture through a loopback-only reverse tunnel. It deliberately uses a
synthetic identity and the official Buzz ACP/agent child, so it is not a production model
worker. A real managed integration still requires a new immutable guest image
with an approved model worker, an allowlisted relay transport, ephemeral
identity injection absent from disk/snapshots/logs, lifecycle cleanup, a
persistent worker target, provider-owned credential custody, and a provider
assignment recorded by Buzz. The audit records this distinction at
`personal-protocol/protocol/remote-provider-audit.v1.json` and exits 78 until all
native gates are independently evidenced.

The provider capability audit still finds no Buzz-managed provider vault or
provider-owned v1 rotation/revocation/recovery contract. The synthetic
provider receipt is useful mechanism evidence but is not a Buzz-managed
credential receipt. Buzz's OS-keyring storage for its own identity is not the
same as a provider credential lifecycle. The native route remains stopped and
fail-closed; the credentialless disposable replacement remains the only
admitted route.
